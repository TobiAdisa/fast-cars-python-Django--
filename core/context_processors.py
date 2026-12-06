from .models import (
    VehicleBrand,
    Vehicle,
    Booking,
    Users,
    Testimonial,
    ContactQuery,
    Subscriber,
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
