import json
from datetime import datetime

from django import forms

from accounts.models import Address

from .models import Message, Proposal, Rating


class JobDetailsForm(forms.Form):
    title = forms.CharField(
        max_length=140,
        widget=forms.TextInput(attrs={"class": "field-input", "placeholder": "Örn. Mutfak lavabosu tıkandı"}),
    )
    description = forms.CharField(
        widget=forms.Textarea(attrs={"class": "field-input", "rows": 4, "placeholder": "Ne yapılması gerektiğini detaylandır..."}),
    )
    available_dates = forms.CharField(widget=forms.HiddenInput())

    def clean_available_dates(self):
        raw = self.cleaned_data["available_dates"]
        try:
            dates = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            dates = None
        if not isinstance(dates, list) or not dates:
            raise forms.ValidationError("Lütfen en az bir müsait gün seç.")
        cleaned = []
        for value in dates:
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except (ValueError, TypeError):
                raise forms.ValidationError("Geçersiz tarih.")
            cleaned.append(value)
        return sorted(set(cleaned))


class AddressChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.get_label_display()} — {obj.full_address}"


class JobLocationForm(forms.Form):
    saved_address = AddressChoiceField(
        queryset=Address.objects.none(),
        required=False,
        widget=forms.RadioSelect,
        label="Kayıtlı Adreslerim",
    )
    custom_location = forms.CharField(
        max_length=140,
        required=False,
        widget=forms.TextInput(attrs={"class": "field-input", "placeholder": "Örn. Kadıköy, İstanbul"}),
        label="Farklı bir adres gir",
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["saved_address"].queryset = Address.objects.filter(user=user)

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("saved_address") and not cleaned.get("custom_location"):
            raise forms.ValidationError("Bir adres seç ya da yeni bir adres yaz.")
        return cleaned

    def get_location_text(self):
        address = self.cleaned_data.get("saved_address")
        if address:
            return address.full_address
        return self.cleaned_data.get("custom_location", "")


class ProposalForm(forms.ModelForm):
    proposed_date = forms.ChoiceField(required=False, widget=forms.RadioSelect, label="Hangi gün geleceksin?")

    class Meta:
        model = Proposal
        fields = ["price", "proposed_date", "proposed_time", "duration_hours", "message"]
        widgets = {
            "price": forms.NumberInput(attrs={"class": "field-input", "placeholder": "₺"}),
            "proposed_time": forms.HiddenInput(attrs={"data-time-hidden": "true"}),
            "duration_hours": forms.NumberInput(
                attrs={
                    "type": "range",
                    "min": "0.5",
                    "max": "12",
                    "step": "0.5",
                    "class": "duration-range",
                    "data-duration-slider": "true",
                }
            ),
            "message": forms.Textarea(attrs={"class": "field-input", "rows": 4, "placeholder": "Kısaca kendini ve teklifini anlat..."}),
        }

    def __init__(self, *args, job=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["proposed_time"].required = False
        self.fields["proposed_time"].initial = "09:00"
        self.fields["duration_hours"].required = False
        self.fields["duration_hours"].initial = 2
        dates = job.available_dates if job else []
        self.fields["proposed_date"].choices = [(d, d) for d in dates]

    def clean_proposed_date(self):
        return self.cleaned_data.get("proposed_date") or None

    def clean_proposed_time(self):
        return self.cleaned_data.get("proposed_time") or None


class RatingForm(forms.ModelForm):
    score = forms.ChoiceField(
        choices=[(i, i) for i in range(5, 0, -1)],
        widget=forms.RadioSelect,
        initial=5,
        label="Puan",
    )

    class Meta:
        model = Rating
        fields = ["score", "comment"]
        widgets = {
            "comment": forms.Textarea(attrs={"class": "field-input", "rows": 3, "placeholder": "Deneyiminizi paylaşın... (isteğe bağlı)"}),
        }


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        widgets = {
            "body": forms.TextInput(attrs={"class": "field-input", "placeholder": "Bir mesaj yaz..."}),
        }
