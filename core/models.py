from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal
from django.conf import settings


class CustomUserManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")

        email = self.normalize_email(email)

        user = self.model(
            email=email,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password=None, **extra_fields):

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            email,
            password,
            **extra_fields
        )


class Users(AbstractUser):

    # Remove the default username authentication field
    username = None

    # Authentication fields
    email = models.EmailField(
        unique=True,
        max_length=254
    )

    phone = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True
    )

    security_question = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )

    security_answer_hash = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    # Profile information
    profile_image = models.URLField(
        max_length=500,
        null=True,
        blank=True
    )

    # --- NEW FIELDS FOR PROFILE PAGE ---
    date_of_birth = models.DateField(
        null=True,
        blank=True
    )
    address = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )
    city = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )
    drivers_licence = models.CharField(
        max_length=50,
        null=True,
        blank=True
    )
    # -----------------------------------

    # Custom manager
    objects = CustomUserManager()

    # Authentication configuration
    USERNAME_FIELD = "email"

    REQUIRED_FIELDS = [
        "first_name",
        "last_name"
    ]

    class Meta:
        db_table = "users"
        managed = True

    def __str__(self):
        return self.email


#vehicle brands
class VehicleBrand(models.Model):
    name = models.CharField(max_length=100, unique=True)
    country = models.CharField(max_length=100, blank=True)
    logo = models.URLField(max_length=500, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "vehicle_brands"
        ordering = ["name"]

    def __str__(self):
        return self.name

#vehicle categories
class VehicleCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "vehicle_categories"
        ordering = ["name"]
        verbose_name_plural = "Vehicle Categories"

    def __str__(self):
        return self.name

#vehicles
class Vehicle(models.Model):

    class FuelType(models.TextChoices):
        PETROL = "petrol", "Petrol"
        DIESEL = "diesel", "Diesel"
        ELECTRIC = "electric", "Electric"
        HYBRID = "hybrid", "Hybrid"
        CNG = "cng", "CNG"

    class Transmission(models.TextChoices):
        AUTOMATIC = "automatic", "Automatic"
        MANUAL = "manual", "Manual"

    class AvailabilityStatus(models.TextChoices):
        AVAILABLE = "available", "Available"
        UNAVAILABLE = "unavailable", "Unavailable"
        MAINTENANCE = "maintenance", "Under Maintenance"

    category = models.ForeignKey(
        VehicleCategory,
        on_delete=models.PROTECT,
        related_name="vehicles"
    )

    brand = models.ForeignKey(
        VehicleBrand,
        on_delete=models.PROTECT,
        related_name="vehicles"
    )
    model = models.CharField(max_length=100)
    year = models.PositiveSmallIntegerField()

    registration_number = models.CharField(
        max_length=30,
        unique=True
    )

    description = models.TextField(blank=True)

    seats = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1)]
    )

    fuel_type = models.CharField(
        max_length=20,
        choices=FuelType.choices
    )

    transmission = models.CharField(
        max_length=20,
        choices=Transmission.choices
    )

    daily_rate = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    chauffeur_daily_rate = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    # Cloudinary image URLs will be stored here.
    images = models.JSONField(default=list, blank=True)

    # Example: ["Air Conditioner", "Bluetooth", "Reverse Camera"]
    features = models.JSONField(default=list, blank=True)

    availability_status = models.CharField(
        max_length=20,
        choices=AvailabilityStatus.choices,
        default=AvailabilityStatus.AVAILABLE
    )

    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "vehicles"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["brand", "model"]),
            models.Index(fields=["category", "is_active"]),
            models.Index(fields=["availability_status"]),
        ]

    def __str__(self):
        return f"{self.brand} {self.model} ({self.year})"

