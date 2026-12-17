# Software Requirements Specification — CareBridge Commons

## Scope
Low-bandwidth web application for institution-approved peer learning and referral coordination. Initial prototype uses synthetic cases and open country-level indicators only.

## Roles
Local institution administrator; local clinician/case presenter; diaspora mentor; education coordinator; M&E officer; technical administrator.

## Functional requirements
FR-01 Institution workspaces with country/legal-type metadata.
FR-02 Opt-in professional directory with specialty, language and availability.
FR-03 Create case-conference requests using de-identified templates.
FR-04 Match requests by specialty/language/availability; local team approves.
FR-05 Schedule sessions and record attendance/learning objectives.
FR-06 Source-linked knowledge summaries; no uncited clinical output.
FR-07 Track training, referral feedback and aggregate indicators.
FR-08 Export aggregate monitoring reports.
FR-09 Record audit events and consent status.
FR-10 Separate synthetic records from future approved real data.

## Non-functional requirements
Privacy-by-design; no identifiable patient details in prototype. Mobile-responsive and low-bandwidth. RBAC before multi-institution pilot. Encryption in production. Local institutions control retention/access. Clinician review for clinical summaries. Auditability and source attribution.

## Data model
Institution(id,name,country,legal_type,LMIC_flag,verified_status); Professional(id,institution_id,specialty,languages,role,opt_in,availability); CaseRequest(id,institution_id,specialty,urgency_band,deidentified_summary,consent_status,status); Match(id,case_id,mentor_id,approved_by_local_team,timestamp); Session(id,case_id,date,participants_count,learning_objectives,outcome); Referral(id,origin,destination,specialty,status,feedback_date); Indicator(id,institution_id,period,code,numerator,denominator,source); AuditEvent(id,actor,action,timestamp,object_id).

## AI boundaries
AI may assist translation, summarisation and retrieval from approved references. Clinical statements must be source-traceable and clinician-reviewed. No diagnosis, prescription, triage or autonomous referral. Display uncertainty and missing evidence.

## Acceptance
Synthetic workflow records can be viewed; local approval is required before match finalisation; aggregate indicators show denominator/source; no patient identifiers required; audit trail written; UI supports mobile/slow connections.


## 7. Mentor profile and matching API (implemented prototype)

The MVP persists mentor profiles in the configured SQLAlchemy database. The profile is owned by the authenticated account and is never editable by another mentor.

| Endpoint | Method | Required role | Purpose |
|---|---|---|---|
| `/api/mentors/me` | PUT | `diaspora_mentor`, `admin` | Create or update own profile, explicit opt-in and availability |
| `/api/mentors/me` | GET | `diaspora_mentor`, `admin` | Read own profile |
| `/api/mentors/eligible` | GET | Authenticated user | List only opted-in mentors currently marked available |
| `/api/match` | POST | `coordinator`, `local_clinician`, `admin` | Produce transparent peer-learning suggestions |

### Consent and governance rules

- A new profile defaults to `opt_in=false` and `availability=unavailable`; it is not discoverable until the mentor explicitly opts in and marks availability as `available`.
- Mentors can pause or withdraw discoverability by changing either field through their own profile endpoint.
- Match suggestions are not clinical triage, referrals, diagnosis, treatment recommendations, or care assignments.
- Every match request is audit-logged. Local approval remains mandatory before any human-to-human introduction or activity.
- The eligible-mentor endpoint requires authentication and exposes only display name, specialty, languages, and professional region; it does not expose account email or private biography.
- Production deployment still requires privacy impact assessment, controller/processor agreements, retention policy, access review, and jurisdiction-specific legal review before any real personal or patient data is processed.

## 8. Mentorship request and invitation workflow (implemented prototype)

| Endpoint | Method | Required role | Purpose |
|---|---|---|---|
| `/api/mentorship-requests` | POST | `coordinator`, `local_clinician`, `admin` | Create a non-patient-identifiable peer-learning request |
| `/api/mentorship-requests` | GET | Same | List own requests; administrators can review all |
| `/api/mentorship-requests/{request_id}` | PATCH | Same | Move request to `open`, `under_review` or `closed` |
| `/api/mentorship-requests/{request_id}/invitations` | POST | Same | Invite a specific eligible mentor |
| `/api/mentor-invitations` | GET | Request roles, admin, diaspora mentor | List invitations within the caller's scope |
| `/api/mentor-invitations/{invitation_id}` | PATCH | Same | Mentor accepts/declines; requester/admin cancels |

### State and access rules

- A request owner can view and update only requests they created; administrators can review all requests.
- A closed request is terminal and cannot be reopened; a new request must be created.
- Invitations can be sent only to a mentor profile that is explicitly opted in and currently available.
- Duplicate pending invitations for the same request and mentor are rejected.
- Only the invited mentor can accept or decline. The requester can cancel a pending invitation; administrators have oversight.
- Invitation states are `pending`, `accepted`, `declined` and `cancelled`. A non-pending invitation cannot be changed.
- Invitation acceptance is a peer-learning commitment only. It does not create a clinical assignment, referral, employment relationship or permission to access patient records.
- Request goals and descriptions must not contain patient-identifiable information. The prototype UI warns users, but production-grade automated detection and data-loss prevention remain outstanding.


## 9. Mentorship session scheduling (implemented prototype)

| Endpoint | Method | Required role | Purpose |
|---|---|---|---|
| `/api/mentor-invitations/{invitation_id}/sessions` | POST | Request owner or admin | Schedule a session only after mentor acceptance |
| `/api/mentorship-sessions` | GET | Request owner, invited mentor, admin | List sessions within participant scope |
| `/api/mentorship-sessions/{session_id}` | PATCH | Request owner, invited mentor, admin | Mark a planned session completed or cancelled |

### Scheduling and access rules

- A session can be created only for an accepted invitation and an active (not closed) mentorship request.
- One session is allowed per accepted invitation in this MVP; rescheduling and multiple-session series require a later workflow.
- Date/time must include an explicit timezone offset. Duration is limited to 15–240 minutes.
- Optional meeting links must use HTTPS. The application does not create meeting rooms or send calendar/email notifications.
- Only the requesting institution account and invited mentor can view/update the session; administrators have oversight.
- Session states are `planned`, `completed` and `cancelled`; completed/cancelled states are terminal.
- Session agendas must contain peer-learning objectives only and must not contain patient-identifiable information.


## 10. Aggregate workflow monitoring (implemented prototype)

| Endpoint | Method | Required role | Purpose |
|---|---|---|---|
| `/api/metrics/summary` | GET | `coordinator`, `local_clinician`, `admin` | Aggregate request, invitation and session counts |

- Non-admin users receive counts only for their own workspace records; administrators receive platform-wide counts.
- The response contains workflow totals and status counts only; it does not expose names, email addresses, agendas, meeting links or patient information.
- The endpoint does not measure clinical outcomes, patient outcomes, service quality or causal impact. Those require separately governed data, approved definitions and evaluation protocols.
- The coordinator workspace displays total/open requests, total/accepted invitations and total/completed sessions. The panel is role-gated to the same roles as the API, supports manual refresh, and labels the figures as workflow activity rather than clinical outcomes.
