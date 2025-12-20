import os

from rest_framework.exceptions import ValidationError


def validate_img_file_extension(value):
    ext = os.path.splitext(value.name)[1]  # Get file extension
    valid_extensions = ['.jpg', '.jpeg', '.png']
    if ext.lower() not in valid_extensions:
        raise ValidationError('Only JPG and PNG files are allowed.')



