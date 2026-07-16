import calendar as calendar_module
from datetime import timedelta

from accounts.models import Address
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from . import catalog, services
from .forms import JobDetailsForm, JobLocationForm, MessageForm, ProposalForm, RatingForm
from .models import Job, Proposal, Rating
from .services import ScheduleConflictError

WIZARD_SESSION_KEY = "job_wizard"


def _require_customer(user):
    if not user.is_customer:
        raise PermissionDenied("Bu sayfa sadece müşteriler için.")


def _require_provider(user):
    if not user.is_provider:
        raise PermissionDenied("Bu sayfa sadece ustalar için.")


def get_open_jobs_for_provider(user):
    """Open jobs matching a provider's chosen categories/areas (or all open
    jobs if they haven't set preferences yet), excluding jobs they already
    proposed on."""
    proposed_job_ids = Proposal.objects.filter(provider=user).values_list("job_id", flat=True)
    jobs = Job.objects.filter(status=Job.Status.OPEN).exclude(pk__in=proposed_job_ids)

    if user.service_categories:
        jobs = jobs.filter(category__in=user.service_categories)

    if user.service_areas:
        area_filter = Q()
        for district in user.service_areas:
            area_filter |= Q(location__icontains=district)
        jobs = jobs.filter(area_filter)

    return jobs


@login_required
def wizard_category(request):
    _require_customer(request.user)
    request.session[WIZARD_SESSION_KEY] = {}
    if request.method == "POST":
        cat_id = request.POST.get("cat")
        if catalog.get_category(cat_id):
            request.session[WIZARD_SESSION_KEY] = {"cat": cat_id}
            request.session.modified = True
            return redirect("jobs:wizard_subcategory")
    return render(
        request,
        "jobs/wizard_category.html",
        {
            "categories": catalog.CATEGORIES,
            "step": 1,
            "step_label": "Kategori seç",
            "back_url": reverse("jobs:job_list_mine"),
        },
    )


@login_required
def wizard_subcategory(request):
    _require_customer(request.user)
    wizard = request.session.get(WIZARD_SESSION_KEY) or {}
    category = catalog.get_category(wizard.get("cat"))
    if not category:
        return redirect("jobs:wizard_category")

    if request.method == "POST":
        raw = request.POST.get("sub_index", "")
        if raw == "other":
            wizard["sub_index"] = "other"
            wizard["service"] = ""
            request.session[WIZARD_SESSION_KEY] = wizard
            request.session.modified = True
            return redirect("jobs:wizard_details")

        try:
            sub_index = int(raw)
        except ValueError:
            sub_index = -1
        if 0 <= sub_index < len(category["subs"]):
            wizard["sub_index"] = sub_index
            request.session[WIZARD_SESSION_KEY] = wizard
            request.session.modified = True
            return redirect("jobs:wizard_service")

    return render(
        request,
        "jobs/wizard_subcategory.html",
        {
            "category": category,
            "step": 2,
            "step_label": "Hizmet türü",
            "back_url": reverse("jobs:wizard_category"),
        },
    )


@login_required
def wizard_service(request):
    _require_customer(request.user)
    wizard = request.session.get(WIZARD_SESSION_KEY) or {}
    category = catalog.get_category(wizard.get("cat"))
    subcategory = catalog.get_subcategory(wizard.get("cat"), wizard.get("sub_index", -1))
    if not category or subcategory is None:
        return redirect("jobs:wizard_category")

    if request.method == "POST":
        service = request.POST.get("service")
        if service in subcategory["services"]:
            wizard["service"] = service
            request.session[WIZARD_SESSION_KEY] = wizard
            request.session.modified = True
            return redirect("jobs:wizard_details")

    return render(
        request,
        "jobs/wizard_service.html",
        {
            "category": category,
            "subcategory": subcategory,
            "step": 3,
            "step_label": "İşlem detayı",
            "back_url": reverse("jobs:wizard_subcategory"),
        },
    )


