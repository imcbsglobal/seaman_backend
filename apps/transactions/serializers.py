from rest_framework import serializers
from .models import Quotation


class QuotationSerializer(serializers.ModelSerializer):
    # Display related object info
    line_name = serializers.CharField(source='line.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    port_name = serializers.CharField(source='port.name', read_only=True)
    currency_name = serializers.CharField(source='currency.name', read_only=True)
    cargo_type_name = serializers.CharField(source='cargo_type.name', read_only=True)
    cargo_size_name = serializers.CharField(source='cargo_size.name', read_only=True)
    
    class Meta:
        model = Quotation
        fields = [
            'id',
            'date',
            'validity_date',
            'line',
            'line_name',
            'customer',
            'customer_name',
            'port',
            'port_name',
            'currency',
            'currency_name',
            'contract_destination',
            'ds_cargo_description',
            'cargo_type',
            'cargo_type_name',
            'cargo_size',
            'cargo_size_name',
            'frequency',
            'eff',
            'wks',
            'others',
            'pss',
            'bcs',
            'value_in_aed',
            'sealing_charge',
            'tpt',
            'vat_certificate_number',
            'sohar_charges',
            'warehouse_charges',
            'aodb_port',
            'margin',
            'total',
            'selling_rate_to_customer',
            'created_at',
            'updated_at',
            'created_by',
            'is_active',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class QuotationListSerializer(serializers.ModelSerializer):
    """Simplified serializer for list view"""
    line_name = serializers.CharField(source='line.name', read_only=True)
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    port_name = serializers.CharField(source='port.name', read_only=True)
    
    class Meta:
        model = Quotation
        fields = [
            'id',
            'date',
            'validity_date',
            'line_name',
            'customer_name',
            'port_name',
            'contract_destination',
            'total',
            'selling_rate_to_customer',
            'is_active',
            'created_at',
        ]
