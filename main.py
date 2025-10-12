# main.py

from flask import Flask, render_template, request, redirect, url_for, flash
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
    query = f"""
    SELECT
        p.product_ID, -- <--- ЗМІНЕНО ТУТ
        p.product_name,
        p.product_description,
        c.category_name,
        p.measurement,
        COALESCE(SUM(s.quantity), 0) AS total_quantity
    FROM product AS p
    LEFT JOIN category AS c ON p.product_category = c.category_ID
    LEFT JOIN stocks AS s ON p.product_id = s.product_ID
    GROUP BY p.product_ID, p.product_name, p.product_description, c.category_name, p.measurement;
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

@app.route('/category/add', methods=['GET', 'POST'])
def add_category():
    # Цей блок виконується, коли ви натискаєте "Зберегти" у формі
    if request.method == 'POST':
        # Отримуємо назву категорії з форми
        category_name = request.form['category_name']
        
        # Перевіряємо, чи назва не порожня
        if category_name:
            conn = get_db_connection()
            cursor = conn.cursor()
            # Вставляємо нові дані в таблицю `category`
            cursor.execute("INSERT INTO category (category_name) VALUES (%s)", (category_name,))
            conn.commit()
            cursor.close()
            conn.close()
            # Перенаправляємо користувача назад на сторінку зі списком категорій
            return redirect(url_for('list_categories'))

    # Цей рядок виконується при першому переході на сторінку (GET-запит)
    # Він просто показує сторінку з формою
    return render_template('forms/category_form.html', action='add')

# Маршрут для редагування категорії
@app.route('/category/edit/<int:category_id>', methods=['GET', 'POST'])
def edit_category(category_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Якщо ми зберігаємо форму (метод POST)
    if request.method == 'POST':
        category_name = request.form['category_name']
        if category_name:
            cursor.execute("UPDATE category SET category_name = %s WHERE category_ID = %s", (category_name, category_id))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_categories'))

    # Якщо ми просто завантажуємо сторінку (метод GET)
    # Знаходимо категорію за її ID, щоб показати поточну назву у формі
    cursor.execute("SELECT * FROM category WHERE category_ID = %s", (category_id,))
    category = cursor.fetchone()
    cursor.close()
    conn.close()
    
    # Відкриваємо ту саму форму, що й для додавання, але передаємо в неї дані про категорію
    return render_template('forms/category_form.html', action='edit', category=category)

# Маршрут для видалення категорії
@app.route('/category/delete/<int:category_id>')
def delete_category(category_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Використовуємо DELETE для видалення запису за його ID
    cursor.execute("DELETE FROM category WHERE category_ID = %s", (category_id,))
    conn.commit()
    cursor.close()
    conn.close()

    # Повертаємо користувача на сторінку зі списком категорій
    return redirect(url_for('list_categories'))

# --- CRUD для Клієнтів ---

# Маршрут для додавання нового клієнта
@app.route('/customer/add', methods=['GET', 'POST'])
def add_customer():
    if request.method == 'POST':
        customer_name = request.form['customer_name']
        contact_person = request.form['contact_person']
        phone = request.form['phone']
        
        if customer_name:
            conn = get_db_connection()
            cursor = conn.cursor()
            query = "INSERT INTO customers (Customer_Name, Contact_Person, Phone) VALUES (%s, %s, %s)"
            cursor.execute(query, (customer_name, contact_person, phone))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_customers'))

    return render_template('forms/customer_form.html', action='add')

# Маршрут для редагування клієнта
@app.route('/customer/edit/<int:customer_id>', methods=['GET', 'POST'])
def edit_customer(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        customer_name = request.form['customer_name']
        contact_person = request.form['contact_person']
        phone = request.form['phone']
        
        if customer_name:
            query = """
            UPDATE customers 
            SET Customer_Name = %s, Contact_Person = %s, Phone = %s 
            WHERE customer_ID = %s
            """
            cursor.execute(query, (customer_name, contact_person, phone, customer_id))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_customers'))

    cursor.execute("SELECT * FROM customers WHERE customer_ID = %s", (customer_id,))
    customer = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return render_template('forms/customer_form.html', action='edit', customer=customer)

# Маршрут для видалення клієнта
@app.route('/customer/delete/<int:customer_id>')
def delete_customer(customer_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM customers WHERE customer_ID = %s", (customer_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('list_customers'))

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

# Маршрут для додавання нового співробітника
@app.route('/employee/add', methods=['GET', 'POST'])
def add_employee():
    if request.method == 'POST':
        name = request.form['name']
        position = request.form['position']
        
        if name:
            conn = get_db_connection()
            cursor = conn.cursor()
            query = "INSERT INTO employee (Name, Position) VALUES (%s, %s)"
            cursor.execute(query, (name, position))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_employees'))

    return render_template('forms/employee_form.html', action='add')

# Маршрут для редагування співробітника
@app.route('/employee/edit/<int:employee_id>', methods=['GET', 'POST'])
def edit_employee(employee_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form['name']
        position = request.form['position']
        
        if name:
            query = "UPDATE employee SET Name = %s, Position = %s WHERE employee_ID = %s"
            cursor.execute(query, (name, position, employee_id))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_employees'))

    cursor.execute("SELECT * FROM employee WHERE employee_ID = %s", (employee_id,))
    employee = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return render_template('forms/employee_form.html', action='edit', employee=employee)

# Маршрут для видалення співробітника
@app.route('/employee/delete/<int:employee_id>')
def delete_employee(employee_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM employee WHERE employee_ID = %s", (employee_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('list_employees'))

# --- CRUD для Постачальників ---

# Маршрут для відображення списку постачальників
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

# Маршрут для додавання нового постачальника
@app.route('/supplier/add', methods=['GET', 'POST'])
def add_supplier():
    if request.method == 'POST':
        supplier_name = request.form['supplier_name']
        contact_person = request.form['contact_person']
        phone = request.form['phone']
        
        if supplier_name:
            conn = get_db_connection()
            cursor = conn.cursor()
            query = "INSERT INTO suppliers (supplier_NAME, Contact_Person, Phone) VALUES (%s, %s, %s)"
            cursor.execute(query, (supplier_name, contact_person, phone))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_suppliers'))

    return render_template('forms/supplier_form.html', action='add')

# Маршрут для редагування постачальника
@app.route('/supplier/edit/<int:supplier_id>', methods=['GET', 'POST'])
def edit_supplier(supplier_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        supplier_name = request.form['supplier_name']
        contact_person = request.form['contact_person']
        phone = request.form['phone']
        
        if supplier_name:
            query = """
            UPDATE suppliers 
            SET supplier_NAME = %s, Contact_Person = %s, Phone = %s 
            WHERE supplier_ID = %s
            """
            cursor.execute(query, (supplier_name, contact_person, phone, supplier_id))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_suppliers'))

    cursor.execute("SELECT * FROM suppliers WHERE supplier_ID = %s", (supplier_id,))
    supplier = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return render_template('forms/supplier_form.html', action='edit', supplier=supplier)

# Маршрут для видалення постачальника
@app.route('/supplier/delete/<int:supplier_id>')
def delete_supplier(supplier_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM suppliers WHERE supplier_ID = %s", (supplier_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('list_suppliers'))

# --- CRUD для Товарів ---

# Маршрут для додавання нового товару
@app.route('/product/add', methods=['GET', 'POST'])
def add_product():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        product_name = request.form['product_name']
        product_description = request.form['product_description']
        measurement = request.form['measurement']
        product_category = request.form['product_category']
        expiration = request.form['expiration']

        if product_name:
            query = """
            INSERT INTO product (product_name, product_description, measurement, product_category, expiration) 
            VALUES (%s, %s, %s, %s, %s)
            """
            # Якщо термін придатності не вказаний, передаємо NULL
            exp_date = expiration if expiration else None
            cursor.execute(query, (product_name, product_description, measurement, product_category, exp_date))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_products'))

    # Отримуємо список категорій для випадаючого списку у формі
    cursor.execute("SELECT * FROM category ORDER BY category_name;")
    categories = cursor.fetchall()
    cursor.close()
    conn.close()
    
    return render_template('forms/product_form.html', action='add', categories=categories)

# Маршрут для редагування товару
@app.route('/product/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        product_name = request.form['product_name']
        product_description = request.form['product_description']
        measurement = request.form['measurement']
        product_category = request.form['product_category']
        expiration = request.form['expiration']

        if product_name:
            query = """
            UPDATE product 
            SET product_name = %s, product_description = %s, measurement = %s, 
                product_category = %s, expiration = %s
            WHERE product_ID = %s
            """
            exp_date = expiration if expiration else None
            cursor.execute(query, (product_name, product_description, measurement, product_category, exp_date, product_id))
            conn.commit()
            cursor.close()
            conn.close()
            return redirect(url_for('list_products'))

    # Отримуємо дані про товар
    cursor.execute("SELECT * FROM product WHERE product_ID = %s", (product_id,))
    product = cursor.fetchone()
    
    # Отримуємо список всіх категорій для випадаючого списку
    cursor.execute("SELECT * FROM category ORDER BY category_name;")
    categories = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return render_template('forms/product_form.html', action='edit', product=product, categories=categories)

# Маршрут для видалення товару
@app.route('/product/delete/<int:product_id>')
def delete_product(product_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM product WHERE product_ID = %s", (product_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('list_products'))

# --- CRUD для Прихідних накладних ---

@app.route('/invoice/in/add', methods=['GET', 'POST'])
def add_incoming_invoice():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        # ... (отримання даних з форми, розрахунок total_amount) ...
        invoice_number = request.form['invoice_number']
        date_receipt = request.form['date_receipt']
        supplier_id = request.form['supplier_id']
        warehouse_id = request.form['warehouse_id']
        
        product_ids = request.form.getlist('product_id')
        quantities = request.form.getlist('quantity')
        unit_prices = request.form.getlist('unit_price')

        total_amount = sum([float(q) * float(p) for q, p in zip(quantities, unit_prices)])

        try:
            # ... (код для вставки в invoicein_metadata) ...
            meta_query = """
            INSERT INTO invoicein_metadata 
            (invoiceIN_number, date_receipt, supplier_id, warehouse_ID, total_amount_UAH) 
            VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(meta_query, (invoice_number, date_receipt, supplier_id, warehouse_id, total_amount))
            
            new_invoice_id = cursor.lastrowid

            for i in range(len(product_ids)):
                product_id = product_ids[i]
                quantity = float(quantities[i])
                unit_price = float(unit_prices[i])

                # ... (код для вставки в invoicein_product) ...
                prod_query = """
                INSERT INTO invoicein_product (invoiceIN_id, product_id, quantity, unit_price) 
                VALUES (%s, %s, %s, %s)
                """
                cursor.execute(prod_query, (new_invoice_id, product_id, quantity, unit_price))
                
                # --- ВИПРАВЛЕНО РЕГІСТР ТУТ ---
                # Перевіряємо, чи є вже такий товар на цьому складі
                cursor.execute("SELECT ID, quantity FROM stocks WHERE product_ID = %s AND warehouse_ID = %s", (product_id, warehouse_id))
                stock_item = cursor.fetchone()

                if stock_item:
                    # Якщо є - оновлюємо кількість
                    new_quantity = stock_item['quantity'] + quantity
                    cursor.execute("UPDATE stocks SET quantity = %s WHERE ID = %s", (new_quantity, stock_item['ID']))
                else:
                    # Якщо немає - створюємо новий запис
                    cursor.execute("INSERT INTO stocks (product_ID, warehouse_ID, quantity) VALUES (%s, %s, %s)", (product_id, warehouse_id, quantity))
                # --- КІНЕЦЬ ВИПРАВЛЕННЯ ---

            conn.commit()

        except mysql.connector.Error as err:
            conn.rollback()
            print(f"Error: {err}") # <-- Дуже важливо дивитися на цю помилку в терміналі
            return "<h1>Помилка при збереженні накладної</h1>"
        finally:
            cursor.close()
            conn.close()

        return redirect(url_for('list_incoming_invoices'))
    else:
        # ... (код для відображення форми) ...
        cursor.execute("SELECT supplier_ID, supplier_NAME FROM suppliers ORDER BY supplier_NAME;")
        suppliers = cursor.fetchall()
        
        cursor.execute("SELECT Warehouse_ID, warehouse_name FROM warehouses ORDER BY warehouse_name;")
        warehouses = cursor.fetchall()
        
        cursor.execute("SELECT product_ID, product_name FROM product ORDER BY product_name;")
        products = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return render_template('forms/invoice_in_form.html', suppliers=suppliers, warehouses=warehouses, products=products)

