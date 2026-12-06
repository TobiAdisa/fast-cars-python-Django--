from django.urls import path
from . import views
from core import views

urlpatterns = [
    path('', views.home, name='home'),
    path('cars/', views.car_list, name='car_list'),
    path('cars/<int:car_id>/', views.car_detail, name='car_detail'),
    path('contact/', views.contact, name='contact'),
    path('about/', views.about, name='about'),
    path('testimonials/', views.testimonials, name='testimonials'),
    path('terms/', views.terms, name='terms'),
    path('contact/submit/', views.contact_submit, name='contact_submit'),
    path('contact/chat/', views.contact_conversations, name='contact_conversations'),
    path('contact/chat/<int:query_id>/', views.contact_thread, name='contact_thread'),
    path('contact/chat/<int:query_id>/send/', views.contact_reply, name='contact_reply'),
    path('subscribe/', views.subscribe, name='subscribe'),
    path('', views.login_page, name='home'),
    path('login/', views.login_page, name='login'),
    path('register/', views.signup_page, name='register'),
    path('signup/', views.signup_page, name='signup'),
    path('forgot-password/', views.forgot_verify_page, name='forgot_verify'),
    path('reset-password/', views.forgot_reset_page, name='forgot_reset'),
    path('privacy/', views.privacy, name='privacy'),
    path('faqs/', views.faqs, name='faqs'),
]