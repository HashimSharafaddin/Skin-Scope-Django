import os

from django.views.decorators.csrf import csrf_exempt
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.conf import settings
from imageUpload.models import LabeledImage
from imageUpload.processing import process_image_model, get_report
from reports.models import UploadReport
from reports.serializer import SaveReportSerializer, UploadHistoryListSerializer
from users.models import CustomUser
from util.request_serializer import BaseRequestSerializer, UpdateRequestSerializer, RequestSerializer
from util.response_handler import getResponse
from util.app_constants import ErrorNumbers as errNum


# Create your views here.

@csrf_exempt
@api_view(['POST'])
def process_image(request):
    form_data = request.data
    image_file = request.FILES.get('image')
    userId = form_data.get('userId')
    lngID = int(form_data.get('languageID'))
    try:
        if not image_file:
            return Response(getResponse(err_msg='No image file provided', err_no=105), status=status.HTTP_200_OK)

        if userId:
            user = CustomUser.objects.get(id=userId)
            if user is not None:
                if user.is_active != 1:
                    return Response(getResponse(err_msg='user not active', err_no=errNum.user_not_active))
            else:
                return Response(getResponse(err_msg='user not exist', err_no=errNum.user_not_found))
        else:
            return Response(getResponse(err_msg='userId is required', err_no=errNum.field_required_error_no))

        # Save the original image
        labeled_image = LabeledImage.objects.create(original_image=image_file)
        original_image_path = os.path.join(settings.MEDIA_ROOT, str(labeled_image.original_image))

        processed_image_path, detections = process_image_model(original_image_path)

        detections_count = 0
        if detections is not None:
            detections_count = len(detections)
        errMsg = ''
        errNo = 0
        processed_data = {}

        if processed_image_path is None:
            errMsg = 'يجب رفع صورة واضحة للفم'
            errNo = 5
            processed_data = None

        elif detections_count == 0:
            errMsg = 'healthy'
            processed_data = {
                'status': '1',
                'statusReport': get_report(detections, languageId=lngID),
                'processed_image_url': os.path.basename(processed_image_path),
                'detections': detections}

        elif detections_count > 0:
            errMsg = 'Results detected'
            processed_data = {
                'status': '0',
                'statusReport': get_report(detections, lngID),
                'processed_image_url': os.path.basename(processed_image_path),
                'detections': detections}


        if errNo == 0:     # save the result with related user into table
            data = {
                'reportDetections': detections,
                'reportText': get_report(detections, 1),
                'reportTextEng': get_report(detections, 2),
                'isHealthy': detections_count == 0,
                'imagePath': os.path.basename(processed_image_path),
                'userId': userId
            }
            save_report(data)

        return Response(getResponse(
            err_msg=errMsg,
            err_no=errNo,
            data=processed_data),
            status=status.HTTP_200_OK)

    except Exception as e:
        return Response(getResponse(err_msg=str(e), err_no=errNum.exception_error_no))


def save_report(myData):
    serializer = SaveReportSerializer(data=myData)
    try:
        if serializer.is_valid():
            try:
                serializer.save()
            except Exception as e:
                response = getResponse(err_msg=str(e), err_no=errNum.exception_error_no)
                return Response(data=response, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response(getResponse(err_msg=str(serializer.errors), err_no=errNum.exception_error_no))
    except Exception as e:
        return Response(getResponse(err_msg=str(e), err_no=errNum.exception_error_no))


# /////////////////////////////////////////////////////////////////////

@api_view(['POST'])
def get_uploads_history_list(request):
    my_request = RequestSerializer(data=request.data['Value'])
    try:
        if my_request.is_valid():
            try:
                userId = my_request.validated_data.get('userId', None)
                langId = my_request.validated_data.get('langId', None)

                if userId:
                    user = CustomUser.objects.get(id=userId)
                    if user is not None:
                        if user.is_active != 1:
                            return Response(getResponse(err_msg='user not active', err_no=errNum.user_not_active))
                    else:
                        return Response(getResponse(err_msg='user not exist', err_no=errNum.user_not_found))
                else:
                    return Response(getResponse(err_msg='userId is required', err_no=errNum.field_required_error_no))

                list_name = 'uploadsHistoryList'
                objectsDataList = UploadReport.objects.filter(createdUser=userId).order_by('-id')
                result_length = len(objectsDataList)

                serializer = UploadHistoryListSerializer(objectsDataList, many=True)
                response_data_list = {list_name: serializer.data}
                if serializer.data:
                    response = getResponse(err_msg='', err_no=0, lang_id=1,
                                           data=response_data_list, result_count=result_length)
                    return Response(response)
                else:
                    response = getResponse(err_msg='', err_no=errNum.no_data_error_no)
                    return Response(response)

            except Exception as e:
                response = getResponse(err_msg=str(e), err_no=errNum.exception_error_no)
                return Response(response)

    except Exception as e:
        return Response(getResponse(err_msg=str(e), err_no=errNum.exception_error_no))

# /////////////////////////////////////////////////////////////////////


@api_view(['POST'])
def delete_history_item(request):
    my_request = RequestSerializer(data=request.data['Value'])
    try:
        if my_request.is_valid():
            try:
                userId = my_request.validated_data.get('userId', None)
                if userId:
                    user = CustomUser.objects.get(id=userId)
                    if user is not None:
                        if user.is_active != 1:
                            return Response(getResponse(err_msg='user not active', err_no=errNum.user_not_active))
                    else:
                        return Response(getResponse(err_msg='user not exist', err_no=errNum.user_not_found))
                else:
                    return Response(getResponse(err_msg='userId is required', err_no=errNum.field_required_error_no))

                if my_request['body'] is None:
                    response = getResponse(err_msg='no body', err_no=errNum.exception_error_no, lang_id=1)
                    return Response(data=response, status=status.HTTP_200_OK)
                else:
                    request_body = my_request.validated_data.get('body', None)

                if request_body['historyId'] is None:
                    return Response(getResponse(err_msg='historyId is required', err_no=errNum.field_required_error_no))
                else:
                    historyId = request_body['historyId']

                try:
                    report = UploadReport.objects.get(id=historyId, createdUser=user)
                    report.delete()
                    response = getResponse(err_msg='Success', err_no=0, lang_id=1)
                    return Response(response)
                except UploadReport.DoesNotExist:
                    response = getResponse(err_msg='', err_no=errNum.no_data_error_no)
                    return Response(response)

            except Exception as e:
                response = getResponse(err_msg=str(e), err_no=errNum.exception_error_no)
                return Response(response)

    except Exception as e:
        return Response(getResponse(err_msg=str(e), err_no=errNum.exception_error_no))

