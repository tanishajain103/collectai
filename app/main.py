import csv, io, json, os, re, secrets
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from passlib.context import CryptContext
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker
from starlette.middleware.sessions import SessionMiddleware

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./collectai.db")
SECRET_KEY = os.getenv("SECRET_KEY", "dev-change-me-before-production")
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

class Base(DeclarativeBase): pass
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False)

class Role(str, Enum): ADMIN="ADMIN"; FINANCE_MANAGER="FINANCE_MANAGER"; COLLECTOR="COLLECTOR"; VIEWER="VIEWER"
class Business(Base):
    __tablename__="businesses"; id: Mapped[int]=mapped_column(primary_key=True); name: Mapped[str]=mapped_column(String(160)); email: Mapped[Optional[str]]=mapped_column(String(160), nullable=True); currency: Mapped[str]=mapped_column(String(8),default="INR"); payment_terms: Mapped[int]=mapped_column(Integer,default=30)
class User(Base):
    __tablename__="users"; id: Mapped[int]=mapped_column(primary_key=True); business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"),index=True); name: Mapped[str]=mapped_column(String(120)); email: Mapped[str]=mapped_column(String(160),unique=True,index=True); password_hash: Mapped[str]=mapped_column(String(255)); role: Mapped[str]=mapped_column(String(30),default=Role.ADMIN.value); business: Mapped[Business]=relationship()
class Customer(Base):
    __tablename__="customers"; id: Mapped[int]=mapped_column(primary_key=True); business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"),index=True); name: Mapped[str]=mapped_column(String(160)); company_name: Mapped[Optional[str]]=mapped_column(String(160)); email: Mapped[Optional[str]]=mapped_column(String(160)); phone: Mapped[Optional[str]]=mapped_column(String(40)); address: Mapped[Optional[str]]=mapped_column(Text); payment_terms: Mapped[int]=mapped_column(Integer,default=30); notes: Mapped[Optional[str]]=mapped_column(Text); created_at: Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Invoice(Base):
    __tablename__="invoices"; id: Mapped[int]=mapped_column(primary_key=True); business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"),index=True); customer_id: Mapped[int]=mapped_column(ForeignKey("customers.id")); invoice_number: Mapped[str]=mapped_column(String(80)); amount: Mapped[Decimal]=mapped_column(Numeric(14,2)); currency: Mapped[str]=mapped_column(String(8),default="INR"); issue_date: Mapped[date]=mapped_column(Date); due_date: Mapped[date]=mapped_column(Date); status: Mapped[str]=mapped_column(String(30),default="SENT"); description: Mapped[Optional[str]]=mapped_column(Text); notes: Mapped[Optional[str]]=mapped_column(Text); recovery_score: Mapped[int]=mapped_column(Integer,default=0); priority: Mapped[str]=mapped_column(String(4),default="P3"); customer: Mapped[Customer]=relationship()
class Payment(Base):
    __tablename__="payments"; id: Mapped[int]=mapped_column(primary_key=True); business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"),index=True); invoice_id: Mapped[int]=mapped_column(ForeignKey("invoices.id")); amount: Mapped[Decimal]=mapped_column(Numeric(14,2)); payment_date: Mapped[date]=mapped_column(Date,default=date.today); method: Mapped[str]=mapped_column(String(40),default="SIMULATED"); status: Mapped[str]=mapped_column(String(30),default="FULL_PAYMENT")
class Promise(Base):
    __tablename__="promises"; id: Mapped[int]=mapped_column(primary_key=True); business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"),index=True); invoice_id: Mapped[int]=mapped_column(ForeignKey("invoices.id")); customer_id: Mapped[int]=mapped_column(ForeignKey("customers.id")); amount: Mapped[Decimal]=mapped_column(Numeric(14,2)); promised_date: Mapped[date]=mapped_column(Date); reason: Mapped[str]=mapped_column(Text,default="Payment commitment"); confidence: Mapped[int]=mapped_column(Integer,default=96); status: Mapped[str]=mapped_column(String(30),default="UPCOMING"); invoice: Mapped[Invoice]=relationship(); customer: Mapped[Customer]=relationship()
