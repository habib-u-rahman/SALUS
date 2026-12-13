# SALUS — Project Status Summary

**An AI-Based Patient Safety Platform for Early Sepsis Warning and Continuous Medicine Safety Checking**
University Institute of Information Technology, PMAS-Arid Agriculture University, Rawalpindi
Team: Habib Ur Rahman (23-Arid-503), Zehra Nisar (23-Arid-617), Alishba Khalid Khan (23-Arid-484) · Supervisor: Mr. Muhammad Azher
Report date: 13 December 2026

---

## 1. Where we started

SALUS was built from an empty repository. There was no backend, no frontend, no database schema, and no trained model — only the idea: watch hospital patients continuously, predict sepsis early, and keep rechecking whether a patient's medicines are still safe as their condition changes, instead of checking once at prescribing time (the gap every existing system leaves open).

Since then the project has grown into a full-stack system: a FastAPI backend organised into 10 modules, a PostgreSQL schema with migrations, a React 19 frontend with four separate role-based portals (patient, doctor, nurse, admin), a trained-model pipeline for sepsis prediction, and 327 passing backend tests.

## 2. What is complete and working end-to-end today

| # | Module | Status | Evidence |
|---|---|:---:|---|
| 1 | Data Intake & Demo Generator | ✅ Done | FHIR-coded vitals/labs, validation, NEWS2 scoring, 3-scenario demo generator with adjustable replay speed. 96 backend tests. |
| 2 | Sepsis Prediction Engine | ✅ Done | LSTM + gradient-boosting training/eval scripts against PhysioNet 2019; qSOFA/NEWS2 baselines; a transparent rule-based score runs live until trained weights are deployed. 11 backend tests. |
| 7 | Patient Portal | ✅ Done (fixed this week) | Medicines, reminders/adherence, family links, warnings, Ask SALUS, hospital-record view. **This week we found and fixed the module running entirely on mock data** (a `VITE_MOCK_PORTAL` flag defaulted to mock and was never switched off) and verified every screen against the real backend with a live login. 56 backend tests. |
| 8 | Doctor & Nurse Dashboard | ✅ Done | Ward overview ranked by risk, alerts with reasoning trace, live WebSocket updates, patient timeline/replay. 24 backend tests. |
| 9 | Login & Role-Based Access | ✅ Done | Registration, email verification, JWT access + rotating refresh tokens, server-side role checks on every route, staff approval workflow. 67 backend tests. |
| 10 | Administrator Control Panel | ✅ Done (backend) | Account approvals, user management, runtime alert settings, audit log, system health. 24 backend tests. Visual parity against the Figma design is the one open item (see §4). |

**This week's fixes, specifically:**
- Patient portal frontend was disconnected from the real backend (mock mode default) — now wired to the live API and verified read/write end-to-end (login → home → mark dose taken → home reflects it).
- A real cross-account data leak: API responses carried no `Cache-Control` header, so a browser could serve one patient's cached data back after a different user logged in on the same browser. Fixed with a global `no-store` policy on every API response.
- Several leftover mock-data bugs in the patient portal (hardcoded demo patient IDs, a fully fabricated adherence chart, a fake "recognised medicine" fallback) replaced with real backend-driven data; one new backend field (`medicines_total`) added to support it.
- Admin account display name corrected across the seed script, docs, and the live database.

## 3. What is partially built

| # | Module | Status | What exists / what's missing |
|---|---|:---:|---|
| 3 | Prescription Reading & Medicine Recognition | 🟡 Partial | The slice used by the patient portal's "add by photo" flow works (upload → candidate extraction → confirm). The dedicated CNN handwriting model and the Pillbox-trained box/tablet image classifier described in the proposal are not yet trained. |
| 4 | RiskBridge (core contribution) | 🟡 Partial | Medicine interaction/safety checking and the warnings patients and doctors see are working. The full loop — a live sepsis-risk-score crossing triggering an automatic recheck of every current medicine with recalculated kidney/liver clearance — is not yet wired to Module 2's live predictions. |

## 4. What is not started

| # | Module | Status | Notes |
|---|---|:---:|---|
| 5 | Multi-Agent Workflow | ⏳ Not started | Folder structure only; no LangGraph graph, no agent orchestration yet. |
| 6 | Plain-Language Reports & Assistant | ⏳ Not started | Route file is an empty stub. "Ask SALUS" currently answers from a small hardcoded keyword list as a placeholder, not from the retrieval-augmented pipeline the design calls for. |

**Also outstanding:** visual QA of the admin panel against the Figma design file, and the sepsis model's trained weights are not yet deployed (the system currently runs on the transparent fallback score).

## 5. Why we assess the project at roughly 50% complete

Scoring each of the 10 modules on a 0–100% scale and averaging:

| Module | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | **Average** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Score | 100 | 70 | 35 | 45 | 10 | 5 | 90 | 100 | 100 | 85 | **64%** |

A straight module average lands near 64%, but that overstates real progress for two reasons that matter for an honest FYP checkpoint:

1. **Modules 5 and 6 are not small.** They are the part of the proposal that makes SALUS more than "a dashboard with a model" — the agent orchestration layer and the RAG assistant are both described as core deliverables, and each represents roughly as much remaining work as everything built so far combined (a LangGraph multi-agent pipeline and a document-grounded retrieval system, built from nothing).
2. **"Done" modules still have real work left before submission:** the sepsis model needs trained weights deployed (not just the training scripts), RiskBridge needs the live trigger loop connecting Modules 2 and 4, and the admin panel needs the Figma visual-parity pass. None of this is reflected in the module-count average above.

Weighting the two unstarted modules by their true share of the remaining proposal (rather than 1/10 each) and accounting for the deployment/evaluation work still owed on the "done" modules brings the overall estimate to **approximately 50%** — half of the system is built, tested, and demonstrably working end-to-end; the other half is the harder, more novel AI-agent and assistant layer the project is ultimately judged on, plus final model deployment and evaluation against the literature benchmarks cited in the proposal.

## 6. Immediate next steps

1. Visual QA of the Admin Panel against the Figma design (pending: browser tooling access).
2. Deploy trained sepsis-model weights; wire RiskBridge's live recheck trigger to Module 2's risk score.
3. Build Module 5 (LangGraph agent workflow) and Module 6 (RAG-based assistant) from the ground up.
4. Deepen Module 3 with trained OCR/CNN and image-classification models.
