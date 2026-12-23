import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "frate_scent_dar_secret_key_2026"
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frate_scent.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            pin_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            size_label TEXT NOT NULL,
            price INTEGER NOT NULL,
            description TEXT NOT NULL,
            images_json TEXT NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_code TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            customer_phone TEXT NOT NULL,
            delivery_area TEXT NOT NULL,
            gps_lat TEXT,
            gps_lng TEXT,
            gps_link TEXT,
            items_summary TEXT NOT NULL,
            total_amount INTEGER NOT NULL,
            payment_ref TEXT NOT NULL,
            payment_status TEXT NOT NULL DEFAULT 'Imelipwa (Lipa Namba 22291424)',
            order_status TEXT NOT NULL DEFAULT 'Mpya - Inasubiri Kutumwa',
            created_at TEXT NOT NULL
        )
    """)

    cur.execute("SELECT id FROM admins WHERE username = ?", ("admin",))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            ("admin", generate_password_hash("frate2026"))
        )

    cur.execute("SELECT COUNT(*) as cnt FROM products")
    if cur.fetchone()["cnt"] == 0:
        products = [
            (
                "Frate Scent Pocket Edition (10mls)",
                "10mls",
                5000,
                "Chupa ndogo ya mfukoni (10mls) yenye harufu kali na ya kudumu siku nzima. Rahisi kubeba popote.",
                '["https://images.unsplash.com/photo-1594035910387-fea47794261f?auto=format&fit=crop&w=700&q=80","https://images.unsplash.com/photo-1523293182086-7651a899d37f?auto=format&fit=crop&w=700&q=80","/static/images/frate_hero.png"]'
            ),
            (
                "Frate Scent Classic Spray (20mls)",
                "20mls",
                10000,
                "Chupa ya kati (20mls) iliyosheheni manukato ya kifahari (Dior Sauvage, Gentlemen Givenchy & Oud).",
                '["https://images.unsplash.com/photo-1541643600914-78b084683601?auto=format&fit=crop&w=700&q=80","https://images.unsplash.com/photo-1592945403244-b3fbafd7f539?auto=format&fit=crop&w=700&q=80","/static/images/frate_30ml.png"]'
            ),
            (
                "Frate Scent Royal Bottle (30mls)",
                "30mls",
                15000,
                "Chupa kubwa ya kifahari (30mls) yenye mfuniko wa dhahabu — Expensive Smell inayodumu saa 24+.",
                '["/static/images/frate_30ml.png","/static/images/frate_hero.png","https://images.unsplash.com/photo-1587017539504-67cfbddac569?auto=format&fit=crop&w=700&q=80"]'
            )
        ]
        cur.executemany(
            "INSERT INTO products (name, size_label, price, description, images_json) VALUES (?, ?, ?, ?, ?)",
            products
        )

    conn.commit()
    conn.close()

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated

@app.route("/")
def index():
    conn = get_db()
    products = conn.execute("SELECT * FROM products ORDER BY price ASC").fetchall()
    conn.close()
    customer_info = None
    if session.get("customer_phone"):
        customer_info = {
            "name": session.get("customer_name"),
            "phone": session.get("customer_phone")
        }
    return render_template("index.html", products=products, customer=customer_info)

@app.route("/customer/auth", methods=["GET", "POST"])
def customer_auth():
    error = None
    if request.method == "POST":
        action = request.form.get("action")
        phone = request.form.get("phone", "").strip()
        pin = request.form.get("pin", "").strip()
        full_name = request.form.get("full_name", "").strip()

        conn = get_db()
        if action == "register":
            if not full_name or not phone or len(pin) < 4:
                error = "Jaza jina kamili, namba ya simu, na PIN yenye tarakimu 4 au zaidi."
            else:
                try:
                    conn.execute(
                        "INSERT INTO customers (full_name, phone, pin_hash, created_at) VALUES (?, ?, ?, ?)",
                        (full_name, phone, generate_password_hash(pin), datetime.now().strftime("%Y-%m-%d %H:%M"))
                    )
                    conn.commit()
                    session["customer_phone"] = phone
                    session["customer_name"] = full_name
                    conn.close()
                    return redirect(url_for("customer_orders"))
                except sqlite3.IntegrityError:
                    error = "Namba hii ya simu tayari imesajiliwa. Tafadhali ingia (Login)."
        else:
            user = conn.execute("SELECT * FROM customers WHERE phone = ?", (phone,)).fetchone()
            if user and check_password_hash(user["pin_hash"], pin):
                session["customer_phone"] = user["phone"]
                session["customer_name"] = user["full_name"]
                conn.close()
                return redirect(url_for("customer_orders"))
            else:
                error = "Namba ya simu au PIN si sahihi."
        conn.close()
    return render_template("customer_auth.html", error=error)

@app.route("/customer/orders")
def customer_orders():
    phone = session.get("customer_phone")
    if not phone:
        return redirect(url_for("customer_auth"))
    conn = get_db()
    orders = conn.execute(
        "SELECT * FROM orders WHERE customer_phone = ? ORDER BY id DESC", (phone,)
    ).fetchall()
    conn.close()
    return render_template("customer_orders.html", orders=orders, customer_name=session.get("customer_name"), phone=phone)

@app.route("/customer/logout")
def customer_logout():
    session.pop("customer_phone", None)
    session.pop("customer_name", None)
    return redirect(url_for("index"))

@app.route("/api/checkout", methods=["POST"])
def api_checkout():
    data = request.get_json() or {}
    name = (data.get("customer_name") or "").strip()
    phone = (data.get("customer_phone") or "").strip()
    area = (data.get("delivery_area") or "").strip()
    payment_ref = (data.get("payment_ref") or "").strip()
    items = data.get("items") or []
    total = int(data.get("total_amount") or 0)
    gps_lat = str(data.get("gps_lat") or "")
    gps_lng = str(data.get("gps_lng") or "")

    if not name or not phone or not area or not payment_ref or not items or total <= 0:
        return jsonify({"ok": False, "message": "Tafadhali jaza taarifa zote za oda na namba ya muamala."}), 400

    gps_link = f"https://maps.google.com/?q={gps_lat},{gps_lng}" if gps_lat and gps_lng else "Haikutumwa (Mteja amejaza mtaa)"
    summary_parts = [f"{it['name']} x{it['qty']} ({it['scent']})" for it in items]
    items_summary = ", ".join(summary_parts)
    order_code = f"FS-{datetime.now().strftime('%m%d%H%M%S')}"

    conn = get_db()
    conn.execute("""
        INSERT INTO orders (
            order_code, customer_name, customer_phone, delivery_area,
            gps_lat, gps_lng, gps_link, items_summary, total_amount,
            payment_ref, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        order_code, name, phone, area, gps_lat, gps_lng, gps_link,
        items_summary, total, payment_ref, datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "order_code": order_code,
        "gps_link": gps_link,
        "items_summary": items_summary,
        "total_amount": total
    })

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        conn = get_db()
        admin = conn.execute("SELECT * FROM admins WHERE username = ?", (username,)).fetchone()
        conn.close()
        if admin and check_password_hash(admin["password_hash"], password):
            session["admin_logged_in"] = True
            session["admin_user"] = username
            return redirect(url_for("admin_dashboard"))
        error = "Jina la mtumiaji au neno la siri si sahihi."
    return render_template("admin_login.html", error=error)

@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = get_db()
    orders = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    total_sales = sum(o["total_amount"] for o in orders)
    total_orders = len(orders)
    conn.close()
    return render_template("admin.html", orders=orders, total_sales=total_sales, total_orders=total_orders)

@app.route("/admin/order/<int:order_id>/status", methods=["POST"])
@admin_required
def update_order_status(order_id):
    new_status = request.form.get("order_status", "Imetumwa kwa Mteja")
    conn = get_db()
    conn.execute("UPDATE orders SET order_status = ? WHERE id = ?", (new_status, order_id))
    conn.commit()
    conn.close()
    return redirect(url_for("admin_dashboard"))

@app.route("/admin-logout")
def admin_logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="127.0.0.1", port=5000)
