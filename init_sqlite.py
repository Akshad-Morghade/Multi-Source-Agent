import sqlite3

def initialize_database():
    conn = sqlite3.connect("ecommerce.db")
    cursor = conn.cursor()
    
    # Create the customer_orders table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customer_orders (
            order_id TEXT PRIMARY KEY,
            customer_name TEXT NOT NULL,
            item_name TEXT NOT NULL,
            order_date TEXT NOT NULL,
            order_status TEXT NOT NULL,
            tracking_number TEXT NOT NULL,
            amount_paid TEXT NOT NULL
        )
    """)
    
    # Seed data
    orders = [
        ("ORD-77166", "Aarav Sharma", "Premium Leather Boots", "2026-06-25", "Processing", "TRK987654321", "4999"),
        ("ORD-12345", "Priya Patel", "Wireless Earbuds", "2026-06-20", "Shipped", "TRK123456789", "2499"),
        ("ORD-99999", "Rahul Kumar", "Mechanical Keyboard", "2026-06-22", "Delivered", "TRK999888777", "3999")
    ]
    
    # Insert seed data, ignoring if already exists
    cursor.executemany("""
        INSERT OR IGNORE INTO customer_orders 
        (order_id, customer_name, item_name, order_date, order_status, tracking_number, amount_paid)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, orders)
    
    conn.commit()
    conn.close()
    print("SQLite database 'ecommerce.db' initialized and seeded successfully.")

if __name__ == "__main__":
    initialize_database()