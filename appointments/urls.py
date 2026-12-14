from django.urls import path

from . import views

app_name = 'appointments'

urlpatterns = [
    # Painel administrativo
    path('painel/', views.dashboard, name='dashboard'),

    # Estabelecimento
    path(
        'painel/estabelecimento/novo/',
        views.establishment_create,
        name='establishment_create',
    ),
    # Profissionais
    path(
        'painel/profissionais/<int:professional_id>/',
        views.professional_details,
        name='professional_details',
    ),
]