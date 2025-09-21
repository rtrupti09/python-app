from django.urls import path
from . import views

urlpatterns = [
        path("", views.index, name="index"),
        path('login/', views.login_view, name='login'),
        path('register/', views.register_view, name='register'),
        path('service/', views.service_view, name='service'),
        path('aboutus/',views.about_us,name="aboutus"),
        path('professional-dashboard/', views.professional_dashboard, name="professional_dashboard"), 
           # Booking actions
        path('accept-booking/<int:booking_id>/', views.accept_booking, name='accept_booking'),
        path('reject-booking/<int:booking_id>/', views.reject_booking, name='reject_booking'),
        path('complete-booking/<int:booking_id>/', views.complete_booking, name='complete_booking'),


        
]