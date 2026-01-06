# PhilHealth Mock PKA - Integration Guide

Guide for integrating the Mock PKA system with your eKonsulta application.

---

## Overview

```
┌─────────────────────┐         ┌─────────────────────┐
│                     │         │                     │
│  eKonsulta System   │ ──────> │  Mock PKA Server    │
│  (localhost:8000)   │  HTTP   │  (localhost:8001)   │
│                     │ <────── │                     │
└─────────────────────┘         └─────────────────────┘
```

---

## Step 1: Start the Mock Server

```bash
# Terminal 1 - Mock PKA Server
cd C:\Users\SkieHackerYT\Desktop\PhilHealth_MockSys
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py load_mock_data
python manage.py runserver 8001
```

Verify it's running: `http://localhost:8001/api/status/`

---

## Step 2: Configure eKonsulta

Add to your eKonsulta `settings.py`:

```python
# =============================================================================
# PHILHEALTH PKA CONFIGURATION
# =============================================================================

PHILHEALTH_PKA = {
    # Use Mock server for development
    'BASE_URL': 'http://localhost:8001/api',

    # For production, use:
    # 'BASE_URL': 'https://pka.philhealth.gov.ph/api',

    # Credentials (from Mock system or real PhilHealth)
    'USERNAME': 'MOCK_HCI_USER',
    'PASSWORD': 'MOCK_HCI_PASS_2024',

    # Encryption key (32 characters for AES-256)
    'CIPHER_KEY': 'PHILHEALTHMOCK2024CIPHERKEY32BY',

    # Token management
    'TOKEN_REFRESH_THRESHOLD': 300,  # Refresh if less than 5 min left
}
```

---

## Step 3: Create PKA Client

Create `philhealth/pka_client.py` in your eKonsulta project:

