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

if __name__ == '__main__':
    app.run(debug=True)
