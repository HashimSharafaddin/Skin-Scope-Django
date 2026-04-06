from rest_framework import serializers
from diagnose_reports.models import DiagnoseReport
from users.models import CustomUser
from utils.base_serializer import MyBaseSerializer
from utils.media_urls import build_media_absolute_url


class SaveDiagnoseReportSerializer(serializers.ModelSerializer):
    userId = serializers.SerializerMethodField()

    class Meta:
        model = DiagnoseReport
        fields = [
            'reportDetections',
            'reportText',
            'reportTextEng',
            'isHealthy',
            'imagePath',
            'userId',
        ]

    def create(self, validated_data):
        validated_data.pop('id', None)
        validated_data['reportDetections'] = self.initial_data.get('reportDetections')
        validated_data['createdUser'] = CustomUser.objects.get(id=self.initial_data.get('userId'))

        return super().create(validated_data)

    def save(self, **kwargs):
        return self.create(self.validated_data)

    def validate(self, attrs):
        if self.initial_data.get('reportDetections') is None:
            raise serializers.ValidationError({"reportDetections": "reportDetections is required."})
        elif self.initial_data.get('reportText') is None:
            raise serializers.ValidationError({"reportText": "reportText is required."})
        return attrs


##############################################

class DiagnoseHistoryListSerializer(MyBaseSerializer):
    date = serializers.SerializerMethodField()
    time = serializers.SerializerMethodField()
    imagePath = serializers.SerializerMethodField()

    class Meta:
        model = DiagnoseReport
        fields = [
            'id',
            'reportDetections',
            'reportText',
            'reportTextEng',
            'isHealthy',
            'imagePath',
            'rating',
            'createdUser',
            'date',
            'time',
        ]

    def get_imagePath(self, obj):
        request = self.context.get('request')
        if not obj.imagePath:
            return ''
        return build_media_absolute_url(request, obj.imagePath)

    def get_date(self, obj):
        return obj.createDate.date()

    def get_time(self, obj):
        return obj.createDate.strftime('%H:%M')


##############################################
