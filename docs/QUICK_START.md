# PhilHealth Mock PKA - Quick Start Guide

Get the mock system running in 5 minutes.

---

## Project Structure

```
C:\Users\SkieHackerYT\Desktop\PhilHealth_MockSys\
├── manage.py
├── requirements.txt
├── README.md                          # Main documentation
│
├── docs/
│   ├── QUICK_START.md                 # This file
│   ├── API_DOCUMENTATION.md           # Complete API reference
│   ├── INTEGRATION_GUIDE.md           # How to connect eKonsulta
│   └── TEST_DATA.md                   # All test data reference
│
├── philhealth_mock/                   # Project config
│   ├── __init__.py
│   ├── settings.py                    # Django settings
│   ├── urls.py                        # Root URL config
│   └── wsgi.py                        # WSGI entry point
│
├── mock_pka/                          # Main application
│   ├── __init__.py
│   ├── models.py                      # 6 database models
│   ├── views.py                       # 10 API endpoints
│   ├── urls.py                        # API URL routing
│   ├── admin.py                       # Admin panel config
│   ├── apps.py                        # App configuration
│   ├── validators.py                  # PIN, ATC validators
│   ├── encryption.py                  # AES-256-CBC encryption
│   ├── fixtures/
│   │   └── mock_data.json             # Sample fixture data
│   └── management/
│       └── commands/
│           └── load_mock_data.py      # Data seeding command
│
└── templates/                         # Template directory
```

---

## Installation Steps

### Step 1: Open Terminal
```bash
cd C:\Users\SkieHackerYT\Desktop\PhilHealth_MockSys
```

### Step 2: Create Virtual Environment
```bash
python -m venv venv
```

### Step 3: Activate Virtual Environment
```bash
# Windows Command Prompt
venv\Scripts\activate

# Windows PowerShell
venv\Scripts\Activate.ps1

# Git Bash / Linux / Mac
source venv/bin/activate
```

### Step 4: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 5: Run Database Migrations
```bash
python manage.py migrate
```

### Step 6: Load Mock Data
```bash
python manage.py load_mock_data
```

### Step 7: Create Admin User (Optional)
```bash
python manage.py createsuperuser
```

### Step 8: Start the Server
```bash
# Run on port 8001 to avoid conflict with eKonsulta (port 8000)
python manage.py runserver 8001
```

---

## Verify Installation

### Check API Status
Open browser: `http://localhost:8001/api/status/`

Expected response:
```json
{
  "status": "online",
  "service": "PhilHealth Mock PKA API",
  "version": "1.0.0",
  "timestamp": "2024-12-22T10:00:00+08:00"
}
```

### Access Admin Panel
Open browser: `http://localhost:8001/admin/`

Login with your superuser credentials.

---

## API Endpoints Summary

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/status/` | No | Health check |
| POST | `/api/validate-pin/` | No | Validate PIN format |
| POST | `/api/auth/token/` | No | Get access token |
| POST | `/api/auth/revoke/` | Yes | Revoke access token |
| POST | `/api/member/check/` | Yes | Check member registration |
| GET | `/api/member/list/` | Yes | Get beneficiaries list |
| POST | `/api/atc/validate/` | Yes | Validate ATC |
| POST | `/api/report/validate/` | Yes | Validate XML report |
| POST | `/api/report/submit/` | Yes | Submit XML report |
| GET | `/api/report/status/<id>/` | Yes | Get submission status |

---

## Test Credentials

### Healthcare Institution Login

| Field | Value |
|-------|-------|
| **Username** | `MOCK_HCI_USER` |
| **Password** | `MOCK_HCI_PASS_2024` |
| **Cipher Key** | `PHILHEALTHMOCK2024CIPHERKEY32BY` |
| **Accreditation No** | `123456789` |

### Alternative Facility

| Field | Value |
|-------|-------|
| **Username** | `MOCK_RHU_USER` |
| **Password** | `MOCK_RHU_PASS_2024` |
| **Cipher Key** | `MOCKRHU2024TESTCIPHERKEY32BYTES` |
| **Accreditation No** | `987654321` |

---

## Test Members (Sample PINs)

| PIN | Name | Type |
|-----|------|------|
| `012345678903` | DELA CRUZ, JUAN SANTOS | Member |
| `112345678906` | REYES, MARIA GARCIA | Member |
| `212345678909` | SANTOS, PEDRO RAMOS JR | Member |
| `312345678902` | GARCIA, ANA LIM | Member |
| `412345678905` | MENDOZA, JOSE CRUZ | Member |
| `012345678911` | DELA CRUZ, MARIA (Spouse) | Dependent |
| `012345678929` | DELA CRUZ, JUAN JR (Child) | Dependent |

---

## Test ATCs

| ATC Code | Status | Use For |
|----------|--------|---------|
| `ATC000000124` | VALID | Normal testing |
| `ATC000000224` | VALID | Normal testing |
| `ATCEXP00001` | EXPIRED | Test error handling |
| `ATCUSED0001` | USED | Test error handling |
| `WALKEDIN` | N/A | Walk-in patients |

---

## Quick Test with cURL

### 1. Get Token
```bash
curl -X POST http://localhost:8001/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d "{\"username\": \"MOCK_HCI_USER\", \"password\": \"MOCK_HCI_PASS_2024\"}"
```

### 2. Check Member (replace YOUR_TOKEN)
```bash
curl -X POST http://localhost:8001/api/member/check/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d "{\"pin\": \"012345678903\"}"
```

### 3. Validate ATC
```bash
curl -X POST http://localhost:8001/api/atc/validate/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d "{\"atc\": \"ATC000000124\", \"pin\": \"012345678903\"}"
```

---

## Common Commands

```bash
# Start server
python manage.py runserver 8001

# Reload mock data
python manage.py load_mock_data

# Clear and reload mock data
python manage.py load_mock_data --clear

# Create new admin user
python manage.py createsuperuser

# Open Django shell
python manage.py shell

# Check for issues
python manage.py check
```

---

## Troubleshooting

### "Module not found" error
```bash
pip install -r requirements.txt
```

### "No such table" error
```bash
python manage.py migrate
```

### "No members found"
```bash
python manage.py load_mock_data
```

### Port already in use
```bash
# Use different port
python manage.py runserver 8002
```

### Token expired
Tokens expire after 1 hour. Request a new one from `/api/auth/token/`.

---

## Next Steps

1. Read [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for complete API reference
2. Read [TEST_DATA.md](TEST_DATA.md) for all available test data
3. Read [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md) to connect with eKonsulta

---

## Support

This is a mock system for development and testing purposes only.
Not affiliated with PhilHealth.
