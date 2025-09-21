from django.db import models
from django.contrib.auth.models import AbstractUser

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
# Professional (Service Provider)
# -----------------------------
class Professional(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    bio = models.TextField()
    location = models.CharField(max_length=255)
    services = models.ManyToManyField(Service)
    is_available = models.BooleanField(default=True)

    def __str__(self):
        return self.user.username

# -----------------------------
# Booking Model
# -----------------------------
class Booking(models.Model):
    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    customer = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='bookings')
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    professional = models.ForeignKey(Professional, on_delete=models.SET_NULL, null=True, blank=True)
    date = models.DateField()
    time = models.TimeField()
    address = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.customer.username} - {self.service.title} on {self.date}"

