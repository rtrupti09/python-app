from django.shortcuts import render,redirect
from django.contrib.auth import authenticate, login , logout
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.contrib import messages
from django.contrib.auth import get_user_model
import random
import re
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from .models import Professional
from django.contrib.auth.decorators import login_required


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
                elif user.is_professional:  
                    return redirect('professional_profile')
            else:
                messages.error(request, 'Invalid email or password.')
        except User.DoesNotExist:
            messages.error(request, 'Invalid email or password.')

    return render(request, 'login.html')



def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('cpassword', '')
        role = request.POST.get('user_type', '')

        # Email format validation
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Invalid email format.')
            return render(request, 'register.html', {
                'form_data': request.POST
            })

        # Password match
        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'register.html', {
                'form_data': request.POST
            })

        # Password strength
        if len(password) < 8 or not re.search(r'[A-Z]', password) or not re.search(r'\d', password):
            messages.error(request, 'Password must be at least 8 characters long, contain a number and an uppercase letter.')
            return render(request, 'register.html', {
                'form_data': request.POST
            })

        # Username/email check
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
            return render(request, 'register.html', {
                'form_data': request.POST
            })

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already registered.')
            return render(request, 'register.html', {
                'form_data': request.POST
            })

        # Create user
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

def req_password(request):
    if request.method == "POST":
        email = request.POST.get("email")  # Get email from form submission

        if not email:
            messages.error(request, "Please enter an email address.")
            return render(request, "req_password.html")

        try:
            # Check if user exists
            user = User.objects.get(email=email)

            # Generate OTP
            userotp = random.randint(1111, 999999)
            request.session["otp"] = userotp

            # Send OTP email
            subject = "PetStore - OTP for Reset Password"
            msg = f"Hello {user.username},\nYour OTP to reset password is: {userotp}\nThank you for using our services."
            try:
                send_mail(subject, msg, 'your_email@gmail.com', [user.email])
                messages.success(request, "OTP sent to your email.")
                return redirect("reset_password", email=user.email)
            except Exception as e:
                messages.error(request, f"Error sending OTP email: {e}")
                return render(request, "req_password.html")

        except User.DoesNotExist:
            messages.error(request, "No account found with this email address.")
            return render(request, "req_password.html")

    return render(request, "req_password.html")


def reset_password(request, email):
    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        messages.error(request, "Invalid reset link.")
        return redirect("req_password")

    if request.method == "POST":
        otp_entered = request.POST.get("otp")
        session_otp = request.session.get("otp")  # OTP from the session
        original_otp = request.POST.get("original_otp")  # Optional hidden field
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")

        # Check OTP
        if str(session_otp) != str(otp_entered):
            messages.error(request, "Incorrect OTP. Please try again.")
            return render(request, "reset_password.html", {"email": email, "original_otp": original_otp})

        # Check password match
        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, "reset_password.html", {"email": email, "original_otp": original_otp})

        try:
            validate_password(password)
            user.set_password(password)
            user.save()

            # Clear OTP from session after successful reset
            request.session.pop("otp", None)

            messages.success(request, "Password reset successful. Please log in.")
            return redirect("login")
        except Exception as e:
            messages.error(request, str(e))
            return render(request, "reset_password.html", {"email": email, "original_otp": original_otp})

    # If GET request, render the form
    otp = request.GET.get("otp", "")
    return render(request, "reset_password.html", {"email": email, "original_otp": otp})


@login_required
def professional_profile(request):
    step = int(request.POST.get('step', 1))

    # Initialize or load form data from session
    form_data = request.session.get('prof_form_data', {})

    if request.method == 'POST':
        # Update form_data with posted data for current step
        if step == 1:
            form_data['bio'] = request.POST.get('bio', '')
            form_data['gender'] = request.POST.get('gender', '')
            form_data['age'] = request.POST.get('age', '')
            step = 2

        elif step == 2:
            form_data['location'] = request.POST.get('location', '')
            form_data['phone_number'] = request.POST.get('phone_number', '')
            form_data['experience'] = request.POST.get('experience', '')
            step = 3

        elif step == 3:
            form_data['certifications'] = request.POST.get('certifications', '')
            form_data['linkedin'] = request.POST.get('linkedin', '')
            form_data['service_area'] = request.POST.get('service_area', '')
            form_data['is_available'] = request.POST.get('is_available') == 'on'

            # Save data to DB
            professional, created = Professional.objects.update_or_create(
                user=request.user,
                defaults={
                    'bio': form_data.get('bio', ''),
                    'gender': form_data.get('gender', ''),
                    'age': form_data.get('age') or None,
                    'location': form_data.get('location', ''),
                    'phone_number': form_data.get('phone_number', ''),
                    'experience': form_data.get('experience') or 0,
                    'certifications': form_data.get('certifications', ''),
                    'linkedin': form_data.get('linkedin', ''),
                    'service_area': form_data.get('service_area', ''),
                    'is_available': form_data.get('is_available', True),
                }
            )
            # Clear session
            if 'prof_form_data' in request.session:
                del request.session['prof_form_data']

            return redirect('professional_profile_success')

        # Save updated data back to session
        request.session['prof_form_data'] = form_data

    else:
        # If GET, try to load existing professional data to prefill form
        try:
            prof = Professional.objects.get(user=request.user)
            form_data = {
                'bio': prof.bio,
                'gender': prof.gender,
                'age': prof.age,
                'location': prof.location,
                'phone_number': prof.phone_number,
                'experience': prof.experience,
                'certifications': prof.certifications,
                'linkedin': prof.linkedin,
                'service_area': prof.service_area,
                'is_available': prof.is_available,
            }
            step = 1
        except Professional.DoesNotExist:
            form_data = {}
            step = 1

        request.session['prof_form_data'] = form_data

    return render(request, 'professional_profile_form.html', {'step': step, 'form_data': form_data})

def profile_success(request):
    return render(request, 'core/profile_success.html')

