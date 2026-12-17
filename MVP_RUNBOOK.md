# CareBridge Commons MVP Runbook

## Run locally
```bash
pip install -r requirements.txt
python scripts/generate_synthetic.py
python scripts/fetch_open_indicators.py
python scripts/fetch_who_indicators.py
uvicorn app.main:app --reload
``
Open http://127.0.0.1:8000 for the public overview and role-aware workspace; use /docs for the API contract. Key routes: `/api/mentorship-requests` (GET/POST), `/api/mentorship-requests/{id}` (PATCH status), `/api/mentors/me` (GET/PUT), `/api/mentors/eligible` (GET), and `/api/match` (POST).

## Portal workflows
- An administrator provisions accounts through the authenticated administration workflow/API.
- Diaspora mentors sign in and maintain their own profile, languages, specialty, availability and explicit discoverability consent.
- Coordinators and local clinicians can inspect only opted-in, available mentors and request peer-learning suggestions.
- Coordinators and local clinicians can create persistent mentorship requests, list their own requests and update their status (`open`, `under_review`, `closed`); administrators can review all requests.
- Request forms are for institutional capacity-building needs only. Never enter patient names, identifiers, images, records or other patient-identifiable details.
- Matching suggestions are non-clinical and require local approval. They do not assign care, triage patients or recommend treatment.
- Sign-out clears the access token from the current browser page. The prototype keeps the token in tab memory rather than persistent browser storage.

## PostgreSQL and initial administrator
1. Copy `.env.example` to `.env`.
2. Generate unique secrets (for example, `openssl rand -hex 32`) for `POSTGRES_PASSWORD` and `JWT_SECRET`.
3. Start with `ALLOW_BOOTSTRAP_ADMIN=true` only for first-time administrator creation.
4. Create the first administrator using `POST /api/auth/bootstrap`.
5. Immediately set `ALLOW_BOOTSTRAP_ADMIN=false` and recreate the API container.
6. Keep database and API ports bound to localhost; configure TLS termination before any remote pilot.

## HPA Idea Brief PDF
```bash
python scripts/build_idea_brief_pdf.py
``
Output: `artifacts/HPA_CareBridge_Idea_Brief_Draft.pdf`.

## Governance boundary
The app is a peer-learning demonstration, not a clinical decision system. Synthetic cases are not real patients. No clinical case data should be uploaded until local institutional ownership, ethics approval, data-sharing agreements, security assessment and lawful cross-border transfer arrangements are in place. No partner is represented as confirmed until written confirmation is received.

## Submission checklist
- Validate the need and theory of change with LMIC-led institutions.
- Confirm eligible institutional lead and partner organisations.
- Replace candidate countries/institutions only after written consent.
- Co-define baseline, outcome indicators and sustainability plan.
- Review budget categories and grant eligibility.
- Export and proofread the PDF before submission.
