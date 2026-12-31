from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('vehicles/', views.vehicle_list, name='vehicle_list'),
    path('book/<int:id>/', views.book_vehicle, name='book_vehicle'),
    path('payment/', views.payment, name='payment'),
    path('payment-success/', views.payment_success, name='payment_success'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('cancel-booking/<int:id>/', views.cancel_booking, name='cancel_booking'),
    path('owner/', views.owner_dashboard, name='owner_dashboard'),
    path('add-vehicle/', views.add_vehicle, name='add_vehicle'),
    path('edit-vehicle/<int:id>/', views.edit_vehicle, name='edit_vehicle'),
    path('delete-vehicle/<int:id>/', views.delete_vehicle, name='delete_vehicle'),
    path('about/', views.about_page, name='about'),
    path('help/', views.help_center, name='help_center'),
    path('terms/', views.terms_conditions, name='terms'),
    path('privacy/', views.privacy_policy, name='privacy'),
    path('refund/', views.refund_policy, name='refund'),
    path('profile/', views.profile_view, name='profile'),
    path('password-reset/', views.password_reset_view, name='password_reset'),
    path('forgot-password/', views.forgot_password, name='forgot_password'),
    
]