from django.db.models import Count
from django.shortcuts import render

from jobs.catalog import CATEGORIES, POPULAR_SERVICES
from jobs.models import Job
from jobs.views import get_open_jobs_for_provider

TRUST_STATS = [
    {"value": "3.300+", "label": "Doğrulanmış usta"},
    {"value": "4.8 ★", "label": "Ortalama puan"},
    {"value": "~14 dk", "label": "İlk teklif süresi"},
]

HOME_STEPS = [
    {"title": "İşini Anlat", "desc": "Ne yapılması gerektiğini birkaç cümleyle yaz, fotoğraf ekle."},
    {"title": "Tekliflerini Al", "desc": "Bölgendeki ustalar dakikalar içinde teklif göndersin."},
    {"title": "Ustanı Seç, İşi Tamamlat", "desc": "En uygun teklifi kabul et, iş bitince değerlendir."},
]

LIFECYCLE = [
    {"status": "Açık", "color": "slate", "desc": "İşin yayınlandı, ustalar teklif gönderebilir."},
    {"status": "Teklif Aşamasında", "color": "proposal", "desc": "Ustalar teklif gönderdi, mesajlaşma henüz kilitli."},
    {"status": "Kabul Edildi", "color": "pending", "desc": "Bir teklifi kabul ettin, mesajlaşma ve arama açıldı."},
    {"status": "Aktif", "color": "active", "desc": "İş devam ediyor, bu ilana gelen diğer teklifler reddedildi."},
    {"status": "Tamamlandı", "color": "completed", "desc": "İşi onayladın, sıra ustanı değerlendirmede."},
]

PROVIDER_BENEFITS = [
    {"title": "Sıfır Komisyon", "desc": "Kazandığın işin tamamı sende kalır. Ustam iş üzerinden kesinti yapmaz."},
    {"title": "Sınırsız İş Alma", "desc": "Tek bir işle sınırlı kalmazsın; tarihleri çakışmadığı sürece aynı anda birden fazla iş alabilirsin."},
    {"title": "Takvimini Sen Yönetirsin", "desc": "Kabul ettiğin işler Takvim sekmende toplanır, çakışan tarihli işlere otomatik olarak teklif veremezsin."},
    {"title": "Usta Rozeti", "desc": "Doğrulanmış ustalara özel rozet, müşteri güvenini artırır."},
]

CONTACT_CHANNELS = [
    {"label": "E-posta", "value": "destek@ustam.app"},
    {"label": "Telefon", "value": "0850 000 00 00"},
    {"label": "WhatsApp", "value": "0532 000 00 00"},
]


def home(request):
    user = request.user
    if user.is_authenticated and user.is_customer:
        jobs = Job.objects.filter(customer=user).annotate(proposal_count=Count("proposals"))
        active_job = jobs.filter(status__in=[Job.Status.ACCEPTED, Job.Status.ACTIVE]).first()
        return render(
            request,
            "marketing/home_customer.html",
            {
                "categories": CATEGORIES,
                "active_job": active_job,
                "recent_jobs": jobs[:5],
            },
        )
    if user.is_authenticated and user.is_provider:
        open_jobs = get_open_jobs_for_provider(user)
        active_jobs = Job.objects.filter(
            provider=user, status__in=[Job.Status.ACCEPTED, Job.Status.ACTIVE]
        )
        return render(
            request,
            "marketing/home_provider.html",
            {
                "open_jobs": open_jobs[:5],
                "active_jobs": active_jobs,
            },
        )
    return render(
        request,
        "marketing/home.html",
        {
            "categories": CATEGORIES,
            "popular_services": POPULAR_SERVICES,
            "trust_stats": TRUST_STATS,
            "steps": HOME_STEPS,
        },
    )


def nasil_calisir(request):
    return render(request, "marketing/nasil_calisir.html", {"lifecycle": LIFECYCLE})


def ustalar_icin(request):
    return render(request, "marketing/ustalar_icin.html", {"benefits": PROVIDER_BENEFITS})


def iletisim(request):
    return render(request, "marketing/iletisim.html", {"channels": CONTACT_CHANNELS})
