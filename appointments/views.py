
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render

from .forms import EstablishmentForm
from .models import EstablishmentMembership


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

    return render(request, 'appointments/dashboard.html', {
        'memberships': memberships,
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
