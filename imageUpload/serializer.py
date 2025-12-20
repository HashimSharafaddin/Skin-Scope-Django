from abc import ABC
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
import base64
from rest_framework import serializers


class ImageUploadSerializer(serializers.ModelSerializer):
    image = serializers.CharField(write_only=True, required=False)  # Base64 image as input
    userId = serializers.CharField(required=True)  # 1 for new, 0 for update


    def create(self, validated_data):
        validated_data.pop('updated_by', None)
        validated_data['created_by'] = User.objects.filter(id=self.initial_data.get('userId')).first()

        image_base64 = validated_data.pop('image', None)
        if image_base64:
            validated_data['image_url1'] = self._get_image_from_base64(image_base64)

        validated_data['cat_code'] = self.initial_data.get('cat_code')
        return super().create(validated_data)

    def update(self, instance, validated_data):

        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        image_base64 = validated_data.pop('image', None)

        if image_base64:
            validated_data['image_url1'] = self._get_image_from_base64(image_base64)

        return super().update(instance, validated_data)
        # return instance

    def _get_image_from_base64(self, image_base64):
        format, imgstr = image_base64.split(';base64,')  # Get format and base64 content
        ext = format.split('/')[-1]  # Extract file extension (jpg, png, etc.)
        return ContentFile(base64.b64decode(imgstr), name=f'temp.{ext}')