```python
"""
PhilHealth Konsulta API (PKA) Client

Handles communication with PhilHealth PKA endpoints.
"""
import requests
import json
import base64
import hashlib
import os
from datetime import datetime, timedelta
from django.conf import settings
from django.core.cache import cache

from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad


class PKAClient:
    """Client for PhilHealth Konsulta API."""

    def __init__(self):
        self.config = settings.PHILHEALTH_PKA
        self.base_url = self.config['BASE_URL']
        self.cipher_key = self.config['CIPHER_KEY'].encode('utf-8')

    # =========================================================================
    # AUTHENTICATION
    # =========================================================================

    def get_token(self):
        """Get or refresh access token."""
        # Check cache first
        cached_token = cache.get('pka_access_token')
        if cached_token:
            return cached_token

        # Request new token
        response = requests.post(
            f"{self.base_url}/auth/token/",
            json={
                'username': self.config['USERNAME'],
                'password': self.config['PASSWORD'],
            }
        )

        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                token = data['data']['token']
                expires_in = data['data']['expires_in']

                # Cache with expiry buffer
                cache_timeout = expires_in - self.config.get('TOKEN_REFRESH_THRESHOLD', 300)
                cache.set('pka_access_token', token, cache_timeout)

                return token

        raise Exception(f"Failed to get token: {response.text}")

    def _get_headers(self):
        """Get headers with authentication."""
        return {
            'Authorization': f'Bearer {self.get_token()}',
            'Content-Type': 'application/json',
        }

    # =========================================================================
    # ENCRYPTION
    # =========================================================================

    def encrypt(self, plaintext: str) -> dict:
        """Encrypt data using AES-256-CBC."""
        iv = os.urandom(16)
        cipher = AES.new(self.cipher_key, AES.MODE_CBC, iv)
        padded = pad(plaintext.encode('utf-8'), AES.block_size)
        encrypted = cipher.encrypt(padded)

        return {
            'doc': base64.b64encode(encrypted).decode('utf-8'),
            'iv': base64.b64encode(iv).decode('utf-8'),
            'hash': hashlib.sha256(plaintext.encode('utf-8')).hexdigest(),
        }

    def decrypt(self, payload: dict) -> str:
        """Decrypt data from AES-256-CBC."""
        encrypted = base64.b64decode(payload['doc'])
        iv = base64.b64decode(payload['iv'])
        expected_hash = payload['hash']

        cipher = AES.new(self.cipher_key, AES.MODE_CBC, iv)
        decrypted = unpad(cipher.decrypt(encrypted), AES.block_size)
        plaintext = decrypted.decode('utf-8')

        # Verify hash
        actual_hash = hashlib.sha256(plaintext.encode('utf-8')).hexdigest()
        if actual_hash != expected_hash:
            raise ValueError("Hash verification failed")

        return plaintext

    # =========================================================================
    # MODULE 2: REGISTRATION VALIDATION
    # =========================================================================

    def is_member_registered(self, pin: str, birth_date: str = None) -> dict:
        """
        Check if member is registered with PhilHealth.

        Args:
            pin: 12-digit PhilHealth PIN
            birth_date: Optional YYYY-MM-DD for verification

        Returns:
            dict with is_registered and member_info
        """
        payload = {'pin': pin}
        if birth_date:
            payload['birth_date'] = birth_date

        response = requests.post(
            f"{self.base_url}/member/check/",
            headers=self._get_headers(),
            json=payload
        )

        data = response.json()
        if data.get('success'):
            return data['data']

        raise Exception(data.get('error', {}).get('message', 'Unknown error'))

    def get_beneficiaries_list(self, effectivity_year: str = None) -> dict:
        """
        Get list of registered beneficiaries.

        Args:
            effectivity_year: Optional year filter

        Returns:
            dict with total_count and beneficiaries list
        """
        params = {}
        if effectivity_year:
            params['effectivity_year'] = effectivity_year

        response = requests.get(
            f"{self.base_url}/member/list/",
            headers=self._get_headers(),
            params=params
        )

        data = response.json()
        if data.get('success'):
            return data['data']

        raise Exception(data.get('error', {}).get('message', 'Unknown error'))

    def is_atc_valid(self, atc: str, pin: str) -> dict:
        """
        Validate Authorization Transaction Code.

        Args:
            atc: 10-character ATC or "WALKEDIN"
            pin: Member's PhilHealth PIN

        Returns:
            dict with is_valid and atc_info
        """
        response = requests.post(
            f"{self.base_url}/atc/validate/",
            headers=self._get_headers(),
            json={'atc': atc, 'pin': pin}
        )

        data = response.json()
        if data.get('success'):
            return data['data']

        raise Exception(data.get('error', {}).get('message', 'Unknown error'))

    # =========================================================================
    # MODULE 3: KONSULTA REPORTING
    # =========================================================================

    def validate_report(self, xml_data: str) -> dict:
        """
        Validate XML report without submitting.

        Args:
            xml_data: Raw XML string

        Returns:
            dict with is_valid and validation_details
        """
        # Encrypt the XML
        encrypted = self.encrypt(xml_data)

        response = requests.post(
            f"{self.base_url}/report/validate/",
            headers=self._get_headers(),
            json={
                'xml_data': encrypted,
                'encrypted': True
            }
        )

        data = response.json()
        if data.get('success'):
            return data['data']

        raise Exception(data.get('error', {}).get('message', 'Unknown error'))

    def submit_report(self, xml_data: str, transmittal_id: str, report_type: str = '1') -> dict:
        """
        Submit encrypted XML report.

        Args:
            xml_data: Raw XML string
            transmittal_id: Transmittal ID
            report_type: '1' for First Tranche, '2' for Second Tranche

        Returns:
            dict with transaction_no and status
        """
        # Encrypt the XML
        encrypted = self.encrypt(xml_data)

        response = requests.post(
            f"{self.base_url}/report/submit/",
            headers=self._get_headers(),
            json={
                'xml_data': encrypted,
                'transmittal_id': transmittal_id,
                'report_type': report_type
            }
        )

        data = response.json()
        if data.get('success'):
            return data['data']

        raise Exception(data.get('error', {}).get('message', 'Unknown error'))

    def get_submission_status(self, transaction_no: str) -> dict:
        """
        Get status of a submitted report.

        Args:
            transaction_no: Transaction number from submit_report

        Returns:
            dict with status and details
        """
        response = requests.get(
            f"{self.base_url}/report/status/{transaction_no}/",
            headers=self._get_headers()
        )

        data = response.json()
        if data.get('success'):
            return data['data']

        raise Exception(data.get('error', {}).get('message', 'Unknown error'))


# Singleton instance
pka_client = PKAClient()
```

