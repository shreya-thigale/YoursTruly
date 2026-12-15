import os
from datetime import datetime, date, timedelta
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, render_template, redirect, url_for, request, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()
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
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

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
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Habit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    schedule = db.Column(db.String(20), default="daily")
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class HabitLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    habit_id = db.Column(db.Integer, db.ForeignKey("habit.id"), nullable=False)
    day = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)  # done / missed
    reason = db.Column(db.Text, default="")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("habit_id", "day", name="habit_day_unique"),)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    goal_id = db.Column(db.Integer, db.ForeignKey("goal.id"), nullable=True)
    title = db.Column(db.String(180), nullable=False)
    day = db.Column(db.Date, nullable=False, default=date.today)
    priority = db.Column(db.String(20), default="normal")
    done = db.Column(db.Boolean, default=False)
    reason = db.Column(db.Text, default="")

class StudySession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    subject = db.Column(db.String(100), nullable=False)
    started_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime, nullable=True)
    seconds = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="running")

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

@app.context_processor
def inject_globals():
    return {"today": date.today(), "current_year": date.today().year}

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
    tasks = Task.query.filter_by(user_id=current_user.id, day=today).order_by(Task.done, Task.id.desc()).all()
    goals = Goal.query.filter_by(user_id=current_user.id, period="yearly").order_by(Goal.created_at.desc()).limit(4).all()
    habits = Habit.query.filter_by(user_id=current_user.id, active=True).all()
    logs = {x.habit_id: x for x in HabitLog.query.filter_by(user_id=current_user.id, day=today).all()}
    total_seconds = sum(s.seconds for s in StudySession.query.filter_by(user_id=current_user.id).all())
    running = StudySession.query.filter_by(user_id=current_user.id, status="running").first()
    done_count = sum(1 for t in tasks if t.done)
    pct = round(done_count / len(tasks) * 100) if tasks else 0
    return render_template("dashboard.html", tasks=tasks, goals=goals, habits=habits, logs=logs,
                           study_seconds=total_seconds, running=running, pct=pct, done_count=done_count)

