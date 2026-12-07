from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import (
    Users,
    VehicleBrand,
    VehicleCategory,
    Vehicle,
    Booking,
    Subscriber,
    ContactQuery,
    QueryMessage,
    Testimonial,
    OTP,
    ContactInfo,
    Showcase,
    Notification,
    Announcement,
)

# Register your models here.
@admin.register(Users)
class FastAdmin(UserAdmin):

    ordering = ("email",)

    list_display = (
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
    )

    search_fields = (
        "email",
        "first_name",
        "last_name",
    )
    fieldsets = (
    (None, {
        "fields":("email", "password")
    }),
    ("Personal Information", {
        "fields":(
            "first_name",
            "last_name",
            "profile_image",
        )
    }),
    ("Permissions", {
        "fields":(
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
            "user_permissions"
        )
    }),
    ("Important Dates", {
        "fields":(
            "last_login",
            "date_joined"
        )
    }),
    )

    add_fieldsets = (
    (None, {
        "classes":("wide",),
        "fields": (
            "email",
            "first_name",
            "last_name",
            "password1",
            "password2",
        ),
    }),
    )

#vehicle categories models
@admin.register(VehicleCategory)
class VehicleCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    search_fields = ("name",)
    list_filter = ("is_active",)

#vehicle brand
@admin.register(VehicleBrand)
class VehicleBrandAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = ("name",)
    list_filter = ("is_active",)
    ordering = ("name",)

#vehicles model
@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = (
        "brand",
        "model",
        "year",
        "category",
        "daily_rate",
        "availability_status",
        "is_featured",
        "is_active",
    )

    search_fields = ("brand__name", "model", "registration_number")
    list_filter = (
        "category",
        "fuel_type",
        "transmission",
        "availability_status",
        "is_featured",
        "is_active",
    )

#bookings models
@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "vehicle",
        "pickup_datetime",
        "dropoff_datetime",
        "total_amount",
        "booking_status",
        "payment_status",
    )

    search_fields = (
        "user__email",
        "vehicle__brand",
        "vehicle__model",
        "payment_reference",
    )

    list_filter = (
        "booking_status",
        "payment_status",
        "payment_method",
        "chauffeur_required",
    )

    readonly_fields = (
        "rental_days",
        "subtotal",
        "vat_amount",
        "total_amount",
        "created_at",
        "updated_at",
    )

    date_hierarchy = "created_at"

#subscribers models
@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "is_active", "subscribed_at")
    search_fields = ("email",)
    list_filter = ("is_active",)

#contact query models
@admin.register(ContactQuery)
class ContactQueryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "subject",
        "status",
        "created_at",
    )

    search_fields = ("name", "email", "subject")
    list_filter = ("status",)
    date_hierarchy = "created_at"

#query message models
@admin.register(QueryMessage)
class QueryMessageAdmin(admin.ModelAdmin):
    list_display = (
        "contact_query",
        "sender_type",
        "sender",
        "created_at",
    )

    search_fields = (
        "message",
        "contact_query__email",
        "contact_query__name",
    )

    list_filter = ("sender_type",)
    date_hierarchy = "created_at"

#testimonial models
@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "rating",
        "status",
        "created_at",
    )

    search_fields = ("user__email", "comment")
    list_filter = ("rating", "status")
    date_hierarchy = "created_at"

#otp models
@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "purpose",
        "expires_at",
        "is_used",
        "created_at",
    )

    search_fields = ("email",)
    list_filter = ("purpose", "is_used")
    readonly_fields = ("code_hash", "created_at")

#contact information models
@admin.register(ContactInfo)
class ContactInfoAdmin(admin.ModelAdmin):
    list_display = ("business_name", "email", "phone", "city", "country")
    search_fields = ("business_name", "email", "phone")

#showcase models
@admin.register(Showcase)
class ShowcaseAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "content_type",
        "is_published",
        "display_order",
        "updated_at",
    )

    search_fields = ("title", "content")
    list_filter = ("content_type", "is_published")


# Customer notifications
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "user",
        "notification_type",
        "is_read",
        "created_at",
    )

    search_fields = (
        "title",
        "message",
        "user__email",
    )

    list_filter = (
        "notification_type",
        "is_read",
        "created_at",
    )

    readonly_fields = ("created_at",)

    date_hierarchy = "created_at"


# General announcements
@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "priority",
        "is_published",
        "published_at",
        "created_by",
    )

    search_fields = (
        "title",
        "message",
    )

    list_filter = (
        "priority",
        "is_published",
        "created_at",
    )

    readonly_fields = (
        "created_at",
        "published_at",
    )