class Communication(Base):
    __tablename__="communications"; id: Mapped[int]=mapped_column(primary_key=True); business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"),index=True); invoice_id: Mapped[Optional[int]]=mapped_column(ForeignKey("invoices.id")); customer_id: Mapped[Optional[int]]=mapped_column(ForeignKey("customers.id")); channel: Mapped[str]=mapped_column(String(20)); message: Mapped[str]=mapped_column(Text); direction: Mapped[str]=mapped_column(String(15)); status: Mapped[str]=mapped_column(String(20)); intent: Mapped[Optional[str]]=mapped_column(String(40)); created_at: Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow); invoice: Mapped[Invoice]=relationship(); customer: Mapped[Customer]=relationship()
class Action(Base):
    __tablename__="collection_actions"; id: Mapped[int]=mapped_column(primary_key=True); business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"),index=True); invoice_id: Mapped[Optional[int]]=mapped_column(ForeignKey("invoices.id")); action_type: Mapped[str]=mapped_column(String(50)); detail: Mapped[str]=mapped_column(Text); approval_status: Mapped[str]=mapped_column(String(20),default="NOT_REQUIRED"); created_at: Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow); invoice: Mapped[Invoice]=relationship()
class AuditLog(Base):
    __tablename__="audit_logs"; id: Mapped[int]=mapped_column(primary_key=True); business_id: Mapped[int]=mapped_column(ForeignKey("businesses.id"),index=True); user_id: Mapped[Optional[int]]=mapped_column(ForeignKey("users.id")); action: Mapped[str]=mapped_column(String(80)); entity: Mapped[str]=mapped_column(String(60)); metadata_json: Mapped[str]=mapped_column(Text,default="{}"); created_at: Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)

templates=Jinja2Templates(directory="app/templates")
def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()
def current(request: Request, s: Session=Depends(db)):
    uid=request.session.get("uid")
    u=s.get(User,uid) if uid else None
    if not u: raise HTTPException(401,"Please sign in")
    return u
def require(*roles):
    def dep(u:User=Depends(current)):
        if u.role not in roles: raise HTTPException(403,"Your role does not permit this action")
        return u
    return dep
def audit(s,u,action,entity,meta=None): s.add(AuditLog(business_id=u.business_id,user_id=u.id,action=action,entity=entity,metadata_json=json.dumps(meta or {})))
def days_overdue(i): return max(0,(date.today()-i.due_date).days) if i.status not in ("PAID","CANCELLED") else 0
def paid(s,i): return sum((p.amount for p in s.scalars(select(Payment).where(Payment.invoice_id==i.id,Payment.business_id==i.business_id))),Decimal("0"))
def score(s,i):
    overdue=days_overdue(i); v=min(30,int(float(i.amount)/100000*8)); broken=len(s.scalars(select(Promise).where(Promise.invoice_id==i.id,Promise.status=="BROKEN")).all()); dispute=25 if i.status=="DISPUTED" else 0
    val=min(100, min(45,overdue)+v+broken*15-dispute); return max(0,val)
def priority(x): return "P0" if x>=85 else "P1" if x>=70 else "P2" if x>=40 else "P3"
def analysis(i):
    d=days_overdue(i); sc=i.recovery_score; risk="HIGH" if sc>=70 else "MEDIUM" if sc>=40 else "LOW"; action="DISPUTE_REVIEW" if i.status=="DISPUTED" else ("ESCALATION_RECOMMENDATION" if d>60 or sc>=85 else "PERSONALIZED_FOLLOWUP")
    reasons=[f"Invoice is {d} days overdue" if d else "Invoice is not overdue",f"Recovery score is {sc}/100",f"Invoice value is {i.currency} {i.amount:,.2f}"]
    return {"recovery_probability":max(15,100-sc),"risk_level":risk,"priority":i.priority,"recommended_action":action,"reasons":reasons}
