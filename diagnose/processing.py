"""
Skin disease inference using dual Ultralytics YOLO-seg checkpoints (best_Y11.pt, best_Y8.pt).

Expected I/O (per model):
  Input: RGB image path or uint8 HxWx3 array; internally resized to imgsz (640).
  Output: instance segmentation — per-instance class id, confidence, axis-aligned bbox (xyxy),
          and optional polygon mask in original-image pixel coordinates.

This module merges detections from both models with class-wise NMS and returns disease label(s),
bounding boxes, and normalized coordinates for API consumers.
"""

from __future__ import annotations

import logging
import os
import uuid
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np

logger = logging.getLogger(__name__)

try:
    from ultralytics import YOLO
except ImportError as e:
    raise SystemExit(
        "ultralytics is required. Install with: pip install ultralytics\n"
        f"Original error: {e}"
    ) from e

from diagnose.report_texts import build_rich_skin_report, get_no_detection_report

# Paths relative to this file → skin_check/aiModel/
_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_AI_MODEL_DIR = os.path.normpath(os.path.join(_SCRIPT_DIR, "..", "aiModel"))
MODEL_Y11_PATH = os.path.join(_AI_MODEL_DIR, "best_Y11.pt")
MODEL_Y8_PATH = os.path.join(_AI_MODEL_DIR, "best_Y8.pt")

_SKIN_CHECK_ROOT = os.path.normpath(os.path.join(_SCRIPT_DIR, ".."))


def _get_processed_output_dir() -> str:
    """Resolved uploads/processed under Django MEDIA_ROOT when configured, else beside this app."""
    try:
        from django.conf import settings

        if getattr(settings, "configured", False) and getattr(settings, "MEDIA_ROOT", None):
            return os.path.join(str(settings.MEDIA_ROOT), "uploads", "processed")
    except Exception:
        pass
    return os.path.join(_SKIN_CHECK_ROOT, "media", "uploads", "processed")


# Training defaults embedded in the exported weights (see model.args / metadata)
IMGSZ = 640
CONF_THRESHOLD = 0.25
IOU_NMS_THRESHOLD = 0.5

# After merging both models + NMS, keep only the single highest-confidence detection.
KEEP_ONLY_BEST_DETECTION = True

# Single BGR color for all boxes/outlines/labels (high contrast on skin tones)
ANNOTATION_BOX_BGR: Tuple[int, int, int] = (7, 152, 232)

# Saved output image: crop to detection region (union of boxes) instead of full frame
CROP_OUTPUT_TO_DETECTIONS = True
# Padding around union bbox (fraction of max side, with a minimum px)
CROP_PADDING_FRAC = 0.06
CROP_PADDING_MIN_PX = 8
# Extra pixels above the top of the box so the label strip is not clipped
CROP_TOP_LABEL_PADDING_PX = 52

# English class names (YOLO metadata) → Arabic labels for reports (language_id == 1)
SKIN_LABEL_AR: Dict[str, str] = {
    "Normal Skin": "بشرة طبيعية",
    "Acne": "حب الشباب",
    "Rosacea": "الوردية",
    "Hemangioma": "ورم وعائي",
    "Tungiasis": "داء الرمل",
    "Impetigo": "قوباء",
    "Molluscum": "الحلأ المعدي",
    "Lupus": "الذئبة الجلدية",
    "Lichen Planus": "الحزاز المسطح",
    "Psoriasis": "الصدفية",
    "Nevi": "وحمة",
    "Basal Cell Carcinoma": "سرطان الخلايا القاعدية",
    "Melasma": "الكلف",
    "Vitiligo": "البهاق",
    "Herpes": "الهربس",
    "Alopecia": "تساقط الشعر / الثعلبة",
    "Contact Dermatitis": "التهاب الجلد التماسي",
    "Tinea": "الفطريات السطحية / السعفة",
    "Seborrheic Keratosis": "الكيراتوز الدهني",
    "Atopic Dermatitis": "التهاب الجلد التأتبي",
    "No detection": "لا يوجد اكتشاف",
}


