"""
API Views for PhilHealth Mock PKA System.

Simulates the PhilHealth Konsulta API (PKA) endpoints.
"""
import xml.etree.ElementTree as ET
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import (
    MockHealthcareInstitution,
    MockMember,
    MockATC,
    MockAccessToken,
    MockSubmission,
    MockEnlistment,
)
from .validators import validate_philhealth_pin, validate_atc
from .encryption import PKAEncryption


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_token_from_header(request):
    """Extract and validate token from Authorization header."""
    auth_header = request.headers.get('Authorization', '')

    if not auth_header.startswith('Bearer '):
        return None, "Missing or invalid Authorization header"

    token_string = auth_header[7:]  # Remove 'Bearer ' prefix

    try:
        token = MockAccessToken.objects.get(token=token_string)
        if not token.is_valid:
            return None, "Token expired or revoked"
        return token, None
    except MockAccessToken.DoesNotExist:
        return None, "Invalid token"


def create_error_response(code, message, details=None):
    """Create standardized error response."""
    response = {
        'success': False,
        'error': {
            'code': code,
            'message': message,
        }
    }
    if details:
        response['error']['details'] = details
    return response


def create_success_response(data=None, message="Success"):
    """Create standardized success response."""
    response = {
        'success': True,
        'message': message,
    }
    if data:
        response['data'] = data
    return response


# =============================================================================
# MODULE 1: AUTHENTICATION
# =============================================================================

