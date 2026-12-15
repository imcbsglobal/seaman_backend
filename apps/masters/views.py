from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.pagination import PageNumberPagination

from apps.accounts.models import Company
from apps.accounts.permissions import IsClientUser
from apps.accounts.services import ExternalServiceError

from .models import (
    Airport,
    BillingItem,
    CargoSize,
    CargoType,
    Currency,
    Customer,
    Flight,
    Line,
    Location,
    Port,
    Tax,
    Unit,
    User,
    Vessel,
)
from .serializers import (
    AirportSerializer,
    BillingItemSerializer,
    CargoSizeSerializer,
    CargoTypeSerializer,
    CurrencySerializer,
    CustomerSerializer,
    FlightSerializer,
    LineSerializer,
    LocationSerializer,
    PortSerializer,
    TaxSerializer,
    UnitSerializer,
    UserSerializer,
    VesselSerializer,
)
from .sync_to_central import (
    sync_user_to_central,
    delete_user_from_central_db,
    sync_currency_to_central,
    delete_currency_from_central_db,
    sync_tax_to_central,
    delete_tax_from_central_db,
)


class StandardPagination(PageNumberPagination):
    page_size = 100
    page_size_query_param = 'page_size'
    max_page_size = 1000


class ClientScopedViewSet(viewsets.ModelViewSet):
    """List, create, update and delete, limited to the signed-in company's rows."""

    permission_classes = [IsClientUser]
    pagination_class = StandardPagination

    def get_queryset(self):
        qs = self.queryset.model.objects.filter(client_id=self.request.user.client_id)
        # Don't use .only() restriction - let the serializer determine which fields to include
        return qs

    def perform_create(self, serializer):
        client_id = self.request.user.client_id
        # Get the company's fy_code for automatic population
        company = Company.objects.filter(client_id=client_id).first()
        fy_code = company.fy_code if company else ""
        serializer.save(client_id=client_id, fy_code=fy_code)

    @action(detail=False, methods=['post'])
    def truncate_all(self, request):
        """
        Truncate all records for the current client.
        POST /masters/<model>/truncate_all/
        """
        client_id = request.user.client_id
        queryset = self.queryset.model.objects.filter(client_id=client_id)
        count, _ = queryset.delete()
        return Response({
            'detail': f'Successfully deleted {count} records',
            'count': count
        }, status=status.HTTP_200_OK)


class CurrencyViewSet(ClientScopedViewSet):
    queryset = Currency.objects.all()
    serializer_class = CurrencySerializer
    
    def perform_create(self, serializer):
        client_id = self.request.user.client_id
        company = Company.objects.filter(client_id=client_id).first()
        fy_code = company.fy_code if company else ""
        
        # Save locally first
        currency = serializer.save(client_id=client_id, fy_code=fy_code)
        
        # Sync to central
        try:
            success, message, central_id = sync_currency_to_central(currency)
            if success:
                print(f"✓ Currency synced to central: {currency.code} (central_id: {central_id})")
            else:
                print(f"⚠ Warning: Failed to sync currency to central: {message}")
        except Exception as e:
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
    
    def perform_update(self, serializer):
        currency = serializer.save()
        
        # Sync updated currency to central
        try:
            success, message, central_id = sync_currency_to_central(currency)
            if success:
                print(f"✓ Currency updated in central: {currency.code}")
            else:
                print(f"⚠ Warning: Failed to sync currency to central: {message}")
        except Exception as e:
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
    
    def perform_destroy(self, instance):
        # Remove from central before deleting locally
        try:
            if instance.central_id:
                success, message = delete_currency_from_central_db(instance)
                if success:
                    print(f"✓ Currency removed from central: {instance.code}")
                else:
                    print(f"⚠ Warning: Failed to remove currency from central: {message}")
        except Exception as e:
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
        
        # Delete locally
        instance.delete()


class TaxViewSet(ClientScopedViewSet):
    queryset = Tax.objects.all()
    serializer_class = TaxSerializer

    @staticmethod
    def _tax_type_for_company(company):
        country = company.country if company else ""
        return "india" if country.strip().casefold() == "india" else "other"
    
    def perform_create(self, serializer):
        client_id = self.request.user.client_id
        company = Company.objects.filter(client_id=client_id).first()
        fy_code = company.fy_code if company else ""
        
        # Save locally first
        tax = serializer.save(
            client_id=client_id,
            fy_code=fy_code,
            country=company.country if company else "",
        )
        
        tax_type = self._tax_type_for_company(company)
        
        # Sync to central
        try:
            success, message, central_id = sync_tax_to_central(tax, tax_type=tax_type)
            if success:
                print(f"✓ Tax synced to central: {tax.code} (central_id: {central_id})")
            else:
                print(f"⚠ Warning: Failed to sync tax to central: {message}")
        except Exception as e:
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
    
    def perform_update(self, serializer):
        company = Company.objects.filter(client_id=self.request.user.client_id).only("country").first()
        tax = serializer.save(country=company.country if company else "")
        tax_type = self._tax_type_for_company(company)
        
        # Sync updated tax to central
        try:
            success, message, central_id = sync_tax_to_central(tax, tax_type=tax_type)
            if success:
                print(f"✓ Tax updated in central: {tax.code}")
            else:
                print(f"⚠ Warning: Failed to sync tax to central: {message}")
        except Exception as e:
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
    
    def perform_destroy(self, instance):
        company = Company.objects.filter(client_id=self.request.user.client_id).only("country").first()
        tax_type = self._tax_type_for_company(company)
        
        # Remove from central before deleting locally
        try:
            if instance.central_id:
                success, message = delete_tax_from_central_db(instance, tax_type=tax_type)
                if success:
                    print(f"✓ Tax removed from central: {instance.code}")
                else:
                    print(f"⚠ Warning: Failed to remove tax from central: {message}")
        except Exception as e:
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
        
        # Delete locally
        instance.delete()


