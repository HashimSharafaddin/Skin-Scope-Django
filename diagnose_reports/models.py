import logging
import os

from django.conf import settings

logger = logging.getLogger(__name__)
from django.db import models


# Create your models here.
from users.models import CustomUser


class DiagnoseReport(models.Model):
    id = models.AutoField(primary_key=True)
    reportDetections = models.JSONField(db_column='report_detections', blank=True, null=True)
    reportText = models.TextField(blank=True, null=True)
    reportTextEng = models.TextField(blank=True, null=True)
    isHealthy = models.BooleanField(default=True)
    imagePath = models.TextField(blank=True, null=True)
    rating = models.FloatField(null=True, blank=True)
    createDate = models.DateTimeField(auto_now_add=True, editable=False)
    createdUser = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, to_field='id',
                                    blank=True, null=True, related_name='diagnose_report_user_set', )

    def __str__(self):
        return f"{self.createdUser}_{self.id}"

    class Meta:
        db_table = 'diagnose_report'

    def delete(self, *args, **kwargs):
        if self.imagePath:
            i_path = os.path.join(settings.MEDIA_ROOT, self.imagePath.lstrip('/'))
            if os.path.exists(i_path):
                try:
                    os.remove(i_path)
                except Exception as e:
                    logger.warning("Error deleting file %s: %s", i_path, e)
        super().delete(*args, **kwargs)