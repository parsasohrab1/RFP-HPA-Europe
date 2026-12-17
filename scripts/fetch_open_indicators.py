from pathlib import Path
import requests,pandas as pd
# Public aggregate country-level indicators only; no individual health records.
INDICATORS=["SP.DYN.LE00.IN","SH.XPD.CHEX.GD.ZS","SH.MED.PHYS.ZS"];rows=[]
for code in INDICATORS:
 url=f"https://api.worldbank.org/v2/country/all/indicator/{code}?format=json&per_page=20000"
 r=requests.get(url,timeout=45);r.raise_for_status();payload=r.json()
 if len(payload)>1 and payload[1]:
  for x in payload[1]:
   rows.append({"country":x.get("country",{}).get("value"),"countryiso3":x.get("countryiso3code"),"indicator":code,"year":x.get("date"),"value":x.get("value"),"source_url":url})
out=Path(__file__).resolve().parents[1]/"data"/"open";out.mkdir(parents=True,exist_ok=True)
pd.DataFrame(rows).to_csv(out/"world_bank_health_indicators.csv",index=False);print(f"Downloaded {len(rows)} aggregate World Bank observations.")
