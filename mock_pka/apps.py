from django.apps import AppConfig


class MockPkaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'mock_pka'
    verbose_name = 'PhilHealth Mock PKA'
