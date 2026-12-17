# CareBridge Commons — Pilot Readiness and Deployment Checklist

**Status:** Pre-pilot planning checklist. Passing the current automated tests does not establish GDPR compliance, clinical safety, or production readiness.

## 1. Pilot scope and governance

- [ ] Name the pilot hospital(s), accountable executive sponsor, clinical lead, technical owner, and data-protection contact.
- [ ] Define the pilot population, participating roles, referral boundaries, service hours, escalation route, and success criteria.
- [ ] Confirm the platform is for professional peer-learning/mentorship only, not diagnosis, triage, treatment advice, or patient management.
- [ ] Obtain written institutional approval and determine whether ethics review is required.
- [ ] Complete a documented GDPR role assessment (controller, joint controller, processor) and execute required agreements.
- [ ] Complete a DPIA screening and a full DPIA if required by the institution/DPO.
- [ ] Approve privacy notice, lawful basis, purpose limitation, data-subject rights process, and international-transfer assessment where applicable.

## 2. Data minimisation and privacy controls

- [ ] Keep patient-identifiable information out of requests, profiles, invitations, session agendas, and meeting links.
- [ ] Define allowed fields and display a clear no-PHI instruction at every free-text entry point.
- [ ] Decide whether free text is necessary; consider structured categories and short character limits.
- [ ] Add server-side validation and operational procedures for accidental PHI submission; define reporting, containment, deletion, and breach escalation.
- [ ] Set retention and deletion schedules for accounts, requests, invitations, sessions, audit records, backups, and logs.
- [ ] Verify logs never contain passwords, tokens, meeting URLs, sensitive free text, or patient identifiers.
- [ ] Confirm data residency, hosting provider terms, encryption in transit/at rest, key management, and backup access.

## 3. Identity, access, and security

- [ ] Configure production secrets through a managed secret store; never use sample values.
- [ ] Enforce HTTPS, secure cookies/token storage, rate limits, login abuse protection, and account recovery controls.
- [ ] Review RBAC against real pilot roles and test horizontal/vertical privilege escalation.
- [ ] Require MFA for administrators and coordinators where feasible.
- [ ] Define account invitation, verification, deactivation, role-change, and offboarding processes.
- [ ] Conduct dependency, container, configuration, and vulnerability scans; remediate critical/high findings.
- [ ] Perform an independent penetration test before handling real operational data.
- [ ] Test audit-log integrity, access restrictions, retention, and export procedures.

## 4. Operational readiness

- [ ] Use a managed production database with encrypted storage, least-privilege credentials, and network restrictions.
- [ ] Configure automated backups and complete a documented restore test.
- [ ] Define monitoring, alerting, incident ownership, on-call coverage, and support response targets.
- [ ] Establish maintenance windows, patching cadence, change approval, rollback, and release versioning.
- [ ] Load-test expected concurrent users and verify database migration/rollback procedures.
- [ ] Document service availability expectations and manual fallback if the platform is unavailable.
- [ ] Decide whether notifications are required. Current MVP uses manual refresh and has no automatic email, calendar, or push notifications.
- [ ] If notifications are added, obtain consent/preferences and prevent sensitive information in notification content.

## 5. Clinical and user workflow validation

- [ ] Have representative mentors, coordinators, and local clinicians test role-specific workflows using synthetic data.
- [ ] Validate matching relevance, opt-in/availability enforcement, invitation acceptance/decline, cancellation, and session scheduling.
- [ ] Verify all session times are timezone-aware and meeting links are HTTPS-only.
- [ ] Confirm users understand that matching is administrative and does not imply clinical endorsement or credential verification.
- [ ] Train users on confidentiality, professional boundaries, safeguarding, escalation, and prohibited patient-data entry.
- [ ] Collect usability feedback without collecting patient data.
- [ ] Define pilot success metrics around workflow adoption and completion; do not claim improved patient outcomes without a separate study.

## 6. Go/no-go gates

A pilot with real users should not begin until all applicable governance, security, privacy, operational, and training items are signed off by the institution. Any unresolved critical/high security issue, unclear lawful basis, missing data-processing agreement, or untested backup restore is a no-go.

## 7. Current MVP boundary

Implemented in the repository: authenticated role-based workflows, mentor opt-in/availability, persisted requests/invitations/sessions, audit events, aggregate activity metrics, and CI tests. Aggregate metrics exclude personal and patient-level data.

Not yet established: GDPR compliance, DPIA completion, legal review, production security assessment, independent penetration test, retention/deletion policy implementation, automatic notifications, hospital identity integration, production monitoring/backup restore evidence, or clinical outcome effectiveness. The current product should be described as a controlled pilot candidate after institutional approvals, not as production-ready.
