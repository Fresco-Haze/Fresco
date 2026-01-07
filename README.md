# Fresco - Secure Online Shopping Web App

## Overview
Fresco is an online marketplace where buyer payments are held in escrow until delivery confirmation. It protects both buyers and sellers and ensures a smooth shopping experience.

## Features
- User registration and login with secure hashed passwords
- Product catalog with admin control
- Order placement with Stripe test payment escrow
- Delivery confirmation releases funds to seller
- Admin panel for managing products and users
- Responsive and professional UI
- Commission per transaction (5–10%) for monetization

## Setup (Local Testing)
1. Create Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   venv\Scripts\activate     # Windows