@login_required
def wizard_details(request):
    _require_customer(request.user)
    wizard = request.session.get(WIZARD_SESSION_KEY) or {}
    category = catalog.get_category(wizard.get("cat"))
    if not category or "service" not in wizard:
        return redirect("jobs:wizard_category")

    if request.method == "POST":
        form = JobDetailsForm(request.POST)
        if form.is_valid():
            wizard["title"] = form.cleaned_data["title"]
            wizard["description"] = form.cleaned_data["description"]
            wizard["available_dates"] = form.cleaned_data["available_dates"]
            request.session[WIZARD_SESSION_KEY] = wizard
            request.session.modified = True
            return redirect("jobs:wizard_location")
    else:
        form = JobDetailsForm(initial={"title": wizard.get("service", "")})

    return render(
        request,
        "jobs/wizard_details.html",
        {
            "category": category,
            "form": form,
            "step": 4,
            "step_label": "İlan bilgileri",
            "back_url": reverse("jobs:wizard_service"),
        },
    )


@login_required
def wizard_location(request):
    _require_customer(request.user)
    wizard = request.session.get(WIZARD_SESSION_KEY) or {}
    category = catalog.get_category(wizard.get("cat"))
    if not category or "title" not in wizard:
        return redirect("jobs:wizard_category")

    if request.method == "POST":
        form = JobLocationForm(request.POST, user=request.user)
        if form.is_valid():
            job = Job.objects.create(
                customer=request.user,
                title=wizard["title"],
                description=wizard["description"],
                category=wizard["cat"],
                subcategory=catalog.get_subcategory(wizard["cat"], wizard.get("sub_index", -1))["label"],
                location=form.get_location_text(),
                available_dates=wizard.get("available_dates") or [],
            )
            del request.session[WIZARD_SESSION_KEY]
            return redirect("jobs:wizard_success", pk=job.pk)
    else:
        form = JobLocationForm(user=request.user)

    return render(
        request,
        "jobs/wizard_location.html",
        {
            "category": category,
            "form": form,
            "addresses": Address.objects.filter(user=request.user),
            "step": 5,
            "step_label": "Konum",
            "back_url": reverse("jobs:wizard_details"),
        },
    )


@login_required
def wizard_success(request, pk):
    job = get_object_or_404(Job, pk=pk, customer=request.user)
    return render(request, "jobs/wizard_success.html", {"job": job})


@login_required
def job_list_mine(request):
    _require_customer(request.user)
    jobs = Job.objects.filter(customer=request.user).annotate(
        proposal_count=Count("proposals")
    )
    active_job = jobs.filter(status__in=[Job.Status.ACCEPTED, Job.Status.ACTIVE]).first()
    return render(
        request, "jobs/job_list_mine.html", {"jobs": jobs, "active_job": active_job}
    )


@login_required
def job_list_open(request):
    _require_provider(request.user)
    jobs = get_open_jobs_for_provider(request.user)
    return render(request, "jobs/job_list_open.html", {"jobs": jobs})


@login_required
def proposal_list_mine(request):
    _require_provider(request.user)
    proposals = Proposal.objects.filter(provider=request.user).select_related("job")
    return render(request, "jobs/proposal_list_mine.html", {"proposals": proposals})


@login_required
def job_detail(request, pk):
    job = get_object_or_404(Job, pk=pk)
    user = request.user

    is_owner = job.customer_id == user.id
    my_proposal = job.proposals.filter(provider=user).first() if user.is_provider else None

    if not is_owner and my_proposal is None and user.is_provider and job.status != Job.Status.OPEN:
        raise PermissionDenied

    has_conflict = (
        user.is_provider and my_proposal is None and services.has_schedule_conflict(user, job)
    )
    proposal_form = None
    if user.is_provider and my_proposal is None and job.status == Job.Status.OPEN and not has_conflict:
        proposal_form = ProposalForm(job=job)

    can_message = job.status in (Job.Status.ACCEPTED, Job.Status.ACTIVE, Job.Status.COMPLETED) and (
        is_owner or (my_proposal and my_proposal.status == Proposal.Status.ACCEPTED)
    )
    message_form = MessageForm() if can_message else None
    thread = job.messages.select_related("sender") if can_message else None

    has_rating = Rating.objects.filter(job=job).exists()
    rating_form = (
        RatingForm()
        if is_owner and job.status == Job.Status.COMPLETED and not has_rating
        else None
    )

    context = {
        "job": job,
        "is_owner": is_owner,
        "my_proposal": my_proposal,
        "proposals": job.proposals.select_related("provider") if is_owner else None,
        "proposal_form": proposal_form,
        "has_conflict": has_conflict,
        "can_message": can_message,
        "message_form": message_form,
        "thread": thread,
        "has_rating": has_rating,
        "rating": Rating.objects.filter(job=job).first(),
        "rating_form": rating_form,
    }
    return render(request, "jobs/job_detail.html", context)


