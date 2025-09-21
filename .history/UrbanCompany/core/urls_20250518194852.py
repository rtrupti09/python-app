from django.urls import path
from . import views

urlpatterns = [
        path("", views.index, name="index"),
        path('login/', views.login_view, name='login'),
        path('register/', views.register_view, name='register'),
        path('service/', views.service_view, name='service'),
        # path('aboutus/',views.about_us,name="about_us"),
        path('logout/', views.logout_view, name='logout'),
        path('req_password/', views.req_password, name='req_password'),
        path('reset_password/<str:email>/', views.reset_password, name='reset_password'),
            path('professional/profile/', views.professional_profile, name='professional_profile'),



]