from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from users.models import CustomUser
from users.serializer import RegisterCustomUserSerializer, EditUserDataSerializer
from util.request_serializer import RequestSerializer
from util.response_handler import getResponse
from util.app_constants import ErrorNumbers as errNum


@api_view(['POST'])
def register_user(request):
    # baseRequest = RequestSerializer(data=request.data['Value'])
    request_serializer = RequestSerializer(data=request.data['Value'])

    if not request_serializer.is_valid():
        response = getResponse(err_msg='not valid request', err_no=errNum.exception_error_no, lang_id=1)
        return Response(data=response, status=status.HTTP_200_OK)

    if request_serializer['body'] is None:
        response = getResponse(err_msg='no body', err_no=errNum.exception_error_no, lang_id=1)
        return Response(data=response, status=status.HTTP_200_OK)

    else:
        request_body = request_serializer.validated_data.get('body', None)
        serializer = RegisterCustomUserSerializer(data=request_body)
        try:
            if serializer.is_valid():
                try:
                    saved_object = serializer.save()  # This returns the saved model instance

                    user_data = getUserDataList(user=saved_object)

                    response = getResponse(err_msg='', err_no=0, data=user_data)
                    return Response(data=response, status=status.HTTP_200_OK)

                except Exception as e:
                    response = getResponse(err_msg=str(e), err_no=errNum.exception_error_no)
                    return Response(data=response, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response(getResponse(err_msg=str(serializer.errors), err_no=errNum.exception_error_no))
        except Exception as e:
            if request_serializer.is_valid():
                return Response(getResponse(err_msg=str(e), err_no=errNum.exception_error_no))


@api_view(['POST'])
def check_login(request):
    request_serializer = RequestSerializer(data=request.data['Value'])
    new_error = ''

    try:
        if request_serializer.is_valid():
            request_value = request_serializer.validated_data.get('body', None)
            username = request_value['username']
            password = request_value['password']

            try:
                user = authenticate(request, mobile=username, password=password)
                if isinstance(user, CustomUser):
                    user_data_list = getUserDataList(user=user)

                    return Response(getResponse(
                        err_msg='',
                        err_no=0,
                        data=user_data_list),
                        status=status.HTTP_200_OK)
                else:
                    return Response(getResponse(new_error, errNum.invalid_credentials), status=status.HTTP_200_OK)

            except Exception as e:
                return Response(getResponse(str(e), errNum.exception_error_no))

        else:
            for field_name, field_errors in request_serializer.errors.items():
                return Response(getResponse(field_name, errNum.field_required_error_no))

    except Exception as e:
        return Response(getResponse(str(e), errNum.exception_error_no))


def getUserDataList(user):
    return {
        'user_data': {
            'id': str(user.id),
            'name': f"{user.first_name} {user.last_name}",
            'email': user.email,
            'mobile': user.mobile,
        }
    }


########################################################################################


@api_view(['POST'])
def edit_user_data(request):
    request_serializer = RequestSerializer(data=request.data['Value'])

    if not request_serializer.is_valid():
        response = getResponse(err_msg='not valid request', err_no=errNum.exception_error_no, lang_id=1)
        return Response(data=response, status=status.HTTP_200_OK)

    if request_serializer['body'] is None:
        response = getResponse(err_msg='no body', err_no=errNum.exception_error_no, lang_id=1)
        return Response(data=response, status=status.HTTP_200_OK)
    else:
        request_body = request_serializer.validated_data.get('body', None)


        user_id = request_body.get('userId')
        try:
            user_instance = CustomUser.objects.get(id=user_id)
        except CustomUser.DoesNotExist:
            return Response(getResponse(err_msg='User does not exist', err_no=errNum.exception_error_no))

        serializer = EditUserDataSerializer(instance=user_instance, data=request_body, partial=True)

        try:

            if serializer.is_valid():
                try:
                    saved_object = serializer.save()  # This returns the saved model instance
                    user_data = getUserDataList(user=saved_object)

                    response = getResponse(err_msg='', err_no=0, data=user_data)
                    return Response(data=response, status=status.HTTP_200_OK)

                except Exception as e:
                    response = getResponse(err_msg=str(e), err_no=errNum.exception_error_no)
                    return Response(data=response, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response(getResponse(err_msg=str(serializer.errors), err_no=errNum.exception_error_no))
        except Exception as e:
            if request_serializer.is_valid():
                return Response(getResponse(err_msg=str(e), err_no=errNum.exception_error_no))
