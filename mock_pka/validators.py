"""
Validators for PhilHealth Mock PKA System.

Implements validation logic for PINs, ATCs, and other PhilHealth data.
"""
import re
from datetime import datetime


def validate_philhealth_pin(pin: str) -> tuple[bool, str]:
    """
    Validate PhilHealth PIN format and Mod-11 check digit.

    PhilHealth PIN is a 12-digit number where:
    - First 11 digits are the base number
    - 12th digit is the Mod-11 check digit

    Args:
        pin: 12-digit PhilHealth PIN

    Returns:
        Tuple of (is_valid, message)
    """
    # Remove any dashes or spaces
    clean_pin = pin.replace('-', '').replace(' ', '')

    if not clean_pin:
        return False, "PIN is required"

    if len(clean_pin) != 12:
        return False, f"PIN must be exactly 12 digits (got {len(clean_pin)})"

    if not clean_pin.isdigit():
        return False, "PIN must contain only digits"

    # Mod-11 check digit validation
    # Weights alternate: 1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1
    weights = [1, 2, 1, 2, 1, 2, 1, 2, 1, 2, 1]
    total = 0

    for i in range(11):
        product = int(clean_pin[i]) * weights[i]
        # If product >= 10, add the digits together
        if product >= 10:
            product = (product // 10) + (product % 10)
        total += product

    remainder = total % 10
    check_digit = (10 - remainder) % 10

    if int(clean_pin[11]) != check_digit:
        return False, f"Invalid check digit (expected {check_digit})"

    return True, "Valid PIN"


def validate_atc(atc: str) -> tuple[bool, str]:
    """
    Validate Authorization Transaction Code format.

    ATC must be:
    - Exactly 10 alphanumeric characters, OR
    - The string "WALKEDIN" (for walk-in patients)

    Args:
        atc: Authorization Transaction Code

    Returns:
        Tuple of (is_valid, message)
    """
    if not atc:
        return False, "ATC is required"

    # Check for walk-in
    if atc.upper() == "WALKEDIN":
        return True, "Walk-in patient"

    # Must be exactly 10 characters
    if len(atc) != 10:
        return False, f"ATC must be exactly 10 characters (got {len(atc)})"

    # Must be alphanumeric
    if not atc.isalnum():
        return False, "ATC must be alphanumeric"

    return True, "Valid ATC"


def validate_uppercase(text: str, field_name: str = "Field") -> tuple[bool, str]:
    """
    Validate that text is uppercase (PhilHealth requirement).

    Args:
        text: Text to validate
        field_name: Name of field for error message

    Returns:
        Tuple of (is_valid, message)
    """
    if not text:
        return True, "Empty string is valid"

    if text != text.upper():
        return False, f"{field_name} must be in uppercase"

    return True, "Valid uppercase"


def validate_date_format(date_str: str, format_str: str = "%Y-%m-%d") -> tuple[bool, str]:
    """
    Validate date string format.

    Args:
        date_str: Date string to validate
        format_str: Expected format (default: YYYY-MM-DD)

    Returns:
        Tuple of (is_valid, message)
    """
    if not date_str:
        return False, "Date is required"

    try:
        datetime.strptime(date_str, format_str)
        return True, "Valid date"
    except ValueError:
        return False, f"Invalid date format (expected {format_str})"


def validate_patient_type(patient_type: str) -> tuple[bool, str]:
    """
    Validate patient type code.

    Args:
        patient_type: MM (Member) or DD (Dependent)

    Returns:
        Tuple of (is_valid, message)
    """
    valid_types = ['MM', 'DD']

    if not patient_type:
        return False, "Patient type is required"

    if patient_type.upper() not in valid_types:
        return False, f"Patient type must be MM or DD (got {patient_type})"

    return True, "Valid patient type"


def validate_report_status(status: str) -> tuple[bool, str]:
    """
    Validate report status code.

    Args:
        status: U (Uploaded), V (Validated), F (Failed)

    Returns:
        Tuple of (is_valid, message)
    """
    valid_statuses = ['U', 'V', 'F']

    if not status:
        return False, "Report status is required"

    if status.upper() not in valid_statuses:
        return False, f"Report status must be U, V, or F (got {status})"

    return True, "Valid report status"


def validate_accreditation_no(accre_no: str) -> tuple[bool, str]:
    """
    Validate Healthcare Institution accreditation number.

    Must be exactly 9 digits.

    Args:
        accre_no: Accreditation number

    Returns:
        Tuple of (is_valid, message)
    """
    if not accre_no:
        return False, "Accreditation number is required"

    if len(accre_no) != 9:
        return False, f"Accreditation number must be 9 digits (got {len(accre_no)})"

    if not accre_no.isdigit():
        return False, "Accreditation number must contain only digits"

    return True, "Valid accreditation number"
