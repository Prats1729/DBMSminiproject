# ShopZone – E-Commerce Mini Project

A full-stack e-commerce application built with **Flask**, **PyMySQL**, and **vanilla JavaScript** with an Amazon-inspired UI.

---

## Prerequisites

| Software | Version |
|----------|---------|
| Python   | 3.8+    |
| MySQL    | 5.7+ / 8.0+ |
| pip      | latest  |

---

## Setup Instructions

### 1. Create the Database

Open a MySQL client and run:

```sql
SOURCE schema.sql;
```

Or from the terminal:

```bash
mysql -u root -p < schema.sql
```

This creates the `miniproject` database with all tables, stored procedures, functions, triggers, and seed data (18 products, 3 sellers, 2 customers).

### 2. Configure Database Credentials

Open `main.py` and edit the `DB_CONFIG` dictionary (around line 20):

```python
DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': 'YOUR_MYSQL_PASSWORD',   # ← change this
    'database': 'miniproject',
    ...
}
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the Server

```bash
python main.py
```

### 5. Open in Browser

Navigate to **http://localhost:5000**

---

## Test Credentials

| Email               | Password |
|---------------------|----------|
| prateek@example.com | pass123  |
| ananya@example.com  | pass456  |

---

## Project Structure

```
DBMSminiproject/
├── main.py                 # Flask backend (all API routes)
├── schema.sql              # MySQL schema + seed data
├── requirements.txt        # Python dependencies
├── README.md               # This file
├── templates/
│   ├── base.html           # Shared layout (header, footer, toasts)
│   ├── index.html          # Product listing + hero + filters
│   ├── login.html          # Sign-in page
│   ├── register.html       # Registration page
│   ├── cart.html            # Shopping cart
│   ├── checkout.html        # Checkout + payment + success modal
│   ├── orders.html          # Order history
│   └── admin.html           # Dashboard (analytics)
└── static/
    ├── css/style.css        # Amazon-inspired stylesheet
    └── js/main.js           # Global JavaScript utilities
```

---

## Features

| Feature | Implementation |
|---------|---------------|
| Customer registration/login | `Customer` table, plain-text passwords |
| Product listing | Pagination, search, sort, seller filter |
| Add to cart | `/api/cart` + `GetLowStockProducts` stock check |
| Checkout | `Order` → `Order_Product` → `Payment` (triggers fire) |
| Auto stock reduction | `reduce_stock` trigger on `Order_Product` INSERT |
| Auto order completion | `update_order_status` trigger on `Payment` INSERT |
| Order totals | `GetOrderRevenue()` SQL function |
| Seller revenue | `GetSellerRevenue()` SQL function |
| Low stock alerts | `GetLowStockProducts()` stored procedure |
| Customer order counts | `GetCustomerOrderCounts()` stored procedure |
| Toast notifications | JavaScript UI banners for success/error messages |
| Responsive design | Mobile-first CSS with breakpoints |

---

## Database Schema

- **Admin** – System administrators
- **Seller** – Product sellers (managed by admin)
- **Customer** – Registered shoppers
- **Product** – Catalog items with stock tracking
- **Order** – Customer orders with status
- **Payment** – Payment records with transaction status
- **Order_Product** – Order line items (many-to-many)

### Stored Procedures
- `GetCustomerOrderCounts()` – Cursor-based customer order summary
- `GetLowStockProducts(threshold)` – Products below stock threshold

### Functions
- `GetOrderRevenue(order_id)` – Total revenue for an order
- `GetSellerRevenue(seller_id)` – Total completed-order revenue for a seller

### Triggers
- `reduce_stock` – Decrements `Product.stock_quantity` on `Order_Product` INSERT
- `update_order_status` – Sets `Order.order_status = 'Completed'` when `Payment.transaction_status = 'Success'`

---

## Tech Stack

- **Backend**: Python 3 / Flask
- **Database**: MySQL with PyMySQL driver
- **Frontend**: HTML5, CSS3, Vanilla JavaScript (fetch API)
- **Styling**: Amazon-inspired design with Inter font, responsive grid layout

---

*DBMS Mini Project – 2026*
