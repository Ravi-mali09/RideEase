# 🚗 RideEase - Vehicle Rental Platform

A complete vehicle rental web application built with Django.

## ✨ Features

### User Features
- 🔐 User Registration & Login
- 🔑 Change Password & Forgot Password
- 🚗 Browse Vehicles with Search & Filter
- 📅 Book Vehicles (Same day booking allowed)
- 💳 Demo Payment System
- 📋 View My Bookings
- ❌ Cancel Booking with Refund Calculation [coming soon]
- 📍 Google Maps Integration
- 👤 User Profile Page

### Admin Features
- 📊 Dashboard with Charts
- 🚙 Add/Edit/Delete Vehicles
- 📈 View Total Bookings & Earnings

## 🛠️ Technologies Used

- Django 6.0 - Backend Framework
- SQLite3 - Database
- Bootstrap 5 - Frontend CSS
- Chart.js - Dashboard Charts

## 🚀 Installation

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 2. Install Django
pip install django pillow

# 3. Run migrations
python manage.py makemigrations
python manage.py migrate

# 4. Create admin account
python manage.py createsuperuser

# 5. Run server
python manage.py runserver