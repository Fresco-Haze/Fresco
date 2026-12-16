import pytest

from conftest import status_of


def callback(amount, result=0):
    items = [{"Name": "Amount", "Value": amount},
             {"Name": "MpesaReceiptNumber", "Value": "ABC123"}]
    return {"Body": {"stkCallback": {
        "CheckoutRequestID": "ws_CO_1",
        "ResultCode": result,
        "CallbackMetadata": {"Item": items},
    }}}


def test_forged_callback_is_rejected(client, make_order):
    order = make_order()
    response = client.post("/mpesa/callback/wrong", json=callback(150))
    assert response.status_code == 404
    assert status_of(order) == "Pending"


@pytest.mark.parametrize("amount, result, expected", [
    (150, 0, "Paid"),
    (1, 0, "Pending"),
    (150, 1032, "Failed"),
])
def test_callback_sets_status(client, make_order, amount, result, expected):
    order = make_order()
    client.post("/mpesa/callback/callback-token", json=callback(amount, result))
    assert status_of(order) == expected


def test_late_callback_cannot_reopen_order(client, make_order):
    order = make_order(status="Refunded")
    client.post("/mpesa/callback/callback-token", json=callback(150))
    assert status_of(order) == "Refunded"
