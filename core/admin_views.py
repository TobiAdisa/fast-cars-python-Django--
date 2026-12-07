from datetime import date, datetime, timedelta
import csv
import cloudinary.uploader
import cloudinary.exceptions
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.contrib import messages
from .forms import VehicleBrandForm, VehicleForm
from .models import VehicleBrand
from django.contrib import admin
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db import models
from django.db.models import Q
from django.views.decorators.http import require_POST
from django.http import HttpResponse
from django.contrib.auth.forms import PasswordChangeForm
from django.urls import reverse_lazy
from django.contrib.auth import update_session_auth_hash
from django.core.cache import cache

from core.models import (
    Users,
    Vehicle,
    VehicleCategory,
    VehicleBrand,
    Booking,
    Subscriber,
    ContactQuery,
    Testimonial,
    BookingNote,
    BookingEvent,
    QueryMessage,
    Showcase,
    ContactInfo,
    Notification,
)


def dashboard(request):
    today = timezone.localdate()

    def load_dashboard_metrics():

        # Dashboard summary figures
        stats = {
            "total_users": Users.objects.count(),
            "total_vehicles": Vehicle.objects.count(),
            "total_bookings": Booking.objects.count(),
            "total_subscribers": Subscriber.objects.count(),
            "total_queries": ContactQuery.objects.count(),
            "total_testimonials": Testimonial.objects.count(),
        }

        # Items requiring admin attention
        attention = {
            "pending_bookings": Booking.objects.filter(
                booking_status=Booking.BookingStatus.PENDING
            ).count(),

            "new_queries": ContactQuery.objects.filter(
                status="open"
            ).count(),

            "pending_testimonials": Testimonial.objects.filter(
                status="pending"
            ).count(),
        }

        # Fleet grouped by vehicle category
        fleet_categories = []

        for category in VehicleCategory.objects.filter(is_active=True):
            count = Vehicle.objects.filter(
                category=category,
                is_active=True
            ).count()

            fleet_categories.append({
                "name": category.name,
                "count": count,
            })

        max_category_count = max(
            (item["count"] for item in fleet_categories),
            default=0
        )

        for item in fleet_categories:
            item["percentage"] = (
                round(item["count"] / max_category_count * 100)
                if max_category_count else 0
            )

        # Bookings for the last six calendar months
        current_month = today.replace(day=1)
        months = []

        for offset in range(5, -1, -1):
            year = current_month.year
            month = current_month.month - offset

            while month <= 0:
                month += 12
                year -= 1

            months.append(date(year, month, 1))

        first_month = months[0]

        monthly_data = (
            Booking.objects
            .filter(created_at__date__gte=first_month)
            .annotate(month=TruncMonth("created_at"))
            .values("month")
            .annotate(total=Count("id"))
            .order_by("month")
        )

        monthly_lookup = {
            item["month"].date(): item["total"]
            for item in monthly_data
        }

        monthly_bookings = [
            {
                "label": month.strftime("%b"),
                "total": monthly_lookup.get(month, 0),
            }
            for month in months
        ]

        highest_month = max(
            (item["total"] for item in monthly_bookings),
            default=0
        )

        for item in monthly_bookings:
            item["height"] = (
                round(item["total"] / highest_month * 100)
                if highest_month else 0
            )

        return {
            "stats": stats,
            "attention": attention,
            "fleet_categories": fleet_categories,
            "monthly_bookings": monthly_bookings,
        }

    # Cache dashboard metrics for 60 seconds.
    # Model signals clear this cache when relevant records change.
    dashboard_metrics = cache.get_or_set(
        "admin_dashboard_metrics_v1",
        load_dashboard_metrics,
        timeout=60
    )

    # Keep recent bookings live (not cached).
    recent_bookings = (
        Booking.objects
        .select_related("user", "vehicle")
        .order_by("-created_at")[:5]
    )

    context = {
        **admin.site.each_context(request),
        "title": "Dashboard",
        "today": today,
        **dashboard_metrics,
        "recent_bookings": recent_bookings,
    }

    return render(request, "admin/dashboard.html", context)

