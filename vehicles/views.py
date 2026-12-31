from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count
from datetime import datetime, timedelta
from .models import Vehicle
from bookings.models import Booking  
from django.contrib import messages
from django.db.models import Sum, Q
from datetime import date
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.urls import reverse

# ========== HOME PAGE ==========
def home(request):
    return render(request, 'vehicles/home.html')


# ========== VEHICLE LISTINGS ==========
def vehicle_list(request):
    vehicles = Vehicle.objects.all()
    query = request.GET.get('q', '')
    selected_type = request.GET.get('type', '')
    
    if query:
        vehicles = vehicles.filter(name__icontains=query)
    if selected_type:
        vehicles = vehicles.filter(vehicle_type=selected_type)
    
    context = {
        'vehicles': vehicles,
        'query': query,
        'selected_type': selected_type,
    }
    return render(request, 'vehicles/vehicle_list.html', context)


# ========== BOOK VEHICLE ==========
def book_vehicle(request, id):
    vehicle = get_object_or_404(Vehicle, id=id)
    
    # Owner cannot book vehicles
    if request.user.is_staff:
        return redirect('owner_dashboard')
    
    if not request.user.is_authenticated:
        return redirect('login')
    
    if request.method == 'POST':
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        pickup_location = request.POST.get('pickup_location')
        
        # Calculate days and price
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        days = (end - start).days
        
        if days < 0:
            return render(request, 'vehicles/book_vehicle.html', {
                'vehicle': vehicle,
                'error': 'End date cannot be before start date'
            })
        
        if days == 0:
            days = 1
        
        total_price = days * vehicle.price_per_day
        
        # Create booking
        booking = Booking.objects.create(
            user=request.user,
            vehicle=vehicle,
            start_date=start_date,
            end_date=end_date,
            total_price=total_price,
            pickup_location=pickup_location,
            payment_status=False
        )
        
        request.session['booking_id'] = booking.id
        return redirect('payment')
    
    return render(request, 'vehicles/book_vehicle.html', {'vehicle': vehicle})


#  CANCEL BOOKING 
def cancel_booking(request, id):
    booking = get_object_or_404(Booking, id=id)
    
    # Check if user owns this booking
    if booking.user != request.user:
        messages.error(request, 'You cannot cancel this booking.')
        return redirect('my_bookings')
    
    # Check if already cancelled
    if booking.is_cancelled:
        messages.error(request, 'This booking is already cancelled.')
        return redirect('my_bookings')
    
    # Calculate refund based on days left
    from datetime import datetime
    today = datetime.now().date()
    days_left = (booking.start_date - today).days
    
    if days_left >= 1:
        refund_amount = float(booking.total_price)
        refund_percent = 100
    elif days_left >= 0:
        refund_amount = float(booking.total_price) / 2
        refund_percent = 50
    else:
        refund_amount = 0
        refund_percent = 0
    
    # Update booking
    booking.is_cancelled = True
    booking.cancelled_at = datetime.now()
    booking.refund_amount = refund_amount
    booking.payment_status = False
    booking.save()
    
    # Show message
    if refund_amount > 0:
        messages.success(request, f'Booking cancelled! {refund_percent}% refund of ₹{refund_amount} will be processed.')
    else:
        messages.warning(request, 'Booking cancelled. No refund eligible.')
    
    return redirect('my_bookings')


# ========== PAYMENT ==========
def payment(request):
    booking_id = request.session.get('booking_id')
    if not booking_id:
        return redirect('vehicle_list')
    
    booking = Booking.objects.get(id=booking_id)
    return render(request, 'vehicles/payment.html', {'total_price': booking.total_price})


def payment_success(request):
    booking_id = request.session.get('booking_id')
    if not booking_id:
        return redirect('vehicle_list')
    
    booking = Booking.objects.get(id=booking_id)
    booking.payment_status = True
    booking.save()
    
    del request.session['booking_id']
    
    return render(request, 'vehicles/success.html', {
        'vehicle': booking.vehicle,
        'total_price': booking.total_price
    })


# ========== MY BOOKINGS ==========
@login_required
def my_bookings(request):
    if request.user.is_staff:
        return redirect('owner_dashboard')
    
    # ✅ FIXED: Use 'start_date' instead of 'booking_date'
    bookings = Booking.objects.filter(user=request.user).order_by('-start_date')
    
    # Calculate statistics
    total_spent = 0
    active_bookings = 0
    completed_bookings = 0
    
    for booking in bookings:
        if booking.payment_status and not booking.is_cancelled:
            total_spent += booking.total_price
        
        if booking.is_cancelled:
            pass
        elif booking.end_date < date.today():
            completed_bookings += 1
        else:
            active_bookings += 1
    
    context = {
        'bookings': bookings,
        'total_spent': total_spent,
        'active_bookings': active_bookings,
        'completed_bookings': completed_bookings,
    }
    return render(request, 'vehicles/my_bookings.html', context)


# ========== OWNER DASHBOARD ==========
def owner_dashboard(request):
    if not request.user.is_staff:
        return redirect('home')
    
    vehicles = Vehicle.objects.all()
    bookings = Booking.objects.all()
    
    total_bookings = bookings.count()
    total_earning = bookings.filter(payment_status=True).aggregate(Sum('total_price'))['total_price__sum'] or 0
    unique_customers = bookings.values('user').distinct().count()
    
    car_count = vehicles.filter(vehicle_type='Car').count()
    bike_count = vehicles.filter(vehicle_type='Bike').count()
    scooter_count = vehicles.filter(vehicle_type='Scooter').count()
    
    # Weekly data
    weekly_data = []
    today = datetime.now().date()
    for i in range(6, -1, -1):
        date_val = today - timedelta(days=i)
        count = bookings.filter(start_date=date_val).count()
        weekly_data.append(count)
    
    context = {
        'vehicles': vehicles,
        'bookings': bookings,
        'total_bookings': total_bookings,
        'total_earning': total_earning,
        'unique_customers': unique_customers,
        'car_count': car_count,
        'bike_count': bike_count,
        'scooter_count': scooter_count,
        'weekly_data': weekly_data,
    }
    return render(request, 'vehicles/owner_dashboard.html', context)


