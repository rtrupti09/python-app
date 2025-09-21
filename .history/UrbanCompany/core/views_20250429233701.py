from django.shortcuts import render,redirect
from django.contrib.auth import authenticate, login , logout
from django.contrib import messages
from django.contrib.auth import get_user_model
import random
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator

User = get_user_model()

# Create your views here.

def index(req):
    return render(req, "index.html")

def login_view(request):
    if request.method == 'POST':
        email = request.POST['username']  # email is used as username
        password = request.POST['password']

        try:
            user_obj = User.objects.get(email=email) 
            user = authenticate(request, username=user_obj.username, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, 'Login successful.')

                # Redirect based on role
                if user.is_customer:  # Assuming 'is_customer' is the flag
                    return redirect('index')
                elif user.is_professional:  # Assuming 'is_professional' is the flag
                    return redirect('service')  # Make sure 'service' URL is created
            else:
                messages.error(request, 'Invalid email or password.')
        except User.DoesNotExist:
            messages.error(request, 'Invalid email or password.')

    return render(request, 'login.html')



def register_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        role = request.POST['user_type']  # Capture role (customer/professional)

        # Check if username or email is already taken
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        else:
            # Create the user with the correct role
            user = User.objects.create_user(username=username, email=email, password=password)
            if role == 'customer':
                user.is_customer = True
            elif role == 'professional':
                user.is_professional = True
            user.save()

            messages.success(request, 'Account created successfully. You can now log in.')
            return redirect('login')
    
    return render(request, 'register.html')

def logout_view(request):
    logout(request)
    return redirect('index')

def service_view(request):
    return render(request, "service.html")

    if request.method == 'POST':
        new_password = request.POST['password']
        email = request.POST['email']

        try:
            user = User.objects.get(email=email)
            user.set_password(new_password)
            user.save()

            messages.success(request, 'Password reset successful. You can now log in.')
            return redirect('login')
        except User.DoesNotExist:
            messages.error(request, 'User not found.')
            return redirect('login')

    return render(request, 'reset_password_confirm.html')