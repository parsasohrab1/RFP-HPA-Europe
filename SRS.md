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
