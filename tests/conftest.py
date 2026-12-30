import os

import django

os.environ.setdefault("SITCLUB_DEBUG", "1")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sitclub.settings")
django.setup()


import pytest
from django.test.utils import setup_databases, teardown_databases


@pytest.fixture(scope="session", autouse=True)
def test_database():
    databases = setup_databases(verbosity=0, interactive=False)
    try:
        yield
    finally:
        teardown_databases(databases, verbosity=0)
