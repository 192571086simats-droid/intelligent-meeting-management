from datetime import date, timedelta
from models import db, User, Meeting, ActionItem
from werkzeug.security import generate_password_hash
from services import extract_action_sentences, predict_task_risk

def register_and_login(client):
    r=client.post("/api/register",json={"name":"Test User","email":"test@example.com","password":"password123"})
    assert r.status_code==201
    r=client.post("/api/login",json={"email":"test@example.com","password":"password123"})
    assert r.status_code==200

def test_health(client):
    assert client.get("/health").json["status"]=="ok"

def test_register_and_duplicate(client):
    data={"name":"Test","email":"a@example.com","password":"password123"}
    assert client.post("/api/register",json=data).status_code==201
    assert client.post("/api/register",json=data).status_code==409

def test_meeting_and_task_api(client):
    register_and_login(client)
    r=client.post("/api/meetings",json={"title":"Review","meeting_date":date.today().isoformat()})
    assert r.status_code==201
    mid=r.json["id"]
    r=client.post("/api/tasks",json={"meeting_id":mid,"task_title":"Prepare report","deadline":(date.today()+timedelta(days=2)).isoformat()})
    assert r.status_code==201
    assert client.get("/api/tasks").status_code==200

def test_extract_action_items(client):
    register_and_login(client)
    meeting=client.post("/api/meetings",json={"title":"Planning","meeting_date":date.today().isoformat()}).json
    r=client.post("/api/extract-tasks",json={"meeting_id":meeting["id"],"notes":"Priya should prepare report. Arun must finish testing."})
    assert r.status_code==200
    assert r.json["extracted_count"]==2

def test_extraction_logic():
    assert len(extract_action_sentences("Sam should call. We discussed budget."))==1

def test_completed_risk():
    assert predict_task_risk(date.today(), "Completed")[0] == "Completed"
