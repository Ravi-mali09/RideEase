from django.shortcuts import render
from .models import Booking
from django.contrib.auth.decorators import login_required
from django.db.models import Sum

@login_required
def booking_history(request):
    bookings = Booking.objects.filter(user=request.user)
    return render(request, 'bookings/history.html', {'bookings': bookings})



@login_required
def owner_bookings(request):

    bookings = Booking.objects.filter(vehicle__owner=request.user)

    # 💰 Total earning (sirf paid)
    total_earning = Booking.objects.filter(
        vehicle__owner=request.user,
        payment_status=True
    ).aggregate(Sum('total_price'))['total_price__sum']

    return render(request, 'vehicles/owner_bookings.html', {
        'bookings': bookings,
        'total_earning': total_earning
    })