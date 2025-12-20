from django.contrib.auth.hashers import make_password, check_password
from rest_framework import serializers

from users.models import CustomUser


class RegisterCustomUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = [
            'mobile',
            'email',
            'first_name',
            'last_name',
            'password',
        ]

    def create(self, validated_data):
        validated_data.pop('id', None)
        validated_data['password'] = make_password(self.initial_data.get('password'))
        validated_data['mobile'] = self.initial_data.get('mobile')

        return super().create(validated_data)

    def save(self, **kwargs):
        return self.create(self.validated_data)

    def validate(self, attrs):
        if self.initial_data.get('mobile') is None:
            raise serializers.ValidationError({"mobile": "mobile is required."})
        elif self.initial_data.get('password') is None:
            raise serializers.ValidationError({"password": "password is required."})
        elif self.initial_data.get('first_name') is None:
            raise serializers.ValidationError({"first_name": "first_name is required."})
        elif self.initial_data.get('last_name') is None:
            raise serializers.ValidationError({"last_name": "last_name is required."})

        if CustomUser.objects.filter(mobile=attrs.get('mobile')).exists():
            raise serializers.ValidationError({"mobile": "User with this mobile number already exists."})
        if CustomUser.objects.filter(email=attrs.get('email')).exists():
            raise serializers.ValidationError({"email": "User with this email already exists."})
        return attrs






class  EditUserDataSerializer(serializers.ModelSerializer):
    userId = serializers.CharField(required=True)
    mobile = serializers.CharField(required=False)  # Optional
    email = serializers.EmailField(required=False)  # Optional
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)
    current_password = serializers.CharField(write_only=True, required=False)
    new_password = serializers.CharField(write_only=True, required=False, min_length=6)

    class Meta:
        model = CustomUser
        fields = [
            'mobile',
            'email',
            'first_name',
            'last_name',
            'current_password',
            'new_password',
            'userId'
        ]

    def validate_mobile(self, value):
        if value and CustomUser.objects.filter(mobile=value).exclude(id=self.instance.id).exists():
            raise serializers.ValidationError("This mobile number is already in use.")
        return value

    def validate_email(self, value):
        """ Ensure email is unique if provided. """
        if value and CustomUser.objects.filter(email=value).exclude(id=self.instance.id).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def validate(self, data):
        userId = data.get('userId')
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        if userId:
            user_exists = CustomUser.objects.filter(id=userId).exists()  # and User.objects.filter(id=userId).is_active
            if not user_exists:
                raise serializers.ValidationError({"error": "User does not exist"})
        else:
            raise serializers.ValidationError({"error": "userId is required"})

        # Password change validation (only if new_password is provided)
        if new_password:
            if not current_password:
                raise serializers.ValidationError({"current_password": "Current password is required to change the password."})

            if not self.instance.check_password(current_password):
                raise serializers.ValidationError({"current_password": "Current password is incorrect."})

        return data

    def update(self, instance, validated_data):
        if 'new_password' in validated_data:
            instance.password = make_password(validated_data.pop('new_password'))
        validated_data.pop('userId', None)  # Remove current_password after validation
        validated_data.pop('current_password', None)  # Remove current_password after validation
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        return super().update(instance, validated_data)
        # return instance


    def save(self, **kwargs):
        user_id = self.validated_data.get('userId')  # Get user ID from validated data
        try:
            instance = CustomUser.objects.get(id=user_id)
            self.instance = instance  # Set the instance for update
            return self.update(instance, self.validated_data)
        except CustomUser.DoesNotExist:
            raise serializers.ValidationError({"userId": "User with this ID does not exist."})

    # def save(self, **kwargs):
    #     my_cat_code = self.initial_data.get('userId')
    #     try:
    #         instance = CustomUser.objects.get(id=my_cat_code)
    #         if instance:
    #             self.instance = instance  # Set the instance for update
    #             return self.update(instance, self.validated_data)
    #     except CustomUser.DoesNotExist:
    #         raise serializers.ValidationError({"id": "User  with this id does not exist."})
    #


