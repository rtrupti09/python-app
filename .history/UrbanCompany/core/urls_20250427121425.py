from django.urls import path
from . import views

urlpatterns = [
        path("", view, name="index"),
        path('login/', views.login_view, name='login'),
        path('register/', views.register_view, name='register'),
]