def skin_class_display_name(class_name: str, language_id: int) -> str:
    """
    Display name for report strings.
    language_id: 1 = Arabic, 2 = English (same convention as old_processing.get_report).
    """
    if language_id == 2:
        return class_name
    return SKIN_LABEL_AR.get(class_name, class_name)


def get_skin_report(
    detections: Optional[List[Dict[str, Any]]],
    language_id: int,
) -> str:
    """
    Rich bilingual skin report: detection summary, disease context, when to see a doctor,
    and AI limitations. language_id: 1 = Arabic, 2 = English.
    """
    if detections is None:
        detections = []
    if len(detections) == 0:
        return get_no_detection_report(language_id)

    report: Dict[str, Dict[str, Any]] = {}
    for i, detection in enumerate(detections):
        class_name = detection.get("label") or detection.get("class_name")
        if not class_name:
            continue
        if class_name not in report:
            report[class_name] = {"count": 0, "indices": [], "confidences": []}
        report[class_name]["count"] += 1
        report[class_name]["indices"].append(i + 1)
        report[class_name]["confidences"].append(float(detection["confidence"]))

    return build_rich_skin_report(
        report,
        language_id,
        lambda cn: skin_class_display_name(cn, language_id),
    )


def _require_models() -> None:
    missing = [p for p in (MODEL_Y11_PATH, MODEL_Y8_PATH) if not os.path.isfile(p)]
    if missing:
        raise FileNotFoundError(
            "Missing YOLO weights:\n"
            + "\n".join(missing)
            + "\nPlace best_Y11.pt and best_Y8.pt in the skin_check/aiModel/ folder."
        )


_require_models()
_model_y11 = YOLO(MODEL_Y11_PATH)
_model_y8 = YOLO(MODEL_Y8_PATH)


def _box_iou(a: List[float], b: List[float]) -> float:
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    if inter <= 0:
        return 0.0
    area_a = max(0.0, a[2] - a[0]) * max(0.0, a[3] - a[1])
    area_b = max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])
    union = area_a + area_b - inter
    return float(inter / union) if union > 0 else 0.0


def _nms_per_label(detections: List[Dict[str, Any]], iou_thresh: float) -> List[Dict[str, Any]]:
    """Greedy NMS within each class label (keeps highest-confidence boxes first)."""
    by_label: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for d in detections:
        by_label[d["label"]].append(d)

    kept: List[Dict[str, Any]] = []
    for label in sorted(by_label.keys()):
        dets = sorted(by_label[label], key=lambda x: -x["confidence"])
        while dets:
            best = dets.pop(0)
            kept.append(best)
            dets = [x for x in dets if _box_iou(best["bbox"], x["bbox"]) < iou_thresh]
    return kept


def _polygon_to_normalized(
    polygon_xy: Optional[np.ndarray], width: int, height: int
) -> Optional[List[List[float]]]:
    if polygon_xy is None or len(polygon_xy) == 0:
        return None
    w, h = float(width), float(height)
    return [[float(p[0]) / w, float(p[1]) / h] for p in np.asarray(polygon_xy)]


def _extract_from_result(
    result: Any,
    model_id: str,
    orig_hw: Tuple[int, int],
) -> List[Dict[str, Any]]:
    """Parse one ultralytics Results object into a list of detection dicts."""
    h, w = orig_hw
    out: List[Dict[str, Any]] = []
    boxes = getattr(result, "boxes", None)
    if boxes is None or len(boxes) == 0:
        return out

    masks_xy = None
    m = getattr(result, "masks", None)
    if m is not None and getattr(m, "xy", None) is not None:
        masks_xy = m.xy

    names = result.names
    for i in range(len(boxes)):
        xyxy = boxes.xyxy[i].cpu().numpy().tolist()
        conf = float(boxes.conf[i])
        cls_id = int(boxes.cls[i])
        label = names[cls_id]
        poly_norm = None
        if masks_xy is not None and i < len(masks_xy):
            poly_norm = _polygon_to_normalized(np.asarray(masks_xy[i]), w, h)

        x1, y1, x2, y2 = map(float, xyxy)
        out.append(
            {
                "label": label,
                "confidence": round(conf, 4),
                "bbox": [int(round(x1)), int(round(y1)), int(round(x2)), int(round(y2))],
                "bbox_normalized": [
                    round(x1 / w, 6),
                    round(y1 / h, 6),
                    round(x2 / w, 6),
                    round(y2 / h, 6),
                ],
                "model": model_id,
                "polygon_normalized": poly_norm,
            }
        )
    return out


