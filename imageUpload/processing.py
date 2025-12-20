import math
import os
import random
from matplotlib import font_manager
from ultralytics import YOLO
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
from core import settings


confidence_threshold = 0.50
scale_factor_const = 1.5
distance_factor_const = 1.23

def detect_mouth_image_model(original_image_path):
    # Load YOLOv8 model
    model = YOLO('mouthModel/teeth_detection_model_yolov11m.pt')
    results = model(original_image_path)  # Run inference

    # Access the first result
    result = results[0]

    # Get the image and bounding box data
    image = result.orig_img.copy()
    boxes = result.boxes.xyxy if result.boxes else []
    class_ids = result.boxes.cls.tolist() if result.boxes else []
    confidences = result.boxes.conf.tolist() if result.boxes else []
    names = result.names
    print(names)

    confidence = 0
    class_name = None

    # Example usage
    for i, box in enumerate(boxes):
        x_min, y_min, x_max, y_max = map(int, box)
        # Crop and save each detected region with padding
        class_name = names[int(class_ids[i])]
        print(class_name)
        print(confidences[i])

        if class_name == 'teeth' and confidences[i] > 0.7:
            image = crop_with_padding(image, x_min, y_min, x_max, y_max, padding=50)
            confidence = confidences[i]

    if confidence < 0.7:
        os.remove(original_image_path)
        return None

    # Save the processed image
    processed_image_path = original_image_path.replace('originals', 'cropped')

    # Ensure the directory for the processed image exists
    os.makedirs(os.path.dirname(processed_image_path), exist_ok=True)

    # Save the image
    cv2.imwrite(processed_image_path, image)

    try:
        os.remove(original_image_path)
        print(f"Original image '{original_image_path}' deleted successfully.")
    except OSError as e:
        print(f"Error deleting original image: {e}")
    return processed_image_path
    ##, class_name, confidence


def crop_with_padding(image, x_min, y_min, x_max, y_max, padding=20):
    # Ensure padding does not exceed the image dimensions
    height, width, _ = image.shape
    x_min_padded = max(0, x_min - padding)
    y_min_padded = max(0, y_min - padding)
    x_max_padded = min(width, x_max + padding)
    y_max_padded = min(height, y_max + padding)

    # Adjust dimensions to ensure even widths and heights
    width_crop = x_max_padded - x_min_padded
    height_crop = y_max_padded - y_min_padded

    if width_crop % 2 != 0:
        x_max_padded -= 1
    if height_crop % 2 != 0:
        y_max_padded -= 1

    # Crop the region of interest (ROI)
    cropped_image = image[y_min_padded:y_max_padded, x_min_padded:x_max_padded]
    return cropped_image


# ///////////////////////////////////////////////////////////////////////////////////


def get_class_name_report(c_name, langId):
    if c_name == 'MGI1' or c_name == 'MGI2':
        return 'Mild gingivitis' if langId == 2 else 'التهاب اللثة الخفيف'
    if c_name == 'MGI3':
        return 'Moderate gingivitis' if langId == 2 else 'التهاب اللثة المتوسط'
    elif c_name == 'MGI4':
        return 'Severe gingivitis' if langId == 2 else 'التهاب اللثة الشديد'
    else:
        return c_name


def get_class_name_labeling(c_name):
    if c_name == 'MGI1' or c_name == 'MGI2':
        return 'Mild'
    if c_name == 'MGI3':
        return 'Moderate'
    elif c_name == 'MGI4':
        return 'Severe'
    else:
        return c_name


