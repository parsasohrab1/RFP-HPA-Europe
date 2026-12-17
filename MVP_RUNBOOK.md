# CareBridge Commons MVP Runbook

## Run locally
pip install -r requirements.txt
python scripts/generate_synthetic.py
python scripts/fetch_open_indicators.py
python scripts/fetch_who_indicators.py
uvicorn app.main:app --reload
Open http://127.0.0.1:8000 and /docs.

## PostgreSQL
docker compose up --build. Replace the sample database password and JWT secret before use. Bootstrap the first admin with ALLOW_BOOTSTRAP_ADMIN=true, then disable bootstrap. Role options are admin, local_clinician, diaspora_mentor, coordinator and viewer.

## HPA Idea Brief PDF
python scripts/build_idea_brief_pdf.py
Output: artifacts/HPA_CareBridge_Idea_Brief_Draft.pdf

## Governance boundary
The app is a peer-learning demonstration, not a clinical decision system. Synthetic cases are not real patients. No clinical case data should be uploaded until local institutional ownership, ethics approval, data-sharing agreements, security assessment and lawful cross-border transfer arrangements are in place. No partner is represented as confirmed until written confirmation is received.

## Submission checklist
- Validate the need and theory of change with LMIC-led institutions.
- Confirm eligible institutional lead and partner organisations.
- Replace candidate countries/institutions only after written consent.
- Co-define baseline, outcome indicators and sustainability plan.
- Review budget categories and grant eligibility.
- Export and proofread the PDF before submission.
