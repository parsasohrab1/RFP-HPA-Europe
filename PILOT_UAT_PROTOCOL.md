# CareBridge Commons — Synthetic User Acceptance Test (UAT) Protocol

**Status:** Ready for controlled execution in a non-production environment. This is a test protocol, not evidence that a hospital has completed or signed UAT.

## 1. Test controls

- Use only synthetic accounts and fictional institutions. Do not enter patient data, real clinician contact details, real meeting links, or confidential institutional information.
- Create separate accounts for coordinator, diaspora mentor, local clinician (if enabled in the target deployment), and read-only viewer.
- Record build commit SHA, environment, tester role, test date, result, defect ID, and evidence reference in the institution's controlled test record.
- Capture both successful actions and denied actions. A screen showing a successful workflow alone is insufficient to establish access control.
- Reset synthetic test records between test cycles where practical.

## 2. Acceptance scenarios

| ID | Area | Scenario / test action | Expected result | Evidence to retain |
|---|---|---|---|---|
| UAT-01 | Authentication | Open protected endpoints without a token | Request is rejected; no protected data is returned | HTTP status and redacted response |
| UAT-02 | Mentor consent | Save mentor profile with opt-in disabled | Profile is saved but not discoverable | Profile response and eligible-list result |
| UAT-03 | Mentor consent | Enable opt-in and set availability to available | Profile becomes eligible for discovery | Profile response and eligible-list result |
| UAT-04 | Availability | Set mentor availability to paused/unavailable | Mentor is excluded from discovery and matching | Before/after eligible-list evidence |
| UAT-05 | Data minimisation | Retrieve eligible mentor list | No owner email or unnecessary account identifiers are exposed | Redacted response schema |
| UAT-06 | Matching | Match a synthetic request on specialty and language | Eligible candidates are ranked deterministically with reasons | Request and redacted result |
| UAT-07 | Matching boundary | Attempt matching as read-only viewer | Request is denied | HTTP status and audit event |
| UAT-08 | Human oversight | Review a match result | Result clearly requires local approval and is not clinical triage | UI/API evidence |
| UAT-09 | Request ownership | Coordinator creates a mentorship request | Request is persisted and visible to its owner | Created request ID and owner view |
| UAT-10 | Request isolation | Different coordinator/viewer attempts to read or alter an unauthorized request | Access is denied or scoped according to role policy | Positive and negative access evidence |
| UAT-11 | Request lifecycle | Move request open → under_review → closed | Only supported transitions succeed; closed is terminal | State-transition record |
| UAT-12 | Invitations | Coordinator invites an eligible, opted-in mentor | Invitation is persisted and visible to intended mentor | Invitation record |
| UAT-13 | Duplicate protection | Submit a second pending invitation for same request/mentor | Duplicate is rejected | Conflict response |
| UAT-14 | Invitation consent | Mentor accepts or declines own invitation | State changes; another role cannot accept on mentor's behalf | Mentor action and denied-action evidence |
| UAT-15 | Invitation eligibility | Attempt acceptance after mentor opts out, becomes unavailable, or request closes | Acceptance is rejected | State and rejection evidence |
| UAT-16 | Session creation | Create a session after accepted invitation and active request | Session is persisted with explicit timezone and valid duration | Session record with synthetic values |
| UAT-17 | Session validation | Submit naive timestamp, invalid duration, or non-HTTPS meeting URL | Invalid input is rejected | Validation responses |
| UAT-18 | Session lifecycle | Participant completes or cancels a session | Allowed transition succeeds; terminal state cannot be reversed | Before/after state evidence |
| UAT-19 | Metrics privacy | Open aggregate metrics as each authorized role | Only role/workspace-scoped aggregate counts appear; no names, emails, agendas, or meeting links | Redacted metrics response |
| UAT-20 | Auditability | Perform create/update/accept/decline/cancel actions | Required audit events are recorded without secrets or sensitive free text | Redacted audit evidence |
| UAT-21 | Timezones | Schedule sessions across at least two timezones and review displayed times | Stored/displayed time remains unambiguous and consistent | UTC timestamp and UI display comparison |
| UAT-22 | Operational fallback | Simulate application/database unavailability in a test environment | Documented manual fallback and incident escalation can be followed | Incident exercise record |

## 3. Exit criteria

UAT may be marked **accepted with no open critical/high defects** only when:

1. All applicable scenarios have a recorded pass/fail result and tester.
2. All role-denial tests pass; no cross-user or cross-workspace data exposure is observed.
3. Mentor opt-in and availability are enforced at discovery, invitation, and acceptance.
4. Request, invitation, and session lifecycle constraints behave as specified.
5. No patient-identifiable data is used or exposed during testing.
6. All critical/high defects are fixed and the affected scenarios are rerun.
7. Clinical, privacy, security, and institutional owners sign the UAT record.

A failed or unexecuted scenario is not a pass. A green automated CI run does not replace human UAT, penetration testing, GDPR review, or production backup/restore verification.

## 4. Defect record template

For each defect, record: scenario ID, build SHA, tester role, preconditions, reproduction steps, expected result, actual result, severity, evidence reference (redacted), owner, fix commit, retest result, and closure date.

## 5. UAT sign-off record

Keep the signed record in the institution's controlled document system, not in this public repository.

- Pilot / institution:
- Environment and build SHA:
- UAT execution dates:
- Coordinator representative:
- Mentor representative:
- Local clinician representative:
- Technical owner:
- Privacy / DPO reviewer:
- Open defects by severity:
- Overall decision: Pass / Conditional pass / Fail
- Conditions and expiry date (if conditional):
- Signatories and approval date:
