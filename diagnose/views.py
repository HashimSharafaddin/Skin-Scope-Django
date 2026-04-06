import logging
import os

from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.conf import settings
from typing import Optional

from diagnose.models import LabeledImage
from diagnose.processing import get_skin_report, predict_from_image_path, skin_class_display_name
from diagnose_reports.models import DiagnoseReport
from diagnose_reports.serializers import SaveDiagnoseReportSerializer, DiagnoseHistoryListSerializer
from users.authentication import BearerTokenAuthentication
from utils.request_serializer import BaseRequestSerializer, UpdateRequestSerializer, RequestSerializer
from utils.response_handler import get_response
from utils.app_constants import ErrorNumbers as err_num
from utils.media_urls import build_media_absolute_url, normalize_media_relative_path

logger = logging.getLogger(__name__)


def _detections_for_api(detections, language_id: int):
    """
    Legacy shape for clients: class_name is localized (AR or EN), label is always English (model class).
    language_id: 1 = Arabic class_name, 2 = English class_name (same as label).
    """
    if not detections:
        return []
    out = []
    for i, d in enumerate(detections):
        label_en = d.get("label")
        out.append(
            {
                "class_name": skin_class_display_name(label_en, language_id),
                "label": label_en,
                "confidence": d.get("confidence"),
                "index": i + 1,
                "bbox": d.get("bbox"),
                "model": d.get("model"),
            }
        )
    return out


# Create your views here.

@csrf_exempt
@api_view(['POST'])
@authentication_classes([BearerTokenAuthentication])
@permission_classes([IsAuthenticated])
def process_image(request):
    form_data = request.data
    image_file = request.FILES.get('image')
    lngID = int(form_data.get('languageID', 1))
    user = request.user
    try:
        if not image_file:
            return Response(get_response(err_msg='No image file provided', err_no=105), status=status.HTTP_200_OK)
        if not user.is_active:
            return Response(get_response(err_msg='user not active', err_no=err_num.user_not_active))

        # Save the original image
        labeled_image = LabeledImage.objects.create(original_image=image_file)
        original_image_path = os.path.join(settings.MEDIA_ROOT, str(labeled_image.original_image))

        result = predict_from_image_path(original_image_path, language_id=lngID)
        raw_detections = result.get("detections") or []
        detections = _detections_for_api(raw_detections, lngID)
        # Store English labels in DB so history does not depend on request language
        detections_for_db = _detections_for_api(raw_detections, 2)
        processed_basename = result.get("processed_image_basename") or (
            os.path.basename(result["processed_image_path"]) if result.get("processed_image_path") else ""
        )
        processed_image_public_url = build_media_absolute_url(request, processed_basename)
        image_path_for_db = normalize_media_relative_path(processed_basename)

        detections_count = len(detections)
        errMsg = ''
        errNo = 0
        processed_data = {}

        report_ar = get_skin_report(raw_detections, 1)
        report_en = get_skin_report(raw_detections, 2)
        # Same language as request (predict_from_image_path was called with language_id=lngID)
        status_report_user_lang = result.get("status_report", report_ar if lngID == 1 else report_en)

        if detections_count == 0:
            errMsg = 'healthy'
            processed_data = {
                'status': '1',
                'statusReport': status_report_user_lang,
                'processed_image_url': processed_image_public_url,
                'detections': detections}
        else:
            errMsg = 'Results detected'
            processed_data = {
                'status': '0',
                'statusReport': status_report_user_lang,
                'processed_image_url': processed_image_public_url,
                'detections': detections}

        report_pk: Optional[int] = None
        if errNo == 0:     # save the result with related user into table
            data = {
                'reportDetections': detections_for_db,
                'reportText': report_ar,
                'reportTextEng': report_en,
                'isHealthy': detections_count == 0,
                'imagePath': image_path_for_db,
                'userId': str(user.id)
            }
            report_pk = save_report(data)
            if report_pk is not None:
                processed_data['historyId'] = report_pk

        return Response(get_response(
            err_msg=errMsg,
            err_no=errNo,
            data=processed_data),
            status=status.HTTP_200_OK)

    except Exception as e:
        return Response(get_response(err_msg=str(e), err_no=err_num.exception_error_no))


def save_report(myData) -> Optional[int]:
    """Persist diagnose report; returns new row primary key or None on failure."""
    serializer = SaveDiagnoseReportSerializer(data=myData)
    try:
        if serializer.is_valid():
            try:
                instance = serializer.save()
                return int(instance.pk)
            except Exception as e:
                logger.exception("save_report: save failed: %s", e)
                return None
        logger.warning("save_report: invalid serializer: %s", serializer.errors)
        return None
    except Exception as e:
        logger.exception("save_report: %s", e)
        return None


