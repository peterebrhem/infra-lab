import os
import socket

import psycopg
from flask import Flask, jsonify, request

app = Flask(__name__)
DATABASE_URL = os.environ["DATABASE_URL"]
APP_VERSION = os.environ.get("APP_VERSION", "dev")
HOSTNAME = socket.gethostname()


def db():
    return psycopg.connect(DATABASE_URL, connect_timeout=3)


@app.get("/")
def index():
    return jsonify(message="Hello from the lab", served_by=HOSTNAME, version=APP_VERSION)


@app.get("/health")
def health():
    try:
        with db() as conn:
            conn.execute("SELECT 1")
        return jsonify(status="ok", served_by=HOSTNAME)
    except Exception as exc:
        return jsonify(status="error", served_by=HOSTNAME, error=str(exc)), 503


@app.get("/notes")
def list_notes():
    with db() as conn:
        rows = conn.execute(
            "SELECT id, text, created FROM notes ORDER BY id DESC LIMIT 50"
        ).fetchall()
    return jsonify(
        served_by=HOSTNAME,
        notes=[{"id": r[0], "text": r[1], "created": r[2].isoformat()} for r in rows],
    )


@app.post("/notes")
def add_note():
    text = (request.get_json(silent=True) or {}).get("text", "").strip()
    if not text:
        return jsonify(error="text is required"), 400
    with db() as conn:
        note_id = conn.execute(
            "INSERT INTO notes (text) VALUES (%s) RETURNING id", (text,)
        ).fetchone()[0]
    return jsonify(id=note_id, served_by=HOSTNAME), 201
