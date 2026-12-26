import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

SECRET_KEY = os.getenv("SECRET_KEY")
DATABASE = os.path.join(BASE_DIR, "planner.db")
SCHEMA = os.path.join(BASE_DIR, "database.sql")

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing. Check your .env file.")