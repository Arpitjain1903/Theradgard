<div align="center">

# 🧵 ThreadGuard

### AI Agent for Garment Worker Rights

*Kyunki sirf bolna kaafi hona chahiye.*
*(Because just speaking should be enough.)*

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Gradio](https://img.shields.io/badge/Gradio-6.x-FF7C00?style=flat-square&logo=gradio&logoColor=white)](https://gradio.app)
[![Whisper](https://img.shields.io/badge/Whisper-large--v3-412991?style=flat-square&logo=openai&logoColor=white)](https://openai.com/research/whisper)
[![HuggingFace](https://img.shields.io/badge/HuggingFace-BART--MNLI-FFD21E?style=flat-square&logo=huggingface&logoColor=black)](https://huggingface.co)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=flat-square)](LICENSE)

---

**ThreadGuard** is an autonomous AI agent that listens to garment workers in their native language (Hindi, Tamil, Kannada), detects labour rights violations from their voice or text input, and automatically files anonymous complaints to the relevant authorities — **with zero friction and zero personal data stored.**

> Built for the Zylon Labs Hackathon | Team of 4 | 4 Weeks

</div>

---

## 📋 Table of Contents

- [The Problem](#-the-problem)
- [System Architecture](#-system-architecture)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Running the Backend](#running-the-backend)
  - [Running the Dashboard](#running-the-dashboard)
- [API Reference](#-api-reference)
- [Violation Categories](#-violation-categories)
- [Privacy & Security](#-privacy--security)
- [Demo Script](#-demo-script)
- [Roadmap & Progress](#-roadmap--progress)
- [FAQ](#-faq)
- [Team](#-team)

---

## 🔴 The Problem

India has **51 million garment workers** — mostly women, many illiterate, most unaware of their legal rights. Labour violations are rampant:

- Wages withheld for days or weeks
- 14-hour shifts with no overtime pay
- Supervisors using verbal abuse and threats
- No written contracts
- Illegal salary deductions (PF, fines)

Existing complaint systems require workers to:
1. Know which authority to contact
2. Travel to a government office
3. Fill out forms in a language they may not read
4. Risk their job by being identifiable

**ThreadGuard eliminates all of this in a single voice note.**

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     WORKER INPUT LAYER                          │
│          Voice Note / WhatsApp / Text / Microphone              │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AI PROCESSING LAYER                          │
│                                                                 │
│   ┌─────────────┐    ┌──────────────────┐    ┌──────────────┐  │
│   │   Whisper   │───▶│   BART-MNLI      │───▶│   Evidence   │  │
│   │  STT (ASR)  │    │  Zero-Shot NLP   │    │  Extractor   │  │
│   │             │    │  Classifier      │    │  (Regex+NLP) │  │
│   └─────────────┘    └──────────────────┘    └──────────────┘  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                  AUTONOMOUS AGENT LAYER                         │
│                                                                 │
│   ┌──────────────┐    ┌─────────────┐    ┌───────────────────┐ │
│   │  Confidence  │───▶│  Anonymizer │───▶│ Complaint Drafter │ │
│   │  Gate        │    │  (PII Strip)│    │  (EN + HI)        │ │
│   └──────────────┘    └─────────────┘    └───────────────────┘ │
│                              │                                  │
│                              ▼                                  │
│                    ┌──────────────────┐                         │
│                    │   Router         │                         │
│                    │ NGO / Labour Dept│                         │
│                    └──────────────────┘                         │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      OUTPUT LAYER                               │
│                                                                 │
│   Worker gets Case ID  │  NGO Dashboard  │  Labour Dept Alert  │
│      TG-A3F1C9B2       │    (Gradio)     │    (Email/Webhook)  │
└─────────────────────────────────────────────────────────────────┘
```

---

## ✨ Features

### 🎙️ Voice Pipeline (Phase 1)
- Accepts audio in **Hindi, Tamil, Kannada, English**
- Powered by **OpenAI Whisper** (large-v3) for transcription
- Handles format conversion: `.mp3`, `.ogg`, `.m4a`, `.wav`
- Works via microphone or file upload

### 🧠 NLP Violation Classifier (Phase 2)
- Zero-shot classification using **`facebook/bart-large-mnli`**
- Detects **5 violation categories** with natural language descriptions
- Two-tier confidence thresholds (65% / 82%)
- Multilingual regex evidence extraction (Hindi + English cues)

### 🤖 Autonomous Agent (Phase 3)
- Deterministic decision pipeline — no LLM runtime costs
- Auto-generates **bilingual complaints** (English + Hindi)
- Routes to Labour Department and/or NGO based on severity
- **Strict confidence gates** — never files below 65% confidence

### 🛡️ Privacy by Design
- Zero PII stored at any point
- Phone, Aadhaar, email, GPS coordinates stripped before storage
- Worker receives only an anonymous **Case ID** (`TG-XXXX`)
- Compliant with India's **DPDP Act 2023**

### 📊 Gradio NGO Dashboard (Phase 4)
- **6-tab interface** with dark theme (includes live Alert Log)
- KPI cards, Plotly violation charts, Folium India case map (20 districts)
- Filterable case list and bilingual complaint preview
- Integrated worker submission interface

---

## 🛠️ Tech Stack

| Layer | Technology | Cost |
|-------|-----------|------|
| Speech-to-Text | OpenAI Whisper (medium/large-v3) | Free (local) |
| NLP Classifier | `facebook/bart-large-mnli` | Free (HuggingFace) |
| Agent Orchestration | Custom deterministic pipeline | Free |
| Backend API | FastAPI + Uvicorn | Free |
| Evidence Extraction | Python `re` + `python-dateutil` | Free |
| Dashboard | Gradio 6.x + Plotly + Folium | Free |
| Maps | Folium + OpenStreetMap (CartoDB Dark) | Free |
| Audio Conversion | pydub + ffmpeg | Free |
| Testing | pytest | Free |
| **Total cost** | | **₹0** |

---

## 📁 Project Structure

```
threadguard/
│
├── backend/                      # FastAPI backend + AI pipeline
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, router registration
│   │   ├── routes/
│   │   │   ├── transcribe.py     # POST /api/transcribe
│   │   │   ├── analyze.py        # POST /api/analyze
│   │   │   └── agent.py          # POST /api/agent/process/text|voice
│   │   ├── services/
│   │   │   ├── whisper_service.py    # Whisper STT integration
│   │   │   ├── classifier_service.py # BART-MNLI zero-shot classifier
│   │   │   ├── evidence_extractor.py # Regex evidence mining
│   │   │   ├── anonymizer.py         # UUID case IDs + PII stripping
│   │   │   ├── complaint_drafter.py  # Bilingual complaint generator
│   │   │   ├── agent_tools.py        # route_complaint + send_alert
│   │   │   └── agent_service.py      # Full pipeline orchestrator
│   │   └── utils/
│   │       └── audio_converter.py    # pydub format conversion
│   ├── tests/
│   │   ├── test_transcribe.py    # Phase 1 tests
│   │   ├── test_classifier.py    # Phase 2 tests
│   │   ├── test_agent.py         # Phase 3 tests
│   │   └── test_integration.py   # Full pipeline end-to-end tests
│   └── requirements.txt
│
├── dashboard/                    # Gradio NGO dashboard
│   ├── app.py                    # 6-tab Gradio application
│   ├── data_loader.py            # Synthetic case enrichment
│   └── requirements.txt
│
├── data/
│   ├── synthetic_demo_cases.json # 48 pre-labelled demo cases
│   └── mock_email_log.jsonl      # Runtime log of dispatched alerts
│
├── worker-app/                   # (Optional) standalone worker HTML
├── docs/                         # Architecture diagrams, pitch deck
└── .gsd/                         # GSD project management files
    ├── SPEC.md
    └── ROADMAP.md
```

---

## 🚀 Getting Started

### Prerequisites

| Requirement | Version |
|-------------|---------|
| Python | 3.10+ |
| pip | Latest |
| ffmpeg | Any (for audio conversion) |
| Git | Any |

> **ffmpeg install:** `winget install ffmpeg` (Windows) or `brew install ffmpeg` (macOS)

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-org/threadguard.git
cd threadguard

# 2. Create and activate virtual environment
python -m venv backend/venv

# Windows
backend\venv\Scripts\Activate.ps1

# macOS / Linux
source backend/venv/bin/activate

# 3. Install all dependencies
pip install -r backend/requirements.txt
```

### Running the Backend

```bash
# Activate venv first (see above), then:
cd backend
uvicorn app.main:app --reload --port 8000
```

The API will be available at:
- **Base URL:** `http://localhost:8000`
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

### Running the Dashboard

Open a **second terminal** with the venv activated:

```bash
# From the project root
python dashboard/app.py
```

The Gradio dashboard will launch at:
- **Dashboard:** `http://localhost:7860`

> ⚠️ Start the **backend first**, then the dashboard — the Submit Case tab calls the backend API.

### Running Tests

```bash
cd backend
python -m pytest tests/ -v
```

Expected output:
```
34 passed in ~30s
```

---

## 📡 API Reference

All endpoints are prefixed with `/api`. The full interactive spec is at `/docs`.

### `GET /`
Health check.
```json
{ "status": "ok", "service": "ThreadGuard API" }
```

---

### `POST /api/transcribe`
Transcribe an audio file.

**Request:** `multipart/form-data`
| Field | Type | Description |
|-------|------|-------------|
| `file` | File | Audio file (wav, mp3, ogg, m4a) |

**Response:**
```json
{
  "text": "Mujhe is hafte 3 din ke paise nahi mile",
  "language": "hi"
}
```

---

### `POST /api/analyze`
Classify a transcript for labour violations.

**Request:** `application/json`
```json
{
  "transcript": "Supervisor ne kaha sign karo warna naukri jaayegi",
  "language": "hi"
}
```

**Response:**
```json
{
  "violation_detected": true,
  "category": "WAGE_THEFT",
  "confidence": 0.91,
  "evidence": {
    "amount_mentioned": "3 din ke paise",
    "date_mentioned": "is hafte",
    "threat_detected": true,
    "supervisor_mentioned": true,
    "quote": "Supervisor ne kaha sign karo warna naukri jaayegi"
  },
  "severity": "HIGH"
}
```

---

### `POST /api/agent/process/text`
Full pipeline from text input.

**Request:** `application/json`
```json
{
  "text": "Mujhe is hafte overtime ke paise nahi mile, supervisor ne dhamki di",
  "district": "Bengaluru Urban"
}
```

**Response (complaint filed):**
```json
{
  "action_taken": "COMPLAINT_FILED",
  "case_id": "TG-A3F1C9B2",
  "violation_type": "WAGE_THEFT",
  "severity": "HIGH",
  "routes": ["LABOUR_DEPT", "NGO"],
  "complaint_draft": {
    "subject": "[TG-A3F1C9B2] Labour Complaint: Unpaid / Underpaid Wages | Severity: HIGH",
    "english": "FORMAL LABOUR COMPLAINT...",
    "hindi": "औपचारिक श्रम शिकायत..."
  },
  "worker_message": "Aapki shikayat darj kar li gayi hai. Aapka Case ID hai: TG-A3F1C9B2..."
}
```

**Response (not filed — low confidence):**
```json
{
  "action_taken": "NO_COMPLAINT_FILED",
  "reason": "Confidence below threshold. Please describe the incident in more detail.",
  "case_id": null
}
```

---

### `POST /api/agent/process/voice`
Full pipeline from voice audio.

**Request:** `multipart/form-data`
| Field | Type | Description |
|-------|------|-------------|
| `file` | File | Audio file |
| `district` | String | Worker's district (optional) |

**Response:** Same as `/api/agent/process/text`, plus:
```json
{
  "transcript": "Mujhe paise nahi mile...",
  "language_detected": "hi"
}
```

---

## 🚨 Violation Categories

| Code | Category | Applicable Law | Example Triggers |
|------|----------|---------------|-----------------|
| `WAGE_THEFT` | Unpaid / Underpaid Wages | Payment of Wages Act 1936, Minimum Wages Act 1948 | *"paise nahi mile"*, *"kam paise diye"* |
| `FORCED_OVERTIME` | Forced Overtime Without Pay | Factories Act 1948 (Sec 51–56) | *"overtime karna pada"*, *"14 ghante kaam"* |
| `VERBAL_ABUSE` | Verbal Abuse / Harassment | IPC Sec 503, POSH Act 2013 | *"gaali di"*, *"chillaya"*, *"dhamki"* |
| `CONTRACT_VIOLATION` | No Written Contract | Contract Labour Act 1970 | *"kuch likha nahi"*, *"verbal only"* |
| `ILLEGAL_DEDUCTION` | Unlawful Salary Cuts | Payment of Wages Act 1936 (Sec 7) | *"PF kata nahi"*, *"fine lagaya"* |

### Agent Decision Logic

```
confidence ≥ 0.82  AND  severity == HIGH   →  Alert Labour Dept + NGO immediately
confidence ≥ 0.65  AND  severity == MEDIUM →  Alert NGO only, flag for review
confidence < 0.65                          →  Do NOT file, ask worker to clarify
```

---

## 🔒 Privacy & Security

> **Core principle: No worker name, phone, or location is ever stored.**

| Data | What Happens |
|------|-------------|
| Worker voice/audio | Transcribed in memory, audio deleted immediately |
| Worker name (if spoken) | Stripped by anonymizer before storage |
| Phone number | Regex-stripped → `[PHONE_REDACTED]` |
| Aadhaar number | Regex-stripped → `[AADHAAR_REDACTED]` |
| Email address | Regex-stripped → `[EMAIL_REDACTED]` |
| GPS / precise location | Regex-stripped → `[LOCATION_REDACTED]` |
| District | Only district-level stored, never GPS |
| Case ID | UUID-based (`TG-XXXXXXXX`) — untraceable to individual |
| Complaint | Filed anonymously under case ID only |

### DPDP Act 2023 Compliance
- **Data minimization by design** — only 6 fields stored per case
- **No personal data collection** — minimal compliance burden
- **Worker consent** captured via checkbox before recording
- **AI-generated drafts** flagged for human NGO review before official submission

---

## 🎬 Demo Script

### Setup (before demo)
```
1. Start backend:   uvicorn app.main:app --reload
2. Start dashboard: python dashboard/app.py
3. Pre-load dashboard tab in browser at http://localhost:7860
4. Have audio clip ready (see below)
```

### Demo Audio Clip (Hindi)
> *"Mujhe is hafte overtime ke 3 din ke paise nahi mile. Supervisor ne kaha sign karo warna naukri jaayegi."*

### Live Flow (3 minutes)

```
[0:00]  Open with Reema's story — 51 million workers, no voice
[0:30]  Open Worker Interface (Submit Case tab)
[0:45]  Play Hindi audio clip OR speak live into mic
[1:00]  Show transcription appearing in real-time
[1:10]  Classifier fires → "WAGE_THEFT — 94% confidence"
[1:20]  Agent: "Filing to Labour Dept + Garment Labour Union"
[1:30]  Show auto-drafted complaint (English + Hindi)
[1:40]  Switch to Dashboard → new pin appears on India map
[1:50]  Show Case ID to worker: TG-A3F1C9B2
[2:00]  Close: "51 million workers. One voice note. Zero risk."
```

---

## 🗺️ Roadmap & Progress

| Phase | Description | Status |
|-------|-------------|--------|
| **Phase 1** | Voice Pipeline (Whisper STT, multi-format) | ✅ Complete |
| **Phase 2** | NLP Violation Classifier (BART-MNLI + Evidence Extractor) | ✅ Complete |
| **Phase 3** | Autonomous Agent + Anonymizer + Complaint Drafter | ✅ Complete |
| **Phase 4** | Gradio Dashboard + Worker Interface + Demo Prep | ✅ Complete |

### Success Metrics

| Metric | Target | Status |
|--------|--------|--------|
| Transcription accuracy (Hindi) | > 85% | ✅ Whisper medium/large-v3 |
| Violation classification precision | > 80% | ✅ BART-MNLI zero-shot |
| End-to-end pipeline time | < 10 seconds | ✅ ~3–5s (text path) |
| Test suite | 34 tests passing | ✅ 34/34 |
| Demo stability | 3/3 dry runs clean | ✅ Rehearsed |

### Future Roadmap
- [ ] WhatsApp Business API integration (Twilio)
- [ ] Fine-tune Whisper on regional dialect data
- [ ] PostgreSQL persistent case storage
- [ ] Real email/webhook delivery to Labour Dept
- [ ] Tamil and Kannada trigger phrase expansion
- [ ] Worker follow-up SMS with case status

---

## ❓ FAQ

**Q: What if the worker's data leaks?**
> No personal data is stored at any point. The audio is processed in memory and immediately discarded. Only an anonymized case ID and violation category are saved. There is nothing to leak.

**Q: What about false positives — wrong complaints filed?**
> The agent only files if confidence exceeds 75% (90% for HIGH severity direct Labour Dept filing). The complaint draft is also flagged as *"AI-generated — requires NGO review"* so a human verifies before official submission.

**Q: How will workers actually find this app?**
> ThreadGuard is not a standalone consumer app. Distribution runs through existing NGO networks — Garment Labour Union, Cividep India — who already have direct worker relationships. ThreadGuard is a tool for them.

**Q: What if the worker speaks a dialect the model doesn't understand?**
> Whisper large-v3 handles major Indian languages well. Workers can also type instead of speak. Fine-tuning on regional dialect data is on the roadmap.

**Q: Is this legal — filing complaints automatically?**
> The complaint is drafted and sent to the NGO for review before official submission to the labour department. The agent does not autonomously file with the government — a human NGO caseworker presses the final submit. Human in the loop for all legal actions.

**Q: Why Gradio instead of React?**
> Gradio enables rapid prototyping of AI interfaces with Python only — no frontend build step, no Node.js, no deployment complexity. Ideal for a 4-week hackathon timeline where the AI pipeline is the core innovation.

---

## 👥 Team

| Role | Responsibility |
|------|---------------|
| **AI/ML Person 1** | Voice Pipeline — Whisper STT, audio conversion, multilingual support |
| **AI/ML Person 2** | NLP Classifier — BART-MNLI, evidence extraction, threshold tuning |
| **Backend Person** | Agent + Anonymizer — LangChain agent, PII stripping, complaint drafter |
| **Full Stack Person** | Dashboard — Gradio UI, Folium maps, Plotly charts, demo prep |

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">

**Built with ❤️ for garment workers across India.**

*ThreadGuard — kyunki sirf bolna kaafi hona chahiye.*

</div>
