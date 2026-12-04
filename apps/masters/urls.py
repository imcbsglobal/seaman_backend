from rest_framework.routers import DefaultRouter

from .views import (
    AirportViewSet,
    BillingItemViewSet,
    CargoSizeViewSet,
    CargoTypeViewSet,
    CurrencyViewSet,
    CustomerViewSet,
    FlightViewSet,
    LineViewSet,
    LocationViewSet,
    PortViewSet,
    TaxViewSet,
    UnitViewSet,
    UserViewSet,
    VesselViewSet,
)

router = DefaultRouter()
router.register("currencies", CurrencyViewSet, basename="currency")
router.register("taxes", TaxViewSet, basename="tax")
router.register("billing-items", BillingItemViewSet, basename="billing-item")
router.register("vessels", VesselViewSet, basename="vessel")
router.register("locations", LocationViewSet, basename="location")
router.register("units", UnitViewSet, basename="unit")
router.register("ports", PortViewSet, basename="port")
router.register("airports", AirportViewSet, basename="airport")
router.register("flights", FlightViewSet, basename="flight")
router.register("cargo-sizes", CargoSizeViewSet, basename="cargo-size")
router.register("cargo-types", CargoTypeViewSet, basename="cargo-type")
router.register("lines", LineViewSet, basename="line")
router.register("customers", CustomerViewSet, basename="customer")
router.register("users", UserViewSet, basename="user")

urlpatterns = router.urls