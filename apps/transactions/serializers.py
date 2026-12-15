from rest_framework import serializers
from apps.masters.models import Customer, Line, BillingItem, CargoSize, Port
from .models import Quotation, QuotationLineItem


class QuotationLineItemSerializer(serializers.ModelSerializer):
    # Writable FK fields
    billing_item = serializers.PrimaryKeyRelatedField(
        queryset=BillingItem.objects.all(),
        required=False,
        allow_null=True
    )
    cargo_size = serializers.PrimaryKeyRelatedField(
        queryset=CargoSize.objects.all(),
        required=False,
        allow_null=True
    )
    
    # Include nested objects for display (read-only)
    billing_item_detail = serializers.SerializerMethodField(read_only=True)
    cargo_size_detail = serializers.SerializerMethodField(read_only=True)
    
    def get_billing_item_detail(self, obj):
        if obj.billing_item:
            return {'id': obj.billing_item.id, 'name': obj.billing_item.name, 'code': obj.billing_item.code}
        return None
    
    def get_cargo_size_detail(self, obj):
        if obj.cargo_size:
            return {'id': obj.cargo_size.id, 'name': obj.cargo_size.name, 'code': obj.cargo_size.code}
        return None
    
    class Meta:
        model = QuotationLineItem
        fields = [
            'id',
            'billing_item',
            'billing_item_detail',
            'cargo_size',
            'cargo_size_detail',
            'quantity',
            'rate',
            'vat_percentage',
            'vat_amount',
            'total',
        ]
        read_only_fields = ['id', 'billing_item_detail', 'cargo_size_detail']

    def to_representation(self, instance):
        """Include quotation ID in response"""
        ret = super().to_representation(instance)
        if instance.quotation_id:
            ret['quotation_id'] = instance.quotation_id
        return ret


class CustomerSerializer(serializers.ModelSerializer):
    """Serializer for customer details"""
    class Meta:
        model = Customer
        fields = ['id', 'code', 'name', 'phone', 'address', 'country']


class LineSerializer(serializers.ModelSerializer):
    """Serializer for line details"""
    class Meta:
        model = Line
        fields = ['id', 'code', 'name']


class PortSerializer(serializers.ModelSerializer):
    """Serializer for port details"""
    class Meta:
        model = Port
        fields = ['id', 'code', 'name']


class QuotationSerializer(serializers.ModelSerializer):
    # Writable FK fields - use the actual model field names
    line = serializers.PrimaryKeyRelatedField(
        queryset=Line.objects.all(),
        required=False,
        allow_null=True
    )
    customer = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.all(),
        required=False,
        allow_null=True
    )
    destination_from = serializers.PrimaryKeyRelatedField(
        queryset=Port.objects.all(),
        required=False,
        allow_null=True
    )
    destination_to = serializers.PrimaryKeyRelatedField(
        queryset=Port.objects.all(),
        required=False,
        allow_null=True
    )
    
    # For nested line items
    details = QuotationLineItemSerializer(many=True, read_only=False, required=False)
    
    # Display nested objects (read-only)
    line_detail = LineSerializer(source='line', read_only=True)
    customer_detail = CustomerSerializer(source='customer', read_only=True)
    destination_from_detail = PortSerializer(source='destination_from', read_only=True)
    destination_to_detail = PortSerializer(source='destination_to', read_only=True)
    
    class Meta:
        model = Quotation
        fields = [
            'id',
            'quotation_number',
            'date',
            'validity_date',
            'line',
            'line_detail',
            'customer',
            'customer_detail',
            'rate_type',
            'destination_from',
            'destination_from_detail',
            'destination_to',
            'destination_to_detail',
            'goods_type',
            'status',
            'remarks',
            'include_tax',
            'details',
            'created_at',
            'updated_at',
            'created_by',
            'is_active',
        ]
        read_only_fields = ['id', 'quotation_number', 'created_at', 'updated_at', 'line_detail', 'customer_detail', 'destination_from_detail', 'destination_to_detail']

    def create(self, validated_data):
        """Create quotation with nested details"""
        details_data = validated_data.pop('details', [])
        
        # Django ORM handles FK objects correctly when field names match model
        quotation = Quotation.objects.create(**validated_data)
        
        # Create line items
        for detail in details_data:
            # Note: detail dict contains either model instances or IDs
            # We pass them with their natural field names (billing_item, cargo_size, not _id)
            QuotationLineItem.objects.create(
                quotation=quotation,
                billing_item_id=detail.get('billing_item_id') or (detail.get('billing_item').id if detail.get('billing_item') else None),
                cargo_size_id=detail.get('cargo_size_id') or (detail.get('cargo_size').id if detail.get('cargo_size') else None),
                quantity=detail.get('quantity', 1),
                rate=detail.get('rate', 0),
                vat_percentage=detail.get('vat_percentage', 0),
                vat_amount=detail.get('vat_amount', 0),
                total=detail.get('total', 0),
            )
        
        return quotation

    def update(self, instance, validated_data):
        """Update quotation with nested details"""
        details_data = validated_data.pop('details', None)
        
        # Update FK fields using model field names
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update line items if provided
        if details_data is not None:
            instance.details.all().delete()
            for detail in details_data:
                QuotationLineItem.objects.create(
                    quotation=instance,
                    billing_item_id=detail.get('billing_item_id') or (detail.get('billing_item').id if detail.get('billing_item') else None),
                    cargo_size_id=detail.get('cargo_size_id') or (detail.get('cargo_size').id if detail.get('cargo_size') else None),
                    quantity=detail.get('quantity', 1),
                    rate=detail.get('rate', 0),
                    vat_percentage=detail.get('vat_percentage', 0),
                    vat_amount=detail.get('vat_amount', 0),
                    total=detail.get('total', 0),
                )
        
        return instance