def message(i):
    tone="friendly" if days_overdue(i)<=7 else "professional" if days_overdue(i)<=30 else "firm"
    return f"Hello {i.customer.name},\n\nThis is a {tone} follow-up for invoice {i.invoice_number} of {i.currency} {i.amount:,.2f}, due on {i.due_date:%d %b %Y}. Please confirm your expected payment date.\n\nThank you,\nCollectAI Collections"
def response_ai(text, amount):
    t=text.lower(); intent="GENERAL_RESPONSE"; promised=None
    if "already" in t and "pay" in t: intent="PAYMENT_ALREADY_MADE"
    elif "issue" in t or "dispute" in t: intent="DISPUTE"
    elif "cannot" in t or "can't" in t: intent="FINANCIAL_DIFFICULTY"
    elif "pay" in t and ("tomorrow" in t or "friday" in t or "day" in t):
        intent="PROMISE_TO_PAY"; promised=date.today()+timedelta(days=1 if "tomorrow" in t else (4-date.today().weekday())%7 or 7)
    elif "15 days" in t or "extension" in t: intent="REQUEST_EXTENSION"; promised=date.today()+timedelta(days=15)
    return intent,promised,amount if intent=="PROMISE_TO_PAY" else None

@asynccontextmanager
async def lifespan(app): Base.metadata.create_all(engine); yield
app=FastAPI(title="CollectAI",lifespan=lifespan); app.add_middleware(SessionMiddleware,secret_key=SECRET_KEY,https_only=False,same_site="lax"); app.mount("/static",StaticFiles(directory="app/static"),name="static")
def page(request, name, **kw): return templates.TemplateResponse(name,{"request":request,**kw})
@app.get("/",response_class=HTMLResponse)
def home(request:Request): return RedirectResponse("/dashboard" if request.session.get("uid") else "/login",303)
@app.get("/register",response_class=HTMLResponse)
def register_form(request:Request): return page(request,"auth.html",mode="register")
@app.post("/register")
def register(request:Request,business_name:str=Form(...),name:str=Form(...),email:str=Form(...),password:str=Form(...),confirm_password:str=Form(...),s:Session=Depends(db)):
    if password!=confirm_password or len(password)<8: return page(request,"auth.html",mode="register",error="Passwords must match and be at least 8 characters.")
    if s.scalar(select(User).where(User.email==email.lower())): return page(request,"auth.html",mode="register",error="Email already registered.")
    b=Business(name=business_name); s.add(b); s.flush(); u=User(business_id=b.id,name=name,email=email.lower(),password_hash=pwd.hash(password),role="ADMIN"); s.add(u); s.commit(); request.session["uid"]=u.id; return RedirectResponse("/dashboard",303)
@app.get("/login",response_class=HTMLResponse)
def login_form(request:Request): return page(request,"auth.html",mode="login")
@app.post("/login")
def login(request:Request,email:str=Form(...),password:str=Form(...),s:Session=Depends(db)):
    u=s.scalar(select(User).where(User.email==email.lower()))
    if not u or not pwd.verify(password,u.password_hash): return page(request,"auth.html",mode="login",error="Email or password is incorrect.")
    request.session["uid"]=u.id; audit(s,u,"LOGIN","user"); s.commit(); return RedirectResponse("/dashboard",303)
@app.post("/logout")
def logout(request:Request): request.session.clear(); return RedirectResponse("/login",303)
@app.get("/dashboard",response_class=HTMLResponse)
def dashboard(request:Request,u:User=Depends(current),s:Session=Depends(db)):
    inv=s.scalars(select(Invoice).where(Invoice.business_id==u.business_id)).all(); outstanding=sum((i.amount-paid(s,i) for i in inv if i.status not in ("PAID","CANCELLED")),Decimal("0")); overdue=sum((i.amount-paid(s,i) for i in inv if days_overdue(i)>0),Decimal("0")); recovered=sum((paid(s,i) for i in inv),Decimal("0")); risk=sum((i.amount for i in inv if i.recovery_score>=70 and i.status!="PAID"),Decimal("0")); promises=s.scalars(select(Promise).where(Promise.business_id==u.business_id)).all()
    return page(request,"dashboard.html",u=u,k={"outstanding":outstanding,"overdue":overdue,"recovered":recovered,"risk":risk,"rate":round(float(recovered/(recovered+outstanding)*100),1) if recovered+outstanding else 0,"due":sum(p.promised_date==date.today() for p in promises),"high":sum(i.priority in ("P0","P1") for i in inv)},invoices=sorted(inv,key=lambda x:(x.priority,x.due_date))[:8])
