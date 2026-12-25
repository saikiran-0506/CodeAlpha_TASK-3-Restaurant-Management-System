from django.db import transaction
from django.db.models import F
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import (
    DiningTable,
    InventoryItem,
    MenuItem,
    Order,
    OrderItem,
    RecipeIngredient,
    Reservation,
)
from .serializers import (
    DiningTableSerializer,
    InventoryItemSerializer,
    MenuItemSerializer,
    OrderCreateSerializer,
    OrderSerializer,
    ReservationSerializer,
)


class PublicReadOnlyStaffWrite(permissions.BasePermission):
    """Anyone may view the public information; only staff may change it."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class MenuItemViewSet(viewsets.ModelViewSet):
    """List menu items and let staff maintain the menu."""

    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [PublicReadOnlyStaffWrite]
    search_fields = ["name", "description"]
    filterset_fields = ["is_available"]
    ordering_fields = ["name", "price"]


class DiningTableViewSet(viewsets.ModelViewSet):
    """Show dining tables and allow staff to manage them."""

    queryset = DiningTable.objects.all()
    serializer_class = DiningTableSerializer
    permission_classes = [PublicReadOnlyStaffWrite]


class InventoryItemViewSet(viewsets.ModelViewSet):
    """Inventory is private to administrators and restaurant managers."""

    queryset = InventoryItem.objects.all()
    serializer_class = InventoryItemSerializer
    permission_classes = [permissions.IsAdminUser]

    @action(detail=False, methods=["get"])
    def low_stock(self, request):
        """Return stock items that have reached their warning level."""
        low_stock_items = InventoryItem.objects.filter(
            quantity__lte=F("low_stock_threshold")
        )
        data = self.get_serializer(low_stock_items, many=True).data
        return Response(data)


class ReservationViewSet(viewsets.ModelViewSet):
    """Create and manage table reservations."""

    queryset = Reservation.objects.select_related("table").all()
    serializer_class = ReservationSerializer
    permission_classes = [PublicReadOnlyStaffWrite]
    filterset_fields = ["status", "table"]
    ordering_fields = ["starts_at", "created_at"]

    def create(self, request, *args, **kwargs):
        # Validate the request before checking the reservation calendar.
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reservation_details = serializer.validated_data

        # Two reservations conflict when their time ranges overlap.
        table_is_already_booked = Reservation.objects.filter(
            table=reservation_details["table"],
            status__in=["booked", "seated"],
            starts_at__lt=reservation_details["ends_at"],
            ends_at__gt=reservation_details["starts_at"],
        ).exists()

        if table_is_already_booked:
            return Response(
                {"detail": "This table is already reserved for that time."},
                status=status.HTTP_409_CONFLICT,
            )

        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    """Customers can see their own orders; staff can see every order."""

    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        orders = Order.objects.select_related("table").prefetch_related(
            "items__menu_item"
        )

        if self.request.user.is_staff:
            return orders

        return orders.filter(created_by=self.request.user)

    def create(self, request, *args, **kwargs):
        """Place an order and deduct its ingredients as one database operation."""
        order_form = OrderCreateSerializer(data=request.data)
        order_form.is_valid(raise_exception=True)
        order_details = order_form.validated_data

        with transaction.atomic():
            order = Order.objects.create(
                customer_name=order_details["customer_name"],
                table=order_details.get("table"),
                created_by=request.user,
            )

            order_total = 0

            for requested_item in order_details["items"]:
                menu_item = requested_item["menu_item"]
                quantity = requested_item["quantity"]

                # Lock the menu item and read its current recipe.
                menu_item = MenuItem.objects.select_for_update().get(
                    pk=menu_item.pk,
                    is_available=True,
                )

                ingredients = RecipeIngredient.objects.select_related(
                    "inventory_item"
                ).filter(menu_item=menu_item)

                # Check and deduct each ingredient. Raising an error inside
                # transaction.atomic() rolls back the entire order if stock
                # is insufficient, so no partial deduction is left behind.
                for ingredient in ingredients:
                    stock_item = InventoryItem.objects.select_for_update().get(
                        pk=ingredient.inventory_item_id
                    )
                    quantity_needed = ingredient.quantity_required * quantity

                    if stock_item.quantity < quantity_needed:
                        raise ValidationError(
                            {"detail": f"Not enough stock for {stock_item.name}."}
                        )

                    stock_item.quantity -= quantity_needed
                    stock_item.save(update_fields=["quantity"])

                OrderItem.objects.create(
                    order=order,
                    menu_item=menu_item,
                    quantity=quantity,
                    unit_price=menu_item.price,
                )
                order_total += menu_item.price * quantity

            order.total = order_total
            order.save(update_fields=["total"])

        return Response(
            OrderSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[permissions.IsAdminUser],
    )
    def update_status(self, request, pk=None):
        """Allow an administrator to move an order through its workflow."""
        order = self.get_object()
        new_status = request.data.get("status")
        allowed_statuses = dict(Order.STATUS_CHOICES)

        if new_status not in allowed_statuses:
            return Response(
                {"detail": "Please provide a valid order status."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if order.status in ["completed", "cancelled"]:
            return Response(
                {"detail": "A completed or cancelled order is already closed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = new_status
        order.save(update_fields=["status"])
        return Response(self.get_serializer(order).data)
