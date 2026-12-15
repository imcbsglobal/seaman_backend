from django.shortcuts import get_object_or_404
import sys
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle

from .central import central_login, fetch_company, fetch_user, patch_company, patch_user
from .crypto import decrypt, encrypt
from .models import Company, ClientUser, LoginToken
from .permissions import IsClientAdmin, IsClientUser, IsSuperAdmin
from .serializers import (
    ChangePasswordSerializer,
    ClientUserCreateSerializer,
    ClientUserUpdateSerializer,
    CompanyUpdateSerializer,
    SuperAdminLoginSerializer,
    UserLoginSerializer,
)
from .services import ExternalServiceError, fetch_client, verify_license, verify_superadmin
from .sync import sync_from_central
from .tokens import make_token_pair, read_token, verify_token_type

BAD_LOGIN = {"detail": "Invalid credentials."}


class LoginRateThrottle(AnonRateThrottle):
    """Limit login attempts to 5 per minute per IP address"""
    scope = "login"
    rate = "5/min"


def company_payload(c):
    return {
        "clientId": c.client_id,
        "company": c.company,
        "email": c.email,
        "phoneNumber": c.phone_number,
        "gstNumber": c.gst_number,
        "panNumber": c.pan_number,
        "addressLine1": c.address_line_1,
        "addressLine2": c.address_line_2,
        "city": c.city,
        "district": c.district,
        "state": c.state,
        "country": c.country,
        "currencySymbol": c.currency_symbol,
        "logoUrl": c.logo_url,
        "currencyCode": c.currency_code,
        "financialYear": {
            "code": c.fy_code,
            "from": c.fy_from_date,
            "to": c.fy_to_date,
            "status": c.fy_status,
        },
    }


class UserLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        s = UserLoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        client_id = s.validated_data["client_id"].strip()
        username = s.validated_data["username"].strip()
        password = s.validated_data["password"]

        try:
            # Parallelize: verify license and central login simultaneously
            from concurrent.futures import ThreadPoolExecutor
            import sys
            
            def check_license():
                try:
                    return verify_license(client_id)
                except Exception as e:
                    print(f"[LOGIN_LICENSE_ERROR] {str(e)}", file=sys.stderr)
                    return False
            
            def do_central_login():
                try:
                    ok, msg = central_login(client_id, username, password)
                    return (ok, msg)
                except Exception as e:
                    print(f"[LOGIN_CENTRAL_ERROR] {str(e)}", file=sys.stderr)
                    raise
            
            # Execute license check and login in parallel
            with ThreadPoolExecutor(max_workers=2) as executor:
                license_future = executor.submit(check_license)
                login_future = executor.submit(do_central_login)
                
                is_licensed = license_future.result(timeout=20)
                login_ok, login_msg = login_future.result(timeout=20)
            
            if not is_licensed:
                return Response({"detail": "This Client ID is not licensed."}, status=status.HTTP_403_FORBIDDEN)
            if not login_ok:
                return Response({"detail": login_msg}, status=status.HTTP_401_UNAUTHORIZED)

            # Sync from central (fetches company, user, financial years)
            client, user = sync_from_central(client_id, username)
        except ExternalServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        role = "admin" if user.user_role == "ADMIN" else "user"
        
        # Create token pair (access + refresh)
        access_token, refresh_token, access_jti, refresh_jti = make_token_pair(
            role=role, username=user.username, client_id=client_id
        )
        
        import sys
        print(f"[LOGIN_DEBUG] Creating tokens. Access JTI: {access_jti}, Refresh JTI: {refresh_jti}", file=sys.stderr)
        
        # Store both tokens in database using get_or_create for idempotency
        try:
            access_token_obj, access_created = LoginToken.objects.get_or_create(
                token_jti=access_jti,
                defaults={
                    'token_type': 'access',
                    'client_id': client_id,
                    'username': user.username,
                    'role': role,
                    'is_valid': True
                }
            )
            refresh_token_obj, refresh_created = LoginToken.objects.get_or_create(
                token_jti=refresh_jti,
                defaults={
                    'token_type': 'refresh',
                    'client_id': client_id,
                    'username': user.username,
                    'role': role,
                    'access_token_jti': access_jti,
                    'is_valid': True
                }
            )
            print(f"[LOGIN_DEBUG] Tokens stored successfully. Access created: {access_created}, Refresh created: {refresh_created}", file=sys.stderr)
        except Exception as e:
            print(f"[LOGIN_DEBUG] Error creating tokens: {str(e)}", file=sys.stderr)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise
        
        return Response(
            {
                "access_token": access_token,
                "refresh_token": refresh_token,
                "user": {
                    "username": user.username,
                    "clientId": client_id,
                    "role": role,
                    "name": f"{user.first_name} {user.last_name}".strip(),
                },
                "company": company_payload(client),
            }
        )


class SuperAdminLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        s = SuperAdminLoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        username = s.validated_data["username"].strip()
        password = s.validated_data["password"]

        try:
            ok = verify_superadmin(username, password)
        except ExternalServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        if not ok:
            return Response(BAD_LOGIN, status=status.HTTP_401_UNAUTHORIZED)

        # Create token pair (access + refresh)
        access_token, refresh_token, access_jti, refresh_jti = make_token_pair(
            role="superadmin", username=username
        )
        
        # Store both tokens in database
        LoginToken.objects.create(
            token_jti=access_jti,
            token_type="access",
            client_id="",
            username=username,
            role="superadmin",
            is_valid=True
        )
        LoginToken.objects.create(
            token_jti=refresh_jti,
            token_type="refresh",
            client_id="",
            username=username,
            role="superadmin",
            access_token_jti=access_jti,
            is_valid=True
        )
        
        return Response({
            "access_token": access_token,
            "refresh_token": refresh_token,
            "user": {"username": username, "role": "superadmin"}
        })



class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        u = request.user
        return Response({"username": u.username, "clientId": u.client_id, "role": u.role})


class RefreshTokenView(APIView):
    """
    Refresh endpoint: exchanges a refresh token for a new access token.
    
    New refresh token is also issued (rotation).
    Old refresh token is invalidated to prevent token reuse attacks.
    
    Request: { "refresh_token": "..." }
    Response: { "access_token": "...", "refresh_token": "..." }
    """
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        refresh_token = request.data.get("refresh_token")
        if not refresh_token:
            return Response(
                {"detail": "refresh_token is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            payload = read_token(refresh_token)
        except Exception:
            return Response(
                {"detail": "Invalid or expired refresh token"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Verify it's a refresh token
        if not verify_token_type(payload, "refresh"):
            return Response(
                {"detail": "Token is not a refresh token"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Verify refresh token exists and is valid in database
        refresh_jti = payload.get("jti")
        try:
            refresh_token_record = LoginToken.objects.get(
                token_jti=refresh_jti,
                token_type="refresh",
                is_valid=True
            )
        except LoginToken.DoesNotExist:
            return Response(
                {"detail": "Refresh token has been invalidated"},
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Create new token pair
        new_access_token, new_refresh_token, new_access_jti, new_refresh_jti = make_token_pair(
            role=payload["role"],
            username=payload["username"],
            client_id=payload.get("client_id")
        )

        # Invalidate old refresh token (rotation)
        refresh_token_record.invalidate()

        # Invalidate old access token
        try:
            old_access = LoginToken.objects.get(
                token_jti=payload.get("access_token_jti"),
                token_type="access"
            )
            old_access.invalidate()
        except LoginToken.DoesNotExist:
            pass

        # Store new tokens
        LoginToken.objects.create(
            token_jti=new_access_jti,
            token_type="access",
            client_id=payload.get("client_id", ""),
            username=payload["username"],
            role=payload["role"],
            is_valid=True
        )
        LoginToken.objects.create(
            token_jti=new_refresh_jti,
            token_type="refresh",
            client_id=payload.get("client_id", ""),
            username=payload["username"],
            role=payload["role"],
            access_token_jti=new_access_jti,
            is_valid=True
        )

        return Response({
            "access_token": new_access_token,
            "refresh_token": new_refresh_token
        })


def central_error(code, data, fallback):
    """Pass the central server's validation message through to the browser."""
    body = data if isinstance(data, dict) and data else {"detail": fallback}
    return Response(body, status=code if code in (400, 404) else 502)


class CompanyView(APIView):
    def get_permissions(self):
        return [IsClientAdmin() if self.request.method == "PATCH" else IsClientUser()]

    def get(self, request):
        client = Company.objects.filter(client_id=request.user.client_id).first()
        if not client:
            return Response({"detail": "Company details not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(company_payload(client))

    def patch(self, request):
        s = CompanyUpdateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        client_id = request.user.client_id

        try:
            company = fetch_company(client_id)
            if not company:
                return Response(
                    {"detail": "Company not found on the central server."}, status=status.HTTP_404_NOT_FOUND
                )
            
            # Prepare data for central server (exclude logo)
            central_data = {k: v for k, v in s.validated_data.items() if k != 'logo' and v is not None}
            
            # Only sync with central if there's data to send
            if central_data:
                code, data = patch_company(company["id"], central_data)
                if code != 200:
                    return central_error(code, data, "The central server rejected the update.")
                client, _ = sync_from_central(client_id, request.user.username)
            else:
                # Even if no central data, still refresh the local copy
                client, _ = sync_from_central(client_id, request.user.username)
            
            # Handle logo upload locally
            if 'logo' in s.validated_data and s.validated_data['logo']:
                try:
                    logo_file = s.validated_data['logo']
                    from django.conf import settings
                    from pathlib import Path
                    import os
                    
                    # Create logos directory if it doesn't exist
                    logos_dir = Path(settings.MEDIA_ROOT) / "logos"
                    logos_dir.mkdir(parents=True, exist_ok=True)
                    
                    # Generate filename with original extension
                    file_ext = os.path.splitext(logo_file.name)[1]
                    filename = f"logos/{client_id}_logo{file_ext}"
                    
                    # Save the file directly to media root
                    file_path = Path(settings.MEDIA_ROOT) / filename
                    
                    # Remove old logo if it exists
                    if file_path.exists():
                        file_path.unlink()
                    
                    # Write new logo file
                    with open(file_path, 'wb') as f:
                        for chunk in logo_file.chunks():
                            f.write(chunk)
                    
                    # Store relative URL in database (will work across domains)
                    logo_url = f"{settings.MEDIA_URL}{filename}"
                    
                    # Update the company object locally
                    client.logo_url = logo_url
                    client.save(update_fields=['logo_url'])
                    
                    import sys
                    print(f"[LOGO_UPLOADED] client_id={client_id}, logo_url={logo_url}, file_path={file_path}", file=sys.stderr)
                    
                except Exception as file_exc:
                    import sys
                    import traceback
                    print(f"[LOGO_UPLOAD_ERROR] {str(file_exc)}", file=sys.stderr)
                    traceback.print_exc(file=sys.stderr)
                    # Don't fail the whole request if logo upload fails
                    # but continue with the rest of the update
                
        except ExternalServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        except Exception as exc:
            import sys
            print(f"[COMPANY_UPDATE_ERROR] {str(exc)}", file=sys.stderr)
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(company_payload(client))


class ChangePasswordView(APIView):
    permission_classes = [IsClientUser]

    def post(self, request):
        s = ChangePasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        client_id, username = request.user.client_id, request.user.username

        try:
            local = ClientUser.objects.filter(client_id=client_id, username=username).first()
            central_id = local.central_id if local else None
            if not central_id:
                found = fetch_user(client_id, username)
                central_id = found.get("id") if found else None
            if not central_id:
                return Response(
                    {"detail": "User not found on the central server."}, status=status.HTTP_404_NOT_FOUND
                )

            code, data = patch_user(central_id, {"password": s.validated_data["new_password"]})
            if code != 200:
                return central_error(code, data, "The central server rejected the new password.")
        except ExternalServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response({"detail": "Password updated."})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Invalidate the current token (logout)."""
        jti = getattr(request.user, 'jti', None)
        if jti:
            try:
                token_record = LoginToken.objects.get(token_jti=jti)
                token_record.invalidate()
                return Response({"detail": "Successfully logged out."})
            except LoginToken.DoesNotExist:
                return Response({"detail": "Token not found."}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"detail": "No valid token to logout."}, status=status.HTTP_400_BAD_REQUEST)



def client_payload(info):
    return {
        "clientId": info["client_id"],
        "company": info["company"],
        "package": info["package"],
        "status": info["status"],
        "expiryDate": info["expiry_date"],
        "remainingDays": info["remaining_days"],
        "isExpired": info["is_expired"],
    }


def user_row(user, client=None):
    password = None
    if user.password_enc:
        try:
            password = decrypt(user.password_enc)
        except Exception:
            password = None
    
    return {
        "id": user.id,
        "clientId": user.client_id,
        "company": client.company if client else "",
        "username": user.username,
        "password": password,
        "isActive": user.is_active,
        "createdAt": user.created_at,
    }


class ClientLookupView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        client_id = request.query_params.get("client_id", "").strip()
        if not client_id:
            return Response({"detail": "client_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            info = fetch_client(client_id)
        except ExternalServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        if info is None:
            return Response({"detail": "No client found for this Client ID."}, status=status.HTTP_404_NOT_FOUND)
        return Response(client_payload(info))


class ClientUserListCreateView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request):
        users = list(ClientUser.objects.order_by("-created_at"))
        clients = Company.objects.in_bulk([u.client_id for u in users], field_name="client_id")
        return Response([user_row(u, clients.get(u.client_id)) for u in users])

    def post(self, request):
        s = ClientUserCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        client_id = s.validated_data["client_id"].strip()
        username = s.validated_data["username"].strip()

        try:
            info = fetch_client(client_id)
        except ExternalServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        if info is None:
            return Response({"detail": "No client found for this Client ID."}, status=status.HTTP_404_NOT_FOUND)

        if info["status"].lower() != "active" or info["is_expired"]:
            return Response({"detail": "This client's licence is not active."}, status=status.HTTP_400_BAD_REQUEST)

        if ClientUser.objects.filter(client_id=client_id, username__iexact=username).exists():
            return Response({"detail": "This username already exists for the client."}, status=status.HTTP_400_BAD_REQUEST)

        client, _ = Company.objects.update_or_create(
            client_id=client_id,
            defaults={
                "company": info["company"],
                "package": info["package"],
                "status": info["status"],
                "expiry_date": info["expiry_date"],
            },
        )
        user = ClientUser(client_id=client_id, username=username)
        user.set_password(s.validated_data["password"])
        user.password_enc = encrypt(s.validated_data["password"])
        user.save()
        return Response(user_row(user, client), status=status.HTTP_201_CREATED)


class ClientUserDetailView(APIView):
    permission_classes = [IsSuperAdmin]

    def patch(self, request, pk):
        user = get_object_or_404(ClientUser, pk=pk)
        s = ClientUserUpdateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        if "is_active" in s.validated_data:
            user.is_active = s.validated_data["is_active"]
        if "password" in s.validated_data:
            user.set_password(s.validated_data["password"])
            user.password_enc = encrypt(s.validated_data["password"])
        user.save()
        return Response(user_row(user, Company.objects.filter(client_id=user.client_id).first()))

    def delete(self, request, pk):
        get_object_or_404(ClientUser, pk=pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ClientUserPasswordView(APIView):
    permission_classes = [IsSuperAdmin]

    def get(self, request, pk):
        user = get_object_or_404(ClientUser, pk=pk)
        password = decrypt(user.password_enc) if user.password_enc else None
        if password is None:
            return Response(
                {"detail": "Password can't be viewed for this user. Reset it to view."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({"password": password})


class ClientUserTruncateView(APIView):
    permission_classes = [IsSuperAdmin]

    def post(self, request):
        """Truncate all client users."""
        ClientUser.objects.all().delete()
        return Response({"detail": "All users deleted successfully"}, status=status.HTTP_200_OK)



class ClearDeveloperDataView(APIView):
    """
    Clear selected masters and transactions data for the current client.
    This is a developer utility for clearing test data.
    
    POST /api/auth/developer/clear-data/
    Request body: {"tables": ["quotation", "customer", ...]} or empty to clear all
    """
    permission_classes = [IsClientAdmin]

    def post(self, request):
        """Truncate selected or all masters and transactions tables for current client"""
        client_id = request.user.client_id
        
        # Get selected tables from request, or use all if not provided
        selected_tables = request.data.get('tables', []) if request.data else []
        
        try:
            from apps.masters.models import (
                Airport, BillingItem, CargoSize, CargoType, Currency,
                Customer, Flight, Line, Location, Port, Tax, Unit, User, Vessel
            )
            from apps.transactions.models import Quotation
            
            # Mapping of table names to models
            # Note: QuotationLineItem is NOT included here - it cascades with Quotation deletion
            table_models = {
                'quotations': Quotation,
                'airports': Airport,
                'billing_items': BillingItem,
                'cargo_sizes': CargoSize,
                'cargo_types': CargoType,
                'currencies': Currency,
                'customers': Customer,
                'flights': Flight,
                'lines': Line,
                'locations': Location,
                'ports': Port,
                'taxes': Tax,
                'units': Unit,
                'users': User,
                'vessels': Vessel,
            }
            
            # If no specific tables selected, clear all
            if not selected_tables:
                selected_tables = list(table_models.keys())
            
            # Determine order of deletion (handle dependencies)
            # Transactions must be deleted before masters
            deletion_order = [
                'quotations',  # This cascades and deletes QuotationLineItems automatically
                'airports',
                'billing_items',
                'cargo_sizes',
                'cargo_types',
                'currencies',
                'customers',
                'flights',
                'lines',
                'locations',
                'ports',
                'taxes',
                'units',
                'users',
                'vessels',
            ]
            
            # Only delete tables that are selected
            selected_order = [t for t in deletion_order if t in selected_tables]
            
            # Execute deletion and track results
            summary = {}
            total_deleted = 0
            
            for table_name in selected_order:
                model = table_models[table_name]
                deleted_count, _ = model.objects.filter(client_id=client_id).delete()
                summary[table_name] = deleted_count
                total_deleted += deleted_count
            
            # Reset sequences for PostgreSQL to restart IDs from 1
            from django.db import connection
            with connection.cursor() as cursor:
                # Map table names to their actual database table and sequence names
                table_sequence_map = {
                    'quotations': 'transactions_quotation',
                    'airports': 'masters_airport',
                    'billing_items': 'masters_billingitem',
                    'cargo_sizes': 'masters_cargosize',
                    'cargo_types': 'masters_cargotype',
                    'customers': 'masters_customer',
                    'flights': 'masters_flight',
                    'lines': 'masters_line',
                    'locations': 'masters_location',
                    'ports': 'masters_port',
                    'units': 'masters_unit',
                    'vessels': 'masters_vessel',
                }
                
                for table_name in selected_order:
                    if table_name in table_sequence_map:
                        table_db_name = table_sequence_map[table_name]
                        sequence_name = f"{table_db_name}_id_seq"
                        
                        try:
                            # Reset sequence to 1
                            cursor.execute(f"ALTER SEQUENCE {sequence_name} RESTART WITH 1;")
                        except Exception as seq_error:
                            # Silently continue if sequence doesn't exist
                            print(f"[SEQUENCE_RESET] Warning resetting {sequence_name}: {str(seq_error)}", file=sys.stderr)
            
            return Response({
                'detail': f'Successfully cleared {len(selected_order)} table(s)',
                'summary': summary,
                'total_deleted': total_deleted,
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return Response({
                'detail': f'Error clearing data: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class UserPermissionsView(APIView):
    """Get/update user permissions for menu access"""

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated(), IsClientUser()]
        return [IsAuthenticated(), IsClientAdmin()]
    
    def get(self, request, username):
        """Get all permissions for a user"""
        if request.user.role != "admin" and request.user.username != username:
            return Response(
                {"error": "You can only view your own permissions"},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get client_id from JWT token (request.user)
        client_id = getattr(request.user, 'client_id', None)
        
        if not client_id:
            return Response(
                {"error": "Client ID not found in authentication token"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get all available menus
        from .models import UserPermission
        all_menus = dict(UserPermission.MENU_CHOICES)
        
        # Get user's permissions from database
        user_perms = UserPermission.objects.filter(
            client_id=client_id,
            username=username
        ).values_list('menu', 'allowed')
        
        perm_dict = {menu: allowed for menu, allowed in user_perms}
        
        # Build response with all menus and their permission status
        result = []
        for menu_key, menu_label in all_menus.items():
            # Default to False if no permission record (deny access by default)
            # This is the safest default - only grant what's explicitly allowed
            allowed = perm_dict.get(menu_key, False)
            result.append({
                "menu": menu_key,
                "label": menu_label,
                "allowed": allowed
            })
        
        return Response(result)
    
    def patch(self, request, username):
        """Update permissions for a user"""
        # Get client_id from JWT token (request.user)
        client_id = getattr(request.user, 'client_id', None)
        
        if not client_id:
            return Response(
                {"error": "Client ID not found in authentication token"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        permissions = request.data.get('permissions', {})
        
        from .models import UserPermission
        
        # Update or create permissions
        for menu, allowed in permissions.items():
            UserPermission.objects.update_or_create(
                client_id=client_id,
                username=username,
                menu=menu,
                defaults={'allowed': allowed}
            )
        
        return Response({"detail": "Permissions updated"}, status=status.HTTP_200_OK)


class UserControlListView(APIView):
    """Get all users in a company for user control assignment"""
    permission_classes = [IsAuthenticated, IsClientAdmin]
    
    def get(self, request):
        """List all users in the company from User Master"""
        import sys
        
        # Get client_id from request.user (populated by JWT token)
        client_id = getattr(request.user, 'client_id', None)
        
        print(f"\n=== UserControlListView DEBUG ===", file=sys.stderr)
        print(f"User: {request.user}", file=sys.stderr)
        print(f"User class: {type(request.user).__name__}", file=sys.stderr)
        print(f"Client ID: {client_id}", file=sys.stderr)
        
        if not client_id:
            print(f"ERROR: client_id is None!", file=sys.stderr)
            return Response([], status=200)  # Return empty for now
        
        # Query from User Master (apps.masters.User) instead of ClientUser
        from apps.masters.models import User as UserMaster
        
        users_qs = UserMaster.objects.filter(client_id=client_id, is_active=True)
        users_list = list(users_qs.values('username', 'name', 'email', 'phone').order_by('name'))
        
        print(f"Query: client_id={client_id}, is_active=True", file=sys.stderr)
        print(f"Results: {len(users_list)} users", file=sys.stderr)
        for u in users_list:
            print(f"  - {u['name']} ({u['username']})", file=sys.stderr)
        
        return Response(users_list)
