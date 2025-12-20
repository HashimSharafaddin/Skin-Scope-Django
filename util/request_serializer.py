from abc import ABC

from aiohttp import request
from rest_framework import serializers
from util.app_constants import GnrConstants as gnrCons


# //////////////////////////// Login serializers ////////////////////////////////////

class LoginRequestSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()



# //////////////////////////// read serializers ////////////////////////////////////


class RequestSerializer(serializers.Serializer):
    userId = serializers.CharField(required=False)
    userName = serializers.CharField(required=False)
    orderBy = serializers.CharField(required=False)
    sort = serializers.CharField(required=False)
    langId = serializers.CharField(required=False, default=gnrCons.arLang)
    search_val = serializers.CharField(required=False)
    filterFields = serializers.DictField(child=serializers.CharField(), required=False)
    body = serializers.DictField(child=serializers.CharField(), required=False)



class BaseRequestSerializer(serializers.Serializer):
    userId = serializers.CharField(required=True)
    operType = serializers.CharField(required=True)
    dataType = serializers.CharField(required=True)
    langId = serializers.CharField(required=False, default=gnrCons.arLang)
    value = RequestSerializer(required=False)
    body = serializers.DictField(child=serializers.CharField(), required=False)



# //////////////////////////// Insert serializers ////////////////////////////////////




# //////////////////////////// Update serializers ////////////////////////////////////

class UpdateRequestSerializer(serializers.Serializer):
    userId = serializers.CharField()
    userName = serializers.CharField(required=False)
    devType = serializers.CharField(required=False)
    langId = serializers.CharField(required=False, default=gnrCons.arLang)
    orderBy = serializers.CharField(required=False)
    sort = serializers.CharField(required=False)
    rows_count = serializers.IntegerField(required=False, default=1000)
    search_val = serializers.CharField(required=False)
    status_flag = serializers.CharField(required=False, default='')
    filterFields = serializers.DictField(child=serializers.CharField(), required=False)
    excludeFields = serializers.DictField(child=serializers.CharField(), required=False)
