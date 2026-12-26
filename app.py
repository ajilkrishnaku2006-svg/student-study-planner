import sqlite3
from datetime import date, time, timedelta

from flask import Flask, render_template, request, redirect, url_for, flash, abort, session
from flask_wtf.csrf import CSRFProtect, CSRFError

from config import SECRET_KEY
from database import get_db, close_db, init_db
from auth import auth

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
csrf = CSRFProtect(app)
app.register_blueprint(auth)

app.teardown_appcontext(close_db)
init_db()

PRIORITIES = ["High", "Medium", "Low"]
STATUSES = ["Pending", "Completed"]


# ID of the logged-in user
def user_id():
    return session["user_id"]


# ---------- Dashboard ----------
@app.route("/")
def dashboard():
    db = get_db()
    today = date.today()
    today_text = today.isoformat()
    next_week = (today + timedelta(days=7)).isoformat()

    stats = db.execute("""
        SELECT COUNT(*) AS total,
               COALESCE(SUM(status = 'Pending'), 0) AS pending,
               COALESCE(SUM(status = 'Completed'), 0) AS completed
        FROM tasks WHERE user_id = ?
    """, (user_id(),)).fetchone()

    # Percentage of tasks completed
    progress = 0
    if stats["total"] > 0:
        progress = round(stats["completed"] * 100 / stats["total"])

    overdue = db.execute(
        "SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status = 'Pending' AND due_date < ?",
        (user_id(), today_text),
    ).fetchone()[0]

    today_tasks = db.execute(
        "SELECT title, status FROM tasks WHERE user_id = ? AND due_date = ? ORDER BY status DESC",
        (user_id(), today_text),
    ).fetchall()

    # Pending tasks due in the next 7 days
    upcoming = db.execute(
        """SELECT title, due_date FROM tasks
           WHERE user_id = ? AND status = 'Pending' AND due_date > ? AND due_date <= ?
           ORDER BY due_date""",
        (user_id(), today_text, next_week),
    ).fetchall()

    recent = db.execute(
        "SELECT title, created_at, updated_at FROM tasks WHERE user_id = ? ORDER BY updated_at DESC LIMIT 5",
        (user_id(),),
    ).fetchall()

    return render_template(
        "dashboard.html",
        stats=stats,
        progress=progress,
        overdue=overdue,
        today_tasks=today_tasks,
        upcoming=upcoming,
        recent=recent,
    )


# ---------- Tasks ----------
def get_subjects():
    return get_db().execute(
        "SELECT id, name FROM subjects WHERE user_id = ? ORDER BY name", (user_id(),)
    ).fetchall()


# Only returns the task if it belongs to this user
def get_task(task_id):
    task = get_db().execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id())
    ).fetchone()
    if task is None:
        abort(404)
    return task


# Read the form and check it
def read_task_form():
    data = {
        "title": request.form.get("title", "").strip(),
        "description": request.form.get("description", "").strip(),
        "subject_id": request.form.get("subject_id", type=int),
        "due_date": request.form.get("due_date", ""),
        "priority": request.form.get("priority", ""),
    }
    error = None

    if not data["title"]:
        error = "Please enter a task title."
    elif len(data["title"]) > 150 or len(data["description"]) > 1000:
        error = "The title or description is too long."
    elif data["priority"] not in PRIORITIES:
        error = "Please choose a priority."
    elif data["subject_id"] is not None and data["subject_id"] not in [s["id"] for s in get_subjects()]:
        error = "That subject no longer exists."
    else:
        try:
            data["due_date"] = date.fromisoformat(data["due_date"]).isoformat()
        except ValueError:
            error = "Please choose a valid due date."

    return data, error


