from decimal import Decimal, InvalidOperation
from django.shortcuts import render, get_object_or_404
from django.db.models import Avg, Count, Q, Min, Max
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from django.core.validators import validate_email

from .models import (
    Vehicle,
    VehicleBrand,
    VehicleCategory,
    Testimonial,
    ContactQuery,
    Subscriber,
    Showcase,
    ContactInfo,
)


def get_image_urls(images):
    """
    Converts the vehicle's JSON images column into
    a list of image URLs.

    Supports a list of URL strings or image dictionaries.
    """

    if not images:
        return []

    if isinstance(images, dict):
        images = images.get(
            'images',
            images.get('gallery', [images])
        )

    if isinstance(images, str):
        images = [images]

    if not isinstance(images, list):
        return []

    image_urls = []

    for image in images:

        if isinstance(image, str) and image.strip():
            image_urls.append(image)

        elif isinstance(image, dict):

            image_url = (
                    image.get('url')
                    or image.get('image_url')
                    or image.get('image')
                    or image.get('src')
            )

            if isinstance(image_url, str) and image_url.strip():
                image_urls.append(image_url)

    return image_urls


def get_feature_list(features):
    """
    Normalises the JSON features column for display.
    """

    if not features:
        return []

    if isinstance(features, str):
        return [features]

    if isinstance(features, dict):
        return [
            str(value)
            for value in features.values()
            if value
        ]

    if isinstance(features, list):
        result = []

        for feature in features:

            if isinstance(feature, str):
                result.append(feature)

            elif isinstance(feature, dict):
                name = (
                        feature.get('name')
                        or feature.get('title')
                        or feature.get('label')
                )

                if name:
                    result.append(str(name))

        return result

    return []


def home(request):

    featured = list(
        Vehicle.objects.filter(
            is_active=True,
            is_published=True,
            is_featured=True,
            category__is_active=True,
        )
        .select_related('brand', 'category')[:3]
    )

    for car in featured:
        car.display_image = (
                get_image_urls(car.images) or [None]
        )[0]

    featured_category_ids = {
        car.category_id for car in featured
    }

    featured_categories = VehicleCategory.objects.filter(
        id__in=featured_category_ids,
        is_active=True
    ).order_by('name')

    car_categories = VehicleCategory.objects.filter(
        is_active=True
    ).order_by('name')

    return render(request, 'core/home.html', {
        'featured_cars': featured,
        'featured_categories': featured_categories,
        'car_categories': car_categories,
    })


