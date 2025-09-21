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

def send_otp(request):
    if request.method == 'POST':
        email = request.POST['email']
        
        try:
            user = User.objects.get(email=email)
            otp = random.randint(100000, 999999)  # Generate a 6-digit OTP
            
            # Store OTP in session or database temporarily
            request.session['otp'] = otp
            request.session['email'] = email

            # Send OTP to the user's email
            send_mail(
                'Password Reset OTP',
                f'Your OTP for password reset is: {otp}',
                'neharane0913@gmail.com',  # Use a real email address here
                [email],
                fail_silently=False,
            )

            messages.success(request, 'OTP sent successfully to your email.')
            return redirect('verify_otp')

        except User.DoesNotExist:
            messages.error(request, 'Email address not registered.')
            return redirect('login')
    
    return render(request, 'reset_password.html')

def verify_otp(request):
    if request.method == 'POST':
        otp_entered = request.POST['otp']
        otp_stored = request.session.get('otp', None)
        email = request.session.get('email', None)

        if otp_entered == str(otp_stored):
            # OTP verified, ask user to enter new password
            return render(request, 'reset_password_confirm.html', {'email': email})
        else:
            messages.error(request, 'Invalid OTP.')
            return redirect('verify_otp')

    return render(request, 'verify_otp.html')

# View to handle password reset
def reset_password(request):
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