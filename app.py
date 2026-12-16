
import os
import stripe
import hmac

# Robust .env loader
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Fallback to manual loading if python-dotenv is not installed
    env_path = os.path.join(os.path.dirname(__file__), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value.strip()

from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone
import json
from mpesa_utils import mpesa_stk_push

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///database.db')
db = SQLAlchemy(app)
csrf = CSRFProtect(app)
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY", "sk_test_YOUR_TEST_KEY")

# Admin Configuration
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]

# Helper for Activity Log
def log_activity(action, user_id=None):
    try:
        log = ActivityLog(action=action, user_id=user_id)
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        print(f"Logging error: {e}")

# --- ADMIN ROUTES ---
@app.route('/secret-admin-login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['is_global_admin'] = True
            log_activity("Admin Logged In")
            flash("Welcome, Administrator.", "success")
            return redirect(url_for('admin_dashboard'))
        flash("Invalid credentials.", "danger")
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if not session.get('is_global_admin'):
        flash("Unauthorized access.", "danger")
        return redirect(url_for('index'))
    
    orders = Order.query.order_by(Order.id.desc()).all()
    logs = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(20).all()
    return render_template('admin_dashboard.html', orders=orders, logs=logs)

@app.route('/admin/order/<int:order_id>/<action>', methods=['POST'])
def admin_order_action(order_id, action):
    if not session.get('is_global_admin'):
        return "Unauthorized", 403
        
    order = db.session.get(Order, order_id)
    if not order:
        flash("Order not found", "danger")
        return redirect(url_for('admin_dashboard'))
        
    if action == 'release':
        if order.status != "Paid":
            flash("Only paid orders can be released.", "warning")
            return redirect(url_for('admin_dashboard'))
        if order.payment_method == 'Card':
            try:
                stripe.PaymentIntent.capture(order.stripe_payment_intent)
            except Exception as e:
                flash(f"Capture failed, order unchanged: {e}", "danger")
                return redirect(url_for('admin_dashboard'))
        order.status = "Completed"
        order.is_frozen = False
        order.is_disputed = False
        log_activity(f"Admin manually released Order #{order.id}")
        flash(f"Order #{order.id} released.", "success")

    elif action == 'refund':
        card = order.payment_method == 'Card'
        if order.status != "Paid" and not (card and order.status == "Pending"):
            flash("There is no payment to refund.", "warning")
            return redirect(url_for('admin_dashboard'))
        if card:
            try:
                stripe.PaymentIntent.cancel(order.stripe_payment_intent)
            except Exception as e:
                flash(f"Stripe cancel failed, order unchanged: {e}", "danger")
                return redirect(url_for('admin_dashboard'))
            message = f"Order #{order.id} refunded. The card hold is cancelled."
        else:
            message = f"Order #{order.id} marked refunded. Send the M-Pesa money back manually."
        order.status = "Refunded"
        order.is_frozen = False
        order.is_disputed = False
        log_activity(f"Admin refunded Order #{order.id}")
        flash(message, "warning")

    elif action == 'dispute':
        order.is_disputed = True
        order.is_frozen = True
        log_activity(f"Admin flagged Order #{order.id} as DISPUTE")
        flash(f"Order #{order.id} flagged for dispute. Funds frozen.", "danger")
        
    elif action == 'resolve_dispute':
        order.is_disputed = False
        order.is_frozen = False
        log_activity(f"Admin resolved dispute for Order #{order.id}")
        flash(f"Dispute resolved for Order #{order.id}.", "success")
        
    db.session.commit()
    return redirect(url_for('admin_dashboard'))

# --- MODELS ---

# --- MODELS ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Float, nullable=False)
    image_file = db.Column(db.String(20), nullable=False, default='default.jpg')
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'))

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'))
    buyer_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    seller_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(50), default="Pending")  # Pending, Paid, Delivered, Completed
    stripe_payment_intent = db.Column(db.String(150))
    # M-Pesa Fields
    payment_method = db.Column(db.String(20), default="Card") # Card, Mpesa
    mpesa_checkout_request_id = db.Column(db.String(100))
    mpesa_receipt = db.Column(db.String(50))
    buyer_phone = db.Column(db.String(20))
    
    # Admin Fields
    is_disputed = db.Column(db.Boolean, default=False)
    is_frozen = db.Column(db.Boolean, default=False)
    
    product = db.relationship('Product', backref='orders')
    buyer = db.relationship('User', foreign_keys=[buyer_id], backref='buyer_orders')
    seller = db.relationship('User', foreign_keys=[seller_id], backref='seller_orders')

class ActivityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=True) # None for system actions or admin if generic
    action = db.Column(db.String(200), nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

# --- ROUTES ---
@app.route('/')
def index():
    products = Product.query.all()
    return render_template('index.html', products=products)

@app.route('/product/<int:id>')
def product(id):
    product = db.session.get(Product, id)
    return render_template('product.html', product=product)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = generate_password_hash(request.form['password'])
        new_user = User(username=username, email=email, password=password)
        try:
            db.session.add(new_user)
            db.session.commit()
            flash("Registered successfully!", "success")
            return redirect(url_for('login'))
        except IntegrityError:
            db.session.rollback()
            flash("Username or Email already exists.", "danger")
        except Exception as e:
            db.session.rollback()
            flash(f"An error occurred: {str(e)}", "danger")
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(**{('email' if '@' in email else 'username'): email}).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['is_admin'] = user.is_admin
            flash("Logged in successfully!", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials!", "danger")
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = db.session.get(User, session['user_id'])
    orders = Order.query.filter((Order.buyer_id==user.id) | (Order.seller_id==user.id)).order_by(Order.id.desc()).all()
    return render_template('dashboard.html', user=user, orders=orders)

@app.route('/settings', methods=['GET', 'POST'])
def settings():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    user = db.session.get(User, session['user_id'])
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        new_password = request.form.get('new_password')
        
        # Validation: Check if username/email already taken by OTHERS
        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).filter(User.id != user.id).first()
        
        if existing_user:
            flash("Username or Email already in use.", "danger")
        else:
            user.username = username
            user.email = email
            
            if new_password:
                user.password = generate_password_hash(new_password)
                
            try:
                db.session.commit()
                flash("Profile updated successfully!", "success")
            except Exception as e:
                db.session.rollback()
                flash(f"Error updating profile: {e}", "danger")
                
    return render_template('settings.html', user=user)

@app.route('/checkout/<int:product_id>', methods=['GET'])
def checkout_page(product_id):
    if 'user_id' not in session:
        flash("Please log in to purchase.", "warning")
        return redirect(url_for('login'))
    
    product = db.session.get(Product, product_id)
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for('index'))
        
    buyer = db.session.get(User, session['user_id'])
    
    # Create Stripe Intent for Card Payments (Default)
    intent = stripe.PaymentIntent.create(
        amount=int(product.price * 100),
        currency='kes',
        capture_method='manual',
        metadata={
            'product_id': str(product.id), 
            'buyer_id': str(buyer.id), 
            'seller_id': str(product.seller_id) if product.seller_id else 'None'
        },
    )
    
    # Create an initial pending order (Assuming Card initially, can be updated)
    # Note: For a robust system, we might create the order only after payment attempt, 
    # but here we follow existing flow but allow updating payment method.
    order = Order(
        product_id=product.id,
        buyer_id=buyer.id,
        seller_id=product.seller_id,
        amount=product.price,
        status="Pending",
        stripe_payment_intent=intent['id'],
        payment_method="Card"
    )
    db.session.add(order)
    db.session.commit()
    
    return render_template('checkout.html', client_secret=intent['client_secret'], order=order, stripe_public_key=os.environ.get("STRIPE_PUBLIC_KEY"))