def testimonials(request):
    testimonials_list = (
        Testimonial.objects
        .select_related("user")
        .order_by("-created_at")
    )

    status_counts = {
        "all": Testimonial.objects.count(),
        "pending": Testimonial.objects.filter(
            status=Testimonial.ApprovalStatus.PENDING
        ).count(),
        "active": Testimonial.objects.filter(
            status=Testimonial.ApprovalStatus.ACTIVE
        ).count(),
        "inactive": Testimonial.objects.filter(
            status=Testimonial.ApprovalStatus.INACTIVE
        ).count(),
    }

    selected_status = request.GET.get("status", "all")

    if selected_status != "all":
        testimonials_list = testimonials_list.filter(
            status=selected_status
        )

    search_query = request.GET.get("search", "").strip()

    if search_query:
        testimonials_list = testimonials_list.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(comment__icontains=search_query)
        )

    paginator = Paginator(testimonials_list, 6)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        **admin.site.each_context(request),
        "title": "Testimonials",
        "testimonials": page_obj,
        "page_obj": page_obj,
        "status_counts": status_counts,
        "selected_status": selected_status,
        "search_query": search_query,
    }

    return render(request, "admin/testimonials.html", context)


@staff_member_required
def contact_queries(request):
    queries = (
        ContactQuery.objects
        .select_related("user")
        .prefetch_related("messages")
        .order_by("-updated_at")
    )

    selected_status = request.GET.get("status", "all")

    if selected_status != "all":
        queries = queries.filter(status=selected_status)

    search_query = request.GET.get("search", "").strip()

    if search_query:
        queries = queries.filter(
            Q(name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(subject__icontains=search_query) |
            Q(initial_message__icontains=search_query)
        )

    status_counts = {
        "all": ContactQuery.objects.count(),
        "open": ContactQuery.objects.filter(
            status=ContactQuery.QueryStatus.OPEN
        ).count(),
        "in_progress": ContactQuery.objects.filter(
            status=ContactQuery.QueryStatus.IN_PROGRESS
        ).count(),
        "resolved": ContactQuery.objects.filter(
            status=ContactQuery.QueryStatus.RESOLVED
        ).count(),
        "closed": ContactQuery.objects.filter(
            status=ContactQuery.QueryStatus.CLOSED
        ).count(),
    }

    paginator = Paginator(queries, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    selected_query = None
    selected_query_id = request.GET.get("query_id")

    if selected_query_id:
        selected_query = get_object_or_404(
            ContactQuery.objects
            .select_related("user")
            .prefetch_related("messages__sender"),
            pk=selected_query_id
        )

    context = {
        **admin.site.each_context(request),
        "title": "Contact Queries",
        "queries": page_obj,
        "page_obj": page_obj,
        "status_counts": status_counts,
        "selected_status": selected_status,
        "search_query": search_query,
        "selected_query": selected_query,
    }

    return render(request, "admin/contact_queries.html", context)


@staff_member_required
@require_POST
def send_query_message(request, query_id):
    contact_query = get_object_or_404(
        ContactQuery,
        pk=query_id
    )

    message_text = request.POST.get("message", "").strip()

    if not message_text:
        messages.error(request, "Message cannot be empty.")
        return redirect("admin-contact-queries")

    QueryMessage.objects.create(
        contact_query=contact_query,
        sender=None,
        sender_type=QueryMessage.SenderType.ADMIN,
        message=message_text
    )

    if contact_query.user:
        Notification.objects.create(
            user=contact_query.user,
            title="New Reply to Your Enquiry",
            message=(
                f"Our support team has replied to your enquiry: "
                f"{contact_query.subject}"
            ),
            notification_type=Notification.NotificationType.MESSAGE,
            related_query=contact_query,
            target_url=f"/contact/chat/{contact_query.pk}/"
        )

    if contact_query.status == ContactQuery.QueryStatus.OPEN:
        contact_query.status = ContactQuery.QueryStatus.IN_PROGRESS
        contact_query.save(update_fields=["status", "updated_at"])

    messages.success(request, "Your reply has been sent.")

    return redirect(
        f"/admin/contact-queries/?status=all&query_id={contact_query.pk}"
    )


@staff_member_required
@require_POST
def update_query_status(request, query_id):
    contact_query = get_object_or_404(
        ContactQuery,
        pk=query_id
    )

    new_status = request.POST.get("status", "").strip()

    valid_statuses = [
        choice[0] for choice in ContactQuery.QueryStatus.choices
    ]

    if new_status not in valid_statuses:
        messages.error(request, "Invalid enquiry status.")
        return redirect(
            f"/admin/contact-queries/?query_id={contact_query.pk}"
        )

    contact_query.status = new_status
    contact_query.save(update_fields=["status", "updated_at"])

    messages.success(
        request,
        f"Enquiry status updated to {contact_query.get_status_display()}."
    )

    return redirect(
        f"/admin/contact-queries/?status=all&query_id={contact_query.pk}"
    )


@staff_member_required
@require_POST
def delete_contact_query(request, query_id):
    contact_query = get_object_or_404(
        ContactQuery,
        pk=query_id
    )

    contact_query.delete()

    messages.success(
        request,
        "Enquiry and its conversation history deleted successfully."
    )

    return redirect("admin-contact-queries")


@staff_member_required
def registered_users(request):

    users = (
        Users.objects
        .annotate(
            booking_count=Count("bookings")
        )
        .order_by("-date_joined")
    )

    # SEARCH
    search_query = request.GET.get("search", "").strip()

    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    # REGISTRATION DATE FILTER
    date_filter = request.GET.get("date_filter", "last_30_days")

    today = timezone.localdate()

    if date_filter == "today":
        users = users.filter(date_joined__date=today)

    elif date_filter == "last_7_days":
        users = users.filter(
            date_joined__date__gte=today - timedelta(days=6)
        )

    elif date_filter == "last_30_days":
        users = users.filter(
            date_joined__date__gte=today - timedelta(days=29)
        )

    elif date_filter == "this_year":
        users = users.filter(date_joined__year=today.year)

    # TOTAL REGISTERED USERS
    total_users = Users.objects.count()

    # PAGINATION
    paginator = Paginator(users, 8)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        **admin.site.each_context(request),
        "title": "Registered Users",
        "users": page_obj,
        "page_obj": page_obj,
        "total_users": total_users,
        "search_query": search_query,
        "date_filter": date_filter,
    }

    return render(
        request,
        "admin/registered_users.html",
        context
    )


@staff_member_required
def export_registered_users(request):

    users = (
        Users.objects
        .annotate(booking_count=Count("bookings"))
        .order_by("-date_joined")
    )

    # APPLY THE SAME SEARCH FILTER
    search_query = request.GET.get("search", "").strip()

    if search_query:
        users = users.filter(
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    # APPLY THE SAME JOINED-DATE FILTER
    date_filter = request.GET.get("date_filter", "last_30_days")
    today = timezone.localdate()

    if date_filter == "today":
        users = users.filter(date_joined__date=today)

    elif date_filter == "last_7_days":
        users = users.filter(
            date_joined__date__gte=today - timedelta(days=6)
        )

    elif date_filter == "last_30_days":
        users = users.filter(
            date_joined__date__gte=today - timedelta(days=29)
        )

    elif date_filter == "this_year":
        users = users.filter(date_joined__year=today.year)

    # CREATE CSV RESPONSE
    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    response["Content-Disposition"] = (
        'attachment; filename="fast_cars_registered_users.csv"'
    )

    # UTF-8 BOM helps Excel display characters correctly
    response.write("\ufeff")

    writer = csv.writer(response)

    # CSV HEADERS
    writer.writerow([
        "Customer Name",
        "Email Address",
        "Number of Bookings",
        "Registration Date",
        "Account Status",
    ])

    # CSV DATA
    for user in users:

        writer.writerow([
            user.get_full_name().strip() or user.email,
            user.email,
            user.booking_count,
            timezone.localtime(user.date_joined).strftime("%d %b %Y"),
            "Active" if user.is_active else "Inactive",
            ])

    return response


@staff_member_required
@require_POST
def toggle_testimonial_visibility(request, testimonial_id):
    testimonial = get_object_or_404(Testimonial, pk=testimonial_id)

    if testimonial.status == Testimonial.ApprovalStatus.ACTIVE:
        testimonial.status = Testimonial.ApprovalStatus.INACTIVE
    else:
        testimonial.status = Testimonial.ApprovalStatus.ACTIVE

    testimonial.save(update_fields=["status", "updated_at"])

    messages.success(
        request,
        "Testimonial visibility updated successfully."
    )

    return redirect("admin-testimonials")


@staff_member_required
@require_POST
def delete_testimonial(request, testimonial_id):
    testimonial = get_object_or_404(
        Testimonial,
        pk=testimonial_id
    )

    testimonial.delete()

    messages.success(
        request,
        "Testimonial deleted successfully."
    )

    return redirect("admin-testimonials")


def vehicle_brands(request):
    # Create a new brand
    if request.method == "POST" and request.POST.get("action") == "create":
        form = VehicleBrandForm(request.POST)

        is_valid = form.is_valid()
        print("FORM ERRORS:", form.errors.as_json())

        if is_valid:
            form.save()
            messages.success(request, "Vehicle brand created successfully.")
            return redirect("admin-brands")

        messages.error(request, "Please correct the errors in the form.")

    # Edit an existing brand
    elif request.method == "POST" and request.POST.get("action") == "edit":
        brand_id = request.POST.get("brand_id")
        brand = get_object_or_404(VehicleBrand, pk=brand_id)
        form = VehicleBrandForm(request.POST, instance=brand)

        if form.is_valid():
            form.save()
            messages.success(request, "Vehicle brand updated successfully.")
            return redirect("admin-brands")

        messages.error(request, "Please correct the errors in the form.")

    # Delete a brand
    elif request.method == "POST" and request.POST.get("action") == "delete":
        brand_id = request.POST.get("brand_id")
        brand = get_object_or_404(VehicleBrand, pk=brand_id)

        if brand.vehicles.exists():
            messages.error(
                request,
                f"{brand.name} has {brand.vehicles.count()} vehicle(s). "
                "Move or delete the vehicle(s) first."
            )
        else:
            brand.delete()
            messages.success(request, "Vehicle brand deleted successfully.")

        return redirect("admin-brands")

    else:
        form = VehicleBrandForm()

    # Retrieve brands and count their vehicles
    brands = VehicleBrand.objects.annotate(
        vehicle_count=Count("vehicles")
    ).order_by("name")

    # Pagination: 7 brands per page
    paginator = Paginator(brands, 7)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        **admin.site.each_context(request),
        "title": "Vehicle Brands",
        "form": form,
        "brands": page_obj,
        "page_obj": page_obj,
        "total_brands": brands.count(),
    }

    return render(request, "admin/vehicle_brands.html", context)

def vehicles(request):
    vehicle_list = Vehicle.objects.select_related(
        "brand",
        "category"
    ).all()

    # Search
    search_query = request.GET.get("q", "").strip()

    if search_query:
        vehicle_list = vehicle_list.filter(
            models.Q(model__icontains=search_query) |
            models.Q(brand__name__icontains=search_query) |
            models.Q(registration_number__icontains=search_query)
        )


    # Brand filter
    brand_id = request.GET.get("brand", "")

    if brand_id:
        vehicle_list = vehicle_list.filter(brand_id=brand_id)

    # Category filter
    category_id = request.GET.get("category", "")

    if category_id:
       vehicle_list = vehicle_list.filter(category_id=category_id)

    # Availability filter
    availability = request.GET.get("status", "")

    if availability:
        vehicle_list = vehicle_list.filter(
        availability_status=availability
        )

    # Publication status filter
    publication_status = request.GET.get("publication_status", "")

    if publication_status == "published":
        vehicle_list = vehicle_list.filter(is_published=True)

    elif publication_status == "draft":
        vehicle_list = vehicle_list.filter(is_published=False)

    if category_id:
        vehicle_list = vehicle_list.filter(category_id=category_id)

    # Availability filter
    availability = request.GET.get("status", "")

    if availability:
        vehicle_list = vehicle_list.filter(
            availability_status=availability
        )

    # Pagination
    paginator = Paginator(vehicle_list, 7)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        **admin.site.each_context(request),
        "title": "Vehicles",
        "vehicles": page_obj,
        "page_obj": page_obj,
        "search_query": search_query,
        "selected_category": category_id,
        "selected_status": availability,
        "categories": VehicleCategory.objects.filter(is_active=True),
        "total_vehicles": vehicle_list.count(),
        "brands": VehicleBrand.objects.all(),
        "selected_brand": brand_id,
        "selected_publication_status": publication_status,
    }

    return render(request, "admin/vehicles.html", context)




