from django.contrib.auth.hashers import make_password, check_password
from rest_framework import serializers

from users.models import CustomUser


class RegisterCustomUserSerializer(serializers.ModelSerializer):
    age = serializers.IntegerField(min_value=1, max_value=150)

    class Meta:
        model = CustomUser
        fields = [
            'email',
            'name',
            'age',
            'password',
        ]

    def create(self, validated_data):
        validated_data.pop('id', None)
        validated_data['password'] = make_password(self.initial_data.get('password'))

        return super().create(validated_data)

    def save(self, **kwargs):
        return self.create(self.validated_data)

    def validate(self, attrs):
        if not (self.initial_data.get('email') or (attrs.get('email') or '').strip()):
            raise serializers.ValidationError({"email": "email is required."})
        if self.initial_data.get('password') is None:
            raise serializers.ValidationError({"password": "password is required."})
        elif self.initial_data.get('name') is None:
            raise serializers.ValidationError({"name": "name is required."})
        elif self.initial_data.get('age') is None:
            raise serializers.ValidationError({"age": "age is required."})

        if CustomUser.objects.filter(email=attrs.get('email')).exists():
            raise serializers.ValidationError({"email": "User with this email already exists."})
        return attrs


class EditUserDataSerializer(serializers.ModelSerializer):
    userId = serializers.CharField(required=True)
    email = serializers.EmailField(required=False)  # Optional
    name = serializers.CharField(required=False)
    age = serializers.IntegerField(required=False, min_value=1, max_value=150)
    current_password = serializers.CharField(write_only=True, required=False)
    new_password = serializers.CharField(write_only=True, required=False, min_length=6)

    class Meta:
        model = CustomUser
        fields = [
            'email',
            'name',
            'age',
            'current_password',
            'new_password',
            'userId'
        ]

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
            user_exists = CustomUser.objects.filter(id=userId).exists()
            if not user_exists:
                raise serializers.ValidationError({"error": "User does not exist"})
        else:
            raise serializers.ValidationError({"error": "userId is required"})

        if new_password:
            if not current_password:
                raise serializers.ValidationError({"current_password": "Current password is required to change the password."})

            if not self.instance.check_password(current_password):
                raise serializers.ValidationError({"current_password": "Current password is incorrect."})

        return data

    def update(self, instance, validated_data):
        if 'new_password' in validated_data:
            instance.password = make_password(validated_data.pop('new_password'))
        validated_data.pop('userId', None)
        validated_data.pop('current_password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        return super().update(instance, validated_data)

    def save(self, **kwargs):
        user_id = self.validated_data.get('userId')
        try:
            instance = CustomUser.objects.get(id=user_id)
            self.instance = instance
            return self.update(instance, self.validated_data)
        except CustomUser.DoesNotExist:
            raise serializers.ValidationError({"userId": "User with this ID does not exist."})
