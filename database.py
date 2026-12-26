import sqlite3
from flask import g
from config import DATABASE, SCHEMA


# Open one connection for each request
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # lets us use column names
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


# Close the connection when the request ends
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# Create the tables if they don't exist
def init_db():
    db = sqlite3.connect(DATABASE)
    with open(SCHEMA, encoding="utf-8") as file:
        db.executescript(file.read())
    db.close()