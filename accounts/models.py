from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models.functions import Lower

RESERVED_NAMES = {"account", "admin", "api", "git", "help", "login", "logout",
                  "root", "settings", "sign-in", "sign-out", "sign-up", "static",
                  "support", "sitclub"}


def reject_reserved_name(value):
    if value.lower() in RESERVED_NAMES:
        raise ValidationError("This username is reserved.")


class User(AbstractUser):
    username = models.CharField(
        max_length=39, unique=True,
        validators=[
            RegexValidator(r"\A[a-z0-9-]{3,39}\Z", "Use 3 to 39 lowercase letters, numbers or hyphens."),
            reject_reserved_name,
        ],
    )
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    adult_declared_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("username"), name="accounts_username_casefold_unique"),
        ]
