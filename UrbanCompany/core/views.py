from django.shortcuts import render,redirect, get_object_or_404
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
from .models import Professional, ServiceCategory, Service, Booking, Payment, UserProfile, Address, Order, StatusHistory, Cart, CartItem
from django.contrib.auth.decorators import login_required
import os
from django.db.models import Avg, Q, Sum
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.urls import reverse
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
import razorpay

User = get_user_model()

# Create your views here.

def index(request):
    """Home page view showing all active categories with filtering"""
    # Get search and filter parameters
    search_query = request.GET.get('search', '').strip()
    price_min = request.GET.get('price_min', '')
    price_max = request.GET.get('price_max', '')
    duration_min = request.GET.get('duration_min', '')
    duration_max = request.GET.get('duration_max', '')
    availability = request.GET.get('availability', '')
    
    # Start with base queryset for categories
    categories = ServiceCategory.objects.filter(is_active=True)
    
    # Get all services for filtering
    services = Service.objects.filter(is_active=True)
    
    # Apply search filter if provided
    if search_query:
        services = services.filter(
            Q(name__icontains=search_query)
        )
    
    # Apply price filters if provided
    if price_min:
        try:
            services = services.filter(base_price__gte=float(price_min))
            category_ids = services.values_list('category_id', flat=True).distinct()
            categories = categories.filter(id__in=category_ids)
        except ValueError:
            pass
    if price_max:
        try:
            services = services.filter(base_price__lte=float(price_max))
            category_ids = services.values_list('category_id', flat=True).distinct()
            categories = categories.filter(id__in=category_ids)
        except ValueError:
            pass
    
    # Apply duration filters if provided
    if duration_min:
        try:
            services = services.filter(duration__gte=int(duration_min))
            category_ids = services.values_list('category_id', flat=True).distinct()
            categories = categories.filter(id__in=category_ids)
        except ValueError:
            pass
    if duration_max:
        try:
            services = services.filter(duration__lte=int(duration_max))
            category_ids = services.values_list('category_id', flat=True).distinct()
            categories = categories.filter(id__in=category_ids)
        except ValueError:
            pass
    
    # Apply availability filter if provided
    if availability:
        available_services = []
        for service in services:
            available_professionals = Professional.objects.filter(
                services=service,
                is_available=True,
                is_verified=True
            )
            if (availability == 'available' and available_professionals.exists()) or \
               (availability == 'unavailable' and not available_professionals.exists()):
                available_services.append(service.id)
        
        if available_services:
            services = services.filter(id__in=available_services)
            category_ids = services.values_list('category_id', flat=True).distinct()
            categories = categories.filter(id__in=category_ids)
    
    context = {
        'categories': categories,
        'filters': {
            'search': search_query,
            'price_min': price_min,
            'price_max': price_max,
            'duration_min': duration_min,
            'duration_max': duration_max,
            'availability': availability
        }
    }
    
    return render(request, 'index.html', context)

def login_view(request):
    # Clear any existing messages
    storage = messages.get_messages(request)
    storage.used = True  # Mark all messages as used
    
    if request.method == 'POST':
        email = request.POST['username']  # email is used as username
        password = request.POST['password']

        try:
            user_obj = User.objects.get(email=email) 
            user = authenticate(request, username=user_obj.username, password=password)

            if user is not None:
                login(request, user)
                messages.success(request, 'Login successful.')

                # Different redirects based on user type
                if user.is_professional:
                    # Check if professional profile exists
                    try:
                        Professional.objects.get(user=user)
                        # If profile exists, redirect to professional dashboard
                        return redirect('professional_dashboard')
                    except Professional.DoesNotExist:
                        # If no profile exists, redirect to professional profile setup
                        return redirect('professional_profile')
                else:  # Customer login
                    # Redirect to home page for customers
                    return redirect('index')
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

    # Get user_type from URL parameter for GET requests
    user_type = request.GET.get('user_type', '')
    form_data = {'user_type': user_type} if user_type else {}
    return render(request, 'register.html', {'form_data': form_data})



def logout_view(request):
    # Clear all messages before logout
    storage = messages.get_messages(request)
    storage.used = True  # Mark all messages as used
    
    # Clear the session
    request.session.flush()
    
    # Logout the user
    logout(request)
    
    # Add a new message for successful logout
    messages.success(request, 'You have been successfully logged out.')
    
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

            # Send OTP email using template
            subject = "UrbanCompany Password Reset OTP 🔐✨"
            html_message = render_to_string('email/reset_password_otp.html', {
                'username': user.username,
                'otp': userotp
            })
            plain_message = strip_tags(html_message)
            try:
                send_mail(subject, plain_message, settings.DEFAULT_FROM_EMAIL, [user.email], html_message=html_message)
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

import re
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .models import Professional

@login_required
def professional_profile(request):
    form_data = request.session.get('prof_form_data', {})
    errors = {}

    if request.method == 'POST':
        step = int(request.POST.get('step', 1))
        action = request.POST.get('action')

        if step == 1:
            form_data['first_name'] = request.POST.get('first_name', '').strip()
            form_data['last_name'] = request.POST.get('last_name', '').strip()
            form_data['gender'] = request.POST.get('gender', '')
            form_data['age'] = request.POST.get('age', '').strip()
            form_data['bio'] = request.POST.get('bio', '').strip()

            if action == 'next':
                if not form_data['first_name']:
                    errors['first_name'] = "First name is required."
                if not form_data['last_name']:
                    errors['last_name'] = "Last name is required."
                try:
                    age = int(form_data['age'])
                    if age < 21 or age > 57:
                        errors['age'] = "Age must be between 21 and 57."
                except ValueError:
                    errors['age'] = "Age must be a valid number."
                if not form_data['gender']:
                    errors['gender'] = "Gender is required."
                if not form_data['bio']:
                    errors['bio'] = "Bio is required."

                if not errors:
                    step = 2

        elif step == 2:
            form_data['email'] = request.POST.get('email', '').strip()
            form_data['phone_number'] = request.POST.get('phone_number', '').strip()
            form_data['address'] = request.POST.get('address', '').strip()

            if action == 'next':
                if not form_data['email']:
                    errors['email'] = "Email is required."
                if not re.match(r'^\d{10}$', form_data['phone_number']) or form_data['phone_number'] == '0000000000':
                    errors['phone_number'] = "Phone number must be a valid 10-digit number and not all zeros."
                if not form_data['address']:
                    errors['address'] = "Address is required."

                if not errors:
                    step = 3

            elif action == 'back':
                step = 1

        elif step == 3:
            form_data['experience'] = request.POST.get('experience', '').strip()
            form_data['certifications'] = request.POST.get('certifications', '')
            form_data['linkedin'] = request.POST.get('linkedin', '').strip()

            if action == 'next':
                try:
                    experience_val = int(form_data.get('experience', 0) or 0)
                    if experience_val < 0:
                        errors['experience'] = "Experience cannot be negative."
                except ValueError:
                    errors['experience'] = "Experience must be a number."

                linkedin_url = form_data.get('linkedin', '')
                if linkedin_url and not re.match(r'^https?://', linkedin_url):
                    errors['linkedin'] = "LinkedIn URL must be valid."

                if not errors:
                    step = 4

            elif action == 'back':
                step = 2

        elif step == 4:
            if action == 'back':
                step = 3
            elif action == 'submit':
                user = request.user
                user.first_name = form_data.get('first_name', '')
                user.last_name = form_data.get('last_name', '')
                user.save()

                profile_picture = request.FILES.get('profile_picture')  # ✅ Correctly handled file input

                professional, created = Professional.objects.update_or_create(
                    user=user,
                    defaults={
                        'first_name': form_data.get('first_name', ''),
                        'last_name': form_data.get('last_name', ''),
                        'email': form_data.get('email', user.email),
                        'gender': form_data.get('gender', ''),
                        'age': form_data.get('age') or None,
                        'bio': form_data.get('bio', ''),
                        'phone_number': form_data.get('phone_number', ''),
                        'address': form_data.get('address', ''),
                        'location': form_data.get('address', ''),
                        'experience': int(form_data.get('experience') or 0),
                        'certifications': form_data.get('certifications', ''),
                        'linkedin': form_data.get('linkedin', ''),
                        'profile_picture': profile_picture, 
                    }
                )

                if 'prof_form_data' in request.session:
                    del request.session['prof_form_data']

                return redirect('professional_dashboard')

        request.session['prof_form_data'] = form_data

    else:
        step = 1
        try:
            prof = Professional.objects.get(user=request.user)
            form_data = {
                'first_name': prof.first_name,
                'last_name': prof.last_name,
                'gender': prof.gender,
                'age': prof.age,
                'bio': prof.bio,
                'email': prof.email,
                'phone_number': prof.phone_number,
                'address': prof.location,
                'experience': prof.experience,
                'certifications': prof.certifications,
                'linkedin': prof.linkedin,
            }
        except Professional.DoesNotExist:
            form_data = {
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
            }
        request.session['prof_form_data'] = form_data

    return render(request, 'professional_profile_form.html', {
        'step': step,
        'form_data': form_data,
        'errors': errors,
        'email': request.user.email,
    })