def process_image_model(original_image_path, target_class_names=['MGI1', 'MGI2', 'MGI3', 'MGI4']):
    cropped_image_path = detect_mouth_image_model(original_image_path)

    if cropped_image_path is None:
        return None, None
    else:
        # confidence_threshold = 0.70
        # Load YOLOv8 model
        model = YOLO('model/best.pt')
        results = model(cropped_image_path)  # Run inference
        # Access the first result
        result = results[0]
        # Read the original image
        img = cv2.imread(cropped_image_path)
        # List to store detections
        detections = []

        names = result.names
        # Check if there are any detections
        if result.boxes is not None:
            # for box in result.boxes:
            for i, box in enumerate(result.boxes):
                # Extract bounding box coordinates
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                # Extract confidence and class ID
                confidence = float(box.conf[0])
                class_id = int(box.cls[0])
                # Get class name from the model's metadata
                class_name = result.names[class_id]
                index = int(i) + 1

                # Filter by target class (if specified)
                if target_class_names is None or class_name in target_class_names:
                    # Append detection info to the list
                    if confidence > confidence_threshold:
                        detections.append({"class_name": class_name, "confidence": confidence, "index": index,
                                           "bbox": [x1, y1, x2, y2]})

                        # Draw bounding box and label
                        # cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        # cv2.putText(img, f"{class_name} {confidence:.2f}", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
                        # cv2.putText(img, f"{index}", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        img = extract_and_link_circular_sorted(img, detections=detections)
        # img = extract_and_link_circular_sorted_avoid_overlap(img, detections=detections)

        # Save the processed image
        processed_image_path = cropped_image_path.replace('cropped', 'processed')

        # Ensure the directory for the processed image exists
        os.makedirs(os.path.dirname(processed_image_path), exist_ok=True)

        # Save the image
        cv2.imwrite(processed_image_path, img)
        try:
            os.remove(cropped_image_path)
            print(f"Original image '{cropped_image_path}' deleted successfully.")
        except OSError as e:
            print(f"Error deleting original image: {e}")
        # Return both the processed image path and detections
        # Print detections and their details
        for detection in detections:
            print(f"Class: {detection['class_name']}")
            print(f"Confidence: {detection['confidence']:.2f}")
            print(f"Bounding Box: {detection['bbox']}")
            print("-" * 20)

        return processed_image_path, detections


# ////////////////////////////////////////////////////////////////////////////////////////////////////////////////

def get_font_path():
    return os.path.join(settings.MEDIA_ROOT, 'fonts', 'Poppins-SemiBold.ttf')


def put_arabic_text(canvas, text, text_point, font_scale=0.7, font_thickness=2):
    try:
        # Load the font using matplotlib
        font_properties = font_manager.FontProperties(fname=get_font_path())
        font_path = font_properties.get_file()

        # Reshape Arabic text for proper display
        reshaped_text = arabic_reshaper.reshape(text)
        bidi_text = get_display(reshaped_text)

        # Draw the text using cv2.FONT_HERSHEY_SIMPLEX as a fallback
        cv2.putText(
            canvas,
            bidi_text,
            text_point,
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (0, 0, 0),  # Black color
            font_thickness,
            cv2.LINE_AA
        )

    except Exception as e:
        print(f"Error putting Arabic text: {e}")

    return canvas


# # ////////////////////////////////////////////////////////////////////////////////////////////////////////////////
#

