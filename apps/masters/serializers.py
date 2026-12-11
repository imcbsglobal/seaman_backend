from rest_framework import serializers

from .models import (
    Airport,
    BillingItem,
    CargoSize,
    CargoType,
    Currency,
    Customer,
    Flight,
    Line,
    Location,
    Port,
    Tax,
    Unit,
    User,
    Vessel,
)


class ClientUniqueMixin:
    def exists_for_client(self, model, field, value):
        qs = model.objects.filter(
            client_id=self.context["request"].user.client_id, **{f"{field}__iexact": value}
        )
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        return qs.exists()


class CurrencySerializer(ClientUniqueMixin, serializers.ModelSerializer):
    class Meta:
        model = Currency
        fields = ["id", "code", "name", "fy_code", "status", "central_id"]

    def validate_code(self, value):
        value = value.strip().upper()
        if self.exists_for_client(Currency, "code", value):
            raise serializers.ValidationError("This currency code already exists.")
        return value
    
    def validate_name(self, value):
        value = value.strip()
        if self.exists_for_client(Currency, "name", value):
            raise serializers.ValidationError("This currency name already exists.")
        return value


class TaxSerializer(ClientUniqueMixin, serializers.ModelSerializer):
    class Meta:
        model = Tax
        fields = [
            "id", "code", "name", "fy_code", "tax_type", "cgst", "sgst", "igst", "gst",
            "cal_method", "description", "status", "central_id"
        ]

    def validate_code(self, value):
        value = value.strip().upper()
        if self.exists_for_client(Tax, "code", value):
            raise serializers.ValidationError("This tax code already exists.")
        return value
    
    def validate_name(self, value):
        value = value.strip()
        if self.exists_for_client(Tax, "name", value):
            raise serializers.ValidationError("This tax name already exists.")
        return value


class CodedSerializer(ClientUniqueMixin, serializers.ModelSerializer):
    """Upper-cases the code and keeps it unique within the company."""

    def validate_code(self, value):
        value = value.strip().upper()
        if self.exists_for_client(self.Meta.model, "code", value):
            raise serializers.ValidationError("This code already exists.")
        return value


class BillingItemSerializer(CodedSerializer):
    tax_id = serializers.PrimaryKeyRelatedField(
        queryset=Tax.objects.all(),
        source='tax',
        required=False,
        allow_null=True,
        help_text="Tax master ID to apply to this billing item"
    )
    tax_name = serializers.CharField(source='tax.name', read_only=True)
    
    class Meta:
        model = BillingItem
        fields = ["id", "code", "name", "fy_code", "print_description", "tax_id", "tax_name"]


class VesselSerializer(CodedSerializer):
    class Meta:
        model = Vessel
        fields = ["id", "code", "name", "fy_code", "owner"]


class LocationSerializer(CodedSerializer):
    class Meta:
        model = Location
        fields = ["id", "code", "name", "fy_code", "location"]


class UnitSerializer(CodedSerializer):
    class Meta:
        model = Unit
        fields = ["id", "code", "name", "fy_code"]


class PortSerializer(CodedSerializer):
    class Meta:
        model = Port
        fields = ["id", "code", "name", "fy_code"]


class AirportSerializer(CodedSerializer):
    class Meta:
        model = Airport
        fields = ["id", "code", "name", "fy_code"]


class FlightSerializer(CodedSerializer):
    class Meta:
        model = Flight
        fields = ["id", "code", "name", "fy_code"]


class CargoSizeSerializer(CodedSerializer):
    class Meta:
        model = CargoSize
        fields = ["id", "code", "name", "fy_code"]


class CargoTypeSerializer(CodedSerializer):
    class Meta:
        model = CargoType
        fields = ["id", "code", "name", "fy_code"]


class LineSerializer(CodedSerializer):
    class Meta:
        model = Line
        fields = ["id", "code", "name", "fy_code"]


class CustomerSerializer(CodedSerializer):
    # Computed field that combines all address lines
    full_address = serializers.SerializerMethodField()
    
    class Meta:
        model = Customer
        fields = ["id", "code", "name", "fy_code", "phone", "phone_2", "email", "address", "address_2", "address_3", "country", "vat_no", "contact_person_name", "full_address"]
    
    def get_full_address(self, obj):
        """Combine all address lines separated by comma"""
        addresses = []
        if obj.address:
            addresses.append(obj.address.strip())
        if obj.address_2:
            addresses.append(obj.address_2.strip())
        if obj.address_3:
            addresses.append(obj.address_3.strip())
        return ", ".join(addresses) if addresses else ""


class UserSerializer(CodedSerializer):
    # Password is write-only and optional for updates
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    
    class Meta:
        model = User
        fields = ["id", "code", "name", "username", "email", "password", "phone", "role", "address", "country", "is_active", "fy_code", "client_id", "central_id", "synced_to_central"]
        read_only_fields = ["central_id", "synced_to_central", "client_id", "fy_code"]