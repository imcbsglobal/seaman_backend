from rest_framework import serializers
from apps.masters.models import Customer, Line, BillingItem, CargoSize
from .models import Quotation, QuotationLineItem


class QuotationLineItemSerializer(serializers.ModelSerializer):
    # Explicitly make these writable
    billing_item_id = serializers.PrimaryKeyRelatedField(
        queryset=BillingItem.objects.all(),
        required=False,
        allow_null=True
    )
    cargo_size_id = serializers.PrimaryKeyRelatedField(
        queryset=CargoSize.objects.all(),
        required=False,
        allow_null=True
    )
    
    class Meta:
        model = QuotationLineItem
        fields = [
            'id',
            'billing_item_id',
            'cargo_size_id',
            'quantity',
            'rate',
            'vat_percentage',
            'vat_amount',
            'total',
        ]
        read_only_fields = ['id', 'vat_amount', 'total']


class CustomerSerializer(serializers.ModelSerializer):
    """Serializer for customer details"""
    class Meta:
        model = Customer
        fields = ['id', 'code', 'name', 'phone', 'address', 'country']


class QuotationSerializer(serializers.ModelSerializer):
    # Explicitly make these writable
    line_id = serializers.PrimaryKeyRelatedField(
        queryset=Line.objects.all(),
        required=False,
        allow_null=True
    )
    customer_id = serializers.PrimaryKeyRelatedField(
        queryset=Customer.objects.all(),
        required=False,
        allow_null=True
    )
    
    # Nested line items - called 'details' for the frontend
    details = QuotationLineItemSerializer(many=True, read_only=False, required=False)
    
    # Include full customer object for display (read-only)
    customer = CustomerSerializer(read_only=True)
    
    class Meta:
        model = Quotation
        fields = [
            'id',
            'date',
            'validity_date',
            'quotation_no',
            'line_id',
            'customer_id',
            'customer',
            'rate_type',
            'destination_from',
            'destination_to',
            'danger_goods',
            'include_tax',
            'details',
            'created_at',
            'updated_at',
            'created_by',
            'is_active',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'customer']

    def create(self, validated_data):
        """Create quotation with nested details"""
        details_data = validated_data.pop('details', [])
        
        print(f"\n=== SERIALIZER CREATE ===")
        print(f"Validated data keys: {validated_data.keys()}")
        
        # Extract IDs from related objects - the serializer gives us objects, but we need IDs
        line_obj = validated_data.pop('line_id', None)
        customer_obj = validated_data.pop('customer_id', None)
        
        # Convert objects to IDs
        if line_obj:
            validated_data['line_id'] = line_obj.id if hasattr(line_obj, 'id') else line_obj
        else:
            validated_data['line_id'] = None
            
        if customer_obj:
            validated_data['customer_id'] = customer_obj.id if hasattr(customer_obj, 'id') else customer_obj
        else:
            validated_data['customer_id'] = None
        
        print(f"After ID extraction: line_id={validated_data.get('line_id')}, customer_id={validated_data.get('customer_id')}")
        
        # Create the quotation
        quotation = Quotation.objects.create(**validated_data)
        print(f"Created quotation {quotation.id}")
        print(f"  - customer_id: {quotation.customer_id}")
        print(f"  - line_id: {quotation.line_id}")
        
        # Create line items
        for detail in details_data:
            billing_item_obj = detail.get('billing_item_id')
            cargo_size_obj = detail.get('cargo_size_id')
            
            # Convert objects to IDs
            billing_item_id = billing_item_obj.id if hasattr(billing_item_obj, 'id') else billing_item_obj
            cargo_size_id = cargo_size_obj.id if hasattr(cargo_size_obj, 'id') else cargo_size_obj
            
            print(f"Creating line item:")
            print(f"  - billing_item_id: {billing_item_id}")
            print(f"  - cargo_size_id: {cargo_size_id}")
            
            QuotationLineItem.objects.create(
                quotation=quotation,
                billing_item_id=billing_item_id,
                cargo_size_id=cargo_size_id,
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
        
        print(f"\n=== SERIALIZER UPDATE ===")
        print(f"Updating quotation {instance.id}")
        
        # Extract IDs from related objects
        line_obj = validated_data.pop('line_id', None)
        customer_obj = validated_data.pop('customer_id', None)
        
        # Convert objects to IDs and update
        if line_obj is not None:
            instance.line_id = line_obj.id if hasattr(line_obj, 'id') else line_obj
        
        if customer_obj is not None:
            instance.customer_id = customer_obj.id if hasattr(customer_obj, 'id') else customer_obj
        
        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        print(f"Updated quotation {instance.id}")
        print(f"  - customer_id: {instance.customer_id}")
        print(f"  - line_id: {instance.line_id}")
        
        # Update line items if provided
        if details_data is not None:
            instance.details.all().delete()
            for detail in details_data:
                billing_item_obj = detail.get('billing_item_id')
                cargo_size_obj = detail.get('cargo_size_id')
                
                # Convert objects to IDs
                billing_item_id = billing_item_obj.id if hasattr(billing_item_obj, 'id') else billing_item_obj
                cargo_size_id = cargo_size_obj.id if hasattr(cargo_size_obj, 'id') else cargo_size_obj
                
                QuotationLineItem.objects.create(
                    quotation=instance,
                    billing_item_id=billing_item_id,
                    cargo_size_id=cargo_size_id,
                    quantity=detail.get('quantity', 1),
                    rate=detail.get('rate', 0),
                    vat_percentage=detail.get('vat_percentage', 0),
                    vat_amount=detail.get('vat_amount', 0),
                    total=detail.get('total', 0),
                )
        
        return instance
