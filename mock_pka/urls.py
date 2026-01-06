"""
URL configuration for PhilHealth Mock PKA API.

API Endpoints:
- /api/status/                  - Health check (no auth)
- /api/validate-pin/            - PIN validation utility (no auth)

Module 1 - Authentication:
- /api/auth/token/              - Get access token
- /api/auth/revoke/             - Revoke access token

Module 2 - Registration Validation:
- /api/member/check/            - Check if member is registered
- /api/member/list/             - Get registered beneficiaries list
- /api/atc/validate/            - Validate ATC

Module 3 - Konsulta Reporting:
- /api/report/validate/         - Validate XML report
- /api/report/submit/           - Submit XML report
- /api/report/status/<trans>/   - Get submission status
"""
from django.urls import path
from . import views

urlpatterns = [
    # Utility endpoints (no auth required)
    path('status/', views.api_status, name='api_status'),
    path('validate-pin/', views.validate_pin, name='validate_pin'),

    # Module 1: Authentication
    path('auth/token/', views.get_token, name='get_token'),
    path('auth/revoke/', views.revoke_token, name='revoke_token'),

    # Module 2: Registration Validation
    path('member/check/', views.is_member_registered, name='is_member_registered'),
    path('member/list/', views.extract_registration_list, name='extract_registration_list'),
    path('atc/validate/', views.is_atc_valid, name='is_atc_valid'),

    # Module 3: Konsulta Reporting
    path('report/validate/', views.validate_report, name='validate_report'),
    path('report/submit/', views.submit_report, name='submit_report'),
    path('report/status/<str:transaction_no>/', views.get_submission_status, name='get_submission_status'),
]
