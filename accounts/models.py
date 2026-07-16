from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Müşteri"
        PROVIDER = "provider", "Usta"

    role = models.CharField(max_length=20, choices=Role.choices)
    phone = models.CharField(max_length=20, blank=True)

    is_verified_usta = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)

    service_categories = models.JSONField(default=list, blank=True)
    service_areas = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return self.username

    @property
    def is_customer(self):
        return self.role == self.Role.CUSTOMER

    @property
    def is_provider(self):
        return self.role == self.Role.PROVIDER

    @property
    def display_name(self):
        """Masked identity: 'Ad S.' when available, else the username.

        Used anywhere a provider/customer is shown to their counterpart
        before a job is completed — never expose the raw account handle,
        which could be a real name or business name.
        """
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name[0]}."
        if self.first_name:
            return self.first_name
        return self.username


class Address(models.Model):
    LABEL_CHOICES = [
        ("ev", "Ev"),
        ("is", "İş"),
        ("diger", "Diğer"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=10, choices=LABEL_CHOICES, default="ev")
    district = models.CharField(max_length=60)
    neighborhood = models.CharField(max_length=80, blank=True)
    street = models.CharField(max_length=140, blank=True)
    building_no = models.CharField(max_length=20, blank=True)
    apartment_no = models.CharField(max_length=20, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_default", "-created_at"]

    def __str__(self):
        return f"{self.get_label_display()} — {self.district}"

    @property
    def full_address(self):
        parts = [self.district]
        if self.neighborhood:
            parts.append(self.neighborhood)
        if self.street:
            parts.append(self.street)
        line = ", ".join(parts)
        tail = []
        if self.building_no:
            tail.append(f"No:{self.building_no}")
        if self.apartment_no:
            tail.append(f"D:{self.apartment_no}")
        if tail:
            line += " " + "/".join(tail)
        return line
