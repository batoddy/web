from django.urls import path

from . import views

app_name = "jobs"

urlpatterns = [
    path("ilan-ver/", views.wizard_category, name="wizard_category"),
    path("ilan-ver/hizmet-turu/", views.wizard_subcategory, name="wizard_subcategory"),
    path("ilan-ver/detay/", views.wizard_service, name="wizard_service"),
    path("ilan-ver/bilgiler/", views.wizard_details, name="wizard_details"),
    path("ilan-ver/konum/", views.wizard_location, name="wizard_location"),
    path("ilan-ver/basarili/<int:pk>/", views.wizard_success, name="wizard_success"),
    path("ilanlarim/", views.job_list_mine, name="job_list_mine"),
    path("is-firsatlari/", views.job_list_open, name="job_list_open"),
    path("tekliflerim/", views.proposal_list_mine, name="proposal_list_mine"),
    path("takvim/", views.provider_calendar, name="provider_calendar"),
    path("ilan/<int:pk>/", views.job_detail, name="job_detail"),
    path("ilan/<int:pk>/teklif-ver/", views.proposal_create, name="proposal_create"),
    path("ilan/<int:pk>/tamamla/", views.job_complete, name="job_complete"),
    path("ilan/<int:pk>/iptal/", views.job_cancel, name="job_cancel"),
    path("ilan/<int:pk>/degerlendir/", views.rating_create, name="rating_create"),
    path("ilan/<int:pk>/mesaj/", views.message_send, name="message_send"),
    path("teklif/<int:pk>/kabul-et/", views.proposal_accept, name="proposal_accept"),
]
