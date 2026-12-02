import sqlite3

DB_NAME = "pharmacy.db"


# ==============================
# DATABASE CONNECTION
# ==============================

def get_connection():
    return sqlite3.connect(DB_NAME)


# ==============================
# DATABASE INITIALIZATION
# ==============================

def initialize_database():
    conn = get_connection()
    cursor = conn.cursor()

    # Medicines table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS medicines (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            drug_name TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT,
            quantity INTEGER NOT NULL DEFAULT 0
        )
    """)

    # Orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            drug_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            total REAL NOT NULL,
            status TEXT DEFAULT 'pending'
        )
    """)

    # Insert medicines only if they don't already exist
    medicines = [
        ("aspirin", "Aspirin", 5.99, "Pain relief medicine", 30),
        ("paracetamol", "Paracetamol", 3.99, "Pain and fever relief", 50),
        ("ibuprofen", "Ibuprofen", 6.99, "Pain and inflammation relief", 40),
        ("cetirizine", "Cetirizine", 4.99, "Antihistamine for allergies", 25),
        ("amoxicillin", "Amoxicillin", 8.99, "Antibiotic", 20),
        ("omeprazole", "Omeprazole", 7.99, "Acidity and gastric medicine", 30),
        ("vitamin c", "Vitamin C", 5.49, "Vitamin supplement", 35),
        ("cough syrup", "Cough Syrup", 9.99, "Cough relief syrup", 15),
        ("antacid", "Antacid", 4.49, "Relief from acidity", 40),
        ("multivitamin", "Multivitamin", 10.99, "Multivitamin supplement", 25)
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO medicines
        (drug_name, name, price, description, quantity)
        VALUES (?, ?, ?, ?, ?)
    """, medicines)

    conn.commit()
    conn.close()


# ==============================
# GET MEDICINE INFORMATION
# ==============================

def get_drug_info(drug_name):

    if not drug_name or not drug_name.strip():
        return {"error": "Medicine name is required."}

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name, price, description, quantity
        FROM medicines
        WHERE LOWER(drug_name) = LOWER(?)
    """, (drug_name.strip(),))

    medicine = cursor.fetchone()
    conn.close()

    if medicine is None:
        return {"error": "Medicine not found."}

    return {
        "name": medicine[0],
        "price": medicine[1],
        "description": medicine[2],
        "quantity": medicine[3]
    }


# ==============================
# PLACE ORDER
# ==============================

def place_order(customer_name, drug_name, quantity):

    # Validate customer name
    if not customer_name or not customer_name.strip():
        return {"error": "Customer name is required."}

    # Validate medicine name
    if not drug_name or not drug_name.strip():
        return {"error": "Medicine name is required."}

    # Validate quantity
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity <= 0:
        return {"error": "Quantity must be a positive integer."}

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # Get medicine information
        cursor.execute("""
            SELECT name, price, quantity
            FROM medicines
            WHERE LOWER(drug_name) = LOWER(?)
        """, (drug_name.strip(),))

        medicine = cursor.fetchone()

        if medicine is None:
            return {"error": "Medicine not found."}

        medicine_name, price, stock = medicine

        # Check stock
        if quantity > stock:
            return {
                "error": f"Insufficient stock. Available quantity: {stock}"
            }

        # Calculate total
        total = round(price * quantity, 2)

        # Reduce stock
        cursor.execute("""
            UPDATE medicines
            SET quantity = quantity - ?
            WHERE LOWER(drug_name) = LOWER(?)
        """, (quantity, drug_name.strip()))

        # Create order
        cursor.execute("""
            INSERT INTO orders
            (customer_name, drug_name, quantity, total, status)
            VALUES (?, ?, ?, ?, 'pending')
        """, (
            customer_name.strip(),
            medicine_name,
            quantity,
            total
        ))

        order_id = cursor.lastrowid

        conn.commit()

        return {
            "success": True,
            "order_id": order_id,
            "customer_name": customer_name.strip(),
            "medicine": medicine_name,
            "quantity": quantity,
            "price_per_unit": price,
            "total": total,
            "status": "pending",
            "message": "Order placed successfully."
        }

    except Exception as e:
        conn.rollback()
        return {"error": f"Order failed: {str(e)}"}

    finally:
        conn.close()


# ==============================
# LOOKUP ORDER
# ==============================

def lookup_order(order_id):

    if isinstance(order_id, bool) or not isinstance(order_id, int) or order_id <= 0:
        return {"error": "Invalid order ID."}

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, customer_name, drug_name, quantity, total, status
        FROM orders
        WHERE id = ?
    """, (order_id,))

    order = cursor.fetchone()
    conn.close()

    if order is None:
        return {"error": "Order not found."}

    return {
        "order_id": order[0],
        "customer_name": order[1],
        "medicine": order[2],
        "quantity": order[3],
        "total": order[4],
        "status": order[5]
    }


# ==============================
# CANCEL ORDER
# ==============================

def cancel_order(order_id):

    if isinstance(order_id, bool) or not isinstance(order_id, int) or order_id <= 0:
        return {"error": "Invalid order ID."}

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # Find order
        cursor.execute("""
            SELECT drug_name, quantity, status
            FROM orders
            WHERE id = ?
        """, (order_id,))

        order = cursor.fetchone()

        if order is None:
            return {"error": "Order not found."}

        drug_name, quantity, status = order

        # Only pending orders can be cancelled
        if status != "pending":
            return {
                "error": f"Order cannot be cancelled. Current status: {status}"
            }

        # Restore inventory
        cursor.execute("""
            UPDATE medicines
            SET quantity = quantity + ?
            WHERE LOWER(drug_name) = LOWER(?)
        """, (quantity, drug_name))

        # Update order status
        cursor.execute("""
            UPDATE orders
            SET status = 'cancelled'
            WHERE id = ?
        """, (order_id,))

        conn.commit()

        return {
            "success": True,
            "order_id": order_id,
            "status": "cancelled",
            "message": "Order cancelled successfully."
        }

    except Exception as e:
        conn.rollback()
        return {"error": f"Cancellation failed: {str(e)}"}

    finally:
        conn.close()


# ==============================
# FUNCTION MAP
# ==============================

FUNCTION_MAP = {
    "get_drug_info": get_drug_info,
    "place_order": place_order,
    "lookup_order": lookup_order,
    "cancel_order": cancel_order
}


# ==============================
# INITIALIZE DATABASE
# ==============================

initialize_database()