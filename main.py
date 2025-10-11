# main.py

from flask import Flask, render_template
import mysql.connector
from config import DB_HOST, DB_USER, DB_PASSWORD, DB_NAME

app = Flask(__name__)

# Функція для створення підключення до БД
def get_db_connection():
    try:
        conn = mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME
        )
        return conn
    except mysql.connector.Error as e:
        print(f"Помилка підключення до бази даних: {e}")
        return None

# Початкова сторінка
@app.route('/')
def index():
    return render_template('index.html')

# Головний маршрут для відображення списку товарів
@app.route('/products')
def list_products():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)

    # SQL-запит для отримання даних про товари
    # Ми використовуємо LEFT JOIN, щоб отримати назву категорії
    # та підраховуємо загальну кількість на складах через SUM()
    query = """
    SELECT
        p.product_id,
        p.product_name,
        p.product_description,
        c.category_name,
        p.measurement,
        COALESCE(SUM(s.quantity), 0) AS total_quantity
    FROM product AS p
    LEFT JOIN category AS c ON p.product_category = c.category_id
    LEFT JOIN stocks AS s ON p.product_id = s.product_id
    GROUP BY p.product_id
    ORDER BY p.product_name;
    """

    cursor.execute(query)
    products_data = cursor.fetchall()

    cursor.close()
    conn.close()

    # Передаємо дані у HTML-шаблон
    return render_template('products.html', products=products_data)

# Новий маршрут для відображення списку таблиць
@app.route('/tables')
def show_tables():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)

    # SQL-запит для отримання списку всіх таблиць у поточній базі даних
    cursor.execute("SHOW TABLES;")
    
    # Отримуємо результат. Він буде виглядати як список словників, 
    # напр., [{'Tables_in_db_cursova': 'category'}, {'Tables_in_db_cursova': 'customers'}]
    tables_raw = cursor.fetchall()
    
    cursor.close()
    conn.close()

    # Витягуємо тільки назви таблиць у простий список
    # Це робить наш код універсальним, незалежно від назви БД
    table_names = [list(row.values())[0] for row in tables_raw]
    
    # Передаємо список назв таблиць у новий шаблон
    return render_template('tables.html', tables=table_names, db_name=DB_NAME)

@app.route('/suppliers')
def list_suppliers():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM suppliers;")
    suppliers_data = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('suppliers.html', suppliers=suppliers_data)

# Маршрут для відображення списку клієнтів
@app.route('/customers')
def list_customers():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM customers;")
    customers_data = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('customers.html', customers=customers_data)

# Маршрут для відображення списку співробітників
@app.route('/employees')
def list_employees():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM employee;")
    employees_data = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('employees.html', employees=employees_data)

@app.route('/stocks')
def list_stocks():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)
    # Запит, який об'єднує 3 таблиці: stocks, product, warehouses
    query = """
    SELECT 
        p.product_name,
        w.warehouse_name,
        s.quantity,
        p.measurement
    FROM stocks AS s
    JOIN product AS p ON s.product_id = p.product_id
    JOIN warehouses AS w ON s.warehouse_id = w.Warehouse_ID
    ORDER BY w.warehouse_name, p.product_name;
    """
    cursor.execute(query)
    stocks_data = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('stocks.html', stocks=stocks_data)

@app.route('/invoices/in')
def list_incoming_invoices():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)
    query = """
    SELECT 
        i.invoiceIN_number,
        i.date_receipt,
        s.supplier_NAME,
        w.warehouse_name,
        i.total_amount_UAH
    FROM invoicein_metadata AS i
    JOIN suppliers AS s ON i.supplier_id = s.supplier_ID
    JOIN warehouses AS w ON i.warehouse_ID = w.warehouse_ID
    ORDER BY i.invoiceIN_number;
    """
    cursor.execute(query)
    invoices_data = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('invoices_in.html', invoices=invoices_data)

@app.route('/invoices/out')
def list_outgoing_invoices():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)
    query = """
    SELECT 
        i.invoiceOUT_number,
        i.shipment,
        c.Customer_Name,
        e.Name AS employee_name,
        i.total_amount
    FROM invoiceOUT_metadata AS i
    JOIN customers AS c ON i.customer_id = c.Customer_ID
    JOIN employee AS e ON i.employee_id = e.employee_ID
    ORDER BY invoiceOUT_number;
    """
    cursor.execute(query)
    invoices_data = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('invoices_out.html', invoices=invoices_data)

@app.route('/categories')
def list_categories():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM category;")
    categories_data = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('categories.html', categories=categories_data)

@app.route('/pricing')
def show_pricing():
    conn = get_db_connection()
    if conn is None:
        return "<h1>Помилка підключення до бази даних</h1>"

    cursor = conn.cursor(dictionary=True)
    
    # Це складний запит, який робить наступне:
    # 1. Створює тимчасову таблицю `avg_purchase_prices` з середньою ціною закупівлі для кожного товару.
    # 2. Створює тимчасову таблицю `avg_sale_prices` з середньою ціною продажу для кожного товару.
    # 3. Об'єднує ці дані з основною таблицею товарів, розраховуючи націнку.
    query = """
    WITH avg_purchase_prices AS (
        SELECT 
            product_id, 
            AVG(unit_price) as avg_purchase_price
        FROM InvoiceIN_Product
        GROUP BY product_id
    ),
    avg_sale_prices AS (
        SELECT 
            product_id, 
            AVG(unit_price) as avg_sale_price
        FROM InvoiceOUT_Product
        GROUP BY product_id
    )
    SELECT 
        p.product_name,
        -- Додано функцію ROUND() для заокруглення --
        ROUND(COALESCE(sales.avg_sale_price, 0), 2) as sale_price,
        ROUND(COALESCE(purchase.avg_purchase_price, 0), 2) as purchase_price,
        ROUND((COALESCE(sales.avg_sale_price, 0) - COALESCE(purchase.avg_purchase_price, 0)), 2) as markup
    FROM product p
    LEFT JOIN avg_purchase_prices purchase ON p.product_id = purchase.product_id
    LEFT JOIN avg_sale_prices sales ON p.product_id = sales.product_id
    ORDER BY p.product_name;
    """

    cursor.execute(query)
    pricing_data = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('pricing.html', pricing_data=pricing_data)

if __name__ == '__main__':
    app.run(debug=True)
