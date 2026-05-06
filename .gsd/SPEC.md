# SPEC.md — Project Specification

> **Status**: `FINALIZED`

## Vision
ThreadGuard is an autonomous AI agent that listens to garment workers in their native language (Hindi, Tamil, Kannada), detects labour rights violations from their voice or text input, and automatically files anonymous complaints to the relevant authorities — with zero friction for the worker.

## Goals
1. Accept voice input in Hindi, Tamil, Kannada and transcribe it accurately using Whisper.
2. Classify transcripts into violation categories and extract evidence using an NLP classifier.
3. Automatically draft and route anonymous complaints via a LangChain agent.
4. Provide a dashboard for NGOs to view aggregated cases and a simple UI for workers to submit cases.

## Non-Goals (Out of Scope)
- Storing personally identifiable information (PII). No worker name, phone, or precise location will be stored.
- Fully autonomous submission to government portals without human-in-the-loop review.
- Building a standalone consumer app; we will leverage existing NGO networks (e.g. WhatsApp / simple web UI).

## Users
- Garment factory workers
- NGOs (e.g., Garment Labour Union, Cividep India)
- Labour departments

## Constraints
- **Technical**: Must handle audio format conversion. Must use open models where possible (Whisper Large V3, facebook/bart-large-mnli) to keep costs near zero.
- **Timeline**: 4 weeks.
- **Privacy**: Strict DPDP Act compliance through data minimization and anonymization by design.

## Success Criteria
- [ ] Transcription accuracy (Hindi) > 85%
- [ ] Violation classification precision > 80%
- [ ] End-to-end pipeline time < 10 seconds
- [ ] 3/3 dry runs for the demo without crashing