def post_vehicle(request):
    if request.method == "POST":
        form = VehicleForm(request.POST, request.FILES)

        print("UPLOADED FILES:", request.FILES.getlist("image_files"))

        is_valid = form.is_valid()
        print("VEHICLE FROM ERRORS:", form.errors.as_json())

        if is_valid:
            vehicle = form.save(commit=False)

            # Upload vehicle photos to Cloudinary
            # Remove selected existing images
            images_to_remove = request.POST.getlist("remove_images")

            uploaded_image_urls = [
                image for image in (vehicle.images or [])
                if image not in images_to_remove
            ]

            try:
                for image in form.cleaned_data.get("image_files", []):
                    result = cloudinary.uploader.upload(
                        image,
                        folder="fast-cars/vehicles",
                        resource_type="image",
                    )

                    uploaded_image_urls.append(result["secure_url"])

            except Exception as error:
                import traceback
                print("CLOUDINARY UPLOAD ERROR:", repr(error))
                traceback.print_exc()
                print("FORM ERRORS:", form.errors.as_json())
                messages.error(
                    request,
                    "Image upload failed. Please check your connection and try again."
                )

                return render(
                    request,
                    "admin/post_vehicle.html",
                    {
                        **admin.site.each_context(request),
                        "title": "Post a Vehicle",
                        "form": form,
                    }
                )

            # Move the selected cover photo to the first position
            if uploaded_image_urls:
                try:
                    cover_index = int(request.POST.get("cover_photo", 0))
                except (ValueError, TypeError):
                    cover_index = 0

                if 0 <= cover_index < len(uploaded_image_urls):
                    cover_url = uploaded_image_urls.pop(cover_index)
                    uploaded_image_urls.insert(0, cover_url)

            # Store Cloudinary URLs in the Vehicle JSONField
            vehicle.images = uploaded_image_urls

            action = request.POST.get("action", "publish")

            if action == "draft":
                vehicle.is_published = False
                success_message = f"{vehicle} was saved as a draft."
            else:
                vehicle.is_published = True
                success_message = f"{vehicle} was successfully published."

            vehicle.save()

            messages.success(request, success_message)
            return redirect("admin-vehicles")

        messages.error(
            request,
            "Please correct the errors in the form."
        )

    else:
        form = VehicleForm()

    context = {
        **admin.site.each_context(request),
        "title": "Post a Vehicle",
        "form": form,
    }

    return render(request, "admin/post_vehicle.html", context)

