import json

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeDoneView, PasswordChangeView
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView

from jobs import catalog, istanbul_geo

from .forms import (
    AddressForm,
    EditProfileForm,
    ProviderCategoriesForm,
    SignUpForm,
    UstamAuthenticationForm,
    UstamPasswordChangeForm,
)
from .models import Address


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "accounts/signup.html"
    success_url = reverse_lazy("marketing:home")

    def get_initial(self):
        initial = super().get_initial()
        role = self.request.GET.get("role")
        if role in {"customer", "provider"}:
            initial["role"] = role
        return initial

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object, backend="accounts.backends.EmailOrUsernameBackend")
        return response


class UstamLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = UstamAuthenticationForm


class UstamLogoutView(LogoutView):
    pass


@login_required
def provider_categories_view(request):
    if not request.user.is_provider:
        raise PermissionDenied("Bu sayfa sadece ustalar için.")

    if request.method == "POST":
        form = ProviderCategoriesForm(request.POST)
        if form.is_valid():
            request.user.service_categories = form.cleaned_data["service_categories"]
            request.user.save(update_fields=["service_categories"])
            messages.success(request, "Hizmet kategorilerin güncellendi.")
            return redirect("accounts:provider_categories")
    else:
        form = ProviderCategoriesForm(initial={"service_categories": request.user.service_categories})

    category_icons = {c["id"]: c["icon"] for c in catalog.CATEGORIES}
    return render(
        request,
        "accounts/settings_categories.html",
        {"form": form, "category_icons": category_icons},
    )


@login_required
def provider_areas_view(request):
    if not request.user.is_provider:
        raise PermissionDenied("Bu sayfa sadece ustalar için.")

    if request.method == "POST":
        try:
            raw = json.loads(request.POST.get("service_areas_json", "{}"))
        except json.JSONDecodeError:
            raw = {}

        cleaned = {}
        if isinstance(raw, dict):
            for district, district_neighborhoods in raw.items():
                if district in istanbul_geo.DISTRICTS and isinstance(district_neighborhoods, list):
                    valid = set(istanbul_geo.DISTRICT_NEIGHBORHOODS.get(district, []))
                    cleaned[district] = [n for n in district_neighborhoods if n in valid]

        request.user.service_areas = cleaned
        request.user.save(update_fields=["service_areas"])
        messages.success(request, "Hizmet bölgelerin güncellendi.")
        return redirect("accounts:provider_areas")

    return render(
        request,
        "accounts/service_areas.html",
        {
            "districts": istanbul_geo.DISTRICTS,
            "neighborhoods": istanbul_geo.DISTRICT_NEIGHBORHOODS,
            "service_areas": request.user.service_areas,
        },
    )


@login_required
def profile_view(request):
    return render(request, "accounts/profile.html")


@login_required
def edit_profile_view(request):
    if request.method == "POST":
        form = EditProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profilin güncellendi.")
            return redirect("accounts:edit_profile")
    else:
        form = EditProfileForm(instance=request.user)
    return render(request, "accounts/edit_profile.html", {"form": form})


@login_required
def delete_account_view(request):
    if request.method == "POST":
        user = request.user
        logout(request)
        user.delete()
        messages.success(request, "Hesabın silindi.")
        return redirect("marketing:home")
    return render(request, "accounts/delete_account_confirm.html")


@login_required
def address_list_view(request):
    if not request.user.is_customer:
        raise PermissionDenied("Bu sayfa sadece müşteriler için.")
    addresses = Address.objects.filter(user=request.user)
    return render(request, "accounts/address_list.html", {"addresses": addresses})


@login_required
def address_form_view(request, pk=None):
    if not request.user.is_customer:
        raise PermissionDenied("Bu sayfa sadece müşteriler için.")

    address = get_object_or_404(Address, pk=pk, user=request.user) if pk else None

    if request.method == "POST":
        form = AddressForm(request.POST, instance=address)
        if form.is_valid():
            new_address = form.save(commit=False)
            new_address.user = request.user
            new_address.save()
            if new_address.is_default:
                Address.objects.filter(user=request.user).exclude(pk=new_address.pk).update(is_default=False)
            messages.success(request, "Adres kaydedildi.")
            return redirect("accounts:address_list")
    else:
        form = AddressForm(instance=address)

    return render(request, "accounts/address_form.html", {"form": form, "address": address})


@login_required
def address_delete_view(request, pk):
    if not request.user.is_customer:
        raise PermissionDenied("Bu sayfa sadece müşteriler için.")
    address = get_object_or_404(Address, pk=pk, user=request.user)
    if request.method == "POST":
        was_default = address.is_default
        address.delete()
        if was_default:
            next_address = Address.objects.filter(user=request.user).first()
            if next_address:
                next_address.is_default = True
                next_address.save(update_fields=["is_default"])
        messages.success(request, "Adres silindi.")
    return redirect("accounts:address_list")


@login_required
def security_view(request):
    from django.contrib.sessions.models import Session

    sessions = []
    for session in Session.objects.filter(expire_date__gte=timezone.now()):
        data = session.get_decoded()
        if str(data.get("_auth_user_id")) == str(request.user.pk):
            sessions.append(
                {
                    "session_key": session.session_key,
                    "expire_date": session.expire_date,
                    "is_current": session.session_key == request.session.session_key,
                }
            )

    return render(request, "accounts/security.html", {"sessions": sessions})


@login_required
def logout_other_sessions_view(request):
    from django.contrib.sessions.models import Session

    if request.method == "POST":
        current_key = request.session.session_key
        for session in Session.objects.filter(expire_date__gte=timezone.now()):
            data = session.get_decoded()
            if str(data.get("_auth_user_id")) == str(request.user.pk) and session.session_key != current_key:
                session.delete()
        messages.success(request, "Diğer oturumlar kapatıldı.")
    return redirect("accounts:security")


class UstamPasswordChangeView(PasswordChangeView):
    template_name = "accounts/password_change.html"
    form_class = UstamPasswordChangeForm
    success_url = reverse_lazy("accounts:password_change_done")


class UstamPasswordChangeDoneView(PasswordChangeDoneView):
    template_name = "accounts/password_change_done.html"
