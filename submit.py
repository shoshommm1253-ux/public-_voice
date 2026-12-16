"""
Public Voice - Submit Complaint page (Flask Blueprint)

- Only logged-in users can open /submit (otherwise they are sent to /login,
  and brought back to /submit after a successful login).
- Complaints are stored in complaints.json (same idea as users.json).
- Optional attachment (png / jpg / pdf, max 5 MB) is saved in the uploads/ folder.

It is connected to the login app with ONE line:
    from submit import init_submit
    init_submit(app)
"""

import json
import os
import threading
import uuid
from datetime import datetime
from functools import wraps

from flask import (Blueprint, redirect, render_template_string, request,
                   session, url_for)
from werkzeug.utils import secure_filename

submit_bp = Blueprint("submit", __name__)

# ---------------- settings ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COMPLAINTS_FILE = os.path.join(BASE_DIR, "complaints.json")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

CATEGORIES = [
    "Roads & Transport", "Water & Electricity", "Health", "Education",
    "Sanitation", "Public Safety", "Government Services", "Other",
]
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "pdf"}
MAX_UPLOAD_MB = 5
MIN_TITLE, MAX_TITLE = 5, 100
MIN_DESC, MAX_DESC = 20, 2000

file_lock = threading.Lock()  # prevents two requests writing at the same time