def view_vehicle(request, vehicle_id):
    vehicle = get_object_or_404(
        Vehicle.objects.select_related("brand", "category"),
        pk=vehicle_id
    )

    context = {
        **admin.site.each_context(request),
        "title": "Vehicle Details",
        "vehicle": vehicle,
    }

    return render(
        request,
        "admin/vehicle_details.html",
        context
    )

def edit_vehicle(request, vehicle_id):
    vehicle = get_object_or_404(
        Vehicle.objects.select_related("brand", "category"),
        pk=vehicle_id
    )

    if request.method == "POST":
        form = VehicleForm(
            request.POST,
            request.FILES,
            instance=vehicle
        )

        if form.is_valid():
            vehicle = form.save(commit=False)

            # Preserve existing Cloudinary images
            # Get existing images selected for removal
            images_to_remove = request.POST.getlist("remove_images")

            print("IMAGES SELECTED FOR REMOVAL:", images_to_remove)
            print("IMAGES BEFORE REMOVAL:", vehicle.images)

            # Keep images that were not selected for removal
            uploaded_image_urls = [
                image for image in (vehicle.images or [])
                if image not in images_to_remove
            ]

            print("IMAGES AFTER REMOVAL:", uploaded_image_urls)

            try:
                for image in form.cleaned_data.get("image_files", []):
                    result = cloudinary.uploader.upload(
                        image,
                        folder="fast-cars/vehicles",
                        resource_type="image",
                    )

                    uploaded_image_urls.append(result["secure_url"])

            except Exception as error:
                print("CLOUDINARY EDIT ERROR:", repr(error))
                messages.error(
                    request,
                    "Image upload failed. Your vehicle was not updated."
                )

                return redirect(
                    "admin-edit-vehicle",
                    vehicle_id=vehicle.id
                )

            vehicle.images = uploaded_image_urls
            vehicle.save()

            messages.success(
                request,
                f"{vehicle} was updated successfully."
            )

            return redirect(
                "admin-view-vehicle",
                vehicle_id=vehicle.id
            )

        messages.error(
            request,
            "Please correct the errors in the form."
        )

    else:
        form = VehicleForm(instance=vehicle)

    context = {
        **admin.site.each_context(request),
        "title": "Edit Vehicle",
        "form": form,
        "vehicle": vehicle,
    }

    return render(
        request,
        "admin/post_vehicle.html",
        context
    )

