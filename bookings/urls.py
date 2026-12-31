from django.urls import path
from . import views

urlpatterns = [
    path('my-bookings/', views.booking_history, name='booking_history'),
    path('owner-bookings/', views.owner_bookings, name='owner_bookings'),
]