from datetime import datetime
from pathlib import Path

from django import template
from django.conf import settings
from django.utils.safestring import mark_safe

register = template.Library()

_SHORT_MONTHS = [
    "", "Oca", "Şub", "Mar", "Nis", "May", "Haz",
    "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara",
]


@register.filter
def iso_date(value):
    """Format an ISO 'YYYY-MM-DD' string as '12 Tem'."""
    try:
        d = datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return value
    return f"{d.day} {_SHORT_MONTHS[d.month]}"


@register.simple_tag
def inline_svg(static_relpath):
    path = Path(settings.BASE_DIR) / "static" / static_relpath
    return mark_safe(path.read_text(encoding="utf-8"))


@register.filter
def dict_get(mapping, key):
    return mapping.get(key)

# Simple Lucide-style outline icons (stroke, 24x24 viewBox) built from basic
# primitives so they render reliably without needing exact upstream path data.
_ICON_INNER = {
    "zap": '<polygon points="13,2 4,14 11,14 10,22 20,10 13,10" />',
    "wrench": (
        '<circle cx="7" cy="7" r="3.2" />'
        '<line x1="9.3" y1="9.3" x2="18" y2="18" />'
        '<line x1="15.5" y1="15.5" x2="19.5" y2="19.5" />'
    ),
    "paint": (
        '<rect x="9" y="2" width="6" height="6" rx="1" />'
        '<rect x="6" y="8" width="12" height="6" rx="1" />'
        '<line x1="12" y1="14" x2="12" y2="21" />'
    ),
    "hammer": (
        '<rect x="3" y="3" width="7" height="4.5" rx="1" transform="rotate(-45 6.5 5.25)" />'
        '<line x1="8.5" y1="9.5" x2="18" y2="19" />'
        '<line x1="16" y1="17" x2="20" y2="21" />'
    ),
    "sparkles": (
        '<polygon points="6,3 7.3,6.7 11,8 7.3,9.3 6,13 4.7,9.3 1,8 4.7,6.7" />'
        '<polygon points="17,11 18,13.5 20.5,14.5 18,15.5 17,18 16,15.5 13.5,14.5 16,13.5" />'
    ),
    "truck": (
        '<rect x="1" y="7" width="12" height="9" rx="1" />'
        '<path d="M13 10h4l3 3v3h-7z" />'
        '<circle cx="6" cy="18.5" r="1.6" />'
        '<circle cx="16.5" cy="18.5" r="1.6" />'
    ),
}


@register.simple_tag
def category_icon(name, size=24, color="currentColor"):
    inner = _ICON_INNER.get(name, "")
    svg = (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
    )
    return mark_safe(svg)

JOB_STATUS_COLORS = {
    "open": "slate",
    "accepted": "pending",
    "active": "active",
    "completed": "completed",
    "cancelled": "slate",
}

PROPOSAL_STATUS_COLORS = {
    "pending": "proposal",
    "accepted": "active",
    "rejected": "slate",
}


@register.filter
def job_status_color(status):
    return JOB_STATUS_COLORS.get(status, "slate")


@register.filter
def proposal_status_color(status):
    return PROPOSAL_STATUS_COLORS.get(status, "slate")
