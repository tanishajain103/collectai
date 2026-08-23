import os
os.environ["DATABASE_URL"]="sqlite:///./test_collectai.db"
from fastapi.testclient import TestClient
from app.main import app, Base, engine

def setup_module(): Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
def test_registration_and_tenant_isolation():
    a=TestClient(app); b=TestClient(app)
    ra=a.post('/register',data={'business_name':'A','name':'Alice','email':'a@example.com','password':'Password1!','confirm_password':'Password1!'},follow_redirects=False); assert ra.status_code==303
    a.post('/customers',data={'name':'A Customer','email':'ac@example.com','payment_terms':'30'},follow_redirects=False)
    inv=a.post('/invoices',data={'invoice_number':'A-1','customer_id':'1','amount':'100','currency':'INR','issue_date':'2026-01-01','due_date':'2026-01-15','status':'OVERDUE'},follow_redirects=False); assert inv.status_code==303
    b.post('/register',data={'business_name':'B','name':'Bob','email':'b@example.com','password':'Password1!','confirm_password':'Password1!'},follow_redirects=False)
    assert b.get('/invoices/1').status_code==404
