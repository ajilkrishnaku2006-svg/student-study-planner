import sqlite3

from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_wtf.csrf import CSRFProtect, CSRFError

from config import SECRET_KEY
from database import get_db, close_db, init_db

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
csrf = CSRFProtect(app)

app.teardown_appcontext(close_db)
init_db()


# ---------- Dashboard ----------
@app.route("/")
def dashboard():
    db = get_db()
    subject_count = db.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
    task_count = db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    return render_template("dashboard.html", subject_count=subject_count, task_count=task_count)


# ---------- Subjects ----------
@app.route("/subjects")
def subjects():
    db = get_db()
    rows = db.execute("""
        SELECT subjects.id, subjects.name, COUNT(tasks.id) AS task_count
        FROM subjects
        LEFT JOIN tasks ON tasks.subject_id = subjects.id
        GROUP BY subjects.id
        ORDER BY subjects.name
    """).fetchall()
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
            db.execute("INSERT INTO subjects (name) VALUES (?)", (name,))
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
            result = db.execute("UPDATE subjects SET name = ? WHERE id = ?", (name, subject_id))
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
    result = db.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))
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