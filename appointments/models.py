from django.db import models
from django.core.exceptions import ValidationError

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
    establishment_professional = models.ForeignKey('EstablishmentProfessional', on_delete=models.CASCADE, related_name='availabilities')


    def clean(self):
        super().clean()

        if self.start_time and self.end_time:
            if self.start_time >= self.end_time:
                raise ValidationError("Start time must be before end time.")


    def __str__(self):
        return f"{self.establishment_professional} - {self.get_day_of_week_display()} {self.start_time} to {self.end_time}"


class Establishment(models.Model):
    name = models.CharField(max_length=100)
    address = models.TextField()
    phone_number = models.CharField(max_length=20, blank=True)
    email = models.EmailField(unique=True)
    services = models.ManyToManyField(Service, related_name='establishments')

    def __str__(self):
        return self.name     


class EstablishmentProfessional(models.Model):
    establishment = models.ForeignKey(Establishment, on_delete=models.CASCADE, related_name='establishment_professionals')
    professional = models.ForeignKey(Professional, on_delete=models.CASCADE, related_name='establishment_professionals')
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
    establishment = models.ForeignKey(Establishment, on_delete=models.CASCADE, related_name='establishment_services')
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='establishment_services')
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