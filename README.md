# FreightSentinel - The Shipment Delay Prediction AI War Room
## *Your shipment's early warning system*

---

## 🧠 Problem Statement

Most delay-prediction logistics tools are **passive dashboards** requiring manual monitoring. When disruptions occur (weather, port congestion, strikes, labor disputes), operations teams find out **too late**. The manual correlation of disjointed data streams causes:

- **Unexpected delays** discovered only when shipment is already stuck
- **Reactive responses** instead of proactive mitigation  
- **Financial losses** from missed rerouting/expedite windows
- **Customer dissatisfaction** from surprise notifications

**Result:** Logistics teams lack a proactive "war room" that reasons about shipping risks continuously.

---

## 💡 Solution: The Winning Idea

FreightSentinel is a **proactive AI war-room**, not a passive dashboard.

### The Differentiator
Most tools flag risk; **FreightSentinel reasons about it**:
- ✅ **Multi-signal reasoning**: Bayesian fusion of weather + port congestion + geopolitical news + historical patterns
- ✅ **Real-time agent transparency**: Watch the AI think via live ReAct trace streaming
- ✅ **Explainable predictions**: SHAP values show exactly which factors drove the risk score
- ✅ **Actionable mitigation**: Not "risk is high" → instead "Consider rerouting to Salalah (saves 2.5 days, +$1,200 cost)"
- ✅ **Continuous learning**: Idempotent workers ensure no duplicate processing; Redis caching for resilience

### The Unique Selling Point
**You literally watch the AI reason:**
1. THOUGHT: "I need to check weather, port queue, news, historical data"
2. ACTION: Dispatch 4 parallel tools
3. OBSERVATION: "Weather is HIGH, Port queue up 38%, No critical news, Lane baseline is normal"
4. DECISION: "Composite risk = 82/100 (HIGH)"
5. MITIGATION: "Top options: (1) Reroute [saves 2.5d], (2) Hold [24h for weather], (3) Notify customer"

This **radical transparency** is the differentiator on the explainability axis.

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (React)                          │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Live SSE Feed | Agent Trace | Risk Meter | Metrics  │   │
│  └──────────────────────────────────────────────────────┘   │
└────────────┬────────────────────────────────────────────────┘
             │ REST/SSE
┌────────────▼────────────────────────────────────────────────────┐
│                     BACKEND (FastAPI)                            │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  /api/v1/analyze (POST)                                 │   │
│  │  /api/v1/analyze/{id}/stream (GET SSE)                  │   │
│  │  /api/v1/shipments (CRUD)                               │   │
│  └──────────────────────────────────────────────────────────┘   │
│                          ↓                                       │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │            AGENT ORCHESTRATOR (ReAct Loop)               │   │
│  │  ┌─────────────────────────────────────────────────┐     │   │
│  │  │  THOUGHT → ACTION → OBSERVATION → DECISION      │     │   │
│  │  │  (Parallel Tool Dispatch)                       │     │   │
│  │  └─────────────────────────────────────────────────┘     │   │
│  └──────────────────────────────────────────────────────────┘   │
│           ↓           ↓            ↓              ↓              │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │   TOOL LAYER (Parallel, Cached, Resilient)              │   │
│  │  ┌─────────┐ ┌─────┐ ┌──────┐ ┌────────┐               │   │
│  │  │ Weather │ │Port │ │ News │ │History │ → Redis Cache │   │
│  │  └─────────┘ └─────┘ └──────┘ └────────┘               │   │
│  └─────────────────────────────────────────────────────────┘   │
│           ↓                                                      │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │     RISK SCORER (XGBoost + SHAP Explainability)         │   │
│  │  → Composite Risk Score (0-100)                         │   │
│  │  → Delay Probability (0-1)                              │   │
│  │  → Confidence Interval                                  │   │
│  │  → Ranked Risk Factors                                  │   │
│  └─────────────────────────────────────────────────────────┘   │
│           ↓                                                      │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │    MITIGATION ENGINE (Rules + LLM Synthesis)            │   │
│  │  → Rerouting | Expedite | Hold | Notify | Monitor       │   │
│  └─────────────────────────────────────────────────────────┘   │
└────────────┬─────────────────────────────────────────────────────┘
             │
     ┌───────┴────────┬────────────┬──────────────┐
     ↓                ↓            ↓              ↓
  ┌──────────┐   ┌────────┐  ┌─────────┐  ┌──────────────┐
  │PostgreSQL│   │ Redis  │  │ Celery  │  │Loki/Promtail │
  │  (Data)  │   │(Cache) │  │(Workers)│  │  (Logging)   │
  └──────────┘   └────────┘   └─────────┘  └──────────────┘