#bookings
class Booking(models.Model):

    class BookingStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    class PaymentMethod(models.TextChoices):
        CARD = "card", "Card"
        BANK_TRANSFER = "bank_transfer", "Bank Transfer"
        PAY_AT_PICKUP = "pay_at_pickup", "Pay at Pickup"

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        REFUNDED = "refunded", "Refunded"

    class CancellationReason(models.TextChoices):
        VEHICLE_UNAVAILABLE = "vehicle_unavailable", "Vehicle unavailable for selected dates"
        VEHICLE_MAINTENANCE = "vehicle_maintenance", "Vehicle requires maintenance or repair"
        SCHEDULING_CONFLICT = "scheduling_conflict", "Scheduling or booking conflict"
        CUSTOMER_REQUEST = "customer_request", "Customer requested cancellation"
        PAYMENT_DEADLINE_MISSED = "payment_deadline_missed", "Payment deadline missed"
        PAYMENT_FAILED = "payment_failed", "Payment could not be completed"
        PRICING_DISAGREEMENT = "pricing_disagreement", "Pricing or payment disagreement"
        DUPLICATE_BOOKING = "duplicate_booking", "Duplicate booking"
        OTHER = "other", "Other"

    class CancelledBy(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        ADMIN = "admin", "Administrator"

    user = models.ForeignKey(
        Users,
        on_delete=models.PROTECT,
        related_name="bookings"
    )

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.PROTECT,
        related_name="bookings"
    )

    pickup_location = models.CharField(max_length=255)
    dropoff_location = models.CharField(max_length=255)

    pickup_datetime = models.DateTimeField()
    dropoff_datetime = models.DateTimeField()

    # Price snapshots preserve historical booking prices.
    daily_rate = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    chauffeur_required = models.BooleanField(default=False)

    chauffeur_daily_rate = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    rental_days = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    vat_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("7.50")
    )

    vat_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    booking_status = models.CharField(
        max_length=20,
        choices=BookingStatus.choices,
        default=BookingStatus.PENDING
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PaymentMethod.choices,
        blank=True
    )

    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING
    )

    payment_reference = models.CharField(
        max_length=150,
        blank=True
    )

    special_requests = models.TextField(blank=True)

    # Payment deadline
    payment_due_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # Cancellation details
    cancellation_reason = models.CharField(
        max_length=40,
        choices=CancellationReason.choices,
        blank=True
    )

    cancellation_note = models.TextField(blank=True)

    cancelled_by = models.CharField(
        max_length=10,
        choices=CancelledBy.choices,
        blank=True
    )

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(dropoff_datetime__gt=models.F("pickup_datetime")),
                name="booking_dropoff_after_pickup"
            ),
            models.CheckConstraint(
                condition=Q(rental_days__gte=1),
                name="booking_rental_days_positive"
            ),
        ]
        indexes = [
            models.Index(fields=["booking_status"]),
            models.Index(fields=["payment_status"]),
            models.Index(fields=["pickup_datetime", "dropoff_datetime"]),
        ]
    def calculate_rental_days(self):
        if not self.pickup_datetime or not self.dropoff_datetime:
            return 0

        return (
                self.dropoff_datetime.date()
                - self.pickup_datetime.date()
        ).days + 1

    def calculate_booking_total(self):
        rental_days = self.calculate_rental_days()

        if rental_days < 1:
            raise ValidationError("Invalid booking duration.")

        vehicle_cost = self.daily_rate * rental_days

        chauffeur_cost = Decimal("0.00")

        if self.chauffeur_required:
            chauffeur_cost = (
                    self.chauffeur_daily_rate * rental_days
            )

        self.rental_days = rental_days
        self.subtotal = vehicle_cost + chauffeur_cost

        self.vat_amount = (
                self.subtotal * self.vat_rate / Decimal("100")
        ).quantize(Decimal("0.01"))

        self.total_amount = self.subtotal + self.vat_amount

        return self.total_amount

    def __str__(self):
        return f"Booking #{self.pk} - {self.user.email}"

    def clean(self):
        super().clean()

        if self.pickup_datetime and self.dropoff_datetime:

            if self.dropoff_datetime <= self.pickup_datetime:
                raise ValidationError({
                    "dropoff_datetime": "Drop-off must be after pickup."
                })

            if self.vehicle_id:

                if self.vehicle.availability_status != Vehicle.AvailabilityStatus.AVAILABLE:
                    raise ValidationError({
                        "vehicle": "This vehicle is currently unavailable."
                    })

                overlapping_bookings = Booking.objects.filter(
                    vehicle_id=self.vehicle_id,
                    booking_status=Booking.BookingStatus.CONFIRMED,
                    pickup_datetime__date__lte=self.dropoff_datetime.date(),
                    dropoff_datetime__date__gte=self.pickup_datetime.date(),
                )

                if self.pk:
                    overlapping_bookings = overlapping_bookings.exclude(
                        pk=self.pk
                    )

                if overlapping_bookings.exists():
                    raise ValidationError(
                        "This vehicle already has a confirmed booking "
                        "during the selected rental dates."
                    )

# Booking internal notes
class BookingNote(models.Model):

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name="admin_notes"
    )

    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="booking_notes"
    )

    note = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "booking_notes"
        ordering = ["-created_at"]
        verbose_name = "Booking Note"
        verbose_name_plural = "Booking Notes"

    def __str__(self):
        return f"Note for Booking #{self.booking_id}"

# Booking event timeline
class BookingEvent(models.Model):

    class EventType(models.TextChoices):
        BOOKING_REQUESTED = "booking_requested", "Booking requested"
        PENDING = "pending", "Waiting for confirmation"
        CONFIRMED = "confirmed", "Booking confirmed"
        PAYMENT_DEADLINE_SET = "payment_deadline_set", "Payment deadline set"
        PAYMENT_RECEIVED = "payment_received", "Payment received"
        CANCELLED = "cancelled", "Booking cancelled"
        COMPLETED = "completed", "Booking completed"

    booking = models.ForeignKey(
        Booking,
        on_delete=models.CASCADE,
        related_name="events"
    )

    event_type = models.CharField(
        max_length=30,
        choices=EventType.choices
    )

    description = models.TextField(blank=True)

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="booking_events"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "booking_events"
        ordering = ["created_at"]
        verbose_name = "Booking Event"
        verbose_name_plural = "Booking Events"

    def __str__(self):
        return f"{self.get_event_type_display()} - Booking #{self.booking_id}"

