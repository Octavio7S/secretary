from datetime import time, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import SimpleTestCase, TestCase
from django.urls import resolve, reverse
from django.utils import timezone
from unittest.mock import patch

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
    EstablishmentMembership,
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
            'appointments:establishment_create': '/painel/estabelecimento/novo/',
        }

        for name, expected_path in expected_paths.items():
            with self.subTest(name=name):
                self.assertEqual(reverse(name), expected_path)

    def test_existing_named_urls_resolve_to_views(self):
        routes = (
            ('dashboard', 'dashboard'),
            ('establishment_create', 'establishment_create'),
        )

        for name, view_name in routes:
            with self.subTest(name=name):
                match = resolve(reverse(f'appointments:{name}'))
                self.assertEqual(match.app_name, 'appointments')
                self.assertEqual(match.url_name, name)
                self.assertEqual(match.func.__name__, view_name)


class DashboardTestCase(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='dashboard-user',
            password='test-password',
        )
        self.other_user = get_user_model().objects.create_user(
            username='other-user',
            password='test-password',
        )

        self.establishment = Establishment.objects.create(
            name='Academia Central',
            address='Rua Central, 100',
            email='central-dashboard@example.com',
            slug='academia-central',
            created_by=self.other_user,
        )
        self.second_establishment = Establishment.objects.create(
            name='Academia Norte',
            address='Rua Norte, 200',
            email='norte-dashboard@example.com',
            slug='academia-norte',
            created_by=self.other_user,
        )
        self.other_establishment = Establishment.objects.create(
            name='Academia Privada',
            address='Rua Privada, 300',
            email='privada-dashboard@example.com',
            slug='academia-privada',
            created_by=self.other_user,
        )

        self.url = reverse('appointments:dashboard')

    def test_unauthenticated_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('/accounts/login/'))
        self.assertIn('next=/painel/', response.url)

    def test_authenticated_user_can_access_dashboard(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'appointments/dashboard.html')

    def test_user_visualizes_active_memberships_only(self):
        EstablishmentMembership.objects.create(
            establishment=self.establishment,
            user=self.user,
            role='manager',
            is_active=True,
        )
        EstablishmentMembership.objects.create(
            establishment=self.second_establishment,
            user=self.other_user,
            role='owner',
            is_active=True,
        )
        EstablishmentMembership.objects.create(
            establishment=self.other_establishment,
            user=self.user,
            role='employee',
            is_active=False,
        )
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        memberships = list(response.context['memberships'])
        self.assertEqual(len(memberships), 1)
        self.assertEqual(memberships[0].establishment, self.establishment)
        self.assertContains(response, 'Academia Central')
        self.assertContains(response, 'Manager')
        self.assertNotContains(response, 'Academia Privada')
        self.assertNotContains(response, 'Academia Norte')

    def test_user_can_view_all_authorized_establishments(self):
        EstablishmentMembership.objects.create(
            establishment=self.establishment,
            user=self.user,
            role='owner',
            is_active=True,
        )
        EstablishmentMembership.objects.create(
            establishment=self.second_establishment,
            user=self.user,
            role='admin',
            is_active=True,
        )
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        memberships = list(response.context['memberships'])
        self.assertEqual(len(memberships), 2)
        establishment_names = {
            membership.establishment.name for membership in memberships
        }
        self.assertEqual(establishment_names, {
            'Academia Central',
            'Academia Norte',
        })

    def test_user_without_memberships_sees_empty_state(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'Você ainda não possui estabelecimentos vinculados.',
        )


class AuthenticationTestCase(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='login-user',
            password='test-password',
        )

    def test_native_login_posts_and_redirects_to_dashboard(self):
        response = self.client.post(reverse('login'), {
            'username': 'login-user',
            'password': 'test-password',
        })

        self.assertRedirects(response, reverse('appointments:dashboard'))

    def test_invalid_login_shows_authentication_error(self):
        response = self.client.post(reverse('login'), {
            'username': 'login-user',
            'password': 'wrong-password',
        })

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Usuário ou senha inválidos.')
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_logout_by_post_redirects_to_login(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('login'))

    def test_logout_by_get_does_not_log_user_out(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('logout'))

        self.assertEqual(response.status_code, 405)
        self.assertTrue(response.wsgi_request.user.is_authenticated)


