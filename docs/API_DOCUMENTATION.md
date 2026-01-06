# PhilHealth Mock PKA - API Documentation

Complete API reference for the PhilHealth Mock PKA System.

---

## Base URL

```
Development: http://localhost:8001/api
```

---

## Authentication

All endpoints except `/api/status/` and `/api/validate-pin/` require authentication.

### Getting a Token

```http
POST /api/auth/token/
Content-Type: application/json

{
  "username": "MOCK_HCI_USER",
  "password": "MOCK_HCI_PASS_2024"
}
```

### Using the Token

Include the token in the Authorization header:

```http
Authorization: Bearer <your_token_here>
```

---

## Response Format

All responses follow this structure:

### Success Response
```json
{
  "success": true,
  "message": "Success",
  "data": { ... }
}
```

### Error Response
```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable error message",
    "details": { ... }
  }
}
```

---

## Error Codes

| Code | Description |
|------|-------------|
| `AUTH001` | Username and password required |
| `AUTH002` | Invalid credentials |
| `AUTH003` | Facility account inactive |
| `AUTH004` | Invalid or expired token |
| `PIN001` | Invalid PIN format |
| `ATC001` | Invalid ATC format |
| `MEMBER002` | Birth date mismatch |
| `XML001` | XML data required |
| `XML002` | XML parse error |
| `ENC001` | Encryption/decryption error |
| `TRANS001` | Transmittal ID required |
| `TRANS002` | Transaction not found |

---

## Endpoints

### Health Check

#### GET /api/status/
Check if the API is online.

**Authentication:** Not required

**Response:**
```json
{
  "status": "online",
  "service": "PhilHealth Mock PKA API",
  "version": "1.0.0",
  "timestamp": "2024-12-22T10:30:00+08:00"
}
```

---

### PIN Validation Utility

#### POST /api/validate-pin/
Validate PhilHealth PIN format (Mod-11 check digit).

**Authentication:** Not required

**Request:**
```json
{
  "pin": "012345678903"
}
```

**Response:**
```json
{
  "pin": "012345678903",
  "is_valid": true,
  "message": "Valid PIN"
}
```

---

## Module 1: Authentication

### POST /api/auth/token/
Generate an access token.

**Request:**
```json
{
  "username": "MOCK_HCI_USER",
  "password": "MOCK_HCI_PASS_2024"
}
```

**Success Response:**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "token": "abc123def456...",
    "expires_in": 3600,
    "token_type": "Bearer",
    "facility_name": "MOCK CITY HEALTH CENTER",
    "accreditation_no": "123456789"
  }
}
```

**Error Response (Invalid Credentials):**
```json
{
  "success": false,
  "error": {
    "code": "AUTH002",
    "message": "Invalid credentials"
  }
}
```

---

### POST /api/auth/revoke/
Revoke the current access token.

**Headers:**
```http
Authorization: Bearer <token>
```

**Response:**
```json
{
  "success": true,
  "message": "Token revoked successfully"
}
```

---

## Module 2: Registration Validation

### POST /api/member/check/
Check if a member is registered with PhilHealth.

**Headers:**
```http
Authorization: Bearer <token>
Content-Type: application/json
```

**Request:**
```json
{
  "pin": "012345678903",
  "birth_date": "1985-05-15"  // Optional
}
```

**Success Response (Member Found):**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "is_registered": true,
    "member_info": {
      "pin": "012345678903",
      "member_type": "MM",
      "last_name": "DELA CRUZ",
      "first_name": "JUAN",
      "middle_name": "SANTOS",
      "suffix": "",
      "birth_date": "1985-05-15",
      "gender": "M",
      "membership_status": "A"
    }
  }
}
```

**Success Response (Member Not Found):**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "is_registered": false,
    "member_info": null
  }
}
```

**Response for Dependent:**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "is_registered": true,
    "member_info": {
      "pin": "012345678911",
      "member_type": "DD",
      "last_name": "DELA CRUZ",
      "first_name": "MARIA",
      "principal_pin": "012345678903",
      "relationship": "S",
      ...
    }
  }
}
```

---

### GET /api/member/list/
Get list of registered beneficiaries for the facility.

**Headers:**
```http
Authorization: Bearer <token>
```

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `effectivity_year` | string | Filter by year (e.g., "2024") |
| `status` | string | Filter by status (1=Active, 2=Cancelled, 3=Transferred) |

**Example:**
```http
GET /api/member/list/?effectivity_year=2024&status=1
```

**Response:**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "total_count": 3,
    "facility": {
      "accreditation_no": "123456789",
      "facility_name": "MOCK CITY HEALTH CENTER"
    },
    "beneficiaries": [
      {
        "hci_case_no": "T123456789202412001",
        "pin": "012345678903",
        "member_type": "MM",
        "last_name": "DELA CRUZ",
        "first_name": "JUAN",
        "middle_name": "SANTOS",
        "birth_date": "1985-05-15",
        "effectivity_year": "2024",
        "package_type": "K",
        "enlistment_status": "1",
        "enlistment_date": "2024-01-15"
      },
      ...
    ]
  }
}
```

---

### POST /api/atc/validate/
Validate an Authorization Transaction Code.

**Headers:**
```http
Authorization: Bearer <token>
Content-Type: application/json
```

**Request:**
```json
{
  "atc": "ATC0000001",
  "pin": "012345678903"
}
```

**Success Response (Valid ATC):**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "is_valid": true,
    "is_walkin": false,
    "atc_info": {
      "atc": "ATC0000001",
      "status": "VALID",
      "issue_date": "2024-12-01",
      "expiry_date": "2024-12-31"
    }
  }
}
```

