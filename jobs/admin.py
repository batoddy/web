from django.contrib import admin

from .models import Job, Message, Proposal, Rating


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "customer", "provider", "category", "status", "created_at")
    list_filter = ("status", "category")
    search_fields = ("title", "description")


@admin.register(Proposal)
class ProposalAdmin(admin.ModelAdmin):
    list_display = ("job", "provider", "price", "status", "created_at")
    list_filter = ("status",)


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("job", "sender", "created_at")


@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ("job", "provider", "score", "created_at")
