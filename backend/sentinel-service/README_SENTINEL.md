# Sentinel AI Service

## Multi-language Aspect-Based Sentiment Analysis Engine

Complete NLP engine for analyzing transit feedback in multiple languages including code-mixed Hindi-English (Hinglish), Kannada, and Tamil.

## Features

- **XLM-RoBERTa Encoder** with language-specific adapters
- **Aspect Extraction** using BIO tagging (11 aspect types)
- **Sentiment Classification** with polarity and intensity
- **Severity Detection** for safety-critical messages
- **Geo-temporal Analytics** with BMTC stop mapping
- **Real-time Alerts** via WebSocket
- **Active Learning** pipeline for continuous improvement

## Quick Start

### Prerequisites

```bash
pip install -r requirements.txt
```

### Run the Service

```bash
# Development
uvicorn main:app --reload --port 8001

# Production
python main.py
```

### Run with Docker

```bash
docker build -t sentinel-service .
docker run -p 8001:8001 sentinel-service
```

## Environment Variables

Create a `.env` file:

```env
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/civicpulse
REDIS_URL=redis://localhost:6379/0

# Kafka
KAFKA_BOOTSTRAP_SERVERS=localhost:9092

# Model
MODEL_PATH=./models/sentinel_v1
USE_GPU=false

# Geo
BMTC_GTFS_PATH=./data/bmtc-gtfs

# Optional
GOOGLE_MAPS_API_KEY=your_key_here
AWS_S3_BUCKET=your_bucket
```

## API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/sentinel/ingest` | Ingest raw message for processing |
| GET | `/sentinel/message/{id}` | Get processed analysis |
| GET | `/sentinel/heatmap` | Get geo-aggregated empathy heatmap |
| GET | `/sentinel/search` | Search processed messages |
| GET | `/sentinel/metrics` | Get model health metrics |
| PUT | `/sentinel/config/thresholds` | Update decision thresholds |
| WS | `/ws/sentinel/alerts` | Real-time alert stream |

### Example: Ingest Message

```bash
curl -X POST "http://localhost:8001/sentinel/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Bus driver bahut rude tha, wheelchair ramp deploy nahi kiya",
    "source": "grievance",
    "vehicle_id": "KA-01-F-1234",
    "route_id": "500A",
    "lat": 12.9716,
    "lng": 77.5946
  }'
```

### Response

```json
{
  "message_id": "abc123...",
  "status": "pending",
  "estimated_processing_time_ms": 500
}
```

### Get Processed Message

```bash
curl "http://localhost:8001/sentinel/message/abc123..."
```

### Response (Processed)

```json
{
  "message_id": "abc123...",
  "text": "Bus driver bahut rude tha, wheelchair ramp deploy nahi kiya",
  "source": "grievance",
  "language": "hi+en",
  "aspects": [
    {
      "aspect_id": "xyz...",
      "span": "bahut rude",
      "aspect_type": "driver_attitude",
      "sentiment": {
        "polarity": "negative",
        "intensity": "severe",
        "prob": 0.91
      }
    },
    {
      "aspect_id": "xyz...",
      "span": "wheelchair ramp deploy nahi",
      "aspect_type": "ramp_deployment",
      "sentiment": {
        "polarity": "negative",
        "intensity": "severe",
        "prob": 0.88
      }
    }
  ],
  "severity": {"level": "high", "prob": 0.94},
  "confidence": 0.90,
  "explanation": [
    {"span": "bahut rude", "score": 0.91, "reason": "driver behavior complaint + negative sentiment"}
  ]
}
```

## Decision Policy

| Condition | Action |
|-----------|--------|
| `confidence >= 0.85 && severity == 'high'` | **Auto-alert** → publish to `sentinel-alerts` |
| `0.6 <= confidence < 0.85 && severity in (medium, high)` | **Human-verify** → push to label queue |
| `confidence < 0.6` | **No-action** → store for training only |

### Update Thresholds

```bash
curl -X PUT "http://localhost:8001/sentinel/config/thresholds" \
  -H "Content-Type: application/json" \
  -d '{
    "auto_alert_confidence": 0.90,
    "human_verify_min_confidence": 0.65
  }'
```