@app.get("/customers",response_class=HTMLResponse)
def customers(request:Request,q:str="",u:User=Depends(current),s:Session=Depends(db)): return page(request,"customers.html",u=u,customers=s.scalars(select(Customer).where(Customer.business_id==u.business_id,Customer.name.ilike(f"%{q}%"))).all(),q=q)
@app.post("/customers")
def add_customer(request:Request,name:str=Form(...),company_name:str=Form(""),email:str=Form(""),phone:str=Form(""),address:str=Form(""),payment_terms:int=Form(30),notes:str=Form(""),u:User=Depends(require("ADMIN","FINANCE_MANAGER")),s:Session=Depends(db)):
    if email and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$",email): raise HTTPException(422,"Invalid email")
    s.add(Customer(business_id=u.business_id,name=name,company_name=company_name or None,email=email or None,phone=phone or None,address=address or None,payment_terms=payment_terms,notes=notes or None)); audit(s,u,"CUSTOMER_CREATED","customer"); s.commit(); return RedirectResponse("/customers",303)
@app.get("/invoices",response_class=HTMLResponse)
def invoices(request:Request,status:str="",u:User=Depends(current),s:Session=Depends(db)):
    q=select(Invoice).where(Invoice.business_id==u.business_id)
    if status: q=q.where(Invoice.status==status)
    return page(request,"invoices.html",u=u,invoices=s.scalars(q.order_by(Invoice.due_date)).all(),customers=s.scalars(select(Customer).where(Customer.business_id==u.business_id)).all(),status=status)
@app.post("/invoices")
def add_invoice(request:Request,invoice_number:str=Form(...),customer_id:int=Form(...),amount:Decimal=Form(...),currency:str=Form("INR"),issue_date:date=Form(...),due_date:date=Form(...),status:str=Form("SENT"),description:str=Form(""),u:User=Depends(require("ADMIN","FINANCE_MANAGER")),s:Session=Depends(db)):
    if not s.scalar(select(Customer).where(Customer.id==customer_id,Customer.business_id==u.business_id)): raise HTTPException(404,"Customer not found")
    if s.scalar(select(Invoice).where(Invoice.business_id==u.business_id,Invoice.invoice_number==invoice_number)): raise HTTPException(409,"Duplicate invoice number")
    i=Invoice(business_id=u.business_id,invoice_number=invoice_number,customer_id=customer_id,amount=amount,currency=currency,issue_date=issue_date,due_date=due_date,status=status,description=description); s.add(i);s.flush();i.recovery_score=score(s,i);i.priority=priority(i.recovery_score);audit(s,u,"INVOICE_CREATED","invoice",{"invoice":invoice_number});s.commit();return RedirectResponse("/invoices",303)
def tenant_invoice(s,u,iid):
    i=s.scalar(select(Invoice).where(Invoice.id==iid,Invoice.business_id==u.business_id))
    if not i: raise HTTPException(404,"Invoice not found")
    return i
@app.get("/invoices/{iid}",response_class=HTMLResponse)
def invoice_detail(iid:int,request:Request,u:User=Depends(current),s:Session=Depends(db)):
    i=tenant_invoice(s,u,iid); return page(request,"detail.html",u=u,i=i,analysis=analysis(i),communications=s.scalars(select(Communication).where(Communication.invoice_id==i.id,Communication.business_id==u.business_id).order_by(Communication.created_at.desc())).all(),promises=s.scalars(select(Promise).where(Promise.invoice_id==i.id,Promise.business_id==u.business_id)).all())
