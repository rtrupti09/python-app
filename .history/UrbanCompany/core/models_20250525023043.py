from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required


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
class Professional(models.Model):
    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
    ]
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    bio = models.TextField()
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, blank=True, null=True)
    age = models.PositiveIntegerField(blank=True, null=True)
    address = models.TextField()
    location = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    profile_picture = models.ImageField(upload_to='professionals/profile_pics/', blank=True, null=True)
    experience = models.PositiveIntegerField(help_text="Years of experience", default=0)
    services = models.ManyToManyField('Service')
    certifications = models.TextField(blank=True, null=True)
    linkedin = models.URLField(blank=True, null=True)
    service_area = models.CharField(max_length=255, blank=True, null=True)
    
    is_available = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.username




# -----------------------------
# Booking Status Management
# -----------------------------

class Booking(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    service = models.CharField(max_length=255)
    date = models.DateTimeField()
    status = models.CharField(max_length=50, default='pending')

    def __str__(self):
        return f"{self.user.username} - {self.service} on {self.date.strftime('%Y-%m-%d')}"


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