@app.route('/pay/mpesa/<int:order_id>', methods=['POST'])
def pay_mpesa(order_id):
    if 'user_id' not in session:
        return {"error": "Unauthorized"}, 401
        
    order = db.session.get(Order, order_id)
    if not order:
        return {"error": "Order not found"}, 404

    if order.buyer_id != session['user_id']:
        return {"error": "Order not found"}, 404
    if order.status not in ("Pending", "Failed"):
        return {"error": "Order can't be paid"}, 400
        
    phone = request.json.get('phone')
    if not phone:
        return {"error": "Phone number required"}, 400

    # Format phone to 254...
    if phone.startswith('0'):
        phone = '254' + phone[1:]
        
    # Initiate STK Push
    # Note: M-Pesa amount must be integer in KES. Assuming price is USD, we might need conversion.
    # For now, treating price as raw units (or assuming User understands 1 unit = 1 KES for local dev)
    # OR ideally convert. Let's assume price is compatible for now.
    response = mpesa_stk_push(phone, order.amount)
    
    if 'ResponseCode' in response and response['ResponseCode'] == '0':
        order.payment_method = "Mpesa"
        order.buyer_phone = phone
        order.mpesa_checkout_request_id = response['CheckoutRequestID']
        db.session.commit()
        
        # MOCK MODE AUTO-COMPLETE
        import os
        if os.environ.get('MPESA_MOCK_MODE') == 'True':
            order.status = "Paid"
            order.mpesa_receipt = "MOCK_RECEIPT_123"
            db.session.commit()
            
        return {"message": "STK Push sent. Check your phone.", "checkout_request_id": response['CheckoutRequestID']}
    else:
        # Check for our internal error format or Daraja's
        err_msg = response.get("error") or response.get("errorMessage") or "Failed to initiate payment"
        return {"error": err_msg}, 400

@app.route('/mpesa/callback/<token>', methods=['POST'])
@csrf.exempt
def mpesa_callback(token):
    secret = os.environ.get("MPESA_CALLBACK_SECRET", "")
    if not secret or not hmac.compare_digest(token.encode(), secret.encode()):
        return "Not found", 404

    try:
        stk = request.json['Body']['stkCallback']
        order = Order.query.filter_by(mpesa_checkout_request_id=stk['CheckoutRequestID']).first()
        if order and order.status in ("Pending", "Failed"):
            if stk['ResultCode'] == 0:
                meta = {i['Name']: i.get('Value') for i in stk['CallbackMetadata']['Item']}
                if float(meta['Amount']) >= int(order.amount):
                    order.status = "Paid"
                    order.mpesa_receipt = meta['MpesaReceiptNumber']
            else:
                order.status = "Failed"
            db.session.commit()
    except Exception as e:
        print(f"Callback processing error: {e}")
    return "OK"

@app.route('/check_order_status/<int:order_id>')
def check_order_status(order_id):
    order = db.session.get(Order, order_id)
    if not order or order.buyer_id != session.get('user_id'):
        return {"status": "Unknown"}, 404
    return {"status": order.status}

@app.route('/payment_success/<int:order_id>')
def payment_success(order_id):
    order = db.session.get(Order, order_id)
    if not order or order.buyer_id != session.get('user_id'):
        flash("Order not found.", "danger")
        return redirect(url_for('dashboard'))

    if order.status == "Pending" and order.payment_method == "Card":
        try:
            intent = stripe.PaymentIntent.retrieve(order.stripe_payment_intent)
            if intent.status in ['succeeded', 'requires_capture']:
                order.status = "Paid"
                db.session.commit()
        except Exception as e:
            print(f"Payment verification error: {e}")

    if order.status == "Paid":
        flash("Payment received. Held in escrow until delivery is confirmed.", "success")
    else:
        flash("Payment not confirmed yet.", "warning")
    return redirect(url_for('dashboard'))

@app.route('/confirm_delivery/<int:order_id>', methods=['POST'])
def confirm_delivery(order_id):
    order = db.session.get(Order, order_id)
    if not order or order.buyer_id != session.get('user_id'):
        flash("Unauthorized!", "danger")
        return redirect(url_for('dashboard'))

    if order.status != "Paid" or order.is_frozen or order.is_disputed:
        flash("This order can't be released.", "warning")
        return redirect(url_for('dashboard'))

    if order.payment_method == 'Card':
        try:
            stripe.PaymentIntent.capture(order.stripe_payment_intent)
        except Exception as e:
            flash(f"Stripe Error: {e}", "danger")
            return redirect(url_for('dashboard'))

    order.status = "Completed"
    db.session.commit()
    flash("Delivery confirmed, payment released!", "success")
    return redirect(url_for('dashboard'))

@app.route('/logout', methods=['POST'])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")


    