```

### Tech Stack

| Component          | Technology                 | Why?                                    |
|--------------------|----------------------------|-----------------------------------------|
| **API & Orchestration** | FastAPI + async/await | Concurrent tool dispatch, RESTful spec |
| **Agent Loop**     | Custom ReAct Python        | Transparent, trackable reasoning        |
| **ML Prediction**  | XGBoost + SHAP             | Fast tabular data + explainability      |
| **Database**       | PostgreSQL (Singleton)     | Reliable, scalable, PII encryption      |
| **Message Queue**  | Celery + Redis             | Atomic tasks, idempotency, parallelization |
| **Observability**  | Loki + Promtail + Grafana  | Structured logs, trace correlation      |
| **Frontend**       | React + SSE                | Real-time trace streaming, live updates |
| **Deployment**     | Docker Compose + Kubernetes | Full containerization, local dev        |

---

## 🤖 Agent Architecture Deep Dive

### ReAct Reasoning Loop

Each shipment analysis follows a structured **ReAct** (Reasoning + Acting) loop:

#### 1. **THOUGHT Phase**
Agent formulates what it needs to know:
```
"Assessing risk for MAERSK SENTOSA arriving Jebel Ali in 3 days.
I should check:
- Current weather at destination (sandstorms, waves)
- Port congestion (queue depth, wait times)
- Recent news (strikes, protests, disruptions)
- Historical baseline (how often this lane delays)"
```

#### 2. **ACTION Phase (Parallel Dispatch)**
Agent calls 4 tools **concurrently** (no sequential delays):
```
weather_tool(port="AEJEA")
port_tool(port_code="AEJEA")
news_tool(query="Jebel Ali strike OR protest OR disruption")
history_tool(lane="CNSHA→AEJEA", lookback_days=90)
```

**Resilience**: Each tool has:
- 8-second timeout (falls back to cache)
- Redis 6-hour TTL cache
- Conservative default signal (MEDIUM severity)

#### 3. **OBSERVATION Phase**
Synthesize results:
```
✓ Weather: HIGH (34 kts winds, 1.2 km visibility, sandstorm advisory)
✓ Port: HIGH (47 vessels queued, 5.2 days avg wait, +38% vs baseline)
✓ News: MEDIUM (2 articles about strike threat, 48h old)
✓ History: MEDIUM (Lane avg 1.8d delay, P(delay>2d)=0.42)
```

#### 4. **DECISION Phase (ML Inference)**
XGBoost model synthesizes signals:
- **Composite Risk Score**: 82/100 (HIGH)
- **Delay Probability**: 0.78
- **Expected Delay**: 3.2 days
- **Confidence Interval**: [1.8, 5.1] days
- **SHAP Factors**: Port congestion (+31%), Weather (+28%), News (+14%), Lane baseline (+9%)

#### 5. **MITIGATION Phase**
Generate ranked, actionable recommendations:
```
1. [REROUTE] Divert to Port of Salalah, Oman
   - Avoids 3.5 day congestion
   - Cost delta: +$1,200 fuel
   - Net savings: ~2.5 days
   - Confidence: HIGH

2. [EXPEDITE] Request priority berth at Jebel Ali
   - Premium berth: $4,200
   - Saves ~2 days vs queue
   - Confidence: MEDIUM (depends on port cooperation)

3. [NOTIFY] Draft & send customer delay notice
   - New ETA: 2024-03-18 (2-day slip)
   - Avoids downstream shock

4. [MONITOR] Re-run analysis in 24h
   - Weather advisory may clear
   - Risk could drop to ~50/100
