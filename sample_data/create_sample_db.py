"""Create a sample SQLite database for testing the Text2SQL agent."""
import sqlite3
from datetime import datetime, timedelta
import random

def create_sample_database(db_path="sample.db"):
    """Create a sample sales database with realistic data."""
    
    # Connect to SQLite database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create regions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS regions (
            region_id INTEGER PRIMARY KEY,
            region_name TEXT NOT NULL,
            country TEXT NOT NULL
        )
    """)
    
    # Create products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            product_id INTEGER PRIMARY KEY,
            product_name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL
        )
    """)
    
    # Create customers table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name TEXT NOT NULL,
            email TEXT NOT NULL,
            region_id INTEGER,
            FOREIGN KEY (region_id) REFERENCES regions(region_id)
        )
    """)
    
    # Create sales table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            sale_id INTEGER PRIMARY KEY,
            customer_id INTEGER,
            product_id INTEGER,
            quantity INTEGER NOT NULL,
            sale_date TEXT NOT NULL,
            total_amount REAL NOT NULL,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
            FOREIGN KEY (product_id) REFERENCES products(product_id)
        )
    """)
    
    # Insert sample regions
    regions = [
        (1, "North America", "USA"),
        (2, "Europe", "UK"),
        (3, "Asia Pacific", "Singapore"),
        (4, "Latin America", "Brazil")
    ]
    cursor.executemany("INSERT OR IGNORE INTO regions VALUES (?, ?, ?)", regions)
    
    # Insert sample products
    products = [
        (1, "Laptop Pro", "Electronics", 1299.99),
        (2, "Wireless Mouse", "Electronics", 29.99),
        (3, "Office Chair", "Furniture", 249.99),
        (4, "Standing Desk", "Furniture", 599.99),
        (5, "Monitor 27\"", "Electronics", 349.99),
        (6, "Keyboard Mechanical", "Electronics", 129.99),
        (7, "Desk Lamp", "Furniture", 49.99),
        (8, "Webcam HD", "Electronics", 89.99),
        (9, "Headphones", "Electronics", 199.99),
        (10, "Notebook Set", "Office Supplies", 19.99)
    ]
    cursor.executemany("INSERT OR IGNORE INTO products VALUES (?, ?, ?, ?)", products)
    
    # Insert sample customers
    customers = [
        (1, "John Smith", "john.smith@email.com", 1),
        (2, "Emma Johnson", "emma.j@email.com", 1),
        (3, "Oliver Brown", "oliver.b@email.com", 2),
        (4, "Sophia Davis", "sophia.d@email.com", 2),
        (5, "Liam Wilson", "liam.w@email.com", 3),
        (6, "Ava Martinez", "ava.m@email.com", 3),
        (7, "Noah Anderson", "noah.a@email.com", 4),
        (8, "Isabella Taylor", "isabella.t@email.com", 4),
        (9, "James Thomas", "james.t@email.com", 1),
        (10, "Mia Garcia", "mia.g@email.com", 2)
    ]
    cursor.executemany("INSERT OR IGNORE INTO customers VALUES (?, ?, ?, ?)", customers)
    
    # Insert sample sales (last 3 months)
    sales = []
    sale_id = 1
    base_date = datetime.now() - timedelta(days=90)
    
    for _ in range(100):  # Generate 100 sales records
        customer_id = random.randint(1, 10)
        product_id = random.randint(1, 10)
        quantity = random.randint(1, 5)
        days_offset = random.randint(0, 90)
        sale_date = (base_date + timedelta(days=days_offset)).strftime("%Y-%m-%d")
        
        # Get product price
        product_price = products[product_id - 1][3]
        total_amount = round(product_price * quantity, 2)
        
        sales.append((sale_id, customer_id, product_id, quantity, sale_date, total_amount))
        sale_id += 1
    
    cursor.executemany("INSERT OR IGNORE INTO sales VALUES (?, ?, ?, ?, ?, ?)", sales)
    
    # Commit and close
    conn.commit()
    conn.close()
    
    print(f"Sample database created successfully at: {db_path}")
    print(f"Tables: regions, products, customers, sales")
    print(f"Total sales records: {len(sales)}")


if __name__ == "__main__":
    create_sample_database()