@login_required
@require_POST
def proposal_create(request, pk):
    _require_provider(request.user)
    job = get_object_or_404(Job, pk=pk, status=Job.Status.OPEN)
    if job.proposals.filter(provider=request.user).exists():
        messages.error(request, "Bu işe zaten teklif verdin.")
        return redirect("jobs:job_detail", pk=job.pk)
    if services.has_schedule_conflict(request.user, job):
        messages.error(request, "Bu tarihlerde çakışan başka bir işin olduğu için teklif veremezsin.")
        return redirect("jobs:job_detail", pk=job.pk)

    form = ProposalForm(request.POST, job=job)
    if form.is_valid():
        proposal = form.save(commit=False)
        proposal.job = job
        proposal.provider = request.user
        proposal.save()
        messages.success(request, "Teklifin gönderildi.")
    else:
        messages.error(request, "Teklif gönderilemedi, bilgileri kontrol et.")
    return redirect("jobs:job_detail", pk=job.pk)


@login_required
@require_POST
def proposal_accept(request, pk):
    proposal = get_object_or_404(Proposal, pk=pk)
    job = proposal.job
    if job.customer_id != request.user.id:
        raise PermissionDenied
    if job.status != Job.Status.OPEN:
        messages.error(request, "Bu iş için zaten bir teklif kabul edilmiş.")
        return redirect("jobs:job_detail", pk=job.pk)

    try:
        services.accept_proposal(proposal)
    except ScheduleConflictError:
        messages.error(request, "Bu ustanın seçilen tarihlerde çakışan başka bir işi var, teklif kabul edilemedi.")
        return redirect("jobs:job_detail", pk=job.pk)

    messages.success(request, "Teklif kabul edildi. Mesajlaşma ve arama şimdi açık.")
    return redirect("jobs:job_detail", pk=job.pk)


@login_required
@require_POST
def job_complete(request, pk):
    job = get_object_or_404(Job, pk=pk, customer=request.user)
    if job.status != Job.Status.ACTIVE:
        raise PermissionDenied
    services.complete_job(job)
    messages.success(request, "İş tamamlandı olarak işaretlendi. Ustanı değerlendirmeyi unutma.")
    return redirect("jobs:job_detail", pk=job.pk)


@login_required
@require_POST
def job_cancel(request, pk):
    job = get_object_or_404(Job, pk=pk, customer=request.user)
    if job.status not in (Job.Status.OPEN, Job.Status.ACCEPTED, Job.Status.ACTIVE):
        raise PermissionDenied
    services.cancel_job(job)
    messages.success(request, "İş iptal edildi.")
    return redirect("jobs:job_detail", pk=job.pk)


@login_required
def rating_create(request, pk):
    job = get_object_or_404(Job, pk=pk, customer=request.user, status=Job.Status.COMPLETED)
    if Rating.objects.filter(job=job).exists():
        return redirect("jobs:job_detail", pk=job.pk)

    if request.method == "POST":
        form = RatingForm(request.POST)
        if form.is_valid():
            rating = form.save(commit=False)
            rating.job = job
            rating.customer = request.user
            rating.provider = job.provider
            rating.save()
            messages.success(request, "Değerlendirmen için teşekkürler.")
            return redirect("jobs:job_detail", pk=job.pk)
    else:
        form = RatingForm()
    return render(request, "jobs/rating_form.html", {"form": form, "job": job})


