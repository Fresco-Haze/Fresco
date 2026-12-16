import pytest
import stripe

from conftest import status_of


@pytest.fixture
def stripe_calls(monkeypatch):
    calls = []
    for name in ("capture", "cancel"):
        monkeypatch.setattr(stripe.PaymentIntent, name,
                            lambda intent, name=name: calls.append((name, intent)))
    return calls


@pytest.fixture
def admin(client):
    with client.session_transaction() as session:
        session["is_global_admin"] = True
    return client


def card_order(make_order, status):
    return make_order(status=status, payment_method="Card",
                      stripe_payment_intent="pi_1")


@pytest.mark.parametrize("status", ["Pending", "Refunded", "Completed"])
def test_only_paid_orders_are_released(admin, make_order, stripe_calls, status):
    order = card_order(make_order, status)
    admin.post(f"/admin/order/{order}/release")
    assert status_of(order) == status
    assert stripe_calls == []


@pytest.mark.parametrize("action, call, status", [
    ("release", "capture", "Completed"),
    ("refund", "cancel", "Refunded"),
])
def test_card_actions_reach_stripe(admin, make_order, stripe_calls,
                                   action, call, status):
    order = card_order(make_order, "Paid")
    admin.post(f"/admin/order/{order}/{action}")
    assert status_of(order) == status
    assert stripe_calls == [(call, "pi_1")]


def test_failed_capture_leaves_order_paid(admin, make_order, monkeypatch):
    def fail(intent):
        raise RuntimeError("card expired")
    monkeypatch.setattr(stripe.PaymentIntent, "capture", fail)
    order = card_order(make_order, "Paid")
    admin.post(f"/admin/order/{order}/release")
    assert status_of(order) == "Paid"


def test_mpesa_refund_never_calls_stripe(admin, make_order, stripe_calls):
    order = make_order(status="Paid")
    admin.post(f"/admin/order/{order}/refund")
    assert status_of(order) == "Refunded"
    assert stripe_calls == []


def test_visitor_cannot_use_admin_actions(client, make_order):
    order = make_order(status="Paid")
    assert client.post(f"/admin/order/{order}/release").status_code == 403
    assert status_of(order) == "Paid"
