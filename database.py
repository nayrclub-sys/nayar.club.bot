
import sqlite3
import json

DATABASE_NAME = "products.db"

def init_db():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            size TEXT,
            color TEXT,
            price INTEGER,
            stock INTEGER,
            photo TEXT
        )
    """)
    conn.commit()
    conn.close()

def add_product(code, name, size, color, price, stock, photo):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO products (code, name, size, color, price, stock, photo)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (code, name, size, color, price, stock, photo))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False # Product with this code already exists
    finally:
        conn.close()

def update_product(code, name=None, size=None, color=None, price=None, stock=None, photo=None):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    updates = []
    params = []
    if name is not None:
        updates.append("name = ?")
        params.append(name)
    if size is not None:
        updates.append("size = ?")
        params.append(size)
    if color is not None:
        updates.append("color = ?")
        params.append(color)
    if price is not None:
        updates.append("price = ?")
        params.append(price)
    if stock is not None:
        updates.append("stock = ?")
        params.append(stock)
    if photo is not None:
        updates.append("photo = ?")
        params.append(photo)

    if not updates:
        return False # No fields to update

    params.append(code)
    query = f"UPDATE products SET {', '.join(updates)} WHERE code = ?"
    cursor.execute(query, tuple(params))
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    return rows_affected > 0

def delete_product(code):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM products WHERE code = ?", (code,))
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    return rows_affected > 0

def get_all_products():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT code, name, size, color, price, stock, photo FROM products")
    rows = cursor.fetchall()
    conn.close()
    products = []
    for row in rows:
        products.append({
            "Code": row[0],
            "Name": row[1],
            "Size": row[2],
            "Color": row[3],
            "Price": row[4],
            "Stock": row[5],
            "Photo": row[6]
        })
    return products

def find_product(query):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    query_like = f"%{query.lower()}%"
    cursor.execute("""
        SELECT code, name, size, color, price, stock, photo FROM products
        WHERE LOWER(code) LIKE ? OR LOWER(name) LIKE ? OR LOWER(color) LIKE ? OR LOWER(size) LIKE ?
    """, (query_like, query_like, query_like, query_like))
    rows = cursor.fetchall()
    conn.close()
    products = []
    for row in rows:
        products.append({
            "Code": row[0],
            "Name": row[1],
            "Size": row[2],
            "Color": row[3],
            "Price": row[4],
            "Stock": row[5],
            "Photo": row[6]
        })
    return products

def get_product_by_code(code):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT code, name, size, color, price, stock, photo FROM products WHERE code = ?", (code,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "Code": row[0],
            "Name": row[1],
            "Size": row[2],
            "Color": row[3],
            "Price": row[4],
            "Stock": row[5],
            "Photo": row[6]
        }
    return None

def update_product_stock(code, new_stock):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE products SET stock = ? WHERE code = ?", (new_stock, code))
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    return rows_affected > 0

if __name__ == '__main__':
    init_db()
    print("Database initialized.")

    # Add some sample products
    add_product("101", "T-Shirt", "M", "Red", 15000, 10, "https://i.imgur.com/example1.jpg")
    add_product("102", "Jeans", "L", "Blue", 35000, 5, "https://i.imgur.com/example2.jpg")
    add_product("103", "Hoodie", "S", "Black", 25000, 3, "https://i.imgur.com/example3.jpg")
    add_product("104", "Dress", "S", "Green", 40000, 8, "https://i.imgur.com/example4.jpg")
    add_product("105", "Shirt", "XL", "White", 20000, 12, "https://i.imgur.com/example5.jpg")

    print("All products:", get_all_products())
    print("Found 'T-Shirt':", find_product("T-Shirt"))
    print("Details for 101:", get_product_by_code("101"))
    update_product_stock("101", 8)
    print("Updated stock for 101:", get_product_by_code("101"))
    delete_product("102")
    print("All products after deletion:", get_all_products())
