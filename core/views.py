
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import get_user_model, authenticate, login
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.contrib.auth.hashers import check_password

User = get_user_model()


# LOGIN PAGE
def login_page(request):

    if request.method == 'POST':

        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        remember_me = request.POST.get('remember_me')

        if not email or not password:
            messages.error(
                request,
                'Please enter your email and password.'
            )
            return redirect('login')

        user = authenticate(
            request,
            email=email,
            password=password
        )

        if user is not None:

            login(request, user)

            if remember_me:
                request.session.set_expiry(1209600)
            else:
                request.session.set_expiry(0)

            messages.success(
                request,
                'Login successful! Welcome back.'
            )

            # Temporary: remain on login page until dashboard is created
            return redirect('login')

        messages.error(
            request,
            'Invalid email or password.'
        )

        return redirect('login')

    return render(request, 'core/login.html')


# SIGNUP PAGE
def signup_page(request):

    if request.method == 'POST':

        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        security_question = request.POST.get('security_question', '')
        security_answer = request.POST.get('security_answer', '').strip()
        terms = request.POST.get('terms')

        # Check required fields
        if not all([
            full_name,
            email,
            phone,
            password,
            confirm_password,
            security_question,
            security_answer
        ]):
            messages.error(
                request,
                'Please complete all required fields.'
            )
            return redirect('signup')

        # Check terms and conditions
        if not terms:
            messages.error(
                request,
                'Please accept the terms and conditions.'
            )
            return redirect('signup')

        # Check password confirmation
        if password != confirm_password:
            messages.error(
                request,
                'Your passwords do not match.'
            )
            return redirect('signup')

        # Check existing email
        if User.objects.filter(email__iexact=email).exists():
            messages.error(
                request,
                'An account with this email already exists.'
            )
            return redirect('signup')

        # Check existing phone number
        if User.objects.filter(phone=phone).exists():
            messages.error(
                request,
                'An account with this phone number already exists.'
            )
            return redirect('signup')

        # Validate security question
        allowed_questions = [
            'mothers_maiden',
            'first_pet',
            'birth_city'
        ]

        if security_question not in allowed_questions:
            messages.error(
                request,
                'Please select a valid security question.'
            )
            return redirect('signup')

        # Validate full name
        name_parts = full_name.split(maxsplit=1)

        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ''

        # Validate password
        try:
            validate_password(password)
        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)

            return redirect('signup')

        # Create user
        user = User(
            username=email,
            email=email,
            phone=phone,
            first_name=first_name,
            last_name=last_name,
            security_question=security_question,
            security_answer_hash=make_password(security_answer)
        )

        user.set_password(password)
        user.save()

        messages.success(
            request,
            'Your account has been created successfully. Please log in.'
        )

        return redirect('login')

    return render(request, 'core/signup.html')


# FORGOT PASSWORD - VERIFY ACCOUNT

def forgot_verify_page(request):

    if request.method == 'POST':

        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        security_answer = request.POST.get('security_answer', '').strip()

        try:
            user = User.objects.get(
                email__iexact=email,
                phone=phone
            )
        except User.DoesNotExist:
            user = None

        if (
                user is None
                or not user.security_answer_hash
                or not check_password(
            security_answer,
            user.security_answer_hash
        )
        ):
            messages.error(
                request,
                'The details you entered could not be verified.'
            )
            return redirect('forgot_verify')

        request.session['password_reset_user_id'] = user.id

        return redirect('forgot_reset')

    return render(request, 'core/forgot_verify.html')

# FORGOT PASSWORD - RESET PASSWORD

def forgot_reset_page(request):

    user_id = request.session.get('password_reset_user_id')

    if not user_id:
        messages.error(
            request,
            'Please verify your account before resetting your password.'
        )
        return redirect('forgot_verify')

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        request.session.pop('password_reset_user_id', None)
        messages.error(
            request,
            'Your verification session has expired. Please try again.'
        )
        return redirect('forgot_verify')

    if request.method == 'POST':

        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not new_password or not confirm_password:
            messages.error(
                request,
                'Please complete both password fields.'
            )
            return redirect('forgot_reset')

        if new_password != confirm_password:
            messages.error(
                request,
                'Your passwords do not match.'
            )
            return redirect('forgot_reset')

        try:
            validate_password(new_password, user)
        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)

            return redirect('forgot_reset')

        user.set_password(new_password)
        user.save()

        request.session.pop('password_reset_user_id', None)

        messages.success(
            request,
            'Your password has been updated successfully. Please log in.'
        )

        return redirect('login')

    return render(
        request,
        'core/forgot_reset.html',
        {'email': user.email}
    )
