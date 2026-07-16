from django.urls import path

from . import views

app_name = "marketing"

urlpatterns = [
    path("", views.home, name="home"),
    path("nasil-calisir/", views.nasil_calisir, name="nasil_calisir"),
    path("ustalar-icin/", views.ustalar_icin, name="ustalar_icin"),
    path("iletisim/", views.iletisim, name="iletisim"),
]