@login_required
def professional_dashboard(request):
    """View for professional dashboard with statistics and recent bookings"""
    try:
        professional = Professional.objects.get(user=request.user)
        
        # Get all bookings for this professional
        bookings = Booking.objects.filter(professional=professional).select_related('service', 'customer', 'payment').order_by('-created_at')
        
        # Get bookings by status
        pending_bookings = bookings.filter(status='pending')
        confirmed_bookings = bookings.filter(status='confirmed')
        in_progress_bookings = bookings.filter(status='in_progress')
        completed_bookings = bookings.filter(status='completed')
        cancelled_bookings = bookings.filter(status='cancelled')
        
        # Get recent bookings (last 5)
        recent_bookings = bookings[:5]
        
        context = {
            'professional': professional,
            'total_bookings': bookings.count(),
            'pending_bookings': pending_bookings,
            'confirmed_bookings': confirmed_bookings,
            'in_progress_bookings': in_progress_bookings,
            'completed_bookings': completed_bookings,
            'cancelled_bookings': cancelled_bookings,
            'recent_bookings': recent_bookings,
            'debug_info': {
                'professional_id': professional.id,
                'professional_name': f"{professional.first_name} {professional.last_name}",
                'total_bookings': bookings.count(),
                'pending_count': pending_bookings.count(),
                'confirmed_count': confirmed_bookings.count(),
                'in_progress_count': in_progress_bookings.count(),
                'completed_count': completed_bookings.count(),
                'cancelled_count': cancelled_bookings.count()
            }
        }
        
        return render(request, 'professional_dashboard.html', context)
        
    except Professional.DoesNotExist:
        messages.error(request, 'Professional profile not found.')
        return redirect('professional_profile')

def profile_success(request):
    return render(request, 'profile_success.html')



@login_required
def profile_view(request):
    user = request.user
    context = {'user': user}

    if user.is_professional:
        try:
            professional = Professional.objects.get(user=user)
            context.update({
                'first_name': professional.first_name,
                'last_name': professional.last_name,
                'email': professional.email,
                'bio': professional.bio,
                'gender': professional.gender,
                'age': professional.age,
                'address': professional.address,
                'location': professional.location,
                'phone_number': professional.phone_number,
                'profile_picture': professional.profile_picture,
                'experience': professional.experience,
                'certifications': professional.certifications,
                'linkedin': professional.linkedin,
                'service_area': professional.service_area,
                'is_available': professional.is_available,
                'is_verified': professional.is_verified,
                'average_rating': professional.average_rating,
                'created_at': professional.created_at,
                'updated_at': professional.updated_at
            })
            return render(request, 'profile.html', context)  # Uses layout.html for professionals
        except Professional.DoesNotExist:
            context.update({
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email
            })
            return render(request, 'profile.html', context)  # Uses layout.html for professionals
    else:  # Customer profile
        try:
            user_profile = UserProfile.objects.get(user=user)
            # Get booking statistics
            bookings = Booking.objects.filter(customer=user)
            total_bookings = bookings.count()
            completed_bookings = bookings.filter(status='completed').count()
            pending_bookings = bookings.filter(status__in=['pending', 'confirmed', 'in_progress']).count()
            
            # Get recent bookings (last 5)
            recent_bookings = bookings.order_by('-booking_date', '-booking_time')[:5]
            
            context.update({
                'user_profile': user_profile,
                'total_bookings': total_bookings,
                'completed_bookings': completed_bookings,
                'pending_bookings': pending_bookings,
                'recent_bookings': recent_bookings
            })
            return render(request, 'user_profile.html', context)  # Uses base.html for customers
        except UserProfile.DoesNotExist:
            # If no profile exists, create one with basic info
            user_profile = UserProfile.objects.create(
                user=user,
                full_name=f"{user.first_name} {user.last_name}".strip() or user.username,
                phone_number="",
                address_line="",
                city="",
                postal_code="",
                country=""
            )
            context.update({
                'user_profile': user_profile,
                'total_bookings': 0,
                'completed_bookings': 0,
                'pending_bookings': 0,
                'recent_bookings': []
            })
            return render(request, 'user_profile.html', context)  # Uses base.html for customers

@login_required
def edit_profile(request):
    user = request.user
    context = {'user': user}
    errors = {}

    if user.is_professional:
        try:
            professional = Professional.objects.get(user=user)
            form_data = {
                'first_name': professional.first_name,
                'last_name': professional.last_name,
                'email': professional.email,
                'gender': professional.gender,
                'age': professional.age,
                'bio': professional.bio,
                'phone_number': professional.phone_number,
                'address': professional.address,
                'location': professional.location,
                'experience': professional.experience,
                'certifications': professional.certifications,
                'linkedin': professional.linkedin,
                'service_area': professional.service_area,
                'profile_picture': professional.profile_picture,
            }
        except Professional.DoesNotExist:
            form_data = {
                'first_name': user.first_name,
                'last_name': user.last_name,
                'email': user.email,
            }
    else:  # Customer profile
        try:
            user_profile = UserProfile.objects.get(user=user)
            form_data = {
                'full_name': user_profile.full_name,
                'phone_number': user_profile.phone_number,
                'address_line': user_profile.address_line,
                'city': user_profile.city,
                'postal_code': user_profile.postal_code,
                'country': user_profile.country,
                'email': user.email,
            }
        except UserProfile.DoesNotExist:
            form_data = {
                'full_name': f"{user.first_name} {user.last_name}".strip() or user.username,
                'phone_number': "",
                'address_line': "",
                'city': "",
                'postal_code': "",
                'country': "",
                'email': user.email,
            }

    if request.method == 'POST':
        if user.is_professional:
            # Handle professional profile update
            if 'delete_picture' in request.POST:
                try:
                    professional = Professional.objects.get(user=user)
                    if professional.profile_picture:
                        old_picture_path = professional.profile_picture.path
                        if os.path.exists(old_picture_path):
                            os.remove(old_picture_path)
                        professional.profile_picture = None
                        professional.save()
                        messages.success(request, 'Profile picture deleted successfully.')
                        return redirect('edit_profile')
                except Professional.DoesNotExist:
                    messages.error(request, 'Professional profile not found.')
                    return redirect('edit_profile')
                except Exception as e:
                    messages.error(request, f'Error deleting profile picture: {str(e)}')
                    return redirect('edit_profile')

            # Update user's first and last name
            user.first_name = request.POST.get('first_name', '').strip()
            user.last_name = request.POST.get('last_name', '').strip()
            user.save()

            # Validate form data
            if not user.first_name:
                errors['first_name'] = "First name is required."
            if not user.last_name:
                errors['last_name'] = "Last name is required."

            try:
                age = int(request.POST.get('age', 0))
                if age < 21 or age > 57:
                    errors['age'] = "Age must be between 21 and 57."
            except ValueError:
                errors['age'] = "Age must be a valid number."

            if not request.POST.get('gender'):
                errors['gender'] = "Gender is required."

            if not request.POST.get('bio'):
                errors['bio'] = "Bio is required."

            if not errors:
                # Handle profile picture upload
                profile_picture = request.FILES.get('profile_picture')
                
                # Update or create professional profile
                professional, created = Professional.objects.update_or_create(
                    user=user,
                    defaults={
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'email': request.POST.get('email', user.email),
                        'gender': request.POST.get('gender'),
                        'age': age,
                        'bio': request.POST.get('bio'),
                        'phone_number': request.POST.get('phone_number'),
                        'address': request.POST.get('address'),
                        'location': request.POST.get('address'),
                        'experience': int(request.POST.get('experience', 0) or 0),
                        'certifications': request.POST.get('certifications'),
                        'linkedin': request.POST.get('linkedin'),
                        'service_area': request.POST.get('service_area'),
                    }
                )

                if profile_picture:
                    if professional.profile_picture:
                        try:
                            old_picture_path = professional.profile_picture.path
                            if os.path.exists(old_picture_path):
                                os.remove(old_picture_path)
                        except Exception as e:
                            print(f"Error deleting old profile picture: {e}")
                    professional.profile_picture = profile_picture
                    professional.save()

                messages.success(request, 'Profile updated successfully.')
                return redirect('profile')

        else:  # Customer profile update
            # Validate form data
            if not request.POST.get('full_name'):
                errors['full_name'] = "Full name is required."
            if not request.POST.get('phone_number'):
                errors['phone_number'] = "Phone number is required."
            if not request.POST.get('address_line'):
                errors['address_line'] = "Address is required."
            if not request.POST.get('city'):
                errors['city'] = "City is required."
            if not request.POST.get('postal_code'):
                errors['postal_code'] = "Postal code is required."
            if not request.POST.get('country'):
                errors['country'] = "Country is required."

            if not errors:
                # Update or create user profile
                user_profile, created = UserProfile.objects.update_or_create(
                    user=user,
                    defaults={
                        'full_name': request.POST.get('full_name'),
                        'phone_number': request.POST.get('phone_number'),
                        'address_line': request.POST.get('address_line'),
                        'city': request.POST.get('city'),
                        'postal_code': request.POST.get('postal_code'),
                        'country': request.POST.get('country'),
                    }
                )

                messages.success(request, 'Profile updated successfully.')
                return redirect('profile')

    context.update({
        'form_data': form_data,
        'errors': errors,
        'is_professional': user.is_professional
    })
    return render(request, 'edit_profile.html', context)

