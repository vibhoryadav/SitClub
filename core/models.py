from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .policies import COOKIE_DRAFT, PRIVACY_DRAFT, REFUND_DRAFT, TERMS_DRAFT


class SiteSettings(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    signups_open = models.BooleanField(default=True)
    repository_limit_mib = models.PositiveIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(102400)],
        verbose_name="Repository storage limit (MiB)",
        help_text="Leave blank to use the default. Applies when accepting pushes.",
    )
    operator_name = models.CharField(max_length=160, blank=True, verbose_name="Operator legal name")
    operator_contact = models.EmailField(blank=True, verbose_name="Operator contact email")
    operator_address = models.TextField(max_length=1000, blank=True)
    privacy_policy = models.TextField(max_length=20_000, default=PRIVACY_DRAFT)
    terms_policy = models.TextField(max_length=20_000, default=TERMS_DRAFT)
    cookie_policy = models.TextField(max_length=20_000, default=COOKIE_DRAFT)
    refund_policy = models.TextField(max_length=20_000, default=REFUND_DRAFT)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(pk=1), name="one_site_settings_row")]

    @classmethod
    def current(cls):
        return cls.objects.filter(pk=1).first() or cls()

    @property
    def operator_configured(self):
        return all(value.strip() for value in (self.operator_name, self.operator_contact, self.operator_address))

    @property
    def storage_limit_bytes(self):
        if self.repository_limit_mib is None:
            return settings.GIT_STORAGE_LIMIT
        return self.repository_limit_mib * 1024 * 1024
