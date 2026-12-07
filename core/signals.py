
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache

from .models import (
    Vehicle,
    VehicleBrand,
    VehicleCategory,
    Testimonial,
    ContactInfo,
    Showcase,
    Users,
    Booking,
    Subscriber,
    ContactQuery,
)


def invalidate_homepage_cache():
    """
    Remove cached homepage data when its underlying
    public content changes.
    """
    cache.delete('homepage_public_data_v1')


@receiver([post_save, post_delete], sender=Vehicle)
@receiver([post_save, post_delete], sender=VehicleBrand)
@receiver([post_save, post_delete], sender=VehicleCategory)
@receiver([post_save, post_delete], sender=Testimonial)
def invalidate_public_content_cache(sender, **kwargs):

    invalidate_homepage_cache()

    # Invalidate vehicle listing caches
    if sender in (Vehicle, VehicleBrand, VehicleCategory):
        version = cache.get('vehicle_catalog_version', 0)
        cache.set('vehicle_catalog_version', version + 1, timeout=None)

    # Invalidate vehicle detail caches only when vehicles change
    if sender is Vehicle:
        version = cache.get('vehicle_detail_version', 0)
        cache.set('vehicle_detail_version', version + 1, timeout=None)

@receiver([post_save, post_delete], sender=ContactInfo)
def invalidate_contact_cache(sender, **kwargs):
    cache.delete('contact_info_public_v1')


@receiver([post_save, post_delete], sender=Showcase)
def invalidate_showcase_cache(sender, **kwargs):
    cache.delete_many([
        'showcase_about_v1',
        'showcase_terms_v1',
        'showcase_privacy_v1',
        'showcase_faq_v1',
    ])

@receiver([post_save, post_delete], sender=Testimonial)
def invalidate_testimonials_page_cache(sender, **kwargs):
    cache.delete('testimonials_page_public_v1')

@receiver([post_save, post_delete], sender=Users)
@receiver([post_save, post_delete], sender=Booking)
@receiver([post_save, post_delete], sender=Subscriber)
@receiver([post_save, post_delete], sender=ContactQuery)
@receiver([post_save, post_delete], sender=Vehicle)
@receiver([post_save, post_delete], sender=VehicleCategory)
@receiver([post_save, post_delete], sender=Testimonial)
def invalidate_admin_dashboard_cache(sender, **kwargs):
    cache.delete('admin_dashboard_metrics_v1')