@login_required
def edit_customer_profile(request):
    """View for editing customer profile"""
    if request.user.is_professional:
        return redirect('edit_profile')
        
    user = request.user
    context = {'user': user}
    errors = {}

    try:
        user_profile = UserProfile.objects.get(user=user)
        form_data = {
            'full_name': user_profile.full_name,
            'phone_number': user_profile.phone_number,
            'address_line': user_profile.address_line,
            'city': user_profile.city,
            'postal_code': user_profile.postal_code,
            'country': user_profile.country,
            'email': user.email,
        }
    except UserProfile.DoesNotExist:
        form_data = {
            'full_name': f"{user.first_name} {user.last_name}".strip() or user.username,
            'phone_number': "",
            'address_line': "",
            'city': "",
            'postal_code': "",
            'country': "",
            'email': user.email,
        }

    if request.method == 'POST':
        # Validate form data
        if not request.POST.get('full_name'):
            errors['full_name'] = "Full name is required."
        if not request.POST.get('phone_number'):
            errors['phone_number'] = "Phone number is required."
        if not request.POST.get('address_line'):
            errors['address_line'] = "Address is required."
        if not request.POST.get('city'):
            errors['city'] = "City is required."
        if not request.POST.get('postal_code'):
            errors['postal_code'] = "Postal code is required."
        if not request.POST.get('country'):
            errors['country'] = "Country is required."

        if not errors:
            # Update or create user profile
            user_profile, created = UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    'full_name': request.POST.get('full_name'),
                    'phone_number': request.POST.get('phone_number'),
                    'address_line': request.POST.get('address_line'),
                    'city': request.POST.get('city'),
                    'postal_code': request.POST.get('postal_code'),
                    'country': request.POST.get('country'),
                }
            )

            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')

    context.update({
        'form_data': form_data,
        'errors': errors
    })
    return render(request, 'edit_customer_profile.html', context)

def category_services(request, category_id):
    """View to show all services under a specific category"""
    print(f"\n=== Debug: category_services view called ===")
    print(f"Category ID received: {category_id}")
    
    # Get search and filter parameters
    search_query = request.GET.get('search', '').strip()
    price_min = request.GET.get('price_min', '')
    price_max = request.GET.get('price_max', '')
    duration_min = request.GET.get('duration_min', '')
    duration_max = request.GET.get('duration_max', '')
    availability = request.GET.get('availability', '')
    
    # Debug: Check all categories
    print("\nAll categories in database:")
    all_categories = ServiceCategory.objects.all()
    for cat in all_categories:
        print(f"- ID: {cat.id}, Name: {cat.name}, Active: {cat.is_active}")
    
    try:
        category = ServiceCategory.objects.get(id=category_id, is_active=True)
        print(f"\nCategory found: {category.name}")
        print(f"Category active status: {category.is_active}")
    except ServiceCategory.DoesNotExist:
        print(f"\nCategory with ID {category_id} not found or not active")
        # Debug: Check if category exists but is inactive
        try:
            inactive_category = ServiceCategory.objects.get(id=category_id)
            print(f"Category exists but is inactive: {inactive_category.name}")
        except ServiceCategory.DoesNotExist:
            print("Category does not exist at all")
        return render(request, 'services.html', {
            'error': 'Category not found or not active',
            'category_id': category_id
        })
    
    # Start with base queryset
    services = Service.objects.filter(category=category, is_active=True)
    
    # Apply search filter if provided
    if search_query:
        services = services.filter(
            Q(name__icontains=search_query)
        )
    
    # Apply price filters if provided
    if price_min:
        try:
            services = services.filter(base_price__gte=float(price_min))
        except ValueError:
            pass
    if price_max:
        try:
            services = services.filter(base_price__lte=float(price_max))
        except ValueError:
            pass
    
    # Apply duration filters if provided
    if duration_min:
        try:
            services = services.filter(duration__gte=int(duration_min))
        except ValueError:
            pass
    if duration_max:
        try:
            services = services.filter(duration__lte=int(duration_max))
        except ValueError:
            pass
    
    print(f"\nNumber of active services found for category: {services.count()}")
    
    # Get professionals for each service
    services_with_professionals = []
    for service in services:
        available_professionals = Professional.objects.filter(
            services=service,
            is_available=True,
            is_verified=True
        ).annotate(avg_rating=Avg('average_rating')).select_related('user')
        
        # Apply availability filter if provided
        if availability == 'available' and available_professionals.count() == 0:
            continue
        elif availability == 'unavailable' and available_professionals.count() > 0:
            continue
        
        print(f"\nProfessionals for service {service.name}:")
        print(f"- Count: {available_professionals.count()}")
        for prof in available_professionals:
            print(f"  - {prof.first_name} {prof.last_name} (ID: {prof.id})")
        
        service_data = {
            'service': service,
            'professionals': available_professionals,
            'professionals_count': available_professionals.count()
        }
        services_with_professionals.append(service_data)
    
    context = {
        'category': category,
        'services_data': services_with_professionals,
        'debug_info': {
            'category_name': category.name,
            'services_count': services.count(),
            'services_with_professionals_count': len(services_with_professionals),
            'category_id': category_id,
            'all_categories_count': ServiceCategory.objects.count(),
            'all_services_count': Service.objects.count()
        },
        # Add filter parameters to context for template
        'filters': {
            'search': search_query,
            'price_min': price_min,
            'price_max': price_max,
            'duration_min': duration_min,
            'duration_max': duration_max,
            'availability': availability
        }
    }
    
    print("\nContext being sent to template:")
    print(f"- Category: {context['category'].name}")
    print(f"- Services count: {context['debug_info']['services_count']}")
    print(f"- Services with professionals: {context['debug_info']['services_with_professionals_count']}")
    print(f"- All categories count: {context['debug_info']['all_categories_count']}")
    print(f"- All services count: {context['debug_info']['all_services_count']}")
    
    return render(request, 'services.html', context)

@login_required
def book_service(request, service_id):
    """View to handle service booking"""
    try:
        service = Service.objects.get(id=service_id, is_active=True)
    except Service.DoesNotExist:
        messages.error(request, 'Service not found or not available.')
        return redirect('index')
    
    professionals = Professional.objects.filter(
        services=service,
        is_available=True,
        is_verified=True
    ).annotate(avg_rating=Avg('average_rating')).select_related('user')
    
    if request.method == 'POST':
        try:
            # Extract and validate form data
            professional_id = request.POST.get('professional')
            booking_date = request.POST.get('booking_date')
            booking_time = request.POST.get('booking_time')
            address = request.POST.get('address')
            notes = request.POST.get('notes', '')
            
            # Validate required fields
            if not all([professional_id, booking_date, booking_time, address]):
                missing_fields = []
                if not professional_id: missing_fields.append('professional')
                if not booking_date: missing_fields.append('booking_date')
                if not booking_time: missing_fields.append('booking_time')
                if not address: missing_fields.append('address')
                error_msg = f'Missing required fields: {", ".join(missing_fields)}'
                messages.error(request, error_msg)
                return redirect('book_service', service_id=service_id)
            
            try:
                professional = Professional.objects.get(id=professional_id)
            except Professional.DoesNotExist:
                messages.error(request, 'Selected professional not found.')
                return redirect('book_service', service_id=service_id)
            
            # Create booking
            booking = Booking.objects.create(
                customer=request.user,
                professional=professional,
                service=service,
                booking_date=booking_date,
                booking_time=booking_time,
                address=address,
                notes=notes,
                total_price=service.base_price,
                status='pending'  # Set initial status as pending
            )
            
            # Create initial payment record
            payment = Payment.objects.create(
                booking=booking,
                amount=booking.total_price,
                payment_status='Pending',
                payment_method='online'  # Always set to online payment
            )
            
            # Redirect to order confirmation page
            return redirect('confirm_booking', booking_id=booking.id)
                
        except Exception as e:
            messages.error(request, f'Error creating booking: {str(e)}')
            return redirect('book_service', service_id=service_id)
    
    context = {
        'service': service,
        'professionals': professionals,
        'debug': settings.DEBUG,
    }
    
    return render(request, 'book_service.html', context)