@app.route("/tasks")
def tasks():
    # Read the search and filter choices from the URL
    filters = {
        "q": request.args.get("q", "").strip(),
        "subject": request.args.get("subject", type=int),
        "priority": request.args.get("priority", ""),
        "status": request.args.get("status", ""),
        "sort": request.args.get("sort", "soonest"),
    }

    query = """
        SELECT tasks.*, subjects.name AS subject_name
        FROM tasks
        LEFT JOIN subjects ON subjects.id = tasks.subject_id
        WHERE tasks.user_id = ?
    """
    values = [user_id()]

    if filters["q"]:
        query += " AND tasks.title LIKE ?"
        values.append("%" + filters["q"] + "%")
    if filters["subject"] is not None:
        query += " AND tasks.subject_id = ?"
        values.append(filters["subject"])
    if filters["priority"] in PRIORITIES:
        query += " AND tasks.priority = ?"
        values.append(filters["priority"])
    if filters["status"] in STATUSES:
        query += " AND tasks.status = ?"
        values.append(filters["status"])

    # Only these two fixed values can be added to the query
    order = "DESC" if filters["sort"] == "latest" else "ASC"
    query += " ORDER BY tasks.due_date " + order

    rows = get_db().execute(query, values).fetchall()
    return render_template("tasks.html", tasks=rows, filters=filters, subjects=get_subjects())


@app.route("/tasks/add", methods=["GET", "POST"])
def add_task():
    task = {}
    if request.method == "POST":
        task, error = read_task_form()
        if error:
            flash(error, "danger")
        else:
            db = get_db()
            db.execute(
                "INSERT INTO tasks (user_id, title, description, subject_id, due_date, priority) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id(), task["title"], task["description"], task["subject_id"], task["due_date"], task["priority"]),
            )
            db.commit()
            flash("Task added.", "success")
            return redirect(url_for("tasks"))
    return render_template("add_task.html", task=task, subjects=get_subjects())


@app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
def edit_task(task_id):
    task = get_task(task_id)
    if request.method == "POST":
        task, error = read_task_form()
        if error:
            flash(error, "danger")
        else:
            db = get_db()
            db.execute(
                """UPDATE tasks SET title = ?, description = ?, subject_id = ?, due_date = ?,
                   priority = ?, updated_at = datetime('now', 'localtime') WHERE id = ?""",
                (task["title"], task["description"], task["subject_id"], task["due_date"], task["priority"], task_id),
            )
            db.commit()
            flash("Task updated.", "success")
            return redirect(url_for("tasks"))
    return render_template("edit_task.html", task=task, subjects=get_subjects())


@app.route("/tasks/<int:task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    get_task(task_id)
    db = get_db()
    db.execute(
        """UPDATE tasks SET status = CASE status WHEN 'Pending' THEN 'Completed' ELSE 'Pending' END,
           updated_at = datetime('now', 'localtime') WHERE id = ?""",
        (task_id,),
    )
    db.commit()
    flash("Task status changed.", "success")
    return redirect(url_for("tasks"))


@app.route("/tasks/<int:task_id>/delete", methods=["POST"])
def delete_task(task_id):
    get_task(task_id)
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("tasks"))


# ---------- Study Planner ----------
def get_session(session_id):
    item = get_db().execute(
        "SELECT * FROM study_sessions WHERE id = ? AND user_id = ?", (session_id, user_id())
    ).fetchone()
    if item is None:
        abort(404)
    return item


def read_session_form():
    data = {
        "subject_id": request.form.get("subject_id", type=int),
        "topic": request.form.get("topic", "").strip(),
        "study_date": request.form.get("study_date", ""),
        "start_time": request.form.get("start_time", ""),
        "end_time": request.form.get("end_time", ""),
    }
    error = None

    if data["subject_id"] not in [s["id"] for s in get_subjects()]:
        error = "Please select a subject."
    elif not data["topic"] or len(data["topic"]) > 150:
        error = "Please enter a topic of up to 150 characters."
    else:
        try:
            data["study_date"] = date.fromisoformat(data["study_date"]).isoformat()
            start = time.fromisoformat(data["start_time"])
            end = time.fromisoformat(data["end_time"])
            data["start_time"] = start.strftime("%H:%M")
            data["end_time"] = end.strftime("%H:%M")
            if data["end_time"] <= data["start_time"]:
                error = "End time must be after start time."
        except ValueError:
            error = "Please enter a valid date and time."

    return data, error


