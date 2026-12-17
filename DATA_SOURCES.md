# Data sources and provenance

## Real open data
- World Bank Indicators API: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation
- WHO Global Health Observatory OData API: https://www.who.int/data/gho/info/gho-odata-api

Run `python scripts/fetch_open_indicators.py` to retrieve aggregate country-level health-system indicators. These are contextual population-level data, not patient records and not evidence of an individual country's clinical capacity.

## Synthetic workflow records
`scripts/generate_synthetic.py` creates five clearly labelled demonstration case requests. No real people, clinicians, hospitals or country partnerships are represented. Country-A/B/C are placeholders.

## Future clinical data
The prototype deliberately does not fetch or store patient-level data. A real case conference requires local institutional approval, documented legal basis, consent/waiver, data-sharing agreement, de-identification, cross-border transfer review and local data-controller approval.
