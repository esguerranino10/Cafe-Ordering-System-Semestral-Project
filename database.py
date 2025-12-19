# database.py
import sqlite3
import datetime
import json

DB_FILE = "cafe.db"
ADMIN_PASSWORD = "admin123"

TOPPINGS_LIST = [
    ("Boba Pearls", 15.0), ("Jelly", 12.0), ("Pudding", 18.0), ("Red Bean", 10.0),
    ("Cheese Foam", 25.0), ("Whipped Cream", 8.0), ("Chocolate Syrup", 10.0),
    ("Caramel Drizzle", 10.0), ("Sprinkles", 5.0), ("Cinnamon", 3.0),
    ("Marshmallows", 8.0), ("Oreo Crumbs", 12.0), ("Almonds", 15.0), ("Coconut Flakes", 8.0)
]

ADDONS_LIST = [
    ("Extra Shot", 20.0), ("Protein Boost", 25.0), ("Vitamin Boost", 30.0),
    ("Honey", 8.0), ("Vanilla Syrup", 10.0), ("Hazelnut Syrup", 12.0),
    ("Caramel Syrup", 12.0), ("Chocolate Sauce", 10.0), ("Condensed Milk", 8.0)
]

def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    
    # Products table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL,
            price REAL NOT NULL, description TEXT, is_active INTEGER DEFAULT 1, prep_time_minutes INTEGER DEFAULT 5
        )""")
    
    # Inventory table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            product_id INTEGER PRIMARY KEY, qty INTEGER DEFAULT 0, low_threshold INTEGER DEFAULT 5,
            FOREIGN KEY(product_id) REFERENCES products(id)
        )""")
    
    # Orders table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, queue_code TEXT, mode TEXT, created_at TEXT,
            status TEXT DEFAULT 'Preparing', total REAL, payment_type TEXT, estimated_ready_time TEXT,
            amount_paid REAL DEFAULT 0, change_given REAL DEFAULT 0, customer_name TEXT DEFAULT ''
        )""")
    
    # Order items table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER, product_id INTEGER, name TEXT,
            price REAL, quantity INTEGER, customizations TEXT, FOREIGN KEY(order_id) REFERENCES orders(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        )""")
    
    # Toppings and addons tables
    cur.execute("""
        CREATE TABLE IF NOT EXISTS toppings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, price REAL NOT NULL, is_active INTEGER DEFAULT 1
        )""")
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS addons (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, price REAL NOT NULL, is_active INTEGER DEFAULT 1
        )""")
    
    conn.commit()
    conn.close()

def seed_products():
    conn = get_conn()
    cur = conn.cursor()
    
    if cur.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        sample = [
            ("Espresso", "Coffee", 70.0, "Strong single shot", 3),
            ("Latte", "Coffee", 120.0, "Espresso with steamed milk", 5),
            ("Cappuccino", "Coffee", 130.0, "Espresso, steamed milk, foam", 5),
            ("Green Tea", "Tea", 80.0, "Fresh green tea", 2),
            ("Black Tea", "Tea", 75.0, "Classic black tea", 2),
            ("Mango Smoothie", "Fruit Drinks", 140.0, "Fresh mango with yogurt", 7),
            ("Strawberry Shake", "Fruit Drinks", 150.0, "Strawberry shake with cream", 7),
            ("Blueberry Muffin", "Pastries", 65.0, "Buttery muffin with berries", 1)
        ]
        
        for name, cat, price, desc, prep_time in sample:
            cur.execute("INSERT INTO products (name, category, price, description, prep_time_minutes) VALUES (?, ?, ?, ?, ?)",
                       (name, cat, price, desc, prep_time))
            pid = cur.lastrowid
            cur.execute("INSERT INTO inventory (product_id, qty, low_threshold) VALUES (?, ?, ?)", 
                       (pid, 20, 3))
    
    if cur.execute("SELECT COUNT(*) FROM toppings").fetchone()[0] == 0:
        cur.executemany("INSERT INTO toppings (name, price) VALUES (?, ?)", TOPPINGS_LIST)
    
    if cur.execute("SELECT COUNT(*) FROM addons").fetchone()[0] == 0:
        cur.executemany("INSERT INTO addons (name, price) VALUES (?, ?)", ADDONS_LIST)
    
    conn.commit()
    conn.close()

# Query functions
def get_categories():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM products WHERE is_active=1 ORDER BY category")
    cats = [r["category"] for r in cur.fetchall()]
    conn.close()
    return cats

def get_products():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products WHERE is_active=1 ORDER BY category, name")
    products = [dict(r) for r in cur.fetchall()]
    conn.close()
    return products

def get_toppings():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM toppings WHERE is_active=1 ORDER BY name")
    toppings = [dict(r) for r in cur.fetchall()]
    conn.close()
    return toppings

def get_addons():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM addons WHERE is_active=1 ORDER BY name")
    addons = [dict(r) for r in cur.fetchall()]
    conn.close()
    return addons

def get_inventory():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT product_id, qty FROM inventory")
    inventory = {r["product_id"]: r["qty"] for r in cur.fetchall()}
    conn.close()
    return inventory

def get_active_orders():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT queue_code, customer_name, status, created_at, estimated_ready_time 
        FROM orders WHERE status != 'Completed' 
        ORDER BY id DESC LIMIT 6
    """)
    orders = [dict(r) for r in cur.fetchall()]
    conn.close()
    return orders