def delete_vehicle(request, vehicle_id):
    if request.method == "POST":
        vehicle = get_object_or_404(Vehicle, pk=vehicle_id)

        vehicle_name = str(vehicle)

        vehicle.delete()

        messages.success(
            request,
            f"{vehicle_name} was deleted successfully."
        )

    return redirect("admin-vehicles")

def toggle_vehicle_publication(request, vehicle_id):
    if request.method == "POST":
        vehicle = get_object_or_404(Vehicle, pk=vehicle_id)

        vehicle.is_published = not vehicle.is_published
        vehicle.save(update_fields=["is_published"])

        if vehicle.is_published:
            messages.success(
                request,
                f"{vehicle} was published successfully."
            )
        else:
            messages.success(
                request,
                f"{vehicle} was unpublished successfully."
            )

    return redirect("admin-vehicles")

# Bookings management
def bookings(request):
    bookings_list = (
        Booking.objects
        .select_related("user", "vehicle", "vehicle__brand")
        .order_by("-created_at")
    )

    # Booking status counts
    status_counts = {
        "all": Booking.objects.count(),
        "pending": Booking.objects.filter(
            booking_status=Booking.BookingStatus.PENDING
        ).count(),
        "confirmed": Booking.objects.filter(
            booking_status=Booking.BookingStatus.CONFIRMED
        ).count(),
        "cancelled": Booking.objects.filter(
            booking_status=Booking.BookingStatus.CANCELLED
        ).count(),
        "completed": Booking.objects.filter(
            booking_status=Booking.BookingStatus.COMPLETED
        ).count(),
    }

    # Status filter
    selected_status = request.GET.get("status", "all")

    if selected_status != "all":
        bookings_list = bookings_list.filter(
            booking_status=selected_status
        )

    # Search
    search_query = request.GET.get("search", "").strip()

    if search_query:
        bookings_list = bookings_list.filter(
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(vehicle__brand__name__icontains=search_query) |
            Q(vehicle__model__icontains=search_query)
        )

    # Date range
    start_date = request.GET.get("start_date", "")
    end_date = request.GET.get("end_date", "")

    if start_date:
        bookings_list = bookings_list.filter(
            created_at__date__gte=start_date
        )

    if end_date:
        bookings_list = bookings_list.filter(
            created_at__date__lte=end_date
        )

    # Selected booking for the details drawer
    selected_booking = None
    booking_id = request.GET.get("booking_id")

    if booking_id:
        selected_booking = get_object_or_404(
            Booking.objects
            .select_related("user", "vehicle", "vehicle__brand")
            .prefetch_related("admin_notes", "events__performed_by"),
            pk=booking_id
        )

    # Pagination
    paginator = Paginator(bookings_list, 8)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        **admin.site.each_context(request),
        "title": "Bookings",
        "bookings": page_obj,
        "selected_booking": selected_booking,
        "page_obj": page_obj,
        "status_counts": status_counts,
        "selected_status": selected_status,
        "search_query": search_query,
        "start_date": start_date,
        "end_date": end_date,
    }

    return render(request, "admin/bookings.html", context)



