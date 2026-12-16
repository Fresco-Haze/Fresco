import secrets
from app import app, db, Product, User
from werkzeug.security import generate_password_hash

with app.app_context():
    # Ensure database tables exist
    db.create_all()

    # Create a default seller if one doesn't exist
    seller = User.query.filter_by(email="seller@example.com").first()
    if not seller:
        print("Creating default seller account...")
        seller = User(
            username="default_seller",
            email="seller@example.com",
            password=generate_password_hash(secrets.token_urlsafe(16)),
            is_admin=False
        )
        db.session.add(seller)
        db.session.commit()
        print(f"Created seller: {seller.username} (ID: {seller.id})")
    
    # Define products with images
    product_data = [
        {
            "name": "Vintage Camera", 
            "description": "A beautiful vintage camera in working condition.",
            "price": 150.00,
            "image_file": "vintage_camera_1765936004646.png"
        },
        {
            "name": "Leather Bag", 
            "description": "Handcrafted leather bag, durable and stylish.",
            "price": 85.50,
            "image_file": "leather_bag_1765936020436.png"
        },
        {
            "name": "Wireless Headphones", 
            "description": "Noise-cancelling wireless headphones with 20h battery life.",
            "price": 120.00,
            "image_file": "headphones_1765936035033.png"
        }
    ]

    print("Updating/Adding sample products...")
    for p_data in product_data:
        product = Product.query.filter_by(name=p_data['name']).first()
        if product:
            product.image_file = p_data['image_file']
            product.price = p_data['price']
            print(f"Updated {product.name}")
        else:
            product = Product(
                name=p_data['name'],
                description=p_data['description'],
                price=p_data['price'],
                seller_id=seller.id,
                image_file=p_data['image_file']
            )
            db.session.add(product)
            print(f"Created {product.name}")
            
    db.session.commit()
    print("Products updated successfully!")