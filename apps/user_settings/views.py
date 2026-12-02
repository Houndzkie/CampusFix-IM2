from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import redirect, render

from .models import UserSettings


@login_required(login_url="login:login")
def settings_view(request):
    """Settings feature: view and update the logged-in user's preferences."""
    settings_obj, _ = UserSettings.objects.get_or_create(user=request.user)
    password_form = PasswordChangeForm(request.user)

    if request.method == "POST":
        if "change_password" in request.POST:
            password_form = PasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Your password has been changed successfully.")
                return redirect("user_settings:settings")
        else:
            settings_obj.email_notifications = request.POST.get("email_notifications") == "on"
            settings_obj.save()
            messages.success(request, "Settings updated successfully.")
            return redirect("user_settings:settings")

    return render(request, "user_settings/settings.html", {
        "settings_obj": settings_obj,
        "password_form": password_form,
    })
