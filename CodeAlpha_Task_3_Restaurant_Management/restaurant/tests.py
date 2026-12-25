from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import (
    DiningTable,
    InventoryItem,
    MenuItem,
    RecipeIngredient,
    Reservation,
)


User = get_user_model()


class RestaurantApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff_user = User.objects.create_user(
            username="manager",
            password="TestPassword123!",
            is_staff=True,
        )
        self.customer = User.objects.create_user(
            username="customer",
            password="TestPassword123!",
        )
        self.table = DiningTable.objects.create(number=1, capacity=4)
        self.menu_item = MenuItem.objects.create(
            name="Veg Burger",
            description="A simple vegetable burger",
            price=Decimal("120.00"),
        )
        self.stock = InventoryItem.objects.create(
            name="Burger Bun",
            quantity=Decimal("10.00"),
            unit="piece",
            low_stock_threshold=Decimal("2.00"),
        )
        RecipeIngredient.objects.create(
            menu_item=self.menu_item,
            inventory_item=self.stock,
            quantity_required=Decimal("1.00"),
        )

    def test_customer_can_view_menu(self):
        response = self.client.get("/api/menu/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Veg Burger")

    def test_reservation_rejects_overlapping_booking(self):
        start = timezone.now() + timedelta(days=1)
        Reservation.objects.create(
            table=self.table,
            customer_name="First Guest",
            customer_email="first@example.com",
            party_size=2,
            starts_at=start,
            ends_at=start + timedelta(hours=1),
        )

        self.client.force_authenticate(user=self.staff_user)
        response = self.client.post(
            "/api/reservations/",
            {
                "table": self.table.id,
                "customer_name": "Second Guest",
                "customer_email": "second@example.com",
                "party_size": 2,
                "starts_at": start + timedelta(minutes=30),
                "ends_at": start + timedelta(hours=2),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 409)

    def test_order_reduces_inventory(self):
        self.client.force_authenticate(user=self.customer)
        response = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Test Customer",
                "table": self.table.id,
                "items": [{"menu_item": self.menu_item.id, "quantity": 2}],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, Decimal("8.00"))

    def test_insufficient_stock_does_not_create_partial_order(self):
        self.stock.quantity = Decimal("1.00")
        self.stock.save()

        self.client.force_authenticate(user=self.customer)
        response = self.client.post(
            "/api/orders/",
            {
                "customer_name": "Test Customer",
                "table": self.table.id,
                "items": [{"menu_item": self.menu_item.id, "quantity": 2}],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, Decimal("1.00"))
