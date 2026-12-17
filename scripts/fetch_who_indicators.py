from pathlib import Path
import os,requests,pandas as pd,json,datetime
base=os.getenv('WHO_GHO_BASE_URL','https://ghoapi.azureedge.net/api').rstrip('/');codes=os.getenv('WHO_INDICATORS','WHOSIS_000001').split(',');rows=[];errors=[]
for code in codes:
 try:
  u=f'{base}/{code.strip()}';r=requests.get(u,params={'$format':'json','$top':100000},timeout=60);r.raise_for_status()
  for x in r.json().get('value',[]):rows.append({'indicator_code':code.strip(),'country':x.get('SpatialDim'),'year':x.get('TimeDim'),'value':x.get('NumericValue'),'source_url':r.url,'retrieved_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
 except Exception as e:errors.append({'indicator':code,'error':str(e)})
out=Path(__file__).resolve().parents[1]/'data/open';out.mkdir(parents=True,exist_ok=True)
if rows:pd.DataFrame(rows).to_csv(out/'who_health_indicators.csv',index=False)
(out/'who_fetch_status.json').write_text(json.dumps({'base_url':base,'rows':len(rows),'errors':errors},indent=2));print('WHO rows',len(rows),'errors',len(errors))