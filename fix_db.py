import sqlite3
import os

# Path to database
# app.py says 'sqlite:///database.db', which usually means root dir or instance folder depending on Flask version
# Checking file list, I didn't see database.db in root in previous `ls`. It might be in `instance/`.
# Let's check both or try to find it.
# Actually, I'll just write code to try both common paths.

db_paths = ['database.db', 'instance/database.db']

def add_column(cursor, table, col_def):
    try:
        # Quote table name "order" as it's a reserved word in SQL
        cursor.execute(f'ALTER TABLE "{table}" ADD COLUMN {col_def}')
        print(f"Added column {col_def} to {table}")
    except sqlite3.OperationalError as e:
        if 'duplicate column' in str(e):
            print(f"Column {col_def} already exists in {table}")
        else:
            print(f"Error adding {col_def}: {e}")

for path in db_paths:
    if os.path.exists(path):
        print(f"Migrating {path}...")
        conn = sqlite3.connect(path)
        c = conn.cursor()
        
        # Add M-Pesa columns to 'order' table (SQLAlchemy defaults to lowercase table names usually, or model name. 
        # Flask-SQLAlchemy usually 'user', 'product', 'order' based on class names if not specified __tablename__)
        
        # Check table name first
        c.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [r[0] for r in c.fetchall()]
        print(f"Found tables: {tables}")
        
        target_table = 'order' if 'order' in tables else 'orders' # Fallback
        
        if target_table in tables:
            add_column(c, target_table, "payment_method VARCHAR(20) DEFAULT 'Card'")
            add_column(c, target_table, "mpesa_checkout_request_id VARCHAR(100)")
            add_column(c, target_table, "mpesa_receipt VARCHAR(50)")
            add_column(c, target_table, "buyer_phone VARCHAR(20)")
            conn.commit()
            print("Migration complete.")
        else:
            print(f"Table 'order' not found. Tables are: {tables}")
            
        conn.close()
    else:
        print(f"No database found at {path}")
