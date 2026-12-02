from django.db import models
from django.utils import timezone
from apps.accounts.models import Company
from apps.masters.models import Customer, Line, CargoType, CargoSize, Port, Currency


class Quotation(models.Model):
    """Quotation model for Sea Export"""
    
    # Multi-tenancy support
    client_id = models.CharField(max_length=50, db_index=True)
    fy_code = models.CharField(max_length=30, blank=True, default="")  # Financial year code
    
    # Basic Information
    date = models.DateField(default=timezone.now)
    validity_date = models.DateField(null=True, blank=True)
    
    # Reference to Masters
    line = models.ForeignKey(Line, on_delete=models.PROTECT, null=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, null=True, blank=True)
    port = models.ForeignKey(Port, on_delete=models.PROTECT, null=True, blank=True)
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT, null=True, blank=True)
    
    # Cargo Details
    contract_destination = models.CharField(max_length=255, blank=True)
    ds_cargo_description = models.TextField(blank=True)
    cargo_type = models.ForeignKey(CargoType, on_delete=models.PROTECT, null=True, blank=True)
    cargo_size = models.ForeignKey(CargoSize, on_delete=models.PROTECT, null=True, blank=True)
    
    # Rates and Charges
    frequency = models.CharField(max_length=50, blank=True)
    eff = models.CharField(max_length=50, blank=True)  # EFF (Earliest Free Arrival)
    wks = models.CharField(max_length=50, blank=True)  # WKS (Weeks)
    others = models.CharField(max_length=255, blank=True)
    
    # Charges Breakdown
    pss = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # Port Service Surcharge
    bcs = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # Bill of Lading Charge
    value_in_aed = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    sealing_charge = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    tpt = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # Terminal Handling Charge
    vat_certificate_number = models.CharField(max_length=100, blank=True)
    sohar_charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    warehouse_charges = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    aodb_port = models.DecimalField(max_digits=12, decimal_places=2, default=0)  # Airport of Destination Border
    
    # Financial Summary
    margin = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    selling_rate_to_customer = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'transactions_quotation'
        ordering = ['-date']
        unique_together = ('client_id', 'fy_code', 'id')
        indexes = [
            models.Index(fields=['client_id', 'fy_code', '-date']),
            models.Index(fields=['client_id', 'customer']),
        ]
    
    def __str__(self):
        return f"Quotation {self.id} - {self.customer} ({self.date})"
    
    def save(self, *args, **kwargs):
        # Auto-calculate total if needed
        if not self.total:
            charges_sum = (
                (self.value_in_aed or 0) +
                (self.sealing_charge or 0) +
                (self.tpt or 0) +
                (self.sohar_charges or 0) +
                (self.warehouse_charges or 0) +
                (self.aodb_port or 0) +
                (self.pss or 0) +
                (self.bcs or 0)
            )
            self.total = charges_sum + (self.margin or 0)
        
        super().save(*args, **kwargs)
