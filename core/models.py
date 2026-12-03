from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class Users(AbstractUser):
    profile_image = models.URLField(
        max_length=500,
        null=True,
        blank=True
    )

    class Meta:
        db_table = 'users'
        managed = True

    def __str__(self):
        return self.username


class VehicleBrand(models.Model):
    name = models.CharField(max_length=100)
    logo = models.CharField(
        max_length=500,
        null=True,
        blank=True
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'vehicle_brands'
        managed = False

    def __str__(self):
        return self.name


class VehicleCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'vehicle_categories'
        managed = False

    def __str__(self):
        return self.name


class Vehicle(models.Model):
    brand = models.ForeignKey(
        VehicleBrand,
        on_delete=models.DO_NOTHING,
        db_column='brand_id',
        related_name='vehicles'
    )

    category = models.ForeignKey(
        VehicleCategory,
        on_delete=models.DO_NOTHING,
        db_column='category_id',
        related_name='vehicles'
    )

    model_name = models.CharField(
        max_length=100,
        db_column='model'
    )

    year = models.PositiveSmallIntegerField()

    registration_number = models.CharField(max_length=30)

    description = models.TextField(null=True, blank=True)

    seats = models.PositiveSmallIntegerField()

    fuel_type = models.CharField(max_length=20)

    transmission = models.CharField(max_length=20)

    daily_rate = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    chauffeur_daily_rate = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )

    images = models.JSONField(null=True, blank=True)

    features = models.JSONField(null=True, blank=True)

    availability_status = models.CharField(max_length=20)

    is_featured = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    is_published = models.BooleanField(default=False)

    created_at = models.DateTimeField(null=True, blank=True)

    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'vehicles'
        managed = False

    @property
    def display_name(self):
        brand_name = self.brand.name if self.brand_id else ''
        return f'{brand_name} {self.model_name}'.strip()

    def __str__(self):
        return self.display_name


class Testimonial(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.DO_NOTHING,
        db_column='user_id',
        null=True,
        blank=True,
        related_name='testimonials'
    )
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField()
    status = models.CharField(max_length=20)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'testimonials'
        managed = False
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.rating}/5 ({self.status})'


class ContactQuery(models.Model):
    id = models.BigAutoField(primary_key=True)

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        db_column='user_id',
        null=True,
        blank=True,
        related_name='contact_queries'
    )

    name = models.CharField(max_length=150)

    email = models.EmailField(max_length=254)

    phone = models.CharField(
        max_length=20,
        blank=True,
        default=''
    )

    subject = models.CharField(
        max_length=255,
        blank=True,
        default=''
    )

    initial_message = models.TextField()

    status = models.CharField(
        max_length=20,
        default='new'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contact_queries'
        managed = False
        ordering = ['-created_at']

    def __str__(self):
        return self.subject or self.email


class Subscriber(models.Model):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'subscribers'
        ordering = ['-created_at']

    def __str__(self):
        return self.email