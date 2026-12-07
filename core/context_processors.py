from .models import (
    VehicleBrand,
    Vehicle,
    Booking,
    Users,
    Testimonial,
    ContactQuery,
    Subscriber,
    Notification,
)


def admin_sidebar_counts(request):
    return {
        "sidebar_counts": {
            "brands": VehicleBrand.objects.count(),
            "vehicles": Vehicle.objects.count(),
            "bookings": Booking.objects.count(),
            "users": Users.objects.count(),
            "testimonials": Testimonial.objects.count(),
            "contact_queries": ContactQuery.objects.count(),
            "subscribers": Subscriber.objects.count(),
        }
    }

def customer_notification_count(request):
    if request.user.is_authenticated:
        unread_count = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).count()
    else:
        unread_count = 0

    return {
        "unread_notification_count": unread_count
    }