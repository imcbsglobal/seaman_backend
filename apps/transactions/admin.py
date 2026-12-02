from django.contrib import admin
from .models import Quotation


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'date',
        'customer',
        'line',
        'port',
        'total',
        'selling_rate_to_customer',
        'is_active',
        'created_at'
    ]
    list_filter = ['date', 'is_active', 'client_id', 'customer', 'line', 'port']
    search_fields = ['customer__name', 'contract_destination', 'ds_cargo_description']
    
    fieldsets = (
        ('Multi-Tenancy', {
            'fields': ('client_id', 'fy_code')
        }),
        ('Basic Information', {
            'fields': ('date', 'validity_date')
        }),
        ('References', {
            'fields': ('line', 'customer', 'port', 'currency')
        }),
        ('Cargo Details', {
            'fields': (
                'contract_destination',
                'ds_cargo_description',
                'cargo_type',
                'cargo_size'
            )
        }),
        ('Rates', {
            'fields': ('frequency', 'eff', 'wks', 'others')
        }),
        ('Charges', {
            'fields': (
                'pss',
                'bcs',
                'value_in_aed',
                'sealing_charge',
                'tpt',
                'vat_certificate_number',
                'sohar_charges',
                'warehouse_charges',
                'aodb_port'
            )
        }),
        ('Financial Summary', {
            'fields': (
                'margin',
                'total',
                'selling_rate_to_customer'
            )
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
