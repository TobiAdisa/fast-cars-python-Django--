from django.urls import path
from core import views

urlpatterns = [
    path('', views.login_page, name='home'),
    path('login/', views.login_page, name='login'),
    path('signup/', views.signup_page, name='signup'),
    path('forgot-password/', views.forgot_verify_page, name='forgot_verify'),
    path('reset-password/', views.forgot_reset_page, name='forgot_reset'),
]