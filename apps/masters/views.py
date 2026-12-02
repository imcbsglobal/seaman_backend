from rest_framework import viewsets
from rest_framework.pagination import PageNumberPagination

from apps.accounts.models import Company
from apps.accounts.permissions import IsClientUser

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
    VesselSerializer,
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
        return self.queryset.model.objects.filter(client_id=self.request.user.client_id).only('id', 'code', 'name', 'fy_code')

    def perform_create(self, serializer):
        client_id = self.request.user.client_id
        # Get the company's fy_code for automatic population
        company = Company.objects.filter(client_id=client_id).first()
        fy_code = company.fy_code if company else ""
        serializer.save(client_id=client_id, fy_code=fy_code)


class CurrencyViewSet(ClientScopedViewSet):
    queryset = Currency.objects.all()
    serializer_class = CurrencySerializer


class TaxViewSet(ClientScopedViewSet):
    queryset = Tax.objects.all()
    serializer_class = TaxSerializer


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