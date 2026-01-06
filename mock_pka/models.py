"""
Models for PhilHealth Mock PKA System.

These models simulate the PhilHealth database for testing purposes.
"""
import uuid
import hashlib
from datetime import timedelta
from django.db import models
from django.utils import timezone


class MockHealthcareInstitution(models.Model):
    """
    Mock Healthcare Institution (HCI) - represents registered facilities.
    """
    accreditation_no = models.CharField(
        max_length=9,
        unique=True,
        help_text="9-digit PhilHealth accreditation number"
    )
    pmcc_no = models.CharField(
        max_length=6,
        help_text="6-digit PMCC number"
    )
    facility_name = models.CharField(max_length=255)
    address = models.TextField(blank=True)

    # PKA Credentials
    pka_username = models.CharField(max_length=100, unique=True)
    pka_password = models.CharField(max_length=255)  # Stored hashed
    cipher_key = models.CharField(
        max_length=32,
        help_text="32-character cipher key for AES-256"
    )
    software_cert_id = models.CharField(max_length=50, blank=True)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Healthcare Institution"
        verbose_name_plural = "Healthcare Institutions"

    def __str__(self):
        return f"{self.accreditation_no} - {self.facility_name}"

    def check_password(self, raw_password):
        """Verify password against stored hash."""
        hashed = hashlib.sha256(raw_password.encode()).hexdigest()
        return self.pka_password == hashed

    def set_password(self, raw_password):
        """Hash and store password."""
        self.pka_password = hashlib.sha256(raw_password.encode()).hexdigest()


class MockMember(models.Model):
    """
    Mock PhilHealth Member - represents registered beneficiaries.
    """
    MEMBER_TYPE_CHOICES = [
        ('MM', 'Member'),
        ('DD', 'Dependent'),
    ]

    RELATIONSHIP_CHOICES = [
        ('S', 'Spouse'),
        ('C', 'Child'),
        ('P', 'Parent'),
    ]

    MEMBERSHIP_STATUS_CHOICES = [
        ('A', 'Active'),
        ('I', 'Inactive'),
        ('S', 'Suspended'),
    ]

    pin = models.CharField(
        max_length=12,
        unique=True,
        help_text="12-digit PhilHealth Identification Number"
    )
    member_type = models.CharField(max_length=2, choices=MEMBER_TYPE_CHOICES)

    # For dependents
    principal_pin = models.CharField(
        max_length=12,
        blank=True,
        null=True,
        help_text="PIN of the principal member (for dependents)"
    )
    relationship = models.CharField(
        max_length=1,
        choices=RELATIONSHIP_CHOICES,
        blank=True,
        null=True
    )

    # Personal Information
    last_name = models.CharField(max_length=100)
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    suffix = models.CharField(max_length=10, blank=True)
    birth_date = models.DateField()
    gender = models.CharField(max_length=1, choices=[('M', 'Male'), ('F', 'Female')])

    # Membership details
    membership_status = models.CharField(
        max_length=1,
        choices=MEMBERSHIP_STATUS_CHOICES,
        default='A'
    )
    effectivity_date = models.DateField(null=True, blank=True)

    # Address
    address = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Member"
        verbose_name_plural = "Members"
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f"{self.pin} - {self.last_name}, {self.first_name}"

    @property
    def full_name(self):
        parts = [self.last_name, self.first_name]
        if self.middle_name:
            parts.append(self.middle_name[0] + '.')
        if self.suffix:
            parts.append(self.suffix)
        return ' '.join(parts)

    @staticmethod
    def validate_pin_format(pin):
        """Validate PhilHealth PIN format with Mod-11 check digit."""
        if not pin or len(pin) != 12:
            return False, "PIN must be exactly 12 digits"

        if not pin.isdigit():
            return False, "PIN must contain only digits"

        # Mod-11 check digit validation
        weights = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1]
        total = 0

        for i in range(11):
            product = int(pin[i]) * weights[i]
            if product >= 10:
                product = (product // 10) + (product % 10)
            total += product

        remainder = total % 10
        check_digit = (10 - remainder) % 10

        if int(pin[11]) != check_digit:
            return False, "Invalid check digit"

        return True, "Valid PIN"


class MockATC(models.Model):
    """
    Mock Authorization Transaction Code.
    ATCs are issued for scheduled consultations.
    """
    STATUS_CHOICES = [
        ('VALID', 'Valid'),
        ('USED', 'Used'),
        ('EXPIRED', 'Expired'),
        ('CANCELLED', 'Cancelled'),
    ]

    atc_code = models.CharField(
        max_length=10,
        unique=True,
        help_text="10-character Authorization Transaction Code"
    )
    member = models.ForeignKey(
        MockMember,
        on_delete=models.CASCADE,
        related_name='atc_codes'
    )
    facility = models.ForeignKey(
        MockHealthcareInstitution,
        on_delete=models.CASCADE,
        related_name='atc_codes',
        null=True,
        blank=True
    )

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='VALID')
    issue_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField()
    used_date = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Authorization Transaction Code"
        verbose_name_plural = "Authorization Transaction Codes"

    def __str__(self):
        return f"{self.atc_code} - {self.member.pin}"

    @property
    def is_valid(self):
        if self.status != 'VALID':
            return False
        if self.expiry_date < timezone.now().date():
            return False
        return True