@app.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        period = request.form.get("period", "yearly")
        if not title or period not in {"yearly", "monthly", "weekly", "daily"}:
            flash("Please enter a goal and choose a valid time frame.", "error")
        else:
            due = request.form.get("due_date")
            parent_id = request.form.get("parent_id") or None
            if parent_id:
                parent = owned(Goal, int(parent_id))
            goal = Goal(user_id=current_user.id, title=title,
                        description=request.form.get("description", "").strip(),
                        period=period, category=request.form.get("category", "Personal"),
                        target=float(request.form["target"]) if request.form.get("target") else None,
                        unit=request.form.get("unit", "").strip(),
                        due_date=date.fromisoformat(due) if due else None,
                        parent_id=int(parent_id) if parent_id else None)
            db.session.add(goal)
            db.session.commit()
            flash("A new goal has been planted.", "success")
        return redirect(url_for("goals"))
    period = request.args.get("period", "yearly")
    if period not in {"yearly", "monthly", "weekly", "daily"}:
        period = "yearly"
    all_goals = Goal.query.filter_by(user_id=current_user.id).order_by(Goal.due_date.asc()).all()
    return render_template("goals.html", goals=[g for g in all_goals if g.period == period],
                           all_goals=all_goals, period=period)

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
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        schedule = request.form.get("schedule", "daily")
        if title and schedule in {"daily", "weekdays", "weekly"}:
            db.session.add(Habit(user_id=current_user.id, title=title, schedule=schedule))
            db.session.commit()
            flash("Habit added. Small steps count.", "success")
        else:
            flash("Please enter a habit name and a valid schedule.", "error")
        return redirect(url_for("habits"))

    today = date.today()
    try:
        year = max(2000, min(2100, int(request.args.get("year", today.year))))
        month = max(1, min(12, int(request.args.get("month", today.month))))
        selected_day = date.fromisoformat(request.args.get("day", today.isoformat()))
    except (ValueError, TypeError):
        year, month, selected_day = today.year, today.month, today
    habits_list = Habit.query.filter_by(user_id=current_user.id, active=True).order_by(Habit.created_at.asc()).all()
    try:
        selected_id = int(request.args.get("habit", habits_list[0].id if habits_list else 0))
    except (ValueError, TypeError):
        selected_id = habits_list[0].id if habits_list else 0
    selected_habit = next((h for h in habits_list if h.id == selected_id), habits_list[0] if habits_list else None)
    selected_log = None
    heatmap_weeks, month_cells, log_by_date = [], [], {}
    current_streak = longest_streak = total_done = 0
    if selected_habit:
        all_logs = HabitLog.query.filter_by(user_id=current_user.id, habit_id=selected_habit.id).order_by(HabitLog.day.asc()).all()
        log_by_date = {entry.day: entry for entry in all_logs}
        done_dates = {entry.day for entry in all_logs if entry.status == "done"}
        total_done = len(done_dates)
        run = 0
        previous = None
        for completed_day in sorted(done_dates):
            run = run + 1 if previous and completed_day == previous + timedelta(days=1) else 1
            longest_streak = max(longest_streak, run)
            previous = completed_day
        if selected_habit.schedule == "weekly":
            completed_weeks = {(d.isocalendar().year, d.isocalendar().week) for d in done_dates}
            current_week = today.isocalendar()[:2]
            previous_week = (today - timedelta(days=7)).isocalendar()[:2]
            cursor_week = current_week if current_week in completed_weeks else previous_week
            while cursor_week in completed_weeks:
                current_streak += 1
                week_anchor = date.fromisocalendar(cursor_week[0], cursor_week[1], 1) - timedelta(days=7)
                cursor_week = week_anchor.isocalendar()[:2]
            longest_streak = 0
            run_weeks = 0
            previous_week = None
            for week_key in sorted(completed_weeks):
                week_date = date.fromisocalendar(week_key[0], week_key[1], 1)
                if previous_week and week_date - previous_week == timedelta(days=7):
                    run_weeks += 1
                else:
                    run_weeks = 1
                longest_streak = max(longest_streak, run_weeks)
                previous_week = week_date
        elif selected_habit.schedule == "weekdays":
            weekday_dates = sorted(d for d in done_dates if d.weekday() < 5)
            run_days = 0
            previous_day = None
            for completed_day in weekday_dates:
                if previous_day:
                    gap = (completed_day - previous_day).days
                    run_days = run_days + 1 if gap == 1 or (gap == 3 and previous_day.weekday() == 4) else 1
                else:
                    run_days = 1
                longest_streak = max(longest_streak, run_days)
                previous_day = completed_day
            cursor = today if today.weekday() < 5 else today - timedelta(days=(today.weekday() - 4))
            if cursor not in done_dates:
                cursor -= timedelta(days=1 if cursor.weekday() > 0 else 3)
            while cursor.weekday() < 5 and cursor in done_dates:
                current_streak += 1
                cursor -= timedelta(days=1 if cursor.weekday() > 0 else 3)
        else:
            cursor = today if today in done_dates else today - timedelta(days=1)
            while cursor in done_dates:
                current_streak += 1
                cursor -= timedelta(days=1)
        first_day, last_day = date(year, 1, 1), date(year, 12, 31)
        cursor = first_day - timedelta(days=first_day.weekday())
        heat_end = last_day + timedelta(days=6-last_day.weekday())
        while cursor <= heat_end:
            heatmap_weeks.append([cursor + timedelta(days=i) for i in range(7)])
            cursor += timedelta(days=7)
        month_first = date(year, month, 1)
        month_start = month_first - timedelta(days=(month_first.weekday()+1) % 7)
        month_cells = [month_start + timedelta(days=i) for i in range(42)]
        selected_log = log_by_date.get(selected_day)
    history = HabitLog.query.filter_by(user_id=current_user.id).order_by(HabitLog.day.desc(), HabitLog.updated_at.desc()).limit(30).all()
    return render_template("habits.html", habits=habits_list, selected_habit=selected_habit,
        selected_day=selected_day, selected_log=selected_log, year=year, month=month, today=today,
        heatmap_weeks=heatmap_weeks, month_cells=month_cells, log_by_date=log_by_date,
        current_streak=current_streak, longest_streak=longest_streak, total_done=total_done, history=history)

