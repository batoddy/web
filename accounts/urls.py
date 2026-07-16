from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("kayit/", views.SignUpView.as_view(), name="signup"),
    path("giris/", views.UstamLoginView.as_view(), name="login"),
    path("cikis/", views.UstamLogoutView.as_view(), name="logout"),
    path("ayarlar/kategoriler/", views.provider_categories_view, name="provider_categories"),
    path("ayarlar/bolgeler/", views.provider_areas_view, name="provider_areas"),
    path("profil/", views.profile_view, name="profile"),
    path("profil/duzenle/", views.edit_profile_view, name="edit_profile"),
    path("profil/sil/", views.delete_account_view, name="delete_account"),
    path("profil/adresler/", views.address_list_view, name="address_list"),
    path("profil/adresler/ekle/", views.address_form_view, name="address_create"),
    path("profil/adresler/<int:pk>/duzenle/", views.address_form_view, name="address_update"),
    path("profil/adresler/<int:pk>/sil/", views.address_delete_view, name="address_delete"),
    path("profil/guvenlik/", views.security_view, name="security"),
    path("profil/guvenlik/oturumlari-kapat/", views.logout_other_sessions_view, name="logout_other_sessions"),
    path("profil/guvenlik/sifre-degistir/", views.UstamPasswordChangeView.as_view(), name="password_change"),
    path(
        "profil/guvenlik/sifre-degistirildi/",
        views.UstamPasswordChangeDoneView.as_view(),
        name="password_change_done",
    ),
]
