import os
import calendar as pycalendar
from datetime import datetime, date, timedelta, timezone
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import inspect, text

load_dotenv()

def utcnow_naive():
    """Return UTC as a naive datetime to match the existing SQLite columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-only-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///yourstruly.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please sign in to open your personal space."

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    theme = db.Column(db.String(30), default="lavender")
    created_at = db.Column(db.DateTime, default=utcnow_naive)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Goal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("goal.id"), nullable=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default="")
    period = db.Column(db.String(20), nullable=False)  # yearly, monthly, weekly, daily
    target = db.Column(db.Float, nullable=True)
    progress = db.Column(db.Float, default=0)
    unit = db.Column(db.String(40), default="")
    due_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default="in progress")
    category = db.Column(db.String(60), default="Personal")
    created_at = db.Column(db.DateTime, default=utcnow_naive)

class Habit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    schedule = db.Column(db.String(20), default="daily")
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)
    weekly_target = db.Column(db.Integer, nullable=False, default=7)
    color = db.Column(db.String(16), nullable=False, default="#e9a0bb")
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow_naive)

class HabitLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    habit_id = db.Column(db.Integer, db.ForeignKey("habit.id"), nullable=False)
    day = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)  # done / missed
    reason = db.Column(db.Text, default="")
    updated_at = db.Column(db.DateTime, default=utcnow_naive)
    __table_args__ = (db.UniqueConstraint("habit_id", "day", name="habit_day_unique"),)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    goal_id = db.Column(db.Integer, db.ForeignKey("goal.id"), nullable=True)
    title = db.Column(db.String(180), nullable=False)
    day = db.Column(db.Date, nullable=False, default=date.today)
    priority = db.Column(db.String(20), default="normal")
    position = db.Column(db.Integer, nullable=False, default=0)
    done = db.Column(db.Boolean, default=False)
    reason = db.Column(db.Text, default="")

class StudySession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    subject = db.Column(db.String(100), nullable=False)
    started_at = db.Column(db.DateTime, nullable=False, default=utcnow_naive)
    ended_at = db.Column(db.DateTime, nullable=True)
    seconds = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="running")
    mode = db.Column(db.String(20), nullable=False, default="stopwatch")
    duration_seconds = db.Column(db.Integer, nullable=True)

class Reflection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    day = db.Column(db.Date, nullable=False, default=date.today)
    went_well = db.Column(db.Text, default="")
    improve = db.Column(db.Text, default="")
    mood = db.Column(db.String(30), default="")

class RegisterForm(FlaskForm):
    name = StringField("Your name", validators=[DataRequired(), Length(min=2, max=80)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=160)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Create my space")

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign in")

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def owned(model, item_id):
    item = db.session.get(model, item_id)
    if item is None or item.user_id != current_user.id:
        abort(404)
    return item

def study_session_seconds(session, now=None):
    now = now or utcnow_naive()
    total = session.seconds or 0
    if session.status == "running":
        total += max(0, int((now - session.started_at).total_seconds()))
    if session.mode == "countdown" and session.duration_seconds is not None:
        total = min(total, session.duration_seconds)
    return max(0, total)

def _add_session_elapsed(session):
    """Persist the elapsed time accumulated by a running focus session."""
    now = utcnow_naive()
    session.seconds = study_session_seconds(session, now)
    session.started_at = now

@app.context_processor
def inject_globals():
    return {"today": date.today(), "current_year": date.today().year,
            "study_session_seconds": study_session_seconds}

@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "error")
        else:
            user = User(name=form.name.data.strip(), email=email)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Your YoursTruly space is ready. Welcome!", "success")
            return redirect(url_for("dashboard"))
    return render_template("auth.html", form=form, mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("That email and password combination wasn't recognized.", "error")
    return render_template("auth.html", form=form, mode="login")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have signed out.", "success")
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    today = date.today()
    tasks = Task.query.filter_by(user_id=current_user.id, day=today).order_by(Task.position, Task.id.desc()).all()
    habits = Habit.query.filter_by(user_id=current_user.id, active=True).all()
    logs = {x.habit_id: x for x in HabitLog.query.filter_by(user_id=current_user.id, day=today).all()}
    study_sessions = StudySession.query.filter_by(user_id=current_user.id).all()
    total_seconds = sum(study_session_seconds(session) for session in study_sessions)
    running = StudySession.query.filter_by(user_id=current_user.id, status="running").first()
    done_count = sum(1 for t in tasks if t.done)
    pct = round(done_count / len(tasks) * 100) if tasks else 0
    return render_template("dashboard.html", tasks=tasks, habits=habits, logs=logs,
                           study_seconds=total_seconds, running=running, pct=pct, done_count=done_count)

@app.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    return redirect(url_for("habits"))

@app.post("/goals/<int:goal_id>/progress")
@login_required
def goal_progress(goal_id):
    goal = owned(Goal, goal_id)
    try:
        goal.progress = max(0, float(request.form.get("progress", 0)))
        if goal.target is not None:
            goal.progress = min(goal.progress, goal.target)
        if request.form.get("status") in {"in progress", "completed", "paused"}:
            goal.status = request.form["status"]
        elif goal.target and goal.progress >= goal.target:
            goal.status = "completed"
        db.session.commit()
        flash("Goal progress updated.", "success")
    except ValueError:
        flash("Please enter a valid progress number.", "error")
    return redirect(url_for("goals", period=goal.period))

@app.post("/goals/<int:goal_id>/delete")
@login_required
def goal_delete(goal_id):
    goal = owned(Goal, goal_id)
    # Keep child goals safe: detach them before deleting the parent.
    Goal.query.filter_by(user_id=current_user.id, parent_id=goal.id).update({"parent_id": None})
    db.session.delete(goal)
    db.session.commit()
    flash("Goal removed.", "success")
    return redirect(url_for("goals", period=goal.period))

@app.route("/habits", methods=["GET", "POST"])
@login_required
def habits():
    today = date.today()
    palette = ["#edaa80", "#e68c8f", "#e69cba", "#b29ad5", "#8eacd6", "#79b8ae", "#d4bd69"]
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        try:
            start_date = date.fromisoformat(request.form.get("start_date", ""))
            end_value = request.form.get("end_date", "").strip()
            end_date = date.fromisoformat(end_value) if end_value else None
        except (ValueError, TypeError):
            flash("Choose a valid tracking period.", "error")
            return redirect(url_for("habits"))
        color = request.form.get("color", palette[2])
        if not title or len(title) > 120 or (end_date and end_date < start_date) or color not in palette:
            flash("Check the habit name and tracking dates.", "error")
        else:
            db.session.add(Habit(user_id=current_user.id, title=title, schedule="daily",
                                 start_date=start_date, end_date=end_date, color=color))
            db.session.commit()
            flash("Habit added to your tracker.", "success")
        return redirect(url_for("habits", year=start_date.year, month=start_date.month))
    try:
        selected_day = request.args.get("day")
        if selected_day and "year" not in request.args and "month" not in request.args:
            selected_reference = date.fromisoformat(selected_day)
            year, month = selected_reference.year, selected_reference.month
        else:
            year = int(request.args.get("year", today.year))
            month = int(request.args.get("month", today.month))
        first_day = date(year, month, 1)
    except (ValueError, TypeError):
        first_day = date(today.year, today.month, 1)
        year, month = first_day.year, first_day.month
    previous_month = date(year - (month == 1), 12 if month == 1 else month - 1, 1)
    next_month = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    month_last = date(year, month, pycalendar.monthrange(year, month)[1])
    month_weeks = pycalendar.Calendar(firstweekday=0).monthdatescalendar(year, month)
    habits_list = Habit.query.filter_by(user_id=current_user.id, active=True).order_by(Habit.created_at.asc(), Habit.id.asc()).all()
    logs = HabitLog.query.filter(HabitLog.user_id == current_user.id,
                                 HabitLog.day >= first_day, HabitLog.day <= month_last).all()
    logs_by_habit = {}
    for log in logs:
        logs_by_habit.setdefault(log.habit_id, {})[log.day] = log
    habit_cards = []
    for habit in habits_list:
        start_day = habit.start_date or (habit.created_at.date() if habit.created_at else today)
        habit_log_map = logs_by_habit.get(habit.id, {})
        weeks = []
        for week in month_weeks:
            cells = []
            for current_day in week:
                in_month = current_day.month == month
                in_period = in_month and current_day >= start_day and (habit.end_date is None or current_day <= habit.end_date)
                log = habit_log_map.get(current_day) if in_period else None
                cells.append({"day": current_day, "in_month": in_month, "in_period": in_period,
                              "done": bool(log and log.status == "done")})
            weeks.append(cells)
        done_count = sum(1 for log in habit_log_map.values() if log.status == "done")
        habit_cards.append({"habit": habit, "weeks": weeks, "done_count": done_count,
                            "start_day": start_day})
    return render_template("habits.html", habit_cards=habit_cards, day=today,
                           year=year, month=month, first_day=first_day,
                           previous_month=previous_month, next_month=next_month,
                           palette=palette, month_weeks=month_weeks)

@app.post("/habits/<int:habit_id>/log")
@login_required
def habit_log(habit_id):
    habit = owned(Habit, habit_id)
    try:
        day = date.fromisoformat(request.form.get("day", date.today().isoformat()))
    except ValueError:
        abort(400)
    status = request.form.get("status")
    if status not in {"done", "missed", "clear"}:
        abort(400)
    start_day = habit.start_date or (habit.created_at.date() if habit.created_at else day)
    if day < start_day or (habit.end_date and day > habit.end_date):
        abort(400)
    reason = request.form.get("reason", "").strip()
    if status == "missed" and not reason:
        flash("Add a short, honest reason when marking a habit missed.", "error")
        return redirect(url_for("habits", year=day.year, month=day.month))
    log = HabitLog.query.filter_by(user_id=current_user.id, habit_id=habit.id, day=day).first()
    if status == "clear":
        if log:
            db.session.delete(log)
        db.session.commit()
        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify(done=False)
        return redirect(url_for("habits", year=day.year, month=day.month))
    if log:
        log.status, log.reason, log.updated_at = status, reason, utcnow_naive()
    else:
        db.session.add(HabitLog(user_id=current_user.id, habit_id=habit.id, day=day,
                                status=status, reason=reason))
    db.session.commit()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify(done=status == "done")
    flash("Your habit record has been saved.", "success")
    return redirect(url_for("habits", year=day.year, month=day.month))

@app.post("/habits/<int:habit_id>/archive")
@login_required
def habit_archive(habit_id):
    habit = owned(Habit, habit_id)
    habit.active = False
    db.session.commit()
    return redirect(url_for("habits"))

@app.post("/habits/<int:habit_id>/edit")
@login_required
def habit_update(habit_id):
    habit = owned(Habit, habit_id)
    title = request.form.get("title", "").strip()
    color = request.form.get("color", "")
    try:
        start_date = date.fromisoformat(request.form.get("start_date", ""))
        end_value = request.form.get("end_date", "").strip()
        end_date = date.fromisoformat(end_value) if end_value else None
        year = int(request.form.get("year", date.today().year))
        month = int(request.form.get("month", date.today().month))
        date(year, month, 1)
    except (TypeError, ValueError):
        flash("Enter valid dates for this habit.", "error")
        return redirect(url_for("habits"))
    if not title or len(title) > 120 or (end_date and end_date < start_date) or color not in {
        "#edaa80", "#e68c8f", "#e69cba", "#b29ad5", "#8eacd6", "#79b8ae", "#d4bd69"
    }:
        flash("Check the habit name, dates, and color.", "error")
    else:
        habit.title = title
        habit.start_date = start_date
        habit.end_date = end_date
        habit.color = color
        db.session.commit()
        flash("Habit updated.", "success")
    return redirect(url_for("habits", year=year, month=month))

@app.post("/habit-logs/<int:log_id>/edit")
@login_required
def habit_log_edit(log_id):
    log = owned(HabitLog, log_id)
    status = request.form.get("status", "done")
    if status in {"done", "missed"}:
        log.status = status
        log.reason = request.form.get("reason", "").strip()[:1000]
        log.updated_at = utcnow_naive()
        db.session.commit()
        flash("Habit check-in updated.", "success")
    return redirect(url_for("calendar", year=log.day.year, month=log.day.month, day=log.day.isoformat()))

@app.route("/tasks", methods=["GET", "POST"])
@login_required
def tasks():
    day_arg = request.args.get("day")
    try:
        selected = date.fromisoformat(day_arg) if day_arg else date.today()
    except ValueError:
        selected = date.today()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            last_position = db.session.query(db.func.max(Task.position)).filter_by(
                user_id=current_user.id, day=selected).scalar()
            db.session.add(Task(user_id=current_user.id, title=title, day=selected,
                                position=(last_position if last_position is not None else -1) + 1))
            db.session.commit()
            flash("Task added to your day.", "success")
        return redirect(url_for("tasks", day=selected.isoformat()))
    items = Task.query.filter_by(user_id=current_user.id, day=selected).order_by(Task.position, Task.id.desc()).all()
    return render_template("tasks.html", tasks=items, day=selected)

@app.post("/tasks/<int:task_id>/toggle")
@login_required
def task_toggle(task_id):
    task = owned(Task, task_id)
    task.done = not task.done
    if not task.done:
        task.reason = ""
    db.session.commit()
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify(done=task.done)
    return redirect(request.referrer or url_for("tasks"))

@app.post("/tasks/reorder")
@login_required
def task_reorder():
    try:
        day = date.fromisoformat(request.args.get("day", ""))
    except ValueError:
        return jsonify(error="Invalid task date."), 400
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify(error="Invalid task order."), 400
    task_ids = payload.get("task_ids")
    if not isinstance(task_ids, list) or any(type(item) is not int for item in task_ids):
        return jsonify(error="Invalid task order."), 400
    items = Task.query.filter_by(user_id=current_user.id, day=day).all()
    by_id = {item.id: item for item in items}
    if len(task_ids) != len(items) or set(task_ids) != set(by_id):
        return jsonify(error="Task list changed. Refresh and try again."), 409
    for position, task_id in enumerate(task_ids):
        by_id[task_id].position = position
    db.session.commit()
    return jsonify(saved=True)

@app.post("/tasks/<int:task_id>/delete")
@login_required
def task_delete(task_id):
    task = owned(Task, task_id)
    db.session.delete(task)
    db.session.commit()
    return redirect(request.referrer or url_for("tasks"))

@app.post("/tasks/<int:task_id>/edit")
@login_required
def task_edit(task_id):
    task = owned(Task, task_id)
    title = request.form.get("title", "").strip()
    try:
        new_day = date.fromisoformat(request.form.get("day", ""))
    except ValueError:
        new_day = task.day
    if title:
        task.title = title[:180]
        old_day = task.day
        task.day = new_day
        if new_day != old_day:
            last_position = db.session.query(db.func.max(Task.position)).filter_by(
                user_id=current_user.id, day=new_day).scalar()
            task.position = (last_position if last_position is not None else -1) + 1
        db.session.commit()
        flash("Task updated.", "success")
    else:
        flash("Add a task title before saving.", "error")
    if request.form.get("source") == "tasks":
        return redirect(url_for("tasks", day=new_day.isoformat()))
    return redirect(url_for("calendar", year=new_day.year, month=new_day.month, day=new_day.isoformat()))

@app.route("/study", methods=["GET", "POST"])
@login_required
def study():
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()[:100]
        mode = request.form.get("mode", "stopwatch")
        active = StudySession.query.filter_by(user_id=current_user.id, status="running").first()
        paused = StudySession.query.filter_by(user_id=current_user.id, status="paused").order_by(StudySession.started_at.desc()).first()
        if not subject:
            flash("Add what you are focusing on first.", "error")
        elif mode not in {"stopwatch", "countdown"}:
            flash("Choose stopwatch or countdown.", "error")
        elif active:
            flash("Pause or finish your current session first.", "error")
        elif paused:
            flash("Resume or finish your paused session before starting a new one.", "error")
        else:
            duration_seconds = None
            if mode == "countdown":
                try:
                    hours = int(request.form.get("duration_hours", 0))
                    minutes = int(request.form.get("duration_minutes", 25))
                    seconds = int(request.form.get("duration_secs", 0))
                    duration_seconds = hours * 3600 + minutes * 60 + seconds
                    if hours < 0 or hours > 23 or minutes < 0 or minutes > 59 or seconds < 0 or seconds > 59 or duration_seconds < 1 or duration_seconds > 86400:
                        raise ValueError
                except (TypeError, ValueError):
                    flash("Choose a countdown between 1 second and 24 hours.", "error")
                    return redirect(url_for("study"))
            db.session.add(StudySession(user_id=current_user.id, subject=subject, mode=mode, duration_seconds=duration_seconds))
            db.session.commit()
            flash("Your focus session has started.", "success")
        return redirect(url_for("study"))

    now = utcnow_naive()
    focus_session = StudySession.query.filter_by(user_id=current_user.id, status="running").first()
    if focus_session and focus_session.mode == "countdown" and focus_session.duration_seconds is not None:
        elapsed = focus_session.seconds + max(0, int((now - focus_session.started_at).total_seconds()))
        if elapsed >= focus_session.duration_seconds:
            focus_session.seconds = focus_session.duration_seconds
            focus_session.status = "finished"
            focus_session.ended_at = now
            db.session.commit()
            focus_session = None
    if focus_session is None:
        focus_session = StudySession.query.filter_by(user_id=current_user.id, status="paused").order_by(StudySession.started_at.desc()).first()
    is_running = bool(focus_session and focus_session.status == "running")
    recent_sessions = StudySession.query.filter_by(user_id=current_user.id, status="finished").order_by(StudySession.ended_at.desc(), StudySession.id.desc()).limit(10).all()
    return render_template("study.html", focus_session=focus_session, is_running=is_running, now=now, utc=timezone.utc, recent_sessions=recent_sessions)

@app.post("/study/<int:session_id>/pause")
@login_required
def study_pause(session_id):
    session = owned(StudySession, session_id)
    if session.status == "running":
        _add_session_elapsed(session)
        if session.mode == "countdown" and session.duration_seconds is not None and session.seconds >= session.duration_seconds:
            session.status = "finished"
            session.ended_at = utcnow_naive()
        else:
            session.status = "paused"
        db.session.commit()
    return redirect(url_for("study"))

@app.post("/study/<int:session_id>/resume")
@login_required
def study_resume(session_id):
    session = owned(StudySession, session_id)
    if session.status == "paused":
        another = StudySession.query.filter_by(user_id=current_user.id, status="running").filter(StudySession.id != session.id).first()
        if another:
            flash("Pause or finish your current session before resuming another.", "error")
        elif session.mode == "countdown" and session.duration_seconds is not None and session.seconds >= session.duration_seconds:
            session.status = "finished"
            session.ended_at = utcnow_naive()
            db.session.commit()
        else:
            session.started_at = utcnow_naive()
            session.status = "running"
            db.session.commit()
    return redirect(url_for("study"))

@app.post("/study/<int:session_id>/finish")
@login_required
def study_finish(session_id):
    session = owned(StudySession, session_id)
    if session.status in {"running", "paused"}:
        _add_session_elapsed(session)
        session.status = "finished"
        session.ended_at = utcnow_naive()
        db.session.commit()
        flash("Focus session saved. Well done showing up.", "success")
    return redirect(url_for("study"))

@app.post("/study/<int:session_id>/delete")
@login_required
def study_delete(session_id):
    session = owned(StudySession, session_id)
    if session.status != "finished":
        abort(400)
    db.session.delete(session)
    db.session.commit()
    flash("Focus session removed from your history.", "success")
    return redirect(url_for("study"))

@app.route("/calendar", methods=["GET", "POST"])
@login_required
def calendar():
    today = date.today()
    try:
        year = int(request.args.get("year", today.year))
        month = int(request.args.get("month", today.month))
        first = date(year, month, 1)
    except (ValueError, TypeError):
        year, month, first = today.year, today.month, date(today.year, today.month, 1)
    next_month = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    prev_month = date(year - (month == 1), 12 if month == 1 else month - 1, 1)
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    cells = [start + timedelta(days=i) for i in range(42)]
    selected = None
    if request.args.get("closed") != "1" and request.args.get("day"):
        try:
            selected = date.fromisoformat(request.args["day"])
        except ValueError:
            selected = None
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if title:
            last_position = db.session.query(db.func.max(Task.position)).filter_by(
                user_id=current_user.id, day=selected).scalar()
            db.session.add(Task(user_id=current_user.id, title=title[:180], day=selected,
                                position=(last_position if last_position is not None else -1) + 1))
            db.session.commit()
            flash("Task added to your day.", "success")
        return redirect(url_for("calendar", year=selected.year, month=selected.month, day=selected.isoformat()))
    end = next_month - timedelta(days=1)
    tasks_by_day = {}
    for t in Task.query.filter(Task.user_id == current_user.id, Task.day >= start, Task.day <= end).order_by(Task.position, Task.id.desc()).all():
        tasks_by_day.setdefault(t.day, []).append(t)
    logs = HabitLog.query.filter(HabitLog.user_id == current_user.id, HabitLog.day >= start,
                                 HabitLog.day <= end).all()
    habits_by_day = {}
    for log in logs:
        habits_by_day.setdefault(log.day, []).append(log)
    done_days = {l.day for l in logs if l.status == "done"}
    study_sessions = StudySession.query.filter(StudySession.user_id == current_user.id,
                                               StudySession.started_at >= datetime.combine(start, datetime.min.time()),
                                               StudySession.started_at < datetime.combine(end + timedelta(days=1), datetime.min.time())).all()
    sessions_by_day = {}
    study_by_day = {}
    for s in study_sessions:
        session_day = s.started_at.date()
        sessions_by_day.setdefault(session_day, []).append(s)
        study_by_day[session_day] = study_by_day.get(session_day, 0) + study_session_seconds(s)
    selected_tasks = Task.query.filter_by(user_id=current_user.id, day=selected).order_by(Task.position, Task.id.desc()).all() if selected else []
    selected_sessions = sessions_by_day.get(selected, []) if selected else []
    habit_logs = HabitLog.query.filter_by(user_id=current_user.id, day=selected).order_by(HabitLog.id).all() if selected else []
    habit_names = {h.id: h.title for h in Habit.query.filter_by(user_id=current_user.id).all()}
    return render_template("calendar.html", year=year, month=month, first=first, cells=cells,
                           tasks_by_day=tasks_by_day, done_days=done_days, study_by_day=study_by_day,
                           sessions_by_day=sessions_by_day, selected=selected, selected_tasks=selected_tasks,
                           selected_sessions=selected_sessions, habit_logs=habit_logs, habit_names=habit_names,
                           habits_by_day=habits_by_day,
                           prev_month=prev_month, next_month=next_month)

@app.route("/reflections", methods=["GET", "POST"])
@login_required
def reflections():
    selected = request.args.get("day")
    try:
        day = date.fromisoformat(selected) if selected else date.today()
    except ValueError:
        day = date.today()
    reflection = Reflection.query.filter_by(user_id=current_user.id, day=day).first()
    if request.method == "POST":
        if not reflection:
            reflection = Reflection(user_id=current_user.id, day=day)
            db.session.add(reflection)
        reflection.went_well = request.form.get("went_well", "").strip()
        reflection.improve = request.form.get("improve", "").strip()
        reflection.mood = request.form.get("mood", "")
        db.session.commit()
        flash("Your page has been saved.", "success")
        return redirect(url_for("reflections", day=day.isoformat()))
    history = Reflection.query.filter_by(user_id=current_user.id).order_by(Reflection.day.desc()).limit(30).all()
    return render_template("reflections.html", day=day, reflection=reflection, history=history)

@app.route("/analytics")
@login_required
def analytics():
    today = date.today()
    month_start = today.replace(day=1)
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    sessions = StudySession.query.filter_by(user_id=current_user.id).all()
    habits = Habit.query.filter_by(user_id=current_user.id).all()
    logs = HabitLog.query.filter_by(user_id=current_user.id, status="done").all()
    total_study = sum(study_session_seconds(session) for session in sessions)
    month_tasks = [t for t in tasks if t.day >= month_start]
    return render_template("analytics.html", tasks=tasks, sessions=sessions, habits=habits, logs=logs,
                           total_study=total_study, month_tasks=month_tasks)


@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404

with app.app_context():
    db.create_all()
    habit_columns = {column["name"] for column in inspect(db.engine).get_columns("habit")}
    with db.engine.begin() as connection:
        if "start_date" not in habit_columns:
            connection.execute(text("ALTER TABLE habit ADD COLUMN start_date DATE"))
        if "end_date" not in habit_columns:
            connection.execute(text("ALTER TABLE habit ADD COLUMN end_date DATE"))
        if "weekly_target" not in habit_columns:
            connection.execute(text("ALTER TABLE habit ADD COLUMN weekly_target INTEGER NOT NULL DEFAULT 7"))
            connection.execute(text("UPDATE habit SET weekly_target = CASE schedule WHEN 'weekdays' THEN 5 WHEN 'weekly' THEN 3 ELSE 7 END"))
        if "color" not in habit_columns:
            connection.execute(text("ALTER TABLE habit ADD COLUMN color VARCHAR(16) NOT NULL DEFAULT '#e69cba'"))
        connection.execute(text("UPDATE habit SET start_date = date(created_at) WHERE start_date IS NULL"))
    task_columns = {column["name"] for column in inspect(db.engine).get_columns("task")}
    if "position" not in task_columns:
        with db.engine.begin() as connection:
            connection.execute(text("ALTER TABLE task ADD COLUMN position INTEGER NOT NULL DEFAULT 0"))
    existing_columns = {column["name"] for column in inspect(db.engine).get_columns("study_session")}
    with db.engine.begin() as connection:
        if "mode" not in existing_columns:
            connection.execute(text("ALTER TABLE study_session ADD COLUMN mode VARCHAR(20) NOT NULL DEFAULT 'stopwatch'"))
        if "duration_seconds" not in existing_columns:
            connection.execute(text("ALTER TABLE study_session ADD COLUMN duration_seconds INTEGER"))

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
