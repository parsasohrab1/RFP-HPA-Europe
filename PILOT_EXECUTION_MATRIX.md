# CareBridge Commons — Pilot Execution and Evidence Matrix

**Purpose:** Convert the pilot-readiness checklist into accountable work packages.  
**Important:** Role labels below are proposed responsibilities, not named or confirmed partners. No hospital, country, funder, or consortium member is represented as committed.

## Work-package matrix

| ID | Work package | Accountable role | Required evidence / acceptance criterion | Gate |
|---|---|---|---|---|
| G01 | Confirm pilot institution and sponsor | Institutional executive sponsor | Written institutional expression of interest, named sponsor, clinical lead, technical owner, and DPO/privacy contact | Before pilot planning is treated as institution-backed |
| G02 | Define intended use and boundaries | Clinical lead + product owner | Signed scope: professional peer-learning only; no patient care, diagnosis, triage, or treatment decisions | Before user recruitment |
| G03 | GDPR role and lawful-basis assessment | Institution DPO / legal counsel | Written controller/processor analysis, lawful-basis decision, privacy notice, data-subject rights process, and required agreements | No real personal data before sign-off |
| G04 | DPIA screening | Institution DPO | Recorded screening decision; approved DPIA if required | No-go if required DPIA is incomplete |
| G05 | Data minimisation and retention | DPO + product owner | Approved field inventory, retention schedule, deletion workflow, backup/log retention rules | Before live accounts |
| G06 | Security configuration | Technical owner | Production secrets, HTTPS, secure token handling, rate limiting, MFA plan, least privilege, patched dependencies | Before remote access |
| G07 | Security verification | Independent security assessor | Vulnerability scan results, remediation evidence, penetration-test report, no unresolved critical/high findings | Before real operational data |
| G08 | Backup and recovery | Technical/hosting owner | Automated backup configuration, successful restore-test record, RPO/RTO agreed | Before pilot go-live |
| G09 | Operations and incident response | Service owner | Monitoring/alert routing, named incident owner, escalation contacts, support hours, rollback and outage procedure | Before pilot go-live |
| G10 | Workflow acceptance testing | Coordinator + mentor representatives + local clinicians | Signed synthetic-data UAT for requests, matching, opt-in, invitations, cancellations, timezone handling, sessions, and permissions | Before training |
| G11 | User training and conduct | Clinical lead + coordinator | Training materials and attendance; confidentiality, professional boundaries, safeguarding, escalation, no-PHI rule | Before accounts activated |
| G12 | Pilot measurement plan | Evaluation lead | Baseline, adoption/workflow indicators, definitions, denominators, reporting cadence, and stopping rules; no unsupported patient-outcome claims | Before pilot start |
| G13 | Final go/no-go | Executive sponsor + DPO + technical owner + clinical lead | All applicable evidence links reviewed and signed; no unresolved critical/high risk; operational fallback ready | Formal authorization required |

## Suggested sequence

### Phase A — Institution and governance
Complete G01–G05. Do not create real-user workflows until the institution confirms ownership, lawful basis, data roles, and the minimum necessary data fields.

### Phase B — Technical hardening
Complete G06–G09 in a non-production environment first. Run security and restore tests against the actual deployment configuration, not only local development.

### Phase C — Controlled user acceptance
Complete G10–G12 with synthetic data only. Test each role using separate accounts and verify both permitted access and denied access. Document defects and retest after fixes.

### Phase D — Authorization and limited pilot
Complete G13. Start with a small, institution-approved cohort, synthetic or non-sensitive operational data as approved, defined support coverage, and a scheduled review. Pause immediately if patient-identifiable information is submitted or a security/privacy incident occurs; follow the institution's incident procedure.

## Current implementation evidence

Repository implementation currently includes:
- Role-authenticated mentor profiles and explicit opt-in/availability.
- Persisted mentorship requests, invitations, and sessions.
- Role-scoped access and audit events.
- Aggregate activity metrics that exclude names, emails, meeting links, agendas, and patient-level data.
- Automated CI tests for the MVP workflows.

The repository does **not** yet contain evidence that the governance, DPIA, penetration test, production backup restore, retention implementation, hospital identity integration, automatic notifications, or institutional sign-offs above have been completed.

## Pilot decision record template

Record the following in the institution's controlled project space (not in public GitHub if it contains personal or security-sensitive information):

- Institution and pilot identifier:
- Approval date and review date:
- Executive sponsor:
- Clinical lead:
- DPO/privacy approver:
- Technical/service owner:
- Approved intended use and user groups:
- Approved data fields and retention:
- Security assessment reference:
- Backup restore evidence reference:
- UAT evidence reference:
- Open risks and mitigations:
- Go / no-go decision:
- Signatories:

Do not put personal contact details, credentials, patient data, security secrets, or confidential institutional documents in this public repository.
