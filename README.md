# Hackathon Project Evaluator

An AI-powered full-stack web application that evaluates hackathon project submissions. Upload a ZIP file and a problem statement — the system analyzes the code and generates a structured evaluation report with weighted scores and insights.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Vite |
| Styling | Tailwind CSS + Framer Motion |
| Charts | Recharts |
| Backend | FastAPI (Python 3.11+) |
| Database | MongoDB (Motor async driver) |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| AI | OpenAI gpt-4o |

---

## Project Structure

```
.
├── backend/
│   ├── auth/               # Auth routes, service, utils, JWT dependency
│   ├── upload/             # Upload/analyze/result routes and service
│   ├── pipeline/           # ZIP processor, code analyzer, AI evaluator, scoring engine
│   ├── models/             # Pydantic MongoDB document models
│   ├── tests/              # Property-based and unit tests (Hypothesis + pytest)
│   ├── config.py           # pydantic-settings env config
│   ├── database.py         # Motor async MongoDB client
│   ├── main.py             # FastAPI app factory
│   └── requirements.txt
│
└── frontend/
    ├── src/
    │   ├── api/            # Axios client + typed API helpers
    │   ├── auth/           # AuthContext, ProtectedRoute, Login/Signup pages
    │   ├── upload/         # Upload page with drag-and-drop
    │   ├── result/         # Dashboard: ScoreGauge, CategoryChart, InsightCards
    │   ├── components/     # Shared: Spinner, ErrorBanner, DropZone
    │   └── test/           # Vitest + React Testing Library tests
    ├── package.json
    └── vite.config.ts
```

---

## Setup Instructions

### Prerequisites

- Python 3.11+
- Node.js 18+
- MongoDB (local or Atlas)
- OpenAI API key

---

### Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and set:
#   MONGO_URI=mongodb://localhost:27017
#   JWT_SECRET=your-strong-secret-key
#   OPENAI_API_KEY=sk-your-openai-key
#   UPLOAD_DIR=uploads

# Start the server
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.  
Interactive docs: `http://localhost:8000/docs`

---

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start the dev server
npm run dev
```

The app will be available at `http://localhost:5173`.

---

### Running Tests

**Backend (pytest + Hypothesis):**
```bash
cd backend
pytest -v
```

**Frontend (Vitest + React Testing Library):**
```bash
cd frontend
npm test
```

---

## API Reference

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/auth/signup` | No | Register new user, returns JWT |
| POST | `/auth/login` | No | Login, returns JWT |
| POST | `/upload` | JWT | Upload ZIP + problem statement |
| POST | `/analyze` | JWT | Trigger analysis pipeline |
| GET | `/result/{id}` | JWT | Get evaluation report |
| GET | `/health` | No | Health check |

---

## Scoring System

| Category | Weight | Formula |
|----------|--------|---------|
| Problem Match | 30% | `features_implemented / (implemented + missing) × 100` |
| Code Quality | 20% | `language_diversity + line_volume - weakness_penalty` |
| Execution/Structure | 25% | `dir_score + file_score + config_bonus` |
| Documentation | 10% | `README_presence (30) + README_length (up to 70)` |
| Innovation | 15% | `strength_score - weakness_penalty` |

All category scores are clamped to [0, 100]. Total = weighted sum, rounded to 1 decimal place.

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `MONGO_URI` | MongoDB connection string | `mongodb://localhost:27017` |
| `JWT_SECRET` | Secret key for JWT signing | `change-me-in-production` |
| `OPENAI_API_KEY` | OpenAI API key | _(required)_ |
| `UPLOAD_DIR` | Directory for uploaded files | `uploads` |
# AI-CODE-FEEDBACK-ANALYZER