@require_POST
def confirm_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)

    if booking.booking_status != Booking.BookingStatus.PENDING:
        messages.error(request, "Only pending bookings can be confirmed.")
        return redirect("admin-bookings")

    deadline_value = request.POST.get("payment_due_at", "").strip()

    if not deadline_value:
        messages.error(request, "Please set a payment deadline.")
        return redirect("admin-bookings")

    try:
        # Convert the submitted datetime into a timezone-aware datetime
        payment_deadline = datetime.strptime(
            deadline_value,
            "%Y-%m-%dT%H:%M"
        )

        payment_deadline = timezone.make_aware(payment_deadline)

        if payment_deadline <= timezone.now():
            messages.error(
                request,
                "The payment deadline must be in the future."
            )
            return redirect("admin-bookings")

        booking.booking_status = Booking.BookingStatus.CONFIRMED
        booking.payment_due_at = payment_deadline

        booking.full_clean()

        booking.save(update_fields=[
            "booking_status",
            "payment_due_at",
            "updated_at",
        ])

        # Record booking confirmation
        BookingEvent.objects.create(
            booking=booking,
            event_type=BookingEvent.EventType.CONFIRMED,
            description="Booking confirmed by administrator.",
            performed_by=request.user
        )

        # Record payment deadline
        BookingEvent.objects.create(
            booking=booking,
            event_type=BookingEvent.EventType.PAYMENT_DEADLINE_SET,
            description=(
                "Payment deadline set to "
                f"{timezone.localtime(payment_deadline).strftime('%d %b %Y, %I:%M %p')}."
            ),
            performed_by=request.user
        )

        Notification.objects.create(
            user=booking.user,
            title="Booking Confirmed",
            message=(
                f"Your booking #{booking.pk} for "
                f"{booking.vehicle.brand} {booking.vehicle.model} "
                "has been confirmed. Please complete your payment "
                f"before {timezone.localtime(payment_deadline).strftime('%d %b %Y, %I:%M %p')}."
            ),
            notification_type=Notification.NotificationType.BOOKING,
            related_booking=booking,
            target_url="/my-bookings/"
        )

        messages.success(
            request,
            f"Booking #{booking.pk} has been confirmed successfully."
        )

    except Exception as e:
        messages.error(request, f"Unable to confirm booking: {e}")

    return redirect("admin-bookings")


