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
    logo = serializers.FileField(required=False)

    def validate_logo(self, value):
        """Validate logo file - check size and type"""
        if value:
            # Check file size (max 5MB)
            if value.size > 5 * 1024 * 1024:
                raise serializers.ValidationError("Logo file size must not exceed 5MB.")
            
            # Check file type
            allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/svg+xml']
            if value.content_type not in allowed_types:
                raise serializers.ValidationError(
                    "Only image files (JPEG, PNG, GIF, WebP, SVG) are allowed."
                )
        return value


from rest_framework import serializers
from .models import UserPermission


class ChangePasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(min_length=6, trim_whitespace=False)


class UserPermissionSerializer(serializers.ModelSerializer):
    menu_label = serializers.SerializerMethodField()
    
    class Meta:
        model = UserPermission
        fields = ["id", "menu", "menu_label", "allowed", "created_at", "updated_at"]
    
    def get_menu_label(self, obj):
        return dict(UserPermission.MENU_CHOICES).get(obj.menu, obj.menu)


class UserPermissionsUpdateSerializer(serializers.Serializer):
    """Update multiple permissions for a user at once"""
    permissions = serializers.ListField(
        child=serializers.DictField(child=serializers.BooleanField())
    )