import os
import uuid

from django.contrib.auth import authenticate
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated

from users.models import CustomUser, create_token_for_user
from users.serializers import RegisterCustomUserSerializer, EditUserDataSerializer
from users.authentication import BearerTokenAuthentication
from utils.request_serializer import RequestSerializer
from utils.response_handler import get_response
from utils.app_constants import ErrorNumbers as err_num


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def register_user(request):
    # baseRequest = RequestSerializer(data=request.data['Value'])
    request_serializer = RequestSerializer(data=request.data['Value'])

    if not request_serializer.is_valid():
        response = get_response(err_msg='not valid request', err_no=err_num.exception_error_no, lang_id=1)
        return Response(data=response, status=status.HTTP_200_OK)

    if request_serializer['body'] is None:
        response = get_response(err_msg='no body', err_no=err_num.exception_error_no, lang_id=1)
        return Response(data=response, status=status.HTTP_200_OK)

    else:
        request_body = request_serializer.validated_data.get('body', None)
        serializer = RegisterCustomUserSerializer(data=request_body)
        try:
            if serializer.is_valid():
                try:
                    saved_object = serializer.save()  # This returns the saved model instance
                    token = create_token_for_user(saved_object)
                    user_data = getUserDataList(user=saved_object, token=token)

                    response = get_response(err_msg='', err_no=0, data=user_data)
                    return Response(data=response, status=status.HTTP_200_OK)

                except Exception as e:
                    response = get_response(err_msg=str(e), err_no=err_num.exception_error_no)
                    return Response(data=response, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response(get_response(err_msg=str(serializer.errors), err_no=err_num.exception_error_no))
        except Exception as e:
            if request_serializer.is_valid():
                return Response(get_response(err_msg=str(e), err_no=err_num.exception_error_no))


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def check_login(request):
    request_serializer = RequestSerializer(data=request.data['Value'])
    new_error = ''

    try:
        if request_serializer.is_valid():
            request_value = request_serializer.validated_data.get('body', None)
            username = request_value['username']
            password = request_value['password']

            try:
                user = authenticate(request, username=username, password=password)
                if isinstance(user, CustomUser):
                    token = create_token_for_user(user)  # new token on each login (invalidates previous)
                    user_data_list = getUserDataList(user=user, token=token)

                    return Response(get_response(
                        err_msg='',
                        err_no=0,
                        data=user_data_list),
                        status=status.HTTP_200_OK)
                else:
                    return Response(get_response(new_error, err_num.invalid_credentials), status=status.HTTP_200_OK)

            except Exception as e:
                return Response(get_response(str(e), err_num.exception_error_no))

        else:
            for field_name, field_errors in request_serializer.errors.items():
                return Response(get_response(field_name, err_num.field_required_error_no))

    except Exception as e:
        return Response(get_response(str(e), err_num.exception_error_no))


def getUserDataList(user, token=None):
    data = {
        'id': str(user.id),
        'name': user.name,
        'email': user.email,
        'age': user.age,
        'profile_image': getattr(user, 'profile_image', '') or '',
    }
    if token is not None:
        data['token'] = token
    return {'user_data': data}


########################################################################################


@api_view(['POST'])
@authentication_classes([BearerTokenAuthentication])
@permission_classes([IsAuthenticated])
def upload_profile_image(request):
    """Multipart upload: field `image`. Saves under MEDIA_ROOT/userImages/ and updates user.profile_image."""
    try:
        f = request.FILES.get('image')
        if not f:
            return Response(
                get_response(err_msg='No image file provided', err_no=err_num.field_required_error_no),
                status=status.HTTP_200_OK,
            )
        user = request.user
        if not user.is_active:
            return Response(get_response(err_msg='user not active', err_no=err_num.user_not_active))

        ext = os.path.splitext(getattr(f, 'name', '') or '')[1].lower()
        if ext not in ('.jpg', '.jpeg', '.png', '.webp', '.gif'):
            ext = '.jpg'
        safe_name = f'{uuid.uuid4().hex}{ext}'
        rel_path = os.path.join('userImages', safe_name).replace('\\', '/')
        dest_dir = os.path.join(settings.MEDIA_ROOT, 'userImages')
        os.makedirs(dest_dir, exist_ok=True)
        dest_path = os.path.join(dest_dir, safe_name)

        with open(dest_path, 'wb+') as out:
            for chunk in f.chunks():
                out.write(chunk)

        old = (getattr(user, 'profile_image', '') or '').strip()
        if old:
            try:
                old_abs = os.path.join(settings.MEDIA_ROOT, old.replace('/', os.sep))
                if os.path.isfile(old_abs):
                    os.remove(old_abs)
            except OSError:
                pass

        user.profile_image = rel_path
        user.save(update_fields=['profile_image'])

        return Response(
            get_response(err_msg='Success', err_no=0, data=getUserDataList(user=user)),
            status=status.HTTP_200_OK,
        )
    except Exception as e:
        return Response(get_response(err_msg=str(e), err_no=err_num.exception_error_no))


@api_view(['POST'])
@authentication_classes([BearerTokenAuthentication])
@permission_classes([IsAuthenticated])
def edit_user_data(request):
    request_serializer = RequestSerializer(data=request.data['Value'])

    if not request_serializer.is_valid():
        response = get_response(err_msg='not valid request', err_no=err_num.exception_error_no, lang_id=1)
        return Response(data=response, status=status.HTTP_200_OK)

    if request_serializer['body'] is None:
        response = get_response(err_msg='no body', err_no=err_num.exception_error_no, lang_id=1)
        return Response(data=response, status=status.HTTP_200_OK)
    else:
        request_body = dict(request_serializer.validated_data.get('body') or {})
        # User is identified by Bearer token; enforce userId matches authenticated user
        request_body['userId'] = str(request.user.id)
        user_instance = request.user

        serializer = EditUserDataSerializer(instance=user_instance, data=request_body, partial=True)

        try:
            if serializer.is_valid():
                try:
                    saved_object = serializer.save()
                    user_data = getUserDataList(user=saved_object)

                    response = get_response(err_msg='', err_no=0, data=user_data)
                    return Response(data=response, status=status.HTTP_200_OK)

                except Exception as e:
                    response = get_response(err_msg=str(e), err_no=err_num.exception_error_no)
                    return Response(data=response, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response(get_response(err_msg=str(serializer.errors), err_no=err_num.exception_error_no))
        except Exception as e:
            if request_serializer.is_valid():
                return Response(get_response(err_msg=str(e), err_no=err_num.exception_error_no))
