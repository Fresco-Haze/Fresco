import os

import pytest
from werkzeug.security import generate_password_hash

# set before importing the app, so tests never touch real data or keys
os.environ.update(
    DATABASE_URL="sqlite://",
    SECRET_KEY="test-secret",
    ADMIN_PASSWORD="test-admin",
    STRIPE_SECRET_KEY="sk_test_dummy",
    MPESA_CALLBACK_SECRET="callback-token",
    MPESA_MOCK_MODE="False",
)

from app import Order, Product, User, app, db

app.config["WTF_CSRF_ENABLED"] = False


@pytest.fixture
def client():
    with app.app_context():
        db.create_all()
    yield app.test_client()
    with app.app_context():
        db.drop_all()


def save(row):
    with app.app_context():
        db.session.add(row)
        db.session.commit()
        return row.id


@pytest.fixture
def buyer(client):
    return save(User(username="amina", email="amina@example.com",
                     password=generate_password_hash("pass1234")))


@pytest.fixture
def make_order(buyer):
    def make(**fields):
        product = save(Product(name="Bag", description="Leather", price=150))
        values = dict(product_id=product, buyer_id=buyer, amount=150,
                      status="Pending", payment_method="Mpesa",
                      mpesa_checkout_request_id="ws_CO_1")
        values.update(fields)
        return save(Order(**values))
    return make


@pytest.fixture
def login_as(client):
    def login(user_id):
        with client.session_transaction() as session:
            session["user_id"] = user_id
    return login


def status_of(order_id):
    with app.app_context():
        return db.session.get(Order, order_id).status
