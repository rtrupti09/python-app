from django.urls import path
from . import views

urlpatterns = [
        path("", views.index, name="index"),
        path('login/', views.login_view, name='login'),
        path('register/', views.register_view, name='register'),
        path('service/', views.service_view, name='service'),
        path('aboutus/',views.about_us,name="aboutus"),
        path('professional/dashboard/', views.professional_dashboard, name='professional_dashboard'),
        path('professional/add_service/', views.add_service, name='add_service'),
]