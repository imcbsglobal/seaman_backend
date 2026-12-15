from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

class Currency(models.Model):
    # Status choices matching central API
    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("INACTIVE", "Inactive"),
    ]
    
    client_id = models.CharField(max_length=50, db_index=True)
    code = models.CharField(max_length=20)  # ISO 4217 code (e.g., INR, USD, EUR)
    name = models.CharField(max_length=100)  # Currency name (e.g., Indian Rupee)
    fy_code = models.CharField(max_length=30, blank=True, default="")  # Financial year code
    
    # Status (ACTIVE/INACTIVE from central API)
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="ACTIVE"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    central_id = models.IntegerField(null=True, blank=True)  # Reference to central DB

    class Meta:
        ordering = ["code"]
        unique_together = ("client_id", "code", "fy_code")
        verbose_name_plural = "currencies"

    def __str__(self):
        return f"{self.code} ({self.name})"


class Tax(models.Model):
    # India tax record (supports CGST, SGST, IGST, GST components)
    TAX_TYPE_CHOICES = [
        ("GST", "GST"),
        ("VAT", "VAT"),
        ("HST", "HST"),
        ("PST", "PST"),
        ("OTHER", "Other"),
    ]
    
    CALC_METHOD_CHOICES = [
        ("PERCENTAGE", "Percentage"),
        ("FIXED", "Fixed Amount"),
    ]
    
    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("INACTIVE", "Inactive"),
    ]
    
    client_id = models.CharField(max_length=50, db_index=True)
    code = models.CharField(max_length=20)  # e.g., "GST18"
    name = models.CharField(max_length=100)  # e.g., "GST 18%"
    fy_code = models.CharField(max_length=30, blank=True, default="")  # Financial year code
    country = models.CharField(max_length=100, blank=True, default="")
    
    # Tax type
    tax_type = models.CharField(max_length=50, choices=TAX_TYPE_CHOICES, default="GST", blank=True)
    
    # India-specific GST components (optional, defaults to 0.00)
    cgst = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Central GST component"
    )
    sgst = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="State GST component"
    )
    igst = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Integrated GST component"
    )
    gst = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Total GST rate"
    )
    
    # Calculation method (required)
    cal_method = models.CharField(
        max_length=50, choices=CALC_METHOD_CHOICES, default="PERCENTAGE"
    )
    
    # Description
    description = models.CharField(max_length=255, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    central_id = models.IntegerField(null=True, blank=True)  # Reference to central DB

    class Meta:
        ordering = ["name"]
        unique_together = ("client_id", "code", "fy_code")
        verbose_name_plural = "taxes"

    def __str__(self):
        return f"{self.name} ({self.client_id})"


class MasterBase(models.Model):
    client_id = models.CharField(max_length=50, db_index=True)
    code = models.CharField(max_length=20)
    fy_code = models.CharField(max_length=30, blank=True, default="")  # Financial year code
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["code"]
        constraints = [
            models.UniqueConstraint(fields=["client_id", "code", "fy_code"], name="%(app_label)s_%(class)s_client_code_fy_uniq")
        ]

    def __str__(self):
        return f"{self.code} ({self.client_id})"


class NamedMaster(MasterBase):
    name = models.CharField(max_length=150)

    class Meta(MasterBase.Meta):
        abstract = True


# ---------- Masters ----------


class BillingItem(NamedMaster):
    print_description = models.CharField(max_length=255, blank=True)
    tax = models.ForeignKey(Tax, on_delete=models.SET_NULL, null=True, blank=True, help_text="Tax applicable to this billing item")


class Vessel(NamedMaster):  # name = vessel name
    owner = models.CharField(max_length=150, blank=True)


class Location(NamedMaster):  # code = UN code
    location = models.CharField(max_length=150, blank=True)


class Unit(NamedMaster):
    pass


class Port(NamedMaster):
    pass


class Airport(NamedMaster):
    pass


class Flight(NamedMaster):
    pass


class CargoSize(NamedMaster):
    pass


class CargoType(NamedMaster):
    pass


class Line(NamedMaster):
    pass


class Customer(NamedMaster):
    phone = models.CharField(max_length=30, blank=True)
    phone_2 = models.CharField(max_length=30, blank=True)  # Phone 2
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=255, blank=True)  # Address 1
    address_2 = models.CharField(max_length=255, blank=True)  # Address 2
    address_3 = models.CharField(max_length=255, blank=True)  # Address 3
    country = models.CharField(max_length=100, blank=True)
    vat_no = models.CharField(max_length=50, blank=True)  # VAT Number
    contact_person_name = models.CharField(max_length=150, blank=True)  # Contact Person Name

    def save(self, *args, **kwargs):
        """Auto-generate customer code if not provided"""
        if not self.code:
            self.code = self.generate_customer_code()
        super().save(*args, **kwargs)
    
    def generate_customer_code(self):
        """Generate customer code in format: CUST001, CUST002, etc."""
        # Get the last customer for this client
        last_customer = Customer.objects.filter(client_id=self.client_id).order_by('-id').first()
        
        if last_customer and last_customer.code and last_customer.code.startswith('CUST'):
            try:
                # Extract the number from the code
                last_num = int(last_customer.code.replace('CUST', ''))
                next_num = last_num + 1
            except (ValueError, AttributeError):
                next_num = 1
        else:
            next_num = 1
        
        return f"CUST{str(next_num).zfill(3)}"


class User(NamedMaster):
    """User master for managing company users (non-admin)."""
    
    ROLE_CHOICES = [
        ("user", "User"),
        ("admin", "Admin"),
    ]
    
    username = models.CharField(max_length=100, default="")  # Username for login
    email = models.EmailField(blank=True)
    password = models.CharField(max_length=255, blank=True)  # Hashed password
    phone = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=255, blank=True)  # User address
    country = models.CharField(max_length=100, blank=True)  # User country
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default="user")  # User or Admin
    is_active = models.BooleanField(default=True)
    central_id = models.IntegerField(null=True, blank=True)  # Reference to central user ID
    synced_to_central = models.BooleanField(default=False)  # Track sync status
    
    class Meta(NamedMaster.Meta):
        constraints = [
            models.UniqueConstraint(fields=["client_id", "code", "fy_code"], name="masters_user_client_code_fy_uniq"),
            models.UniqueConstraint(fields=["client_id", "username"], name="masters_user_client_username_uniq"),
            models.UniqueConstraint(fields=["client_id", "email"], name="masters_user_client_email_uniq"),
        ]
    
    def save(self, *args, **kwargs):
        """Auto-generate user code if not provided"""
        if not self.code:
            self.code = self.generate_user_code()
        super().save(*args, **kwargs)
    
    def generate_user_code(self):
        """Generate user code in format: USR001, USR002, etc."""
        # Get the last user for this client
        last_user = User.objects.filter(client_id=self.client_id).order_by('-id').first()
        
        if last_user and last_user.code and last_user.code.startswith('USR'):
            try:
                # Extract the number from the code
                last_num = int(last_user.code.replace('USR', ''))
                next_num = last_num + 1
            except (ValueError, AttributeError):
                next_num = 1
        else:
            next_num = 1
        
        return f"USR{str(next_num).zfill(3)}"
    
    def __str__(self):
        return f"{self.name} ({self.username}) - {self.email}"