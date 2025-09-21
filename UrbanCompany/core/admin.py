from django.contrib import admin
from .models import (
    CustomUser, ServiceCategory, Service, Professional,
    Booking, ServiceReview, Payment
)

class CustomUserAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'is_customer', 'is_professional', 'is_staff']

class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'description']

class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'base_price', 'duration', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['name', 'description']

class ProfessionalAdmin(admin.ModelAdmin):
    list_display = [
        'user', 'first_name', 'last_name', 'email', 'phone_number',
        'is_available', 'is_verified', 'average_rating', 'experience'
    ]
    list_filter = ['is_available', 'is_verified', 'gender']
    search_fields = ['user__username', 'first_name', 'last_name', 'email', 'phone_number']

class BookingAdmin(admin.ModelAdmin):
    list_display = [
        'id', 'customer', 'professional', 'service', 'booking_date',
        'booking_time', 'status', 'total_price'
    ]
    list_filter = ['status', 'booking_date']
    search_fields = ['customer__username', 'professional__user__username', 'service__name']

class ServiceReviewAdmin(admin.ModelAdmin):
    list_display = ['booking', 'rating', 'created_at']
    list_filter = ['rating']
    search_fields = ['booking__customer__username', 'comment']

class PaymentAdmin(admin.ModelAdmin):
    list_display = ['booking', 'amount', 'payment_status', 'payment_date', 'payment_method']
    list_filter = ['payment_status', 'payment_method']
    search_fields = ['booking__customer__username', 'transaction_id']

# Register all models
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(ServiceCategory, ServiceCategoryAdmin)
admin.site.register(Service, ServiceAdmin)
admin.site.register(Professional, ProfessionalAdmin)
admin.site.register(Booking, BookingAdmin)
admin.site.register(ServiceReview, ServiceReviewAdmin)
admin.site.register(Payment, PaymentAdmin)

