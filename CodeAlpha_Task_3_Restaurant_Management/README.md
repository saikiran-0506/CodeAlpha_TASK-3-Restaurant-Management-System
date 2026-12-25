# CodeAlpha Task 3 — Restaurant Management System

A Django REST Framework backend for restaurant operations. It covers menu items, dining tables, reservations, orders, recipe ingredients, inventory deduction, and low-stock reporting.

## Features
- View, search and manage menu items.
- Create and manage dining tables.
- Create reservations with table-capacity and overlapping-time checks.
- Place orders with multiple menu items.
- Automatically deduct recipe ingredients from inventory in a database transaction.
- Reject orders when stock is insufficient.
- Track order status.
- Admin-only inventory maintenance and low-stock report.

## Requirements
- Python 3.10+
- pip

## Windows installation
Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations restaurant
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open:
- API: http://127.0.0.1:8000/api/
- Admin: http://127.0.0.1:8000/admin/

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/menu/` | List menu items |
| GET | `/api/menu/{id}/` | Menu item detail |
| POST/PATCH/DELETE | `/api/menu/` or `/api/menu/{id}/` | Staff menu management |
| GET | `/api/tables/` | List tables |
| POST/PATCH/DELETE | `/api/tables/` or `/api/tables/{id}/` | Staff table management |
| GET/POST | `/api/reservations/` | List or create reservations |
| GET/PATCH/DELETE | `/api/reservations/{id}/` | Reservation detail/management |
| GET | `/api/inventory/` | List inventory (admin) |
| POST/PATCH/DELETE | `/api/inventory/` or `/api/inventory/{id}/` | Inventory management (admin) |
| GET | `/api/inventory/low_stock/` | Low-stock report (admin) |
| GET | `/api/orders/` | List your orders (staff sees all) |
| POST | `/api/orders/` | Place an order (login required) |
| POST | `/api/orders/{id}/update_status/` | Change order status (admin) |

## Example request bodies

### Create a reservation
```json
{
  "table": 1,
  "customer_name": "Asha Rao",
  "customer_email": "asha@example.com",
  "party_size": 3,
  "starts_at": "2027-01-10T19:00:00+05:30",
  "ends_at": "2027-01-10T20:30:00+05:30"
}
```

### Place an order
Login first. Then send:
```json
{
  "customer_name": "Asha Rao",
  "table": 1,
  "items": [
    {"menu_item": 1, "quantity": 2},
    {"menu_item": 2, "quantity": 1}
  ]
}
```

## Important setup for inventory automation
Create inventory items and menu items in Django Admin. Then create `RecipeIngredient` records linking each menu item to the stock item(s) it consumes. Example: one burger uses 1 bun, 1 patty and 1 cheese slice. When an order is placed, the required quantities are deducted automatically.

## Permissions
- Menu and table data can be read publicly; write operations require staff access.
- Reservations can be read publicly and managed by staff.
- Inventory endpoints require admin access.
- Orders require login; customers see only their own orders; staff can see all orders.
- Order status updates require admin access.

## Manual test checklist
1. Create a superuser and sign in at `/admin/`.
2. Add menu items, tables and inventory items.
3. Add recipe ingredients connecting menu items to stock.
4. Create two reservations for the same table with overlapping time ranges; the second should return HTTP 409.
5. Log in as a normal user and place an order; check that stock is reduced.
6. Try ordering when stock is insufficient; expect HTTP 409 and no partial stock deduction.
7. Use the admin account to update an order status and view the low-stock endpoint.

## Development note
This is an internship/demo implementation configured for local development with SQLite. Before production use, configure a strong secret key, `DEBUG=False`, allowed hosts, HTTPS, secure file/logging policies, and PostgreSQL or another production database. The sample does not include a payment gateway or external email/SMS service.


## Automated tests

Run the included tests after installing the requirements and applying migrations:

```powershell
python manage.py test restaurant
```

The tests cover public menu access, overlapping table reservations, successful inventory deduction, and rollback when stock is insufficient.
