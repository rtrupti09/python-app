from django.contrib import admin
from .models import (
    CustomUser, Category, Service, Professional,
    Booking
)

class CustomUserAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'is_customer', 'is_professional', 'is_staff']

class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']

class ServiceAdmin(admin.ModelAdmin):
    list_display = ['id', 'title', 'category', 'price', 'duration']

class ProfessionalAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'location', 'is_available', 'is_verified', 'average_rating', 'experience','is_available', 'is_verified', 'location', 'gender','user__username', 'location', 'service_area', 'phone_number']
    list_filter = ['is_available', 'is_verified', 'location', 'gender']
    search_fields = ['user__username', 'location', 'service_area', 'phone_number']
    readonly_fields = ['created_at', 'updated_at']


class BookingAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'service', 'date', 'status']




# Classic admin registrations
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Category, CategoryAdmin)
admin.site.register(Service, ServiceAdmin)
admin.site.register(Professional, ProfessionalAdmin)
admin.site.register(Booking, BookingAdmin)

