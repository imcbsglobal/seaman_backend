"""
Service for syncing Master records to the central database.
Supports User, Currency, and Tax master data syncing.
"""

from apps.accounts.central import (
    post_user_to_central,
    put_user_to_central,
    delete_user_from_central,
    post_currency_to_central,
    put_currency_to_central,
    delete_currency_from_central,
    post_tax_to_central,
    put_tax_to_central,
    delete_tax_from_central,
)
from apps.accounts.services import ExternalServiceError


def sync_user_to_central(user_obj, password=None):
    """
    Sync a User Master record to the central database.
    
    Args:
        user_obj: User model instance
        password: Optional password for new users (required for POST)
    
    Returns:
        (success: bool, message: str, central_id: int or None)
    
    Raises:
        ExternalServiceError if central server is unreachable
    """
    
    try:
        import sys
        print(f"[SYNC] Starting sync_user_to_central for user: {user_obj.username}", file=sys.stderr)
        
        # Split name into first and last name
        name_parts = user_obj.name.split() if user_obj.name else []
        first_name = name_parts[0] if name_parts else user_obj.username or user_obj.code
        last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else "User"
        
        # Prepare user data for central API
        # Note: Central API requires first_name, last_name, username (not code)
        user_data = {
            "first_name": first_name,
            "last_name": last_name,
            "username": user_obj.username,  # Use actual username field
            "email": user_obj.email or "",
            "phone_number": user_obj.phone or "0000000000",  # Central API requires phone_number to not be blank - use generic default
            "user_role": "ADMIN" if user_obj.role == "admin" else "USER",
            "status": "ACTIVE" if user_obj.is_active else "INACTIVE",
            # Product access flags - at least one must be true per central API
            # Enable seaman for SEAMAN users
            "trellisco": False,
            "claudius": False,
            "melone": False,
            "tixelise": False,
            "trellisco_crm": False,
            "melone_stay": False,
            "trellisco_books": False,
            "seaman": True,  # Enable SEAMAN project for this user ✓
        }
        
        print(f"[SYNC] User data prepared: {user_data}", file=sys.stderr)
        
        # For new users, password is required
        if not user_obj.central_id:
            if password:
                user_data["password"] = password
            else:
                # Generate a temporary password if not provided
                import secrets
                user_data["password"] = secrets.token_urlsafe(12)
            
            print(f"[SYNC] New user, password set", file=sys.stderr)
        
        # POST to central if no central_id yet
        if not user_obj.central_id:
            print(f"[SYNC] Calling post_user_to_central with client_id={user_obj.client_id}", file=sys.stderr)
            status_code, response = post_user_to_central(
                user_obj.client_id,
                user_data
            )
            
            print(f"[SYNC] Response from central: status={status_code}, response={response}", file=sys.stderr)
            
            if status_code == 201:
                # Central API returns either {id: X} or {message: "..."} 
                # Try to get id from response, or use username as fallback identifier
                central_id = response.get("id")
                user_obj.central_id = central_id or 1  # Store 1 as placeholder if no id returned
                user_obj.synced_to_central = True
                user_obj.save(update_fields=["central_id", "synced_to_central"])
                print(f"[SYNC] ✓ User synced successfully, central_id={central_id}", file=sys.stderr)
                return True, "User synced to central database", central_id
            else:
                error_msg = str(response) if isinstance(response, dict) else f"Central API returned {status_code}"
                print(f"[SYNC] ✗ Sync failed: {error_msg}", file=sys.stderr)
                return False, f"Failed to sync user: {error_msg}", None
        
        # PUT to central if already synced (update)
        else:
            print(f"[SYNC] Updating existing user with central_id={user_obj.central_id}", file=sys.stderr)
            status_code, response = put_user_to_central(
                user_obj.client_id,
                user_obj.central_id,
                user_data
            )
            
            print(f"[SYNC] Update response: status={status_code}", file=sys.stderr)
            
            if status_code == 200:
                user_obj.synced_to_central = True
                user_obj.save(update_fields=["synced_to_central"])
                print(f"[SYNC] ✓ User updated successfully", file=sys.stderr)
                return True, "User updated in central database", user_obj.central_id
            else:
                error_msg = response.get("message", f"Central API returned {status_code}")
                if isinstance(response, dict):
                    error_msg = str(response)
                print(f"[SYNC] ✗ Update failed: {error_msg}", file=sys.stderr)
                return False, f"Failed to update user: {error_msg}", user_obj.central_id
    
    except ExternalServiceError as e:
        import sys
        print(f"[SYNC] ✗ ExternalServiceError: {str(e)}", file=sys.stderr)
        return False, str(e), user_obj.central_id or None
    except Exception as e:
        import sys
        print(f"[SYNC] ✗ Unexpected error: {type(e).__name__}: {str(e)}", file=sys.stderr)
        raise


