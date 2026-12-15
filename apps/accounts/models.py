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
    currency_symbol = models.CharField(max_length=20, blank=True, default="")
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
        ("OPEN", "Open"),
        ("CLOSED", "Closed"),
    ]
    
    client_id = models.CharField(max_length=50, db_index=True)
    f_from_date = models.DateField()  # From date
    f_to_date = models.DateField()    # To date
    fy_code = models.CharField(max_length=30)  # Financial year code (e.g., "FY2024", "FY2026-2027")
    status = models.CharField(
        max_length=10, 
        choices=STATUS_CHOICES, 
        default="OPEN"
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
    """
    Access Token + Refresh Token rotation model for security.
    
    Strategy:
    - Access Token: Short-lived (15 mins), used for API requests
    - Refresh Token: Longer-lived (7 days), used only to get new access tokens
    - On each refresh, both tokens are rotated (old refresh token invalidated)
    """
    
    TOKEN_TYPE_CHOICES = [
        ("access", "Access Token"),
        ("refresh", "Refresh Token"),
    ]
    
    # Token identification
    token_jti = models.CharField(max_length=64, unique=True, db_index=True)
    token_type = models.CharField(max_length=10, choices=TOKEN_TYPE_CHOICES, default="access")
    
    # User identification
    client_id = models.CharField(max_length=50, blank=True, default="", db_index=True)
    username = models.CharField(max_length=150, db_index=True)
    role = models.CharField(max_length=20)
    
    # Token validity
    is_valid = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    invalidated_at = models.DateTimeField(null=True, blank=True)
    
    # For refresh token rotation
    access_token_jti = models.CharField(max_length=64, blank=True, default="")  # Refresh token points to its access token
    
    class Meta:
        indexes = [
            models.Index(fields=['token_jti']),
            models.Index(fields=['username', 'token_type']),
            models.Index(fields=['is_valid', 'token_type']),
        ]

    def invalidate(self):
        """Mark token as invalidated (logout)."""
        self.is_valid = False
        self.invalidated_at = timezone.now()
        self.save(update_fields=["is_valid", "invalidated_at"])

    def is_valid_token(self):
        """Check if token is still valid (not logged out)."""
        return self.is_valid and self.invalidated_at is None

    def __str__(self):
        return f"{self.username} ({self.token_type}) - {self.created_at}"


class UserPermission(models.Model):
    """User menu access permissions"""
    
    MENU_CHOICES = [
        ("dashboard", "Dashboard"),
        ("seaexport", "Sea Export"),
        ("seaexport.quotation", "Sea Export - Quotation"),
        ("seaexport.booking", "Sea Export - Booking"),
        ("master", "Master"),
        ("master.customer", "Master - Customer"),
        ("master.user", "Master - User"),
        ("master.currency", "Master - Currency"),
        ("master.tax", "Master - Tax"),
        ("master.billingitem", "Master - Billing Item"),
        ("master.vessel", "Master - Vessel"),
        ("master.location", "Master - Location"),
        ("master.unit", "Master - Unit"),
        ("master.port", "Master - Port"),
        ("master.airport", "Master - Airport"),
        ("master.flight", "Master - Flight"),
        ("master.cargosize", "Master - Cargo Size"),
        ("master.cargotype", "Master - Cargo Type"),
        ("master.line", "Master - Line"),
        ("report", "Report"),
        ("report.quotation", "Report - Quotation"),
        ("usercontrol", "User Control"),
        ("developer", "Developer Option"),
    ]
    
    client_id = models.CharField(max_length=50, db_index=True)
    username = models.CharField(max_length=150, db_index=True)
    menu = models.CharField(max_length=50, choices=MENU_CHOICES)
    allowed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ("client_id", "username", "menu")
        indexes = [
            models.Index(fields=['client_id', 'username']),
            models.Index(fields=['client_id', 'username', 'allowed']),
        ]
    
    def __str__(self):
        return f"{self.username}: {self.menu} - {self.allowed}"
