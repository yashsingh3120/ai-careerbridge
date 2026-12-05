"""ASGI config for careerbridge project."""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "careerbridge.settings")
application = get_asgi_application()
