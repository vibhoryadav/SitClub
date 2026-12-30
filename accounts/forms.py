from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class SignUpForm(UserCreationForm):
    terms = forms.BooleanField(label="I accept the SitClub terms of use.")
    adult = forms.BooleanField(label="I confirm that I am at least 18 years old.")

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_username(self):
        username = self.cleaned_data["username"].lower()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("This username is already in use.")
        return username


class SignInForm(AuthenticationForm):
    def clean_username(self):
        return self.cleaned_data["username"].lower()


class DeleteAccountForm(forms.Form):
    password = forms.CharField(label="Current password", widget=forms.PasswordInput)
