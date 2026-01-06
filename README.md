# PhilHealth Mock PKA System

A Django-based mock server that simulates the PhilHealth Konsulta API (PKA) for development and testing purposes.

## Purpose

This mock system allows you to:
- Develop and test PhilHealth integration without real API credentials
- Simulate various scenarios (success, errors, validation failures)
- Test the complete workflow before certification
- Train staff on the system

## Quick Start

### 1. Setup Environment

```bash
# Navigate to project directory
cd C:\Users\SkieHackerYT\Desktop\PhilHealth_MockSys

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Initialize Database

```bash
# Run migrations
python manage.py migrate

# Load mock data
python manage.py load_mock_data

# Create admin superuser (optional)
python manage.py createsuperuser
```

### 3. Start Server

```bash
# Run on port 8001 (to avoid conflict with main eKonsulta on 8000)
python manage.py runserver 8001
```

The API will be available at: `http://localhost:8001/api/`

## API Endpoints

### Health Check (No Auth Required)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/status/` | GET | Check if API is online |
| `/api/validate-pin/` | POST | Validate PIN format |

### Module 1: Authentication
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/token/` | POST | Get access token |
| `/api/auth/revoke/` | POST | Revoke access token |

### Module 2: Registration Validation
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/member/check/` | POST | Check if member is registered |
| `/api/member/list/` | GET | Get registered beneficiaries |
| `/api/atc/validate/` | POST | Validate ATC |

### Module 3: Konsulta Reporting
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/report/validate/` | POST | Validate XML report |
| `/api/report/submit/` | POST | Submit XML report |
| `/api/report/status/<transaction_no>/` | GET | Get submission status |

## Default Test Credentials

### Healthcare Institution Login
| Field | Value |
|-------|-------|
| Username | `MOCK_HCI_USER` |
| Password | `MOCK_HCI_PASS_2024` |
| Cipher Key | `PHILHEALTHMOCK2024CIPHERKEY32BY` |

### Test Members (PINs)
| PIN | Name | Type |
|-----|------|------|
| `012345678903` | DELA CRUZ, JUAN | Member |
| `112345678906` | REYES, MARIA | Member |
| `012345678911` | DELA CRUZ, MARIA | Dependent (Spouse) |
| `012345678929` | DELA CRUZ, JUAN JR | Dependent (Child) |

### Test ATCs
| ATC Code | Status | Member |
|----------|--------|--------|
| `ATC0000001` | VALID | DELA CRUZ, JUAN |
| `ATC0000002` | VALID | REYES, MARIA |
| `WALKEDIN` | - | (Walk-in patients) |

## Usage Examples

### 1. Get Access Token

```bash
curl -X POST http://localhost:8001/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "MOCK_HCI_USER", "password": "MOCK_HCI_PASS_2024"}'
```

Response:
```json
{
  "success": true,
  "message": "Success",
  "data": {
    "token": "abc123...",
    "expires_in": 3600,
    "token_type": "Bearer",
    "facility_name": "MOCK CITY HEALTH CENTER",
    "accreditation_no": "123456789"
  }
}
```

### 2. Check Member Registration

```bash
curl -X POST http://localhost:8001/api/member/check/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -d '{"pin": "012345678903"}'
```

### 3. Validate ATC

```bash
curl -X POST http://localhost:8001/api/atc/validate/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -d '{"atc": "ATC0000001", "pin": "012345678903"}'
```

### 4. Submit Report

```bash
curl -X POST http://localhost:8001/api/report/submit/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN_HERE" \
  -d '{
    "xml_data": {"doc": "...", "iv": "...", "hash": "..."},
    "transmittal_id": "R1234567892024120001",
    "report_type": "1"
  }'
```

## Admin Panel

Access the Django admin at: `http://localhost:8001/admin/`

From here you can:
- Manage mock members (add, edit, delete)
- Create/manage ATCs
- View submission history
- Manage facility credentials

## Project Structure

```
PhilHealth_MockSys/
├── manage.py
├── requirements.txt
├── README.md
├── philhealth_mock/           # Project configuration
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── mock_pka/                  # Main application
    ├── models.py              # Database models
    ├── views.py               # API endpoints
    ├── urls.py                # URL routing
    ├── admin.py               # Admin configuration
    ├── validators.py          # PIN/ATC validation
    ├── encryption.py          # AES-256-CBC encryption
    ├── fixtures/              # Sample data
    └── management/commands/   # Management commands
        └── load_mock_data.py  # Data seeding
```

## Configuration

Edit `philhealth_mock/settings.py` to customize:

```python
MOCK_API = {
    'TOKEN_EXPIRY_SECONDS': 3600,      # Token lifetime
    'RESPONSE_DELAY_MS': 0,             # Simulate network delay
    'SIMULATE_RANDOM_FAILURES': False,  # Random error simulation
    'FAILURE_RATE': 0.05,               # 5% failure rate
}
```

## Integration with eKonsulta

When integrating with your main eKonsulta system:

1. In your eKonsulta `settings.py`, add:
```python
# PhilHealth PKA Configuration
PHILHEALTH_PKA = {
    'BASE_URL': 'http://localhost:8001/api',  # Mock server
    # 'BASE_URL': 'https://pka.philhealth.gov.ph/api',  # Production
    'USERNAME': 'MOCK_HCI_USER',
    'PASSWORD': 'MOCK_HCI_PASS_2024',
    'CIPHER_KEY': 'PHILHEALTHMOCK2024CIPHERKEY32BY',
}
```

2. Create a PKA client in your eKonsulta project that calls these endpoints.

## License

This is a mock/simulation system for development purposes only.
Not affiliated with PhilHealth.
