from decimal import Decimal, InvalidOperation
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Avg, Count, Q, Min, Max
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth import get_user_model, authenticate, login
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.decorators import login_required
from datetime import datetime, time
from django.core.cache import cache
from hashlib import sha256

from .models import (
    Vehicle,
    VehicleBrand,
    VehicleCategory,
    Testimonial,
    ContactQuery,
    QueryMessage,
    Subscriber,
    Booking,
    Showcase,
    ContactInfo,
    Notification,
)

User = get_user_model()


def get_image_urls(images):
    """
    Converts the vehicle's JSON images column into
    a list of image URLs.
    """
    if not images:
        return []

    if isinstance(images, dict):
        images = images.get('images', images.get('gallery', [images]))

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
        return [str(value) for value in features.values() if value]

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

    def load_homepage_data():

        # 1. Featured vehicles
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
            car.display_image = (get_image_urls(car.images) or [None])[0]

        featured_category_ids = {
            car.category_id for car in featured
        }

        featured_categories = list(
            VehicleCategory.objects.filter(
                id__in=featured_category_ids,
                is_active=True
            ).order_by('name')
        )

        car_categories = list(
            VehicleCategory.objects.filter(
                is_active=True
            ).order_by('name')
        )

        # 2. Approved testimonials
        approved = Testimonial.objects.filter(
            status=TESTIMONIAL_VISIBLE_STATUS
        )

        home_testimonials = list(
            approved.select_related('user')[:3]
        )

        for review in home_testimonials:
            review.author_name = (
                                     f"{review.user.first_name or ''} "
                                     f"{review.user.last_name or ''}"
                                 ).strip() or 'Customer'

        # 3. Review statistics
        stats = approved.aggregate(
            average=Avg('rating'),
            total=Count('id')
        )

        return {
            'featured_cars': featured,
            'featured_categories': featured_categories,
            'car_categories': car_categories,
            'home_testimonials': home_testimonials,
            'stats': stats,
        }

    # Retrieve cached public homepage data.
    homepage_data = cache.get_or_set(
        'homepage_public_data_v1',
        load_homepage_data,
        timeout=300
    )

    stats = homepage_data['stats']
    review_total = stats['total'] or 0

    # Keep customer-specific information outside the cache.
    pending_booking = None

    if request.user.is_authenticated and not (
            request.user.is_staff or request.user.is_superuser
    ):
        pending_booking = Booking.objects.filter(
            user=request.user,
            booking_status=Booking.BookingStatus.PENDING
        ).order_by('-created_at').first()

    return render(request, 'core/home.html', {
        'featured_cars': homepage_data['featured_cars'],
        'featured_categories': homepage_data['featured_categories'],
        'car_categories': homepage_data['car_categories'],
        'home_testimonials': homepage_data['home_testimonials'],
        'review_total': review_total,
        'review_average': (
            round(stats['average'], 1) if review_total else None
        ),
        'pending_booking': pending_booking,
    })