@login_required
@require_POST
def message_send(request, pk):
    job = get_object_or_404(Job, pk=pk)
    user = request.user
    is_owner = job.customer_id == user.id
    is_accepted_provider = job.provider_id == user.id
    if not (is_owner or is_accepted_provider):
        raise PermissionDenied
    if job.status not in (Job.Status.ACCEPTED, Job.Status.ACTIVE, Job.Status.COMPLETED):
        raise PermissionDenied

    form = MessageForm(request.POST)
    if form.is_valid():
        message = form.save(commit=False)
        message.job = job
        message.sender = user
        message.save()
    return redirect("jobs:job_detail", pk=job.pk)


TURKISH_MONTHS = [
    "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
]


@login_required
def provider_calendar(request):
    _require_provider(request.user)
    user = request.user
    view = request.GET.get("view", "month")
    if view not in ("month", "week"):
        view = "month"

    today = timezone.localdate()

    month_param = request.GET.get("month")
    year, month = today.year, today.month
    if month_param:
        try:
            year, month = (int(part) for part in month_param.split("-"))
        except (ValueError, TypeError):
            year, month = today.year, today.month

    day_param = request.GET.get("day")
    selected_day = today
    if day_param:
        try:
            d_year, d_month, d_day = (int(part) for part in day_param.split("-"))
            selected_day = timezone.datetime(d_year, d_month, d_day).date()
        except (ValueError, TypeError):
            selected_day = today
        if not month_param:
            year, month = selected_day.year, selected_day.month

    jobs = Job.objects.filter(
        provider=user, status__in=[Job.Status.ACCEPTED, Job.Status.ACTIVE, Job.Status.COMPLETED]
    ).select_related("customer")

    jobs_by_date = {}
    undated_jobs = []
    for job in jobs:
        if job.available_dates:
            for date_str in job.available_dates:
                jobs_by_date.setdefault(date_str, []).append(job)
        elif job.status in (Job.Status.ACCEPTED, Job.Status.ACTIVE):
            undated_jobs.append(job)

    month_weeks = None
    week_days = None
    prev_month = None
    next_month = None
    prev_week = None
    next_week = None

    if view == "month":
        cal = calendar_module.Calendar(firstweekday=0)
        month_weeks = [
            [
                {
                    "date": d,
                    "in_month": d.month == month,
                    "is_today": d == today,
                    "jobs": jobs_by_date.get(d.isoformat(), []),
                }
                for d in week
            ]
            for week in cal.monthdatescalendar(year, month)
        ]
        prev_month = f"{year - 1}-12" if month == 1 else f"{year}-{month - 1:02d}"
        next_month = f"{year + 1}-01" if month == 12 else f"{year}-{month + 1:02d}"
    else:
        week_start = selected_day - timedelta(days=selected_day.weekday())
        week_days = [
            {
                "date": week_start + timedelta(days=i),
                "is_today": (week_start + timedelta(days=i)) == today,
                "jobs": jobs_by_date.get((week_start + timedelta(days=i)).isoformat(), []),
            }
            for i in range(7)
        ]
        prev_week = (week_start - timedelta(days=7)).isoformat()
        next_week = (week_start + timedelta(days=7)).isoformat()

    agenda_dates = sorted(jobs_by_date.keys())
    agenda = [
        {"date": d, "jobs": jobs_by_date[d]}
        for d in agenda_dates
        if d >= today.isoformat()
    ]

    return render(
        request,
        "jobs/provider_calendar.html",
        {
            "view": view,
            "selected_day": selected_day,
            "month_weeks": month_weeks,
            "week_days": week_days,
            "agenda": agenda,
            "undated_jobs": undated_jobs,
            "month_label": f"{TURKISH_MONTHS[month]} {year}",
            "prev_month": prev_month,
            "next_month": next_month,
            "prev_week": prev_week,
            "next_week": next_week,
        },
    )