@api_view(['POST'])
def get_token(request):
    """
    GTM - Generate Token Module

    Authenticates HCI credentials and returns an access token.

    Request Body:
    {
        "username": "HCI_USERNAME",
        "password": "HCI_PASSWORD"
    }

    Response:
    {
        "success": true,
        "data": {
            "token": "access_token_string",
            "expires_in": 3600,
            "token_type": "Bearer"
        }
    }
    """
    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return Response(
            create_error_response('AUTH001', 'Username and password are required'),
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        facility = MockHealthcareInstitution.objects.get(pka_username=username)

        if not facility.is_active:
            return Response(
                create_error_response('AUTH003', 'Facility account is inactive'),
                status=status.HTTP_403_FORBIDDEN
            )

        if not facility.check_password(password):
            return Response(
                create_error_response('AUTH002', 'Invalid credentials'),
                status=status.HTTP_401_UNAUTHORIZED
            )

        # Generate new token
        expiry_seconds = settings.MOCK_API.get('TOKEN_EXPIRY_SECONDS', 3600)
        token = MockAccessToken.generate_token(facility, expiry_seconds)

        return Response(create_success_response({
            'token': token.token,
            'expires_in': expiry_seconds,
            'token_type': 'Bearer',
            'facility_name': facility.facility_name,
            'accreditation_no': facility.accreditation_no,
        }))

    except MockHealthcareInstitution.DoesNotExist:
        return Response(
            create_error_response('AUTH002', 'Invalid credentials'),
            status=status.HTTP_401_UNAUTHORIZED
        )


@api_view(['POST'])
def revoke_token(request):
    """
    Revoke an access token.
    """
    token, error = get_token_from_header(request)
    if error:
        return Response(
            create_error_response('AUTH004', error),
            status=status.HTTP_401_UNAUTHORIZED
        )

    token.is_revoked = True
    token.save()

    return Response(create_success_response(message='Token revoked successfully'))


# =============================================================================
# MODULE 2: REGISTRATION VALIDATION
# =============================================================================

@api_view(['POST'])
def is_member_registered(request):
    """
    MDRC - Member/Dependent Registration Check

    Verifies if a member or dependent is registered with PhilHealth.

    Request Body:
    {
        "pin": "123456789012",
        "birth_date": "1990-01-15"  // Optional, for additional verification
    }

    Response:
    {
        "success": true,
        "data": {
            "is_registered": true,
            "member_info": {
                "pin": "123456789012",
                "member_type": "MM",
                "last_name": "DELA CRUZ",
                "first_name": "JUAN",
                "middle_name": "SANTOS",
                "birth_date": "1990-01-15",
                "membership_status": "A"
            }
        }
    }
    """
    token, error = get_token_from_header(request)
    if error:
        return Response(
            create_error_response('AUTH004', error),
            status=status.HTTP_401_UNAUTHORIZED
        )

    pin = request.data.get('pin', '').replace('-', '').replace(' ', '')
    birth_date = request.data.get('birth_date')

    # Validate PIN format
    is_valid, message = validate_philhealth_pin(pin)
    if not is_valid:
        return Response(
            create_error_response('PIN001', message),
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        member = MockMember.objects.get(pin=pin)

        # Optional birth date verification
        if birth_date:
            member_bdate = member.birth_date.strftime('%Y-%m-%d')
            if member_bdate != birth_date:
                return Response(
                    create_error_response('MEMBER002', 'Birth date does not match'),
                    status=status.HTTP_400_BAD_REQUEST
                )

        member_info = {
            'pin': member.pin,
            'member_type': member.member_type,
            'last_name': member.last_name,
            'first_name': member.first_name,
            'middle_name': member.middle_name,
            'suffix': member.suffix,
            'birth_date': member.birth_date.strftime('%Y-%m-%d'),
            'gender': member.gender,
            'membership_status': member.membership_status,
        }

        # Include principal info for dependents
        if member.member_type == 'DD' and member.principal_pin:
            member_info['principal_pin'] = member.principal_pin
            member_info['relationship'] = member.relationship

        return Response(create_success_response({
            'is_registered': True,
            'member_info': member_info
        }))

    except MockMember.DoesNotExist:
        return Response(create_success_response({
            'is_registered': False,
            'member_info': None
        }))


@api_view(['GET'])
def extract_registration_list(request):
    """
    ERL - Extract Registration List

    Downloads the list of registered beneficiaries for a facility.

    Query Parameters:
    - effectivity_year: Year filter (optional)
    - status: Enlistment status filter (optional)

    Response:
    {
        "success": true,
        "data": {
            "total_count": 150,
            "beneficiaries": [...]
        }
    }
    """
    token, error = get_token_from_header(request)
    if error:
        return Response(
            create_error_response('AUTH004', error),
            status=status.HTTP_401_UNAUTHORIZED
        )

    facility = token.facility
    effectivity_year = request.query_params.get('effectivity_year')
    enlistment_status = request.query_params.get('status')

    # Get enlistments for this facility
    enlistments = MockEnlistment.objects.filter(facility=facility)

    if effectivity_year:
        enlistments = enlistments.filter(effectivity_year=effectivity_year)
    if enlistment_status:
        enlistments = enlistments.filter(status=enlistment_status)

    beneficiaries = []
    for enlistment in enlistments.select_related('member'):
        member = enlistment.member
        beneficiaries.append({
            'hci_case_no': enlistment.hci_case_no,
            'pin': member.pin,
            'member_type': member.member_type,
            'last_name': member.last_name,
            'first_name': member.first_name,
            'middle_name': member.middle_name,
            'birth_date': member.birth_date.strftime('%Y-%m-%d'),
            'effectivity_year': enlistment.effectivity_year,
            'package_type': enlistment.package_type,
            'enlistment_status': enlistment.status,
            'enlistment_date': enlistment.enlistment_date.strftime('%Y-%m-%d'),
        })

    return Response(create_success_response({
        'total_count': len(beneficiaries),
        'facility': {
            'accreditation_no': facility.accreditation_no,
            'facility_name': facility.facility_name,
        },
        'beneficiaries': beneficiaries
    }))


@api_view(['POST'])
def is_atc_valid(request):
    """
    ATCV - Authorization Transaction Code Validation

    Validates an ATC for a specific member.

    Request Body:
    {
        "atc": "ABC1234567",
        "pin": "123456789012"
    }

    Response:
    {
        "success": true,
        "data": {
            "is_valid": true,
            "atc_info": {
                "atc": "ABC1234567",
                "status": "VALID",
                "expiry_date": "2024-12-31"
            }
        }
    }
    """
    token, error = get_token_from_header(request)
    if error:
        return Response(
            create_error_response('AUTH004', error),
            status=status.HTTP_401_UNAUTHORIZED
        )

    atc_code = request.data.get('atc', '')
    pin = request.data.get('pin', '').replace('-', '').replace(' ', '')

    # Handle walk-in
    if atc_code.upper() == 'WALKEDIN':
        return Response(create_success_response({
            'is_valid': True,
            'is_walkin': True,
            'atc_info': {
                'atc': 'WALKEDIN',
                'status': 'WALKIN',
            }
        }))

    # Validate ATC format
    is_valid, message = validate_atc(atc_code)
    if not is_valid:
        return Response(
            create_error_response('ATC001', message),
            status=status.HTTP_400_BAD_REQUEST
        )

    # Validate PIN
    is_valid, message = validate_philhealth_pin(pin)
    if not is_valid:
        return Response(
            create_error_response('PIN001', message),
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        atc = MockATC.objects.select_related('member').get(atc_code=atc_code)

        # Verify ATC belongs to the member
        if atc.member.pin != pin:
            return Response(create_success_response({
                'is_valid': False,
                'reason': 'ATC does not belong to this member',
                'atc_info': None
            }))

        # Check if ATC is valid
        if not atc.is_valid:
            reason = 'ATC is expired' if atc.expiry_date < timezone.now().date() else f'ATC status is {atc.status}'
            return Response(create_success_response({
                'is_valid': False,
                'reason': reason,
                'atc_info': {
                    'atc': atc.atc_code,
                    'status': atc.status,
                    'expiry_date': atc.expiry_date.strftime('%Y-%m-%d'),
                }
            }))

        return Response(create_success_response({
            'is_valid': True,
            'is_walkin': False,
            'atc_info': {
                'atc': atc.atc_code,
                'status': atc.status,
                'issue_date': atc.issue_date.strftime('%Y-%m-%d'),
                'expiry_date': atc.expiry_date.strftime('%Y-%m-%d'),
            }
        }))

    except MockATC.DoesNotExist:
        return Response(create_success_response({
            'is_valid': False,
            'reason': 'ATC not found',
            'atc_info': None
        }))


# =============================================================================
# MODULE 3: KONSULTA REPORTING
# =============================================================================

@api_view(['POST'])
def validate_report(request):
    """
    VKR - Validate Konsulta Report

    Pre-validates an XML report without submitting.

    Request Body:
    {
        "xml_data": "<encrypted payload or raw XML>",
        "encrypted": true/false
    }

    Response:
    {
        "success": true,
        "data": {
            "is_valid": true,
            "validation_details": {...}
        }
    }
    """
    token, error = get_token_from_header(request)
    if error:
        return Response(
            create_error_response('AUTH004', error),
            status=status.HTTP_401_UNAUTHORIZED
        )

    xml_data = request.data.get('xml_data')
    is_encrypted = request.data.get('encrypted', False)

    if not xml_data:
        return Response(
            create_error_response('XML001', 'XML data is required'),
            status=status.HTTP_400_BAD_REQUEST
        )

    # Decrypt if needed
    if is_encrypted:
        try:
            cipher_key = token.facility.cipher_key
            encryption = PKAEncryption(cipher_key)
            xml_data = encryption.decrypt(xml_data)
        except Exception as e:
            return Response(
                create_error_response('ENC001', f'Decryption failed: {str(e)}'),
                status=status.HTTP_400_BAD_REQUEST
            )

    # Parse and validate XML
    validation_errors = []
    validation_warnings = []
    counts = {
        'enlistment': 0,
        'profile': 0,
        'consultation': 0,
    }

    try:
        root = ET.fromstring(xml_data)

        # Check for PCB header
        pcb = root.find('.//PCB')
        if pcb is None:
            validation_errors.append('Missing PCB header element')
        else:
            # Validate required PCB attributes
            required_attrs = ['pSoftCertID', 'pUser', 'pTransmittalID']
            for attr in required_attrs:
                if not pcb.get(attr):
                    validation_errors.append(f'Missing required attribute: {attr}')

        # Count records
        counts['enlistment'] = len(root.findall('.//ENLISTMENT'))
        counts['profile'] = len(root.findall('.//PROFILE'))
        counts['consultation'] = len(root.findall('.//SOAP'))

        # Validate individual records (basic checks)
        for enlistment in root.findall('.//ENLISTMENT'):
            pin = enlistment.get('pPIN', '')
            is_valid, msg = validate_philhealth_pin(pin)
            if not is_valid:
                validation_errors.append(f'Invalid PIN in enlistment: {pin} - {msg}')

        for soap in root.findall('.//SOAP'):
            atc = soap.get('pATC', '')
            is_valid, msg = validate_atc(atc)
            if not is_valid:
                validation_warnings.append(f'Invalid ATC in consultation: {atc} - {msg}')

    except ET.ParseError as e:
        return Response(
            create_error_response('XML002', f'XML parse error: {str(e)}'),
            status=status.HTTP_400_BAD_REQUEST
        )

    is_valid = len(validation_errors) == 0

    return Response(create_success_response({
        'is_valid': is_valid,
        'validation_details': {
            'errors': validation_errors,
            'warnings': validation_warnings,
            'record_counts': counts,
        }
    }))


@api_view(['POST'])
def submit_report(request):
    """
    SKR - Submit Konsulta Report

    Submits an encrypted XML report to PhilHealth.

    Request Body:
    {
        "xml_data": {
            "doc": "<base64 encrypted>",
            "iv": "<base64 iv>",
            "hash": "<sha256 hash>"
        },
        "transmittal_id": "R1234567892024010001",
        "report_type": "1"  // 1=First Tranche, 2=Second Tranche
    }

    Response:
    {
        "success": true,
        "data": {
            "transaction_no": "PKA20240115123456789012",
            "status": "RECEIVED",
            "message": "Report submitted successfully"
        }
    }
    """
    token, error = get_token_from_header(request)
    if error:
        return Response(
            create_error_response('AUTH004', error),
            status=status.HTTP_401_UNAUTHORIZED
        )

    xml_data = request.data.get('xml_data')
    transmittal_id = request.data.get('transmittal_id')
    report_type = request.data.get('report_type', '1')

    if not xml_data:
        return Response(
            create_error_response('XML001', 'XML data is required'),
            status=status.HTTP_400_BAD_REQUEST
        )

    if not transmittal_id:
        return Response(
            create_error_response('TRANS001', 'Transmittal ID is required'),
            status=status.HTTP_400_BAD_REQUEST
        )

    # Decrypt XML
    try:
        cipher_key = token.facility.cipher_key
        encryption = PKAEncryption(cipher_key)

        if isinstance(xml_data, dict) and 'doc' in xml_data:
            raw_xml = encryption.decrypt(xml_data)
        else:
            raw_xml = xml_data
    except Exception as e:
        return Response(
            create_error_response('ENC001', f'Decryption failed: {str(e)}'),
            status=status.HTTP_400_BAD_REQUEST
        )

    # Parse XML and extract counts
    try:
        root = ET.fromstring(raw_xml)
        enlistment_count = len(root.findall('.//ENLISTMENT'))
        profile_count = len(root.findall('.//PROFILE'))
        consultation_count = len(root.findall('.//SOAP'))
    except ET.ParseError:
        enlistment_count = 0
        profile_count = 0
        consultation_count = 0

    # Generate transaction number and create submission record
    transaction_no = MockSubmission.generate_transaction_no()

    submission = MockSubmission.objects.create(
        facility=token.facility,
        transaction_no=transaction_no,
        transmittal_id=transmittal_id,
        report_type=report_type,
        enlistment_count=enlistment_count,
        profile_count=profile_count,
        consultation_count=consultation_count,
        status='RECEIVED',
        raw_xml=raw_xml,
    )

    return Response(create_success_response({
        'transaction_no': transaction_no,
        'transmittal_id': transmittal_id,
        'status': 'RECEIVED',
        'submitted_at': submission.submitted_at.isoformat(),
        'record_counts': {
            'enlistment': enlistment_count,
            'profile': profile_count,
            'consultation': consultation_count,
        },
        'message': 'Report submitted successfully. Processing will begin shortly.'
    }))


@api_view(['GET'])
def get_submission_status(request, transaction_no):
    """
    Get the status of a submitted report.

    Response:
    {
        "success": true,
        "data": {
            "transaction_no": "PKA...",
            "status": "VALIDATED",
            "validation_remarks": "...",
            ...
        }
    }
    """
    token, error = get_token_from_header(request)
    if error:
        return Response(
            create_error_response('AUTH004', error),
            status=status.HTTP_401_UNAUTHORIZED
        )

    try:
        submission = MockSubmission.objects.get(
            transaction_no=transaction_no,
            facility=token.facility
        )

        return Response(create_success_response({
            'transaction_no': submission.transaction_no,
            'transmittal_id': submission.transmittal_id,
            'report_type': submission.get_report_type_display(),
            'status': submission.status,
            'validation_remarks': submission.validation_remarks,
            'error_details': submission.error_details,
            'record_counts': {
                'enlistment': submission.enlistment_count,
                'profile': submission.profile_count,
                'consultation': submission.consultation_count,
            },
            'submitted_at': submission.submitted_at.isoformat(),
            'validated_at': submission.validated_at.isoformat() if submission.validated_at else None,
            'processed_at': submission.processed_at.isoformat() if submission.processed_at else None,
        }))

    except MockSubmission.DoesNotExist:
        return Response(
            create_error_response('TRANS002', 'Transaction not found'),
            status=status.HTTP_404_NOT_FOUND
        )


# =============================================================================
# UTILITY ENDPOINTS
# =============================================================================

@api_view(['GET'])
def api_status(request):
    """
    Health check endpoint - no authentication required.
    """
    return Response({
        'status': 'online',
        'service': 'PhilHealth Mock PKA API',
        'version': '1.0.0',
        'timestamp': timezone.now().isoformat(),
    })


@api_view(['POST'])
def validate_pin(request):
    """
    Utility endpoint to validate PIN format (no auth required).
    Useful for client-side validation.
    """
    pin = request.data.get('pin', '')
    is_valid, message = validate_philhealth_pin(pin)

    return Response({
        'pin': pin,
        'is_valid': is_valid,
        'message': message,
    })
