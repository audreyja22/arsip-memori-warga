from django.urls import path

from . import views

urlpatterns = [
    path('', views.daftar_arsip, name='daftar_arsip'),
    path('prinsip/', views.prinsip, name='prinsip'),
    path('arsip/<int:pk>/', views.detail_arsip, name='detail_arsip'),
    path('unggah/', views.unggah_arsip, name='unggah_arsip'),
    path('arsip-saya/', views.arsip_saya, name='arsip_saya'),
    path('daftar-akun/', views.registrasi, name='registrasi'),
    path('arsip-saya/<int:pk>/tarik/', views.tarik_arsip_saya, name='tarik_arsip_saya'),
    path('izin/', views.kode_izin, name='kode_izin'),
    path('izin/<str:kode>/', views.kelola_izin, name='kelola_izin'),
]