---

## Step 4: Usage Examples

### Check Member Registration

```python
from philhealth.pka_client import pka_client

# In a view or service
def verify_patient_philhealth(patient):
    try:
        result = pka_client.is_member_registered(
            pin=patient.philhealth_pin,
            birth_date=patient.birth_date.strftime('%Y-%m-%d')
        )

        if result['is_registered']:
            member_info = result['member_info']
            # Update local patient record if needed
            patient.philhealth_verified = True
            patient.save()
            return True, member_info
        else:
            return False, "Member not found in PhilHealth database"

    except Exception as e:
        return False, str(e)
```

### Validate ATC at Appointment

```python
def validate_appointment_atc(appointment):
    try:
        result = pka_client.is_atc_valid(
            atc=appointment.atc,
            pin=appointment.patient.philhealth_pin
        )

        if result['is_valid']:
            appointment.atc_validated = True
            appointment.atc_validation_date = timezone.now()
            appointment.save()
            return True, result['atc_info']
        else:
            return False, result.get('reason', 'Invalid ATC')

    except Exception as e:
        return False, str(e)
```

### Submit Monthly Report

```python
def submit_monthly_report(facility, month, year):
    # Generate XML (implement your XML generator)
    xml_data = generate_first_tranche_xml(facility, month, year)

    # Generate transmittal ID
    transmittal_id = f"R{facility.accreditation_no}{year}{str(month).zfill(2)}00001"

    try:
        result = pka_client.submit_report(
            xml_data=xml_data,
            transmittal_id=transmittal_id,
            report_type='1'
        )

        # Save submission record
        TransmittalReport.objects.create(
            facility=facility,
            transmittal_id=transmittal_id,
            transaction_no=result['transaction_no'],
            status='SUBMITTED',
            submitted_at=timezone.now()
        )

        return True, result

    except Exception as e:
        return False, str(e)
```

---

## Step 5: Testing the Integration

### Test 1: API Connection
```python
# In Django shell
python manage.py shell

from philhealth.pka_client import pka_client

# Test token generation
token = pka_client.get_token()
print(f"Token: {token[:20]}...")
```

### Test 2: Member Lookup
```python
result = pka_client.is_member_registered('012345678903')
print(result)
```

### Test 3: ATC Validation
```python
result = pka_client.is_atc_valid('ATC000000124', '012345678903')
print(result)

# Test walk-in
result = pka_client.is_atc_valid('WALKEDIN', '012345678903')
print(result)
```

---

## Switching to Production

When ready for PhilHealth certification:

1. Update `settings.py`:
```python
PHILHEALTH_PKA = {
    'BASE_URL': 'https://pka.philhealth.gov.ph/api',  # Real endpoint
    'USERNAME': 'YOUR_REAL_USERNAME',
    'PASSWORD': 'YOUR_REAL_PASSWORD',
    'CIPHER_KEY': 'YOUR_REAL_32_CHAR_CIPHER_KEY',
}
```

2. No code changes needed in `pka_client.py` - it reads from settings.

---

## Troubleshooting

### Connection Refused
```
requests.exceptions.ConnectionError: Connection refused
```
**Solution:** Make sure Mock server is running on port 8001.

### Invalid Token
```
{"error": {"code": "AUTH004", "message": "Invalid or expired token"}}
```
**Solution:** Clear token cache: `cache.delete('pka_access_token')`

### Encryption Error
```
Decryption failed: Incorrect padding
```
**Solution:** Verify cipher key is exactly 32 characters.

### Member Not Found
```
{"is_registered": false}
```
**Solution:** Load mock data: `python manage.py load_mock_data`
