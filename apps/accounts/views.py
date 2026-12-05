from django.shortcuts import get_object_or_404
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
            if not verify_license(client_id):
                return Response({"detail": "This Client ID is not licensed."}, status=status.HTTP_403_FORBIDDEN)

            ok, message = central_login(client_id, username, password)
            if not ok:
                return Response({"detail": message}, status=status.HTTP_401_UNAUTHORIZED)

            client, user = sync_from_central(client_id, username)
        except ExternalServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        role = "admin" if user.user_role == "ADMIN" else "user"
        
        # Create token pair (access + refresh)
        access_token, refresh_token, access_jti, refresh_jti = make_token_pair(
            role=role, username=user.username, client_id=client_id
        )
        
        # Store both tokens in database
        LoginToken.objects.create(
            token_jti=access_jti,
            token_type="access",
            client_id=client_id,
            username=user.username,
            role=role
        )
        LoginToken.objects.create(
            token_jti=refresh_jti,
            token_type="refresh",
            client_id=client_id,
            username=user.username,
            role=role,
            access_token_jti=access_jti
        )
        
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
            role="superadmin"
        )
        LoginToken.objects.create(
            token_jti=refresh_jti,
            token_type="refresh",
            client_id="",
            username=username,
            role="superadmin",
            access_token_jti=access_jti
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
            role=payload["role"]
        )
        LoginToken.objects.create(
            token_jti=new_refresh_jti,
            token_type="refresh",
            client_id=payload.get("client_id", ""),
            username=payload["username"],
            role=payload["role"],
            access_token_jti=new_access_jti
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
            code, data = patch_company(company["id"], s.validated_data)
            if code != 200:
                return central_error(code, data, "The central server rejected the update.")
            client, _ = sync_from_central(client_id, request.user.username)
        except ExternalServiceError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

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