@login_required
def confirm_booking(request, booking_id):
    """View to show order confirmation page"""
    print(f"\n=== Debug: confirm_booking view called ===")
    print(f"Booking ID received: {booking_id}")
    print(f"User: {request.user.username}")
    
    try:
        booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
        print(f"\nBooking found:")
        print(f"- ID: {booking.id}")
        print(f"- Service: {booking.service.name}")
        print(f"- Total Price: {booking.total_price}")
        
        # Create payment record
        payment = Payment.objects.get_or_create(
            booking=booking,
            defaults={
                'amount': booking.total_price,
                'payment_status': 'Pending',
                'payment_method': 'online'
            }
        )[0]
        print(f"\nPayment record:")
        print(f"- ID: {payment.id}")
        print(f"- Status: {payment.payment_status}")
        print(f"- Amount: {payment.amount}")

        # Create Razorpay order
        try:
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            amount_paise = int(booking.total_price * 100)  # Convert to paise
            print(f"\nCreating Razorpay order:")
            print(f"- Amount in paise: {amount_paise}")
            
            razorpay_order = client.order.create({
                'amount': amount_paise,
                'currency': 'INR',
                'payment_capture': 1
            })
            print(f"Razorpay order created:")
            print(f"- Order ID: {razorpay_order['id']}")
            
        except Exception as razorpay_error:
            print(f"\nRazorpay error: {str(razorpay_error)}")
            raise razorpay_error
        
        context = {
            'booking': booking,
            'payment': payment,
            'user': request.user,
            'razorpay_key': settings.RAZORPAY_KEY_ID,
            'order_id': razorpay_order['id'],
            'amount': amount_paise
        }
        
        return render(request, 'order_confirmation.html', context)
        
    except Booking.DoesNotExist:
        print(f"\nBooking not found")
        messages.error(request, "Booking not found.")
        return redirect('index')
    except Payment.DoesNotExist:
        print(f"\nPayment record not found")
        messages.error(request, "Payment record not found.")
        return redirect('index')
    except Exception as e:
        print(f"\nUnexpected error: {str(e)}")
        print(f"Error type: {type(e)}")
        messages.error(request, f"An error occurred: {str(e)}")
        return redirect('payment_failed')

@csrf_exempt
def payment_success(request):
    """Handle successful payment"""
    print("\n=== Debug: payment_success view called ===")
    
    try:
        # Get payment details from either POST or GET
        razorpay_payment_id = request.POST.get('razorpay_payment_id') or request.GET.get('payment_id')
        razorpay_order_id = request.POST.get('razorpay_order_id') or request.GET.get('order_id')
        razorpay_signature = request.POST.get('razorpay_signature') or request.GET.get('signature')
        booking_id = request.POST.get('booking_id')

        print(f"Payment ID: {razorpay_payment_id}")
        print(f"Order ID: {razorpay_order_id}")
        print(f"Booking ID: {booking_id}")

        if not all([razorpay_payment_id, razorpay_order_id, razorpay_signature]):
            messages.error(request, "Missing payment details.")
            return redirect('payment_failed')

        # Verify payment signature
        try:
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            params_dict = {
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_order_id': razorpay_order_id,
                'razorpay_signature': razorpay_signature
            }
            client.utility.verify_payment_signature(params_dict)
        except Exception as e:
            print(f"Signature verification failed: {str(e)}")
            messages.error(request, "Payment verification failed.")
            return redirect('payment_failed')

        # Check if this is a cart checkout payment
        cart_checkout_bookings = request.session.get('cart_checkout_bookings', [])
        cart_checkout_total = request.session.get('cart_checkout_total', 0)
        
        print(f"Cart checkout bookings: {cart_checkout_bookings}")
        print(f"Cart checkout total: {cart_checkout_total}")
        print(f"Booking ID: {booking_id}")
        
        is_cart_checkout = booking_id and booking_id in cart_checkout_bookings and len(cart_checkout_bookings) > 1

        if is_cart_checkout:
            # Handle cart checkout payment - update all bookings
            try:
                print(f"Processing cart checkout payment for {len(cart_checkout_bookings)} bookings")
                
                # Get all bookings from cart checkout
                all_bookings = Booking.objects.filter(
                    id__in=cart_checkout_bookings,
                    customer=request.user
                )
                
                print(f"Found {all_bookings.count()} bookings")
                
                # Update all payment records for these bookings
                all_payments = Payment.objects.filter(
                    booking__in=all_bookings,
                    payment_status='Pending'
                )
                
                print(f"Found {all_payments.count()} pending payments")
                
                for payment in all_payments:
                    payment.payment_status = 'Completed'
                    payment.transaction_id = razorpay_payment_id
                    payment.save()
                    print(f"Updated payment for booking {payment.booking.id}")
                
                # Update all bookings status
                for booking in all_bookings:
                    booking.update_status('payment_completed', user=request.user)
                    print(f"Updated booking {booking.id} to payment_completed")
                
                # Send confirmation email to customer with all bookings
                subject = f'Payment Successful - Multiple Bookings - UrbanCompany'
                booking_url = request.build_absolute_uri(
                    reverse('booking_confirmation', args=[all_bookings.first().id])
                )
                html_message = render_to_string('email/payment_successful.html', {
                    'booking': all_bookings.first(),
                    'payment': all_payments.first(),
                    'booking_url': booking_url,
                    'all_bookings': all_bookings,
                    'is_cart_checkout': True
                })
                plain_message = strip_tags(html_message)
                
                send_mail(
                    subject=subject,
                    message=plain_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[request.user.email],
                    html_message=html_message,
                    fail_silently=False,
                )

                # Send notifications to all professionals
                for booking in all_bookings:
                    professional_subject = f'New Payment Received - Booking #{booking.id}'
                    professional_html_message = render_to_string('email/professional_payment_notification.html', {
                        'booking': booking,
                        'payment': booking.payment,
                        'booking_url': request.build_absolute_uri(
                            reverse('professional_booking_details', args=[booking.id])
                        )
                    })
                    professional_plain_message = strip_tags(professional_html_message)
                    
                    send_mail(
                        subject=professional_subject,
                        message=professional_plain_message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[booking.professional.user.email],
                        html_message=professional_html_message,
                        fail_silently=False,
                    )
                    print(f"Sent notification to professional for booking {booking.id}")

                # Clear session data
                request.session.pop('cart_checkout_bookings', None)
                request.session.pop('cart_checkout_total', None)

                messages.success(request, f"Payment successful! Your {len(all_bookings)} bookings have been confirmed.")
                return redirect('booking_confirmation', booking_id=all_bookings.first().id)
                
            except (Payment.DoesNotExist, Booking.DoesNotExist) as e:
                print(f"Error processing cart checkout payment: {str(e)}")
                messages.error(request, "Payment record or booking not found.")
                return redirect('payment_failed')
            except Exception as e:
                print(f"Error processing cart checkout payment: {str(e)}")
                messages.error(request, "Error processing payment.")
                return redirect('payment_failed')
        else:
            # Handle single booking payment
            if booking_id:
                try:
                    booking = Booking.objects.get(id=booking_id, customer=request.user)
                except Booking.DoesNotExist:
                    messages.error(request, "Booking not found.")
                    return redirect('payment_failed')

                # Update payment record
                try:
                    payment = Payment.objects.get(booking=booking, payment_status='Pending')
                    payment.payment_status = 'Completed'
                    payment.transaction_id = razorpay_payment_id
                    payment.save()
                    
                    # Update booking status
                    booking.update_status('payment_completed', user=request.user)
                    
                    # Check if there are other pending payments for this user (cart checkout fallback)
                    other_pending_payments = Payment.objects.filter(
                        booking__customer=request.user,
                        payment_status='Pending'
                    ).exclude(booking=booking)
                    
                    if other_pending_payments.exists():
                        print(f"Found {other_pending_payments.count()} other pending payments - updating them too")
                        for other_payment in other_pending_payments:
                            other_payment.payment_status = 'Completed'
                            other_payment.transaction_id = razorpay_payment_id
                            other_payment.save()
                            other_payment.booking.update_status('payment_completed', user=request.user)
                            print(f"Updated additional payment for booking {other_payment.booking.id}")
                    
                    # Send confirmation emails
                    subject = f'Payment Successful - Booking #{booking.id} - UrbanCompany'
                    booking_url = request.build_absolute_uri(
                        reverse('booking_confirmation', args=[booking.id])
                    )
                    html_message = render_to_string('email/payment_successful.html', {
                        'booking': booking,
                        'payment': payment,
                        'booking_url': booking_url
                    })
                    plain_message = strip_tags(html_message)
                    
                    send_mail(
                        subject=subject,
                        message=plain_message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[booking.customer.email],
                        html_message=html_message,
                        fail_silently=False,
                    )

                    # Send notification to professional
                    professional_subject = f'New Payment Received - Booking #{booking.id}'
                    professional_html_message = render_to_string('email/professional_payment_notification.html', {
                        'booking': booking,
                        'payment': payment,
                        'booking_url': request.build_absolute_uri(
                            reverse('professional_booking_details', args=[booking.id])
                        )
                    })
                    professional_plain_message = strip_tags(professional_html_message)
                    
                    send_mail(
                        subject=professional_subject,
                        message=professional_plain_message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[booking.professional.user.email],
                        html_message=professional_html_message,
                        fail_silently=False,
                    )

                    messages.success(request, "Payment successful! Your booking has been confirmed.")
                    return redirect('booking_confirmation', booking_id=booking.id)
                    
                except Payment.DoesNotExist:
                    messages.error(request, "Payment record not found.")
                    return redirect('payment_failed')
            else:
                # Handle legacy cart checkout payment (fallback)
                try:
                    # Get the latest pending payment for the user's bookings
                    payment = Payment.objects.filter(
                        booking__customer=request.user,
                        payment_status='Pending'
                    ).latest('created_at')
                    
                    # Update payment status
                    payment.payment_status = 'Completed'
                    payment.transaction_id = razorpay_payment_id
                    payment.save()
                    
                    # Update all associated bookings
                    booking = payment.booking
                    booking.update_status('payment_completed', user=request.user)
                    
                    # Send confirmation email to customer
                    subject = f'Payment Successful - Booking #{booking.id} - UrbanCompany'
                    booking_url = request.build_absolute_uri(
                        reverse('booking_confirmation', args=[booking.id])
                    )
                    html_message = render_to_string('email/payment_successful.html', {
                        'booking': booking,
                        'payment': payment,
                        'booking_url': booking_url
                    })
                    plain_message = strip_tags(html_message)
                    
                    send_mail(
                        subject=subject,
                        message=plain_message,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[booking.customer.email],
                        html_message=html_message,
                        fail_silently=False,
                    )
                    
                    messages.success(request, "Payment successful! Your booking has been confirmed.")
                    return redirect('booking_confirmation', booking_id=booking.id)
                    
                except Payment.DoesNotExist:
                    messages.error(request, "Payment record not found.")
                    return redirect('payment_failed')
                except Exception as e:
                    print(f"Error processing cart payment: {str(e)}")
                    messages.error(request, "Error processing payment.")
                    return redirect('payment_failed')
            
    except Exception as e:
        print(f"Error in payment_success: {str(e)}")
        messages.error(request, f"Error processing payment: {str(e)}")
        return redirect('payment_failed')

