from django.db import models


class LabeledImage(models.Model):
    original_image = models.ImageField(upload_to='uploads/originals/')
    labeled_image = models.ImageField(upload_to='uploads/labeled/', null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image {self.id} - Uploaded at {self.uploaded_at}"







