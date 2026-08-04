"""
Simple URL Shortener
---------------------
Flask backend + SQLite database + basic frontend.

Endpoints:
  POST /api/shorten      -> accepts {"url": "..."} and returns a short code
  GET  /<short_code>     -> redirects to the original long URL
  GET  /api/urls         -> lists all shortened URLs (helper/debug endpoint)
  GET  /                 -> basic frontend to create + view short URLs
"""

import re
import sqlite3
import string
import random
from datetime import datetime

from flask import Flask, request, jsonify, redirect, render_template, g, abort

DATABASE = "shortener.db"
SHORT_CODE_LENGTH = 6
SHORT_CODE_ALPHABET = string.ascii_letters + string.digits

app = Flask(__name__)


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------
def get_db():
    """Open a new database connection for this request if one doesn't exist."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the urls table if it doesn't already exist."""
    conn = sqlite3.connect(DATABASE)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            short_code TEXT UNIQUE NOT NULL,
            original_url TEXT NOT NULL,
            created_at TEXT NOT NULL,
            clicks INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
URL_REGEX = re.compile(
    r"^(https?://)"                       # http:// or https://
    r"([A-Za-z0-9.-]+)"                    # domain
    r"(:\d+)?"                             # optional port
    r"(/[^\s]*)?$"                         # optional path
)


def is_valid_url(url: str) -> bool:
    return bool(url) and bool(URL_REGEX.match(url.strip()))


def generate_short_code(db, length=SHORT_CODE_LENGTH):
    """Generate a unique short code, retrying on the rare collision."""
    while True:
        code = "".join(random.choices(SHORT_CODE_ALPHABET, k=length))
        existing = db.execute(
            "SELECT 1 FROM urls WHERE short_code = ?", (code,)
        ).fetchone()
        if not existing:
            return code


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    """Basic frontend to submit a long URL and see the shortened result."""
    return render_template("index.html")


@app.route("/api/shorten", methods=["POST"])
def shorten_url():
    data = request.get_json(silent=True) or {}
    original_url = (data.get("url") or "").strip()

    if not is_valid_url(original_url):
        return jsonify({"error": "Please provide a valid http(s) URL."}), 400

    db = get_db()

    # If this URL was already shortened, return the existing short code
    existing = db.execute(
        "SELECT short_code FROM urls WHERE original_url = ?", (original_url,)
    ).fetchone()
    if existing:
        short_code = existing["short_code"]
    else:
        short_code = generate_short_code(db)
        db.execute(
            "INSERT INTO urls (short_code, original_url, created_at) VALUES (?, ?, ?)",
            (short_code, original_url, datetime.utcnow().isoformat()),
        )
        db.commit()

    short_url = request.host_url + short_code
    return jsonify({"short_code": short_code, "short_url": short_url, "original_url": original_url}), 201


@app.route("/<short_code>")
def redirect_short_url(short_code):
    db = get_db()
    row = db.execute(
        "SELECT original_url FROM urls WHERE short_code = ?", (short_code,)
    ).fetchone()

    if row is None:
        abort(404)

    db.execute(
        "UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?", (short_code,)
    )
    db.commit()

    return redirect(row["original_url"])


@app.route("/api/urls")
def list_urls():
    """Helper endpoint: list all shortened URLs (most recent first)."""
    db = get_db()
    rows = db.execute(
        "SELECT short_code, original_url, created_at, clicks FROM urls ORDER BY id DESC"
    ).fetchall()
    return jsonify([dict(row) for row in rows])


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Short URL not found."}), 404


if __name__ == "__main__":
    init_db()
    app.run(debug=True, host="0.0.0.0", port=5000)