def extract_and_link_circular_sorted(img, detections, padding=5, scale_factor= scale_factor_const, distance_factor= distance_factor_const):
    img_height, img_width, _ = img.shape
    num_detections = len(detections)
    if num_detections == 0:
        return img

    # Compute canvas size based on image size
    max_region_dim = max(img_width, img_height) * scale_factor
    min_radius = 100  # Minimum radius for spacing
    radius = max(max_region_dim, min_radius) * distance_factor
    canvas_size = int(radius * 2)

    # Create white canvas
    canvas = np.ones((canvas_size, canvas_size, 3), dtype=np.uint8) * 255

    # Place the original image at the center of the canvas
    center_x = canvas_size // 2
    center_y = canvas_size // 2
    canvas[center_y - img_height // 2:center_y + img_height // 2,
    center_x - img_width // 2:center_x + img_width // 2] = img

    # Sorting detections for better quadrant placement
    sorted_detections = sorted(
        detections,
        key=lambda d: (d["bbox"][1] + d["bbox"][3]) / 2 - img_height // 2
    )

    for i, detection in enumerate(sorted_detections):
        x1, y1, x2, y2 = detection["bbox"]
        index = int(i) + 1

        # Crop and resize the detected region
        x1_pad = max(x1 - padding, 0)
        y1_pad = max(y1 - padding, 0)
        x2_pad = min(x2 + padding, img_width)
        y2_pad = min(y2 + padding, img_height)

        extracted_region = img[y1_pad:y2_pad, x1_pad:x2_pad]
        if extracted_region.size == 0:
            continue

        resized_region = cv2.resize(
            extracted_region, None, fx=scale_factor, fy=scale_factor,
            interpolation=cv2.INTER_LINEAR
        )
        region_height, region_width = resized_region.shape[:2]

        # Calculate polar coordinates for circular placement
        bbox_center_x = (x1 + x2) // 2
        bbox_center_y = (y1 + y2) // 2
        dx = bbox_center_x - img_width // 2
        dy = bbox_center_y - img_height // 2

        # Calculate angle and distance
        angle = np.arctan2(dy, dx)
        distance = radius * 0.50  # Adjust circular distance from the center
        # distance = radius * 0.45  # Adjust circular distance from the center

        # Convert polar coordinates to Cartesian
        x = int(center_x + distance * np.cos(angle) - region_width // 2)
        y = int(center_y + distance * np.sin(angle) - region_height // 2)

        # Ensure placement within canvas bounds
        x = max(0, min(x, canvas_size - region_width))
        y = max(0, min(y, canvas_size - region_height))

        # Place the region on the canvas
        canvas[y:y + region_height, x:x + region_width] = resized_region

        # Draw connection line
        cv2.line(
            canvas,
            (center_x + dx, center_y + dy),
            (x + region_width // 2, y + region_height // 2),
            (88, 40, 7),  # BGR format for #072858
            1
        )
        index_point = (center_x + dx, center_y + dy + 10)  # Offset to avoid overlap with the line
        cv2.putText(
            canvas, f"{index}",
            index_point, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2
        )

        text_point = (x, y + region_height + 20)  # Offset to ensure space below the image
        c_name = get_class_name_labeling(detection['class_name'])

        cv2.putText(
            canvas, f"{c_name} ({detection['confidence']:.2f})",
            text_point, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2
        )

    # Auto-crop to reduce canvas size
    gray_canvas = cv2.cvtColor(canvas, cv2.COLOR_BGR2GRAY)
    _, thresh = cv2.threshold(gray_canvas, 254, 255, cv2.THRESH_BINARY_INV)
    x, y, w, h = cv2.boundingRect(thresh)
    padding = 10

    # Calculate padded coordinates while ensuring boundaries
    x = max(0, x - padding)
    y = max(0, y - padding)
    w = min(canvas.shape[1] - x, w + 2 * padding)
    h = min(canvas.shape[0] - y, h + 2 * padding)
    # cropped_canvas = canvas[y:y + h , x:x + w ]
    cropped_canvas = canvas[y:y + h, x:x + w]

    return cropped_canvas

# ////////////////////////////////////////////////////////////////////////////////////////////////////////////////////

def get_report(detections, languageId):
    if detections is not None and len(detections) > 0:
        report = {}
        # for detection in detections:
        for i, detection in enumerate(detections):
            class_name = detection["class_name"]
            if class_name not in report:
                report[class_name] = {"count": 0, "indices": [], "confidences": []}

            report[class_name]["count"] += 1
            report[class_name]["indices"].append(i + 1)
            report[class_name]["confidences"].append(detection["confidence"])

        # Build the full report as one string
        lbl_health_report = 'تقرير صحة الأسنان'

        # full_report = "Dental Health Report:\n"
        full_report = ""
        for class_name, details in report.items():
            count = details["count"]
            indices = ", ".join(map(str, details["indices"]))
            avg_confidence = sum(details["confidences"]) / len(details["confidences"])
            max_confidence = max(details["confidences"])

            lbl_detected_class = 'Detected Status: ' if languageId == 2 else 'الحالة المكتشفة: '
            lbl_detected = 'Detected ' if languageId == 2 else 'تم إكتشاف'
            lbl_at_points = 'times in points' if languageId == 2 else 'مرة في النقاط'
            lbl_avg_conf = 'Average confidence' if languageId == 2 else 'متوسط الثقة:'
            lbl_max_conf = 'Highest level of confidence' if languageId == 2 else 'أعلى مستوى من الثقة:'

            clss_name = get_class_name_report(class_name, languageId)

            full_report += (f"\n * {lbl_detected_class} {clss_name}\n"
                            f"  - {lbl_detected} {clss_name} {count} {lbl_at_points} {indices} \n"
                            f"  - {lbl_avg_conf} {avg_confidence:.2f}\n"
                            f"  - {lbl_max_conf}  {max_confidence:.2f}\n")

        return full_report
    else:
        healthy_report = 'No infections were detected.' if languageId == 2 else 'لم يتم إكتشاف أي إلتهابات'
        return healthy_report
