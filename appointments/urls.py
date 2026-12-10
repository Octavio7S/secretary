from django.urls import path

from . import views

app_name = 'appointments'

urlpatterns = [
    # Painel administrativo
    path('painel/', views.dashboard, name='dashboard'),

    # Estabelecimento
    path(
        'painel/estabelecimento/',
        views.establishment_detail,
        name='establishment_detail',
    ),

    # Unidades
    path('painel/unidades/', views.unit_list, name='unit_list'),
    path('painel/unidades/nova/', views.unit_create, name='unit_create'),

    # Profissionais
    path(
        'painel/profissionais/',
        views.professional_list,
        name='professional_list', 
    ),
    path(
        'painel/profissionais/novo/',
        views.professional_create,
        name='professional_create',
    ),

    # Serviços
    path('painel/servicos/', views.service_list, name='service_list'),
    path('painel/servicos/novo/', views.service_create, name='service_create'),

    # Agenda
    path('painel/agenda/', views.agenda, name='agenda'),

    # Agendamento público
    path(
        'agendar/<slug:establishment_slug>/',
        views.public_establishment,
        name='public_establishment',
    ),
    path(
        'agendar/<slug:establishment_slug>/unidade/<int:unit_id>/',
        views.public_booking,
        name='public_booking',
    ),
]