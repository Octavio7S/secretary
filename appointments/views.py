from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import redirect, render

from .forms import EstablishmentForm
from .models import (
    EstablishmentMembership,
    EstablishmentProfessional,
    UnitProfessional,
)


# ==========================================
# PAINEL
# ==========================================

@login_required
def dashboard(request):
    memberships = (
        EstablishmentMembership.objects
        .filter(
            user=request.user,
            is_active=True,
        )
        .select_related('establishment')
    )

    authorized_establishment_ids = memberships.values_list(
        'establishment_id',
        flat=True,
    )

    establishments = [membership.establishment for membership in memberships]

    professionals = (
        EstablishmentProfessional.objects
        .filter(
            establishment_id__in=authorized_establishment_ids,
            is_active=True,
        )
        .select_related('professional', 'establishment')
        .order_by('professional__first_name', 'professional__last_name')
    )

    return render(request, 'appointments/dashboard.html', {
        'memberships': memberships,
        'establishments': establishments,
        'professionals': professionals,
    })


# ==========================================
# ESTABELECIMENTOS
# ==========================================

@login_required
def establishment_create(request):
    if request.method == 'POST':
        form = EstablishmentForm(request.POST)

        if form.is_valid():
            try:
                with transaction.atomic():
                    establishment = form.save(commit=False)
                    establishment.created_by = request.user
                    establishment.save()

                    EstablishmentMembership.objects.create(
                        establishment=establishment,
                        user=request.user,
                        role='owner',
                        is_active=True,
                    )

            except (IntegrityError, ValidationError):
                messages.error(
                    request,
                    'Não foi possível criar o estabelecimento e o vínculo.',
                )

            else:
                messages.success(
                    request,
                    'Estabelecimento criado com sucesso.',
                )
                return redirect('appointments:dashboard')

    else:
        form = EstablishmentForm()

    return render(
        request,
        'appointments/establishment_form.html',
        {'form': form},
    )


# =========================================
# PROFISSIONAIS
# =========================================

@login_required
def professional_details(request, professional_id):
    authorized_establishment_ids = EstablishmentMembership.objects.filter(
        user=request.user,
        is_active=True,
    ).values_list('establishment_id', flat=True)

    professional_links = EstablishmentProfessional.objects.filter(
        professional_id=professional_id,
        establishment_id__in=authorized_establishment_ids,
        is_active=True,
    ).select_related('professional')

    professional_link = professional_links.first()
    if professional_link is None:
        raise Http404

    units = UnitProfessional.objects.filter(
        establishment_professional__professional=professional_link.professional,
        establishment_professional__establishment_id__in=authorized_establishment_ids,
        establishment_professional__is_active=True,
        establishment_unit__establishment_id__in=authorized_establishment_ids,
        is_active=True,
    ).select_related(
        'establishment_unit',
        'establishment_professional',
        'establishment_professional__professional',
    ).distinct()

    return render(
        request,
        'appointments/professional_details.html', {
            'professional': professional_link.professional,
            'units': units,
        },
    )