def delete_user_from_central_db(user_obj):
    """
    Remove a User Master record from the central database.
    
    Args:
        user_obj: User model instance with central_id
    
    Returns:
        (success: bool, message: str)
    
    Raises:
        ExternalServiceError if central server is unreachable
    """
    
    if not user_obj.central_id:
        return False, "User not synced to central database (no central_id)"
    
    try:
        status_code = delete_user_from_central(user_obj.central_id)
        
        if status_code == 204:
            user_obj.synced_to_central = False
            user_obj.central_id = None
            user_obj.save(update_fields=["central_id", "synced_to_central"])
            return True, "User deleted from central database"
        else:
            return False, f"Central API returned {status_code}"
    
    except ExternalServiceError as e:
        return False, str(e)


# ========== Currency Master Sync ==========

def sync_currency_to_central(currency_obj):
    """
    Sync a Currency Master record to the central database.
    
    Args:
        currency_obj: Currency model instance
    
    Returns:
        (success: bool, message: str, central_id: int or None)
    
    Raises:
        ExternalServiceError if central server is unreachable
    """
    
    try:
        currency_data = {
            "code": currency_obj.code,
            "name": currency_obj.name,
            "status": currency_obj.status or "ACTIVE",
        }
        
        # POST to central if no central_id yet
        if not currency_obj.central_id:
            status_code, response = post_currency_to_central(
                currency_obj.client_id,
                currency_data
            )
            
            if status_code == 201:
                central_id = response.get("id")
                currency_obj.central_id = central_id
                currency_obj.synced_to_central = True
                currency_obj.save(update_fields=["central_id", "synced_to_central"])
                return True, "Currency synced to central database", central_id
            else:
                error_msg = str(response) if isinstance(response, dict) else f"Central API returned {status_code}"
                return False, f"Failed to sync currency: {error_msg}", None
        
        # PUT to central if already synced (update)
        else:
            status_code, response = put_currency_to_central(
                currency_obj.client_id,
                currency_obj.central_id,
                currency_data
            )
            
            if status_code == 200:
                currency_obj.synced_to_central = True
                currency_obj.save(update_fields=["synced_to_central"])
                return True, "Currency updated in central database", currency_obj.central_id
            else:
                error_msg = str(response) if isinstance(response, dict) else f"Central API returned {status_code}"
                return False, f"Failed to update currency: {error_msg}", currency_obj.central_id
    
    except ExternalServiceError as e:
        return False, str(e), currency_obj.central_id or None


def delete_currency_from_central_db(currency_obj):
    """
    Remove a Currency Master record from the central database.
    
    Args:
        currency_obj: Currency model instance with central_id
    
    Returns:
        (success: bool, message: str)
    
    Raises:
        ExternalServiceError if central server is unreachable
    """
    
    if not currency_obj.central_id:
        return False, "Currency not synced to central database (no central_id)"
    
    try:
        status_code = delete_currency_from_central(currency_obj.central_id)
        
        if status_code == 204:
            currency_obj.synced_to_central = False
            currency_obj.central_id = None
            currency_obj.save(update_fields=["central_id", "synced_to_central"])
            return True, "Currency deleted from central database"
        else:
            return False, f"Central API returned {status_code}"
    
    except ExternalServiceError as e:
        return False, str(e)


