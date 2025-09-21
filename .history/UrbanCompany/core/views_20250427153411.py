import logging

from django.shortcuts import render,redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Booking, Professional, Service
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model

User = get_user_model()

# Create your views here.

def index(req):
    return render(req, "index.html")

logger = logging.getLogger(__name__)

def login_view(request):
    if request.method == 'POST':
        email = request.POST['username']  # Using email as username
        password = request.POST['password']

        try:
            # Fetch user by email
            user_obj = User.objects.get(email=email)
            logger.debug(f"Attempting login for user: {user_obj.username}, password: {password}")  # Log the username and password

            # Authenticate with the username of the user (as email is used as username)
            user = authenticate(request, username=user_obj.username, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, 'Login successful.')

                # Redirect based on user role
                if user.is_customer:
                    return redirect('index')  # Redirect customer to home
                elif user.is_professional:
                    return redirect('professional_dashboard')  # Redirect professional to dashboard
                else:
                    return redirect('index')  # Fallback if no role assigned
            else:
                messages.error(request, 'Invalid email or password.')
        except User.DoesNotExist:
            messages.error(request, 'Invalid email or password.')
            logger.error("User not found with email: %s", email)  # Log error if user does not exist

    return render(request, 'login.html')


def register_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        user_type = request.POST.get('user_type')  # Get the selected user type (either 'customer' or 'professional')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            
            if user_type == 'customer':
                user.is_customer = True
            elif user_type == 'professional':
                user.is_professional = True
            
            user.save()
            
            messages.success(request, 'Account created successfully. You can now log in.')
            return redirect('login')
    
    return render(request, 'register.html')



def service_view(request):
    return render(request, "service.html")

def about_us(request):
    return render(request, 'aboutus.html')

@login_required
def professional_dashboard(request):
    if not request.user.is_professional:
        messages.error(request, "You must be a professional to access this page.")
        return redirect('index')
    
    # Fetch the logged-in professional's profile
    professional = Professional.objects.get(user=request.user)
    
    # Get all bookings for this professional
    bookings = Booking.objects.filter(professional=professional).order_by('-date', '-time')
    
    context = {
        'professional': professional,
        'bookings': bookings,
    }
    return render(request, 'professional_dashboard.html', context)

@login_required
def accept_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.professional.user != request.user:
        messages.error(request, "This booking doesn't belong to you.")
        return redirect('professional_dashboard')

    booking.status = 'Confirmed'
    booking.save()
    messages.success(request, "Booking accepted successfully.")
    return redirect('professional_dashboard')

@login_required
def reject_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.professional.user != request.user:
        messages.error(request, "This booking doesn't belong to you.")
        return redirect('professional_dashboard')

    booking.status = 'Cancelled'
    booking.save()
    messages.success(request, "Booking rejected successfully.")
    return redirect('professional_dashboard')

@login_required
def complete_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id)
    if booking.professional.user != request.user:
        messages.error(request, "This booking doesn't belong to you.")
        return redirect('professional_dashboard')

    booking.status = 'Completed'
    booking.save()
    messages.success(request, "Booking marked as completed.")
    return redirect('professional_dashboard')