class MockAccessToken(models.Model):
    """
    Mock Access Token for API authentication.
    """
    facility = models.ForeignKey(
        MockHealthcareInstitution,
        on_delete=models.CASCADE,
        related_name='tokens'
    )
    token = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_revoked = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Access Token"
        verbose_name_plural = "Access Tokens"

    def __str__(self):
        return f"Token for {self.facility.facility_name}"

    @property
    def is_valid(self):
        if self.is_revoked:
            return False
        if self.expires_at < timezone.now():
            return False
        return True

    @classmethod
    def generate_token(cls, facility, expiry_seconds=3600):
        """Generate a new access token for a facility."""
        token_string = str(uuid.uuid4()).replace('-', '') + str(uuid.uuid4()).replace('-', '')
        expires_at = timezone.now() + timedelta(seconds=expiry_seconds)

        return cls.objects.create(
            facility=facility,
            token=token_string,
            expires_at=expires_at
        )


class MockSubmission(models.Model):
    """
    Mock Report Submission - tracks XML submissions.
    """
    STATUS_CHOICES = [
        ('RECEIVED', 'Received'),
        ('VALIDATING', 'Validating'),
        ('VALIDATED', 'Validated'),
        ('REJECTED', 'Rejected'),
        ('PROCESSED', 'Processed'),
    ]

    REPORT_TYPE_CHOICES = [
        ('1', 'First Tranche (Monthly)'),
        ('2', 'Second Tranche (Year-end)'),
    ]

    facility = models.ForeignKey(
        MockHealthcareInstitution,
        on_delete=models.CASCADE,
        related_name='submissions'
    )

    transaction_no = models.CharField(
        max_length=50,
        unique=True,
        help_text="PhilHealth-assigned transaction number"
    )
    transmittal_id = models.CharField(max_length=50)
    report_type = models.CharField(max_length=1, choices=REPORT_TYPE_CHOICES)

    # Counts from the submission
    enlistment_count = models.IntegerField(default=0)
    profile_count = models.IntegerField(default=0)
    consultation_count = models.IntegerField(default=0)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='RECEIVED')
    validation_remarks = models.TextField(blank=True)
    error_details = models.JSONField(default=list, blank=True)

    # Store the raw XML for reference
    raw_xml = models.TextField(blank=True)

    submitted_at = models.DateTimeField(auto_now_add=True)
    validated_at = models.DateTimeField(null=True, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Submission"
        verbose_name_plural = "Submissions"
        ordering = ['-submitted_at']

    def __str__(self):
        return f"{self.transaction_no} - {self.facility.facility_name}"

    @classmethod
    def generate_transaction_no(cls):
        """Generate a unique transaction number."""
        prefix = "PKA"
        timestamp = timezone.now().strftime("%Y%m%d%H%M%S")
        random_part = str(uuid.uuid4().int)[:6]
        return f"{prefix}{timestamp}{random_part}"


class MockEnlistment(models.Model):
    """
    Mock Enlistment Record - tracks member enlistment at facilities.
    """
    STATUS_CHOICES = [
        ('1', 'Active'),
        ('2', 'Cancelled'),
        ('3', 'Transferred'),
    ]

    PACKAGE_CHOICES = [
        ('K', 'Konsulta'),
        ('P', 'PCB1'),
        ('E', 'Expanded'),
    ]

    member = models.ForeignKey(
        MockMember,
        on_delete=models.CASCADE,
        related_name='enlistments'
    )
    facility = models.ForeignKey(
        MockHealthcareInstitution,
        on_delete=models.CASCADE,
        related_name='enlistments'
    )

    hci_case_no = models.CharField(max_length=30, unique=True)
    effectivity_year = models.CharField(max_length=4)
    package_type = models.CharField(max_length=1, choices=PACKAGE_CHOICES, default='K')
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default='1')

    enlistment_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Enlistment"
        verbose_name_plural = "Enlistments"
        unique_together = ['member', 'facility', 'effectivity_year']

    def __str__(self):
        return f"{self.hci_case_no} - {self.member.full_name}"


class APILog(models.Model):
    """
    Log of all API calls for debugging and monitoring.
    """
    endpoint = models.CharField(max_length=255)
    method = models.CharField(max_length=10)
    facility = models.ForeignKey(
        MockHealthcareInstitution,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='api_logs'
    )

    request_body = models.TextField(blank=True)
    response_body = models.TextField(blank=True)
    status_code = models.IntegerField(default=200)

    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=500, blank=True)

    duration_ms = models.IntegerField(default=0, help_text="Response time in milliseconds")
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "API Log"
        verbose_name_plural = "API Logs"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.method} {self.endpoint} - {self.status_code}"
