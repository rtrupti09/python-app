from django.urls import path
from . import views

urlpatterns = [
        path("", views.index, name="index"),
        path('login/', views.login_view, name='login'),
        path('register/', views.register_view, name='register'),
        path('service/', views.service_view, name='service'),
        # path('aboutus/',views.about_us,name="about_us"),
        path('logout/', views.logout_view, name='logout'),
          path('send-otp/', views.send_otp, name='send_otp'),
        path('verify-otp/', views.verify_otp, name='verify_otp'),
        path('reset-password/', views.reset_password, name='reset_password'),

]