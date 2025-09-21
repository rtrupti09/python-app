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

from django.utils.html import format_html

class ProfessionalAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'get_username',
        'location',
        'service_area',
        'phone_number',
        'gender',
        'is_available',
        'is_verified',
        'average_rating',
        'experience',
        'profile_pic_preview',  # add this to display the image
    ]

    def get_username(self, obj):
        return obj.user.username
    get_username.short_description = 'Username'
    get_username.admin_order_field = 'user__username'

    def profile_pic_preview(self, obj):
        if obj.profile_picture:
            return format_html('<img src="{}" style="height:50px;"/>', obj.profile_picture.url)
        return "-"
    profile_pic_preview.short_description = 'Profile Picture'
    profile_pic_preview.allow_tags = True  # (old way, optional now)

class BookingAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'service', 'date', 'status']




# Classic admin registrations
admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(Category, CategoryAdmin)
admin.site.register(Service, ServiceAdmin)
admin.site.register(Professional, ProfessionalAdmin)
admin.site.register(Booking, BookingAdmin)

