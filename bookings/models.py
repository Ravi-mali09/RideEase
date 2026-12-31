from django.db import models
from django.contrib.auth.models import User
from vehicles.models import Vehicle

class Booking(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField()
    total_price = models.IntegerField()
    payment_status = models.BooleanField(default=False)
    pickup_location = models.CharField(max_length=200, default="Mumbai")
    
    # Cancel fields
    is_cancelled = models.BooleanField(default=False)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    refund_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.user.username} - {self.vehicle.name}"