@app.post("/habits/<int:habit_id>/log")
@login_required
def habit_log(habit_id):
    habit = owned(Habit, habit_id)
    try:
        day = date.fromisoformat(request.form.get("day", date.today().isoformat()))
    except ValueError:
        abort(400)
    if day > date.today():
        flash("Future dates cannot be checked in yet.", "error")
        return redirect(url_for("habits", day=day.isoformat()))
    status = request.form.get("status")
    if status not in {"done", "missed"}:
        abort(400)
    reason = request.form.get("reason", "").strip()
    if status == "missed" and not reason:
        flash("Add a short, honest reason when marking a habit missed.", "error")
        return redirect(url_for("habits", day=day.isoformat()))
    log = HabitLog.query.filter_by(user_id=current_user.id, habit_id=habit.id, day=day).first()
    if log:
        log.status, log.reason, log.updated_at = status, reason, datetime.utcnow()
    else:
        db.session.add(HabitLog(user_id=current_user.id, habit_id=habit.id, day=day,
                                status=status, reason=reason))
    db.session.commit()
    flash("Your habit record has been saved.", "success")
    return redirect(url_for("habits", day=day.isoformat()))

@app.post("/habits/<int:habit_id>/archive")
@login_required
def habit_archive(habit_id):
    habit = owned(Habit, habit_id)
    habit.active = False
    db.session.commit()
    return redirect(url_for("habits"))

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
            db.session.add(Task(user_id=current_user.id, title=title, day=selected,
                                priority=request.form.get("priority", "normal")))
            db.session.commit()
            flash("Task added to your day.", "success")
        return redirect(url_for("tasks", day=selected.isoformat()))
    items = Task.query.filter_by(user_id=current_user.id, day=selected).order_by(Task.done, Task.id.desc()).all()
    return render_template("tasks.html", tasks=items, day=selected)

@app.post("/tasks/<int:task_id>/toggle")
@login_required
def task_toggle(task_id):
    task = owned(Task, task_id)
    task.done = not task.done
    if not task.done:
        task.reason = ""
    db.session.commit()
    return redirect(request.referrer or url_for("tasks"))

@app.post("/tasks/<int:task_id>/reason")
@login_required
def task_reason(task_id):
    task = owned(Task, task_id)
    reason = request.form.get("reason", "").strip()
    if not reason:
        flash("Please add a reason before saving.", "error")
    else:
        task.done = False
        task.reason = reason
        db.session.commit()
        flash("Reflection saved. Tomorrow is a fresh page.", "success")
    return redirect(request.referrer or url_for("tasks"))

@app.post("/tasks/<int:task_id>/delete")
@login_required
def task_delete(task_id):
    task = owned(Task, task_id)
    db.session.delete(task)
    db.session.commit()
    return redirect(request.referrer or url_for("tasks"))

@app.route("/study", methods=["GET", "POST"])
@login_required
def study():
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        if subject:
            active = StudySession.query.filter_by(user_id=current_user.id, status="running").first()
            if active:
                flash("Pause or finish your current session first.", "error")
            else:
                db.session.add(StudySession(user_id=current_user.id, subject=subject))
                db.session.commit()
                flash("Timer started. Focus on one thing at a time.", "success")
        return redirect(url_for("study"))
    sessions = StudySession.query.filter_by(user_id=current_user.id).order_by(StudySession.started_at.desc()).limit(30).all()
    running = StudySession.query.filter_by(user_id=current_user.id, status="running").first()
    return render_template("study.html", sessions=sessions, running=running)

@app.post("/study/<int:session_id>/pause")
@login_required
def study_pause(session_id):
    s = owned(StudySession, session_id)
    if s.status == "running":
        s.seconds += max(0, int((datetime.utcnow() - s.started_at).total_seconds()))
        s.status = "paused"
        db.session.commit()
    return redirect(url_for("study"))

@app.post("/study/<int:session_id>/resume")
@login_required
def study_resume(session_id):
    s = owned(StudySession, session_id)
    if s.status == "paused":
        s.started_at = datetime.utcnow()
        s.status = "running"
        db.session.commit()
    return redirect(url_for("study"))