# ---------------- JSON storage ----------------
def load_complaints():
    try:
        with open(COMPLAINTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_complaints(complaints):
    # Write to a temp file first, then replace (so the file never gets corrupted)
    temp_file = COMPLAINTS_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(complaints, f, indent=4, ensure_ascii=False)
    os.replace(temp_file, COMPLAINTS_FILE)


def create_storage():
    if not os.path.exists(COMPLAINTS_FILE):
        save_complaints([])
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------- login protection ----------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


# ---------------- page design (same tokens as the Design Base) ----------------
CSS = """
:root{--primary:royalblue;--primary-dark:midnightblue;--primary-soft:lightblue;--accent:teal;
--bg:ghostwhite;--surface:white;--text:black;--muted:slategray;--border:gainsboro;
--resolved:darkgreen;--resolved-bg:honeydew;--rejected:firebrick;--rejected-bg:mistyrose;
--radius:12px;--shadow:0 1px 3px #00000014,0 8px 24px #0000000f;
--font:"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif}
*{box-sizing:border-box}
body{margin:0;font-family:var(--font);color:var(--text);background:var(--bg);line-height:1.6}
a{color:var(--primary);text-decoration:none}a:hover{text-decoration:underline}
h1,h2{line-height:1.25;margin:0 0 .5rem}h1{font-size:clamp(1.8rem,4vw,2.4rem)}
p{margin:0 0 1rem}.muted{color:var(--muted)}
.container{max-width:760px;margin:0 auto;padding:0 20px}
.site-header{background:var(--surface);border-bottom:1px solid var(--border);position:sticky;top:0;z-index:10}
.nav{display:flex;align-items:center;justify-content:space-between;height:64px;max-width:1100px}
.brand{font-weight:700;font-size:1.2rem;color:var(--primary-dark)}.brand span{color:var(--accent)}
.nav-links{display:flex;gap:22px;align-items:center}
.nav-links a{color:var(--text);font-weight:500}
.nav-links a.active{color:var(--primary);border-bottom:2px solid var(--primary)}
.btn{display:inline-block;padding:10px 20px;border-radius:8px;border:2px solid transparent;
font:inherit;font-weight:600;cursor:pointer;transition:.15s}
.btn:hover{text-decoration:none;transform:translateY(-1px)}
.btn-primary{background:var(--primary);color:white}.btn-primary:hover{background:var(--primary-dark)}
.btn-outline{background:transparent;color:var(--primary);border-color:var(--primary)}
.btn-outline:hover{background:var(--primary-soft)}
.section{padding:48px 0}
.card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);
padding:28px;box-shadow:var(--shadow)}
.alert{padding:14px 18px;border-radius:8px;border-left:4px solid;margin-bottom:14px}
.alert-success{background:var(--resolved-bg);border-color:var(--resolved);color:var(--resolved)}
.alert-error{background:var(--rejected-bg);border-color:var(--rejected);color:var(--rejected)}
.alert-error ul{margin:0;padding-left:18px}
.form-group{margin-bottom:18px}
label{display:block;font-weight:600;margin-bottom:6px}
input[type=text],select,textarea,input[type=file]{width:100%;padding:10px 12px;font:inherit;color:var(--text);
border:1px solid var(--border);border-radius:8px;background:white}
input:focus,select:focus,textarea:focus{outline:3px solid var(--primary-soft);border-color:var(--primary)}
textarea{min-height:140px;resize:vertical}
.hint{font-size:.85rem;color:var(--muted);margin-top:4px}
.site-footer{background:var(--primary-dark);color:lightgray;padding:24px 0;margin-top:40px;text-align:center}
@media (max-width:640px){.nav{flex-direction:column;height:auto;padding:10px 20px;gap:8px}
.nav-links{gap:14px;flex-wrap:wrap;justify-content:center}}
"""

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Submit Complaint | Public Voice</title>
  <style>{{ css|safe }}</style>
</head>
<body>
  <header class="site-header">
    <div class="container nav">
      <a class="brand" href="{{ url_for('home') }}">Public <span>Voice</span></a>
      <nav class="nav-links">
        <a href="{{ url_for('home') }}">Home</a>
        <a class="active" href="{{ url_for('submit.submit_page') }}">Submit Complaint</a>
        <a href="/track">Track Status</a>
        <form action="{{ url_for('logout') }}" method="POST" style="margin:0">
          <button class="btn btn-outline" type="submit">Logout</button>
        </form>
      </nav>
    </div>
  </header>

  <main class="section">
    <div class="container">
      <h1>Submit a Complaint</h1>
      <p class="muted">Signed in as <b>{{ user_name }}</b>. Tell us what happened and we will route it to the right department.</p>

      {% if done %}
      <div class="alert alert-success">
        Your complaint was submitted successfully. Your case number is <b>#{{ done }}</b>.
        <a href="/track">Track your complaints</a>
      </div>
      {% endif %}

      {% if errors %}
      <div class="alert alert-error">
        <ul>{% for e in errors %}<li>{{ e }}</li>{% endfor %}</ul>
      </div>
      {% endif %}

      <div class="card">
        <form method="POST" enctype="multipart/form-data">
          <div class="form-group">
            <label for="title">Title</label>
            <input id="title" name="title" type="text" maxlength="{{ max_title }}"
                   placeholder="e.g. Broken street light" value="{{ form.title }}" required>
          </div>

          <div class="form-group">
            <label for="category">Category</label>
            <select id="category" name="category" required>
              {% for c in categories %}
              <option value="{{ c }}" {% if form.category == c %}selected{% endif %}>{{ c }}</option>
              {% endfor %}
            </select>
          </div>

          <div class="form-group">
            <label for="description">Description</label>
            <textarea id="description" name="description" maxlength="{{ max_desc }}"
                      placeholder="Describe the problem in detail" required>{{ form.description }}</textarea>
            <div class="hint">Minimum {{ min_desc }} characters, maximum {{ max_desc }}.</div>
          </div>

          <div class="form-group">
            <label for="attachment">Attachment (optional)</label>
            <input id="attachment" name="attachment" type="file" accept=".png,.jpg,.jpeg,.pdf">
            <div class="hint">PNG, JPG or PDF, up to {{ max_mb }} MB.</div>
          </div>

          <button class="btn btn-primary" type="submit">Submit complaint</button>
        </form>
      </div>
    </div>
  </main>

  <footer class="site-footer">
    <div class="container">&copy; 2026 Public Voice &mdash; Complaint &amp; Feedback System. Every voice counts.</div>
  </footer>
</body>
</html>
"""


def render_form(errors=None, form=None, done=None, status=200):
    form = form or {"title": "", "category": CATEGORIES[0], "description": ""}
    return render_template_string(
        PAGE, css=CSS, user_name=session.get("user_name", ""),
        errors=errors or [], form=form, done=done,
        categories=CATEGORIES, max_title=MAX_TITLE, max_desc=MAX_DESC,
        min_desc=MIN_DESC, max_mb=MAX_UPLOAD_MB,
    ), status


# ---------------- the route ----------------
@submit_bp.route("/submit", methods=["GET", "POST"])
@login_required
def submit_page():
    if request.method == "GET":
        return render_form(done=request.args.get("done"))

    # ----- read the form -----
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "")
    description = request.form.get("description", "").strip()
    attachment = request.files.get("attachment")
    form = {"title": title, "category": category, "description": description}

    # ----- validate -----
    errors = []
    if not (MIN_TITLE <= len(title) <= MAX_TITLE):
        errors.append(f"Title must be between {MIN_TITLE} and {MAX_TITLE} characters.")
    if category not in CATEGORIES:
        errors.append("Please choose a valid category.")
    if not (MIN_DESC <= len(description) <= MAX_DESC):
        errors.append(f"Description must be between {MIN_DESC} and {MAX_DESC} characters.")

    extension = ""
    has_file = bool(attachment and attachment.filename)
    if has_file:
        extension = secure_filename(attachment.filename).rsplit(".", 1)[-1].lower()
        if extension not in ALLOWED_EXTENSIONS:
            errors.append("Attachment must be a PNG, JPG or PDF file.")
        attachment.stream.seek(0, os.SEEK_END)
        size = attachment.stream.tell()
        attachment.stream.seek(0)  # go back to the start before saving
        if size > MAX_UPLOAD_MB * 1024 * 1024:
            errors.append(f"File is too large (max {MAX_UPLOAD_MB} MB).")

    if errors:
        return render_form(errors=errors, form=form, status=400)

    # ----- save the attachment (only after everything is valid) -----
    saved_name = None
    if has_file:
        saved_name = f"{uuid.uuid4().hex}.{extension}"
        attachment.save(os.path.join(UPLOAD_FOLDER, saved_name))

    # ----- save the complaint in complaints.json -----
    with file_lock:
        complaints = load_complaints()
        new_id = max([c["id"] for c in complaints], default=1000) + 1
        complaints.append({
            "id": new_id,
            "user_id": session["user_id"],
            "user_name": session["user_name"],
            "title": title,
            "category": category,
            "description": description,
            "attachment": saved_name,
            "status": "Pending",
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "updates": [],
        })
        save_complaints(complaints)

    # redirect after POST so refreshing the page does not submit twice
    return redirect(url_for("submit.submit_page", done=new_id))


# ---------------- connect to the main app ----------------
def init_submit(app):
    create_storage()
    app.config["MAX_CONTENT_LENGTH"] = (MAX_UPLOAD_MB + 1) * 1024 * 1024
    app.register_blueprint(submit_bp)

    @app.errorhandler(413)
    def file_too_large(_error):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return render_form(errors=[f"File is too large (max {MAX_UPLOAD_MB} MB)."], status=413)
