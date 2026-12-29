"""CSC418 Assignment Submission Portal. Storage is opened lazily, never at import."""
import os
import smtplib
import sqlite3
from contextlib import closing
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, redirect, render_template, request, url_for

FIELDS = ("name", "reg_no", "title", "submission_url")


def validate_submission(data):
    """Keep the midterm form fields, URL checks and messages."""
    name = data.get("name", "").strip()
    reg_no = data.get("reg_no", "").strip()
    title = data.get("title", "").strip()
    submission_url = data.get("submission_url", "").strip()

    if not name or not reg_no or not title or not submission_url:
        return False, "All fields are required."

    try:
        parsed_url = urlparse(submission_url)
        if parsed_url.scheme.lower() not in ("http", "https") or not parsed_url.hostname:
            return False, "Please enter a valid HTTP or HTTPS URL."
        if "." not in parsed_url.hostname:
            return False, "Please enter a valid URL with a domain name."
        if any(char.isspace() for char in submission_url):
            return False, "URL cannot contain spaces."
        _ = parsed_url.port  # Reject malformed ports.
    except ValueError:
        return False, "Please enter a valid HTTP or HTTPS URL."
    return True, "Submission successful."


def open_database(portal):
    folder = Path(portal.config["DATA_DIR"])
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "submissions.sqlite3", timeout=5)
    db.row_factory = sqlite3.Row
    try:
        db.execute(
            """CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL, reg_no TEXT NOT NULL,
                title TEXT NOT NULL, submission_url TEXT NOT NULL
            )"""
        )
    except sqlite3.Error:
        db.close()
        raise
    return db


def get_submissions(portal):
    with closing(open_database(portal)) as db:
        rows = db.execute(
            "SELECT name, reg_no, title, submission_url FROM submissions ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def save_submission(portal, submission):
    with closing(open_database(portal)) as db, db:
        db.execute(
            "INSERT INTO submissions (name, reg_no, title, submission_url) "
            "VALUES (:name, :reg_no, :title, :submission_url)",
            submission,
        )


def send_submission_email(submission):
    """Optional midterm feature. No SMTP call during tests or the default final demo."""
    username = os.getenv("GMAIL_USERNAME", "").strip()
    password = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")
    if not username or not password:
        return False

    message = EmailMessage()
    message["Subject"] = "New DevOps Lab Submission Received"
    message["From"] = message["To"] = username
    message.set_content(
        "A new student submission has been received.\n\n"
        f"Student Name: {submission['name']}\n"
        f"Registration Number: {submission['reg_no']}\n"
        f"Assignment Title: {submission['title']}\n"
        f"Submission URL: {submission['submission_url']}\n"
    )
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(username, password)
            server.send_message(message)
        return True
    except (smtplib.SMTPException, OSError, ValueError):
        return False


def create_app(config=None):
    portal = Flask(__name__)
    portal.config.from_mapping(
        DATA_DIR=os.environ.get("DATA_DIR") or str(Path(portal.root_path) / "data"),
        SEND_EMAIL=os.getenv("SEND_EMAIL", "0") == "1",
    )
    if config:
        portal.config.update(config)

    @portal.get("/health")
    def health():
        try:
            with closing(open_database(portal)) as db:
                db.execute("SELECT id FROM submissions LIMIT 1").fetchone()
            return {"status": "ok"}, 200
        except (OSError, sqlite3.Error):
            return {"status": "storage unavailable"}, 503

    @portal.route("/", methods=["GET", "POST"])
    def index():
        message = ""
        message_type = ""
        if request.method == "POST":
            valid, message = validate_submission(request.form)
            if valid:
                submission = {field: request.form[field].strip() for field in FIELDS}
                save_submission(portal, submission)
                result = "saved"
                if portal.config["SEND_EMAIL"] and not portal.testing:
                    result = "success" if send_submission_email(submission) else "email_failed"
                return redirect(url_for("index", result=result))
            message_type = "error"
        else:
            result = request.args.get("result")
            message = {
                "saved": "Submission successful!",
                "success": "Submission successful! Email notification sent.",
                "email_failed": "Submission saved. Email notification failed.",
            }.get(result, "")
            message_type = "error" if result == "email_failed" else "success"

        return render_template(
            "index.html", submissions=get_submissions(portal),
            message=message, message_type=message_type,
        )

    return portal


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
