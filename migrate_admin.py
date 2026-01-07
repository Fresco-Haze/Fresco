import sqlite3
import os

db_paths = ['instance/database.db', 'database.db']

def run_migration():
    path = None
    for p in db_paths:
        if os.path.exists(p):
            path = p
            break
            
    if not path:
        print("Database not found!")
        return

    print(f"Migrating {path}...")
    conn = sqlite3.connect(path)
    c = conn.cursor()

    # 1. Add columns to 'order' table
    try:
        c.execute('ALTER TABLE "order" ADD COLUMN is_disputed BOOLEAN DEFAULT 0')
        print("Added is_disputed to order")
    except Exception as e:
        print(f"Skipping is_disputed: {e}")

    try:
        c.execute('ALTER TABLE "order" ADD COLUMN is_frozen BOOLEAN DEFAULT 0')
        print("Added is_frozen to order")
    except Exception as e:
        print(f"Skipping is_frozen: {e}")

    # 2. Create activity_log table
    try:
        c.execute('''
            CREATE TABLE IF NOT EXISTS activity_log (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                action VARCHAR(200) NOT NULL,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        print("Created activity_log table")
    except Exception as e:
        print(f"Error creating activity_log: {e}")
        
    conn.commit()
    conn.close()

if __name__ == "__main__":
    run_migration()