def booking_success(request, booking_id):
    """Show success page after payment"""
    try:
        booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
        return render(request, 'booking_success.html', {'booking': booking})
    except Exception as e:
        messages.error(request, "Error loading booking details.")
        return redirect('home')

@login_required
def booking_confirmation(request, booking_id):
    """View to show booking confirmation"""
    print(f"\n=== Debug: booking_confirmation view called ===")
    print(f"Booking ID received: {booking_id}")
    print(f"User: {request.user.username}")
    
    try:
        booking = Booking.objects.get(id=booking_id, customer=request.user)
        print(f"\nBooking found:")
        print(f"- ID: {booking.id}")
        print(f"- Service: {booking.service.name}")
        print(f"- Professional: {booking.professional.first_name} {booking.professional.last_name}")
        print(f"- Date: {booking.booking_date}")
        print(f"- Time: {booking.booking_time}")
        print(f"- Status: {booking.status}")
        print(f"- Total Price: {booking.total_price}")
        
        # Check if this is a cart checkout (multiple bookings)
        cart_checkout_bookings = request.session.get('cart_checkout_bookings', [])
        cart_checkout_total = request.session.get('cart_checkout_total', 0)
        
        is_cart_checkout = booking_id in cart_checkout_bookings and len(cart_checkout_bookings) > 1
        
        if is_cart_checkout:
            # Get all bookings from cart checkout
            all_bookings = Booking.objects.filter(
                id__in=cart_checkout_bookings,
                customer=request.user
            ).select_related('service', 'professional')
            
            # Use the total amount from cart checkout
            total_amount = cart_checkout_total
        else:
            # Single booking - use the booking's total price
            all_bookings = [booking]
            total_amount = float(booking.total_price)
        
        context = {
            'booking': booking,  # Keep for backward compatibility
            'all_bookings': all_bookings,  # All bookings for cart checkout
            'is_cart_checkout': is_cart_checkout,
            'total_amount': total_amount,
            'debug_info': {
                'booking_id': booking.id,
                'service_name': booking.service.name,
                'professional_name': f"{booking.professional.first_name} {booking.professional.last_name}",
                'booking_date': booking.booking_date,
                'booking_time': booking.booking_time,
                'status': booking.status
            }
        }
        
        print("\nContext being sent to template:")
        print(f"- Booking ID: {context['debug_info']['booking_id']}")
        print(f"- Service: {context['debug_info']['service_name']}")
        print(f"- Professional: {context['debug_info']['professional_name']}")
        print(f"- Is Cart Checkout: {is_cart_checkout}")
        print(f"- Total Bookings: {len(all_bookings)}")
        
        # Clear session data after showing confirmation (to prevent issues with subsequent bookings)
        if is_cart_checkout:
            request.session.pop('cart_checkout_bookings', None)
            request.session.pop('cart_checkout_total', None)
        
        return render(request, 'booking_confirmation.html', context)
    except Booking.DoesNotExist:
        print(f"\nBooking not found or user not authorized")
        messages.error(request, 'Booking not found or you are not authorized to view this booking.')
        return redirect('index')
    except Exception as e:
        print(f"\nError in booking_confirmation view: {str(e)}")
        messages.error(request, 'An error occurred while retrieving the booking details.')
        return redirect('index')