#subscribers model
class Subscriber(models.Model):
    email = models.EmailField(unique=True, max_length=254)

    is_active = models.BooleanField(default=True)

    subscribed_at = models.DateTimeField(auto_now_add=True)
    unsubscribed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "subscribers"
        ordering = ["-subscribed_at"]

    def __str__(self):
        return self.email

#contact queries model
class ContactQuery(models.Model):

    class QueryStatus(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In Progress"
        RESOLVED = "resolved", "Resolved"
        CLOSED = "closed", "Closed"

    user = models.ForeignKey(
        Users,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contact_queries"
    )

    name = models.CharField(max_length=150)
    email = models.EmailField(max_length=254)
    phone = models.CharField(max_length=20, blank=True)

    subject = models.CharField(max_length=255)
    initial_message = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=QueryStatus.choices,
        default=QueryStatus.OPEN
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "contact_queries"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} - {self.email}"

#query messages model
class QueryMessage(models.Model):

    class SenderType(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        ADMIN = "admin", "Admin"

    contact_query = models.ForeignKey(
        ContactQuery,
        on_delete=models.CASCADE,
        related_name="messages"
    )

    sender = models.ForeignKey(
        Users,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="query_messages"
    )

    sender_type = models.CharField(
        max_length=20,
        choices=SenderType.choices
    )

    message = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "query_messages"
        ordering = ["created_at"]

    def __str__(self):
        return f"Message #{self.pk} - Query #{self.contact_query_id}"

#testimonials model
class Testimonial(models.Model):

    class ApprovalStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"

    user = models.ForeignKey(
        Users,
        on_delete=models.CASCADE,
        related_name="testimonials"
    )

    rating = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5)
        ]
    )

    comment = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "testimonials"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Testimonial by {self.user.email}"

#otp model
class OTP(models.Model):

    class Purpose(models.TextChoices):
        EMAIL_VERIFICATION = "email_verification", "Email Verification"
        PASSWORD_RESET = "password_reset", "Password Reset"

    user = models.ForeignKey(
        Users,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="otps"
    )

    email = models.EmailField(max_length=254)

    # Store a hash of the OTP, not the actual OTP.
    code_hash = models.CharField(max_length=128)

    purpose = models.CharField(
        max_length=30,
        choices=Purpose.choices
    )

    expires_at = models.DateTimeField()

    is_used = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "otps"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email", "purpose", "is_used"]),
        ]

    def __str__(self):
        return f"{self.purpose} - {self.email}"

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

#contact info models
class ContactInfo(models.Model):
    business_name = models.CharField(max_length=150, default="FAST CARS")

    email = models.EmailField(max_length=254)
    phone = models.CharField(max_length=30)
    alternative_phone = models.CharField(max_length=30, blank=True)

    address = models.TextField()
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="Nigeria")

    opening_hours = models.JSONField(default=dict, blank=True)

    google_maps_url = models.URLField(max_length=500, blank=True)
    facebook_url = models.URLField(max_length=500, blank=True)
    instagram_url = models.URLField(max_length=500, blank=True)
    twitter_url = models.URLField(max_length=500, blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "contact_info"
        verbose_name = "Contact Information"
        verbose_name_plural = "Contact Information"

    def __str__(self):
        return self.business_name

#showcase models for admin to edit some part of the webapp that needs update
class Showcase(models.Model):

    class ContentType(models.TextChoices):
        ABOUT = "about", "About Us"
        TERMS = "terms", "Terms of Use"
        PRIVACY = "privacy", "Privacy Policy"
        FAQ = "faq", "Frequently Asked Questions"

    content_type = models.CharField(
        max_length=20,
        choices=ContentType.choices
    )

    title = models.CharField(max_length=255)

    content = models.TextField()

    display_order = models.PositiveIntegerField(default=0)

    is_published = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "showcase"
        ordering = ["content_type", "display_order"]

    def __str__(self):
        return self.title


class Notification(models.Model):

    class NotificationType(models.TextChoices):
        BOOKING = "booking", "Booking Update"
        MESSAGE = "message", "New Message"
        ANNOUNCEMENT = "announcement", "Announcement"
        GENERAL = "general", "General"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications"
    )

    title = models.CharField(max_length=200)
    message = models.TextField()

    notification_type = models.CharField(
        max_length=20,
        choices=NotificationType.choices,
        default=NotificationType.GENERAL
    )

    related_booking = models.ForeignKey(
        Booking,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications"
    )

    related_query = models.ForeignKey(
        ContactQuery,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notifications"
    )

    target_url = models.CharField(
        max_length=500,
        blank=True
    )

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
            models.Index(fields=["user", "created_at"]),
        ]

    def __str__(self):
        return f"{self.title} - {self.user.email}"



class Announcement(models.Model):

    class Priority(models.TextChoices):
        NORMAL = "normal", "Normal"
        IMPORTANT = "important", "Important"
        URGENT = "urgent", "Urgent"

    title = models.CharField(max_length=200)
    message = models.TextField()

    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.NORMAL
    )

    is_published = models.BooleanField(default=False)

    published_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_announcements"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "announcements"
        ordering = ["-published_at", "-created_at"]

    def __str__(self):
        return self.title