@app.post("/study/<int:session_id>/finish")
@login_required
def study_finish(session_id):
    s = owned(StudySession, session_id)
    if s.status == "running":
        s.seconds += max(0, int((datetime.utcnow() - s.started_at).total_seconds()))
    s.status = "finished"
    s.ended_at = datetime.utcnow()
    db.session.commit()
    flash("Study session saved. Well done showing up.", "success")
    return redirect(url_for("study"))

@app.route("/calendar")
@login_required
def calendar():
    today = date.today()
    try:
        year = max(2000, min(2100, int(request.args.get("year", today.year))))
        month = max(1, min(12, int(request.args.get("month", today.month))))
        first = date(year, month, 1)
        selected_day = date.fromisoformat(request.args.get("day", today.isoformat()))
    except (ValueError, TypeError):
        year, month, first, selected_day = today.year, today.month, date(today.year, today.month, 1), today
    next_month = date(year + (month == 12), 1 if month == 12 else month + 1, 1)
    prev_month = date(year - (month == 1), 12 if month == 1 else month - 1, 1)
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    cells = [start + timedelta(days=i) for i in range(42)]
    if selected_day not in cells:
        selected_day = first
    end = next_month - timedelta(days=1)

    day_details = {d: {"tasks": [], "habits": [], "sessions": [], "study_seconds": 0, "goals": [], "reflection": None}
                   for d in cells}
    tasks = Task.query.filter(Task.user_id == current_user.id, Task.day >= start, Task.day <= cells[-1]).all()
    for task in tasks:
        day_details[task.day]["tasks"].append(task)

    habit_logs = HabitLog.query.filter(HabitLog.user_id == current_user.id,
                                       HabitLog.day >= start, HabitLog.day <= cells[-1]).all()
    habits_by_id = {h.id: h for h in Habit.query.filter_by(user_id=current_user.id).all()}
    for log in habit_logs:
        log.habit_title = habits_by_id[log.habit_id].title if log.habit_id in habits_by_id else "Archived habit"
        day_details[log.day]["habits"].append(log)

    sessions = StudySession.query.filter(StudySession.user_id == current_user.id).all()
    now = datetime.utcnow()
    for session in sessions:
        session_day = session.started_at.date()
        if session_day in day_details:
            elapsed = session.seconds + (max(0, int((now - session.started_at).total_seconds())) if session.status == "running" else 0)
            day_details[session_day]["sessions"].append(session)
            day_details[session_day]["study_seconds"] += elapsed

    goals = Goal.query.filter(Goal.user_id == current_user.id, Goal.due_date >= start, Goal.due_date <= cells[-1]).all()
    for goal in goals:
        day_details[goal.due_date]["goals"].append(goal)

    reflections = Reflection.query.filter(Reflection.user_id == current_user.id,
                                           Reflection.day >= start, Reflection.day <= cells[-1]).all()
    for reflection in reflections:
        day_details[reflection.day]["reflection"] = reflection

    selected_details = day_details.get(selected_day, {"tasks": [], "habits": [], "sessions": [], "study_seconds": 0, "goals": [], "reflection": None})
    return render_template("calendar.html", year=year, month=month, first=first, cells=cells,
                           day_details=day_details, selected_day=selected_day, selected_details=selected_details,
                           today=today, prev_month=prev_month, next_month=next_month)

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
    total_study = sum(s.seconds + (int((datetime.utcnow()-s.started_at).total_seconds()) if s.status == "running" else 0) for s in sessions)
    month_tasks = [t for t in tasks if t.day >= month_start]
    return render_template("analytics.html", tasks=tasks, sessions=sessions, habits=habits, logs=logs,
                           total_study=total_study, month_tasks=month_tasks)

@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        theme = request.form.get("theme", "lavender")
        if theme not in {"lavender", "starry", "citrus", "rose"}:
            theme = "lavender"
        current_user.theme = theme
        current_user.name = request.form.get("name", current_user.name).strip()[:80] or current_user.name
        db.session.commit()
        flash("Your space has been personalized.", "success")
        return redirect(url_for("settings"))
    return render_template("settings.html")

@app.errorhandler(404)
def not_found(error):
    return render_template("404.html"), 404

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
