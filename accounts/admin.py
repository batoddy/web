from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class UstamUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Ustam", {"fields": ("role", "phone", "is_verified_usta", "is_available")}),
    )
    list_display = ("username", "email", "role", "is_verified_usta", "is_staff")
    list_filter = UserAdmin.list_filter + ("role",)