@app.route("/planner", methods=["GET", "POST"])
def study_planner():
    item = {}
    if request.method == "POST":
        item, error = read_session_form()
        if error:
            flash(error, "danger")
        else:
            db = get_db()
            db.execute(
                "INSERT INTO study_sessions (user_id, subject_id, topic, study_date, start_time, end_time) VALUES (?, ?, ?, ?, ?, ?)",
                (user_id(), item["subject_id"], item["topic"], item["study_date"], item["start_time"], item["end_time"]),
            )
            db.commit()
            flash("Study session added.", "success")
            return redirect(url_for("study_planner"))

    rows = get_db().execute("""
        SELECT study_sessions.*, subjects.name AS subject_name
        FROM study_sessions
        LEFT JOIN subjects ON subjects.id = study_sessions.subject_id
        WHERE study_sessions.user_id = ?
        ORDER BY study_date, start_time
    """, (user_id(),)).fetchall()

    today = date.today().isoformat()
    upcoming = [row for row in rows if row["study_date"] >= today]
    past = [row for row in rows if row["study_date"] < today]
    return render_template("study_planner.html", item=item, subjects=get_subjects(), upcoming=upcoming, past=past)


@app.route("/planner/<int:session_id>/edit", methods=["GET", "POST"])
def edit_session(session_id):
    item = get_session(session_id)
    if request.method == "POST":
        item, error = read_session_form()
        if error:
            flash(error, "danger")
        else:
            db = get_db()
            db.execute(
                """UPDATE study_sessions SET subject_id = ?, topic = ?, study_date = ?,
                   start_time = ?, end_time = ? WHERE id = ?""",
                (item["subject_id"], item["topic"], item["study_date"], item["start_time"], item["end_time"], session_id),
            )
            db.commit()
            flash("Study session updated.", "success")
            return redirect(url_for("study_planner"))
    return render_template("edit_session.html", item=item, subjects=get_subjects())


@app.route("/planner/<int:session_id>/delete", methods=["POST"])
def delete_session(session_id):
    get_session(session_id)
    db = get_db()
    db.execute("DELETE FROM study_sessions WHERE id = ?", (session_id,))
    db.commit()
    flash("Study session deleted.", "success")
    return redirect(url_for("study_planner"))


# ---------- Subjects ----------
@app.route("/subjects")
def subjects():
    db = get_db()
    rows = db.execute("""
        SELECT subjects.id, subjects.name, COUNT(tasks.id) AS task_count
        FROM subjects
        LEFT JOIN tasks ON tasks.subject_id = subjects.id
        WHERE subjects.user_id = ?
        GROUP BY subjects.id
        ORDER BY subjects.name
    """, (user_id(),)).fetchall()
    return render_template("subjects.html", subjects=rows)


# Check the name typed by the user
def valid_subject_name(name):
    if not name:
        flash("Please enter a subject name.", "danger")
        return False
    if len(name) > 100:
        flash("Subject name is too long.", "danger")
        return False
    return True


@app.route("/subjects/add", methods=["POST"])
def add_subject():
    name = request.form.get("name", "").strip()
    if valid_subject_name(name):
        try:
            db = get_db()
            db.execute("INSERT INTO subjects (user_id, name) VALUES (?, ?)", (user_id(), name))
            db.commit()
            flash("Subject added.", "success")
        except sqlite3.IntegrityError:
            flash("That subject already exists.", "danger")
    return redirect(url_for("subjects"))


@app.route("/subjects/<int:subject_id>/edit", methods=["POST"])
def edit_subject(subject_id):
    name = request.form.get("name", "").strip()
    if valid_subject_name(name):
        try:
            db = get_db()
            result = db.execute(
                "UPDATE subjects SET name = ? WHERE id = ? AND user_id = ?", (name, subject_id, user_id())
            )
            db.commit()
            if result.rowcount == 0:
                abort(404)
            flash("Subject updated.", "success")
        except sqlite3.IntegrityError:
            flash("That subject already exists.", "danger")
    return redirect(url_for("subjects"))


@app.route("/subjects/<int:subject_id>/delete", methods=["POST"])
def delete_subject(subject_id):
    db = get_db()
    result = db.execute("DELETE FROM subjects WHERE id = ? AND user_id = ?", (subject_id, user_id()))
    db.commit()
    if result.rowcount == 0:
        abort(404)
    flash("Subject deleted.", "success")
    return redirect(url_for("subjects"))


# ---------- Errors ----------
@app.errorhandler(404)
def page_not_found(error):
    return render_template("error.html", message="Page not found."), 404


@app.errorhandler(CSRFError)
def csrf_error(error):
    message = "The form expired. Go back, refresh the page and try again."
    return render_template("error.html", message=message), 400


if __name__ == "__main__":
    app.run(debug=True)