# /////////////////////////////////////////////////////////////////////

@api_view(['POST'])
@authentication_classes([BearerTokenAuthentication])
@permission_classes([IsAuthenticated])
def get_uploads_history_list(request):
    my_request = RequestSerializer(data=request.data['Value'])
    try:
        if my_request.is_valid():
            try:
                user = request.user
                if not user.is_active:
                    return Response(get_response(err_msg='user not active', err_no=err_num.user_not_active))

                list_name = 'uploadsHistoryList'
                objectsDataList = DiagnoseReport.objects.filter(createdUser=user).order_by('-id')
                result_length = len(objectsDataList)

                serializer = DiagnoseHistoryListSerializer(
                    objectsDataList, many=True, context={'request': request}
                )
                response_data_list = {list_name: serializer.data}
                if serializer.data:
                    response = get_response(err_msg='', err_no=0, lang_id=1,
                                           data=response_data_list, result_count=result_length)
                    return Response(response)
                else:
                    response = get_response(err_msg='', err_no=err_num.no_data_error_no)
                    return Response(response)

            except Exception as e:
                response = get_response(err_msg=str(e), err_no=err_num.exception_error_no)
                return Response(response)

    except Exception as e:
        return Response(get_response(err_msg=str(e), err_no=err_num.exception_error_no))

# /////////////////////////////////////////////////////////////////////


@api_view(['POST'])
@authentication_classes([BearerTokenAuthentication])
@permission_classes([IsAuthenticated])
def delete_history_item(request):
    my_request = RequestSerializer(data=request.data['Value'])
    try:
        if my_request.is_valid():
            try:
                user = request.user
                if not user.is_active:
                    return Response(get_response(err_msg='user not active', err_no=err_num.user_not_active))

                if my_request['body'] is None:
                    response = get_response(err_msg='no body', err_no=err_num.exception_error_no, lang_id=1)
                    return Response(data=response, status=status.HTTP_200_OK)
                else:
                    request_body = my_request.validated_data.get('body', None)

                if request_body['historyId'] is None:
                    return Response(get_response(err_msg='historyId is required', err_no=err_num.field_required_error_no))
                else:
                    historyId = request_body['historyId']

                try:
                    report = DiagnoseReport.objects.get(id=historyId, createdUser=user)
                    report.delete()
                    response = get_response(err_msg='Success', err_no=0, lang_id=1)
                    return Response(response)
                except DiagnoseReport.DoesNotExist:
                    response = get_response(err_msg='', err_no=err_num.no_data_error_no)
                    return Response(response)

            except Exception as e:
                response = get_response(err_msg=str(e), err_no=err_num.exception_error_no)
                return Response(response)

    except Exception as e:
        return Response(get_response(err_msg=str(e), err_no=err_num.exception_error_no))


# /////////////////////////////////////////////////////////////////////


@api_view(['POST'])
@authentication_classes([BearerTokenAuthentication])
@permission_classes([IsAuthenticated])
def set_report_rating(request):
    """Set rating for a diagnose report. User can only rate their own reports."""
    my_request = RequestSerializer(data=request.data['Value'])
    try:
        if not my_request.is_valid():
            return Response(get_response(err_msg='not valid request', err_no=err_num.exception_error_no))
        try:
            user = request.user
            if not user.is_active:
                return Response(get_response(err_msg='user not active', err_no=err_num.user_not_active))

            body = my_request.validated_data.get('body') or {}
            history_id = body.get('historyId')
            rating = body.get('rating')

            if history_id is None:
                return Response(get_response(err_msg='historyId is required', err_no=err_num.field_required_error_no))
            if rating is None:
                return Response(get_response(err_msg='rating is required', err_no=err_num.field_required_error_no))

            try:
                rating_float = float(rating)
            except (TypeError, ValueError):
                return Response(get_response(err_msg='rating must be a number', err_no=err_num.exception_error_no))

            if not (0 <= rating_float <= 5):
                return Response(get_response(err_msg='rating must be between 0 and 5', err_no=err_num.exception_error_no))

            try:
                report = DiagnoseReport.objects.get(id=history_id, createdUser=user)
            except DiagnoseReport.DoesNotExist:
                return Response(get_response(err_msg='Report not found', err_no=err_num.no_data_error_no))

            report.rating = rating_float
            report.save(update_fields=['rating'])
            response = get_response(err_msg='Success', err_no=0, data={'rating': report.rating})
            return Response(response)

        except Exception as e:
            return Response(get_response(err_msg=str(e), err_no=err_num.exception_error_no))
    except Exception as e:
        return Response(get_response(err_msg=str(e), err_no=err_num.exception_error_no))
