# Fresco

**Author:** Jeremiah

An online marketplace with escrow-style payments, built in Python with Flask.

A buyer pays for a product, the order stays held, and the payment is completed once the buyer confirms delivery. Fresco supports card payments through Stripe and M-Pesa through Safaricom's Daraja API.

**Status: working prototype for local use with test keys. Not ready for real money.**

## Features

### Buyers

- Registration, login by username or email, and profile settings
- Product catalogue and checkout in KES
- Dashboard of orders
- Delivery confirmation

### Payments

- **Card:** Stripe authorizes the amount at checkout and captures it only when delivery is confirmed
- **M-Pesa:** STK push, with a secret callback URL and an amount check
- **Mock mode:** try the M-Pesa flow without Daraja credentials

### Admin

- View orders and recent activity
- Release an order, mark it refunded, flag a dispute or resolve it
- A frozen or disputed order can't be confirmed by the buyer

## Architecture

- `app.py`: Flask routes and SQLAlchemy models (SQLite)
- `mpesa_utils.py`: Daraja client
- `templates/`: server-rendered Jinja pages
- `static/`: styles, scripts and product images
- `scripts/seed.py`: sample seller and products

Order states: `Pending -> Paid -> Completed`, with `Failed` and `Refunded` as side exits.

## Testing

A pytest suite covers the M-Pesa callback, the escrow release rules, order ownership and login. It uses an in-memory database and never calls Stripe or Daraja.

```
.\venv\Scripts\python -m pip install -r requirements-dev.txt
.\venv\Scripts\python -m pytest
```

Card and M-Pesa checkout are still checked by hand, using Stripe's test card `4242 4242 4242 4242` and M-Pesa mock mode.

## Usage

Set up (Windows PowerShell):

```
python -m venv venv
.\venv\Scripts\python -m pip install -r requirements.txt
```

Create a `.env` file:

```
SECRET_KEY=a-long-random-string
ADMIN_PASSWORD=choose-one
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLIC_KEY=pk_test_...
MPESA_MOCK_MODE=True
MPESA_CALLBACK_SECRET=another-random-string
```

For real Daraja sandbox calls, turn mock mode off and set `DARAJA_CONSUMER_KEY`, `DARAJA_CONSUMER_SECRET`, `DARAJA_PASSKEY`, `DARAJA_SHORTCODE` and `DARAJA_CALLBACK_URL` (a public HTTPS address ending in `/mpesa/callback`).

Seed and run:

```
.\venv\Scripts\python -m scripts.seed
.\venv\Scripts\python app.py
```

Open http://127.0.0.1:5000. The admin login is at `/secret-admin-login`, username `admin`.

## Known limitations

- **M-Pesa is not true escrow.** The money reaches the business shortcode immediately; Fresco only tracks the order status.
- Admin "refund" changes the status only. No money is returned.
- Admin "release" marks an order completed even if the card capture fails.
- Card authorizations expire (typically after about 7 days), so late confirmations can fail.
- No seller payouts or commission.
- No CSRF protection on forms.
- Each visit to checkout creates a new pending order.
