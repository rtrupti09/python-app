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
    list_display = ['id', 'user', 'location', 'is_available']

class BookingAdmin(admin.ModelAdmin):
    list_display = ['id', 'customer', 'service', 'professional', 'date', 'time']



# Classic admin registrations
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Category, CategoryAdmin)
admin.site.register(Service, ServiceAdmin)
admin.site.register(Professional, ProfessionalAdmin)
admin.site.register(Booking, BookingAdmin)

