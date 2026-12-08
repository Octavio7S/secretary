from django.contrib import admin
from .models import Service, Professional, Availability, Establishment, EstablishmentProfessional, EstablishmentService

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
    list_display = ('establishment_professional', 'day_of_week', 'start_time', 'end_time')
    list_filter = ('day_of_week',)
    search_fields = ('establishment_professional__professional__first_name', 'establishment_professional__professional__last_name')


@admin.register(Establishment)
class EstablishmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'address', 'phone_number', 'email')
    search_fields = ('name', 'address', 'email') 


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