class EstablishmentCreateTestCase(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='create-owner',
            password='test-password',
        )
        self.other_user = get_user_model().objects.create_user(
            username='other-owner',
            password='test-password',
        )
        self.url = reverse('appointments:establishment_create')

    def test_get_displays_establishment_form(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'appointments/establishment_form.html')
        self.assertIn('form', response.context)

    def test_valid_post_creates_establishment_and_owner_membership(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, {
            'name': 'Novo Salão',
            'address': 'Rua Nova, 10',
            'phone_number': '555-0100',
            'email': 'novo-salao@example.com',
            'slug': 'novo-salao',
            'created_by': self.other_user.pk,
            'role': 'employee',
            'is_active': 'False',
        })

        self.assertRedirects(response, reverse('appointments:dashboard'))
        establishment = Establishment.objects.get(slug='novo-salao')
        self.assertEqual(establishment.created_by, self.user)

        membership = EstablishmentMembership.objects.get(
            establishment=establishment,
            user=self.user,
        )
        self.assertEqual(membership.role, 'owner')
        self.assertTrue(membership.is_active)

    def test_invalid_post_creates_no_records(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, {
            'name': '',
            'address': '',
            'email': 'email-invalido',
            'slug': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Establishment.objects.count(), 0)
        self.assertEqual(EstablishmentMembership.objects.count(), 0)

    def test_membership_failure_rolls_back_establishment_creation(self):
        self.client.force_login(self.user)

        with patch(
            'appointments.views.EstablishmentMembership.objects.create',
            side_effect=IntegrityError,
        ):
            response = self.client.post(self.url, {
                'name': 'Estabelecimento Sem Vínculo',
                'address': 'Rua do Rollback, 1',
                'phone_number': '',
                'email': 'rollback@example.com',
                'slug': 'estabelecimento-sem-vinculo',
            })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Establishment.objects.filter(slug='estabelecimento-sem-vinculo').exists()
        )
        self.assertFalse(EstablishmentMembership.objects.exists())


class AdminPageTestCase(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='test-password',
        )

    def test_admin_index_and_registered_model_pages_load(self):
        self.client.force_login(self.admin)

        urls = (
            '/admin/',
            '/admin/appointments/establishment/',
            '/admin/appointments/establishmentunit/',
            '/admin/appointments/establishmentmembership/',
            '/admin/appointments/establishmentprofessional/',
            '/admin/appointments/establishmentservice/',
        )

        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)


class EstablishmentCreateTestCase(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='create-owner',
            password='test-password',
        )
        self.other_user = get_user_model().objects.create_user(
            username='other-owner',
            password='test-password',
        )
        self.url = reverse('appointments:establishment_create')

    def test_get_displays_establishment_form(self):
        self.client.force_login(self.user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'appointments/establishment_form.html')
        self.assertIn('form', response.context)

    def test_valid_post_creates_establishment_and_owner_membership(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, {
            'name': 'Novo Salão',
            'address': 'Rua Nova, 10',
            'phone_number': '555-0100',
            'email': 'novo-salao@example.com',
            'slug': 'novo-salao',
            'created_by': self.other_user.pk,
            'role': 'employee',
            'is_active': 'False',
        })

        self.assertRedirects(response, reverse('appointments:dashboard'))
        establishment = Establishment.objects.get(slug='novo-salao')
        self.assertEqual(establishment.created_by, self.user)

        membership = EstablishmentMembership.objects.get(
            establishment=establishment,
            user=self.user,
        )
        self.assertEqual(membership.role, 'owner')
        self.assertTrue(membership.is_active)

    def test_invalid_post_creates_no_records(self):
        self.client.force_login(self.user)

        response = self.client.post(self.url, {
            'name': '',
            'address': '',
            'email': 'email-invalido',
            'slug': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Establishment.objects.count(), 0)
        self.assertEqual(EstablishmentMembership.objects.count(), 0)

    def test_membership_failure_rolls_back_establishment_creation(self):
        self.client.force_login(self.user)

        with patch(
            'appointments.views.EstablishmentMembership.objects.create',
            side_effect=IntegrityError,
        ):
            response = self.client.post(self.url, {
                'name': 'Estabelecimento Sem Vínculo',
                'address': 'Rua do Rollback, 1',
                'phone_number': '',
                'email': 'rollback@example.com',
                'slug': 'estabelecimento-sem-vinculo',
            })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Establishment.objects.filter(slug='estabelecimento-sem-vinculo').exists()
        )
        self.assertFalse(EstablishmentMembership.objects.exists())

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith('/accounts/login/'))
        self.assertIn('next=/painel/estabelecimento/novo/', response.url)