## Training

### Seed Public Data

```bash
./scripts/seed_public_data.sh
```

### Train Model

```bash
cd train
python train_pipeline.py \
  --model xlm-roberta-base \
  --data ../data/labeled \
  --output ../models/sentinel_v1 \
  --epochs 3
```

### Retrain Schedule

- **Automatic**: Weekly when label backlog > 100
- **On-demand**: Via admin API trigger

## Testing

### Telemetry Simulator

```bash
# Continuous simulation
python telemetry-simulator/simulator.py --mode continuous --rate 10 --duration 5

# Spike simulation (for anomaly detection)
python telemetry-simulator/simulator.py --mode spike --count 50 --severity high

# Batch load test
python telemetry-simulator/simulator.py --mode batch --count 100
```

### Run Tests

```bash
pytest tests/ -v
```

## WebSocket Alerts

Connect to `/ws/sentinel/alerts` for real-time alerts:

```javascript
const ws = new WebSocket('ws://localhost:8001/ws/sentinel/alerts');

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.type === 'alert') {
    console.log('ALERT:', data.data);
  }
};
```

## Beacon Integration

The Beacon Nudge Engine consumes `sentinel-alerts` Kafka topic:

```python
# Safe consumption pattern
async def consume_alerts():
    async for alert in kafka_consumer:
        if alert['confidence'] >= 0.85 and alert['severity'] == 'high':
            # Trigger nudge only for high-confidence alerts
            await beacon.trigger_nudge(alert)
        else:
            # Log for monitoring, don't trigger false positives
            logger.info(f"Skipped low-confidence alert: {alert['message_id']}")
```

## Supported Languages

| Code | Language | Support Level |
|------|----------|---------------|
| `en` | English | Full |
| `hi` | Hindi | Full |
| `kn` | Kannada | Adapter |
| `ta` | Tamil | Adapter |
| `hi+en` | Hinglish | Full (code-mixed) |
| `kn+en` | Kanglish | Adapter (code-mixed) |

## Aspect Types

| Type | Description | Example |
|------|-------------|---------|
| `ramp_deployment` | Wheelchair ramp issues | "Ramp not deployed" |
| `driver_attitude` | Driver/conductor behavior | "Driver very rude" |
| `announcement` | Audio/display announcements | "No announcement" |
| `crowding` | Overcrowding issues | "Bus too crowded" |
| `accessibility` | General accessibility | "No help for blind" |
| `safety` | Safety concerns | "Rash driving" |
| `punctuality` | Timing/delays | "40 minutes late" |
| `cleanliness` | Cleanliness issues | "Bus dirty" |
| `fare` | Fare/ticketing issues | "Overcharged" |
| `route` | Route/stop issues | "Skipped my stop" |
| `other` | Other issues | Miscellaneous |

## Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌─────────────────┐
│   Ingest API    │────▶│  Kafka Raw   │────▶│  Processing     │
│  POST /ingest   │     │   Topic      │     │   Worker        │
└─────────────────┘     └──────────────┘     └────────┬────────┘
                                                       │
                                                       ▼
┌─────────────────┐     ┌──────────────┐     ┌─────────────────┐
│  WebSocket      │◀────│ Kafka Alerts │◀────│  XLM-RoBERTa    │
│  /ws/alerts     │     │   Topic      │     │   + Adapters    │
└─────────────────┘     └──────────────┘     └────────┬────────┘
                                                       │
                                                       ▼
┌─────────────────┐     ┌──────────────┐     ┌─────────────────┐
│  Heatmap API    │◀────│  PostgreSQL  │◀────│  Geo-Matching   │
│  GET /heatmap   │     │   + Redis    │     │   + BMTC GTFS   │
└─────────────────┘     └──────────────┘     └─────────────────┘
```

## Monitoring

Metrics exported to Prometheus:

- `sentinel_messages_total` - Total ingested messages
- `sentinel_alerts_total` - Total alerts generated
- `sentinel_latency_seconds` - Processing latency histogram
- `sentinel_label_backlog` - Pending labels count

## License

Internal - Civic Pulse Project
