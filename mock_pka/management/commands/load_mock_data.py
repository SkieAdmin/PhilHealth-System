"""
Management command to load mock data for PhilHealth Mock PKA System.

Usage:
    python manage.py load_mock_data
    python manage.py load_mock_data --clear  # Clear existing data first
    python manage.py load_mock_data --extra  # Load additional test scenarios
"""
import hashlib
import random
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from mock_pka.models import (
    MockHealthcareInstitution,
    MockMember,
    MockATC,
    MockEnlistment,
)


def generate_valid_pin(base_11_digits):
    """Generate valid PIN with Mod-11 check digit."""
    weights = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1]
    total = 0
    for i in range(11):
        product = int(base_11_digits[i]) * weights[i]
        if product >= 10:
            product = (product // 10) + (product % 10)
        total += product
    remainder = total % 10
    check_digit = (10 - remainder) % 10
    return base_11_digits + str(check_digit)


class Command(BaseCommand):
    help = 'Load mock data for PhilHealth PKA testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear existing data before loading',
        )
        parser.add_argument(
            '--extra',
            action='store_true',
            help='Load additional test scenarios (error cases, edge cases)',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('Clearing existing data...')
            MockEnlistment.objects.all().delete()
            MockATC.objects.all().delete()
            MockMember.objects.all().delete()
            MockHealthcareInstitution.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Existing data cleared.'))

        self.load_facilities()
        self.load_members()
        self.load_atcs()
        self.load_enlistments()

        if options['extra']:
            self.stdout.write('\nLoading extra test scenarios...')
            self.load_error_scenarios()
            self.load_edge_cases()

        self.stdout.write(self.style.SUCCESS('\nMock data loaded successfully!'))
        self.print_summary()

    def load_facilities(self):
        """Load mock healthcare institutions."""
        self.stdout.write('Loading healthcare institutions...')

        facilities_data = [
            {
                'accreditation_no': '123456789',
                'pmcc_no': '100001',
                'facility_name': 'MOCK CITY HEALTH CENTER',
                'address': '123 Main Street, Mock City, Metro Manila',
                'pka_username': 'MOCK_HCI_USER',
                'password': 'MOCK_HCI_PASS_2024',
                'cipher_key': 'PHILHEALTHMOCK2024CIPHERKEY32BY',
                'software_cert_id': 'SWCERT-MOCK-001',
            },
            {
                'accreditation_no': '987654321',
                'pmcc_no': '100002',
                'facility_name': 'MOCK RURAL HEALTH UNIT',
                'address': '456 Rural Road, Mock Province',
                'pka_username': 'MOCK_RHU_USER',
                'password': 'MOCK_RHU_PASS_2024',
                'cipher_key': 'MOCKRHU2024TESTCIPHERKEY32BYTES',
                'software_cert_id': 'SWCERT-MOCK-002',
            },
        ]

        for data in facilities_data:
            password = data.pop('password')
            facility, created = MockHealthcareInstitution.objects.get_or_create(
                accreditation_no=data['accreditation_no'],
                defaults=data
            )
            if created:
                facility.set_password(password)
                facility.save()
                self.stdout.write(f'  Created: {facility.facility_name}')
            else:
                self.stdout.write(f'  Exists: {facility.facility_name}')

    def load_members(self):
        """Load mock PhilHealth members."""
        self.stdout.write('Loading members...')

        members_data = [
            # Principal Members
            {
                'pin': generate_valid_pin('01234567890'),
                'member_type': 'MM',
                'last_name': 'DELA CRUZ',
                'first_name': 'JUAN',
                'middle_name': 'SANTOS',
                'birth_date': date(1985, 5, 15),
                'gender': 'M',
                'address': '123 Sample St., Barangay Test, Mock City',
            },
            {
                'pin': generate_valid_pin('11234567890'),
                'member_type': 'MM',
                'last_name': 'REYES',
                'first_name': 'MARIA',
                'middle_name': 'GARCIA',
                'birth_date': date(1990, 8, 22),
                'gender': 'F',
                'address': '456 Example Ave., Mock Town',
            },
            {
                'pin': generate_valid_pin('21234567890'),
                'member_type': 'MM',
                'last_name': 'SANTOS',
                'first_name': 'PEDRO',
                'middle_name': 'RAMOS',
                'suffix': 'JR',
                'birth_date': date(1978, 12, 1),
                'gender': 'M',
                'address': '789 Test Blvd., Mock Province',
            },
            {
                'pin': generate_valid_pin('31234567890'),
                'member_type': 'MM',
                'last_name': 'GARCIA',
                'first_name': 'ANA',
                'middle_name': 'LIM',
                'birth_date': date(1995, 3, 10),
                'gender': 'F',
                'address': '321 Sample Lane, Mock City',
            },
            {
                'pin': generate_valid_pin('41234567890'),
                'member_type': 'MM',
                'last_name': 'MENDOZA',
                'first_name': 'JOSE',
                'middle_name': 'CRUZ',
                'birth_date': date(1982, 7, 25),
                'gender': 'M',
                'address': '654 Demo Street, Mock Town',
            },
        ]

        # Store principal PINs for dependents
        principal_pins = []

        for data in members_data:
            member, created = MockMember.objects.get_or_create(
                pin=data['pin'],
                defaults=data
            )
            principal_pins.append(data['pin'])
            if created:
                self.stdout.write(f'  Created Member: {member.full_name} ({member.pin})')
            else:
                self.stdout.write(f'  Exists: {member.full_name}')

        # Add dependents for first two members
        dependents_data = [
            # Dependents of DELA CRUZ, JUAN
            {
                'pin': generate_valid_pin('01234567891'),
                'member_type': 'DD',
                'principal_pin': principal_pins[0],
                'relationship': 'S',
                'last_name': 'DELA CRUZ',
                'first_name': 'MARIA',
                'middle_name': 'REYES',
                'birth_date': date(1987, 9, 20),
                'gender': 'F',
                'address': '123 Sample St., Barangay Test, Mock City',
            },
            {
                'pin': generate_valid_pin('01234567892'),
                'member_type': 'DD',
                'principal_pin': principal_pins[0],
                'relationship': 'C',
                'last_name': 'DELA CRUZ',
                'first_name': 'JUAN JR',
                'middle_name': 'REYES',
                'birth_date': date(2010, 4, 5),
                'gender': 'M',
                'address': '123 Sample St., Barangay Test, Mock City',
            },
            # Dependents of REYES, MARIA
            {
                'pin': generate_valid_pin('11234567891'),
                'member_type': 'DD',
                'principal_pin': principal_pins[1],
                'relationship': 'C',
                'last_name': 'REYES',
                'first_name': 'ANNA',
                'middle_name': 'GARCIA',
                'birth_date': date(2015, 11, 30),
                'gender': 'F',
                'address': '456 Example Ave., Mock Town',
            },
        ]

        for data in dependents_data:
            member, created = MockMember.objects.get_or_create(
                pin=data['pin'],
                defaults=data
            )
            if created:
                self.stdout.write(f'  Created Dependent: {member.full_name} ({member.pin})')
            else:
                self.stdout.write(f'  Exists: {member.full_name}')

    def load_atcs(self):
        """Load mock ATCs."""
        self.stdout.write('Loading ATCs...')

        members = MockMember.objects.all()[:5]
        facility = MockHealthcareInstitution.objects.first()

        today = timezone.now().date()

        for i, member in enumerate(members):
            atc_code = f'ATC{str(i+1).zfill(6)}24'

            atc, created = MockATC.objects.get_or_create(
                atc_code=atc_code,
                defaults={
                    'member': member,
                    'facility': facility,
                    'status': 'VALID',
                    'expiry_date': today + timedelta(days=30),
                }
            )
            if created:
                self.stdout.write(f'  Created ATC: {atc_code} for {member.full_name}')
            else:
                self.stdout.write(f'  Exists: {atc_code}')

        # Create some expired and used ATCs for testing
        if members.exists():
            # Expired ATC
            MockATC.objects.get_or_create(
                atc_code='ATCEXP00001',
                defaults={
                    'member': members[0],
                    'facility': facility,
                    'status': 'EXPIRED',
                    'expiry_date': today - timedelta(days=30),
                }
            )
            # Used ATC
            MockATC.objects.get_or_create(
                atc_code='ATCUSED0001',
                defaults={
                    'member': members[0],
                    'facility': facility,
                    'status': 'USED',
                    'expiry_date': today + timedelta(days=30),
                    'used_date': today - timedelta(days=5),
                }
            )
            self.stdout.write('  Created expired and used ATCs for testing')

    def load_enlistments(self):
        """Load mock enlistments."""
        self.stdout.write('Loading enlistments...')

        facility = MockHealthcareInstitution.objects.first()
        members = MockMember.objects.filter(member_type='MM')[:3]

        current_year = str(timezone.now().year)
        today = timezone.now().date()

        for i, member in enumerate(members):
            hci_case_no = f'T{facility.accreditation_no}{current_year[:4]}{str(timezone.now().month).zfill(2)}{str(i+1).zfill(4)}'

            enlistment, created = MockEnlistment.objects.get_or_create(
                member=member,
                facility=facility,
                effectivity_year=current_year,
                defaults={
                    'hci_case_no': hci_case_no,
                    'package_type': 'K',
                    'status': '1',
                    'enlistment_date': today - timedelta(days=i*10),
                }
            )
            if created:
                self.stdout.write(f'  Created Enlistment: {hci_case_no} for {member.full_name}')
            else:
                self.stdout.write(f'  Exists: {enlistment.hci_case_no}')

    def load_error_scenarios(self):
        """Load data for testing error scenarios."""
        self.stdout.write('Loading error test scenarios...')

        facility = MockHealthcareInstitution.objects.first()
        today = timezone.now().date()

        # Inactive member (for testing membership status errors)
        inactive_member, created = MockMember.objects.get_or_create(
            pin=generate_valid_pin('90000000001'),
            defaults={
                'member_type': 'MM',
                'last_name': 'INACTIVE',
                'first_name': 'MEMBER',
                'middle_name': 'TEST',
                'birth_date': date(1980, 1, 1),
                'gender': 'M',
                'membership_status': 'I',  # Inactive
                'address': 'Inactive Member Address',
            }
        )
        if created:
            self.stdout.write(f'  Created INACTIVE member: {inactive_member.pin}')

        # Suspended member
        suspended_member, created = MockMember.objects.get_or_create(
            pin=generate_valid_pin('90000000002'),
            defaults={
                'member_type': 'MM',
                'last_name': 'SUSPENDED',
                'first_name': 'MEMBER',
                'middle_name': 'TEST',
                'birth_date': date(1975, 6, 15),
                'gender': 'F',
                'membership_status': 'S',  # Suspended
                'address': 'Suspended Member Address',
            }
        )
        if created:
            self.stdout.write(f'  Created SUSPENDED member: {suspended_member.pin}')

        # Cancelled ATC
        MockATC.objects.get_or_create(
            atc_code='ATCCANCEL01',
            defaults={
                'member': MockMember.objects.first(),
                'facility': facility,
                'status': 'CANCELLED',
                'expiry_date': today + timedelta(days=30),
            }
        )
        self.stdout.write('  Created CANCELLED ATC: ATCCANCEL01')

        # Multiple expired ATCs
        for i in range(3):
            MockATC.objects.get_or_create(
                atc_code=f'ATCEXP{str(i+10).zfill(4)}',
                defaults={
                    'member': MockMember.objects.all()[i % 5],
                    'facility': facility,
                    'status': 'EXPIRED',
                    'expiry_date': today - timedelta(days=30 + i*10),
                }
            )
        self.stdout.write('  Created 3 additional EXPIRED ATCs')

    def load_edge_cases(self):
        """Load edge case data for comprehensive testing."""
        self.stdout.write('Loading edge case scenarios...')

        # Member with very long name
        MockMember.objects.get_or_create(
            pin=generate_valid_pin('80000000001'),
            defaults={
                'member_type': 'MM',
                'last_name': 'DELA CRUZ DE LOS SANTOS',
                'first_name': 'MARIA CRISTINA ANGELA',
                'middle_name': 'RODRIGUEZ',
                'suffix': 'III',
                'birth_date': date(1992, 3, 15),
                'gender': 'F',
                'address': 'Very Long Address Street Name, Barangay Example, Mock City, Metro Manila, Philippines 1234',
            }
        )
        self.stdout.write('  Created member with long name')

        # Member born on leap day
        MockMember.objects.get_or_create(
            pin=generate_valid_pin('80000000002'),
            defaults={
                'member_type': 'MM',
                'last_name': 'LEAPDAY',
                'first_name': 'BABY',
                'birth_date': date(2000, 2, 29),  # Leap day
                'gender': 'M',
                'address': 'Leap Day Test Address',
            }
        )
        self.stdout.write('  Created member born on leap day')

        # Very old member (for senior citizen testing)
        MockMember.objects.get_or_create(
            pin=generate_valid_pin('80000000003'),
            defaults={
                'member_type': 'MM',
                'last_name': 'SENIOR',
                'first_name': 'CITIZEN',
                'birth_date': date(1940, 5, 20),  # 85+ years old
                'gender': 'F',
                'address': 'Senior Citizen Test Address',
            }
        )
        self.stdout.write('  Created senior citizen member (85+ years)')

        # Minor dependent (for age-based testing)
        principal = MockMember.objects.filter(member_type='MM').first()
        if principal:
            MockMember.objects.get_or_create(
                pin=generate_valid_pin('80000000004'),
                defaults={
                    'member_type': 'DD',
                    'principal_pin': principal.pin,
                    'relationship': 'C',
                    'last_name': principal.last_name,
                    'first_name': 'BABY',
                    'birth_date': date(2023, 1, 15),  # Very young child
                    'gender': 'M',
                    'address': principal.address,
                }
            )
            self.stdout.write('  Created infant dependent (< 2 years old)')

    def print_summary(self):
        """Print summary of loaded data."""
        self.stdout.write('\n' + '='*50)
        self.stdout.write('MOCK DATA SUMMARY')
        self.stdout.write('='*50)
        self.stdout.write(f'  Healthcare Institutions: {MockHealthcareInstitution.objects.count()}')
        self.stdout.write(f'  Members (Principal):     {MockMember.objects.filter(member_type="MM").count()}')
        self.stdout.write(f'  Members (Dependent):     {MockMember.objects.filter(member_type="DD").count()}')
        self.stdout.write(f'  Members (Active):        {MockMember.objects.filter(membership_status="A").count()}')
        self.stdout.write(f'  Members (Inactive):      {MockMember.objects.filter(membership_status="I").count()}')
        self.stdout.write(f'  Members (Suspended):     {MockMember.objects.filter(membership_status="S").count()}')
        self.stdout.write(f'  ATCs (Valid):            {MockATC.objects.filter(status="VALID").count()}')
        self.stdout.write(f'  ATCs (Expired):          {MockATC.objects.filter(status="EXPIRED").count()}')
        self.stdout.write(f'  ATCs (Used):             {MockATC.objects.filter(status="USED").count()}')
        self.stdout.write(f'  ATCs (Cancelled):        {MockATC.objects.filter(status="CANCELLED").count()}')
        self.stdout.write(f'  Enlistments:             {MockEnlistment.objects.count()}')
        self.stdout.write('='*50)