```

---

## 📊 ML Model & Explainability

### Feature Engineering Pipeline
**16 engineered features** feed into XGBoost model for delay prediction.

### SHAP Value Extraction
Every prediction includes SHAP (SHapley Additive exPlanations) values showing exact feature attribution.

---

## 🧪 Resilience & Edge Cases

### Tool Failures Handled With Fallback
- 8-second timeout per tool
- Redis cache fallback (6-hour TTL)
- Conservative defaults (MEDIUM severity)
- Uncertainty premium when stale signals

### Idempotency & Atomicity
- Celery task deduplication via Redis cache
- Atomic worker processing
- No duplicate analyses

---

## 🚀 API Endpoints

### Core Analysis

#### `POST /api/v1/analyze`
Trigger asynchronous shipment risk analysis.

#### `GET /api/v1/analyze/{shipment_id}/stream` (SSE)
Server-Sent Events streaming of agent's ReAct trace in real-time.

### CRUD & History

#### `GET /api/v1/shipments`
List all tracked shipments (PII-filtered).

#### `GET /api/v1/shipments/{id}/history`
Timeline of risk score changes for a shipment.

### Observability

#### `GET /api/v1/health`
Health check

#### `GET /api/v1/metrics`
Prometheus-compatible metrics endpoint

---

## 🔐 Security & Compliance

### PII Encryption
- **Email fields**: Encrypted with Fernet/AES-256 at rest
- **Names**: Encrypted in database
- **API contract**: Pydantic models exclude PII from responses

### Authentication & Authorization
- **JWT tokens** with refresh/access flow
- **MFA**: OTP via email (mocked in demo, real SMTP in production)
- **RBAC**: "viewer" and "admin" roles
- **Audit logging**: All auth events logged with correlation IDs

---

## 🚀 How to Run

### Prerequisites
- Docker & Docker Compose
- Python 3.10+ (if running locally)
- Minikube (optional, for K8s deployment)

### Option 1: Docker Compose (Fastest)

```bash
# Clone repo
git clone <repo>
cd freight-sentinel

# Start full stack
docker-compose up --build -d

# Wait for services (30 seconds)
sleep 30

# Access services
API Docs:     http://localhost:8000/docs
Frontend:     http://localhost:5173
Grafana:      http://localhost:3000 (admin/admin)
```

#### First Time Setup
```bash
# Create test user
curl -X POST http://localhost:8000/api/v1/auth/login/otp-request \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "testpass123"}'

# Verify OTP (hardcoded as "123456" in demo)
curl -X POST http://localhost:8000/api/v1/auth/login/otp-verify \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "otp": "123456"}'
```

### Option 2: Local Development

#### Backend
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start services in separate terminals:

# 1. PostgreSQL
docker run -d -p 5432:5432 \
  -e POSTGRES_USER=admin \
  -e POSTGRES_PASSWORD=adminpassword \
  -e POSTGRES_DB=freight_db \
  postgres:15-alpine

# 2. Redis
docker run -d -p 6379:6379 redis:7-alpine

# 3. FastAPI
DATABASE_URL=postgresql://admin:adminpassword@localhost/freight_db \
CELERY_BROKER_URL=redis://localhost:6379/0 \
uvicorn app.main:app --reload

# 4. Celery Worker
celery -A app.worker.celery_app worker --loglevel=info
```

#### Frontend
```bash
cd freightsentinel-ui
npm install
npm run dev
```

### Option 3: Kubernetes (Minikube)

```bash
minikube start --memory=4096 --cpus=4
eval $(minikube docker-env)
docker build -t freight-api:latest ./backend
kubectl apply -f k8s/postgres.yaml
kubectl apply -f k8s/redis.yaml
kubectl apply -f k8s/api.yaml
kubectl apply -f k8s/worker.yaml
```

---

## 📈 Performance Characteristics

### Latency
- **Tool dispatch**: ~0.3-0.8s per tool (parallel = ~0.8s total)
- **ML inference**: ~50ms (XGBoost)
- **Full analysis end-to-end**: ~1.2s (cached tools) to 2s (fresh API calls)

### Throughput
- **Celery workers**: 2+ workers can process 200+ shipments/hour
- **Parallelization**: 4 tools per shipment, 0 wait (concurrent dispatch)
- **Idempotency**: Duplicate submissions reuse cached results (<10ms)

---

## 👥 Winning Features

✅ **Maintainability** - Clean MVC, Singleton pattern, RESTful API, Error logging
✅ **Scalability** - Event-driven (Celery/Redis), Atomic workers, Docker deployment
✅ **Security** - Login + JWT + MFA, PII encryption, RBAC, Correlation IDs
✅ **Observability** - Structured JSON logs (Loki-ready), Prometheus metrics
✅ **AI Excellence** - Explainable predictions (SHAP), Transparent agent (ReAct)
✅ **Wow Factor** - Live SSE streaming of agent thinking, Simulation mode, Post-mortem analysis

---

## 📝 License

Proprietary. For DeepFrog AI Solutions Pvt. Ltd.

---

## Support

- API Documentation: http://localhost:8000/docs
- Issues: GitHub Issues
