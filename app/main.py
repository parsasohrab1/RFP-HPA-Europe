from pathlib import Path
import pandas as pd
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/"data"
app=FastAPI(title="CareBridge Commons",version="0.1.0",description="Non-clinical cross-border peer-learning prototype.")
app.mount("/static",StaticFiles(directory=str(ROOT/"static")),name="static")
@app.get("/",response_class=HTMLResponse)
def home():return (ROOT/"static"/"index.html").read_text(encoding="utf-8")
@app.get("/api/health")
def health():return {"status":"ok","purpose":"peer-learning prototype","clinical_decisions":False}
@app.get("/api/overview")
def overview():
 p=DATA/"synthetic"/"case_requests.csv"
 if not p.exists():return {"synthetic_cases":0,"message":"Run scripts/generate_synthetic.py"}
 d=pd.read_csv(p);return {"synthetic_cases":len(d),"countries":sorted(d.country.unique().tolist()),"specialties":sorted(d.specialty.unique().tolist()),"synthetic_only":True}
@app.get("/api/open-indicators")
def indicators():
 p=DATA/"open"/"world_bank_health_indicators.csv"
 if not p.exists():return {"records":0,"message":"Run scripts/fetch_open_indicators.py"}
 d=pd.read_csv(p);return {"records":len(d),"columns":d.columns.tolist(),"source":"World Bank API","patient_data":False}
