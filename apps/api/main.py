from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import csv, io, os, jwt
from fastapi import Depends, FastAPI, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from passlib.context import CryptContext
from sqlalchemy import func
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from . import models
from tally_ingest.xml_parser import ingest

pwd=CryptContext(schemes=["bcrypt"], deprecated="auto"); auth=HTTPBearer(); SECRET=os.getenv("JWT_SECRET","development-secret-not-for-production-32b")
def boot():
    Base.metadata.create_all(engine)
    with Session(engine) as db:
      if not db.query(models.User).count():
       db.add_all([models.User(username="accountant",password_hash=pwd.hash("demo-password"),role="ACCOUNTANT"),models.User(username="engineer",password_hash=pwd.hash("demo-password"),role="SITE_ENGINEER"),models.Segment(id="SEG-A",name="North Trunk",budget=Decimal("1000000.00")),models.Segment(id="SEG-B",name="River Crossing",budget=Decimal("750000.00"))]); db.commit()
def seed_demo(db):
 created = False
 segments=[("SEG-A","North Trunk","1000000.00"),("SEG-B","River Crossing","750000.00"),("SEG-C","Industrial Link","900000.00"),("SEG-D","West Feeder","640000.00"),("SEG-E","Reservoir Line","820000.00")]
 for sid,name,budget in segments:
  if not db.get(models.Segment,sid): db.add(models.Segment(id=sid,name=name,budget=Decimal(budget)))
 db.flush(); run=models.IngestionRun(file_name="PipeLedger demo Tally export.xml",file_sha256="demo".ljust(64,"0"),rows_parsed=12,rows_inserted=12);db.add(run);db.flush()
 records=[("SEG-A","Suryadev Steel","248000",date(2026,7,4)),("SEG-A","Vardhman Pipes","311000",date(2026,7,12)),("SEG-A","Roadworks Ltd","207000",date(2026,8,2)),("SEG-B","River Civil Co","396000",date(2026,7,18)),("SEG-B","Anchor Engineering","154000",date(2026,8,12)),("SEG-C","Metro Fittings","628000",date(2026,7,29)),("SEG-C","Freightline","179000",date(2026,8,19)),("SEG-D","Pioneer Concrete","534000",date(2026,7,15)),("SEG-D","SiteWorks","92000",date(2026,8,21)),("SEG-E","Aqua Pumps","703000",date(2026,7,22)),("SEG-E","Tangent Welding","178000",date(2026,8,25)),("SEG-A","Acme Pipes","125000",date(2026,9,1))]
 for i,(segment,vendor,amount,when) in enumerate(records,1):
  if db.query(models.Voucher).filter_by(tally_guid=f"DEMO-TALLY-{i:03}").first(): continue
  v=models.Voucher(tally_guid=f"DEMO-TALLY-{i:03}",voucher_num=f"PV-26-{i:03}",voucher_type="Purchase",entry_date=when,party_ledger=vendor,run_id=run.id);v.lines=[models.VoucherLine(ledger_name="Pipeline Materials",segment_id=segment,debit=Decimal(amount),credit=0),models.VoucherLine(ledger_name=vendor,debit=0,credit=Decimal(amount))];db.add(v)
  created = True
 payments=[("Suryadev Steel","80000",date(2026,8,20)),("River Civil Co","150000",date(2026,8,28)),("Pioneer Concrete","250000",date(2026,9,2)),("Aqua Pumps","300000",date(2026,9,10))]
 for i,(vendor,amount,when) in enumerate(payments,1):
  if db.query(models.Voucher).filter_by(tally_guid=f"DEMO-PAY-{i:03}").first(): continue
  v=models.Voucher(tally_guid=f"DEMO-PAY-{i:03}",voucher_num=f"PY-26-{i:03}",voucher_type="Payment",entry_date=when,party_ledger=vendor,run_id=run.id);v.lines=[models.VoucherLine(ledger_name=vendor,debit=Decimal(amount),credit=0),models.VoucherLine(ledger_name="Bank",debit=0,credit=Decimal(amount))];db.add(v); created = True
 db.commit();return created
