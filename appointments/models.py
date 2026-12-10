from django.db import models
from django.core.exceptions import ValidationError
from django.conf import settings

class Service(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Professional(models.Model):
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Availability(models.Model):

    DAYS_OF_WEEK = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]

    day_of_week = models.PositiveSmallIntegerField(choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()
    unit_professional = models.ForeignKey(
        'UnitProfessional',
        on_delete=models.CASCADE,
        related_name='availabilities'
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(start_time__lt=models.F('end_time')),
                name='availability_start_before_end'
            )
        ]

    def clean(self):
        super().clean()

        if self.start_time and self.end_time:
            if self.start_time >= self.end_time:
                raise ValidationError("Start time must be before end time.")

    def __str__(self):
        return f"{self.unit_professional} - {self.get_day_of_week_display()} {self.start_time} to {self.end_time}"


class Establishment(models.Model):
    name = models.CharField(max_length=100)
    address = models.TextField()
    phone_number = models.CharField(max_length=20, blank=True)
    email = models.EmailField(unique=True)
    slug = models.SlugField(unique=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_establishments',
    )

    def __str__(self):
        return self.name     


class EstablishmentUnit(models.Model):
    establishment = models.ForeignKey(
        Establishment,
        on_delete=models.CASCADE,
        related_name='units'
    )
    name = models.CharField(max_length=100)
    address = models.TextField(blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return f"{self.establishment} - {self.name}"


class EstablishmentProfessional(models.Model):
    establishment = models.ForeignKey(
        Establishment, 
        on_delete=models.CASCADE, 
        related_name='establishment_professionals'
    )
    professional = models.ForeignKey(
        Professional, 
        on_delete=models.CASCADE, 
        related_name='establishment_professionals'
    )
    is_active = models.BooleanField(default=True)


    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['establishment', 'professional'],
                name='unique_establishment_professional'
            )
        ]

    def __str__(self):
        return f"{self.establishment} - {self.professional}"


class EstablishmentService(models.Model):
    establishment = models.ForeignKey(
        Establishment, 
        on_delete=models.CASCADE, 
        related_name='establishment_services'
    )
    service = models.ForeignKey(
        Service, 
        on_delete=models.CASCADE, 
        related_name='establishment_services'
    )
    is_active = models.BooleanField(default=True)
    duration = models.DurationField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['establishment', 'service'],
                name='unique_establishment_service'
            )
        ]

    def __str__(self):
        return f"{self.establishment} - {self.service}"


class ProfessionalService(models.Model):
    professional = models.ForeignKey(
        EstablishmentProfessional, 
        on_delete=models.CASCADE, 
        related_name='professional_services'
    )
    service = models.ForeignKey(
        EstablishmentService, 
        on_delete=models.CASCADE, 
        related_name='professional_services'
    )
    is_active = models.BooleanField(default=True)
    

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['professional', 'service'],
                name='unique_professional_service'
            )
        ]

    
    def clean(self):
        super().clean()

        if self.professional_id and self.service_id:
            if self.professional.establishment_id != self.service.establishment_id:
                raise ValidationError(
                    "Professional and Service must belong to the same Establishment."
                )

    def __str__(self):
        return f"{self.professional} - {self.service}"


class EstablishmentMembership(models.Model):

    ROLE_CHOICES = [
        ('owner', 'Owner'),
        ('admin', 'Admin'),
        ('manager', 'Manager'),
        ('employee', 'Employee'),
    ]

    establishment = models.ForeignKey(
        Establishment, 
        on_delete=models.CASCADE, 
        related_name='establishment_memberships'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE, 
        related_name='establishment_memberships'
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['establishment', 'user'],
                name='unique_establishment_membership'
            )
        ]

    def __str__(self):
        return f"{self.establishment} - {self.user} ({self.role})"


class UnitProfessional(models.Model):
    establishment_professional = models.ForeignKey(
        EstablishmentProfessional,
        on_delete=models.CASCADE,
        related_name='unit_professionals'
    )
    establishment_unit = models.ForeignKey(
        EstablishmentUnit,
        on_delete=models.CASCADE,
        related_name='unit_professionals'
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['establishment_unit', 'establishment_professional'],
                name='unique_unit_professional'
            )
        ]

    def clean(self):
        super().clean()

        if self.establishment_professional_id and self.establishment_unit_id:
            professional_establishment_id = self.establishment_professional.establishment_id
            unit_establishment_id = self.establishment_unit.establishment_id
            if professional_establishment_id != unit_establishment_id:
                raise ValidationError(
                    "EstablishmentProfessional and EstablishmentUnit must belong to the same Establishment."
                )

    def __str__(self):
        return f"{self.establishment_unit} - {self.establishment_professional.professional}"


class UnitService(models.Model):
    establishment_service = models.ForeignKey(
        EstablishmentService,
        on_delete=models.CASCADE,
        related_name='unit_services'
    )
    establishment_unit = models.ForeignKey(
        EstablishmentUnit,
        on_delete=models.CASCADE,
        related_name='unit_services'
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['establishment_unit', 'establishment_service'],
                name='unique_unit_service'
            )
        ]

    def clean(self):
        super().clean()

        if self.establishment_service_id and self.establishment_unit_id:
            service_establishment_id = self.establishment_service.establishment_id
            unit_establishment_id = self.establishment_unit.establishment_id
            if service_establishment_id != unit_establishment_id:
                raise ValidationError(
                    "EstablishmentService and EstablishmentUnit must belong to the same Establishment."
                )

    def __str__(self):
        return f"{self.establishment_unit} - {self.establishment_service.service}"


class Appointment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]

    unit_professional = models.ForeignKey(
        UnitProfessional,
        on_delete=models.PROTECT,
        related_name='appointments'
    )

    unit_service = models.ForeignKey(
        UnitService,
        on_delete=models.PROTECT,
        related_name='appointments'
    )

    customer_name = models.CharField(max_length=150)
    customer_phone = models.CharField(max_length=20)

    start_at = models.DateTimeField()
    end_at = models.DateTimeField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(start_at__lt=models.F('end_at')),
                name='appointment_start_before_end'
            )
        ]

    def clean(self):
        super().clean()

        if self.start_at and self.end_at and self.start_at >= self.end_at:
            raise ValidationError("Start time must be before end time.")

        if self.unit_professional_id and self.unit_service_id:
            unit_professional = self.unit_professional
            unit_service = self.unit_service

            if unit_professional.establishment_unit_id != unit_service.establishment_unit_id:
                raise ValidationError(
                    "UnitProfessional and UnitService must belong to the same EstablishmentUnit."
                )

            professional_establishment_id = (
                unit_professional.establishment_professional.establishment_id
            )
            service_establishment_id = unit_service.establishment_service.establishment_id
            if professional_establishment_id != service_establishment_id:
                raise ValidationError(
                    "Professional and Service must belong to the same Establishment."
                )

            if not ProfessionalService.objects.filter(
                professional=unit_professional.establishment_professional,
                service=unit_service.establishment_service,
                is_active=True,
            ).exists():
                raise ValidationError(
                    "The selected professional cannot perform the selected service."
                )

    def __str__(self):
        return f"{self.customer_name} - {self.start_at}"