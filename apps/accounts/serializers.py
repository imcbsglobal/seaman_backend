from rest_framework import serializers

class ClientUserCreateSerializer(serializers.Serializer):
    client_id = serializers.CharField(max_length=50)
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(min_length=6, trim_whitespace=False)


class ClientUserUpdateSerializer(serializers.Serializer):
    is_active = serializers.BooleanField(required=False)
    password = serializers.CharField(min_length=6, required=False, trim_whitespace=False)

class UserLoginSerializer(serializers.Serializer):
    client_id = serializers.CharField(max_length=50)
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)


class SuperAdminLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

class CompanyUpdateSerializer(serializers.Serializer):
    company_name = serializers.CharField(max_length=255, required=False)
    email = serializers.EmailField(required=False)
    phone_number = serializers.CharField(max_length=20, required=False)
    gst_number = serializers.CharField(max_length=20, required=False)
    pan_number = serializers.CharField(max_length=10, required=False)
    address_line_1 = serializers.CharField(max_length=255, required=False)
    address_line_2 = serializers.CharField(max_length=255, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False)
    district = serializers.CharField(max_length=100, required=False)
    state = serializers.CharField(max_length=100, required=False)


class ChangePasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(min_length=6, trim_whitespace=False)