import sqlite3
import os
from flask import Flask, render_template, redirect, url_for, request, session

app = Flask(__name__)
# Secret key is required for sessions (Login/Logout)
app.secret_key = "prit_jambhulkar_final_2026"
DATABASE = 'database.db'

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    #These 'IF NOT EXISTS' lines ensure your data is NEVER deleted
    # Create Users Table
    conn.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT)')
    # Existing tables
    conn.execute('CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, sku TEXT, title TEXT, qty INTEGER, price REAL)')
    conn.execute('CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT, product_title TEXT, date TEXT, amount REAL, status TEXT)')
    conn.commit()
    conn.close()

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, password))
            conn.commit()
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            return "Username already exists!"
        finally:
            conn.close()
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        conn.close()
        if user:
            session['user'] = user['username']
            return redirect(url_for('dashboard'))
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- MAIN DASHBOARD ---

@app.route('/')
@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    
    # 1. Calculate Total Orders
    total_orders = conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0]
    
    # 2. Calculate Total Stock (Sum of all quantities)
    total_stock = conn.execute('SELECT SUM(qty) FROM products').fetchone()[0] or 0
    
    # 3. Calculate Out of Stock Count (Items where qty is 0)
    out_of_stock_count = conn.execute('SELECT COUNT(*) FROM products WHERE qty = 0').fetchone()[0]
    
    # 4. Get Data for the Chart (Top 5 products)
    products = conn.execute('SELECT title, qty FROM products LIMIT 5').fetchall()
    chart_labels = [p['title'] for p in products]
    chart_values = [p['qty'] for p in products]
    
    conn.close()
    
    return render_template('index.html', 
                           total_orders=total_orders, 
                           total_stock=total_stock, 
                           out_of_stock_count=out_of_stock_count,
                           chart_labels=chart_labels,
                           chart_values=chart_values)

# --- INVENTORY MANAGEMENT ---

@app.route('/inventory')
def inventory():
    if 'user' not in session: return redirect(url_for('login'))

    search_query = request.args.get('search', '')
    conn = get_db_connection()

    if search_query:
        #Search by Title or SKU
       query = "SELECT * FROM products WHERE title LIKE ? OR sku LIKE ?"
       products = conn.execute(query, ('%' + search_query + '%', '%' + search_query + '%')).fetchall()
    else:
        products = conn.execute("SELECT * FROM products").fetchall()
    conn.close()
    return render_template('inventory.html', products=products)

@app.route('/add_product', methods=['POST'])
def add_product():
    sku = request.form.get('sku')
    title = request.form.get('title')
    qty = int(request.form.get('qty'))
    price = float(request.form.get('price'))
    
    conn = get_db_connection()
    conn.execute('INSERT INTO products (sku, title, qty, price) VALUES (?, ?, ?, ?)', (sku, title, qty, price))
    conn.commit()
    conn.close()
    return redirect(url_for('inventory'))

@app.route('/delete_product/<int:id>')
def delete_product(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM products WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('inventory'))

@app.route('/orders')
def orders():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    # Fetch all orders from the database
    rows = conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
    conn.close()
    return render_template('orders.html', orders=rows)

# --- REPORTING & SETTINGS ---

@app.route('/reporting')
def reporting():
    if 'user' not in session: return redirect(url_for('login'))
    conn = get_db_connection()
    stock_value = conn.execute('SELECT SUM(price * qty) FROM products').fetchone()[0] or 0
    
    conn.close()
    return render_template('reporting.html', total_value=stock_value)

@app.route('/settings')
def settings():
    if 'user' not in session: return redirect(url_for('login'))
    return render_template('settings.html')

@app.route('/create_order/<int:product_id>')
def create_order(product_id):
    conn = get_db_connection()
    # 1. Get product details
    product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
    
    if product and product['qty'] > 0:
        # 2. Reduce stock by 1
        conn.execute('UPDATE products SET qty = qty - 1 WHERE id = ?', (product_id,))
        # 3. Insert into orders table
        conn.execute('INSERT INTO orders (customer, product_title, date, amount, status) VALUES (?, ?, ?, ?, ?)',
                     ('Walk-in Customer', product['title'], '2026-04-07', product['price'], 'Completed'))
        conn.commit()
    conn.close()
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True)