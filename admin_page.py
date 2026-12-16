"""
Public Voice - Admin Page & Admin Storage (admin_page.py)

- Stores admin accounts in admins.json (hashed passwords with werkzeug.security, just like users.json).
- Provides a standalone Admin Login page (/admin/login), Admin Dashboard (/admin),
  and Complaint Detail + Reply + Status Update page (/admin/complaint/<id>).
- Connects to Software_Project 1.py with:
    from admin_page import init_admin_page
    init_admin_page(app)
"""

from datetime import datetime
from functools import wraps
import json
import os
import threading

from flask import (Blueprint, abort, flash, redirect, render_template_string,
                   request, send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from submit import CATEGORIES, UPLOAD_FOLDER, file_lock as complaints_lock, load_complaints, save_complaints

admin_bp = Blueprint("admin_page", __name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ADMINS_FILE = os.path.join(BASE_DIR, "admins.json")
admins_lock = threading.Lock()

STATUSES = ["Pending", "In progress", "Resolved", "Rejected"]
STATUS_CLASS = {
    "Pending": "badge-pending",
    "In progress": "badge-progress",
    "Resolved": "badge-resolved",
    "Rejected": "badge-rejected",
}


def save_admins(admins):
    temp_file = ADMINS_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(admins, f, indent=4, ensure_ascii=False)
    os.replace(temp_file, ADMINS_FILE)


def load_admins():
    try:
        with open(ADMINS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        default_admins = [
            {
                "id": 1,
                "name": "Sarah Admin",
                "email": "admin@publicvoice.org",
                "password": generate_password_hash("admin123"),
            }
        ]
        save_admins(default_admins)
        return default_admins


def create_admins_storage():
    if not os.path.exists(ADMINS_FILE):
        load_admins()


def find_admin_by_email(admins, email):
    email_clean = email.strip().lower()
    for admin in admins:
        if admin.get("email", "").strip().lower() == email_clean:
            return admin
    return None


def admin_login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_page.admin_login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


ADMIN_CSS = """
:root {
  --primary: royalblue;
  --primary-dark: midnightblue;
  --primary-soft: lightblue;
  --accent: teal;
  --accent-soft: paleturquoise;
  --bg: ghostwhite;
  --surface: white;
  --text: black;
  --muted: slategray;
  --border: gainsboro;
  --pending: saddlebrown;
  --pending-bg: lemonchiffon;
  --progress: royalblue;
  --progress-bg: aliceblue;
  --resolved: darkgreen;
  --resolved-bg: honeydew;
  --rejected: firebrick;
  --rejected-bg: mistyrose;
  --brand-ink: midnightblue;
  --on-primary: white;
  --soft: whitesmoke;
  --hero-a: midnightblue;
  --hero-b: royalblue;
  --hero-c: teal;
  --radius: 12px;
  --shadow: 0 1px 3px color-mix(in srgb, black 8%, transparent), 0 8px 24px color-mix(in srgb, black 6%, transparent);
  --font: "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif;
}

* { box-sizing: border-box; }
body {
  margin: 0; font-family: var(--font); color: var(--text);
  background: var(--bg); line-height: 1.6;
}
a { color: var(--primary); text-decoration: none; }
a:hover { text-decoration: underline; }
h1, h2, h3 { line-height: 1.25; margin: 0 0 .5rem; }
h1 { font-size: clamp(1.8rem, 4vw, 2.4rem); }
h2 { font-size: 1.4rem; }
h3 { font-size: 1.15rem; }
p { margin: 0 0 1rem; }
.container { max-width: 1100px; margin: 0 auto; padding: 0 20px; }
.section { padding: 48px 0; }
.muted { color: var(--muted); }

.site-header {
  background: var(--surface); border-bottom: 1px solid var(--border);
  position: sticky; top: 0; z-index: 10;
}
.nav { display: flex; align-items: center; justify-content: space-between; height: 64px; }
.brand { font-weight: 700; font-size: 1.2rem; color: var(--brand-ink); }
.brand span { color: var(--accent); }
.nav-links { display: flex; gap: 22px; align-items: center; }
.nav-links a { color: var(--text); font-weight: 500; }
.nav-links a.active { color: var(--primary); border-bottom: 2px solid var(--primary); }

.btn {
  display: inline-block; padding: 10px 20px; border-radius: 8px; border: 2px solid transparent;
  font: inherit; font-weight: 600; cursor: pointer; transition: .15s;
}
.btn:hover { text-decoration: none; transform: translateY(-1px); }
.btn-primary { background: var(--primary); color: var(--on-primary); }
.btn-primary:hover { background: var(--primary-dark); }
.btn-outline { background: transparent; color: var(--primary); border-color: var(--primary); }
.btn-outline:hover { background: var(--primary-soft); }
.btn-sm { padding: 6px 14px; font-size: .88rem; }

.grid { display: grid; gap: 20px; }
.grid-2 { grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); }
.grid-5 { grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); }
.card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 24px; box-shadow: var(--shadow);
}
.stat { text-align: center; padding: 18px; }
.stat .num { font-size: 2.1rem; font-weight: 700; color: var(--primary); line-height: 1.2; }

.badge { display: inline-block; padding: 3px 12px; border-radius: 999px; font-size: .82rem; font-weight: 600; white-space: nowrap; }
.badge-pending  { color: var(--pending);  background: var(--pending-bg); }
.badge-progress { color: var(--progress); background: var(--progress-bg); }
.badge-resolved { color: var(--resolved); background: var(--resolved-bg); }
.badge-rejected { color: var(--rejected); background: var(--rejected-bg); }

.alert { padding: 14px 18px; border-radius: 8px; border-left: 4px solid; margin-bottom: 16px; }
.alert-success { background: var(--resolved-bg); border-color: var(--resolved); color: var(--resolved); }
.alert-error   { background: var(--rejected-bg); border-color: var(--rejected); color: var(--rejected); }

.form-group { margin-bottom: 18px; }
label { display: block; font-weight: 600; margin-bottom: 6px; }
input[type=text], input[type=email], input[type=password], select, textarea {
  width: 100%; padding: 10px 12px; font: inherit; color: var(--text);
  border: 1px solid var(--border); border-radius: 8px; background: var(--surface);
}
input:focus, select:focus, textarea:focus {
  outline: 3px solid var(--primary-soft); border-color: var(--primary);
}
textarea { min-height: 120px; resize: vertical; }
.hint { font-size: .85rem; color: var(--muted); margin-top: 4px; }

.table-wrap { overflow-x: auto; border-radius: var(--radius); box-shadow: var(--shadow); }
table { width: 100%; border-collapse: collapse; background: var(--surface);
        border-radius: var(--radius); overflow: hidden; }
th, td { padding: 12px 16px; text-align: left; border-bottom: 1px solid var(--border); }
th { background: var(--soft); font-size: .85rem; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); }
tr:last-child td { border-bottom: none; }
tbody tr:hover { background: var(--progress-bg); }

.filters-bar { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; justify-content: space-between; margin: 24px 0 20px; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; }
.filter {
  padding: 6px 14px; border-radius: 999px; border: 1px solid var(--border);
  background: var(--surface); color: var(--text); font-weight: 600; font-size: .88rem;
}
.filter:hover { text-decoration: none; border-color: var(--primary); }
.filter.active { background: var(--primary); border-color: var(--primary); color: var(--on-primary); }
.search-input { max-width: 240px; }
.case-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
.meta-row { display: flex; flex-wrap: wrap; gap: 14px; color: var(--muted); font-size: .92rem; margin: 8px 0 14px; }
.desc { white-space: pre-wrap; }
.timeline { list-style: none; margin: 0; padding: 0 0 0 10px; border-left: 3px solid var(--primary-soft); }
.timeline li { position: relative; padding: 0 0 18px 20px; }
.timeline li:last-child { padding-bottom: 0; }
.timeline li::before {
  content: ""; position: absolute; left: -17px; top: 5px; width: 15px; height: 15px;
  border-radius: 50%; background: var(--primary); border: 3px solid var(--surface);
}

.site-footer { background: var(--hero-a); color: lightgray; padding: 28px 0; margin-top: 40px; text-align: center; }

@media (max-width: 640px) {
  .nav { flex-direction: column; height: auto; padding: 10px 0; gap: 8px; }
  .nav-links { gap: 14px; flex-wrap: wrap; justify-content: center; }
}
"""

ADMIN_LAYOUT = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ title }} | Public Voice Admin</title>
  <style>{{ css|safe }}</style>
</head>
<body>
  <header class="site-header">
    <div class="container nav">
      <a class="brand" href="{{ url_for('admin_page.admin_dashboard') }}">Public <span>Voice</span></a>
      <nav class="nav-links">
        <a href="{{ url_for('home') }}">User Home</a>
        <a href="{{ url_for('submit.submit_page') }}">Submit Complaint</a>
        <a href="{{ url_for('track.track_page') }}">Track Status</a>
        <a class="active" href="{{ url_for('admin_page.admin_dashboard') }}">Admin Page</a>
        {% if is_admin %}
        <form action="{{ url_for('admin_page.admin_logout') }}" method="POST" style="margin:0">
          <button class="btn btn-outline" type="submit">Admin Logout</button>
        </form>
        {% endif %}
      </nav>
    </div>
  </header>

  <main class="section">
    <div class="container">
      {% for msg in get_flashed_messages() %}
      <div class="alert alert-success">{{ msg }}</div>
      {% endfor %}
      {{ content|safe }}
    </div>
  </main>

  <footer class="site-footer">
    <div class="container">&copy; 2026 Public Voice &mdash; Complaint &amp; Feedback System. Every voice counts.</div>
  </footer>
</body>
</html>
"""

LOGIN_BODY = """
<div class="card" style="max-width:440px; margin:20px auto">
  <h1>Admin Page Login</h1>
  <p class="muted">Sign in with an admin account stored in <code>admins.json</code>.</p>

  {% if error %}
  <div class="alert alert-error">{{ error }}</div>
  {% endif %}

  <form method="POST">
    <div class="form-group">
      <label for="email">Admin Email</label>
      <input id="email" name="email" type="email" value="{{ email_val }}" placeholder="admin@publicvoice.org" required>
    </div>
    <div class="form-group">
      <label for="password">Password</label>
      <input id="password" name="password" type="password" placeholder="Enter admin password" required>
    </div>
    <button class="btn btn-primary" style="width:100%" type="submit">Login as Admin</button>
  </form>
</div>
"""

DASHBOARD_BODY = """
<h1>Admin Page</h1>
<p class="muted">Welcome, <b>{{ admin_name }}</b>. View citizen complaints, send replies, and update statuses.</p>

<div class="grid grid-5" style="margin-top:20px">
  <div class="card stat"><div class="num">{{ total }}</div><div class="muted">All Cases</div></div>
  {% for s in statuses %}
  <div class="card stat"><div class="num">{{ counts[s] }}</div><div class="muted">{{ s }}</div></div>
  {% endfor %}
</div>

<div class="filters-bar">
  <div class="filters">
    <a class="filter {% if not current_status %}active{% endif %}"
       href="{{ url_for('admin_page.admin_dashboard', category=current_category, q=search_q) }}">All</a>
    {% for s in statuses %}
    <a class="filter {% if current_status == s %}active{% endif %}"
       href="{{ url_for('admin_page.admin_dashboard', status=s, category=current_category, q=search_q) }}">{{ s }}</a>
    {% endfor %}
  </div>

  <form method="GET" style="display:flex; gap:8px; flex-wrap:wrap; align-items:center">
    {% if current_status %}<input type="hidden" name="status" value="{{ current_status }}">{% endif %}
    <select name="category" style="width:auto; min-width:170px">
      <option value="">All Categories</option>
      {% for cat in categories %}
      <option value="{{ cat }}" {% if current_category == cat %}selected{% endif %}>{{ cat }}</option>
      {% endfor %}
    </select>
    <input class="search-input" type="text" name="q" value="{{ search_q }}" placeholder="Search #ID, title, user...">
    <button class="btn btn-primary" type="submit">Filter</button>
  </form>
</div>

{% if complaints %}
<div class="table-wrap">
  <table>
    <thead>
      <tr>
        <th>Case</th>
        <th>Title</th>
        <th>Citizen</th>
        <th>Category</th>
        <th>Date</th>
        <th>Status</th>
        <th>Action</th>
      </tr>
    </thead>
    <tbody>
      {% for c in complaints %}
      <tr>
        <td><b>#{{ c.id }}</b></td>
        <td>{{ c.title }}</td>
        <td>{{ c.user_name }}</td>
        <td>{{ c.category }}</td>
        <td class="muted">{{ c.created_at }}</td>
        <td><span class="badge {{ status_class.get(c.status, 'badge-pending') }}">{{ c.status }}</span></td>
        <td>
          <a class="btn btn-outline btn-sm" href="{{ url_for('admin_page.admin_complaint_detail', complaint_id=c.id) }}">Review &amp; Reply</a>
        </td>
      </tr>
      {% endfor %}
    </tbody>
  </table>
</div>
{% else %}
<div class="card" style="text-align:center; padding:40px 20px">
  <p class="muted" style="margin:0">No complaints match the selected filters.</p>
</div>
{% endif %}
"""

DETAIL_BODY = """
<p><a href="{{ url_for('admin_page.admin_dashboard') }}">&larr; Back to Admin Page</a></p>

<div class="grid grid-2" style="align-items:start">
  <div class="card">
    <div class="case-head">
      <h1 style="font-size:1.5rem">{{ c.title }}</h1>
      <span class="badge {{ status_class.get(c.status, 'badge-pending') }}">{{ c.status }}</span>
    </div>
    <div class="meta-row">
      <span><b>Case #{{ c.id }}</b></span>
      <span>Citizen: <b>{{ c.user_name }}</b> (ID: {{ c.user_id }})</span>
      <span>Category: {{ c.category }}</span>
      <span>Submitted: {{ c.created_at }}</span>
    </div>

    <h3>Description</h3>
    <p class="desc">{{ c.description }}</p>

    {% if c.attachment %}
    <p style="margin-bottom:0"><b>Attachment:</b>
      <a href="{{ url_for('admin_page.admin_attachment', complaint_id=c.id) }}" target="_blank" rel="noopener">View attached file</a>
    </p>
    {% endif %}
  </div>

  <div class="card">
    <h2 style="font-size:1.25rem">Update Status &amp; Reply</h2>
    <p class="muted">Change the complaint status and send a reply to <b>{{ c.user_name }}</b>.</p>

    {% if error %}
    <div class="alert alert-error">{{ error }}</div>
    {% endif %}

    <form method="POST">
      <div class="form-group">
        <label for="status">Complaint Status</label>
        <select id="status" name="status" required>
          {% for s in statuses %}
          <option value="{{ s }}" {% if selected_status == s %}selected{% endif %}>{{ s }}</option>
          {% endfor %}
        </select>
      </div>

      <div class="form-group">
        <label for="message">Admin Reply</label>
        <textarea id="message" name="message" placeholder="Write your response or update note..." required>{{ message_val }}</textarea>
        <div class="hint">This update will appear in the citizen's Case Timeline.</div>
      </div>

      <button class="btn btn-primary" type="submit">Save &amp; Send Reply</button>
    </form>
  </div>
</div>

<h2 style="margin-top:32px">Case Timeline</h2>
<div class="card">
  <ul class="timeline">
    <li>
      <b>Complaint submitted by {{ c.user_name }}</b>
      <div class="muted">{{ c.created_at }}</div>
    </li>
    {% for u in c.updates %}
    <li>
      <b>{{ u.status }}</b>
      <div class="muted">{{ u.date }}</div>
      {% if u.message %}<p style="margin:6px 0 0">{{ u.message }}</p>{% endif %}
    </li>
    {% endfor %}
  </ul>
</div>
"""


def render_admin_page(title, body, **context):
    content = render_template_string(
        body,
        admin_name=session.get("admin_name", "Admin"),
        status_class=STATUS_CLASS,
        statuses=STATUSES,
        categories=CATEGORIES,
        **context,
    )
    return render_template_string(
        ADMIN_LAYOUT,
        title=title,
        css=ADMIN_CSS,
        is_admin=session.get("admin_logged_in", False),
        content=content,
    )


def find_complaint_by_id(complaint_id):
    for c in load_complaints():
        if c["id"] == complaint_id:
            return c
    return None


@admin_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("admin_logged_in"):
        next_page = request.args.get("next", "")
        if next_page.startswith("/") and not next_page.startswith("//"):
            return redirect(next_page)
        return redirect(url_for("admin_page.admin_dashboard"))

    error = ""
    email_val = ""
    if request.method == "POST":
        email_val = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        with admins_lock:
            admins = load_admins()
        admin_user = find_admin_by_email(admins, email_val)
        if admin_user and check_password_hash(admin_user.get("password", ""), password):
            session["admin_logged_in"] = True
            session["admin_id"] = admin_user["id"]
            session["admin_name"] = admin_user["name"]
            session["admin_email"] = admin_user["email"]
            next_page = request.args.get("next", "")
            if next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)
            return redirect(url_for("admin_page.admin_dashboard"))
        error = "Invalid admin email or password."

    return render_admin_page("Admin Login", LOGIN_BODY, error=error, email_val=email_val)


@admin_bp.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("admin_logged_in", None)
    session.pop("admin_id", None)
    session.pop("admin_name", None)
    session.pop("admin_email", None)
    return redirect(url_for("admin_page.admin_login"))


@admin_bp.route("/admin")
@admin_login_required
def admin_dashboard():
    all_complaints = load_complaints()
    all_complaints.sort(key=lambda c: c["id"], reverse=True)

    counts = {s: sum(1 for c in all_complaints if c.get("status") == s) for s in STATUSES}

    current_status = request.args.get("status", "").strip()
    if current_status not in STATUSES:
        current_status = ""

    current_category = request.args.get("category", "").strip()
    if current_category not in CATEGORIES:
        current_category = ""

    search_q = request.args.get("q", "").strip()
    q_lower = search_q.lower()

    filtered = all_complaints
    if current_status:
        filtered = [c for c in filtered if c.get("status") == current_status]
    if current_category:
        filtered = [c for c in filtered if c.get("category") == current_category]
    if q_lower:
        filtered = [
            c for c in filtered
            if q_lower in str(c.get("id", "")).lower()
            or q_lower in c.get("title", "").lower()
            or q_lower in c.get("user_name", "").lower()
            or q_lower in c.get("description", "").lower()
        ]

    return render_admin_page(
        "Admin Page",
        DASHBOARD_BODY,
        complaints=filtered,
        counts=counts,
        total=len(all_complaints),
        current_status=current_status,
        current_category=current_category,
        search_q=search_q,
    )


@admin_bp.route("/admin/complaint/<int:complaint_id>", methods=["GET", "POST"])
@admin_login_required
def admin_complaint_detail(complaint_id):
    complaint = find_complaint_by_id(complaint_id)
    if not complaint:
        abort(404)

    if request.method == "GET":
        return render_admin_page(
            f"Case #{complaint['id']}",
            DETAIL_BODY,
            c=complaint,
            selected_status=complaint.get("status", "Pending"),
            message_val="",
            error="",
        )

    new_status = request.form.get("status", "").strip()
    reply_message = request.form.get("message", "").strip()

    if new_status not in STATUSES:
        return render_admin_page(
            f"Case #{complaint['id']}",
            DETAIL_BODY,
            c=complaint,
            selected_status=complaint.get("status", "Pending"),
            message_val=reply_message,
            error="Please select a valid complaint status.",
        ), 400

    if not reply_message:
        return render_admin_page(
            f"Case #{complaint['id']}",
            DETAIL_BODY,
            c=complaint,
            selected_status=new_status,
            message_val=reply_message,
            error="Please write a response or update note before saving.",
        ), 400

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")

    with complaints_lock:
        complaints = load_complaints()
        for item in complaints:
            if item["id"] == complaint_id:
                item["status"] = new_status
                if "updates" not in item or not isinstance(item["updates"], list):
                    item["updates"] = []
                item["updates"].append({
                    "status": new_status,
                    "date": now_str,
                    "message": reply_message,
                })
                break
        save_complaints(complaints)

    flash(f"Case #{complaint_id} updated to '{new_status}' and reply sent.")
    return redirect(url_for("admin_page.admin_complaint_detail", complaint_id=complaint_id))


@admin_bp.route("/admin/complaint/<int:complaint_id>/attachment")
@admin_login_required
def admin_attachment(complaint_id):
    complaint = find_complaint_by_id(complaint_id)
    if not complaint or not complaint.get("attachment"):
        abort(404)
    return send_from_directory(UPLOAD_FOLDER, complaint["attachment"])


def init_admin_page(app):
    create_admins_storage()
    app.register_blueprint(admin_bp)
