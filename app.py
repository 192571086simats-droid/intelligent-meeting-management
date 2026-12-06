from datetime import datetime, date, time
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import IntegrityError
from config import Config
from models import db, User, Meeting, MeetingMinute, ActionItem, FollowUp
from services import extract_action_sentences, predict_task_risk

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    db.init_app(app)
    login_manager = LoginManager()
    login_manager.login_view = "login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    def api_login_required(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return jsonify(error="Authentication required"), 401
            return fn(*args, **kwargs)
        return wrapper

    def meeting_dict(m):
        return {"id":m.id,"title":m.title,"meeting_date":m.meeting_date.isoformat(),
                "meeting_time":m.meeting_time.strftime("%H:%M") if m.meeting_time else None,
                "description":m.description,"organizer_id":m.organizer_id}

    def task_dict(t):
        risk, recommendation = predict_task_risk(t.deadline, t.status)
        return {"id":t.id,"meeting_id":t.meeting_id,"task_title":t.task_title,
                "description":t.description,"assigned_to":t.assigned_to,
                "assignee":t.assignee.name if t.assignee else None,
                "deadline":t.deadline.isoformat(),"priority":t.priority,
                "status":t.status,"risk_level":risk,"recommendation":recommendation}

    @app.route("/")
    def home():
        return redirect(url_for("dashboard")) if current_user.is_authenticated else redirect(url_for("login"))

    @app.route("/register", methods=["GET","POST"])
    def register():
        if request.method == "POST":
            name=request.form.get("name","").strip()
            email=request.form.get("email","").strip().lower()
            password=request.form.get("password","")
            if not name or not email or len(password)<8:
                flash("Enter your name, email and a password with at least 8 characters.","error")
            else:
                user=User(name=name,email=email,password_hash=generate_password_hash(password))
                db.session.add(user)
                try:
                    db.session.commit()
                    flash("Account created. Please log in.","success")
                    return redirect(url_for("login"))
                except IntegrityError:
                    db.session.rollback()
                    flash("That email is already registered.","error")
        return render_template("register.html")

    @app.route("/login", methods=["GET","POST"])
    def login():
        if request.method == "POST":
            user=User.query.filter_by(email=request.form.get("email","").strip().lower()).first()
            if user and check_password_hash(user.password_hash,request.form.get("password","")):
                login_user(user)
                return redirect(url_for("dashboard"))
            flash("Invalid email or password.","error")
        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout():
        logout_user()
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        meetings=Meeting.query.filter_by(organizer_id=current_user.id).count()
        tasks=ActionItem.query.join(Meeting).filter(Meeting.organizer_id==current_user.id).all()
        counts={"total":len(tasks),"completed":sum(t.status=="Completed" for t in tasks),
                "pending":sum(t.status!="Completed" for t in tasks),
                "overdue":sum(predict_task_risk(t.deadline,t.status)[0]=="Overdue" for t in tasks)}
        return render_template("dashboard.html", meeting_count=meetings, counts=counts)

    @app.route("/meetings", methods=["GET","POST"])
    @login_required
    def meetings():
        if request.method=="POST":
            try:
                m=Meeting(title=request.form["title"].strip(),
                    meeting_date=date.fromisoformat(request.form["meeting_date"]),
                    meeting_time=time.fromisoformat(request.form["meeting_time"]) if request.form.get("meeting_time") else None,
                    description=request.form.get("description",""),organizer_id=current_user.id)
                if not m.title: raise ValueError()
                db.session.add(m); db.session.commit()
                flash("Meeting created.","success")
                return redirect(url_for("meetings"))
            except (ValueError, KeyError):
                db.session.rollback(); flash("Please provide a valid title and date.","error")
        items=Meeting.query.filter_by(organizer_id=current_user.id).order_by(Meeting.meeting_date.desc()).all()
        return render_template("meetings.html", meetings=items)

    @app.route("/meetings/<int:meeting_id>/minutes", methods=["POST"])
    @login_required
    def save_minutes(meeting_id):
        m=Meeting.query.filter_by(id=meeting_id,organizer_id=current_user.id).first_or_404()
        notes=request.form.get("notes","").strip()
        if notes:
            db.session.add(MeetingMinute(meeting_id=m.id,notes=notes)); db.session.commit()
            flash("Meeting notes saved.","success")
        return redirect(url_for("meetings"))

    @app.route("/tasks", methods=["GET","POST"])
    @login_required
    def tasks():
        if request.method=="POST":
            try:
                meeting_id=int(request.form["meeting_id"])
                m=Meeting.query.filter_by(id=meeting_id,organizer_id=current_user.id).first_or_404()
                assignee_id=int(request.form["assigned_to"]) if request.form.get("assigned_to") else None
                if assignee_id and not db.session.get(User,assignee_id): raise ValueError()
                t=ActionItem(meeting_id=m.id,assigned_to=assignee_id,
                    task_title=request.form["task_title"].strip(),
                    description=request.form.get("description",""),
                    deadline=date.fromisoformat(request.form["deadline"]),
                    priority=request.form.get("priority","Medium"))
                if not t.task_title: raise ValueError()
                db.session.add(t); db.session.commit()
                flash("Action item created.","success")
                return redirect(url_for("tasks"))
            except (ValueError, KeyError):
                db.session.rollback(); flash("Please check the task details.","error")
        meetings=Meeting.query.filter_by(organizer_id=current_user.id).all()
        task_list=ActionItem.query.join(Meeting).filter(Meeting.organizer_id==current_user.id).order_by(ActionItem.deadline).all()
        users=User.query.order_by(User.name).all()
        return render_template("tasks.html", meetings=meetings,tasks=task_list,users=users)

    @app.route("/tasks/<int:task_id>/status", methods=["POST"])
    @login_required
    def update_task_status(task_id):
        t=ActionItem.query.join(Meeting).filter(ActionItem.id==task_id,Meeting.organizer_id==current_user.id).first_or_404()
        status=request.form.get("status")
        if status not in ("Pending","In Progress","Completed"):
            flash("Invalid task status.","error")
        else:
            t.status=status; db.session.commit(); flash("Task status updated.","success")
        return redirect(request.referrer or url_for("tasks"))

    @app.route("/followups")
    @login_required
    def followups():
        task_list=ActionItem.query.join(Meeting).filter(Meeting.organizer_id==current_user.id).all()
        rows=[]
        for t in task_list:
            risk, recommendation=predict_task_risk(t.deadline,t.status)
            rows.append({"task":t,"risk":risk,"recommendation":recommendation})
            db.session.add(FollowUp(task_id=t.id,risk_level=risk,recommendation=recommendation))
        if rows: db.session.commit()
        return render_template("followups.html", rows=rows)

    # JSON REST API. Login through the web form first; Flask session cookie authenticates API requests.
    @app.post("/api/register")
    def api_register():
        data=request.get_json(silent=True) or {}
        name=str(data.get("name","")).strip(); email=str(data.get("email","")).strip().lower(); password=str(data.get("password",""))
        if not name or not email or len(password)<8: return jsonify(error="name, email and password (8+ characters) are required"),400
        if User.query.filter_by(email=email).first(): return jsonify(error="Email already registered"),409
        user=User(name=name,email=email,password_hash=generate_password_hash(password))
        db.session.add(user); db.session.commit()
        return jsonify(id=user.id,name=user.name,email=user.email),201

    @app.post("/api/login")
    def api_login():
        data=request.get_json(silent=True) or {}
        user=User.query.filter_by(email=str(data.get("email","")).lower()).first()
        if not user or not check_password_hash(user.password_hash,str(data.get("password",""))):
            return jsonify(error="Invalid credentials"),401
        login_user(user)
        return jsonify(message="Login successful",user={"id":user.id,"name":user.name}),200

    @app.get("/api/meetings")
    @api_login_required
    def api_meetings_list():
        items=Meeting.query.filter_by(organizer_id=current_user.id).all()
        return jsonify([meeting_dict(m) for m in items])

    @app.post("/api/meetings")
    @api_login_required
    def api_meetings_create():
        data=request.get_json(silent=True) or {}
        try:
            m=Meeting(title=str(data["title"]).strip(),meeting_date=date.fromisoformat(data["meeting_date"]),
                meeting_time=time.fromisoformat(data["meeting_time"]) if data.get("meeting_time") else None,
                description=data.get("description",""),organizer_id=current_user.id)
            if not m.title: raise ValueError()
            db.session.add(m); db.session.commit()
            return jsonify(meeting_dict(m)),201
        except (KeyError,ValueError,TypeError):
            db.session.rollback(); return jsonify(error="Valid title and meeting_date (YYYY-MM-DD) are required"),400

    @app.put("/api/meetings/<int:meeting_id>")
    @api_login_required
    def api_meetings_update(meeting_id):
        m=Meeting.query.filter_by(id=meeting_id,organizer_id=current_user.id).first_or_404()
        data=request.get_json(silent=True) or {}
        if "title" in data: m.title=str(data["title"]).strip()
        if "meeting_date" in data:
            try: m.meeting_date=date.fromisoformat(data["meeting_date"])
            except ValueError: return jsonify(error="Invalid date"),400
        if "description" in data: m.description=data["description"]
        if not m.title: return jsonify(error="Title is required"),400
        db.session.commit(); return jsonify(meeting_dict(m))

    @app.delete("/api/meetings/<int:meeting_id>")
    @api_login_required
    def api_meetings_delete(meeting_id):
        m=Meeting.query.filter_by(id=meeting_id,organizer_id=current_user.id).first_or_404()
        db.session.delete(m); db.session.commit()
        return jsonify(message="Meeting deleted")

    @app.get("/api/tasks")
    @api_login_required
    def api_tasks_list():
        items=ActionItem.query.join(Meeting).filter(Meeting.organizer_id==current_user.id).all()
        return jsonify([task_dict(t) for t in items])

    @app.post("/api/tasks")
    @api_login_required
    def api_tasks_create():
        data=request.get_json(silent=True) or {}
        try:
            m=Meeting.query.filter_by(id=int(data["meeting_id"]),organizer_id=current_user.id).first()
            if not m: return jsonify(error="Meeting not found"),404
            t=ActionItem(meeting_id=m.id,task_title=str(data["task_title"]).strip(),
                deadline=date.fromisoformat(data["deadline"]),description=data.get("description",""),
                priority=data.get("priority","Medium"),assigned_to=data.get("assigned_to"))
            if not t.task_title: raise ValueError()
            db.session.add(t); db.session.commit()
            return jsonify(task_dict(t)),201
        except (KeyError,ValueError,TypeError):
            db.session.rollback(); return jsonify(error="Valid meeting_id, task_title and deadline are required"),400

    @app.put("/api/tasks/<int:task_id>")
    @api_login_required
    def api_tasks_update(task_id):
        t=ActionItem.query.join(Meeting).filter(ActionItem.id==task_id,Meeting.organizer_id==current_user.id).first_or_404()
        data=request.get_json(silent=True) or {}
        if "status" in data:
            if data["status"] not in ("Pending","In Progress","Completed"): return jsonify(error="Invalid status"),400
            t.status=data["status"]
        if "task_title" in data: t.task_title=data["task_title"]
        db.session.commit(); return jsonify(task_dict(t))

    @app.post("/api/extract-tasks")
    @api_login_required
    def api_extract_tasks():
        data=request.get_json(silent=True) or {}
        meeting=Meeting.query.filter_by(id=data.get("meeting_id"),organizer_id=current_user.id).first()
        if not meeting: return jsonify(error="Meeting not found"),404
        notes=str(data.get("notes","")).strip()
        if not notes: return jsonify(error="notes are required"),400
        db.session.add(MeetingMinute(meeting_id=meeting.id,notes=notes))
        sentences=extract_action_sentences(notes)
        created=[]
        for sentence in sentences:
            t=ActionItem(meeting_id=meeting.id,task_title=sentence[:255],description="Extracted from meeting notes",
                         deadline=date.today(),priority="Medium")
            db.session.add(t); db.session.flush()
            created.append(task_dict(t))
        db.session.commit()
        return jsonify(extracted_count=len(created),tasks=created),200

    @app.get("/api/followups")
    @api_login_required
    def api_followups():
        items=ActionItem.query.join(Meeting).filter(Meeting.organizer_id==current_user.id).all()
        return jsonify([task_dict(t) for t in items])

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    return app

app=create_app()
if __name__=="__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