@login_required
def professional_orders(request):
    """View to show and manage professional's orders"""
    try:
        professional = Professional.objects.get(user=request.user)
        
        # Get all bookings for this professional
        bookings = Booking.objects.filter(professional=professional).select_related('service', 'customer', 'payment').order_by('-created_at')
        
        if request.method == 'POST':
            booking_id = request.POST.get('booking_id')
            action = request.POST.get('action')
            notes = request.POST.get('notes', '')
            
            try:
                booking = Booking.objects.get(id=booking_id, professional=professional)
                
                if action == 'confirm':
                    if booking.status == 'payment_completed':
                        booking.update_status('confirmed', user=request.user)
                        if notes:
                            StatusHistory.objects.filter(booking=booking).latest('changed_at').notes = notes
                        
                        # Send confirmation email to customer
                        subject = f'Booking #{booking.id} Confirmed - Urban Company'
                        booking_url = request.build_absolute_uri(
                            reverse('booking_confirmation', args=[booking.id])
                        )
                        html_message = render_to_string('email/booking_confirmed.html', {
                            'booking': booking,
                            'booking_url': booking_url,
                            'notes': notes
                        })
                        plain_message = strip_tags(html_message)
                        
                        send_mail(
                            subject=subject,
                            message=plain_message,
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            recipient_list=[booking.customer.email],
                            html_message=html_message,
                            fail_silently=False,
                        )
                        
                        messages.success(request, f'Booking #{booking.id} has been confirmed and customer has been notified.')
                
                elif action == 'start':
                    if booking.status == 'confirmed':
                        booking.update_status('in_progress', user=request.user)
                        if notes:
                            StatusHistory.objects.filter(booking=booking).latest('changed_at').notes = notes
                        messages.success(request, f'Booking #{booking.id} has been marked as in progress.')
                
                elif action == 'complete':
                    if booking.status == 'in_progress':
                        booking.update_status('completed', user=request.user)
                        if notes:
                            StatusHistory.objects.filter(booking=booking).latest('changed_at').notes = notes
                        messages.success(request, f'Booking #{booking.id} has been marked as completed.')
                
                elif action == 'cancel':
                    if booking.status in ['pending', 'payment_completed', 'confirmed']:
                        booking.update_status('cancelled', user=request.user)
                        if notes:
                            StatusHistory.objects.filter(booking=booking).latest('changed_at').notes = notes
                        
                        # Send cancellation email to customer (not professional)
                        subject = f'Booking #{booking.id} Cancelled by Professional - Urban Company'
                        booking_url = request.build_absolute_uri(
                            reverse('booking_confirmation', args=[booking.id])
                        )
                        html_message = render_to_string('email/booking_cancelled.html', {
                            'booking': booking,
                            'booking_url': booking_url,
                            'notes': notes
                        })
                        plain_message = strip_tags(html_message)
                        
                        send_mail(
                            subject=subject,
                            message=plain_message,
                            from_email=settings.DEFAULT_FROM_EMAIL,
                            recipient_list=[booking.customer.email],
                            html_message=html_message,
                            fail_silently=False,
                        )
                        
                        messages.success(request, 'Booking has been cancelled successfully.')
                    else:
                        messages.warning(request, f'Booking #{booking.id} cannot be cancelled in its current status.')
                
            except Booking.DoesNotExist:
                messages.error(request, 'Booking not found.')
            except Exception as e:
                messages.error(request, f'Error processing booking: {str(e)}')
            
            return redirect('professional_orders')
        
        # Group bookings by status
        pending_bookings = bookings.filter(status='pending')
        payment_pending_bookings = bookings.filter(status='payment_pending')
        payment_completed_bookings = bookings.filter(status='payment_completed')
        confirmed_bookings = bookings.filter(status='confirmed')
        in_progress_bookings = bookings.filter(status='in_progress')
        completed_bookings = bookings.filter(status='completed')
        cancelled_bookings = bookings.filter(status='cancelled')
        
        # Debug information
        print(f"\n=== Professional Orders Debug ===")
        print(f"Professional: {professional.get_full_name()}")
        print(f"Total bookings: {bookings.count()}")
        print(f"Pending: {pending_bookings.count()}")
        print(f"Payment Pending: {payment_pending_bookings.count()}")
        print(f"Payment Completed: {payment_completed_bookings.count()}")
        print(f"Confirmed: {confirmed_bookings.count()}")
        print(f"In Progress: {in_progress_bookings.count()}")
        print(f"Completed: {completed_bookings.count()}")
        print(f"Cancelled: {cancelled_bookings.count()}")
        
        # List all bookings with their status
        for booking in bookings:
            payment_status = booking.payment.payment_status if hasattr(booking, 'payment') and booking.payment else 'No Payment'
            print(f"Booking #{booking.id}: {booking.service.name} - Status: {booking.status} - Payment: {payment_status}")
        
        # Calculate earnings and payment statistics
        total_earnings = completed_bookings.aggregate(total=Sum('total_price'))['total'] or 0
        pending_earnings = payment_completed_bookings.aggregate(total=Sum('total_price'))['total'] or 0
        confirmed_earnings = confirmed_bookings.aggregate(total=Sum('total_price'))['total'] or 0
        
        context = {
            'professional': professional,
            'pending_bookings': pending_bookings,
            'payment_pending_bookings': payment_pending_bookings,
            'payment_completed_bookings': payment_completed_bookings,
            'confirmed_bookings': confirmed_bookings,
            'in_progress_bookings': in_progress_bookings,
            'completed_bookings': completed_bookings,
            'cancelled_bookings': cancelled_bookings,
            'total_bookings': bookings.count(),
            'total_earnings': total_earnings,
            'pending_earnings': pending_earnings,
            'confirmed_earnings': confirmed_earnings,
            'debug_info': {
                'professional_id': professional.id,
                'professional_name': f"{professional.first_name} {professional.last_name}",
                'total_bookings': bookings.count(),
                'pending_count': pending_bookings.count(),
                'payment_pending_count': payment_pending_bookings.count(),
                'payment_completed_count': payment_completed_bookings.count(),
                'confirmed_count': confirmed_bookings.count(),
                'in_progress_count': in_progress_bookings.count(),
                'completed_count': completed_bookings.count(),
                'cancelled_count': cancelled_bookings.count()
            }
        }
        
        return render(request, 'professional_orders.html', context)
        
    except Professional.DoesNotExist:
        messages.error(request, 'Professional profile not found.')
        return redirect('professional_profile')

@login_required
def professional_services(request):
    """View for professionals to manage their services"""
    try:
        professional = Professional.objects.get(user=request.user)
        
        # Get all services associated with this professional
        my_services = professional.services.all()
        
        # Get all available categories
        categories = ServiceCategory.objects.filter(is_active=True)
        
        if request.method == 'POST':
            action = request.POST.get('action')
            
            if action == 'add_service':
                service_id = request.POST.get('service_id')
                try:
                    service = Service.objects.get(id=service_id, is_active=True)
                    professional.services.add(service)
                    messages.success(request, f'Service "{service.name}" added to your profile.')
                except Service.DoesNotExist:
                    messages.error(request, 'Service not found.')
            
            elif action == 'remove_service':
                service_id = request.POST.get('service_id')
                try:
                    service = Service.objects.get(id=service_id)
                    professional.services.remove(service)
                    messages.success(request, f'Service "{service.name}" removed from your profile.')
                except Service.DoesNotExist:
                    messages.error(request, 'Service not found.')
            
            elif action == 'add_category':
                name = request.POST.get('name', '').strip()
                description = request.POST.get('description', '').strip()
                icon = request.FILES.get('icon')
                
                if not name:
                    messages.error(request, 'Category name is required.')
                else:
                    category = ServiceCategory.objects.create(
                        name=name,
                        description=description,
                        icon=icon,
                        is_active=True
                    )
                    messages.success(request, f'Category "{category.name}" created successfully.')
            
            elif action == 'add_service_to_category':
                category_id = request.POST.get('category_id')
                name = request.POST.get('name', '').strip()
                description = request.POST.get('description', '').strip()
                base_price = request.POST.get('base_price')
                duration = request.POST.get('duration')
                image = request.FILES.get('image')
                
                if not all([name, description, base_price, duration, category_id]):
                    messages.error(request, 'All fields are required.')
                else:
                    try:
                        category = ServiceCategory.objects.get(id=category_id)
                        service = Service.objects.create(
                            category=category,
                            name=name,
                            description=description,
                            base_price=base_price,
                            duration=duration,
                            image=image,
                            is_active=True
                        )
                        professional.services.add(service)
                        messages.success(request, f'Service "{service.name}" created and added to your profile.')
                    except ServiceCategory.DoesNotExist:
                        messages.error(request, 'Category not found.')
                    except ValueError:
                        messages.error(request, 'Invalid price or duration value.')
            
            return redirect('professional_services')
        
        # Get all services not yet associated with the professional
        available_services = Service.objects.filter(is_active=True).exclude(id__in=my_services)
        
        context = {
            'professional': professional,
            'my_services': my_services,
            'available_services': available_services,
            'categories': categories,
        }
        
        return render(request, 'professional_services.html', context)
        
    except Professional.DoesNotExist:
        messages.error(request, 'Professional profile not found.')
        return redirect('professional_profile')

@login_required
def customer_bookings(request):
    if not request.user.is_customer:
        messages.error(request, 'Access denied. This page is for customers only.')
        return redirect('index')
        
    user = request.user
    bookings = Booking.objects.filter(customer=user).select_related('service', 'professional', 'payment').order_by('-booking_date', '-booking_time')
    
    # Filter bookings by status if requested
    status = request.GET.get('status')
    if status:
        bookings = bookings.filter(status=status)
    
    # Get booking statistics
    total_bookings = bookings.count()
    completed_bookings = bookings.filter(status='completed').count()
    payment_completed_bookings = bookings.filter(status='payment_completed').count()
    confirmed_bookings = bookings.filter(status='confirmed').count()
    in_progress_bookings = bookings.filter(status='in_progress').count()
    pending_bookings = bookings.filter(status='pending').count()
    cancelled_bookings = bookings.filter(status='cancelled').count()
    
    context = {
        'bookings': bookings,
        'total_bookings': total_bookings,
        'completed_bookings': completed_bookings,
        'payment_completed_bookings': payment_completed_bookings,
        'confirmed_bookings': confirmed_bookings,
        'in_progress_bookings': in_progress_bookings,
        'pending_bookings': pending_bookings,
        'cancelled_bookings': cancelled_bookings,
        'current_status': status
    }
    
    return render(request, 'customer_bookings.html', context)

def about_us(request):
    """View for the About Us page"""
    return render(request, 'aboutus.html')

def contact(request):
    """View for the Contact Us page"""
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        subject = request.POST.get('subject')
        message = request.POST.get('message')
        
        # Prepare email content
        email_subject = f'New Contact Form Submission: {subject}'
        email_message = f"""
        New contact form submission from UrbanCompany website:
        
        Name: {name}
        Email: {email}
        Phone: {phone}
        Subject: {subject}
        
        Message:
        {message}
        """
        
        try:
            # Send email
            send_mail(
                subject=email_subject,
                message=email_message,
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[settings.EMAIL_HOST_USER],  # Send to your email
                fail_silently=False,
            )
            
            # Check if request is AJAX
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'status': 'success', 'message': 'Thank you for your message! We will get back to you soon.'})
            else:
                messages.success(request, 'Thank you for your message! We will get back to you soon.')
                return redirect('contact')
                
        except Exception as e:
            error_message = 'Sorry, there was an error sending your message. Please try again later.'
            print(f"Error sending email: {str(e)}")  # For debugging
            
            # Check if request is AJAX
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'status': 'error', 'message': error_message}, status=400)
            else:
                messages.error(request, error_message)
                return redirect('contact')
    
    return render(request, 'contact.html')