def _keep_highest_confidence_only(detections: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not detections:
        return []
    return [max(detections, key=lambda d: d["confidence"])]


def _run_both_models(
    source: Union[str, np.ndarray],
) -> Tuple[List[Dict[str, Any]], Tuple[int, int]]:
    """Run Y11 + Y8, merge with NMS, return (detections, (height, width))."""
    if isinstance(source, str):
        import cv2

        bgr = cv2.imread(source)
        if bgr is None:
            raise FileNotFoundError(f"Could not read image: {source}")
        orig_hw = (bgr.shape[0], bgr.shape[1])
    else:
        arr = np.asarray(source)
        if arr.ndim != 3 or arr.shape[2] != 3:
            raise ValueError("img_array must be HxWx3 RGB")
        orig_hw = (int(arr.shape[0]), int(arr.shape[1]))

    # save=False: Ultralytics otherwise writes a second image under runs/segment/predict*
    pred_kw = dict(
        imgsz=IMGSZ,
        conf=CONF_THRESHOLD,
        verbose=False,
        save=False,
        show=False,
    )
    r11 = _model_y11.predict(source=source, **pred_kw)[0]
    r8 = _model_y8.predict(source=source, **pred_kw)[0]

    combined: List[Dict[str, Any]] = []
    combined.extend(_extract_from_result(r11, "Y11", orig_hw))
    combined.extend(_extract_from_result(r8, "Y8", orig_hw))
    merged = _nms_per_label(combined, IOU_NMS_THRESHOLD)
    merged.sort(key=lambda d: -d["confidence"])
    if KEEP_ONLY_BEST_DETECTION:
        merged = _keep_highest_confidence_only(merged)
    return merged, orig_hw


def _primary_prediction(
    detections: List[Dict[str, Any]], conf_floor: float = CONF_THRESHOLD
) -> Tuple[str, float]:
    """
    Pick label + confidence from merged detections.

    If nothing passes the confidence floor (including completely empty inference),
    returns ("No detection", 0.0) — that means no box scored above the model
    threshold, not a confirmed Normal Skin class prediction.
    """
    valid = [d for d in detections if d["confidence"] >= conf_floor]
    if not valid:
        return "No detection", 0.0
    non_normal = [d for d in valid if d["label"] != "Normal Skin"]
    pool = non_normal if non_normal else valid
    best = max(pool, key=lambda x: x["confidence"])
    return best["label"], float(best["confidence"])


def _top_k_classes(detections: List[Dict[str, Any]], k: int = 5) -> List[Dict[str, Any]]:
    best: Dict[str, float] = {}
    for d in detections:
        lab = d["label"]
        c = d["confidence"]
        if lab not in best or c > best[lab]:
            best[lab] = c
    ranked = sorted(best.items(), key=lambda x: -x[1])[:k]
    return [{"label": lab, "confidence": round(c, 4)} for lab, c in ranked]


def _build_response(
    detections: List[Dict[str, Any]],
    orig_hw: Tuple[int, int],
    *,
    processed_image_path: Optional[str] = None,
    language_id: int = 1,
) -> Dict[str, Any]:
    pred_label, pred_conf = _primary_prediction(detections)
    out: Dict[str, Any] = {
        "prediction": pred_label,
        "confidence": round(pred_conf, 4),
        "has_detection": len(detections) > 0,
        "top_5": _top_k_classes(detections, 5),
        "detections": detections,
        "image_size": {"width": orig_hw[1], "height": orig_hw[0]},
        "models": {"y11": MODEL_Y11_PATH, "y8": MODEL_Y8_PATH},
        "language_id": language_id,
        "status_report": get_skin_report(detections, language_id),
    }
    if processed_image_path:
        out["processed_image_path"] = processed_image_path
        out["processed_image_basename"] = os.path.basename(processed_image_path)
    return out


def draw_detections_on_bgr(
    bgr: np.ndarray,
    detections: List[Dict[str, Any]],
) -> np.ndarray:
    """
    Draw bounding boxes, optional segmentation outline, index, label and confidence (OpenCV BGR image).
    """
    canvas = bgr.copy()
    h, w = canvas.shape[:2]

    if not detections:
        cv2.putText(
            canvas,
            "No detections above threshold",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2,
            cv2.LINE_AA,
        )
        return canvas

    color = ANNOTATION_BOX_BGR
    for idx, det in enumerate(detections, start=1):
        x1, y1, x2, y2 = det["bbox"]
        label = det["label"]
        conf = float(det["confidence"])
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)

        poly = det.get("polygon_normalized")
        if poly and len(poly) >= 3:
            pts = np.array(
                [[int(float(p[0]) * w), int(float(p[1]) * h)] for p in poly],
                dtype=np.int32,
            )
            cv2.polylines(canvas, [pts], isClosed=True, color=color, thickness=2)

        line = f"{idx} {label} {conf:.2f}"
        (tw, th), _ = cv2.getTextSize(line, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
        ty = max(y1 - 4, th + 6)
        cv2.rectangle(canvas, (x1, ty - th - 6), (x1 + tw + 4, ty + 2), color, -1)
        cv2.putText(
            canvas,
            line,
            (x1 + 2, ty),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

    return canvas


def _union_bbox_xyxy(detections: List[Dict[str, Any]]) -> Tuple[int, int, int, int]:
    x1 = min(int(d["bbox"][0]) for d in detections)
    y1 = min(int(d["bbox"][1]) for d in detections)
    x2 = max(int(d["bbox"][2]) for d in detections)
    y2 = max(int(d["bbox"][3]) for d in detections)
    return x1, y1, x2, y2


def _crop_bgr_to_detection_union(
    bgr: np.ndarray,
    detections: List[Dict[str, Any]],
) -> np.ndarray:
    """
    Crop image to the union of all detection boxes plus padding (keeps label above box in frame).
    No-op if detections is empty.
    """
    if not detections:
        return bgr
    h, w = bgr.shape[:2]
    x1, y1, x2, y2 = _union_bbox_xyxy(detections)
    bw = max(1, x2 - x1)
    bh = max(1, y2 - y1)
    side = max(bw, bh)
    pad = max(CROP_PADDING_MIN_PX, int(CROP_PADDING_FRAC * side))
    tx1 = max(0, x1 - pad)
    ty1 = max(0, y1 - pad - CROP_TOP_LABEL_PADDING_PX)
    tx2 = min(w, x2 + pad)
    ty2 = min(h, y2 + pad)
    if tx2 <= tx1 or ty2 <= ty1:
        return bgr
    return bgr[ty1:ty2, tx1:tx2]


def save_annotated_image(
    original_image_path: str,
    detections: List[Dict[str, Any]],
    output_path: Optional[str] = None,
) -> str:
    """
    Read the source image, draw detections, optionally crop to the detection region, then write JPEG.

    Returns absolute path of the saved file.
    """
    bgr = cv2.imread(original_image_path)
    if bgr is None:
        raise FileNotFoundError(f"Could not read image: {original_image_path}")

    annotated = draw_detections_on_bgr(bgr, detections)
    if CROP_OUTPUT_TO_DETECTIONS and detections:
        annotated = _crop_bgr_to_detection_union(annotated, detections)
    out_dir = _get_processed_output_dir()
    os.makedirs(out_dir, exist_ok=True)

    if output_path:
        dest = output_path
    else:
        stem, ext = os.path.splitext(os.path.basename(original_image_path))
        if not ext:
            ext = ".jpg"
        dest = os.path.join(out_dir, f"{stem}_processed_{uuid.uuid4().hex[:8]}{ext}")

    ok = cv2.imwrite(dest, annotated)
    if not ok:
        raise OSError(f"Failed to write annotated image: {dest}")
    return os.path.abspath(dest)


def predict_from_image_array(
    img_array: np.ndarray,
    *,
    language_id: int = 1,
) -> Dict[str, Any]:
    """
    Run Y11+YOLO-seg on a single image array.

    Args:
        img_array: numpy array, shape (1, H, W, 3) or (H, W, 3), RGB, float32 in [0, 1]
            or uint8 in [0, 255].
        language_id: 1 = Arabic report, 2 = English (same as old_processing / API languageID).
    """
    x = np.asarray(img_array, dtype=np.float32)
    if x.ndim == 4 and x.shape[0] == 1:
        x = x[0]
    if x.ndim != 3 or x.shape[2] != 3:
        raise ValueError("img_array must be (H,W,3) RGB")

    if x.max() <= 1.0 + 1e-6:
        rgb = (np.clip(x, 0.0, 1.0) * 255.0).astype(np.uint8)
    else:
        rgb = np.clip(x, 0, 255).astype(np.uint8)

    detections, orig_hw = _run_both_models(rgb)
    return _build_response(detections, orig_hw, language_id=language_id)


def predict_from_image_path(
    image_path: str,
    *,
    save_annotated: bool = True,
    annotated_output_path: Optional[str] = None,
    language_id: int = 1,
) -> Dict[str, Any]:
    """
    Load image from disk, run merged Y11+Y8 inference, optionally save an annotated copy.

    language_id: 1 = Arabic status_report, 2 = English (matches diagnose API languageID).
    """
    if not os.path.isfile(image_path):
        raise FileNotFoundError(image_path)
    detections, orig_hw = _run_both_models(image_path)
    processed_path: Optional[str] = None
    if save_annotated:
        processed_path = save_annotated_image(
            image_path, detections, output_path=annotated_output_path
        )
    return _build_response(
        detections,
        orig_hw,
        processed_image_path=processed_path,
        language_id=language_id,
    )


# Django/DRF API view (uncomment and use when running under Django)
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework.parsers import MultiPartParser, FormParser
# from PIL import Image
#
# class SkinDiseasePredictor(APIView):
#     parser_classes = (MultiPartParser, FormParser)
#
#     def post(self, request, *args, **kwargs):
#         if 'image' not in request.FILES:
#             return Response({"error": "No image provided"}, status=400)
#         try:
#             image_file = request.FILES['image']
#             img = Image.open(image_file).convert('RGB')
#             img_array = np.array(img, dtype=np.float32) / 255.0
#             img_array = np.expand_dims(img_array, axis=0)
#             result = predict_from_image_array(img_array, language_id=int(request.data.get("languageID", 1)))
#             return Response(result)
#         except Exception as e:
#             return Response({"error": str(e)}, status=500)


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    DEFAULT_IMAGE = (
        r"C:\Users\pcu\DjangoProjects\skin_check_django\skin_check\media\uploads\originals\img3.jpg"
    )
    image_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IMAGE
    lang_id = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    if not os.path.isfile(image_path):
        logger.error("Image file not found: %s", image_path)
        sys.exit(1)
    logger.info("Models: %s | %s", MODEL_Y11_PATH, MODEL_Y8_PATH)
    logger.info("Image: %s", image_path)
    logger.info("language_id: %s (1=Arabic report, 2=English)", lang_id)
    result = predict_from_image_path(image_path, language_id=lang_id)
    logger.info("Prediction: %s", result["prediction"])
    logger.info("Confidence: %s", result["confidence"])
    logger.info("Top 5: %s", result["top_5"])
    logger.info("status_report:\n%s", result.get("status_report", ""))
    if result.get("processed_image_path"):
        logger.info("Saved annotated image: %s", result["processed_image_path"])
    logger.info("Num detections: %s", len(result["detections"]))
    for i, det in enumerate(result["detections"][:10]):
        logger.info(
            "  [%s] %s conf=%s bbox=%s (%s)",
            i + 1,
            det["label"],
            det["confidence"],
            det["bbox"],
            det["model"],
        )
