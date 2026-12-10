from django.http import HttpResponse


def placeholder(request, view_name):
    return HttpResponse(f"{view_name} - implementação pendente")


def dashboard(request):
    return placeholder(request, 'Dashboard')


def establishment_detail(request):
    return placeholder(request, 'Estabelecimento')


def unit_list(request):
    return placeholder(request, 'Lista de unidades')


def unit_create(request):
    return placeholder(request, 'Criar unidade')


def professional_list(request):
    return placeholder(request, 'Lista de profissionais')


def professional_create(request):
    return placeholder(request, 'Criar profissional')


def service_list(request):
    return placeholder(request, 'Lista de serviços')


def service_create(request):
    return placeholder(request, 'Criar serviço')


def agenda(request):
    return placeholder(request, 'Agenda')


def public_establishment(request, establishment_slug):
    return placeholder(request, f'Estabelecimento público: {establishment_slug}')


def public_booking(request, establishment_slug, unit_id):
    return placeholder(
        request,
        f'Agendamento público: {establishment_slug} / unidade {unit_id}',
    )