def car_list(request):

    # Only active and published vehicles with active
    # categories should appear in the public catalogue.
    all_cars = Vehicle.objects.filter(
        is_active=True,
        is_published=True,
        category__is_active=True,
    ).select_related('brand', 'category')

    cars = all_cars

    # SEARCH
    search_query = request.GET.get('q', '').strip()

    if search_query:
        cars = cars.filter(
            Q(model_name__icontains=search_query)
            | Q(brand__name__icontains=search_query)
            | Q(registration_number__icontains=search_query)
        )

    # CATEGORY FILTER
    # Category IDs are used by both the homepage search
    # and the category checkboxes on the cars page.
    selected_categories = request.GET.getlist('category')

    selected_categories = [
        value for value in selected_categories
        if value.isdigit()
    ]

    if selected_categories:
        cars = cars.filter(
            category_id__in=selected_categories
        )

    # BRAND FILTER
    selected_brands = request.GET.getlist('brand')

    selected_brands = [
        value for value in selected_brands
        if value.isdigit()
    ]

    if selected_brands:
        cars = cars.filter(
            brand_id__in=selected_brands
        )

    # FUEL FILTER
    selected_fuels = request.GET.getlist('fuel')

    if selected_fuels:
        cars = cars.filter(
            fuel_type__in=selected_fuels
        )

    # PRICE RANGE
    price_data = all_cars.aggregate(
        minimum=Min('daily_rate'),
        maximum=Max('daily_rate')
    )

    price_floor = int(price_data['minimum'] or 0)
    price_ceiling = int(price_data['maximum'] or 500000)

    if price_ceiling <= price_floor:
        price_ceiling = price_floor + 1000

    min_price_value = request.GET.get('min_price', '')
    max_price_value = request.GET.get('max_price', '')

    min_price = None
    max_price = None

    try:
        if min_price_value:
            min_price = Decimal(min_price_value)

            if min_price >= 0:
                cars = cars.filter(daily_rate__gte=min_price)
            else:
                min_price = None

    except (InvalidOperation, ValueError):
        min_price = None

    try:
        if max_price_value:
            max_price = Decimal(max_price_value)

            if max_price >= 0:
                cars = cars.filter(daily_rate__lte=max_price)
            else:
                max_price = None

    except (InvalidOperation, ValueError):
        max_price = None

    slider_min = (
        int(min_price) if min_price is not None else price_floor
    )

    slider_max = (
        int(max_price) if max_price is not None else price_ceiling
    )

    # SORTING
    sort = request.GET.get('sort', 'price-low')

    if sort == 'price-high':
        cars = cars.order_by('-daily_rate')

    elif sort == 'name':
        cars = cars.order_by('brand__name', 'model_name')

    else:
        sort = 'price-low'
        cars = cars.order_by('daily_rate')

    # LOAD VEHICLES AND PREPARE THEIR IMAGES
    cars = list(cars)

    for car in cars:
        car.display_image = (
                get_image_urls(car.images) or [None]
        )[0]

    # ACTIVE BRANDS AND CATEGORIES
    brands = VehicleBrand.objects.filter(
        is_active=True
    ).order_by('name')

    categories = VehicleCategory.objects.filter(
        is_active=True
    ).order_by('name')

    # AVAILABLE FUEL TYPES
    fuel_types = (
        all_cars
        .values_list('fuel_type', flat=True)
        .distinct()
        .order_by('fuel_type')
    )

    context = {
        'cars': cars,
        'brands': brands,
        'categories': categories,
        'fuel_types': fuel_types,

        'search_query': search_query,
        'selected_categories': selected_categories,
        'selected_brands': selected_brands,
        'selected_fuels': selected_fuels,

        'price_floor': price_floor,
        'price_ceiling': price_ceiling,
        'slider_min': slider_min,
        'slider_max': slider_max,

        'sort': sort,
        'total_cars': len(cars),
    }

    return render(
        request,
        'core/cars.html',
        context
    )


def car_detail(request, car_id):

    car = get_object_or_404(
        Vehicle.objects.select_related('brand', 'category'),
        id=car_id,
        is_active=True,
        is_published=True,
        category__is_active=True,
    )

    gallery_images = get_image_urls(car.images)

    features = get_feature_list(car.features)

    context = {
        'car': car,
        'gallery_images': gallery_images,
        'car_features': features,
    }

    return render(
        request,
        'core/car_detail.html',
        context
    )


def contact(request):
    contact_info = ContactInfo.objects.order_by(
        "-updated_at", "-pk"
    ).first()

    return render(request, 'core/contact.html', {
        'contact_info': contact_info,
    })


@require_POST
def contact_submit(request):

    name = request.POST.get('full_name', '').strip()
    email = request.POST.get('email', '').strip()
    phone = request.POST.get('phone', '').strip()
    subject = request.POST.get('subject', '').strip()
    message = request.POST.get('message', '').strip()

    # Check required fields
    if not name or not email or not message:
        return JsonResponse({
            'ok': False,
            'error': 'Please fill in all required fields.'
        }, status=400)

    # Validate name
    if len(name) < 2 or len(name) > 150:
        return JsonResponse({
            'ok': False,
            'error': 'Your name must be between 2 and 150 characters.'
        }, status=400)

    # Validate email length
    if len(email) > 254:
        return JsonResponse({
            'ok': False,
            'error': 'Email address cannot exceed 254 characters.'
        }, status=400)

    # Validate phone
    if len(phone) > 20:
        return JsonResponse({
            'ok': False,
            'error': 'Phone number cannot exceed 20 characters.'
        }, status=400)

    # Validate subject
    if len(subject) > 255:
        return JsonResponse({
            'ok': False,
            'error': 'Subject cannot exceed 255 characters.'
        }, status=400)

    # Validate email format
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({
            'ok': False,
            'error': 'Please enter a valid email address.'
        }, status=400)

    # Validate message
    if len(message) < 10:
        return JsonResponse({
            'ok': False,
            'error': 'Your message must be at least 10 characters long.'
        }, status=400)

    # Save enquiry
    ContactQuery.objects.create(
        user=request.user if request.user.is_authenticated else None,
        name=name,
        email=email,
        phone=phone,
        subject=subject,
        initial_message=message,
        status='new',
    )

    return JsonResponse({'ok': True})

