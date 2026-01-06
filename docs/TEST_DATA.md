# PhilHealth Mock PKA - Test Data Reference

Complete reference of all mock data available in the system.

---

## Healthcare Institutions

### Facility 1: Mock City Health Center (Primary)

| Field | Value |
|-------|-------|
| Accreditation No | `123456789` |
| PMCC No | `100001` |
| Facility Name | `MOCK CITY HEALTH CENTER` |
| PKA Username | `MOCK_HCI_USER` |
| PKA Password | `MOCK_HCI_PASS_2024` |
| Cipher Key | `PHILHEALTHMOCK2024CIPHERKEY32BY` |
| Software Cert ID | `SWCERT-MOCK-001` |

### Facility 2: Mock Rural Health Unit

| Field | Value |
|-------|-------|
| Accreditation No | `987654321` |
| PMCC No | `100002` |
| Facility Name | `MOCK RURAL HEALTH UNIT` |
| PKA Username | `MOCK_RHU_USER` |
| PKA Password | `MOCK_RHU_PASS_2024` |
| Cipher Key | `MOCKRHU2024TESTCIPHERKEY32BYTES` |
| Software Cert ID | `SWCERT-MOCK-002` |

---

## Members (Active - Principal)

| PIN | Last Name | First Name | Middle | Birth Date | Gender |
|-----|-----------|------------|--------|------------|--------|
| `012345678907` | DELA CRUZ | JUAN | SANTOS | 1985-05-15 | M |
| `112345678906` | REYES | MARIA | GARCIA | 1990-08-22 | F |
| `212345678905` | SANTOS | PEDRO | RAMOS | 1978-12-01 | M |
| `312345678904` | GARCIA | ANA | LIM | 1995-03-10 | F |
| `412345678903` | MENDOZA | JOSE | CRUZ | 1982-07-25 | M |

---

## Dependents

| PIN | Principal PIN | Last Name | First Name | Relationship | Birth Date |
|-----|---------------|-----------|------------|--------------|------------|
| `012345678916` | `012345678907` | DELA CRUZ | MARIA | S (Spouse) | 1987-09-20 |
| `012345678925` | `012345678907` | DELA CRUZ | JUAN JR | C (Child) | 2010-04-05 |
| `112345678915` | `112345678906` | REYES | ANNA | C (Child) | 2015-11-30 |

---

## Error Testing - Inactive/Suspended Members

| PIN | Status | Last Name | First Name | Purpose |
|-----|--------|-----------|------------|---------|
| `900000000010` | **INACTIVE** | INACTIVE | MEMBER | Test inactive member handling |
| `900000000029` | **SUSPENDED** | SUSPENDED | MEMBER | Test suspended member handling |

---

## Edge Case Members (--extra flag)

| PIN | Last Name | First Name | Notes |
|-----|-----------|------------|-------|
| `800000000018` | DELA CRUZ DE LOS SANTOS | MARIA CRISTINA ANGELA | Very long name |
| `800000000026` | LEAPDAY | BABY | Born Feb 29, 2000 |
| `800000000034` | SENIOR | CITIZEN | Born 1940 (85+ years) |
| `800000000042` | (Principal's name) | BABY | Infant dependent (< 2 years) |

---

## Authorization Transaction Codes (ATCs)

### Valid ATCs

| ATC Code | Member PIN | Status | Expiry |
|----------|------------|--------|--------|
| `ATC00000124` | `012345678907` | VALID | +30 days |
| `ATC00000224` | `012345678925` | VALID | +30 days |
| `ATC00000324` | `012345678916` | VALID | +30 days |
| `ATC00000424` | `312345678904` | VALID | +30 days |
| `ATC00000524` | `412345678903` | VALID | +30 days |

### Error Testing ATCs

| ATC Code | Status | Purpose |
|----------|--------|---------|
| `ATCEXP00001` | EXPIRED | Test expired ATC |
| `ATCUSED0001` | USED | Test already-used ATC |
| `ATCCANCEL01` | CANCELLED | Test cancelled ATC |
| `ATCEXP0010` - `ATCEXP0012` | EXPIRED | Additional expired ATCs |
| `WALKEDIN` | N/A | Walk-in patients (always valid) |

---

## Enlistments

| HCI Case No | Member | Package | Status |
|-------------|--------|---------|--------|
| `T1234567892026010001` | DELA CRUZ, JUAN | Konsulta | Active |
| `T1234567892026010002` | GARCIA, ANA | Konsulta | Active |
| `T1234567892026010003` | MENDOZA, JOSE | Konsulta | Active |

---

## Data Summary

After running `python manage.py load_mock_data --extra`:

| Category | Count |
|----------|-------|
| Healthcare Institutions | 2 |
| Members (Principal) | 10 |
| Members (Dependent) | 4 |
| Members (Active) | 12 |
| Members (Inactive) | 1 |
| Members (Suspended) | 1 |
| ATCs (Valid) | 5 |
| ATCs (Expired) | 4 |
| ATCs (Used) | 1 |
| ATCs (Cancelled) | 1 |
| Enlistments | 3 |

---

## Loading Data

```bash
# Load basic data
python manage.py load_mock_data

# Load with error scenarios and edge cases
python manage.py load_mock_data --extra

# Clear and reload all data
python manage.py load_mock_data --clear --extra
```

---

## PIN Validation Test Cases

### Valid PINs (use these for testing)
| PIN | Name |
|-----|------|
| `012345678907` | DELA CRUZ, JUAN |
| `112345678906` | REYES, MARIA |
| `212345678905` | SANTOS, PEDRO |

### Invalid PINs (for error testing)
| PIN | Expected Error |
|-----|----------------|
| `000000000000` | Invalid check digit |
| `12345678901` | Wrong length (11 digits) |
| `1234567890123` | Wrong length (13 digits) |
| `12345678901A` | Contains non-digit |
| `999999999999` | Valid format but not in database |

---

## API Testing Quick Reference

### Get Token
```bash
curl -X POST http://localhost:8001/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "MOCK_HCI_USER", "password": "MOCK_HCI_PASS_2024"}'
```

### Check Valid Member
```bash
curl -X POST http://localhost:8001/api/member/check/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"pin": "012345678907"}'
```

### Check Inactive Member
```bash
curl -X POST http://localhost:8001/api/member/check/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"pin": "900000000010"}'
```

### Validate Valid ATC
```bash
curl -X POST http://localhost:8001/api/atc/validate/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"atc": "ATC00000124", "pin": "012345678907"}'
```

### Validate Expired ATC
```bash
curl -X POST http://localhost:8001/api/atc/validate/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"atc": "ATCEXP00001", "pin": "012345678907"}'
```

### Walk-in Patient
```bash
curl -X POST http://localhost:8001/api/atc/validate/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"atc": "WALKEDIN", "pin": "012345678907"}'
```
