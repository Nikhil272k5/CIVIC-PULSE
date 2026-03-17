# 🚍 CIVIC PULSE

**V2X Behavioral Intelligence Platform for Smart Cities**

Transform awareness campaigns into measurable behavioral change cycles with AI-powered sentiment analysis, real-time driver coaching, and gamified feedback systems.

---

## 🌟 Key Features

| Feature | Description |
|---------|-------------|
| **Sentinel AI** | Multilingual sentiment analysis (Hindi, Kannada, Tamil, English, code-mixed) |
| **Driver Credit Score** | 5-component empathy scoring with real-time updates |
| **V2X Nudge System** | Real-time coaching alerts via beacon service |
| **QR Feedback Loop** | HMAC-signed QR codes for passenger validation |
| **Live Fleet Map** | Real-time vehicle tracking with BMTC integration |
| **Impact Analytics** | Economic ROI and friction cost measurement |
| **Active Learning** | Human-in-the-loop labeling for model improvement |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    FRONTEND (React + Vite)                      │
│                         Port: 5173                               │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    BACKEND MICROSERVICES                        │
├────────────┬────────────┬─────────────┬────────────────────────┤
│ Sentinel   │ QR Service │ Driver Score│ Beacon Nudge           │
│ (8001)     │ (8002)     │ (8003)      │ (8004)                 │
└────────────┴────────────┴─────────────┴────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│               INFRASTRUCTURE (PostgreSQL, Redis, Kafka)         │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### One-Command Start (Windows)
```powershell
cd CIVIC-PULSE
.\start-all.ps1
```

### Manual Start
```bash
# Terminal 1 - Frontend
cd frontend && npm run dev

# Terminal 2-5 - Backend Services
cd backend/sentinel-service && python main.py
cd backend/qr-service && python main.py
cd backend/driver-score-service && python main.py
cd backend/beacon-service && python main.py
```

### Access Points
| URL | Description |
|-----|-------------|
| http://localhost:5173 | Main Application |
| http://localhost:8001/docs | Sentinel API Docs |
| http://localhost:8002/docs | QR Service Docs |
| http://localhost:8003/docs | Driver Score Docs |
| http://localhost:8004/docs | Beacon Nudge Docs |

**Login:** `admin / admin`

---

## 📁 Project Structure

```
CIVIC-PULSE/
├── frontend/              # React + Vite + TailwindCSS
├── backend/
│   ├── sentinel-service/  # AI/NLP Engine (Port 8001)
│   ├── qr-service/        # QR Generation/Validation (Port 8002)
│   ├── driver-score-service/ # Scoring Engine (Port 8003)
│   ├── beacon-service/    # V2X Nudge Delivery (Port 8004)
│   └── ...                # Additional microservices
├── infrastructure/        # Docker & Kubernetes configs
├── data/                  # BMTC GTFS data
└── notebooks/             # Analysis notebooks
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|------------|
| **Frontend** | React 18, Vite 5, TailwindCSS, Recharts, Leaflet.js |
| **Backend** | FastAPI (Python 3.9+), Microservices Architecture |
| **AI/ML** | XLM-RoBERTa, PyTorch, HuggingFace Transformers |
| **Database** | PostgreSQL, Redis |
| **Messaging** | Kafka/Redpanda |
| **Infrastructure** | Docker, Kubernetes |

---

## 📊 Core Workflows

1. **Sentiment Analysis Pipeline** - Message → NLP → Aspect Extraction → Alert
2. **QR Validation → Score Update** - Passenger Scan → Validation → Driver Score Boost
3. **Nudge Delivery** - Alert → HMI Check → WebSocket Push → Driver Acknowledgment
4. **Active Learning** - Low-confidence → Human Label → Model Retrain

---

## 📄 License

MIT License - See LICENSE file for details.
