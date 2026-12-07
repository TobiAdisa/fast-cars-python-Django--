"""
URL configuration for fast_cars project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.urls import path
from django.contrib import admin
from django.urls import path, include
from core.cache_diagnostics import redis_cache_check
from core.admin_views import (
    dashboard,
    bookings,
    vehicle_brands,
    vehicles,
    post_vehicle,
    view_vehicle,
    edit_vehicle,
    delete_vehicle,
    toggle_vehicle_publication,
    confirm_booking,
    cancel_booking,
    complete_booking,
    add_booking_note,
    testimonials,
    toggle_testimonial_visibility,
    delete_testimonial,
    contact_queries,
    send_query_message,
    update_query_status,
    delete_contact_query,
    registered_users,
    export_registered_users,
    website_pages,
    contact_details,
    admin_change_password,
    admin_subscribers,
    export_subscribers,
    delete_subscriber,
)

urlpatterns = [
    path('', include('core.urls')),
    path(
        'admin/brands/',
        admin.site.admin_view(vehicle_brands),
        name ='admin-brands',
    ),

    path(
        'admin/vehicles/',
        admin.site.admin_view(vehicles),
        name='admin-vehicles',
    ),

    path(
        'admin/vehicles/<int:vehicle_id>/',
        admin.site.admin_view(view_vehicle),
        name='admin-view-vehicle',
    ),

    path(
        'admin/vehicles/<int:vehicle_id>/edit/',
        admin.site.admin_view(edit_vehicle),
        name='admin-edit-vehicle',
    ),

    path(
        'admin/vehicles/<int:vehicle_id>/delete/',
        admin.site.admin_view(delete_vehicle),
        name='admin-delete-vehicle'
    ),

    path(
        'admin/vehicles/<int:vehicle_id>/toggle-publication/',
        admin.site.admin_view(toggle_vehicle_publication),
        name='admin-toggle-publication',
    ),

    path(
        'admin/vehicles/add/',
        admin.site.admin_view(post_vehicle),
        name = 'admin-post-vehicle'
    ),

    path(
        'admin/bookings/<int:booking_id>/confirm/',
        admin.site.admin_view(confirm_booking),
        name='admin-confirm-booking',
    ),

    path(
        'admin/bookings/<int:booking_id>/cancel/',
        admin.site.admin_view(cancel_booking),
        name='admin-cancel-booking',
    ),

    path(
        'admin/bookings/<int:booking_id>/complete/',
        admin.site.admin_view(complete_booking),
        name='admin-complete-booking',
    ),

    path(
        'admin/bookings/<int:booking_id>/notes/add/',
        admin.site.admin_view(add_booking_note),
        name='admin-add-booking-note',
    ),

    path(
        'admin/bookings/',
        admin.site.admin_view(bookings),
        name='admin-bookings',
    ),

    path(
        'admin/testimonials/',
        admin.site.admin_view(testimonials),
        name='admin-testimonials',
    ),

    path(
        'admin/testimonials/<int:testimonial_id>/toggle/',
        admin.site.admin_view(toggle_testimonial_visibility),
        name='admin-toggle-testimonial',
    ),

    path(
        'admin/testimonials/<int:testimonial_id>/delete/',
        admin.site.admin_view(delete_testimonial),
        name='admin-delete-testimonial',
    ),

    path(
        'admin/contact-queries/',
        admin.site.admin_view(contact_queries),
        name='admin-contact-queries',
    ),

    path(
        'admin/contact-queries/<int:query_id>/send-message/',
        admin.site.admin_view(send_query_message),
        name='admin-send-query-message',
    ),


    path(
        'admin/contact-queries/<int:query_id>/update-status/',
        admin.site.admin_view(update_query_status),
        name='admin-update-query-status',
    ),


    path(
        'admin/contact-queries/<int:query_id>/delete/',
        admin.site.admin_view(delete_contact_query),
        name='admin-delete-contact-query',
    ),

    path(
        'admin/registered-users/',
        admin.site.admin_view(registered_users),
        name='admin-registered-users'
    ),

    path(
        'admin/registered-users/export/',
        admin.site.admin_view(export_registered_users),
        name='admin-export-registered-users'
    ),

    path(
        'admin/pages/',
        admin.site.admin_view(website_pages),
        name='admin-website-pages'
    ),

    path(
        'admin/',
        admin.site.admin_view(dashboard),
        name = "admin-dashboard",
    ),

    path(
        'admin/contact-details/',
        admin.site.admin_view(contact_details),
        name='admin-contact-info'
    ),

    path(
        "admin/change-password/",
        admin_change_password,
        name="admin-change-password",
    ),


    path(
        "admin/subscribers/",
        admin_subscribers,
        name="admin-subscribers",
    ),


    path(
        "admin/subscribers/export/",
        export_subscribers,
        name="admin-export-subscribers",
    ),

    path(
        "admin/subscribers/<int:subscriber_id>/delete/",
        delete_subscriber,
        name="admin-delete-subscriber",
    ),

    path(
        "admin/cache-diagnostics/",
        redis_cache_check,
        name="admin-cache-diagnostics",
    ),

    path("admin/", admin.site.urls),
]

handler404 = 'core.views.custom_404'