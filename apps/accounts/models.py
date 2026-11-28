from django.contrib.auth.hashers import check_password, make_password
from django.db import models
from django.utils import timezone


class Company(models.Model):
    client_id = models.CharField(max_length=50, unique=True)
    company = models.CharField(max_length=255, blank=True)

    # From the licensing API
    package = models.CharField(max_length=100, blank=True, default="")
    status = models.CharField(max_length=50, blank=True, default="")
    expiry_date = models.CharField(max_length=20, blank=True, default="")

    # From Company Master (central)
    email = models.EmailField(blank=True, default="")
    phone_number = models.CharField(max_length=20, blank=True, default="")
    gst_number = models.CharField(max_length=20, blank=True, default="")
    pan_number = models.CharField(max_length=10, blank=True, default="")
    address_line_1 = models.CharField(max_length=255, blank=True, default="")
    address_line_2 = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    district = models.CharField(max_length=100, blank=True, default="")
    state = models.CharField(max_length=100, blank=True, default="")
    country = models.CharField(max_length=100, blank=True, default="")
    logo_url = models.CharField(max_length=500, blank=True, default="")

    # Open financial year (central, chosen by country at T-ERP sign-up)
    country_code = models.CharField(max_length=10, blank=True, default="")
    currency_code = models.CharField(max_length=10, blank=True, default="")
    fy_code = models.CharField(max_length=30, blank=True, default="")
    fy_from_date = models.DateField(null=True, blank=True)
    fy_to_date = models.DateField(null=True, blank=True)
    fy_status = models.CharField(max_length=10, blank=True, default="")

    synced_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.company} ({self.client_id})"


class FinancialYearSetup(models.Model):
    """Financial year setup for each company, synced from central."""
    
    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("INACTIVE", "Inactive"),
    ]
    
    client_id = models.CharField(max_length=50, db_index=True)
    f_from_date = models.DateField()  # From date
    f_to_date = models.DateField()    # To date
    fy_code = models.CharField(max_length=30)  # Financial year code (e.g., "FY2024", "FY2026-2027")
    status = models.CharField(
        max_length=10, 
        choices=STATUS_CHOICES, 
        default="ACTIVE"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("client_id", "fy_code")
        ordering = ["-f_from_date"]
        verbose_name_plural = "financial year setups"

    def __str__(self):
        return f"{self.fy_code} ({self.client_id}): {self.f_from_date} to {self.f_to_date}"


class ClientUser(models.Model):
    client_id = models.CharField(max_length=50, db_index=True)
    username = models.CharField(max_length=150)
    password = models.CharField(max_length=128, blank=True, default="")
    password_enc = models.TextField(blank=True, default="")
    first_name = models.CharField(max_length=100, blank=True, default="")
    last_name = models.CharField(max_length=100, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone_number = models.CharField(max_length=20, blank=True, default="")
    user_role = models.CharField(max_length=10, blank=True, default="USER")  # ADMIN or USER
    central_id = models.IntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("client_id", "username")

    def set_password(self, raw):
        self.password = make_password(raw)

    def check_password(self, raw):
        return check_password(raw, self.password)

    def __str__(self):
        return f"{self.username} ({self.client_id})"


class LoginToken(models.Model):
    token_jti = models.CharField(max_length=64, unique=True)
    client_id = models.CharField(max_length=50, blank=True, default="")
    username = models.CharField(max_length=150)
    role = models.CharField(max_length=20)
    is_valid = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    invalidated_at = models.DateTimeField(null=True, blank=True)

    def invalidate(self):
        self.is_valid = False
        self.invalidated_at = timezone.now()
        self.save(update_fields=["is_valid", "invalidated_at"])

    def is_valid(self):
        """Check if token is still valid (not logged out)."""
        return self.invalidated_at is None

    def invalidate(self):
        """Mark token as invalidated (logout)."""
        self.invalidated_at = timezone.now()
        self.save()

    def __str__(self):
        return f"{self.username} ({self.role}) - {self.created_at}"
