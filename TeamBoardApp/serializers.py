from rest_framework.serializers import ModelSerializer
from django.contrib.auth.models import User
from rest_framework import serializers
from .models import KBEntry

class RegisterSerializer(ModelSerializer):
    company_name = serializers.CharField(write_only= True)
    class Meta:
        model = User
        #fields = "__all__"
        fields = ['id', 'username', 'password', 'email', 'company_name']

    def create(self, validated_data):
        company_name = validated_data.pop('company_name')
        user = User.objects.create_user(**validated_data)
        user.company.company_name = company_name
        user.company.save()
        return user


class KBEntrySerializer(ModelSerializer):
    class Meta:
        model = KBEntry
        fields = ['id', 'question', 'answer', 'category']

        



    