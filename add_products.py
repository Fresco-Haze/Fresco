from flask import Flask
from app import db, Product  # import your models and db

# Create a temporary Flask app context
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///fresco.db'  # adjust if your DB is different
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    # Create tables if they don't exist
    db.create_all()

    # Add sample products
    p1 = Product(name="Test Product 1", price=1000)  # $10.00
    p2 = Product(name="Test Product 2", price=2000)  # $20.00
    db.session.add_all([p1, p2])
    db.session.commit()

    print("✅ Sample products added successfully!")