@app.post("/invoices/{iid}/response")
def simulate_response(iid:int,request:Request,text:str=Form(...),u:User=Depends(require("ADMIN","FINANCE_MANAGER","COLLECTOR")),s:Session=Depends(db)):
    i=tenant_invoice(s,u,iid); intent,pdate,pamount=response_ai(text,i.amount);s.add(Communication(business_id=u.business_id,invoice_id=i.id,customer_id=i.customer_id,channel="SIMULATION",message=text,direction="INBOUND",status="RECEIVED",intent=intent))
    if intent=="PROMISE_TO_PAY": s.add(Promise(business_id=u.business_id,invoice_id=i.id,customer_id=i.customer_id,amount=pamount,promised_date=pdate,reason="Customer simulated response",confidence=96));audit(s,u,"PROMISE_CREATED","promise")
    if intent=="DISPUTE": i.status="DISPUTED"
    audit(s,u,"RESPONSE_ANALYZED","invoice",{"intent":intent});s.commit();return RedirectResponse(f"/invoices/{iid}",303)
@app.post("/invoices/{iid}/payment")
def simulate_payment(iid:int,request:Request,amount:Decimal=Form(...),u:User=Depends(require("ADMIN","FINANCE_MANAGER","COLLECTOR")),s:Session=Depends(db)):
    i=tenant_invoice(s,u,iid);s.add(Payment(business_id=u.business_id,invoice_id=i.id,amount=amount,status="FULL_PAYMENT" if amount>=i.amount else "PARTIAL_PAYMENT"));
    if amount>=i.amount:i.status="PAID";[setattr(p,"status","FULFILLED") for p in s.scalars(select(Promise).where(Promise.invoice_id==i.id,Promise.status.in_(["UPCOMING","DUE_TODAY"]))).all()]
    audit(s,u,"PAYMENT_RECORDED","payment");s.commit();return RedirectResponse(f"/invoices/{iid}",303)
@app.get("/agent",response_class=HTMLResponse)
def agent(request:Request,u:User=Depends(current),s:Session=Depends(db)): return page(request,"agent.html",u=u,actions=s.scalars(select(Action).where(Action.business_id==u.business_id).order_by(Action.created_at.desc()).limit(15)).all())
@app.post("/agent/run")
def run_agent(request:Request,u:User=Depends(require("ADMIN","FINANCE_MANAGER")),s:Session=Depends(db)):
    inv=s.scalars(select(Invoice).where(Invoice.business_id==u.business_id,Invoice.status.not_in(["PAID","CANCELLED"]))).all(); count=0
    for i in inv:
        i.recovery_score=score(s,i);i.priority=priority(i.recovery_score)
        if days_overdue(i)>0:
            a=analysis(i); approval="PENDING" if i.priority=="P0" or float(i.amount)>=500000 else "NOT_REQUIRED"; s.add(Action(business_id=u.business_id,invoice_id=i.id,action_type=a["recommended_action"],detail="; ".join(a["reasons"]),approval_status=approval));s.add(Communication(business_id=u.business_id,invoice_id=i.id,customer_id=i.customer_id,channel="EMAIL",message=message(i),direction="OUTBOUND",status="SIMULATED",intent="PAYMENT_REMINDER"));count+=1
    audit(s,u,"AI_CYCLE_RUN","agent",{"analyzed":len(inv),"overdue_actions":count});s.commit();return RedirectResponse("/agent?done=1",303)
