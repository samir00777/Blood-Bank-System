from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    
    # Blood Stock URLs (Admin only)
    path('stocks/', views.stock_list, name='stock_list'),                   
    path('stocks/add/', views.add_stock, name='add_stock'),                 
    path('stocks/update/<int:pk>/', views.update_stock, name='update_stock'),
    path('stocks/delete/<int:pk>/', views.delete_stock, name='delete_stock'),

    # Patient Registration (User + Patient)
    path('patient/register/', views.patient_register, name='patient_register'),

    # Donor Registration (User + Donor)
    path('donor/register/', views.donor_register, name='donor_register'),


    # Authentication & Dashboard (Django Auth)
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('patient-login/', views.patient_login_view, name='patient_login'),
    path('patient-logout/', views.patient_logout_view, name='patient_logout'),
    path('patient-dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('patient/request-blood/', views.patient_make_request, name='patient_make_request'),
    path('patient/request-blood/confirmation/<int:pk>/', views.patient_request_confirmation, name='patient_request_confirmation'),
    path('patient/my-requests/', views.patient_request_history, name='patient_request_history'),
    
    # Patient Email OTP Authentication & Password Reset
    path('patient/request-otp/', views.patient_request_otp, name='patient_request_otp'),
    path('patient/verify-otp/', views.patient_verify_otp, name='patient_verify_otp'),
    path('patient/reset-password/', views.patient_reset_password, name='patient_reset_password'),
    
    # Donor Authentication & Dashboard URLs
    path('donor-login/', views.donor_login_view, name='donor_login'),
    path('donor-logout/', views.donor_logout_view, name='donor_logout'),
    path('donor-dashboard/', views.donor_dashboard, name='donor_dashboard'),
    path('donor/donate/', views.donor_donate_blood, name='donor_donate_blood'),
    path('donor/forgot-password/', views.donor_forgot_password, name='donor_forgot_password'),
    path('donor/verify-otp/', views.donor_verify_otp, name='donor_verify_otp'),
    path('donor/reset-password/', views.donor_reset_password, name='donor_reset_password'),
    
    path('logout/', views.logout_view, name='logout'),
]
