# QR Validation System - README

## Overview

The QR Validation system enables verified passenger feedback that directly impacts driver empathy scores. When a passenger scans a QR code onboard a vehicle, it creates a verified validation record that:

1. Confirms the passenger was on that specific trip
2. Enables verified feedback submission
3. Automatically updates the driver's accessibility score
4. Creates an audit trail for compliance

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  QR Generator   │────▶│   QR Service    │────▶│  Kafka Topic:   │
│  (Admin Panel)  │     │  (Port 8002)    │     │ qr-validations  │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
┌─────────────────┐     ┌─────────────────┐     ┌────────▼────────┐
│ Passenger Scan  │────▶│   Validation    │────▶│ Driver Score    │
│  (Mobile App)   │     │    Verify       │     │   Service       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## QR Payload Format

The QR payload is a Base64-encoded string containing:

```
{qr_id}|{vehicle_id}|{trip_id}|{valid_until}|{signature}
```

### Signature Generation (HMAC-SHA256)

```python
import hmac
import hashlib

def generate_signature(data: str, secret: str) -> str:
    return hmac.new(
        secret.encode('utf-8'),
        data.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()[:32]
```

### Verification Steps

1. **Decode** - Base64 decode the payload
2. **Parse** - Split by `|` delimiter
3. **Verify Signature** - Recompute HMAC and compare (constant-time)
4. **Check Expiry** - Ensure `valid_until` > current time
5. **Check Active** - Confirm QR hasn't been deactivated

## API Endpoints

### Generate QR (Admin)

```bash
POST /admin/qr/generate
Authorization: Bearer <admin_token>

{
  "vehicle_id": "VEH-001",
  "trip_id": "TRIP-20250101-001",
  "driver_id": "DRV001",
  "route_id": "500A",
  "valid_from": "2025-01-01T06:00:00Z",
  "valid_until": "2025-01-01T22:00:00Z"
}
```

Response:
```json
{
  "qr_id": "uuid-...",
  "qr_payload": "base64-encoded-payload",
  "url": "https://civicpulse.app/scan?q=...",
  "valid_from": "2025-01-01T06:00:00Z",
  "valid_until": "2025-01-01T22:00:00Z"
}
```

### Scan QR (Passenger)

```bash
POST /qr/scan

{
  "qr_payload": "base64-encoded-payload",
  "passenger_hash": "sha256-of-passenger-id",
  "location": {"lat": 12.97, "lng": 77.59},
  "method": "onboard_qr"
}
```

Response:
```json
{
  "validated": true,
  "message": "QR scan validated successfully",
  "validation_id": "uuid-...",
  "driver_id": "DRV001",
  "vehicle_id": "VEH-001",
  "trip_id": "TRIP-20250101-001"
}
```

### Delete Validation (Privacy)

```bash
DELETE /qr-validations/{validation_id}?reason=user_request
```

## Security Considerations

### 1. Signature Verification
- Uses HMAC-SHA256 with server-side secret
- Constant-time comparison to prevent timing attacks
- Secret rotated periodically (configurable)

### 2. Passenger Privacy
- Passenger IDs are hashed before storage
- Anonymous validation supported (hash of random UUID)
- Right-to-delete endpoint for GDPR compliance

### 3. Tampering Prevention
- QR payloads are signed and verified
- Expiry enforced server-side
- Admin can deactivate compromised QRs

### 4. Rate Limiting
- `/qr/scan` endpoint rate-limited per IP
- Prevents automated abuse

## Admin Steps

### 1. Generate QRs for Fleet

```bash
# Generate QR for each vehicle in morning batch
for vehicle_id in VEH-001 VEH-002 VEH-003; do
  curl -X POST "http://localhost:8002/admin/qr/generate" \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $ADMIN_TOKEN" \
    -d "{
      \"vehicle_id\": \"$vehicle_id\",
      \"trip_id\": \"TRIP-$(date +%Y%m%d)-$vehicle_id\",
      \"valid_from\": \"$(date -Iseconds)\",
      \"valid_until\": \"$(date -d '+12 hours' -Iseconds)\"
    }"
done
```

### 2. Print QR Codes

The QR URL can be converted to a physical QR code using any standard library:

```python
import qrcode

url = "https://civicpulse.app/scan?q=..."
img = qrcode.make(url)
img.save("vehicle_qr.png")
```

### 3. Monitor Validations

```bash
# Get recent validations
curl "http://localhost:8002/qr/validations?limit=50"

# Filter by vehicle
curl "http://localhost:8002/qr/validations?vehicle_id=VEH-001"
```

### 4. Deactivate Compromised QR

```bash
# If a QR is compromised, deactivate it
curl -X DELETE "http://localhost:8002/admin/qr/{qr_id}/deactivate" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

## Integration with Driver Score

When a QR validation occurs:

1. **QR Service** validates the scan
2. **Kafka** receives `qr-validations` event
3. **Driver Score Service** consumes event
4. **Accessibility Score** increased by `QR_BASE_VALUE` (default: 2.0)
5. **Audit Log** entry created
6. **WebSocket** broadcasts score update
7. **UI** updates in real-time

### Score Formula

```
accessibility_delta = QR_BASE_VALUE × PASSENGER_WEIGHT
new_accessibility = min(100, old_accessibility + delta)
```

## Environment Variables

```bash
# QR Service
QR_SECRET=your-hmac-secret-key-change-in-production
QR_SCAN_BASE_URL=https://civicpulse.app/scan
KAFKA_ENABLED=true

# Driver Score Service
QR_BASE_VALUE=2.0
PASSENGER_WEIGHT=1.0
```

## Troubleshooting

### QR Not Validating

1. Check if QR has expired (`valid_until`)
2. Check if QR is active in catalog
3. Verify signature matches (check secret consistency)

### Score Not Updating

1. Check Kafka connectivity
2. Verify driver_id exists in driver_credit_score table
3. Check audit log for processing errors

### Privacy Deletion

Users can request deletion of their validation records:

```bash
DELETE /qr-validations/{id}?reason=user_request
```

This anonymizes the record and creates an audit trail.
