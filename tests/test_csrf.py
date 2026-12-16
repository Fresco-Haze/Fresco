import re
from pathlib import Path

import pytest

from conftest import app, status_of


@pytest.fixture(autouse=True)
def csrf_on(monkeypatch):
    monkeypatch.setitem(app.config, "WTF_CSRF_ENABLED", True)


def test_posts_without_token_are_rejected(client, buyer, make_order, login_as):
    order = make_order(status="Paid")
    login_as(buyer)
    assert client.post(f"/confirm_delivery/{order}").status_code == 400
    response = client.post(f"/pay/mpesa/{order}", json={"phone": "0700000000"})
    assert response.status_code == 400
    assert status_of(order) == "Paid"


def test_post_with_token_works(client, buyer, make_order, login_as):
    order = make_order(status="Paid")
    login_as(buyer)
    page = client.get("/dashboard").get_data(as_text=True)
    token = re.search(r'name="csrf_token" value="([^"]+)"', page)[1]
    client.post(f"/confirm_delivery/{order}", data={"csrf_token": token})
    assert status_of(order) == "Completed"


def test_mpesa_callback_is_exempt(client):
    response = client.post("/mpesa/callback/callback-token", json={})
    assert response.status_code == 200


def test_every_post_form_has_a_token():
    for page in Path(app.root_path, "templates").glob("*.html"):
        html = page.read_text(encoding="utf-8")
        forms = re.findall(r"<form\b.*?</form>", html, re.S)
        for form in forms:
            if re.search(r'method="post"', form, re.I):
                assert "csrf_token" in form, page.name
