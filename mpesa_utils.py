import requests
import os
import base64
from datetime import datetime

def get_mpesa_access_token():
    consumer_key = os.environ.get('DARAJA_CONSUMER_KEY')
    consumer_secret = os.environ.get('DARAJA_CONSUMER_SECRET')
    
    env = os.environ.get('MPESA_ENVIRONMENT', 'sandbox')
    base_url = "https://api.safaricom.co.ke" if env == 'production' else "https://sandbox.safaricom.co.ke"
    api_url = f"{base_url}/oauth/v1/generate?grant_type=client_credentials"
    
    if not consumer_key or not consumer_secret:
        print("M-Pesa credentials missing.")
        return None

    try:
        r = requests.get(api_url, auth=(consumer_key, consumer_secret), timeout=15)
        r.raise_for_status()
        return r.json()['access_token']
    except requests.exceptions.Timeout:
        print("M-Pesa Token Error: Connection timed out.")
        return None
    except Exception as e:
        print(f"Error generating access token: {e}")
        return None

def mpesa_stk_push(phone_number, amount, account_reference="Fresco Shop"):
    # MOCK MODE for local testing without internet/credentials
    if os.environ.get('MPESA_MOCK_MODE') == 'True':
        print(">> MPESA MOCK MODE: Simulationg STK Push Success")
        return {
            "ResponseCode": "0",
            "ResponseDescription": "Success. Request accepted for processing",
            "CustomerMessage": "Success. Request accepted for processing",
            "CheckoutRequestID": f"ws_CO_MOCK_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        }

    access_token = get_mpesa_access_token()
    if not access_token:
        return {"error": "Failed to get access token. Check credentials or network."}

    env = os.environ.get('MPESA_ENVIRONMENT', 'sandbox')
    base_url = "https://api.safaricom.co.ke" if env == 'production' else "https://sandbox.safaricom.co.ke"
    api_url = f"{base_url}/mpesa/stkpush/v1/processrequest"
    
    business_short_code = os.environ.get('DARAJA_SHORTCODE', '174379')
    passkey = os.environ.get('DARAJA_PASSKEY')
    
    if not passkey:
        return {"error": "M-Pesa passkey missing"}

    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    password_str = f"{business_short_code}{passkey}{timestamp}"
    password = base64.b64encode(password_str.encode()).decode('utf-8')
    
    # Callback URL (Must be https and public)
    callback_url = os.environ.get('DARAJA_CALLBACK_URL', 'https://example.com/mpesa/callback').rstrip('/') + '/' + os.environ.get('MPESA_CALLBACK_SECRET', '')

    payload = {
        "BusinessShortCode": business_short_code,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone_number,
        "PartyB": business_short_code,
        "PhoneNumber": phone_number,
        "CallBackURL": callback_url,
        "AccountReference": account_reference,
        "TransactionDesc": "Payment for order"
    }

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    try:
        r = requests.post(api_url, json=payload, headers=headers, timeout=15)
        # Handle specific M-Pesa API error formats
        if r.status_code >= 400:
            error_data = r.json()
            error_msg = error_data.get('errorMessage', str(error_data))
            print(f"M-Pesa API Error: {error_msg}")
            return {"error": f"M-Pesa Error: {error_msg}"}
            
        r.raise_for_status()
        return r.json()
    except requests.exceptions.Timeout:
        return {"error": "Connection to M-Pesa timed out. Please try again."}
    except Exception as e:
        print(f"STK Push Error: {e}")
        return {"error": str(e)}
