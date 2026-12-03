from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    # path('cars/', views.cars, name='cars'),
    path('cars/', views.car_list, name='car_list'),
    path('cars/<int:car_id>/', views.car_detail, name='car_detail'),
    path('contact/', views.contact, name='contact'),
    path('about/', views.about, name='about'),
    path('testimonials/', views.testimonials, name='testimonials'),
    path('terms/', views.terms, name='terms'),
    path('contact/submit/', views.contact_submit, name='contact_submit'),
    path('subscribe/', views.subscribe, name='subscribe'),
]