def get_all_active_orders():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT queue_code, customer_name, status, mode, total, created_at, estimated_ready_time 
        FROM orders WHERE status != 'Completed' 
        ORDER BY CASE status WHEN 'Preparing' THEN 1 WHEN 'Ready for Pickup' THEN 2 ELSE 3 END, id ASC
    """)
    orders = [dict(r) for r in cur.fetchall()]
    conn.close()
    return orders

def update_order_status(queue_code, status):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE orders SET status=? WHERE queue_code=?", (status, queue_code))
    conn.commit()
    conn.close()

def get_order_details(queue_code):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders WHERE queue_code=?", (queue_code,))
    order = cur.fetchone()
    if order:
        order = dict(order)
        cur.execute("SELECT * FROM order_items WHERE order_id=?", (order['id'],))
        order['items'] = [dict(r) for r in cur.fetchall()]
    conn.close()
    return order

def get_today_sales_stats():
    conn = get_conn()
    cur = conn.cursor()
    today = datetime.date.today().isoformat()
    
    cur.execute("SELECT SUM(total) as total FROM orders WHERE date(created_at) = ? AND amount_paid > 0", (today,))
    total_sales = cur.fetchone()["total"] or 0.0
    
    cur.execute("SELECT SUM(amount_paid) as cash_collected FROM orders WHERE date(created_at) = ? AND amount_paid > 0", (today,))
    cash_collected = cur.fetchone()["cash_collected"] or 0.0
    
    cur.execute("SELECT SUM(change_given) as change_given FROM orders WHERE date(created_at) = ? AND change_given > 0", (today,))
    change_given = cur.fetchone()["change_given"] or 0.0
    
    cur.execute("""
        SELECT oi.name, SUM(oi.quantity) as sold 
        FROM order_items oi 
        JOIN orders o ON oi.order_id = o.id 
        WHERE date(o.created_at) = ? AND o.amount_paid > 0 
        GROUP BY oi.name 
        ORDER BY sold DESC 
        LIMIT 5
    """, (today,))
    best_sellers = cur.fetchall()
    
    conn.close()
    
    return {
        'total_sales': total_sales,
        'cash_collected': cash_collected,
        'change_given': change_given,
        'best_sellers': best_sellers
    }

def get_monthly_sales_stats(year=None, month=None):
    """Get sales statistics for a specific month"""
    conn = get_conn()
    cur = conn.cursor()
    
    if year is None or month is None:
        today = datetime.date.today()
        year, month = today.year, today.month
    
    # Format date range
    start_date = f"{year:04d}-{month:02d}-01"
    if month == 12:
        end_date = f"{year+1:04d}-01-01"
    else:
        end_date = f"{year:04d}-{month+1:02d}-01"
    
    # Total sales for the month
    cur.execute("""
        SELECT SUM(total) as total_sales, SUM(amount_paid) as cash_collected, 
               SUM(change_given) as change_given, COUNT(*) as order_count
        FROM orders 
        WHERE created_at >= ? AND created_at < ? AND amount_paid > 0
    """, (start_date, end_date))
    
    monthly_stats = cur.fetchone()
    
    # Best sellers for the month
    cur.execute("""
        SELECT oi.name, SUM(oi.quantity) as sold 
        FROM order_items oi 
        JOIN orders o ON oi.order_id = o.id 
        WHERE o.created_at >= ? AND o.created_at < ? AND o.amount_paid > 0 
        GROUP BY oi.name 
        ORDER BY sold DESC 
        LIMIT 5
    """, (start_date, end_date))
    
    best_sellers = cur.fetchall()
    
    # Daily breakdown
    cur.execute("""
        SELECT date(created_at) as sale_date, SUM(total) as daily_total, COUNT(*) as orders_count
        FROM orders 
        WHERE created_at >= ? AND created_at < ? AND amount_paid > 0
        GROUP BY date(created_at)
        ORDER BY sale_date
    """, (start_date, end_date))
    
    daily_breakdown = cur.fetchall()
    
    conn.close()
    
    return {
        'total_sales': monthly_stats['total_sales'] or 0.0,
        'cash_collected': monthly_stats['cash_collected'] or 0.0,
        'change_given': monthly_stats['change_given'] or 0.0,
        'order_count': monthly_stats['order_count'] or 0,
        'best_sellers': best_sellers,
        'daily_breakdown': daily_breakdown,
        'year': year,
        'month': month
    }

def get_queue_stats():
    conn = get_conn()
    cur = conn.cursor()
    today = datetime.date.today().isoformat()
    
    cur.execute("SELECT status, COUNT(*) as count FROM orders WHERE status != 'Completed' GROUP BY status")
    status_counts = {row['status']: row['count'] for row in cur.fetchall()}
    
    cur.execute("SELECT COUNT(*) as total FROM orders WHERE date(created_at) = ?", (today,))
    today_total = cur.fetchone()['total']
    
    cur.execute("SELECT COUNT(*) as completed FROM orders WHERE date(created_at) = ? AND status = 'Completed'", (today,))
    today_completed = cur.fetchone()['completed']
    
    conn.close()
    
    return {
        'status_counts': status_counts,
        'today_total': today_total,
        'today_completed': today_completed
    }

def get_low_stock_items():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT p.name, i.qty FROM inventory i JOIN products p ON i.product_id = p.id WHERE i.qty <= 3 AND p.is_active=1")
    low_stock = cur.fetchall()
    conn.close()
    return low_stock

def create_order(queue_code, mode, customer_name, total, cart):
    conn = get_conn()
    cur = conn.cursor()
    
    # Calculate estimated ready time
    now = datetime.datetime.now()
    cur.execute("SELECT estimated_ready_time FROM orders WHERE status != 'Completed' ORDER BY id DESC LIMIT 1")
    last_order = cur.fetchone()
    
    if last_order and last_order["estimated_ready_time"]:
        last_ready = datetime.datetime.fromisoformat(last_order["estimated_ready_time"])
        start_time = last_ready if last_ready > now else now
    else:
        start_time = now
    
    # Calculate total prep time
    total_prep_time = 0
    for item in cart:
        prep_time = 5  # default prep time
        extra_time = 0
        cust = item["customizations"]
        if cust.get("toppings"): 
            extra_time += len(cust["toppings"]) * 0.5
        if cust.get("addons"): 
            extra_time += len(cust["addons"]) * 0.5
        total_prep_time += (prep_time + extra_time) * item["qty"]
    
    estimated_ready = (start_time + datetime.timedelta(minutes=total_prep_time)).isoformat()
    created = now.isoformat()
    
    # Insert order
    cur.execute("""
        INSERT INTO orders (queue_code, mode, created_at, status, total, payment_type, estimated_ready_time, customer_name) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (queue_code, mode, created, "Preparing", total, "Cash", estimated_ready, customer_name))
    
    order_id = cur.lastrowid
    
    # Insert order items and update inventory
    for item in cart:
        cur.execute("""
            INSERT INTO order_items (order_id, product_id, name, price, quantity, customizations) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, (order_id, item["product_id"], item["name"], item["price"], item["qty"], json.dumps(item["customizations"])))
        
        pid = item["product_id"]
        new_qty = max(0, get_inventory().get(pid, 0) - item["qty"])
        cur.execute("UPDATE inventory SET qty=? WHERE product_id=?", (new_qty, pid))
    
    conn.commit()
    conn.close()
    return order_id

def update_payment(order_id, amount_paid, change_given):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE orders SET amount_paid = ?, change_given = ? WHERE id = ?", 
                (amount_paid, change_given, order_id))
    conn.commit()
    conn.close()

def cancel_order(order_id):
    conn = get_conn()
    cur = conn.cursor()
    
    # Restore inventory
    cur.execute("SELECT product_id, quantity FROM order_items WHERE order_id = ?", (order_id,))
    for item in cur.fetchall():
        cur.execute("UPDATE inventory SET qty = qty + ? WHERE product_id = ?", 
                   (item['quantity'], item['product_id']))
    
    # Delete related records
    cur.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
    cur.execute("DELETE FROM orders WHERE id = ?", (order_id,))
    
    conn.commit()
    conn.close()

def get_recent_orders(limit=20):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, queue_code, customer_name, status, estimated_ready_time FROM orders ORDER BY id DESC LIMIT ?", (limit,))
    orders = cur.fetchall()
    conn.close()
    return orders

def get_all_products_with_inventory():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT p.id, p.name, p.category, p.price, p.prep_time_minutes, 
               COALESCE(i.qty, 0) as stock_qty
        FROM products p 
        LEFT JOIN inventory i ON p.id = i.product_id
        WHERE p.is_active=1 
        ORDER BY p.category, p.name
    """)
    products = cur.fetchall()
    conn.close()
    return products

