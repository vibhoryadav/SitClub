from django import forms
from django.core.validators import MaxLengthValidator
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from .models import User


MAX_PASSWORD_LENGTH = 1024


def limit_password_fields(form, *names):
    for name in names:
        field = form.fields[name]
        field.validators.append(MaxLengthValidator(MAX_PASSWORD_LENGTH))
        field.widget.attrs["maxlength"] = MAX_PASSWORD_LENGTH


class SignUpForm(UserCreationForm):
    terms = forms.BooleanField(label="I accept the SitClub terms of use.")
    adult = forms.BooleanField(label="I confirm that I am at least 18 years old.")

    class Meta:
        model = User
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.pop("autofocus", None)
        limit_password_fields(self, "password1", "password2")

    def clean_username(self):
        username = self.cleaned_data["username"].lower()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already in use.")
        return username


class SignInForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.pop("autofocus", None)
        limit_password_fields(self, "password")

    def clean_username(self):
        return self.cleaned_data["username"].lower()


class DeleteAccountForm(forms.Form):
    password = forms.CharField(label="Current password", widget=forms.PasswordInput, max_length=MAX_PASSWORD_LENGTH)


class AccessiblePasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].widget.attrs.pop("autofocus", None)
        limit_password_fields(self, "old_password", "new_password1", "new_password2")
