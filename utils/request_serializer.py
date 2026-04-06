from abc import ABC

from rest_framework import serializers
from utils.app_constants import GnrConstants as gnr_cons


class LoginRequestSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()


class RequestSerializer(serializers.Serializer):
    userId = serializers.CharField(required=False)
    userName = serializers.CharField(required=False)
    orderBy = serializers.CharField(required=False)
    sort = serializers.CharField(required=False)
    langId = serializers.CharField(required=False, default=gnr_cons.arLang)
    search_val = serializers.CharField(required=False)
    filterFields = serializers.DictField(child=serializers.CharField(), required=False)
    body = serializers.DictField(child=serializers.CharField(), required=False)


class BaseRequestSerializer(serializers.Serializer):
    userId = serializers.CharField(required=True)
    operType = serializers.CharField(required=True)
    dataType = serializers.CharField(required=True)
    langId = serializers.CharField(required=False, default=gnr_cons.arLang)
    value = RequestSerializer(required=False)
    body = serializers.DictField(child=serializers.CharField(), required=False)


class UpdateRequestSerializer(serializers.Serializer):
    userId = serializers.CharField()
    userName = serializers.CharField(required=False)
    devType = serializers.CharField(required=False)
    langId = serializers.CharField(required=False, default=gnr_cons.arLang)
    orderBy = serializers.CharField(required=False)
    sort = serializers.CharField(required=False)
    rows_count = serializers.IntegerField(required=False, default=1000)
    search_val = serializers.CharField(required=False)
    status_flag = serializers.CharField(required=False, default='')
    filterFields = serializers.DictField(child=serializers.CharField(), required=False)
    excludeFields = serializers.DictField(child=serializers.CharField(), required=False)