# --- CRUD для Видаткових накладних ---

@app.route('/invoice/out/add', methods=['GET', 'POST'])
def add_outgoing_invoice():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # --- Обробка відправленої форми ---
    if request.method == 'POST':
        # 1. Отримуємо дані
        invoice_number = request.form['invoice_number']
        shipment_date = request.form['shipment_date']
        customer_id = request.form['customer_id']
        employee_id = request.form['employee_id']
        warehouse_id = request.form['warehouse_id']
        
        product_ids = request.form.getlist('product_id')
        quantities = [float(q) for q in request.form.getlist('quantity')]
        unit_prices = [float(p) for p in request.form.getlist('unit_price')]

        try:
            # --- КРОК А: Перевірка наявності товару на складі (ВАЖЛИВО!) ---
            for i in range(len(product_ids)):
                product_id = product_ids[i]
                quantity_needed = quantities[i]
                
                cursor.execute("SELECT quantity, (SELECT product_name FROM product WHERE product_ID = %s) as name FROM stocks WHERE product_id = %s AND warehouse_id = %s", (product_id, product_id, warehouse_id))
                stock_item = cursor.fetchone()

                if not stock_item or stock_item['quantity'] < quantity_needed:
                    product_name = stock_item['name'] if stock_item else "Невідомий товар"
                    stock_quantity = stock_item['quantity'] if stock_item else 0
                    flash(f"Помилка: Недостатньо товару '{product_name}' на складі! В наявності: {stock_quantity}, потрібно: {quantity_needed}", 'danger')
                    return redirect(url_for('add_outgoing_invoice'))

            # --- Якщо всі товари є в наявності, продовжуємо ---
            
            # 2. Розраховуємо загальну суму
            total_amount = sum([q * p for q, p in zip(quantities, unit_prices)])

            # 3. Вставляємо дані в 'invoiceout_metadata'
            meta_query = """
            INSERT INTO invoiceout_metadata (invoiceOUT_number, shipment, customer_id, warehouse_id, total_amount, employee_id) 
            VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(meta_query, (invoice_number, shipment_date, customer_id, warehouse_id, total_amount, employee_id))
            
            # 4. Отримуємо ID нової накладної
            new_invoice_id = cursor.lastrowid

            # 5. Додаємо товари в 'invoiceout_product' та СПИСУЄМО із залишків
            for i in range(len(product_ids)):
                product_id = product_ids[i]
                quantity = quantities[i]
                unit_price = unit_prices[i]

                # Додаємо товар у накладну
                cursor.execute("INSERT INTO invoiceout_product (invoice_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s)", 
                               (new_invoice_id, product_id, quantity, unit_price))

                # Списуємо товар зі складу
                cursor.execute("UPDATE stocks SET quantity = quantity - %s WHERE product_id = %s AND warehouse_id = %s", 
                               (quantity, product_id, warehouse_id))
            
            conn.commit()

        except mysql.connector.Error as err:
            conn.rollback()
            print(f"Error: {err}")
            flash(f"Сталася помилка бази даних: {err}", 'danger')
            return redirect(url_for('add_outgoing_invoice'))
        finally:
            cursor.close()
            conn.close()

        return redirect(url_for('list_outgoing_invoices'))
    
    # --- Відображення порожньої форми ---
    else:
        cursor.execute("SELECT customer_ID, Customer_Name FROM customers ORDER BY Customer_Name;")
        customers = cursor.fetchall()
        
        cursor.execute("SELECT Warehouse_ID, warehouse_name FROM warehouses ORDER BY warehouse_name;")
        warehouses = cursor.fetchall()
        
        cursor.execute("SELECT product_ID, product_name FROM product ORDER BY product_name;")
        products = cursor.fetchall()

        cursor.execute("SELECT employee_ID, Name FROM employee ORDER BY Name;")
        employees = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return render_template('forms/invoice_out_form.html', customers=customers, warehouses=warehouses, products=products, employees=employees)
    
@app.route('/statistics')
def show_statistics():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # --- 1. ОНОВЛЕНИЙ ЗАПИТ: Продажі по співробітниках (за вашим методом) ---
    query_employees = """
    SELECT 
        e.Name,
        SUM(im.total_amount) as total_sales
    FROM employee e
    JOIN invoiceout_metadata im ON e.employee_ID = im.employee_id
    GROUP BY e.employee_ID
    ORDER BY total_sales DESC;
    """
    cursor.execute(query_employees)
    employee_sales_data = cursor.fetchall()
    
    employee_labels = [row['Name'] for row in employee_sales_data]
    employee_values = [float(row['total_sales']) for row in employee_sales_data]

    # --- 2. ОНОВЛЕНИЙ ЗАПИТ: Частка продажів по ТОВАРАХ ---
    query_products = """
    SELECT
        p.product_name,
        SUM(ip.quantity * ip.unit_price) as total_sales
    FROM product p
    JOIN invoiceout_product ip ON p.product_ID = ip.product_id
    GROUP BY p.product_ID
    ORDER BY total_sales DESC;
    """
    cursor.execute(query_products)
    product_sales_data = cursor.fetchall()

    # Змінюємо назви змінних для ясності
    product_labels = [row['product_name'] for row in product_sales_data]
    product_values = [float(row['total_sales']) for row in product_sales_data]

    cursor.close()
    conn.close()

    # Передаємо нові змінні у шаблон
    return render_template('statistics.html',
                           employee_labels=employee_labels,
                           employee_values=employee_values,
                           product_labels=product_labels,
                           product_values=product_values)
        
if __name__ == '__main__':
    app.run(debug=True)
    
    