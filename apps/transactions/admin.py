from django.contrib import admin
from .models import Quotation, QuotationLineItem


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'date',
        'customer',
        'line',
        'rate_type',
        'is_active',
        'created_at'
    ]
    list_filter = ['date', 'is_active', 'client_id', 'customer', 'line', 'rate_type', 'danger_goods']
    search_fields = ['customer__name', 'quotation_no']
    
    fieldsets = (
        ('Multi-Tenancy', {
            'fields': ('client_id', 'fy_code')
        }),
        ('Basic Information', {
            'fields': ('date', 'validity_date', 'quotation_no')
        }),
        ('References', {
            'fields': ('line', 'customer')
        }),
        ('Routing & Rate Type', {
            'fields': (
                'rate_type',
                'destination_from',
                'destination_to',
                'danger_goods'
            )
        }),
        ('Tax Settings', {
            'fields': ('include_tax',)
        }),
        ('Metadata', {
            'fields': (
                'created_by',
                'is_active',
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ('created_at', 'updated_at')


@admin.register(QuotationLineItem)
class QuotationLineItemAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'quotation',
        'billing_item',
        'quantity',
        'rate',
        'vat_percentage',
        'total'
    ]
    list_filter = ['quotation__date', 'billing_item']
    search_fields = ['quotation__quotation_no', 'billing_item__name']
    
    readonly_fields = ('created_at', 'updated_at', 'vat_amount', 'total')

