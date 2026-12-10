from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.urls import resolve, reverse
from django.utils import timezone

from .models import (
    Appointment,
    Availability,
    Establishment,
    EstablishmentProfessional,
    EstablishmentService,
    EstablishmentUnit,
    Professional,
    ProfessionalService,
    Service,
    UnitProfessional,
    UnitService,
)


class SecretaryModelsTestCase(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='owner', password='test-password'
        )
        self.establishment = Establishment.objects.create(
            name='Central',
            address='Main Street',
            phone_number='555-0001',
            email='central@example.com',
            slug='central',
            created_by=self.user,
        )
        self.other_establishment = Establishment.objects.create(
            name='Other',
            address='Other Street',
            email='other@example.com',
            slug='other',
            created_by=self.user,
        )

        self.unit = EstablishmentUnit.objects.create(
            establishment=self.establishment,
            name='Downtown',
            address='1 Central Avenue',
            phone_number='555-1000',
        )
        self.other_unit = EstablishmentUnit.objects.create(
            establishment=self.other_establishment,
            name='Branch',
        )

        self.professional = Professional.objects.create(
            first_name='Ana',
            last_name='Silva',
            email='ana@example.com',
        )
        self.establishment_professional = EstablishmentProfessional.objects.create(
            establishment=self.establishment,
            professional=self.professional,
        )

        self.service = Service.objects.create(name='Haircut')
        self.establishment_service = EstablishmentService.objects.create(
            establishment=self.establishment,
            service=self.service,
            duration=timedelta(minutes=30),
            price='50.00',
        )

        ProfessionalService.objects.create(
            professional=self.establishment_professional,
            service=self.establishment_service,
        )

        self.unit_professional = UnitProfessional.objects.create(
            establishment_professional=self.establishment_professional,
            establishment_unit=self.unit,
        )
        self.unit_service = UnitService.objects.create(
            establishment_service=self.establishment_service,
            establishment_unit=self.unit,
        )

    def test_create_establishment_unit_and_relationship(self):
        self.assertEqual(self.unit.establishment, self.establishment)
        self.assertEqual(self.establishment.units.count(), 1)
        self.assertTrue(self.unit.is_active)

    def test_unit_professional_validation_rejects_other_establishment(self):
        other_professional_link = EstablishmentProfessional.objects.create(
            establishment=self.other_establishment,
            professional=Professional.objects.create(
                first_name='Bob', last_name='Costa', email='bob@example.com'
            ),
        )
        link = UnitProfessional(
            establishment_professional=other_professional_link,
            establishment_unit=self.unit,
        )

        with self.assertRaises(ValidationError):
            link.full_clean()

    def test_unit_service_validation_rejects_other_establishment(self):
        other_service = EstablishmentService.objects.create(
            establishment=self.other_establishment,
            service=Service.objects.create(name='Massage'),
            duration=timedelta(minutes=45),
            price='80.00',
        )
        link = UnitService(
            establishment_service=other_service,
            establishment_unit=self.unit,
        )

        with self.assertRaises(ValidationError):
            link.full_clean()

    def test_unit_relationship_unique_constraints(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UnitProfessional.objects.create(
                    establishment_professional=self.establishment_professional,
                    establishment_unit=self.unit,
                )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                UnitService.objects.create(
                    establishment_service=self.establishment_service,
                    establishment_unit=self.unit,
                )

    def test_availability_is_bound_to_unit_professional_and_validates_time(self):
        availability = Availability.objects.create(
            unit_professional=self.unit_professional,
            day_of_week=0,
            start_time=time(9, 0),
            end_time=time(17, 0),
        )
        self.assertEqual(availability.unit_professional, self.unit_professional)

        invalid = Availability(
            unit_professional=self.unit_professional,
            day_of_week=1,
            start_time=time(17, 0),
            end_time=time(9, 0),
        )
        with self.assertRaises(ValidationError):
            invalid.full_clean()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Availability.objects.create(
                    unit_professional=self.unit_professional,
                    day_of_week=2,
                    start_time=time(17, 0),
                    end_time=time(9, 0),
                )

    def test_create_appointment(self):
        start = timezone.now() + timedelta(days=1)
        appointment = Appointment.objects.create(
            unit_professional=self.unit_professional,
            unit_service=self.unit_service,
            customer_name='Maria Santos',
            customer_phone='555-2000',
            start_at=start,
            end_at=start + timedelta(minutes=30),
        )

        self.assertEqual(appointment.status, 'pending')
        self.assertIsNotNone(appointment.created_at)

    def test_appointment_rejects_mismatched_unit(self):
        other_unit_service = UnitService.objects.create(
            establishment_service=self.establishment_service,
            establishment_unit=self.other_unit,
        )
        start = timezone.now() + timedelta(days=1)
        appointment = Appointment(
            unit_professional=self.unit_professional,
            unit_service=other_unit_service,
            customer_name='Maria Santos',
            customer_phone='555-2000',
            start_at=start,
            end_at=start + timedelta(minutes=30),
        )

        with self.assertRaises(ValidationError):
            appointment.full_clean()

    def test_appointment_rejects_invalid_time_and_database_constraint(self):
        start = timezone.now() + timedelta(days=1)
        invalid = Appointment(
            unit_professional=self.unit_professional,
            unit_service=self.unit_service,
            customer_name='Maria Santos',
            customer_phone='555-2000',
            start_at=start,
            end_at=start,
        )
        with self.assertRaises(ValidationError):
            invalid.full_clean()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Appointment.objects.create(
                    unit_professional=self.unit_professional,
                    unit_service=self.unit_service,
                    customer_name='Maria Santos',
                    customer_phone='555-2000',
                    start_at=start,
                    end_at=start,
                )

    def test_professional_service_preserves_establishment_validation(self):
        other_service = EstablishmentService.objects.create(
            establishment=self.other_establishment,
            service=Service.objects.create(name='Coloring'),
            duration=timedelta(hours=1),
            price='120.00',
        )
        link = ProfessionalService(
            professional=self.establishment_professional,
            service=other_service,
        )

        with self.assertRaises(ValidationError):
            link.full_clean()


class SecretaryUrlsTestCase(SimpleTestCase):
    def test_named_urls_reverse(self):
        expected_paths = {
            'appointments:dashboard': '/painel/',
            'appointments:establishment_detail': '/painel/estabelecimento/',
            'appointments:unit_list': '/painel/unidades/',
            'appointments:unit_create': '/painel/unidades/nova/',
            'appointments:professional_list': '/painel/profissionais/',
            'appointments:professional_create': '/painel/profissionais/novo/',
            'appointments:service_list': '/painel/servicos/',
            'appointments:service_create': '/painel/servicos/novo/',
            'appointments:agenda': '/painel/agenda/',
        }

        for name, expected_path in expected_paths.items():
            with self.subTest(name=name):
                self.assertEqual(reverse(name), expected_path)

    def test_public_urls_reverse_with_parameters(self):
        self.assertEqual(
            reverse('appointments:public_establishment', args=['central']),
            '/agendar/central/',
        )
        self.assertEqual(
            reverse(
                'appointments:public_booking',
                kwargs={'establishment_slug': 'central', 'unit_id': 2},
            ),
            '/agendar/central/unidade/2/',
        )

    def test_public_booking_resolves_arguments(self):
        match = resolve('/agendar/central/unidade/2/')

        self.assertEqual(match.url_name, 'public_booking')
        self.assertEqual(match.kwargs, {
            'establishment_slug': 'central',
            'unit_id': 2,
        })

    def test_all_named_urls_resolve_to_views(self):
        url_names = (
            'dashboard',
            'establishment_detail',
            'unit_list',
            'unit_create',
            'professional_list',
            'professional_create',
            'service_list',
            'service_create',
            'agenda',
            'public_establishment',
            'public_booking',
        )

        for name in url_names:
            with self.subTest(name=name):
                match = resolve(reverse(
                    f'appointments:{name}',
                    kwargs=(
                        {'establishment_slug': 'central'}
                        if name == 'public_establishment'
                        else {'establishment_slug': 'central', 'unit_id': 2}
                        if name == 'public_booking'
                        else None
                    ),
                ))
                self.assertEqual(match.app_name, 'appointments')
