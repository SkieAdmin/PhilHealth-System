"""
URL configuration for PhilHealth Mock API System.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('mock_pka.urls')),
]
