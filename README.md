# CareBridge Commons — HPA Global Innovation Challenge 2027

**Primary theme:** Diaspora Power. **Supporting theme:** The Future Doctor.  
**Purpose:** A non-commercial, locally owned, cross-border clinical knowledge partnership mobilising medical diaspora expertise for health-system capacity in LMICs.

This repository contains an idea-stage prototype foundation, BRS/SRS, synthetic workflow data and open-data connectors. It is not deployed and no hospital/country partner is claimed as confirmed.

## Concept

CareBridge Commons connects locally led hospitals with diaspora clinicians and peer institutions for structured case conferences, mentoring, continuing education and referral coordination. AI supports translation, case summarisation and evidence retrieval; clinical responsibility remains with local professionals.

## HPA alignment

The Idea Phase is open to individuals/teams without a formed consortium. At Project Development, institutions from at least three countries are required. Contractual/lead institutions must meet public/non-profit eligibility. Private companies may provide technical support but cannot receive HPA funding. Implemented projects must deliver measurable and sustained benefit to LMIC health systems.

## Open data

- WHO Global Health Observatory API: https://www.who.int/data/gho/info/gho-odata-api
- World Bank Indicators API: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation
- Synthetic case/referral records are labelled and contain no real patients.

## Local development

```bash
pip install -r requirements.txt
python scripts/fetch_open_indicators.py
python scripts/generate_synthetic.py
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000.

## Docker deployment (development / pilot preparation)

1. Copy `.env.example` to `.env`.
2. Generate unique secrets, for example `openssl rand -hex 32`, and place them in `.env` as `POSTGRES_PASSWORD` and `JWT_SECRET`.
3. Start with `ALLOW_BOOTSTRAP_ADMIN=true` only when creating the first administrator.
4. Run `docker compose up --build -d`.
5. Create the first admin using `POST /api/auth/bootstrap` with an email, a password of at least 12 characters, and role `admin`.
6. Immediately set `ALLOW_BOOTSTRAP_ADMIN=false` in `.env` and restart the API: `docker compose up -d --force-recreate api`.

The database and API ports bind to localhost by default. Put a TLS-terminating reverse proxy in front before any remote deployment. Do not commit `.env` or real patient information. The bootstrap endpoint must remain disabled after the first administrator is created.

## Mentor invitation workflow (MVP)

- A coordinator or local clinician creates a mentorship request.
- The requester can invite only a mentor who has explicitly opted in and is currently marked available.
- Mentors can view invitations addressed to their own profile and accept or decline them.
- Request owners can cancel pending invitations; administrators can review all invitations.
- Duplicate pending invitations are blocked. Closed requests cannot receive new invitations.
- Invitation acceptance is a peer-learning commitment only; it does not assign patients, grant clinical privileges or authorize cross-border care.

API endpoints:
- `POST /api/mentorship-requests/{request_id}/invitations`
- `GET /api/mentor-invitations`
- `PATCH /api/mentor-invitations/{invitation_id}`

## Mentorship session workflow (MVP)

- After a mentor accepts an invitation, the requesting coordinator/local clinician can schedule one peer-learning session for it.
- Date/time must include an explicit timezone offset; duration is 15–240 minutes. Optional meeting links must use HTTPS.
- Both the requesting account and invited mentor can view the session and mark it completed; either participant can cancel it. Administrators have oversight.
- Sessions are manually refreshed in the portal. The prototype does not send calendar invitations, email/push notifications, or create video meeting rooms.
- Session agendas are for capacity-building only and must not contain patient-identifiable information.

API endpoints:
- `POST /api/mentor-invitations/{invitation_id}/sessions`
- `GET /api/mentorship-sessions`
- `PATCH /api/mentorship-sessions/{session_id}`

## Guardrails

No autonomous diagnosis, no patient-specific treatment recommendations, no public identifiable health data, no AI-generated clinical facts without sources. Local institutions own priorities, governance, staffing and evaluation. Mentor ranking is transparent and requires explicit mentor opt-in and local approval; it is not clinical triage.

## HPA submission

English Idea Brief via https://hpa.grantplatform.com/ by 17 January 2027, 23:59 CET. Cover theme fit, local ownership, theory of change, innovation, cross-border value, measurement, sustainability, resources and risks. Full consortium and detailed budget are not required at Idea Phase.

Official call: https://hpa-international.org/challenge/


## Pilot governance and readiness

- [Pilot readiness checklist](PILOT_READINESS_CHECKLIST.md)
- [Pilot execution and evidence matrix](PILOT_EXECUTION_MATRIX.md)

These are planning artifacts. They do not constitute GDPR approval, DPIA completion, security certification, partner confirmation, or authorization to deploy with real operational or patient data.

- [Synthetic UAT protocol](PILOT_UAT_PROTOCOL.md) — role-based acceptance scenarios and evidence requirements for a controlled non-production pilot.
