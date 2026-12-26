from flask import Flask
from flask_wtf.csrf import CSRFProtect

from config import SECRET_KEY
from database import get_db, close_db, init_db

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
csrf = CSRFProtect(app)

app.teardown_appcontext(close_db)
init_db()


@app.route("/")
def dashboard():
    db = get_db()
    subjects = db.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
    tasks = db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
    return f"<h1>Student Study Planner</h1><p>Subjects: {subjects} | Tasks: {tasks}</p>"


if __name__ == "__main__":
    app.run(debug=True)