# ========== ADD/EDIT/DELETE VEHICLES ==========
@login_required
def add_vehicle(request):
    if not request.user.is_staff:
        return redirect('home')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        vehicle_type = request.POST.get('vehicle_type')
        price = request.POST.get('price')
        quantity = request.POST.get('quantity')
        description = request.POST.get('description')
        image = request.FILES.get('image')
        
        Vehicle.objects.create(
            name=name,
            vehicle_type=vehicle_type,
            price_per_day=price,
            quantity=quantity,
            description=description,
            image=image
        )
        return redirect('owner_dashboard')
    
    return render(request, 'vehicles/add_vehicle.html')


@login_required
def edit_vehicle(request, id):
    if not request.user.is_staff:
        return redirect('home')
    
    vehicle = get_object_or_404(Vehicle, id=id)
    
    if request.method == 'POST':
        vehicle.name = request.POST.get('name')
        vehicle.vehicle_type = request.POST.get('vehicle_type')
        vehicle.price_per_day = request.POST.get('price')
        vehicle.quantity = request.POST.get('quantity')
        vehicle.description = request.POST.get('description')
        
        if request.FILES.get('image'):
            vehicle.image = request.FILES.get('image')
        
        vehicle.save()
        return redirect('owner_dashboard')
    
    return render(request, 'vehicles/edit_vehicle.html', {'vehicle': vehicle})


@login_required
def delete_vehicle(request, id):
    if not request.user.is_staff:
        return redirect('home')
    
    vehicle = get_object_or_404(Vehicle, id=id)
    vehicle.delete()
    return redirect('owner_dashboard')


# ========== AUTHENTICATION VIEWS ==========
def register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        
        # Check if passwords match
        if password1 != password2:
            return render(request, 'users/register.html', {'error': '❌ Passwords do not match'})
        
        # Check password length
        if len(password1) < 4:
            return render(request, 'users/register.html', {'error': '❌ Password must be at least 4 characters'})
        
        # Check if username already exists
        if User.objects.filter(username=username).exists():
            return render(request, 'users/register.html', {'error': f'❌ Username "{username}" is already taken. Please choose another username.'})
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            return render(request, 'users/register.html', {'error': '❌ Email already registered. Please login or use another email.'})
        
        # Create user
        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password1
            )
            login(request, user)
            return redirect('home')
        except Exception as e:
            return render(request, 'users/register.html', {'error': f'❌ Registration failed: {str(e)}'})
    
    return render(request, 'users/register.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            return render(request, 'users/login.html', {'error': 'Invalid username or password'})
    
    return render(request, 'users/login.html')


def logout_view(request):
    logout(request)
    return redirect('home')


# ========== PROFILE VIEW ==========
@login_required
def profile_view(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-start_date')
    total_spent = sum(b.total_price for b in bookings if b.payment_status)
    
    context = {
        'bookings': bookings,
        'total_spent': total_spent,
        'password_form': PasswordChangeForm(request.user),
        'reset_sent': False,
        'reset_error': None,
    }
    
    # Handle Change Password
    if request.method == 'POST' and request.POST.get('form_type') == 'password':
        password_form = PasswordChangeForm(request.user, request.POST)
        if password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Password changed successfully!')
            return redirect('profile')
        else:
            context['password_form'] = password_form
    
    # Handle Forgot Password Reset
    elif request.method == 'POST' and request.POST.get('form_type') == 'forgot':
        email = request.POST.get('reset_email')
        try:
            user = User.objects.get(email=email)
            context['reset_sent'] = True
            messages.success(request, f'Password reset link sent to {email}')
        except User.DoesNotExist:
            context['reset_error'] = 'No account found with this email address.'
    
    return render(request, 'users/profile.html', context)


# ========== PASSWORD RESET VIEW (FORGOT PASSWORD) ==========
def password_reset_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password != confirm_password:
            return render(request, 'users/password_reset.html', {'error': 'Passwords do not match'})
        
        if len(new_password) < 4:
            return render(request, 'users/password_reset.html', {'error': 'Password must be at least 4 characters'})
        
        try:
            user = User.objects.get(username=username)
            user.set_password(new_password)
            user.save()
            
            # ✅ Success with redirect
            return render(request, 'users/password_reset.html', {'success': 'Password reset successful! Redirecting to login...'})
            
        except User.DoesNotExist:
            return render(request, 'users/password_reset.html', {'error': 'Username not found'})
    
    return render(request, 'users/password_reset.html')
# ========== FORGOT PASSWORD VIEW ==========
def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            user = User.objects.get(email=email)
            messages.success(request, f'Password reset link would be sent to {email}')
            return redirect('login')
        except User.DoesNotExist:
            return render(request, 'users/forgot_password.html', {'error': 'Email not found'})
    return render(request, 'users/forgot_password.html')


# ========== FOOTER PAGES ==========
def about_page(request):
    return render(request, 'vehicles/about.html')

def help_center(request):
    return render(request, 'vehicles/help_center.html')

def terms_conditions(request):
    return render(request, 'vehicles/terms.html')

def privacy_policy(request):
    return render(request, 'vehicles/privacy.html')

def refund_policy(request):
    return render(request, 'vehicles/refund.html')