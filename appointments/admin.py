from django.contrib import admin
from .models import (
    Service,
    Professional,
    Availability,
    Establishment,
    EstablishmentUnit,
    EstablishmentProfessional,
    EstablishmentService,
    ProfessionalService,
    EstablishmentMembership,
    UnitProfessional,
    UnitService,
    Appointment,
)

# Register your models here.

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'is_active')
    search_fields = ('name',)
    list_filter = ('is_active',)

@admin.register(Professional)
class ProfessionalAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'phone_number')
    search_fields = ('first_name', 'last_name', 'email')


@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = ('unit_professional', 'day_of_week', 'start_time', 'end_time')
    list_filter = ('day_of_week',)
    search_fields = (
        'unit_professional__establishment_professional__professional__first_name',
        'unit_professional__establishment_professional__professional__last_name',
    )


@admin.register(Establishment)
class EstablishmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'address', 'phone_number', 'email')
    search_fields = ('name', 'address', 'email')


@admin.register(EstablishmentUnit)
class EstablishmentUnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'establishment', 'phone_number', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name', 'address', 'establishment__name')


@admin.register(EstablishmentProfessional)
class EstablishmentProfessionalAdmin(admin.ModelAdmin):
    list_display = ('establishment', 'professional', 'is_active')
    list_filter = ('is_active',)
    search_fields = (
        'establishment__name',
        'professional__first_name',
        'professional__last_name',
    )


@admin.register(EstablishmentService)
class EstablishmentServiceAdmin(admin.ModelAdmin):
    list_display = ('establishment', 'service', 'duration', 'price', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('establishment__name', 'service__name')


@admin.register(ProfessionalService)
class ProfessionalServiceAdmin(admin.ModelAdmin):
    list_display = ('professional', 'service', 'is_active')
    list_filter = ('is_active',)
    search_fields = (
        'professional__professional__first_name',
        'professional__professional__last_name',
        'service__service__name',
        'service__establishment__name',
    )


@admin.register(EstablishmentMembership)
class EstablishmentMembershipAdmin(admin.ModelAdmin):
    list_display = ('establishment', 'user', 'role', 'is_active')
    list_filter = ('role', 'is_active')
    search_fields = (
        'establishment__name',
        'user__username',
        'user__email',
    )


@admin.register(UnitProfessional)
class UnitProfessionalAdmin(admin.ModelAdmin):
    list_display = ('establishment_unit', 'establishment_professional', 'is_active')
    list_filter = ('is_active',)
    search_fields = (
        'establishment_unit__name',
        'establishment_professional__professional__first_name',
        'establishment_professional__professional__last_name',
    )


@admin.register(UnitService)
class UnitServiceAdmin(admin.ModelAdmin):
    list_display = ('establishment_unit', 'establishment_service', 'is_active')
    list_filter = ('is_active',)
    search_fields = (
        'establishment_unit__name',
        'establishment_service__service__name',
    )


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('customer_name', 'customer_phone', 'unit_professional', 'unit_service', 'start_at', 'end_at', 'status')
    list_filter = ('status', 'start_at')
    search_fields = ('customer_name', 'customer_phone')