# Student Task & Study Planner

A simple web app that helps students manage assignments and plan study sessions.

## Features
- Dashboard with task counts, progress, deadlines and recent activity
- Add, edit, delete and complete tasks
- Search, filter and sort tasks
- Manage subjects
- Schedule study sessions
- Works on desktop and mobile screens
- Register and log in, with separate data for each user.

## Technologies Used
Python, Flask, SQLite, HTML, CSS, JavaScript, Bootstrap 5

## Folder Structure
```
student-study-planner/
├── app.py              # routes and logic
├── config.py           # settings
├── database.py         # database connection
├── database.sql        # table definitions
├── requirements.txt
├── .env.example
├── templates/          # HTML pages
├── static/             # CSS and JavaScript
└── screenshots/
```

## Installation (Windows)
```
git clone https://github.com/ajilkrishnaku2006-svg/student-study-planner.git
cd student-study-planner
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
```
Open `.env` and replace the sample value with a random secret key:
```
python -c "import secrets; print(secrets.token_hex(32))"
```

## Database Setup
No database server is needed. The app creates `planner.db` from `database.sql` when it first starts.

## How to Run
```
python app.py
```
Open http://127.0.0.1:5000 in your browser.

## Screenshots
![Dashboard](screenshots/dashboard.png)
![Tasks](screenshots/tasks.png)
![Study Planner](screenshots/planner.png)
![Subjects](screenshots/subjects.png)
![Login](screenshots/login.png)

## Future Improvements
- Deadline reminders
- Calendar view
- Progress charts