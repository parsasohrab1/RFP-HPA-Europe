from pathlib import Path
import pandas as pd
out=Path(__file__).resolve().parents[1]/"data"/"synthetic";out.mkdir(parents=True,exist_ok=True)
rows=[("SYN-001","Country-A","Ophthalmology","English","routine","requested"),("SYN-002","Country-B","Emergency Medicine","French","routine","matched_pending_local_approval"),("SYN-003","Country-C","Maternal Health","Arabic","priority","requested"),("SYN-004","Country-A","Paediatrics","English","routine","completed"),("SYN-005","Country-B","Internal Medicine","French","routine","completed")]
pd.DataFrame(rows,columns=["case_id","country","specialty","language","urgency_band","status"]).assign(is_synthetic=True).to_csv(out/"case_requests.csv",index=False)
print("Created explicitly synthetic case workflow records.")
