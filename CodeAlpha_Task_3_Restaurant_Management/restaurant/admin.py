from django.contrib import admin
from .models import (
    MenuItem, DiningTable, InventoryItem, RecipeIngredient,
    Reservation, Order, OrderItem,
)

admin.site.register(MenuItem)
admin.site.register(DiningTable)
admin.site.register(InventoryItem)
admin.site.register(RecipeIngredient)
admin.site.register(Reservation)
admin.site.register(Order)
admin.site.register(OrderItem)