def car_list(request):

    # Build a unique cache key for the current filters and sorting.
    catalogue_version = cache.get('vehicle_catalog_version', 0)

    query_string = request.GET.urlencode()
    query_hash = sha256(query_string.encode()).hexdigest()

    cache_key = (
        f'vehicle_listing_v{catalogue_version}_{query_hash}'
    )

    def load_vehicle_listing():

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
        selected_categories = request.GET.getlist('category')
        selected_categories = [
            value for value in selected_categories if value.isdigit()
        ]

        if selected_categories:
            cars = cars.filter(category_id__in=selected_categories)

        # BRAND FILTER
        selected_brands = request.GET.getlist('brand')
        selected_brands = [
            value for value in selected_brands if value.isdigit()
        ]

        if selected_brands:
            cars = cars.filter(brand_id__in=selected_brands)

        # FUEL FILTER
        selected_fuels = request.GET.getlist('fuel')

        if selected_fuels:
            cars = cars.filter(fuel_type__in=selected_fuels)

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
        brands = list(
            VehicleBrand.objects.filter(
                is_active=True
            ).order_by('name')
        )

        categories = list(
            VehicleCategory.objects.filter(
                is_active=True
            ).order_by('name')
        )

        # AVAILABLE FUEL TYPES
        fuel_types = list(
            all_cars
            .values_list('fuel_type', flat=True)
            .distinct()
            .order_by('fuel_type')
        )

        return {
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

    # Reuse the cached listing for identical filters.
    context = cache.get_or_set(
        cache_key,
        load_vehicle_listing,
        timeout=300
    )

    return render(request, 'core/cars.html', context)



@login_required
@require_POST
def create_booking(request, car_id):

    car = get_object_or_404(
        Vehicle.objects.select_related("brand", "category"),
        id=car_id,
        is_active=True,
        is_published=True,
        category__is_active=True,
    )

    # Confirm that the vehicle can be booked.
    if car.availability_status != Vehicle.AvailabilityStatus.AVAILABLE:
        messages.error(request, "This vehicle is currently unavailable.")
        return redirect("car_detail", car_id=car.id)

    # Get the office address configured by the administrator.
    office = ContactInfo.objects.order_by(
        "-updated_at", "-pk"
    ).first()

    if not office or not office.address.strip():
        messages.error(
            request,
            "The office address has not been configured. Please contact FAST CARS."
        )
        return redirect("car_detail", car_id=car.id)

    office_location = ", ".join(
        part.strip()
        for part in [
            office.address,
            office.city,
            office.state,
            office.country,
        ]
        if part and part.strip()
    )

    # Read and validate submitted dates.
    try:
        pickup_date = datetime.strptime(
            request.POST.get("pickup_date", ""), "%Y-%m-%d"
        ).date()

        return_date = datetime.strptime(
            request.POST.get("return_date", ""), "%Y-%m-%d"
        ).date()

    except (ValueError, TypeError):
        messages.error(request, "Please provide valid pickup and return dates.")
        return redirect("car_detail", car_id=car.id)

    if pickup_date < timezone.localdate():
        messages.error(request, "Pickup date cannot be in the past.")
        return redirect("car_detail", car_id=car.id)

    if return_date <= pickup_date:
        messages.error(
            request,
            "Return date must be after the pickup date."
        )
        return redirect("car_detail", car_id=car.id)

    # Use 9:00 AM as the standard office collection and return time.
    pickup_datetime = timezone.make_aware(
        datetime.combine(pickup_date, time(9, 0))
    )

    dropoff_datetime = timezone.make_aware(
        datetime.combine(return_date, time(9, 0))
    )

    chauffeur_required = request.POST.get("include_chauffeur") == "on"

    special_requests = request.POST.get("message", "").strip()

    # Build the booking using server-side vehicle prices.
    booking = Booking(
        user=request.user,
        vehicle=car,
        pickup_location=office_location,
        dropoff_location=office_location,
        pickup_datetime=pickup_datetime,
        dropoff_datetime=dropoff_datetime,
        daily_rate=car.daily_rate,
        chauffeur_required=chauffeur_required,
        chauffeur_daily_rate=(
            car.chauffeur_daily_rate if chauffeur_required else Decimal("0.00")
        ),
        rental_days=0,
        subtotal=Decimal("0.00"),
        vat_rate=Decimal("7.50"),
        vat_amount=Decimal("0.00"),
        total_amount=Decimal("0.00"),
        booking_status=Booking.BookingStatus.PENDING,
        payment_method=Booking.PaymentMethod.PAY_AT_PICKUP,
        payment_status=Booking.PaymentStatus.PENDING,
        special_requests=special_requests,
    )

    try:
        booking.calculate_booking_total()
        booking.full_clean()
        booking.save()

    except ValidationError as error:
        messages.error(
            request,
            "We could not process your booking: " + "; ".join(error.messages)
        )
        return redirect("car_detail", car_id=car.id)

    messages.success(
        request,
        "Your booking request has been submitted successfully."
    )

    return redirect("booking_confirmation", booking_id=booking.id)



def car_detail(request, car_id):

    detail_version = cache.get('vehicle_detail_version', 0)

    cache_key = f'vehicle_detail_v{detail_version}_{car_id}'

    def load_vehicle_detail():

        return get_object_or_404(
            Vehicle.objects.select_related('brand', 'category'),
            id=car_id,
            is_active=True,
            is_published=True,
            category__is_active=True,
        )

    car = cache.get_or_set(
        cache_key,
        load_vehicle_detail,
        timeout=300
    )

    gallery_images = get_image_urls(car.images)
    features = get_feature_list(car.features)

    context = {
        'car': car,
        'gallery_images': gallery_images,
        'car_features': features,
    }

    return render(request, 'core/car_detail.html', context)




def contact(request):
    contact_info = cache.get_or_set(
        'contact_info_public_v1',
        lambda: ContactInfo.objects.order_by(
            "-updated_at", "-pk"
        ).first(),
        timeout=300
    )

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

    if not name or not email or not message:
        return JsonResponse({'ok': False, 'error': 'Please fill in all required fields.'}, status=400)

    if len(name) < 2 or len(name) > 150:
        return JsonResponse({'ok': False, 'error': 'Your name must be between 2 and 150 characters.'}, status=400)

    if len(email) > 254:
        return JsonResponse({'ok': False, 'error': 'Email address cannot exceed 254 characters.'}, status=400)

    if len(phone) > 20:
        return JsonResponse({'ok': False, 'error': 'Phone number cannot exceed 20 characters.'}, status=400)

    if len(subject) > 255:
        return JsonResponse({'ok': False, 'error': 'Subject cannot exceed 255 characters.'}, status=400)

    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({'ok': False, 'error': 'Please enter a valid email address.'}, status=400)

    if len(message) < 10:
        return JsonResponse({'ok': False, 'error': 'Your message must be at least 10 characters long.'}, status=400)

    query = ContactQuery.objects.create(
        user=request.user if request.user.is_authenticated else None,
        name=name,
        email=email,
        phone=phone,
        subject=subject or 'General enquiry',
        initial_message=message,
        status=ContactQuery.QueryStatus.OPEN,
    )

    _remember_query(request, query)

    return JsonResponse({
        'ok': True,
        'query_id': query.id,
        'thread': _serialize_thread(query),
    })


# ------------------------------------------------------------------
# CONTACT CHAT (customer side)
# ------------------------------------------------------------------

SESSION_QUERY_KEY = 'contact_query_ids'


def _remember_query(request, query):
    ids = list(request.session.get(SESSION_QUERY_KEY, []))
    if query.id not in ids:
        ids.append(query.id)
    request.session[SESSION_QUERY_KEY] = ids


def _visitor_queries(request):
    condition = Q(id__in=request.session.get(SESSION_QUERY_KEY, []))
    if request.user.is_authenticated:
        condition |= Q(user=request.user)
    return ContactQuery.objects.filter(condition)


def _serialize_message(query, *, pk, sender_type, text, created_at):
    return {
        'id': pk,
        'sender_type': sender_type,
        'sender_name': ('FAST CARS Support' if sender_type == 'admin' else 'You'),
        'message': text,
        'created_at': timezone.localtime(created_at).strftime('%d %b %Y, %I:%M %p'),
    }


def _serialize_thread(query, after_id=0):
    items = []
    if after_id < 1:
        items.append(_serialize_message(
            query, pk=0, sender_type='customer',
            text=query.initial_message, created_at=query.created_at,
        ))

    for msg in query.messages.filter(id__gt=after_id).order_by('id'):
        items.append(_serialize_message(
            query, pk=msg.id, sender_type=msg.sender_type,
            text=msg.message, created_at=msg.created_at,
        ))

    return {
        'id': query.id,
        'subject': query.subject,
        'status': query.status,
        'status_label': query.get_status_display(),
        'messages': items,
    }


def contact_conversations(request):
    conversations = [
        {
            'id': q.id,
            'subject': q.subject,
            'status': q.status,
            'status_label': q.get_status_display(),
            'created_at': timezone.localtime(q.created_at).strftime('%d %b %Y'),
        }
        for q in _visitor_queries(request).order_by('-created_at')
    ]
    return JsonResponse({'ok': True, 'conversations': conversations})


def contact_thread(request, query_id):
    query = get_object_or_404(_visitor_queries(request), pk=query_id)
    try:
        after_id = int(request.GET.get('after', 0))
    except ValueError:
        after_id = 0
    return JsonResponse({'ok': True, 'thread': _serialize_thread(query, after_id)})


@require_POST
def contact_reply(request, query_id):
    query = get_object_or_404(_visitor_queries(request), pk=query_id)
    text = request.POST.get('message', '').strip()

    if not text:
        return JsonResponse({'ok': False, 'error': 'Please type a message.'}, status=400)

    if len(text) > 2000:
        return JsonResponse({'ok': False, 'error': 'Messages cannot exceed 2000 characters.'}, status=400)

    if query.status == ContactQuery.QueryStatus.CLOSED:
        return JsonResponse({'ok': False, 'error': 'This enquiry has been closed. Please start a new enquiry.'}, status=400)

    message = QueryMessage.objects.create(
        contact_query=query,
        sender=request.user if request.user.is_authenticated else None,
        sender_type=QueryMessage.SenderType.CUSTOMER,
        message=text,
    )

    query.status = ContactQuery.QueryStatus.OPEN
    query.save(update_fields=['status', 'updated_at'])

    return JsonResponse({
        'ok': True,
        'message': _serialize_message(
            query, pk=message.id, sender_type='customer',
            text=message.message, created_at=message.created_at,
        ),
    })


def about(request):
    page = cache.get_or_set(
        'showcase_about_v1',
        lambda: Showcase.objects.filter(
            content_type=Showcase.ContentType.ABOUT,
            is_published=True
        ).order_by("display_order", "pk").first(),
        timeout=300
    )

    return render(request, 'core/about.html', {
        'page': page,
    })


def terms(request):
    page = cache.get_or_set(
        'showcase_terms_v1',
        lambda: Showcase.objects.filter(
            content_type=Showcase.ContentType.TERMS,
            is_published=True
        ).order_by("display_order", "pk").first(),
        timeout=300
    )

    return render(request, 'core/terms.html', {
        'page': page,
    })


def privacy(request):
    page = cache.get_or_set(
        'showcase_privacy_v1',
        lambda: Showcase.objects.filter(
            content_type=Showcase.ContentType.PRIVACY,
            is_published=True
        ).order_by("display_order", "pk").first(),
        timeout=300
    )

    return render(request, 'core/showcase_page.html', {
        'page': page,
        'fallback_title': 'Privacy Policy',
    })


def faqs(request):
    page = cache.get_or_set(
        'showcase_faq_v1',
        lambda: Showcase.objects.filter(
            content_type=Showcase.ContentType.FAQ,
            is_published=True
        ).order_by("display_order", "pk").first(),
        timeout=300
    )

    return render(request, 'core/showcase_page.html', {
        'page': page,
        'fallback_title': 'Frequently Asked Questions',
    })




TESTIMONIAL_VISIBLE_STATUS = 'active'



def testimonials(request):

    def load_testimonials_data():

        approved = Testimonial.objects.filter(
            status=TESTIMONIAL_VISIBLE_STATUS
        )

        reviews = list(approved.values(
            'id', 'rating', 'comment', 'created_at',
            'user__first_name', 'user__last_name',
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

        return {
            'reviews': reviews,
            'total_reviews': total,
            'average_rating': (
                round(stats['average'], 1) if total else None
            ),
            'breakdown': breakdown,
        }

    context = cache.get_or_set(
        'testimonials_page_public_v1',
        load_testimonials_data,
        timeout=300
    )

    return render(request, 'core/testimonials.html', context)



@require_POST
def subscribe(request):
    email = request.POST.get('email', '').strip()

    if len(email) > 254:
        return JsonResponse({'ok': False, 'error': 'Email address cannot exceed 254 characters.'}, status=400)

    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({'ok': False, 'error': 'Please enter a valid email address.'}, status=400)

    subscriber, created = Subscriber.objects.get_or_create(
        email=email,
        defaults={'is_active': True}
    )

    if not created and not subscriber.is_active:
        subscriber.is_active = True
        subscriber.unsubscribed_at = None
        subscriber.save(update_fields=['is_active', 'unsubscribed_at'])

    return JsonResponse({'ok': True, 'already_subscribed': not created})


def custom_404(request, exception):
    return render(request, 'core/404.html', status=404)


# ------------------------------------------------------------------
# AUTHENTICATION
# ------------------------------------------------------------------

def login_page(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        remember_me = request.POST.get('remember_me')

        if not email or not password:
            messages.error(request, 'Please enter your email and password.')
            return redirect('login')

        user = authenticate(request, email=email, password=password)

        if user is not None:
            login(request, user)
            if remember_me:
                request.session.set_expiry(1209600)
            else:
                request.session.set_expiry(0)

            messages.success(request, 'Login successful! Welcome back.')
            return redirect('home')

        messages.error(request, 'Invalid email or password.')
        return redirect('login')

    return render(request, 'core/login.html')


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

        if not all([full_name, email, phone, password, confirm_password, security_question, security_answer]):
            messages.error(request, 'Please complete all required fields.')
            return redirect('signup')

        if not terms:
            messages.error(request, 'Please accept the terms and conditions.')
            return redirect('signup')

        if password != confirm_password:
            messages.error(request, 'Your passwords do not match.')
            return redirect('signup')

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'An account with this email already exists.')
            return redirect('signup')

        if User.objects.filter(phone=phone).exists():
            messages.error(request, 'An account with this phone number already exists.')
            return redirect('signup')

        allowed_questions = ['mothers_maiden', 'first_pet', 'birth_city']
        if security_question not in allowed_questions:
            messages.error(request, 'Please select a valid security question.')
            return redirect('signup')

        name_parts = full_name.split(maxsplit=1)
        first_name = name_parts[0]
        last_name = name_parts[1] if len(name_parts) > 1 else ''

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
        user.save()

        messages.success(request, 'Your account has been created successfully. Please log in.')
        return redirect('login')

    return render(request, 'core/signup.html')


def forgot_verify_page(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        security_answer = request.POST.get('security_answer', '').strip()

        try:
            user = User.objects.get(email__iexact=email, phone=phone)
        except User.DoesNotExist:
            user = None

        if (user is None or not user.security_answer_hash
                or not check_password(security_answer, user.security_answer_hash)):
            messages.error(request, 'The details you entered could not be verified.')
            return redirect('forgot_verify')

        request.session['password_reset_user_id'] = user.id
        return redirect('forgot_reset')

    return render(request, 'core/forgot_verify.html')


def forgot_reset_page(request):
    user_id = request.session.get('password_reset_user_id')

    if not user_id:
        messages.error(request, 'Please verify your account before resetting your password.')
        return redirect('forgot_verify')

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        request.session.pop('password_reset_user_id', None)
        messages.error(request, 'Your verification session has expired. Please try again.')
        return redirect('forgot_verify')

    if request.method == 'POST':
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not new_password or not confirm_password:
            messages.error(request, 'Please complete both password fields.')
            return redirect('forgot_reset')

        if new_password != confirm_password:
            messages.error(request, 'Your passwords do not match.')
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
        messages.success(request, 'Your password has been updated successfully. Please log in.')
        return redirect('login')

    return render(request, 'core/forgot_reset.html', {'email': user.email})


# ------------------------------------------------------------------
# BOOKINGS (User Side)
# ------------------------------------------------------------------

@login_required
def booking_confirmation(request, booking_id):
    """
    Displays the confirmation page for a specific booking.
    """
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        user=request.user
    )

    car_image = (get_image_urls(booking.vehicle.images) or [None])[0]

    context = {
        'booking': booking,
        'car_image': car_image,
    }

    return render(request, 'core/booking_confirmation.html', context)


@login_required
def my_bookings(request):
    """
    Displays the logged-in user's bookings with filters and search.
    """
    bookings = Booking.objects.filter(user=request.user).select_related('vehicle', 'vehicle__brand')

    # Handle Status Filter (?status=pending)
    status_filter = request.GET.get('status', 'all')
    if status_filter != 'all':
        bookings = bookings.filter(booking_status=status_filter)

    # Handle Search (?q=FC-123)
    search_query = request.GET.get('q', '').strip()
    if search_query:
        clean_query = search_query.replace('FC-', '').replace('fc-', '')

        if clean_query.isdigit():
            bookings = bookings.filter(id=clean_query)
        else:
            bookings = bookings.filter(
                Q(vehicle__model__icontains=search_query) |
                Q(vehicle__registration_number__icontains=search_query)
            )

    # Order by newest first
    bookings = bookings.order_by('-created_at')

    context = {
        'bookings': bookings,
    }

    return render(request, 'core/my_bookings.html', context)\

@login_required
def notifications(request):
    """
    Displays notifications belonging to the logged-in customer.
    """
    user_notifications = Notification.objects.filter(
        user=request.user
    ).order_by('-created_at')

    unread_count = user_notifications.filter(is_read=False).count()

    context = {
        'notifications': user_notifications,
        'unread_count': unread_count,
    }

    return render(request, 'core/notifications.html', context)

@login_required
def open_notification(request, notification_id):
    """
    Marks a customer's notification as read and redirects
    them to its destination.
    """
    notification = get_object_or_404(
        Notification,
        pk=notification_id,
        user=request.user
    )

    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])

    if notification.target_url:
        return redirect(notification.target_url)

    return redirect("notifications")

@login_required
def booking_details_api(request, booking_id):
    """
    Returns booking details as JSON for the slide-out drawer.
    """
    booking = get_object_or_404(
        Booking,
        id=booking_id,
        user=request.user
    )

    # Get the first car image
    car_image = (get_image_urls(booking.vehicle.images) or [None])[0]

    # Format the dates nicely
    pickup_date = timezone.localtime(booking.pickup_datetime).strftime('%d %b %Y · %I:%M%p')
    dropoff_date = timezone.localtime(booking.dropoff_datetime).strftime('%d %b %Y · %I:%M%p')
    created_date = timezone.localtime(booking.created_at).strftime('%d %b %Y, %I:%M%p')

    # Determine the timeline status
    status = booking.booking_status
    is_confirmed = status == 'confirmed'
    is_cancelled = status == 'cancelled'

    return JsonResponse({
        'ok': True,
        'booking': {
            'id': booking.id,
            'car_name': f"{booking.vehicle.brand.name} {booking.vehicle.model}",
            'car_plate': booking.vehicle.registration_number,
            'car_image': car_image or '',
            'pickup': pickup_date,
            'return': dropoff_date,
            'location': booking.pickup_location,
            'total': f"₦{booking.total_amount:,.0f}",
            'payment_method': booking.get_payment_method_display() or 'Pay at pickup',
            'status': booking.get_booking_status_display(),
            'status_raw': status,
            'created_at': created_date,
            'is_confirmed': is_confirmed,
            'is_cancelled': is_cancelled,
        }
    })
@login_required
def profile(request):
    """
    Displays and updates the user's profile.
    """
    user = request.user

    if request.method == 'POST':
        # Get data from the form
        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        date_of_birth = request.POST.get('date_of_birth')
        address = request.POST.get('address', '').strip()
        city = request.POST.get('city', '').strip()
        drivers_licence = request.POST.get('drivers_licence', '').strip()

        # Update user fields
        if full_name:
            name_parts = full_name.split(maxsplit=1)
            user.first_name = name_parts[0]
            user.last_name = name_parts[1] if len(name_parts) > 1 else ''

        user.phone = phone if phone else None
        user.address = address
        user.city = city
        user.drivers_licence = drivers_licence

        # Handle date of birth (if provided)
        if date_of_birth:
            user.date_of_birth = date_of_birth
        else:
            user.date_of_birth = None

        user.save()

        messages.success(request, 'Profile updated')
        return redirect('profile')

    # Fetch stats for the left card
    bookings_count = Booking.objects.filter(user=user).count()
    reviews_count = Testimonial.objects.filter(user=user).count()

    # Calculate total days rented
    bookings = Booking.objects.filter(user=user)
    days_rented = sum(b.rental_days for b in bookings)

    context = {
        'bookings_count': bookings_count,
        'reviews_count': reviews_count,
        'days_rented': days_rented,
    }

    return render(request, 'core/profile.html', context)
@login_required
def change_password(request):
    """
    Allows the logged-in user to change their password.
    """
    if request.method == 'POST':
        current_password = request.POST.get('current_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        # 1. Check all fields are filled
        if not current_password or not new_password or not confirm_password:
            messages.error(request, 'Please fill in all fields.')
            return redirect('change_password')

        # 2. Check the current password is correct
        if not request.user.check_password(current_password):
            messages.error(request, 'Your current password is incorrect.')
            return redirect('change_password')

        # 3. Check new passwords match
        if new_password != confirm_password:
            messages.error(request, 'Your new passwords do not match.')
            return redirect('change_password')

        # 4. Validate the new password (Django's built-in rules)
        try:
            validate_password(new_password, request.user)
        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)
            return redirect('change_password')

        # 5. Save the new password
        request.user.set_password(new_password)
        request.user.save()

        from django.contrib.auth import update_session_auth_hash
        update_session_auth_hash(request, request.user)

        messages.success(request, 'Password updated')
        return redirect('change_password')

    return render(request, 'core/change_password.html')

@login_required
def my_reviews(request):
    """
    Displays the logged-in user's submitted reviews.
    """
    # Fetch reviews for the current user, newest first
    reviews = Testimonial.objects.filter(
        user=request.user
    ).order_by('-created_at')

    context = {
        'reviews': reviews,
    }

    return render(request, 'core/my_reviews.html', context)