@app.post("/agent/follow-ups")
def followups(request:Request,u:User=Depends(require("ADMIN","FINANCE_MANAGER","COLLECTOR")),s:Session=Depends(db)):
    ps=s.scalars(select(Promise).where(Promise.business_id==u.business_id,Promise.status.in_(["UPCOMING","DUE_TODAY"]))).all(); n=0
    for p in ps:
        if p.promised_date<date.today() and paid(s,p.invoice)<p.amount: p.status="BROKEN";s.add(Action(business_id=u.business_id,invoice_id=p.invoice_id,action_type="ESCALATION_RECOMMENDATION",detail="Broken promise detected",approval_status="PENDING"));n+=1
        elif p.promised_date==date.today():p.status="DUE_TODAY"
    audit(s,u,"FOLLOW_UP_CHECK","promise",{"broken":n});s.commit();return RedirectResponse("/promises",303)
@app.get("/promises",response_class=HTMLResponse)
def promises(request:Request,u:User=Depends(current),s:Session=Depends(db)): return page(request,"promises.html",u=u,promises=s.scalars(select(Promise).where(Promise.business_id==u.business_id).order_by(Promise.promised_date)).all())
@app.get("/communications",response_class=HTMLResponse)
def communications(request:Request,u:User=Depends(current),s:Session=Depends(db)): return page(request,"communications.html",u=u,rows=s.scalars(select(Communication).where(Communication.business_id==u.business_id).order_by(Communication.created_at.desc())).all())
@app.get("/analytics",response_class=HTMLResponse)
def analytics(request:Request,u:User=Depends(current),s:Session=Depends(db)):
    inv=s.scalars(select(Invoice).where(Invoice.business_id==u.business_id)).all(); buckets={"Current":0,"1–7":0,"8–30":0,"31–60":0,"61–90":0,"90+":0}
    for i in inv:
        d=days_overdue(i);key="Current" if not d else "1–7" if d<=7 else "8–30" if d<=30 else "31–60" if d<=60 else "61–90" if d<=90 else "90+";buckets[key]+=float(i.amount)
    return page(request,"analytics.html",u=u,buckets=buckets,risks={"High":sum(float(i.amount) for i in inv if i.recovery_score>=70),"Medium":sum(float(i.amount) for i in inv if 40<=i.recovery_score<70),"Low":sum(float(i.amount) for i in inv if i.recovery_score<40)})
@app.get("/import",response_class=HTMLResponse)
def import_page(request:Request,u:User=Depends(current)): return page(request,"import.html",u=u)
@app.get("/import/template")
def template(u:User=Depends(current)): return Response("invoice_number,customer_name,email,phone,amount,currency,issue_date,due_date,status\nINV-1001,Example Customer,finance@example.com,9876543210,250000,INR,2026-07-01,2026-07-20,OVERDUE\n",media_type="text/csv",headers={"Content-Disposition":"attachment; filename=collectai_invoices_template.csv"})
@app.post("/import/preview",response_class=HTMLResponse)
async def preview(request:Request,kind:str=Form(...),file:UploadFile=File(...),u:User=Depends(require("ADMIN","FINANCE_MANAGER"))):
    if not file.filename.lower().endswith(".csv"): raise HTTPException(400,"Only .csv files are allowed")
    raw=await file.read()
    if len(raw)>2_000_000: raise HTTPException(400,"CSV must be smaller than 2 MB")
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))); req=["customer_name","company_name","email","phone","address","payment_terms"] if kind=="customers" else ["invoice_number","customer_name","email","phone","amount","currency","issue_date","due_date","status"]
    errors=[]
    if not rows or not set(req).issubset(rows[0].keys() if rows else set()): errors=["Missing required columns: "+", ".join(req)]
    request.session["import"]={"kind":kind,"rows":rows,"errors":errors};return page(request,"import.html",u=u,preview=rows[:20],errors=errors,kind=kind)
