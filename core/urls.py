
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('cars/', views.car_list, name='car_list'),
    path('cars/<int:car_id>/', views.car_detail, name='car_detail'),
    path('cars/<int:car_id>/book/', views.create_booking, name='create_booking'),
    path('contact/', views.contact, name='contact'),
    path('about/', views.about, name='about'),
    path('testimonials/', views.testimonials, name='testimonials'),
    path('terms/', views.terms, name='terms'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('notifications/', views.notifications, name='notifications'),
    path('notifications/<int:notification_id>/open/', views.open_notification, name='open_notification'),
    path('booking/confirmation/<int:booking_id>/', views.booking_confirmation, name='booking_confirmation'),
    path('api/booking/<int:booking_id>/', views.booking_details_api, name='booking_details_api'),
    path('profile/', views.profile, name='profile'),
    path('change-password/', views.change_password, name='change_password'),
    path('my-reviews/', views.my_reviews, name='my_reviews'),
    path('contact/submit/', views.contact_submit, name='contact_submit'),
    path('contact/chat/', views.contact_conversations, name='contact_conversations'),
    path('contact/chat/<int:query_id>/', views.contact_thread, name='contact_thread'),
    path('contact/chat/<int:query_id>/send/', views.contact_reply, name='contact_reply'),
    path('subscribe/', views.subscribe, name='subscribe'),
    path('login/', views.login_page, name='login'),
    path('register/', views.signup_page, name='register'),
    path('signup/', views.signup_page, name='signup'),
    path('forgot-password/', views.forgot_verify_page, name='forgot_verify'),
    path('reset-password/', views.forgot_reset_page, name='forgot_reset'),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
    path('privacy/', views.privacy, name='privacy'),
    path('faqs/', views.faqs, name='faqs'),
]
