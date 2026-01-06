"""
WSGI config for PhilHealth Mock API System.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'philhealth_mock.settings')

application = get_wsgi_application()