@require_POST
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)

    if booking.booking_status not in [
        Booking.BookingStatus.PENDING,
        Booking.BookingStatus.CONFIRMED,
    ]:
        messages.error(
            request,
            "Only pending or confirmed bookings can be cancelled."
        )
        return redirect("admin-bookings")

    reason = request.POST.get("cancellation_reason", "").strip()
    note = request.POST.get("cancellation_note", "").strip()

    valid_reasons = dict(Booking.CancellationReason.choices)

    if reason not in valid_reasons:
        messages.error(request, "Please select a valid cancellation reason.")
        return redirect("admin-bookings")

    if reason == Booking.CancellationReason.OTHER and not note:
        messages.error(
            request,
            "Please provide an explanation for selecting Other."
        )
        return redirect("admin-bookings")

    if (
            reason == Booking.CancellationReason.PAYMENT_DEADLINE_MISSED
            and booking.booking_status != Booking.BookingStatus.CONFIRMED
    ):
        messages.error(
            request,
            "A missed payment deadline can only apply to confirmed bookings."
        )
        return redirect("admin-bookings")

    if reason == Booking.CancellationReason.PAYMENT_DEADLINE_MISSED:
        if not booking.payment_due_at:
            messages.error(
                request,
                "This booking does not have a payment deadline."
            )
            return redirect("admin-bookings")

        if timezone.now() <= booking.payment_due_at:
            messages.error(
                request,
                "The payment deadline has not yet passed."
            )
            return redirect("admin-bookings")

        if booking.payment_status == Booking.PaymentStatus.PAID:
            messages.error(
                request,
                "This booking has already been paid for."
            )
            return redirect("admin-bookings")

    booking.booking_status = Booking.BookingStatus.CANCELLED
    booking.cancellation_reason = reason
    booking.cancellation_note = note
    booking.cancelled_by = Booking.CancelledBy.ADMIN
    booking.cancelled_at = timezone.now()

    booking.save(update_fields=[
        "booking_status",
        "cancellation_reason",
        "cancellation_note",
        "cancelled_by",
        "cancelled_at",
        "updated_at",
    ])

    # Record cancellation in booking timeline
    BookingEvent.objects.create(
        booking=booking,
        event_type=BookingEvent.EventType.CANCELLED,
        description=(
            f"Booking cancelled by administrator. "
            f"Reason: {booking.get_cancellation_reason_display()}."
        ),
        performed_by=request.user
    )

    Notification.objects.create(
        user=booking.user,
        title="Booking Cancelled",
        message=(
                f"Your booking #{booking.pk} for "
                f"{booking.vehicle.brand} {booking.vehicle.model} "
                "has been cancelled by the administrator. "
                f"Reason: {booking.get_cancellation_reason_display()}."
                + (f" Additional information: {note}" if note else "")
        ),
        notification_type=Notification.NotificationType.BOOKING,
        related_booking=booking,
        target_url="/my-bookings/"
    )

    messages.success(
        request,
        f"Booking #{booking.pk} has been cancelled successfully."
    )

    return redirect("admin-bookings")


@require_POST
def complete_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)

    if booking.booking_status != Booking.BookingStatus.CONFIRMED:
        messages.error(
            request,
            "Only confirmed bookings can be marked as completed."
        )
        return redirect("admin-bookings")

    try:
        booking.booking_status = Booking.BookingStatus.COMPLETED

        booking.save(update_fields=[
            "booking_status",
            "updated_at",
        ])

        # Record completion in booking timeline
        BookingEvent.objects.create(
            booking=booking,
            event_type=BookingEvent.EventType.COMPLETED,
            description="Booking marked as completed by administrator.",
            performed_by=request.user
        )

        messages.success(
            request,
            f"Booking #{booking.pk} has been completed successfully."
        )

    except Exception as e:
        messages.error(
            request,
            f"Unable to complete booking: {e}"
        )

    return redirect("admin-bookings")


@require_POST
def add_booking_note(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id)

    note_text = request.POST.get("note", "").strip()

    if not note_text:
        messages.error(request, "Please enter a note before submitting.")
        return redirect(
            f"/admin/bookings/?booking_id={booking.pk}"
        )

    BookingNote.objects.create(
        booking=booking,
        admin=request.user,
        note=note_text
    )

    messages.success(
        request,
        f"Internal note added to booking #{booking.pk}."
    )

    return redirect(
        f"/admin/bookings/?booking_id={booking.pk}"
    )


