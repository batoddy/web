from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from jobs.catalog import CATEGORY_CHOICES
from jobs.istanbul_geo import DISTRICTS

from .models import Address, User


class SignUpForm(UserCreationForm):
    role = forms.ChoiceField(
        choices=User.Role.choices,
        widget=forms.RadioSelect,
        label="Hesap türü",
    )
    first_name = forms.CharField(label="Ad", max_length=150, required=True)
    last_name = forms.CharField(label="Soyad", max_length=150, required=True)

    class Meta:
        model = User
        fields = ("first_name", "last_name", "username", "email", "role", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if field.widget.__class__.__name__ != "RadioSelect":
                field.widget.attrs.setdefault("class", "field-input")


class ProviderCategoriesForm(forms.Form):
    service_categories = forms.MultipleChoiceField(
        choices=CATEGORY_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label="Hizmet Kategorilerim",
    )


class EditProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "field-input")


class AddressForm(forms.ModelForm):
    district = forms.ChoiceField(choices=[(d, d) for d in DISTRICTS], label="İlçe")

    class Meta:
        model = Address
        fields = ("label", "district", "neighborhood", "street", "building_no", "apartment_no", "is_default")
        widgets = {
            "label": forms.RadioSelect,
            "neighborhood": forms.TextInput(attrs={"class": "field-input", "placeholder": "Örn. Bulgurlu"}),
            "street": forms.TextInput(attrs={"class": "field-input", "placeholder": "Sokak / Cadde"}),
            "building_no": forms.TextInput(attrs={"class": "field-input"}),
            "apartment_no": forms.TextInput(attrs={"class": "field-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["district"].widget.attrs.setdefault("class", "field-input")


class UstamPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "field-input")


class UstamAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="E-posta",
        widget=forms.TextInput(attrs={"autofocus": True, "placeholder": "ornek@mail.com"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "field-input")
