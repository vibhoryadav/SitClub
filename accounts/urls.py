from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views
from .forms import SignInForm

urlpatterns = [
    path("sign-up/", views.sign_up, name="sign-up"),
    path("sign-in/", LoginView.as_view(
        template_name="accounts/form.html", authentication_form=SignInForm,
        extra_context={"title": "Sign in"}, redirect_authenticated_user=True,
    ), name="sign-in"),
    path("sign-out/", LogoutView.as_view(), name="sign-out"),
    path("account/", views.account, name="account"),
    path("account/password/", views.ChangePassword.as_view(), name="change-password"),
    path("account/delete/", views.delete_account, name="delete-account"),
]
