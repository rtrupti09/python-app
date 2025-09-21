from django.urls import path
from . import views

urlpatterns = [
        path("", views.index, name="index"),
        path('login/', views.login_view, name='login'),
        path('register/', views.register_view, name='register'),
        path('service/', views.service_view, name='service'),
        # path('aboutus/',views.about_us,name="about_us"),
        path('logout/', views.logout_view, name='logout'),
         path('request-password/', views.req_password, name='req_password'),
        path('reset-password/<str:uemail>/', views.reset_password, name='reset_password'),


]