# ========== Tax Master Sync ==========

def sync_tax_to_central(tax_obj, tax_type="india"):
    """
    Sync a Tax Master record to the central database.
    
    Args:
        tax_obj: Tax model instance
        tax_type: "india" or "other" - defaults to "india"
    
    Returns:
        (success: bool, message: str, central_id: int or None)
    
    Raises:
        ExternalServiceError if central server is unreachable
    """
    
    try:
        # Prepare tax data for central API
        tax_data = {
            "code": tax_obj.code,
            "name": tax_obj.name,
            "cal_method": tax_obj.cal_method or "PERCENTAGE",
            "status": tax_obj.status or "ACTIVE",
        }
        
        # India tax includes GST components
        if tax_type == "india":
            tax_data["type"] = tax_obj.tax_type if hasattr(tax_obj, 'tax_type') else "GST"
            tax_data["cgst"] = str(tax_obj.cgst) if hasattr(tax_obj, 'cgst') else "0.00"
            tax_data["sgst"] = str(tax_obj.sgst) if hasattr(tax_obj, 'sgst') else "0.00"
            tax_data["igst"] = str(tax_obj.igst) if hasattr(tax_obj, 'igst') else "0.00"
            tax_data["gst"] = str(tax_obj.gst) if hasattr(tax_obj, 'gst') else "0.00"
        # Other country tax uses single tax rate
        else:
            tax_data["tax"] = str(tax_obj.gst) if hasattr(tax_obj, 'gst') else "0.00"
        
        # POST to central if no central_id yet
        if not tax_obj.central_id:
            status_code, response = post_tax_to_central(
                tax_obj.client_id,
                tax_data,
                tax_type=tax_type
            )
            
            if status_code == 201:
                central_id = response.get("id")
                tax_obj.central_id = central_id
                tax_obj.synced_to_central = True
                tax_obj.save(update_fields=["central_id", "synced_to_central"])
                return True, f"{tax_type.title()} tax synced to central database", central_id
            else:
                error_msg = str(response) if isinstance(response, dict) else f"Central API returned {status_code}"
                return False, f"Failed to sync tax: {error_msg}", None
        
        # PUT to central if already synced (update)
        else:
            status_code, response = put_tax_to_central(
                tax_obj.client_id,
                tax_obj.central_id,
                tax_data,
                tax_type=tax_type
            )
            
            if status_code == 200:
                tax_obj.synced_to_central = True
                tax_obj.save(update_fields=["synced_to_central"])
                return True, f"{tax_type.title()} tax updated in central database", tax_obj.central_id
            else:
                error_msg = str(response) if isinstance(response, dict) else f"Central API returned {status_code}"
                return False, f"Failed to update tax: {error_msg}", tax_obj.central_id
    
    except ExternalServiceError as e:
        return False, str(e), tax_obj.central_id or None


def delete_tax_from_central_db(tax_obj, tax_type="india"):
    """
    Remove a Tax Master record from the central database.
    
    Args:
        tax_obj: Tax model instance with central_id
        tax_type: "india" or "other" - defaults to "india"
    
    Returns:
        (success: bool, message: str)
    
    Raises:
        ExternalServiceError if central server is unreachable
    """
    
    if not tax_obj.central_id:
        return False, "Tax not synced to central database (no central_id)"
    
    try:
        status_code = delete_tax_from_central(tax_obj.central_id, tax_type=tax_type)
        
        if status_code == 204:
            tax_obj.synced_to_central = False
            tax_obj.central_id = None
            tax_obj.save(update_fields=["central_id", "synced_to_central"])
            return True, f"{tax_type.title()} tax deleted from central database"
        else:
            return False, f"Central API returned {status_code}"
    
    except ExternalServiceError as e:
        return False, str(e)
