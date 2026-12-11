from django.db import models
from django.utils import timezone
from apps.accounts.models import Company
from apps.masters.models import Customer, Line, CargoType, CargoSize, Port, Currency, BillingItem, Tax


class Quotation(models.Model):
    """Quotation model for Sea Export"""
    
    RATE_TYPE_CHOICES = [
        ("SPOT", "Spot"),
        ("MARKET", "Market"),
        ("CONTRACT", "Contract"),
    ]
    
    GOODS_TYPE_CHOICES = [
        ("DANGEROUS", "Dangerous"),
        ("FAK", "FAK"),
        ("IMCO_CARGO", "IMCO Cargo"),
    ]
    
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("CLOSED", "Closed"),
        ("REJECTED", "Rejected"),
    ]
    
    # Multi-tenancy support
    client_id = models.CharField(max_length=50, db_index=True)
    fy_code = models.CharField(max_length=30, blank=True, default="")  # Financial year code
    
    # Basic Information
    date = models.DateField(default=timezone.now)
    validity_date = models.DateField(null=True, blank=True)
    
    # Reference to Masters
    line = models.ForeignKey(Line, on_delete=models.PROTECT, null=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, null=True, blank=True)
    
    # Rate and Routing
    rate_type = models.CharField(max_length=20, choices=RATE_TYPE_CHOICES, default="SPOT")
    destination_from = models.ForeignKey(Port, on_delete=models.PROTECT, null=True, blank=True, related_name='quotations_from')
    destination_to = models.ForeignKey(Port, on_delete=models.PROTECT, null=True, blank=True, related_name='quotations_to')
    goods_type = models.CharField(max_length=20, choices=GOODS_TYPE_CHOICES, default="FAK")
    
    # Tax Settings
    include_tax = models.BooleanField(default=True, help_text="Whether to include tax in line items")
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    
    # Remarks
    remarks = models.TextField(blank=True, default="", help_text="Additional remarks or notes")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.CharField(max_length=100, blank=True, default="system")
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'transactions_quotation'
        ordering = ['-date']
        indexes = [
            models.Index(fields=['client_id', '-date']),
            models.Index(fields=['client_id', 'customer']),
        ]
    
    def __str__(self):
        return f"Quotation {self.id} - {self.customer} ({self.date})"


class QuotationLineItem(models.Model):
    """Line items (details) for Quotations"""
    
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name='details', null=True, blank=True)
    
    # Line item details
    billing_item = models.ForeignKey(BillingItem, on_delete=models.PROTECT, null=True, blank=True)
    cargo_size = models.ForeignKey(CargoSize, on_delete=models.PROTECT, null=True, blank=True)
    
    # Quantities and Rates
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    rate = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Tax Information
    vat_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text="Tax percentage")
    vat_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Calculated VAT amount")
    
    # Totals (amount = qty * rate + vat)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Total amount including tax")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'transactions_quotation_line_item'
        ordering = ['quotation', 'created_at']
        indexes = [
            models.Index(fields=['quotation', 'created_at']),
        ]
    
    def __str__(self):
        return f"LineItem {self.id} - {self.billing_item} (Qty: {self.quantity})"