def initiate_payment(request):
    if request.method == "POST":
        try:
            # Get the service and address details from the request
            service_id = request.POST.get('service_id')
            address_id = request.POST.get('address_id')
            quantity = int(request.POST.get('quantity', 1))
            
            service = Service.objects.get(id=service_id)
            address = Address.objects.get(id=address_id, user=request.user)
            
            # Calculate total amount
            total_amount = service.price * quantity
            
            # Create order in database
            order = Order.objects.create(
                user=request.user,
                service=service,
                quantity=quantity,
                address=address,
                total_amount=total_amount,
                payment_status='PENDING'
            )
            
            # Create payment record
            payment = Payment.objects.create(
                order=order,
                user=request.user,
                payment_mode='Online',
                payment_status='PENDING',
                amount=total_amount
            )
            
            return render(request, 'payment.html', {
                'order': order,
                'payment': payment,
                'amount': total_amount,
                'user': request.user,
                'service': service,
                'address': address
            })
            
        except Exception as e:
            messages.error(request, f"Error initiating payment: {str(e)}")
            return redirect('checkout')
            
    return redirect('checkout')

@csrf_exempt
def payment_callback(request):
    if request.method == "POST":
        try:
            # Update payment and order status
            payment = Payment.objects.get(user=request.user, payment_status='PENDING')
            payment.payment_status = 'DONE'
            payment.save()
            
            order = payment.order
            order.payment_status = 'PAID'
            order.save()
            
            messages.success(request, "Payment successful!")
            return redirect('order_success', order_id=order.order_id)
            
        except Exception as e:
            messages.error(request, f"Payment processing failed: {str(e)}")
            return redirect('payment_failed')
            
    return HttpResponse(status=400)

def order_success(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, 'order_success.html', {'order': order})

def payment_failed(request):
    return render(request, 'payment_failed.html')

@login_required
def payment_confirmation(request, booking_id):
    """View to show payment confirmation page"""
    if not request.user.is_authenticated:
        return redirect('login')
    
    try:
        booking = get_object_or_404(Booking, id=booking_id, customer=request.user)
        
        # Check if this is a cart checkout (multiple bookings)
        cart_checkout_bookings = request.session.get('cart_checkout_bookings', [])
        cart_checkout_total = request.session.get('cart_checkout_total', 0)
        
        is_cart_checkout = booking_id in cart_checkout_bookings and len(cart_checkout_bookings) > 1
        
        if is_cart_checkout:
            # Get all bookings from cart checkout
            all_bookings = Booking.objects.filter(
                id__in=cart_checkout_bookings,
                customer=request.user
            ).select_related('service', 'professional')
            
            # Use the total amount from cart checkout
            total_amount = cart_checkout_total
        else:
            # Single booking - use the booking's total price
            all_bookings = [booking]
            total_amount = float(booking.total_price)
        
        # Create or update payment record
        payment, created = Payment.objects.get_or_create(
            booking=booking,
            defaults={
                'amount': total_amount,
                'payment_status': 'Pending',
                'payment_method': 'online'
            }
        )

        # Create Razorpay order
        try:
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            amount_paise = int(total_amount * 100)  # Convert to paise
            
            razorpay_order = client.order.create({
                'amount': amount_paise,
                'currency': 'INR',
                'payment_capture': 1
            })
            
        except Exception as razorpay_error:
            messages.error(request, f"Error creating payment order: {str(razorpay_error)}")
            return redirect('payment_failed')
        
        context = {
            'booking': booking,  # Keep for backward compatibility
            'all_bookings': all_bookings,  # All bookings for cart checkout
            'is_cart_checkout': is_cart_checkout,
            'payment': payment,
            'user': request.user,
            'razorpay_key': settings.RAZORPAY_KEY_ID,
            'order_id': razorpay_order['id'],
            'amount': amount_paise,
            'total_amount': total_amount
        }
        
        return render(request, 'payment_confirmation.html', context)
        
    except Booking.DoesNotExist:
        messages.error(request, "Booking not found.")
        return redirect('index')
    except Exception as e:
        messages.error(request, f"An error occurred: {str(e)}")
        return redirect('payment_failed')