@app.post("/import/confirm")
def confirm_import(request:Request,u:User=Depends(require("ADMIN","FINANCE_MANAGER")),s:Session=Depends(db)):
    data=request.session.get("import",{});rows=data.get("rows",[]);kind=data.get("kind");ok=skip=0; errors=[]
    if data.get("errors"): raise HTTPException(400,"Fix CSV validation errors first")
    for n,r in enumerate(rows,2):
        try:
            if kind=="customers":
                if s.scalar(select(Customer).where(Customer.business_id==u.business_id,Customer.email==r["email"])): raise ValueError("duplicate customer email")
                s.add(Customer(business_id=u.business_id,name=r["customer_name"],company_name=r["company_name"],email=r["email"],phone=r["phone"],address=r["address"],payment_terms=int(r["payment_terms"] or 30)))
            else:
                if s.scalar(select(Invoice).where(Invoice.business_id==u.business_id,Invoice.invoice_number==r["invoice_number"])): raise ValueError("duplicate invoice number")
                c=s.scalar(select(Customer).where(Customer.business_id==u.business_id,Customer.email==r["email"]))
                if not c: c=Customer(business_id=u.business_id,name=r["customer_name"],company_name=r["customer_name"],email=r["email"],phone=r["phone"],payment_terms=30);s.add(c);s.flush()
                i=Invoice(business_id=u.business_id,customer_id=c.id,invoice_number=r["invoice_number"],amount=Decimal(r["amount"]),currency=r["currency"] or "INR",issue_date=date.fromisoformat(r["issue_date"]),due_date=date.fromisoformat(r["due_date"]),status=r["status"]);s.add(i);s.flush();i.recovery_score=score(s,i);i.priority=priority(i.recovery_score)
            ok+=1
        except Exception as e: skip+=1; errors.append(f"Row {n}: {str(e)}")
    audit(s,u,"CSV_IMPORTED",kind,{"imported":ok,"skipped":skip});s.commit();request.session.pop("import",None);return page(request,"import.html",u=u,summary={"imported":ok,"skipped":skip,"errors":errors})
@app.get("/settings",response_class=HTMLResponse)
def settings(request:Request,u:User=Depends(current),s:Session=Depends(db)): return page(request,"settings.html",u=u,members=s.scalars(select(User).where(User.business_id==u.business_id)).all())
@app.post("/settings/team")
def add_member(request:Request,name:str=Form(...),email:str=Form(...),role:str=Form(...),u:User=Depends(require("ADMIN")),s:Session=Depends(db)):
    if role not in [x.value for x in Role]: raise HTTPException(422,"Invalid role")
    if s.scalar(select(User).where(User.email==email.lower())): raise HTTPException(409,"Email already exists")
    s.add(User(business_id=u.business_id,name=name,email=email.lower(),password_hash=pwd.hash(secrets.token_urlsafe(12)),role=role));audit(s,u,"TEAM_MEMBER_ADDED","user",{"email":email});s.commit();return RedirectResponse("/settings",303)
def seed():
    Base.metadata.create_all(engine);s=SessionLocal()
    if s.scalar(select(User).where(User.email=="demo@collectai.local")): return
    b=Business(name="ABC Manufacturing",email="finance@abcmanufacturing.example");s.add(b);s.flush();u=User(business_id=b.id,name="Demo Admin",email="demo@collectai.local",password_hash=pwd.hash("Demo1234!"),role="ADMIN");s.add(u)
    customers=[]
    for n in range(1,9): c=Customer(business_id=b.id,name=f"Customer {n}",company_name=f"Customer {n} Pvt Ltd",email=f"finance{n}@example.com",phone="9876543210");s.add(c);customers.append(c)
    s.flush()
    for n in range(1,25):
        amt=Decimal(50000+n*25000); overdue=(n%6)*14-10; due=date.today()-timedelta(days=overdue); status="PAID" if n%7==0 else ("OVERDUE" if overdue>0 else "DUE");i=Invoice(business_id=b.id,customer_id=customers[n%8].id,invoice_number=f"INV-{1000+n}",amount=amt,currency="INR",issue_date=due-timedelta(days=30),due_date=due,status=status);s.add(i);s.flush();i.recovery_score=score(s,i);i.priority=priority(i.recovery_score)
        if status=="PAID":s.add(Payment(business_id=b.id,invoice_id=i.id,amount=amt,status="FULL_PAYMENT"))
    s.commit()
if __name__=="__main__": seed()
