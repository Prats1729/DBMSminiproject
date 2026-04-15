"""
MiniProject E-Commerce Application
Flask backend with PyMySQL for MySQL database access.
"""

import pymysql
import pymysql.cursors
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify, flash
)
from datetime import date
from functools import wraps

app = Flask(__name__)
app.secret_key = 'miniproject-secret-key-2026'

# ---------------------------------------------------------------------------
# Database connection helper
# ---------------------------------------------------------------------------
DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': '//////',          # <-- set your MySQL root password here
    'database': 'miniproject',
    'cursorclass': pymysql.cursors.DictCursor,
    'autocommit': False,
}


def get_db():
    """Return a fresh PyMySQL connection."""
    return pymysql.connect(**DB_CONFIG)


def login_required(f):
    """Decorator that redirects to login if not authenticated."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Please log in to continue.'}), 401
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    """Decorator that restricts access to admin users only."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Please log in to continue.'}), 401
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Admin access required.'}), 403
            flash('Admin access required.', 'warning')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return wrapper


def seller_or_admin_required(f):
    """Decorator that restricts access to seller or admin users."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Please log in to continue.'}), 401
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('login'))
        if session.get('role') not in ('admin', 'seller'):
            if request.path.startswith('/api/'):
                return jsonify({'error': 'Seller or Admin access required.'}), 403
            flash('Seller or Admin access required.', 'warning')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return wrapper


# =========================================================================
# PAGE ROUTES
# =========================================================================

@app.route('/')
def index():
    """Home / product listing page."""
    return render_template('index.html')


@app.route('/login', methods=['GET'])
def login():
    return render_template('login.html')


@app.route('/register', methods=['GET'])
def register():
    return render_template('register.html')


@app.route('/cart')
@login_required
def cart_page():
    return render_template('cart.html')


@app.route('/checkout')
@login_required
def checkout_page():
    return render_template('checkout.html')


@app.route('/orders')
@login_required
def orders_page():
    return render_template('orders.html')


@app.route('/admin')
@seller_or_admin_required
def admin_page():
    return render_template('admin.html')


# =========================================================================
# AUTH API
# =========================================================================

@app.route('/api/register', methods=['POST'])
def api_register():
    """Register a new customer (plain-text password, college project)."""
    data = request.get_json(force=True)
    name     = data.get('name', '').strip()
    email    = data.get('email', '').strip()
    password = data.get('password', '')
    address  = data.get('address', '').strip()
    phone    = data.get('phone', '').strip()

    if not name or not email or not password:
        return jsonify({'error': 'Name, email, and password are required.'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cur:
            # Generate next user_id
            cur.execute("SELECT IFNULL(MAX(user_id), 0) + 1 AS next_id FROM Customer")
            next_id = cur.fetchone()['next_id']

            cur.execute(
                "INSERT INTO Customer (user_id, name, email, password, address, phone) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (next_id, name, email, password, address, phone)
            )
        conn.commit()
        return jsonify({'message': 'Registration successful!', 'user_id': next_id}), 201
    except pymysql.MySQLError as e:
        conn.rollback()
        code, msg = e.args
        if code == 1062:
            return jsonify({'error': 'An account with this email already exists.'}), 409
        return jsonify({'error': f'Database error: {msg}'}), 500
    finally:
        conn.close()


@app.route('/api/login', methods=['POST'])
def api_login():
    """
    Unified login – checks Admin, Seller, or Customer table
    based on the 'role' field sent from the login form.
    Plain text password comparison (college project).
    """
    data = request.get_json(force=True)
    email    = data.get('email', '').strip()
    password = data.get('password', '')
    role     = data.get('role', 'customer').strip().lower()

    if not email or not password:
        return jsonify({'error': 'Email and password are required.'}), 400

    if role not in ('customer', 'seller', 'admin'):
        return jsonify({'error': 'Invalid role selected.'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cur:
            if role == 'customer':
                cur.execute(
                    "SELECT user_id, name, email, address, phone "
                    "FROM Customer WHERE email = %s AND password = %s",
                    (email, password)
                )
                user = cur.fetchone()
                if user:
                    session['user_id']    = user['user_id']
                    session['user_name']  = user['name']
                    session['user_email'] = user['email']
                    session['role']       = 'customer'
                    return jsonify({
                        'message': 'Login successful!',
                        'user': user,
                        'role': 'customer'
                    }), 200

            elif role == 'seller':
                cur.execute(
                    "SELECT seller_id, email "
                    "FROM Seller WHERE email = %s AND password = %s",
                    (email, password)
                )
                user = cur.fetchone()
                if user:
                    session['user_id']    = user['seller_id']
                    session['user_name']  = user['email'].split('@')[0].title()
                    session['user_email'] = user['email']
                    session['role']       = 'seller'
                    return jsonify({
                        'message': 'Seller login successful!',
                        'user': user,
                        'role': 'seller'
                    }), 200

            elif role == 'admin':
                cur.execute(
                    "SELECT admin_id, password "
                    "FROM Admin WHERE admin_id = %s AND password = %s",
                    (email, password)
                )
                user = cur.fetchone()
                if user:
                    session['user_id']    = user['admin_id']
                    session['user_name']  = f"Admin #{user['admin_id']}"
                    session['user_email'] = f"admin-{user['admin_id']}"
                    session['role']       = 'admin'
                    return jsonify({
                        'message': 'Admin login successful!',
                        'user': {'admin_id': user['admin_id']},
                        'role': 'admin'
                    }), 200

        return jsonify({'error': 'Invalid credentials.'}), 401
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully.'}), 200


@app.route('/api/me')
def api_me():
    """Return current session user info including role."""
    if 'user_id' in session:
        return jsonify({
            'user_id': session['user_id'],
            'name': session['user_name'],
            'email': session.get('user_email', ''),
            'role': session.get('role', 'customer')
        })
    return jsonify({'user_id': None}), 200


# =========================================================================
# PRODUCT API
# =========================================================================

@app.route('/api/products')
def api_products():
    """
    List products with optional search, category (seller), and pagination.
    Query params: q, seller_id, page, per_page, sort
    """
    q         = request.args.get('q', '').strip()
    seller_id = request.args.get('seller_id', type=int)
    page      = request.args.get('page', 1, type=int)
    per_page  = request.args.get('per_page', 12, type=int)
    sort      = request.args.get('sort', 'name')  # name, price_asc, price_desc, rating

    per_page = min(per_page, 50)
    offset   = (page - 1) * per_page

    base_where = "WHERE 1=1"
    params = []

    if q:
        base_where += " AND (p.name LIKE %s OR p.description LIKE %s)"
        params += [f'%{q}%', f'%{q}%']
    if seller_id:
        base_where += " AND p.seller_id = %s"
        params.append(seller_id)

    order_clause = {
        'name':       'p.name ASC',
        'price_asc':  'p.price ASC',
        'price_desc': 'p.price DESC',
        'rating':     'p.rating DESC',
    }.get(sort, 'p.name ASC')

    conn = get_db()
    try:
        with conn.cursor() as cur:
            # Total count
            cur.execute(
                f"SELECT COUNT(*) AS total FROM Product p {base_where}",
                params
            )
            total = cur.fetchone()['total']

            # Rows
            cur.execute(
                f"SELECT p.product_id, p.name, p.price, p.description, "
                f"p.stock_quantity, p.rating, p.seller_id, s.email AS seller_email "
                f"FROM Product p "
                f"LEFT JOIN Seller s ON p.seller_id = s.seller_id "
                f"{base_where} ORDER BY {order_clause} LIMIT %s OFFSET %s",
                params + [per_page, offset]
            )
            products = cur.fetchall()
            # Convert Decimal to float for JSON
            for p in products:
                p['price'] = float(p['price']) if p['price'] else 0
                p['rating'] = float(p['rating']) if p['rating'] else 0

        return jsonify({
            'products': products,
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page
        })
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/products/<int:product_id>')
def api_product_detail(product_id):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT p.*, s.email AS seller_email "
                "FROM Product p LEFT JOIN Seller s ON p.seller_id = s.seller_id "
                "WHERE p.product_id = %s",
                (product_id,)
            )
            product = cur.fetchone()
        if not product:
            return jsonify({'error': 'Product not found.'}), 404
        product['price'] = float(product['price']) if product['price'] else 0
        product['rating'] = float(product['rating']) if product['rating'] else 0
        return jsonify(product)
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


# =========================================================================
# CART API  (Server-side cart stored in session; persisted to DB on checkout)
# =========================================================================

@app.route('/api/cart', methods=['GET'])
@login_required
def api_cart_get():
    """Return the current session cart with product details."""
    cart = session.get('cart', {})  # { product_id_str: quantity }
    if not cart:
        return jsonify({'items': [], 'total': 0})

    conn = get_db()
    try:
        with conn.cursor() as cur:
            ids = [int(pid) for pid in cart.keys()]
            placeholders = ','.join(['%s'] * len(ids))
            cur.execute(
                f"SELECT product_id, name, price, stock_quantity, rating "
                f"FROM Product WHERE product_id IN ({placeholders})",
                ids
            )
            products = cur.fetchall()

        items = []
        total = 0.0
        for p in products:
            qty = cart.get(str(p['product_id']), 0)
            price = float(p['price'])
            items.append({
                'product_id': p['product_id'],
                'name': p['name'],
                'price': price,
                'stock_quantity': p['stock_quantity'],
                'rating': float(p['rating']) if p['rating'] else 0,
                'quantity': qty,
                'subtotal': round(price * qty, 2)
            })
            total += price * qty

        return jsonify({'items': items, 'total': round(total, 2)})
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/cart', methods=['POST'])
@login_required
def api_cart_add():
    """
    Add a product to the cart.
    Calls GetLowStockProducts to verify availability before adding.
    Body: { product_id: int, quantity: int }
    """
    data = request.get_json(force=True)
    product_id = data.get('product_id')
    quantity   = data.get('quantity', 1)

    if not product_id or quantity < 1:
        return jsonify({'error': 'Valid product_id and quantity are required.'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cur:
            # First check current stock directly
            cur.execute(
                "SELECT product_id, name, stock_quantity, price "
                "FROM Product WHERE product_id = %s",
                (product_id,)
            )
            product = cur.fetchone()
            if not product:
                return jsonify({'error': 'Product not found.'}), 404

            # Call GetLowStockProducts with threshold = requested quantity
            # to verify the product isn't dangerously low on stock
            cur.execute("CALL GetLowStockProducts(%s)", (quantity,))
            low_stock = cur.fetchall()
            # Consume all remaining result sets from the cursor-based procedure
            while cur.nextset():
                more = cur.fetchall()
                if more:
                    low_stock.extend(more)

            # Check if requested product is in low-stock results
            low_ids = {r['product_id'] for r in low_stock}
            if product_id in low_ids:
                return jsonify({
                    'error': f"'{product['name']}' has only {product['stock_quantity']} "
                             f"unit(s) left – cannot add {quantity}."
                }), 409

            # Also verify the total cart qty doesn't exceed stock
            cart = session.get('cart', {})
            current_qty = cart.get(str(product_id), 0)
            if current_qty + quantity > product['stock_quantity']:
                return jsonify({
                    'error': f"Only {product['stock_quantity']} unit(s) available "
                             f"(you already have {current_qty} in cart)."
                }), 409

            cart[str(product_id)] = current_qty + quantity
            session['cart'] = cart

        return jsonify({
            'message': f"Added {quantity}× {product['name']} to cart.",
            'cart_count': sum(session['cart'].values())
        }), 200
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/cart', methods=['PUT'])
@login_required
def api_cart_update():
    """Update quantity of a product in the cart. quantity=0 removes it."""
    data = request.get_json(force=True)
    product_id = str(data.get('product_id'))
    quantity   = data.get('quantity', 0)

    cart = session.get('cart', {})
    if quantity <= 0:
        cart.pop(product_id, None)
    else:
        # Verify stock
        conn = get_db()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT stock_quantity FROM Product WHERE product_id = %s",
                    (int(product_id),)
                )
                row = cur.fetchone()
                if not row:
                    return jsonify({'error': 'Product not found.'}), 404
                if quantity > row['stock_quantity']:
                    return jsonify({
                        'error': f"Only {row['stock_quantity']} unit(s) available."
                    }), 409
        except pymysql.MySQLError as e:
            return jsonify({'error': f'Database error: {e.args[1]}'}), 500
        finally:
            conn.close()
        cart[product_id] = quantity

    session['cart'] = cart
    return jsonify({
        'message': 'Cart updated.',
        'cart_count': sum(cart.values())
    })


@app.route('/api/cart', methods=['DELETE'])
@login_required
def api_cart_clear():
    session.pop('cart', None)
    return jsonify({'message': 'Cart cleared.', 'cart_count': 0})


# =========================================================================
# CHECKOUT API
# =========================================================================

@app.route('/api/checkout', methods=['POST'])
@login_required
def api_checkout():
    """
    Checkout flow:
      1. Create an Order row.
      2. Insert items into Order_Product (triggers reduce_stock).
      3. Create a Payment row with transaction_status='Success'
         (triggers update_order_status → sets order to 'Completed').
    Body: { payment_method: str }
    """
    data = request.get_json(force=True)
    payment_method = data.get('payment_method', 'Credit Card')

    cart = session.get('cart', {})
    if not cart:
        return jsonify({'error': 'Your cart is empty.'}), 400

    user_id = session['user_id']
    conn = get_db()
    try:
        with conn.cursor() as cur:
            # ----- Verify stock for all items -----
            for pid_str, qty in cart.items():
                cur.execute(
                    "SELECT product_id, name, stock_quantity FROM Product WHERE product_id = %s",
                    (int(pid_str),)
                )
                p = cur.fetchone()
                if not p:
                    conn.rollback()
                    return jsonify({'error': f'Product #{pid_str} not found.'}), 404
                if qty > p['stock_quantity']:
                    conn.rollback()
                    return jsonify({
                        'error': f"Not enough stock for '{p['name']}'. "
                                 f"Available: {p['stock_quantity']}, requested: {qty}."
                    }), 409

            # ----- Create Order -----
            cur.execute("SELECT IFNULL(MAX(order_id), 0) + 1 AS next_id FROM `Order`")
            order_id = cur.fetchone()['next_id']

            cur.execute(
                "INSERT INTO `Order` (order_id, order_status, order_date, user_id) "
                "VALUES (%s, %s, %s, %s)",
                (order_id, 'Pending', date.today().isoformat(), user_id)
            )

            # ----- Insert Order_Product rows (trigger reduce_stock fires) -----
            for pid_str, qty in cart.items():
                cur.execute(
                    "INSERT INTO Order_Product (order_id, product_id, quantity) "
                    "VALUES (%s, %s, %s)",
                    (order_id, int(pid_str), qty)
                )

            # ----- Create Payment (trigger update_order_status fires) -----
            cur.execute("SELECT IFNULL(MAX(payment_id), 0) + 1 AS next_id FROM Payment")
            payment_id = cur.fetchone()['next_id']

            cur.execute(
                "INSERT INTO Payment (payment_id, order_id, payment_method, transaction_status) "
                "VALUES (%s, %s, %s, %s)",
                (payment_id, order_id, payment_method, 'Success')
            )

            # ----- Get order total via GetOrderRevenue function -----
            cur.execute("SELECT GetOrderRevenue(%s) AS total", (order_id,))
            total = float(cur.fetchone()['total'])

        conn.commit()
        session.pop('cart', None)

        return jsonify({
            'message': 'Order placed successfully!',
            'order_id': order_id,
            'total': total,
            'status': 'Completed'
        }), 201
    except pymysql.MySQLError as e:
        conn.rollback()
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


# =========================================================================
# ORDER HISTORY API
# =========================================================================

@app.route('/api/orders')
@login_required
def api_orders():
    """Return all orders for the logged-in customer with totals via GetOrderRevenue."""
    user_id = session['user_id']
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT o.order_id, o.order_status, o.order_date, "
                "GetOrderRevenue(o.order_id) AS total "
                "FROM `Order` o WHERE o.user_id = %s "
                "ORDER BY o.order_date DESC",
                (user_id,)
            )
            orders = cur.fetchall()
            for o in orders:
                o['total'] = float(o['total']) if o['total'] else 0
                o['order_date'] = str(o['order_date'])

                # Get items per order
                cur.execute(
                    "SELECT op.product_id, p.name, op.quantity, p.price, "
                    "(op.quantity * p.price) AS subtotal "
                    "FROM Order_Product op "
                    "JOIN Product p ON op.product_id = p.product_id "
                    "WHERE op.order_id = %s",
                    (o['order_id'],)
                )
                items = cur.fetchall()
                for item in items:
                    item['price'] = float(item['price'])
                    item['subtotal'] = float(item['subtotal'])
                o['items'] = items

        return jsonify({'orders': orders})
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


# =========================================================================
# ADMIN / ANALYTICS API
# =========================================================================

@app.route('/api/admin/low-stock')
@seller_or_admin_required
def api_low_stock():
    """Call GetLowStockProducts stored procedure."""
    threshold = request.args.get('threshold', 10, type=int)
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("CALL GetLowStockProducts(%s)", (threshold,))
            results = cur.fetchall()
            # The cursor-based procedure emits one result set per row
            while cur.nextset():
                more = cur.fetchall()
                if more:
                    results.extend(more)
            for r in results:
                r['price'] = float(r['price']) if r.get('price') else 0
        return jsonify({'low_stock_products': results, 'threshold': threshold})
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/admin/customer-order-counts')
@seller_or_admin_required
def api_customer_order_counts():
    """Call GetCustomerOrderCounts stored procedure."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("CALL GetCustomerOrderCounts()")
            results = cur.fetchall()
            while cur.nextset():
                more = cur.fetchall()
                if more:
                    results.extend(more)
        return jsonify({'customer_order_counts': results})
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/admin/seller-revenue')
@seller_or_admin_required
def api_seller_revenue():
    """Get revenue for each seller using GetSellerRevenue function."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT seller_id, email FROM Seller")
            sellers = cur.fetchall()
            for s in sellers:
                cur.execute("SELECT GetSellerRevenue(%s) AS revenue", (s['seller_id'],))
                s['revenue'] = float(cur.fetchone()['revenue'])
        return jsonify({'seller_revenues': sellers})
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/admin/order-revenue/<int:order_id>')
@seller_or_admin_required
def api_order_revenue(order_id):
    """Get revenue for a specific order using GetOrderRevenue function."""
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT GetOrderRevenue(%s) AS revenue", (order_id,))
            rev = float(cur.fetchone()['revenue'])
        return jsonify({'order_id': order_id, 'revenue': rev})
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/admin/my-products')
@seller_or_admin_required
def api_my_products():
    """Return products belonging to the logged-in seller."""
    seller_id = session.get('user_id')
    if session.get('role') != 'seller':
        return jsonify({'error': 'This endpoint is for sellers only.'}), 403

    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT product_id, name, price, stock_quantity, rating "
                "FROM Product WHERE seller_id = %s ORDER BY name",
                (seller_id,)
            )
            products = cur.fetchall()
            for p in products:
                p['price'] = float(p['price']) if p['price'] else 0
                p['rating'] = float(p['rating']) if p['rating'] else 0

            # Get seller's own revenue via GetSellerRevenue function
            cur.execute("SELECT GetSellerRevenue(%s) AS revenue", (seller_id,))
            revenue = float(cur.fetchone()['revenue'])

        return jsonify({
            'products': products,
            'total_products': len(products),
            'revenue': revenue
        })
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/admin/seller-orders')
@seller_or_admin_required
def api_seller_orders():
    """Return orders that contain products belonging to the logged-in seller."""
    seller_id = session.get('user_id')
    role = session.get('role')

    conn = get_db()
    try:
        with conn.cursor() as cur:
            if role == 'seller':
                # Only orders containing this seller's products
                cur.execute(
                    "SELECT DISTINCT o.order_id, o.order_status, o.order_date, "
                    "o.user_id, c.name AS customer_name, "
                    "GetOrderRevenue(o.order_id) AS total "
                    "FROM `Order` o "
                    "JOIN Order_Product op ON o.order_id = op.order_id "
                    "JOIN Product p ON op.product_id = p.product_id "
                    "JOIN Customer c ON o.user_id = c.user_id "
                    "WHERE p.seller_id = %s "
                    "ORDER BY o.order_date DESC",
                    (seller_id,)
                )
            else:
                # Admin sees all orders
                cur.execute(
                    "SELECT o.order_id, o.order_status, o.order_date, "
                    "o.user_id, c.name AS customer_name, "
                    "GetOrderRevenue(o.order_id) AS total "
                    "FROM `Order` o "
                    "JOIN Customer c ON o.user_id = c.user_id "
                    "ORDER BY o.order_date DESC"
                )

            orders = cur.fetchall()
            for o in orders:
                o['total'] = float(o['total']) if o['total'] else 0
                o['order_date'] = str(o['order_date'])

                # Get items in each order (only this seller's products for sellers)
                if role == 'seller':
                    cur.execute(
                        "SELECT op.product_id, p.name, op.quantity, p.price, "
                        "(op.quantity * p.price) AS subtotal "
                        "FROM Order_Product op "
                        "JOIN Product p ON op.product_id = p.product_id "
                        "WHERE op.order_id = %s AND p.seller_id = %s",
                        (o['order_id'], seller_id)
                    )
                else:
                    cur.execute(
                        "SELECT op.product_id, p.name, op.quantity, p.price, "
                        "(op.quantity * p.price) AS subtotal "
                        "FROM Order_Product op "
                        "JOIN Product p ON op.product_id = p.product_id "
                        "WHERE op.order_id = %s",
                        (o['order_id'],)
                    )
                items = cur.fetchall()
                for item in items:
                    item['price'] = float(item['price'])
                    item['subtotal'] = float(item['subtotal'])
                o['items'] = items

        return jsonify({'orders': orders})
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


@app.route('/api/admin/update-order-status', methods=['POST'])
@seller_or_admin_required
def api_update_order_status():
    """Allow seller/admin to update order status (e.g., Shipped, Delivered)."""
    data = request.get_json(force=True)
    order_id = data.get('order_id')
    new_status = data.get('status', '').strip()

    allowed_statuses = ['Completed', 'Shipped', 'Delivered']
    if new_status not in allowed_statuses:
        return jsonify({'error': f'Status must be one of: {", ".join(allowed_statuses)}'}), 400

    if not order_id:
        return jsonify({'error': 'order_id is required.'}), 400

    conn = get_db()
    try:
        with conn.cursor() as cur:
            # Verify the order exists
            cur.execute("SELECT order_id, order_status FROM `Order` WHERE order_id = %s", (order_id,))
            order = cur.fetchone()
            if not order:
                return jsonify({'error': 'Order not found.'}), 404

            # Update the status
            cur.execute(
                "UPDATE `Order` SET order_status = %s WHERE order_id = %s",
                (new_status, order_id)
            )
        conn.commit()
        return jsonify({
            'message': f'Order #{order_id} status updated to {new_status}.',
            'order_id': order_id,
            'status': new_status
        })
    except pymysql.MySQLError as e:
        conn.rollback()
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


# =========================================================================
# SELLERS API (for filter dropdowns)
# =========================================================================

@app.route('/api/sellers')
def api_sellers():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT seller_id, email FROM Seller")
            sellers = cur.fetchall()
        return jsonify({'sellers': sellers})
    except pymysql.MySQLError as e:
        return jsonify({'error': f'Database error: {e.args[1]}'}), 500
    finally:
        conn.close()


# =========================================================================
# ENTRY POINT
# =========================================================================

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
