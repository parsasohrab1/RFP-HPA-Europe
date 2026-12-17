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

## Run
```bash
pip install -r requirements.txt
python scripts/fetch_open_indicators.py
python scripts/generate_synthetic.py
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000.

## Guardrails
No autonomous diagnosis, no patient-specific treatment recommendations, no public identifiable health data, no AI-generated clinical facts without sources. Local institutions own priorities, governance, staffing and evaluation.

## HPA submission
English Idea Brief via https://hpa.grantplatform.com/ by 17 January 2027, 23:59 CET. Cover theme fit, local ownership, theory of change, innovation, cross-border value, measurement, sustainability, resources and risks. Full consortium and detailed budget are not required at Idea Phase.
Official call: https://hpa-international.org/challenge/