class BillingItemViewSet(ClientScopedViewSet):
    queryset = BillingItem.objects.all()
    serializer_class = BillingItemSerializer


class VesselViewSet(ClientScopedViewSet):
    queryset = Vessel.objects.all()
    serializer_class = VesselSerializer


class LocationViewSet(ClientScopedViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer


class UnitViewSet(ClientScopedViewSet):
    queryset = Unit.objects.all()
    serializer_class = UnitSerializer


class PortViewSet(ClientScopedViewSet):
    queryset = Port.objects.all()
    serializer_class = PortSerializer


class AirportViewSet(ClientScopedViewSet):
    queryset = Airport.objects.all()
    serializer_class = AirportSerializer


class FlightViewSet(ClientScopedViewSet):
    queryset = Flight.objects.all()
    serializer_class = FlightSerializer


class CargoSizeViewSet(ClientScopedViewSet):
    queryset = CargoSize.objects.all()
    serializer_class = CargoSizeSerializer


class CargoTypeViewSet(ClientScopedViewSet):
    queryset = CargoType.objects.all()
    serializer_class = CargoTypeSerializer


class LineViewSet(ClientScopedViewSet):
    queryset = Line.objects.all()
    serializer_class = LineSerializer


class CustomerViewSet(ClientScopedViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    
    @action(detail=False, methods=['get'])
    def next_code(self, request):
        """
        Get the next customer code to be used.
        GET /masters/customers/next_code/
        """
        try:
            # Get client_id from request
            client_id = request.user.client_id
            
            # Get the last customer for this client
            last_customer = Customer.objects.filter(client_id=client_id).order_by('-id').first()
            
            if last_customer and last_customer.code and last_customer.code.startswith('CUST'):
                try:
                    # Extract the number from the code
                    last_num = int(last_customer.code.replace('CUST', ''))
                    next_num = last_num + 1
                except (ValueError, AttributeError):
                    next_num = 1
            else:
                next_num = 1
            
            next_code = f"CUST{str(next_num).zfill(3)}"
            
            return Response(
                {
                    "code": next_code,
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {
                    "error": str(e),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class UserViewSet(ClientScopedViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    
    def perform_create(self, serializer):
        client_id = self.request.user.client_id
        company = Company.objects.filter(client_id=client_id).first()
        fy_code = company.fy_code if company else ""
        
        # Save the user locally first
        user = serializer.save(client_id=client_id, fy_code=fy_code)
        
        # Sync to central database
        try:
            # Get password from request if provided
            password = self.request.data.get("password")
            success, message, central_id = sync_user_to_central(user, password)
            
            if success:
                print(f"✓ User synced to central: {user.username} (central_id: {central_id})")
            else:
                # Log the sync failure but don't block the creation
                print(f"⚠ Warning: Failed to sync user to central: {message}")
        except Exception as e:
            # Log the error but don't block the creation
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
    
    def perform_update(self, serializer):
        user = serializer.save()
        
        # Sync updated user to central
        try:
            success, message, central_id = sync_user_to_central(user)
            
            if success:
                print(f"✓ User updated in central: {user.username}")
            else:
                print(f"⚠ Warning: Failed to sync user to central: {message}")
        except Exception as e:
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
    
    def perform_destroy(self, instance):
        # Remove from central before deleting locally
        try:
            if instance.central_id:
                success, message = delete_user_from_central_db(instance)
                if success:
                    print(f"✓ User removed from central: {instance.username}")
                else:
                    print(f"⚠ Warning: Failed to remove user from central: {message}")
        except Exception as e:
            print(f"⚠ Warning: Central sync error: {type(e).__name__}: {str(e)}")
        
        # Delete locally
        instance.delete()
    
    @action(detail=True, methods=['post'])
    def sync_to_central(self, request, pk=None):
        """
        Manual action to sync a user to central database.
        POST /masters/users/{id}/sync_to_central/
        """
        user = self.get_object()
        
        try:
            password = request.data.get("password")
            success, message, central_id = sync_user_to_central(user, password)
            
            if success:
                return Response(
                    {
                        "success": True,
                        "message": message,
                        "central_id": central_id,
                    },
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {
                        "success": False,
                        "message": message,
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
        except ExternalServiceError as e:
            return Response(
                {
                    "success": False,
                    "message": str(e),
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
    
    @action(detail=False, methods=['get'])
    def next_code(self, request):
        """
        Get the next user code to be used.
        GET /masters/users/next_code/
        """
        try:
            # Get client_id from request
            client_id = request.user.client_id
            
            # Get the last user for this client
            last_user = User.objects.filter(client_id=client_id).order_by('-id').first()
            
            if last_user and last_user.code and last_user.code.startswith('USR'):
                try:
                    # Extract the number from the code
                    last_num = int(last_user.code.replace('USR', ''))
                    next_num = last_num + 1
                except (ValueError, AttributeError):
                    next_num = 1
            else:
                next_num = 1
            
            next_code = f"USR{str(next_num).zfill(3)}"
            
            return Response(
                {
                    "code": next_code,
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {
                    "error": str(e),
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )