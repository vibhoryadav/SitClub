import os

import django

os.environ.setdefault("SITCLUB_DEBUG", "1")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sitclub.settings")
django.setup()