def about(request):
    page = Showcase.objects.filter(
        content_type=Showcase.ContentType.ABOUT,
        is_published=True
    ).order_by("display_order", "pk").first()

    return render(request, 'core/about.html', {
        'page': page,
    })


def terms(request):
    page = Showcase.objects.filter(
        content_type=Showcase.ContentType.TERMS,
        is_published=True
    ).order_by("display_order", "pk").first()

    return render(request, 'core/terms.html', {
        'page': page,
    })


def privacy(request):
    page = Showcase.objects.filter(
        content_type=Showcase.ContentType.PRIVACY,
        is_published=True
    ).order_by("display_order", "pk").first()

    return render(request, 'core/showcase_page.html', {
        'page': page,
        'fallback_title': 'Privacy Policy',
    })


def faqs(request):
    page = Showcase.objects.filter(
        content_type=Showcase.ContentType.FAQ,
        is_published=True
    ).order_by("display_order", "pk").first()

    return render(request, 'core/showcase_page.html', {
        'page': page,
        'fallback_title': 'Frequently Asked Questions',
    })



# TODO: confirm with whoever owns testimonials which value means "approved".
TESTIMONIAL_VISIBLE_STATUS = 'active'


def testimonials(request):

    approved = Testimonial.objects.filter(
        status=TESTIMONIAL_VISIBLE_STATUS
    )

    # Only retrieve columns that exist in the live users table.
    # Avoids requesting the missing username column.
    reviews = list(approved.values(
        'id',
        'rating',
        'comment',
        'created_at',
        'user__first_name',
        'user__last_name',
    ))

    for review in reviews:
        review['author_name'] = (
                                    f"{review['user__first_name'] or ''} "
                                    f"{review['user__last_name'] or ''}"
                                ).strip() or 'Customer'

    stats = approved.aggregate(
        average=Avg('rating'),
        total=Count('id')
    )

    total = stats['total'] or 0

    breakdown = []

    for star in (5, 4, 3, 2, 1):
        count = sum(
            1 for review in reviews
            if review['rating'] == star
        )

        breakdown.append({
            'star': star,
            'count': count,
            'percent': round(count / total * 100, 2) if total else 0,
        })

    return render(request, 'core/testimonials.html', {
        'reviews': reviews,
        'total_reviews': total,
        'average_rating': round(stats['average'], 1) if total else None,
        'breakdown': breakdown,
    })


@require_POST
def subscribe(request):

    email = request.POST.get('email', '').strip()

    if len(email) > 254:
        return JsonResponse({
            'ok': False,
            'error': 'Email address cannot exceed 254 characters.'
        }, status=400)

    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({
            'ok': False,
            'error': 'Please enter a valid email address.'
        }, status=400)

    subscriber, created = Subscriber.objects.get_or_create(
        email=email,
        defaults={'is_active': True}
    )

    if not created and not subscriber.is_active:
        subscriber.is_active = True
        subscriber.save(update_fields=['is_active'])

    return JsonResponse({
        'ok': True,
        'already_subscribed': not created
    })


def custom_404(request, exception):
    return render(request, 'core/404.html', status=404)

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

            return redirect('home')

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
        user = User.objects.create_user(
            email=email,
            password=password,
            phone=phone,
            first_name=first_name,
            last_name=last_name,
            security_question=security_question,
            security_answer_hash=make_password(security_answer)
        )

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
