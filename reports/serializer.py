from rest_framework import serializers
from reports.models import UploadReport
from users.models import CustomUser
from util.base_serializer import MyBaseSerializer


class SaveReportSerializer(serializers.ModelSerializer):
    userId = serializers.SerializerMethodField()

    class Meta:
        model = UploadReport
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
            raise serializers.ValidationError({"reportDetections": "mobile is required."})
        elif self.initial_data.get('reportText') is None:
            raise serializers.ValidationError({"reportText": "reportText is required."})
        return attrs


##############################################

class UploadHistoryListSerializer(MyBaseSerializer):
    date = serializers.SerializerMethodField()
    time = serializers.SerializerMethodField()

    class Meta:
        model = UploadReport
        fields = [
            'id',
            'reportDetections',
            'reportText',
            'reportTextEng',
            'isHealthy',
            'imagePath',
            'createdUser',
            'date',
            'time',
        ]

    def get_date(self, obj):
        return obj.createDate.date()

    def get_time(self, obj):
        return obj.createDate.strftime('%H:%M')


##############################################