def add_product(name, category, price, description="", prep_time=5, initial_stock=20):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO products (name, category, price, description, prep_time_minutes) VALUES (?, ?, ?, ?, ?)",
                (name, category, price, description, prep_time))
    pid = cur.lastrowid
    cur.execute("INSERT INTO inventory (product_id, qty, low_threshold) VALUES (?, ?, ?)", 
               (pid, initial_stock, 3))
    conn.commit()
    conn.close()
    return pid

def update_product(product_id, name, category, price, description="", prep_time=5):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE products SET name=?, category=?, price=?, description=?, prep_time_minutes=? WHERE id=?",
                (name, category, price, description, prep_time, product_id))
    conn.commit()
    conn.close()

def delete_product(product_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE products SET is_active=0 WHERE id=?", (product_id,))
    conn.commit()
    conn.close()

def update_inventory(product_id, qty):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE inventory SET qty=? WHERE product_id=?", (qty, product_id))
    conn.commit()
    conn.close()

def add_topping(name, price):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO toppings (name, price) VALUES (?, ?)", (name, price))
    conn.commit()
    conn.close()

def update_topping(topping_id, name, price):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE toppings SET name=?, price=? WHERE id=?", (name, price, topping_id))
    conn.commit()
    conn.close()

def delete_topping(topping_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE toppings SET is_active=0 WHERE id=?", (topping_id,))
    conn.commit()
    conn.close()

def add_addon(name, price):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("INSERT INTO addons (name, price) VALUES (?, ?)", (name, price))
    conn.commit()
    conn.close()

def update_addon(addon_id, name, price):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE addons SET name=?, price=? WHERE id=?", (name, price, addon_id))
    conn.commit()
    conn.close()

def delete_addon(addon_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE addons SET is_active=0 WHERE id=?", (addon_id,))
    conn.commit()
    conn.close()

def get_stock_summary():
    conn = get_conn()
    cur = conn.cursor()
    
    cur.execute("SELECT COUNT(*) as total FROM products WHERE is_active=1")
    total_products = cur.fetchone()['total']
    
    cur.execute("""
        SELECT COUNT(*) as low_count 
        FROM inventory i 
        JOIN products p ON i.product_id = p.id 
        WHERE i.qty <= 3 AND p.is_active=1
    """)
    low_stock = cur.fetchone()['low_count']
    
    conn.close()
    
    return {
        'total_products': total_products,
        'low_stock': low_stock
    }