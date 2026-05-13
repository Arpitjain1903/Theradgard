<div align="center">

```
╔╦╗╦ ╦╦═╗╔═╗╔═╗╔╦╗╔═╗╦ ╦╔═╗╦═╗╔╦╗
 ║ ╠═╣╠╦╝║╣ ╠═╣ ║║║ ╦║ ║╠═╣╠╦╝ ║║
 ╩ ╩ ╩╩╚═╚═╝╩ ╩═╩╝╚═╝╚═╝╩ ╩╩╚══╩╝
```

# 🧵 ThreadGuard
### AI-Powered Labour Rights Protection for Informal Workers

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.135-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![SQLite](https://img.shields.io/badge/SQLite-Complaints_DB-003B57?style=flat-square&logo=sqlite&logoColor=white)](https://sqlite.org)
[![Whisper](https://img.shields.io/badge/Whisper-medium%2Flarge--v3-412991?style=flat-square&logo=openai&logoColor=white)](https://openai.com/research/whisper)
[![BART-MNLI](https://img.shields.io/badge/HuggingFace-BART--MNLI-FFD21E?style=flat-square&logo=huggingface&logoColor=black)](https://huggingface.co/facebook/bart-large-mnli)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=flat-square)](LICENSE)
[![Demo Ready](https://img.shields.io/badge/Demo-Ready-FF6B35?style=flat-square)]()

---

> **ThreadGuard** listens to garment workers in their own language, detects labour rights violations, and automatically files anonymous complaints to the right authority — with zero forms, zero friction, and zero personal data stored.
>
> *Kyunki sirf bolna kaafi hona chahiye — Because just speaking should be enough.*

</div>

---

## 🔴 The Problem

India has **51 million garment workers** — mostly women, many illiterate, most unaware of their legal rights.

Existing complaint systems require workers to:
1. Know *which* authority to contact
2. Travel to a government office
3. Fill out forms in a language they may not read
4. Risk their job by being identifiable

**ThreadGuard eliminates all of this in a single voice note.**

---

## 🎯 What It Does

A worker speaks or types about their problem — in Hindi, Tamil, Bengali, or English. ThreadGuard's AI pipeline automatically **classifies the violation**, **strips all personal data**, **routes the complaint** to the correct NGO and Labour Department, and **generates a bilingual formal complaint** — all in under 10 seconds. The worker receives only a private Case ID like `TG-A3F1C9B2`.

---

## ✨ Key Features

| Feature | Detail |
|---------|--------|
| 🎤 **Voice Filing** | Mic or file upload — Hindi, Tamil, Bengali, English |
| 🤖 **AI Violation Classifier** | `facebook/bart-large-mnli` zero-shot, 5 categories |
| 🔊 **Whisper STT** | OpenAI Whisper medium/large-v3, auto-language detection |
| 🗺️ **Smart NGO Routing** | 16 cities × 12 states × 5 violation types |
| 📜 **Law Citation** | Auto-cites Payment of Wages Act, Factories Act, IPC etc. |
| 🕵️ **PII Anonymization** | Phone, Aadhaar, email, GPS stripped before any storage |
| 📊 **Complaint Dashboard** | HTML/JS dashboard — case map, history, status tracker |
| 🏛️ **SAMADHAN Deep Links** | Direct links to state labour portal per complaint |
| 🌐 **Multilingual UI** | EN / HI / BN / TA with live switcher |
| 💾 **SQLite Persistence** | Complaints + audit log, WAL mode, idempotent writes |
| 🔐 **OTP Auth** | Mock OTP login (1234), JWT token, demo-safe |

---

## 🏗️ Architecture

```
Worker App (HTML/JS — dashboard/screens/)
         │
         │  multipart/form-data or JSON
         ▼
┌─────────────────────────────────────────────┐
│         FastAPI Backend  (port 8000)         │
│                                              │
│  GET  /                  ← health check      │
│  GET  /api/warmup        ← model readiness   │
│                                              │
│  POST /api/agent/route   ← complaint intake  │
│       │  RouteComplaintRequest               │
│       └─ insert_complaint() → SQLite         │
│                                              │
│  POST /api/agent/process/text  ← AI pipeline │
│       │  text + district                     │
│       ├─ BART-MNLI Classifier                │
│       ├─ Confidence Gate (≥75%)              │
│       ├─ PII Anonymizer                      │
│       ├─ Complaint Drafter (EN + HI)         │
│       ├─ NGO Router (ngo_dataset.json)       │
│       └─ Mock Alert Sender                   │
│                                              │
│  POST /api/agent/process/voice ← STT + AI   │
│       │  audio file (≤10MB, ≤120s)           │
│       ├─ Whisper STT (medium/large-v3)       │
│       └─ → same pipeline as /text            │
│                                              │
│  POST /api/transcribe    ← standalone STT    │
│  POST /api/analyze       ← standalone NLP    │
│  GET  /api/complaints/{case_id} ← status     │
│                                              │
│  POST /api/auth/login                        │
│  POST /api/auth/register                     │
│  POST /api/auth/send_otp                     │
│  POST /api/auth/verify_otp                   │
│  GET  /api/auth/me                           │
│                                              │
│  SQLite: backend/app/complaints.db           │
│    ├── complaints (12 fields)                │
│    └── audit_log (event trail)               │
└─────────────────────────────────────────────┘
         │
         ▼
NGO Directory (data/ngo_dataset.json)
  12 states × 16 cities × 5 violation types
  + Labour Dept portal + SAMADHAN URLs
```

---

## 🚨 Violation Categories

| Code | Category | Law Cited | Trigger Phrases |
|------|----------|-----------|-----------------|
| `WAGE_THEFT` | Unpaid / Underpaid Wages | Payment of Wages Act 1936, Minimum Wages Act 1948 | *"paise nahi mile", "3 months salary"* |
| `CHILD_LABOUR` | Underage Workers | Child Labour Act 1986, Section 3 | *"child working", "baccha kaam kar raha"* |
| `SAFETY_HAZARD` | Dangerous Conditions | Factories Act 1948, Section 7A | *"no safety gear", "machine broke"* |
| `VERBAL_ABUSE` | Harassment / Threats | IPC Section 504 | *"gaali di", "dhamki", "supervisor shouting"* |
| `WRONGFUL_DISMISSAL` | Illegal Termination | Industrial Disputes Act 1947, Section 25F | *"fired without notice", "naukri gayi"* |

### Agent Decision Gate
```
confidence ≥ 75%  →  COMPLAINT_FILED   → route to NGO + Labour Dept
confidence < 75%  →  NO_COMPLAINT_FILED → ask worker to describe more
```

---

## 🗺️ Coverage

**12 States:** Delhi · Maharashtra · Gujarat · Uttar Pradesh · Punjab ·
Tamil Nadu · Rajasthan · West Bengal · Karnataka · Telangana · Jharkhand · Haryana

**16 NGO Cities:** Delhi · Mumbai · Surat · Ludhiana · Ahmedabad · Moradabad ·
Tirupur · Kanpur · Jaipur · Hyderabad · Chennai · Kolkata · Lucknow ·
Bangalore · Jamshedpur · Rajkot

---

## 🚀 Quick Start

### Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.12+ | [python.org](https://python.org) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org) |
| ffmpeg | Any | `winget install ffmpeg` / `brew install ffmpeg` |
| Git | Any | [git-scm.com](https://git-scm.com) |

### Installation

```bash
# 1. Clone
git clone https://github.com/Arpitjain1903/Theradgard.git
cd Theradgard

# 2. Create venv inside backend/
cd backend
python -m venv venv

# 3. Activate venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt
```

### Start the Backend

**Windows — easiest way (double-click):**
```
start_backend.bat
```

**Mac/Linux:**
```bash
chmod +x start_backend.sh
./start_backend.sh
```

**Manual (always use venv Python):**
```bash
# Windows:
backend\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Mac/Linux:
./backend/venv/bin/python -m uvicorn app.main:app --reload --port 8000
```

> ⚠️ **Critical:** Always launch with `venv\Scripts\python.exe`, NOT system `python`. The system Python lacks `whisper` and will fail to start.

### Open the App

```
Open dashboard/screens/file_a_complaint_2.html in your browser
```

| URL | Purpose |
|-----|---------|
| `http://localhost:8000` | Backend health check |
| `http://localhost:8000/docs` | Interactive API (Swagger UI) |
| `http://localhost:8000/api/warmup` | Model readiness probe |
| `dashboard/screens/file_a_complaint_2.html` | Worker complaint form |
| `dashboard/screens/complaint_status.html` | Case tracking |
| `dashboard/screens/history.html` | Complaint history |
| `dashboard/screens/confirmation.html` | Submission confirmation |

---

## 📡 API Reference

### `GET /`
```json
{ "status": "ok", "service": "ThreadGuard API" }
```

### `POST /api/agent/route`
Intake a pre-routed complaint from the frontend form. Persists to SQLite.

```json
{
  "complaintId": "TG-2025-ABC",
  "type": "wage_theft",
  "severity": "High",
  "state": "Maharashtra",
  "district": "Mumbai",
  "ngoName": "CITU Maharashtra",
  "deptName": "Maharashtra Labour Dept",
  "lawReference": "Payment of Wages Act 1936",
  "submittedAt": "2025-01-01T10:00:00Z"
}
```
**Response:** `{ "status": "received", "case_id": "TG-2025-ABC" }`

### `POST /api/agent/process/text`
Full AI pipeline from raw text.

```json
{ "text": "My employer hasn't paid me for 3 months", "district": "Mumbai" }
```
**Response:** Full complaint object with `case_id`, `violation_type`, `severity`, `routes`, bilingual `complaint_draft`, and `worker_message`.

### `POST /api/agent/process/voice`
Full pipeline from audio file.

- **Form fields:** `file` (audio), `district` (string)
- **Guards:** ≤10 MB, ≤120 seconds
- **Response:** Same as `/text` + `transcript`, `language_detected`, `model_used`

### `GET /api/complaints/{case_id}`
Look up a complaint by Case ID (used by status tracker).

### `GET /api/warmup`
Returns readiness of Whisper and BART-MNLI models:
```json
{
  "status": "ready",
  "models": { "whisper": {"ready": true}, "bart_mnli": {"ready": true} }
}
```

---

## 🗄️ Database Schema

File: `backend/app/complaints.db` (auto-created on first run)

```sql
CREATE TABLE complaints (
    case_id       TEXT PRIMARY KEY,   -- TG-XXXXXXXX
    type          TEXT NOT NULL,      -- wage_theft, child_labour, etc.
    description   TEXT,
    severity      TEXT NOT NULL,      -- Low/Medium/High/Critical
    state         TEXT NOT NULL,
    district      TEXT DEFAULT '',
    pincode       TEXT DEFAULT '',
    ngo_name      TEXT,
    ngo_email     TEXT,
    dept_name     TEXT,
    dept_phone    TEXT,
    dept_samadhan TEXT,               -- SAMADHAN portal URL
    law_reference TEXT,
    lang          TEXT DEFAULT 'EN',
    submitted_at  TEXT NOT NULL,
    status        TEXT DEFAULT 'processing',
    created_at    TEXT NOT NULL
);

CREATE TABLE audit_log (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id  TEXT NOT NULL,
    event    TEXT NOT NULL,           -- RECEIVED, STATUS→RESOLVED, etc.
    detail   TEXT,
    ts       TEXT NOT NULL
);
```

---

## 🔒 Privacy & Security

> **Core principle: No worker PII is ever stored.**

| Data | What Happens |
|------|-------------|
| Audio file | Transcribed in RAM, deleted immediately after |
| Worker name | Stripped by anonymizer → `[NAME_REDACTED]` |
| Phone number | Stripped → `[PHONE_REDACTED]` |
| Aadhaar | Stripped → `[AADHAAR_REDACTED]` |
| Email | Stripped → `[EMAIL_REDACTED]` |
| GPS location | Stripped → `[LOCATION_REDACTED]` |
| District | Only district-level stored, never GPS |
| Case ID | UUID-based — untraceable to individual |
| Complaint | Filed anonymously, flagged for NGO review |

- **Confidence gate:** Never files below 75% confidence
- **Human-in-the-loop:** All AI-generated drafts require NGO caseworker approval before official submission
- **DPDP Act 2023 compliant** — minimal data, no cross-border transfer

---

## 🛠️ Tech Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Web Framework | FastAPI + Uvicorn | 0.135 / 0.41 |
| Data Validation | Pydantic | 2.11 |
| Speech-to-Text | OpenAI Whisper | 20240930 |
| Violation Classifier | `facebook/bart-large-mnli` | via Transformers 5.4 |
| ML Framework | PyTorch | 2.7 |
| Audio Conversion | pydub + ffmpeg | 0.25 |
| NLP / PII Stripping | spaCy + regex | 3.8 |
| Database | SQLite (WAL mode) | stdlib |
| HTTP Client | httpx | 0.29 |
| Auth | PyJWT + mock OTP | 2.12 |
| Frontend | Vanilla HTML / CSS / JS | — |
| Testing | pytest | 9.0 |
| **Total cloud cost** | | **₹0** |

---

## 📁 Project Structure

```
threadguard/
├── backend/
│   ├── app/
│   │   ├── main.py                   # FastAPI app + lifespan + CORS
│   │   ├── db.py                     # SQLite layer (complaints + audit_log)
│   │   ├── routes/
│   │   │   ├── agent.py              # /api/agent/* endpoints
│   │   │   ├── transcribe.py         # /api/transcribe
│   │   │   ├── analyze.py            # /api/analyze
│   │   │   └── auth.py               # /api/auth/* (OTP login)
│   │   ├── services/
│   │   │   ├── whisper_service.py    # Whisper STT (GPU auto-select)
│   │   │   ├── classifier_service.py # BART-MNLI zero-shot classifier
│   │   │   ├── agent_service.py      # Pipeline orchestrator
│   │   │   ├── anonymizer.py         # Case ID + PII stripping
│   │   │   ├── complaint_drafter.py  # Bilingual complaint generator
│   │   │   └── agent_tools.py        # route_complaint + send_alert
│   │   └── utils/
│   │       └── audio_converter.py    # pydub format conversion
│   ├── tests/
│   ├── requirements.txt
│   └── venv/                         # Virtual environment (not committed)
│
├── dashboard/
│   └── screens/
│       ├── file_a_complaint_2.html   # Worker complaint form (NGO_DATA embedded)
│       ├── confirmation.html          # Submission confirmation + severity badge
│       ├── complaint_status.html     # Live case tracker
│       └── history.html              # Complaint history
│
├── data/
│   └── ngo_dataset.json              # 12 states, 16 cities, 5 violation types
│
├── start_backend.bat                 # Windows one-click launcher
├── start_backend.sh                  # Mac/Linux one-click launcher
└── docs/                             # Architecture diagrams, pitch deck
```

---

## 🎬 Demo Script (3 Minutes)

### Pre-demo Setup
```
1. Run:  start_backend.bat  (or start_backend.sh)
2. Wait: ~10s for "✅ ThreadGuard: Model warmed up"
3. Open: dashboard/screens/file_a_complaint_2.html
```

### Live Demo Flow

```
[0:00]  "51 million garment workers. No voice. No recourse."
[0:20]  Open Worker Form → Select "Wage Theft"
[0:35]  Type: "My employer has not paid me for 3 months"
        OR record voice note in Hindi
[0:50]  Select State: Maharashtra → City: Mumbai
[1:00]  Submit → Show API response: TG-XXXXXXXX
[1:15]  Show auto-generated bilingual complaint (EN + HI)
[1:30]  Show routing: CITU Maharashtra + Maharashtra Labour Dept
[1:45]  Open confirmation.html → Show SAMADHAN portal deep-link
[2:00]  "Zero personal data stored. Zero risk to the worker."
[2:15]  Open /docs → Show live Swagger UI
[2:30]  "One voice note. One Case ID. One step closer to justice."
```

### Demo Test Input
```
Hindi:   "Mujhe teen mahine se tankhwah nahi mili. Supervisor dhamki de raha hai."
English: "My employer has not paid my wages for 3 months and threatened me."
```

---

## 🧪 Running Tests

```bash
cd backend
# Activate venv first
venv\Scripts\activate   # Windows
source venv/bin/activate  # Mac/Linux

python -m pytest tests/ -v
```

---

## ❓ FAQ

**Q: Why does startup take ~60 seconds?**
> BART-MNLI (~1.6 GB) loads on first start. The `/api/warmup` endpoint is called automatically — subsequent requests are instant. Use `GET /api/warmup` to check readiness.

**Q: What if the worker speaks a dialect the model doesn't understand?**
> Workers can type instead of speak. Whisper large-v3 handles major Indian languages well. Fine-tuning on regional dialect data is on the roadmap.

**Q: Is filing complaints automatically legal?**
> AI-generated drafts are flagged for NGO caseworker review before official government submission. Human-in-the-loop for all legal actions.

**Q: What if there's no NGO in the worker's city?**
> The routing falls back to the state capital's NGO, then to the National Labour Helpline (1800-11-0001) if no state match exists.

**Q: Why SQLite and not PostgreSQL?**
> This is a hackathon demo. SQLite with WAL mode handles concurrent reads safely. A `get_complaint()` + `update_status()` interface abstracts storage — swapping to PostgreSQL requires only changing `db.py`.

---

## 🗺️ Roadmap

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Voice Pipeline (Whisper STT, multi-format) | ✅ Complete |
| Phase 2 | NLP Classifier (BART-MNLI + Evidence Extractor) | ✅ Complete |
| Phase 3 | Autonomous Agent + Anonymizer + Complaint Drafter | ✅ Complete |
| Phase 4 | HTML/JS Dashboard + Worker Form + OTP Auth | ✅ Complete |
| Phase 5 | WhatsApp API integration (Twilio) | 🔜 Planned |
| Phase 6 | Real email delivery (SendGrid) to Labour Dept | 🔜 Planned |
| Phase 7 | Worker follow-up SMS with case status | 🔜 Planned |
| Phase 8 | PostgreSQL + cloud deployment | 🔜 Planned |

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**Built with ❤️ for garment workers across India.**

*ThreadGuard — kyunki sirf bolna kaafi hona chahiye.*

*(Because just speaking should be enough.)*

</div>