@login_required
def add_address(request):
    """View to add a new address"""
    if request.method == 'POST':
        try:
            # Extract address data from form
            address_line1 = request.POST.get('address_line1')
            address_line2 = request.POST.get('address_line2', '')
            city = request.POST.get('city')
            state = request.POST.get('state')
            postal_code = request.POST.get('postal_code')
            country = request.POST.get('country')
            is_default = request.POST.get('is_default') == 'on'
            
            # Validate required fields
            if not all([address_line1, city, state, postal_code, country]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('add_address')
            
            # If this is set as default, unset any existing default address
            if is_default:
                Address.objects.filter(user=request.user, is_default=True).update(is_default=False)
            
            # Create new address
            address = Address.objects.create(
                user=request.user,
                address_line1=address_line1,
                address_line2=address_line2,
                city=city,
                state=state,
                postal_code=postal_code,
                country=country,
                is_default=is_default
            )
            
            messages.success(request, 'Address added successfully!')
            
            # If coming from booking page, redirect back
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('profile')
            
        except Exception as e:
            messages.error(request, f'Error adding address: {str(e)}')
            return redirect('add_address')
    
    return render(request, 'add_address.html')

@login_required
def edit_address(request, address_id):
    """View to edit an existing address"""
    try:
        address = Address.objects.get(id=address_id, user=request.user)
    except Address.DoesNotExist:
        messages.error(request, 'Address not found.')
        return redirect('profile')
    
    if request.method == 'POST':
        try:
            # Extract address data from form
            address.address_line1 = request.POST.get('address_line1')
            address.address_line2 = request.POST.get('address_line2', '')
            address.city = request.POST.get('city')
            address.state = request.POST.get('state')
            address.postal_code = request.POST.get('postal_code')
            address.country = request.POST.get('country')
            is_default = request.POST.get('is_default') == 'on'
            
            # Validate required fields
            if not all([address.address_line1, address.city, address.state, address.postal_code, address.country]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('edit_address', address_id=address_id)
            
            # If this is set as default, unset any existing default address
            if is_default:
                Address.objects.filter(user=request.user, is_default=True).exclude(id=address_id).update(is_default=False)
            address.is_default = is_default
            
            address.save()
            messages.success(request, 'Address updated successfully!')
            
            # If coming from booking page, redirect back
            next_url = request.GET.get('next')
            if next_url:
                return redirect(next_url)
            return redirect('profile')
            
        except Exception as e:
            messages.error(request, f'Error updating address: {str(e)}')
            return redirect('edit_address', address_id=address_id)
    
    return render(request, 'edit_address.html', {'address': address})

@login_required
def delete_address(request, address_id):
    """View to delete an address"""
    try:
        address = Address.objects.get(id=address_id, user=request.user)
        address.delete()
        messages.success(request, 'Address deleted successfully!')
    except Address.DoesNotExist:
        messages.error(request, 'Address not found.')
    except Exception as e:
        messages.error(request, f'Error deleting address: {str(e)}')
    
    return redirect('profile')

@login_required
def add_to_cart(request, service_id):
    """Add a service to the customer's cart and optionally proceed to booking"""
    try:
        service = Service.objects.get(id=service_id, is_active=True)
    except Service.DoesNotExist:
        messages.error(request, 'Service not found or not available.')
        return redirect('index')

    if request.method == 'POST':
        try:
            # Get or create cart for the user
            cart, created = Cart.objects.get_or_create(customer=request.user)
            
            # Extract form data
            professional_id = request.POST.get('professional')
            booking_date = request.POST.get('booking_date')
            booking_time = request.POST.get('booking_time')
            address = request.POST.get('address')
            notes = request.POST.get('notes', '')

            # Validate required fields
            if not all([professional_id, booking_date, booking_time, address]):
                messages.error(request, 'Please fill in all required fields.')
                return redirect('add_to_cart', service_id=service_id)

            try:
                professional = Professional.objects.get(id=professional_id)
            except Professional.DoesNotExist:
                messages.error(request, 'Selected professional not found.')
                return redirect('add_to_cart', service_id=service_id)

            # Create cart item
            cart_item = CartItem.objects.create(
                cart=cart,
                service=service,
                professional=professional,
                booking_date=booking_date,
                booking_time=booking_time,
                address=address,
                notes=notes
            )

            messages.success(request, f'{service.name} added to cart successfully!')
            
            # Check if this is a "Book Now" request
            if request.GET.get('book_now') == 'true':
                # Clear any existing cart items except the one we just added
                CartItem.objects.filter(cart=cart).exclude(id=cart_item.id).delete()
                # Redirect to checkout
                return redirect('checkout_cart')
            
            return redirect('view_cart')

        except Exception as e:
            messages.error(request, f'Error adding to cart: {str(e)}')
            return redirect('add_to_cart', service_id=service_id)

    # GET request - show booking form
    professionals = Professional.objects.filter(
        services=service,
        is_available=True,
        is_verified=True
    ).annotate(avg_rating=Avg('average_rating')).select_related('user')

    context = {
        'service': service,
        'professionals': professionals,
        'is_book_now': request.GET.get('book_now') == 'true'
    }
    
    return render(request, 'add_to_cart.html', context)

@login_required
def view_cart(request):
    """View cart contents"""
    try:
        cart = Cart.objects.get(customer=request.user)
        cart_items = cart.items.all().select_related('service', 'professional')
    except Cart.DoesNotExist:
        cart = None
        cart_items = []

    context = {
        'cart': cart,
        'cart_items': cart_items,
    }
    return render(request, 'view_cart.html', context)

@login_required
def remove_from_cart(request, item_id):
    """Remove an item from the cart"""
    try:
        cart_item = CartItem.objects.get(id=item_id, cart__customer=request.user)
        service_name = cart_item.service.name
        cart_item.delete()
        messages.success(request, f'{service_name} removed from cart.')
    except CartItem.DoesNotExist:
        messages.error(request, 'Item not found in cart.')
    return redirect('view_cart')

@login_required
def checkout_cart(request):
    """Process cart checkout and create bookings"""
    try:
        cart = Cart.objects.get(customer=request.user)
        cart_items = cart.items.all().select_related('service', 'professional')
        
        if not cart_items.exists():
            messages.error(request, 'Your cart is empty.')
            return redirect('view_cart')

        # Create bookings for each cart item
        bookings = []
        for item in cart_items:
            booking = Booking.objects.create(
                customer=request.user,
                professional=item.professional,
                service=item.service,
                booking_date=item.booking_date,
                booking_time=item.booking_time,
                address=item.address,
                notes=item.notes,
                total_price=item.total_price,
                status='pending'
            )
            bookings.append(booking)

        # Create payment records for each booking
        for booking in bookings:
            Payment.objects.create(
                booking=booking,
                amount=booking.total_price,  # Use the booking's actual price, not divided amount
                payment_status='Pending',
                payment_method='online'
            )

        # Store all booking IDs in session for payment confirmation
        request.session['cart_checkout_bookings'] = [booking.id for booking in bookings]
        request.session['cart_checkout_total'] = float(cart.total_price)

        # Clear the cart
        cart.delete()

        # Redirect to payment confirmation
        return redirect('payment_confirmation', booking_id=bookings[0].id)

    except Cart.DoesNotExist:
        messages.error(request, 'Cart not found.')
        return redirect('view_cart')
    except Exception as e:
        messages.error(request, f'Error during checkout: {str(e)}')
        return redirect('view_cart')

@login_required
def professional_booking_details(request, booking_id):
    """View to show booking details for professionals"""
    try:
        # Get the professional associated with the current user
        professional = Professional.objects.get(user=request.user)
        
        # Get the booking and verify it belongs to this professional
        booking = get_object_or_404(Booking, id=booking_id, professional=professional)
        
        # Get payment information
        try:
            payment = Payment.objects.get(booking=booking)
        except Payment.DoesNotExist:
            payment = None
            
        # Get status history
        status_history = StatusHistory.objects.filter(booking=booking).order_by('-changed_at')
        
        context = {
            'booking': booking,
            'payment': payment,
            'status_history': status_history,
            'professional': professional,
            'debug_info': {
                'booking_id': booking.id,
                'service_name': booking.service.name,
                'customer_name': f"{booking.customer.first_name} {booking.customer.last_name}",
                'booking_date': booking.booking_date,
                'booking_time': booking.booking_time,
                'status': booking.status,
                'total_price': booking.total_price
            }
        }
        
        return render(request, 'professional_booking_details.html', context)
        
    except Professional.DoesNotExist:
        messages.error(request, 'Professional profile not found.')
        return redirect('professional_profile')
    except Exception as e:
        messages.error(request, f'Error loading booking details: {str(e)}')
        return redirect('professional_orders')

@login_required
def cancel_booking(request, booking_id):
    """View to handle booking cancellation by customer"""
    if not request.user.is_customer:
        messages.error(request, 'Access denied. This page is for customers only.')
        return redirect('index')
        
    try:
        booking = Booking.objects.get(id=booking_id, customer=request.user)
        
        # Only allow cancellation of pending bookings
        if booking.status != 'pending':
            messages.error(request, 'Only pending bookings can be cancelled.')
            return redirect('customer_bookings')
            
        if request.method == 'POST':
            cancel_reason = request.POST.get('cancel_reason', '')
            
            # Update booking status
            booking.update_status('cancelled', user=request.user)
            
            # Add cancellation reason to notes if provided
            if cancel_reason:
                booking.notes = f"Cancellation reason: {cancel_reason}"
                booking.save()
            
            # Send cancellation email to professional
            subject = f'Booking #{booking.id} Cancelled by Customer - Urban Company'
            booking_url = request.build_absolute_uri(
                reverse('professional_booking_details', args=[booking.id])
            )
            html_message = render_to_string('email/booking_cancelled.html', {
                'booking': booking,
                'booking_url': booking_url,
                'notes': cancel_reason
            })
            plain_message = strip_tags(html_message)
            
            send_mail(
                subject=subject,
                message=plain_message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.professional.user.email],
                html_message=html_message,
                fail_silently=False,
            )
            
            messages.success(request, 'Booking has been cancelled successfully.')
            return redirect('customer_bookings')
            
    except Booking.DoesNotExist:
        messages.error(request, 'Booking not found.')
        return redirect('customer_bookings')
    except Exception as e:
        messages.error(request, f'Error cancelling booking: {str(e)}')
        return redirect('customer_bookings')

@login_required
def test_cart_checkout(request):
    """Test function to verify cart checkout process"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('index')
    
    try:
        # Get the user's cart
        cart = Cart.objects.get(customer=request.user)
        cart_items = cart.items.all().select_related('service', 'professional')
        
        print(f"\n=== Cart Checkout Test ===")
        print(f"Cart items: {cart_items.count()}")
        print(f"Total cart price: {cart.total_price}")
        
        for item in cart_items:
            print(f"Item: {item.service.name} - Price: {item.total_price} - Professional: {item.professional.get_full_name()}")
        
        # Create bookings for each cart item
        bookings = []
        for item in cart_items:
            booking = Booking.objects.create(
                customer=request.user,
                professional=item.professional,
                service=item.service,
                booking_date=item.booking_date,
                booking_time=item.booking_time,
                address=item.address,
                notes=item.notes,
                total_price=item.total_price,
                status='pending'
            )
            bookings.append(booking)
            print(f"Created booking #{booking.id} for {booking.service.name}")

        # Create payment records for each booking
        for booking in bookings:
            payment = Payment.objects.create(
                booking=booking,
                amount=booking.total_price,
                payment_status='Pending',
                payment_method='online'
            )
            print(f"Created payment for booking #{booking.id} - Amount: {payment.amount}")

        # Store all booking IDs in session
        request.session['cart_checkout_bookings'] = [booking.id for booking in bookings]
        request.session['cart_checkout_total'] = float(cart.total_price)
        
        print(f"Stored {len(bookings)} booking IDs in session")
        print(f"Session data: {request.session.get('cart_checkout_bookings')}")
        
        # Clear the cart
        cart.delete()
        
        messages.success(request, f'Test completed! Created {len(bookings)} bookings with payment records.')
        return redirect('payment_confirmation', booking_id=bookings[0].id)
        
    except Cart.DoesNotExist:
        messages.error(request, 'Cart not found.')
        return redirect('index')
    except Exception as e:
        messages.error(request, f'Error in test: {str(e)}')
        return redirect('index')

@login_required
def fix_missing_payments(request):
    """Fix missing payment records for existing bookings"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('index')
    
    try:
        # Find bookings without payment records
        bookings_without_payments = Booking.objects.filter(
            customer=request.user,
            payment__isnull=True
        )
        
        print(f"\n=== Fix Missing Payments ===")
        print(f"Found {bookings_without_payments.count()} bookings without payment records")
        
        fixed_count = 0
        for booking in bookings_without_payments:
            # Create payment record
            payment = Payment.objects.create(
                booking=booking,
                amount=booking.total_price,
                payment_status='Pending',
                payment_method='online'
            )
            print(f"Created payment for booking #{booking.id} - Amount: {payment.amount}")
            fixed_count += 1
        
        messages.success(request, f'Fixed {fixed_count} missing payment records.')
        return redirect('customer_bookings')
        
    except Exception as e:
        messages.error(request, f'Error fixing payments: {str(e)}')
        return redirect('index')

def calendar_test(request):
    """Test view for calendar functionality"""
    return render(request, 'calendar_test.html')

