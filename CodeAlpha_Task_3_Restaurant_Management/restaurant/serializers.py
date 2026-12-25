from rest_framework import serializers

from .models import (
    DiningTable,
    InventoryItem,
    MenuItem,
    Order,
    OrderItem,
    Reservation,
)


class MenuItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItem
        fields = "__all__"


class DiningTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = DiningTable
        fields = "__all__"


class InventoryItemSerializer(serializers.ModelSerializer):
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = InventoryItem
        fields = "__all__"


class ReservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reservation
        fields = "__all__"

    def validate(self, data):
        table = data.get("table", getattr(self.instance, "table", None))
        start_time = data.get("starts_at", getattr(self.instance, "starts_at", None))
        end_time = data.get("ends_at", getattr(self.instance, "ends_at", None))
        party_size = data.get("party_size", getattr(self.instance, "party_size", None))

        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError(
                "The reservation end time must be after the start time."
            )

        if table and party_size and party_size > table.capacity:
            raise serializers.ValidationError(
                "The selected table cannot fit this many people."
            )

        if table and not table.is_active:
            raise serializers.ValidationError(
                "This table is currently unavailable."
            )

        return data


class OrderLineInputSerializer(serializers.Serializer):
    menu_item = serializers.PrimaryKeyRelatedField(
        queryset=MenuItem.objects.filter(is_available=True)
    )
    quantity = serializers.IntegerField(min_value=1)


class OrderCreateSerializer(serializers.Serializer):
    customer_name = serializers.CharField(max_length=120)
    table = serializers.PrimaryKeyRelatedField(
        queryset=DiningTable.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    items = OrderLineInputSerializer(many=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError(
                "Please add at least one item to the order."
            )
        return items


class OrderItemSerializer(serializers.ModelSerializer):
    menu_item_name = serializers.CharField(
        source="menu_item.name",
        read_only=True,
    )

    class Meta:
        model = OrderItem
        fields = ["id", "menu_item", "menu_item_name", "quantity", "unit_price"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "table",
            "customer_name",
            "created_by",
            "status",
            "total",
            "created_at",
            "items",
        ]
