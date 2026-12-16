import pytest
import stripe

from conftest import status_of


@pytest.fixture
def captured(monkeypatch):
    calls = []
    monkeypatch.setattr(stripe.PaymentIntent, "capture", calls.append)
    return calls


def test_buyer_releases_paid_card_order(client, buyer, make_order, login_as, captured):
    order = make_order(status="Paid", payment_method="Card",
                       stripe_payment_intent="pi_1")
    login_as(buyer)
    client.post(f"/confirm_delivery/{order}")
    assert status_of(order) == "Completed"
    assert captured == ["pi_1"]


@pytest.mark.parametrize("fields", [
    {"status": "Pending"},
    {"status": "Refunded"},
    {"status": "Paid", "is_frozen": True},
    {"status": "Paid", "is_disputed": True},
])
def test_blocked_orders_stay_unreleased(client, buyer, make_order, login_as,
                                        captured, fields):
    order = make_order(payment_method="Card", **fields)
    login_as(buyer)
    client.post(f"/confirm_delivery/{order}")
    assert status_of(order) == fields["status"]
    assert captured == []


def test_stranger_cannot_touch_order(client, buyer, make_order, login_as):
    order = make_order(status="Paid")
    login_as(buyer + 1)
    client.post(f"/confirm_delivery/{order}")
    assert status_of(order) == "Paid"
    assert client.get(f"/check_order_status/{order}").status_code == 404
    response = client.post(f"/pay/mpesa/{order}", json={"phone": "0700000000"})
    assert response.status_code == 404
