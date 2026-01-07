from app import app, db
from sqlalchemy import text

def add_image_file_column():
    """Adds the image_file column to the product table."""
    with app.app_context():
        # Check if column exists to avoid errors
        inspector = db.inspect(db.engine)
        columns = [col['name'] for col in inspector.get_columns('product')]
        
        if 'image_file' not in columns:
            print("Adding 'image_file' column to 'product' table...")
            with db.engine.connect() as conn:
                conn.execute(text("ALTER TABLE product ADD COLUMN image_file VARCHAR(20) DEFAULT 'default.jpg'"))
                conn.commit()
            print("Column added successfully.")
        else:
            print("⚠️ Column 'image_file' already exists.")

if __name__ == "__main__":
    add_image_file_column()