@staff_member_required
def website_pages(request):

    page_options = Showcase.ContentType.choices

    # SELECTED PAGE
    selected_type = request.GET.get(
        "page",
        Showcase.ContentType.ABOUT
    )

    valid_types = [choice[0] for choice in page_options]

    if selected_type not in valid_types:
        selected_type = Showcase.ContentType.ABOUT

    # GET THE EXISTING PAGE CONTENT
    selected_page = (
        Showcase.objects
        .filter(content_type=selected_type)
        .order_by("display_order", "pk")
        .first()
    )

    # SAVE PAGE CONTENT
    if request.method == "POST":

        selected_type = request.POST.get("page_type", "").strip()
        title = request.POST.get("title", "").strip()
        content = request.POST.get("content", "").strip()

        if selected_type not in valid_types:
            return redirect("/admin/pages/")

        if not title or not content:
            return redirect(
                f"/admin/pages/?page={selected_type}&error=required"
            )

        page = (
            Showcase.objects
            .filter(content_type=selected_type)
            .order_by("display_order", "pk")
            .first()
        )

        if page:
            page.title = title
            page.content = content
            page.save(update_fields=["title", "content", "updated_at"])

        else:
            Showcase.objects.create(
                content_type=selected_type,
                title=title,
                content=content,
                is_published=True
            )

        return redirect(
            f"/admin/pages/?page={selected_type}&saved=1"
        )
    page_records = Showcase.objects.all()

    context = {
        **admin.site.each_context(request),
        "title": "Website Pages",
        "page_options": page_options,
        "selected_type": selected_type,
        "selected_page": selected_page,
        "saved": request.GET.get("saved") == "1",
        "error": request.GET.get("error"),
        "page_records": page_records,
    }

    return render(
        request,
        "admin/website_pages.html",
        context
    )


@staff_member_required
def contact_details(request):
    contact_info = ContactInfo.objects.first()

    if request.method == "POST":
        address = request.POST.get("address", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        opening_hours = request.POST.get("opening_hours", "").strip()

        if not all([address, email, phone, opening_hours]):
            return redirect("/admin/contact-details/?error=required")

        if contact_info:
            contact_info.address = address
            contact_info.email = email
            contact_info.phone = phone
            contact_info.opening_hours = {
                "display": opening_hours
            }
            contact_info.save()
        else:
            ContactInfo.objects.create(
                business_name="FAST CARS",
                address=address,
                email=email,
                phone=phone,
                opening_hours={"display": opening_hours}
            )

        return redirect("/admin/contact-details/?saved=1")

    context = {
        **admin.site.each_context(request),
        "title": "Contact Details",
        "contact_info": contact_info,
        "opening_hours": (
            contact_info.opening_hours.get("display", "")
            if contact_info and isinstance(contact_info.opening_hours, dict)
            else ""
        ),
        "saved": request.GET.get("saved"),
        "error": request.GET.get("error"),
    }

    return render(request, "admin/contact_details.html", context)

@staff_member_required
def admin_change_password(request):

    if request.method == "POST":
        form = PasswordChangeForm(request.user, request.POST)

        if form.is_valid():
            form.save()
            update_session_auth_hash(request, request.user)

            return redirect("/admin/change-password/?saved=1")

    else:
        form = PasswordChangeForm(request.user)

    context = {
        **admin.site.each_context(request),
        "title": "Change Password",
        "form": form,
        "saved": request.GET.get("saved") == "1",
    }

    return render(request, "admin/change_password.html", context)

@staff_member_required
def admin_subscribers(request):
    subscribers = Subscriber.objects.all()

    search_query = request.GET.get("search", "").strip()

    if search_query:
        subscribers = subscribers.filter(
            email__icontains=search_query
        )

    today = timezone.localdate()

    total_subscribers = Subscriber.objects.count()

    this_month_subscribers = Subscriber.objects.filter(
        subscribed_at__year=today.year,
        subscribed_at__month=today.month,
    ).count()

    unsubscribed_subscribers = Subscriber.objects.filter(
        is_active=False
    ).count()

    paginator = Paginator(subscribers, 8)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        **admin.site.each_context(request),
        "title": "Subscribers",
        "subscribers": page_obj,
        "page_obj": page_obj,
        "total_subscribers": total_subscribers,
        "this_month_subscribers": this_month_subscribers,
        "unsubscribed_subscribers": unsubscribed_subscribers,
        "search_query": search_query,
    }

    return render(request, "admin/subscribers.html", context)


@staff_member_required
def export_subscribers(request):
    subscribers = Subscriber.objects.all()

    search_query = request.GET.get("search", "").strip()

    if search_query:
        subscribers = subscribers.filter(
            email__icontains=search_query
        )

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = (
        'attachment; filename="fast_cars_subscribers.csv"'
    )

    writer = csv.writer(response)

    writer.writerow([
        "Email",
        "Subscription Status",
        "Subscribed At",
        "Unsubscribed At",
    ])

    for subscriber in subscribers:
        writer.writerow([
            subscriber.email,
            "Active" if subscriber.is_active else "Unsubscribed",
            subscriber.subscribed_at.strftime("%d %b %Y"),
            subscriber.unsubscribed_at.strftime("%d %b %Y")
            if subscriber.unsubscribed_at else "",
        ])

    return response


@staff_member_required
@require_POST
def delete_subscriber(request, subscriber_id):
    subscriber = get_object_or_404(
        Subscriber,
        pk=subscriber_id
    )

    subscriber.delete()

    return redirect("admin-subscribers")