**Success Response (Walk-in):**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "is_valid": true,
    "is_walkin": true,
    "atc_info": {
      "atc": "WALKEDIN",
      "status": "WALKIN"
    }
  }
}
```

**Success Response (Invalid ATC):**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "is_valid": false,
    "reason": "ATC is expired",
    "atc_info": {
      "atc": "ATCEXP00001",
      "status": "EXPIRED",
      "expiry_date": "2024-11-01"
    }
  }
}
```

---

## Module 3: Konsulta Reporting

### POST /api/report/validate/
Pre-validate an XML report without submitting.

**Headers:**
```http
Authorization: Bearer <token>
Content-Type: application/json
```

**Request (Raw XML):**
```json
{
  "xml_data": "<?xml version=\"1.0\"?><PCB>...</PCB>",
  "encrypted": false
}
```

**Request (Encrypted XML):**
```json
{
  "xml_data": {
    "doc": "base64_encrypted_data",
    "iv": "base64_iv",
    "hash": "sha256_hash"
  },
  "encrypted": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "is_valid": true,
    "validation_details": {
      "errors": [],
      "warnings": ["Invalid ATC in consultation: XYZ - ATC not found"],
      "record_counts": {
        "enlistment": 5,
        "profile": 5,
        "consultation": 10
      }
    }
  }
}
```

---

### POST /api/report/submit/
Submit an encrypted XML report.

**Headers:**
```http
Authorization: Bearer <token>
Content-Type: application/json
```

**Request:**
```json
{
  "xml_data": {
    "doc": "base64_encrypted_data",
    "iv": "base64_iv",
    "hash": "sha256_hash"
  },
  "transmittal_id": "R1234567892024120001",
  "report_type": "1"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "transaction_no": "PKA20241222103045123456",
    "transmittal_id": "R1234567892024120001",
    "status": "RECEIVED",
    "submitted_at": "2024-12-22T10:30:45+08:00",
    "record_counts": {
      "enlistment": 5,
      "profile": 5,
      "consultation": 10
    },
    "message": "Report submitted successfully. Processing will begin shortly."
  }
}
```

---

### GET /api/report/status/{transaction_no}/
Get the status of a submitted report.

**Headers:**
```http
Authorization: Bearer <token>
```

**Example:**
```http
GET /api/report/status/PKA20241222103045123456/
```

**Response:**
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "transaction_no": "PKA20241222103045123456",
    "transmittal_id": "R1234567892024120001",
    "report_type": "First Tranche (Monthly)",
    "status": "VALIDATED",
    "validation_remarks": "All records validated successfully",
    "error_details": [],
    "record_counts": {
      "enlistment": 5,
      "profile": 5,
      "consultation": 10
    },
    "submitted_at": "2024-12-22T10:30:45+08:00",
    "validated_at": "2024-12-22T10:31:00+08:00",
    "processed_at": null
  }
}
```

---

## Data Types Reference

### Member Type
| Code | Description |
|------|-------------|
| `MM` | Member (Principal) |
| `DD` | Dependent |

### Relationship (for Dependents)
| Code | Description |
|------|-------------|
| `S` | Spouse |
| `C` | Child |
| `P` | Parent |

### Membership Status
| Code | Description |
|------|-------------|
| `A` | Active |
| `I` | Inactive |
| `S` | Suspended |

### Enlistment Status
| Code | Description |
|------|-------------|
| `1` | Active |
| `2` | Cancelled |
| `3` | Transferred |

### Package Type
| Code | Description |
|------|-------------|
| `K` | Konsulta |
| `P` | PCB1 |
| `E` | Expanded |

### ATC Status
| Code | Description |
|------|-------------|
| `VALID` | Can be used |
| `USED` | Already used |
| `EXPIRED` | Past expiry date |
| `CANCELLED` | Cancelled |

### Submission Status
| Code | Description |
|------|-------------|
| `RECEIVED` | Received by system |
| `VALIDATING` | Being validated |
| `VALIDATED` | Validation passed |
| `REJECTED` | Validation failed |
| `PROCESSED` | Fully processed |

### Report Type
| Code | Description |
|------|-------------|
| `1` | First Tranche (Monthly) |
| `2` | Second Tranche (Year-end) |

---

## Encryption Format

The encrypted XML payload uses AES-256-CBC encryption:

```json
{
  "doc": "<base64 encoded encrypted data>",
  "iv": "<base64 encoded 16-byte IV>",
  "hash": "<SHA-256 hash of original plaintext>"
}
```

### Python Example

```python
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import base64
import hashlib
import os

def encrypt(plaintext: str, cipher_key: str) -> dict:
    key = cipher_key.encode('utf-8')
    iv = os.urandom(16)

    cipher = AES.new(key, AES.MODE_CBC, iv)
    padded = pad(plaintext.encode('utf-8'), AES.block_size)
    encrypted = cipher.encrypt(padded)

    return {
        'doc': base64.b64encode(encrypted).decode('utf-8'),
        'iv': base64.b64encode(iv).decode('utf-8'),
        'hash': hashlib.sha256(plaintext.encode('utf-8')).hexdigest()
    }
```

---

## Rate Limiting

The mock system does not implement rate limiting. In production, PhilHealth may enforce rate limits.

---

## Testing Scenarios

### Test Invalid PIN
```json
{"pin": "000000000000"}  // Invalid check digit
```

### Test Expired ATC
```json
{"atc": "ATCEXP00001", "pin": "012345678903"}
```

### Test Used ATC
```json
{"atc": "ATCUSED0001", "pin": "012345678903"}
```

### Test Walk-in
```json
{"atc": "WALKEDIN", "pin": "012345678903"}
```
