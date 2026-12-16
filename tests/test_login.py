import pytest


@pytest.mark.parametrize("identifier", ["amina", "amina@example.com"])
def test_login_with_username_or_email(client, buyer, identifier):
    response = client.post("/login", data={"email": identifier, "password": "pass1234"})
    assert response.headers["Location"].endswith("/dashboard")


def test_wrong_password_is_rejected(client, buyer):
    response = client.post("/login", data={"email": "amina", "password": "nope"})
    assert b"Invalid credentials" in response.data
