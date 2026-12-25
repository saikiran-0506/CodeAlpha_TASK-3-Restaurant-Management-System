from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from restaurant.views import (
    MenuItemViewSet, DiningTableViewSet, InventoryItemViewSet,
    ReservationViewSet, OrderViewSet,
)

router = DefaultRouter()
router.register("menu", MenuItemViewSet, basename="menu")
router.register("tables", DiningTableViewSet, basename="table")
router.register("inventory", InventoryItemViewSet, basename="inventory")
router.register("reservations", ReservationViewSet, basename="reservation")
router.register("orders", OrderViewSet, basename="order")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
]
