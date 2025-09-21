from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings


# -----------------------------
# Custom User Model
# -----------------------------
class CustomUser(AbstractUser):
    is_customer = models.BooleanField(default=False)
    is_professional = models.BooleanField(default=False)

    # Ensure that a user can't be both a customer and professional
    def save(self, *args, **kwargs):
        if self.is_customer and self.is_professional:
            raise ValueError("User cannot be both customer and professional.")
        super().save(*args, **kwargs)

    def __str__(self):
        return self.username

# -----------------------------
# Categories (e.g., Salon, Cleaning)
# -----------------------------
class Category(models.Model):
    name = models.CharField(max_length=100)
    image = models.ImageField(upload_to='category_images/')

    def __str__(self):
        return self.name

# -----------------------------
# Services under each category
# -----------------------------
class Service(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='services')
    title = models.CharField(max_length=255)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration = models.DurationField()  # e.g., 01:30:00
    image = models.ImageField(upload_to='service_images/')

    def __str__(self):
        return self.title

# -----------------------------
# User Profile (for Customers)
# -----------------------------
class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=20)
    address_line = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    country = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.user.username} Profile"

# -----------------------------
# Professional Profile (Extend Professional Model)
# -----------------------------
class ProfessionalProfile(models.Model):
    professional = models.OneToOneField('Professional', on_delete=models.CASCADE, related_name='profile')
    experience_years = models.PositiveIntegerField(default=0)
    skills = models.TextField()
    profile_image = models.ImageField(upload_to='professional_profiles/', null=True, blank=True)

    def __str__(self):
        return f"{self.professional.user.username} Profile"

# -----------------------------
# Booking Status Management
# -----------------------------
class BookingStatus(models.Model):
    booking = models.OneToOneField('Booking', on_delete=models.CASCADE, related_name='status_detail')
    is_accepted = models.BooleanField(default=False)
    is_rejected = models.BooleanField(default=False)
    status_updated_at = models.DateTimeField(auto_now=True)
    note = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Status for Booking ID {self.booking.id}"

# -----------------------------
# Payment Model
# -----------------------------
class Payment(models.Model):
    PAYMENT_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Completed', 'Completed'),
        ('Failed', 'Failed'),
    ]

    booking = models.OneToOneField('Booking', on_delete=models.CASCADE, related_name='payment')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='Pending')
    payment_date = models.DateTimeField(auto_now_add=True)
    transaction_id = models.CharField(max_length=255, blank=True, null=True)
    payment_method = models.CharField(max_length=100, default='Cash')  # or Online, UPI, etc.

    def __str__(self):
        return f"Payment for Booking ID {self.booking.id} - {self.payment_status}"