@asynccontextmanager
async def lifespan(app): boot(); yield
app=FastAPI(title="PipeLedger",version="0.1.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://localhost:3000"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
def user(c: HTTPAuthorizationCredentials=Depends(auth),db:Session=Depends(get_db)):
 try: name=jwt.decode(c.credentials,SECRET,algorithms=["HS256"])["sub"]
 except jwt.PyJWTError: raise HTTPException(401,"Invalid token")
 result=db.query(models.User).filter_by(username=name).first()
 if not result: raise HTTPException(401,"Unknown user")
 return result
def accountant(u=Depends(user)):
 if u.role!="ACCOUNTANT": raise HTTPException(403,"Accountant role required")
 return u
@app.post("/api/auth/login")
def login(data:dict,db:Session=Depends(get_db)):
 u=db.query(models.User).filter_by(username=data.get("username")).first()
 if not u or not pwd.verify(data.get("password",""),u.password_hash): raise HTTPException(401,"Invalid credentials")
 return {"access_token":jwt.encode({"sub":u.username,"exp":datetime.now(timezone.utc)+timedelta(hours=8)},SECRET,algorithm="HS256"),"token_type":"bearer","role":u.role}
@app.get("/api/kpis")
def kpis(_:models.User=Depends(user),db:Session=Depends(get_db)):
 budget=db.query(func.coalesce(func.sum(models.Segment.budget),0)).scalar(); actual=db.query(func.coalesce(func.sum(models.VoucherLine.debit),0)).filter(models.VoucherLine.segment_id.is_not(None)).scalar()
 return {"total_budget":f"{budget:.2f}","actual_spend":f"{actual:.2f}","variance":f"{actual-budget:.2f}","pending_invoices":"0.00"}
@app.get("/api/cost-overruns")
def overruns(_:models.User=Depends(user),db:Session=Depends(get_db)):
 rows=db.query(models.Segment,func.coalesce(func.sum(models.VoucherLine.debit),0)).outerjoin(models.VoucherLine,models.VoucherLine.segment_id==models.Segment.id).group_by(models.Segment.id).all(); out=[]
 for s,a in rows:
  v=a-s.budget; pct=(v/s.budget*100) if s.budget else Decimal(0); out.append({"segment_id":s.id,"segment_name":s.name,"budget":f"{s.budget:.2f}","actual":f"{a:.2f}","variance":f"{v:.2f}","variance_pct":f"{pct:.2f}","status":"RED" if pct>10 else "YELLOW" if pct>0 else "GREEN"})
 return out
@app.post("/api/ingest")
async def upload(file:UploadFile=File(...),_:models.User=Depends(accountant),db:Session=Depends(get_db)):
 r=ingest(await file.read(),file.filename or "upload.xml",db,models)
 accepted=db.query(models.Voucher).filter_by(run_id=r.id).all()
 rejected=db.query(models.RejectedRecord).filter_by(run_id=r.id).all()
 return {"run_id":r.id,"parsed":r.rows_parsed,"inserted":r.rows_inserted,"skipped":r.rows_skipped,"rejected":r.rows_rejected,"accepted_vouchers":[{"voucher":v.voucher_num,"guid":v.tally_guid,"date":v.entry_date.isoformat(),"vendor":v.party_ledger} for v in accepted],"rejected_records":[{"guid":x.tally_guid,"reason":x.reason_code} for x in rejected]}
@app.get("/api/ingestion-runs")
def runs(_:models.User=Depends(accountant),db:Session=Depends(get_db)): return [{"id":r.id,"file_name":r.file_name,"parsed":r.rows_parsed,"inserted":r.rows_inserted,"skipped":r.rows_skipped,"rejected":r.rows_rejected} for r in db.query(models.IngestionRun).order_by(models.IngestionRun.id.desc())]
@app.get("/api/rejected-records")
def rejected(_:models.User=Depends(accountant),db:Session=Depends(get_db)): return [{"id":r.id,"guid":r.tally_guid,"reason_code":r.reason_code,"reason_text":r.reason_text} for r in db.query(models.RejectedRecord).all()]
@app.post("/api/demo-data")
def demo(_:models.User=Depends(accountant),db:Session=Depends(get_db)):
 return {"created":seed_demo(db)}
@app.get("/api/recent-transactions")
def transactions(segment_id:str|None=None,vendor:str|None=None,voucher_type:str|None=None,limit:int=50,_:models.User=Depends(user),db:Session=Depends(get_db)):
 q=db.query(models.Voucher).order_by(models.Voucher.entry_date.desc())
 if vendor: q=q.filter(models.Voucher.party_ledger.ilike(f"%{vendor.strip()}%"))
 if voucher_type: q=q.filter(models.Voucher.voucher_type==voucher_type)
 if segment_id: q=q.join(models.VoucherLine).filter(models.VoucherLine.segment_id==segment_id.strip().upper()).distinct()
 return [{"id":v.id,"voucher":v.voucher_num,"type":v.voucher_type,"date":v.entry_date.isoformat(),"vendor":v.party_ledger,"segment":next((l.segment_id for l in v.lines if l.segment_id),"—"),"amount":f"{sum((l.debit for l in v.lines),Decimal(0)):.2f}"} for v in q.limit(min(limit,100))]
@app.get("/api/filter-options")
def filter_options(_:models.User=Depends(user),db:Session=Depends(get_db)):
 return {"segments":[x.id for x in db.query(models.Segment).order_by(models.Segment.id)],"vendors":[x[0] for x in db.query(models.Voucher.party_ledger).filter(models.Voucher.party_ledger.is_not(None)).distinct().order_by(models.Voucher.party_ledger)]}
@app.get("/api/transactions/{voucher_id}")
def transaction_detail(voucher_id:int,_:models.User=Depends(user),db:Session=Depends(get_db)):
 v=db.get(models.Voucher,voucher_id)
 if not v: raise HTTPException(404,"Voucher not found")
 return {"id":v.id,"voucher":v.voucher_num,"type":v.voucher_type,"date":v.entry_date.isoformat(),"vendor":v.party_ledger,"guid":v.tally_guid,"lines":[{"ledger":l.ledger_name,"segment":l.segment_id,"debit":f"{l.debit:.2f}","credit":f"{l.credit:.2f}"} for l in v.lines]}
@app.get("/api/vendor-aging")
def aging(_:models.User=Depends(accountant),db:Session=Depends(get_db)):
 today=date.today(); vendors={}
 for v in db.query(models.Voucher).filter(models.Voucher.voucher_type.in_(["Purchase","Payment"])).all():
  if not v.party_ledger: continue
  entry=vendors.setdefault(v.party_ledger,{"vendor":v.party_ledger,"0_30":Decimal(0),"31_60":Decimal(0),"61_90":Decimal(0),"90_plus":Decimal(0)})
  amount=sum((l.credit for l in v.lines),Decimal(0)) if v.voucher_type=="Purchase" else -sum((l.debit for l in v.lines),Decimal(0))
  days=(today-v.entry_date).days; bucket="0_30" if days<=30 else "31_60" if days<=60 else "61_90" if days<=90 else "90_plus"
  entry[bucket]+=amount
 result=[]
 for x in vendors.values():
  x["total"]=sum((x[k] for k in ("0_30","31_60","61_90","90_plus")),Decimal(0))
  if x["total"]>0: result.append({k:(f"{v:.2f}" if isinstance(v,Decimal) else v) for k,v in x.items()})
 return sorted(result,key=lambda x:Decimal(x["total"]),reverse=True)
