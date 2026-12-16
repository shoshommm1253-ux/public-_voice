"""
Public Voice - Track Status pages (Flask Blueprint)

Routes (all need login):
    /track                          -> list of MY complaints (+ filter by status)
    /track/<id>                     -> details + timeline of one complaint
    /track/<id>/attachment          -> download/view the attached file

A user can only see his own complaints (anyone else's id gives a 404).
Data comes from complaints.json, which is written by submit.py.

It is connected to the main app with ONE line:
    from track import init_track
    init_track(app)
"""

from flask import (Blueprint, abort, render_template_string, request,
                   send_from_directory, session)

# reuse the storage + design that already exist in submit.py
from submit import CSS as BASE_CSS
from submit import UPLOAD_FOLDER, load_complaints, login_required

track_bp = Blueprint("track", __name__)

STATUSES = ["Pending", "In progress", "Resolved", "Rejected"]
STATUS_CLASS = {
    "Pending": "badge-pending",
    "In progress": "badge-progress",
    "Resolved": "badge-resolved",
    "Rejected": "badge-rejected",
}

# extra styles needed only by the tracking pages (same tokens as the Design Base)
EXTRA_CSS = """
:root{--pending:saddlebrown;--pending-bg:lemonchiffon;--progress:royalblue;--progress-bg:aliceblue}
.badge{display:inline-block;padding:3px 12px;border-radius:999px;font-size:.82rem;font-weight:600;white-space:nowrap}
.badge-pending{color:var(--pending);background:var(--pending-bg)}
.badge-progress{color:var(--progress);background:var(--progress-bg)}
.badge-resolved{color:var(--resolved);background:var(--resolved-bg)}
.badge-rejected{color:var(--rejected);background:var(--rejected-bg)}
.stats{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));margin:24px 0}
.stat{text-align:center;padding:18px}
.stat .num{font-size:2rem;font-weight:700;color:var(--primary);line-height:1.2}
.filters{display:flex;flex-wrap:wrap;gap:10px;margin:8px 0 22px}
.filter{padding:6px 14px;border-radius:999px;border:1px solid var(--border);background:var(--surface);
color:var(--text);font-weight:600;font-size:.9rem}
.filter:hover{text-decoration:none;border-color:var(--primary)}
.filter.active{background:var(--primary);border-color:var(--primary);color:white}
.case{margin-bottom:16px}
.case-head{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
.case h2{font-size:1.15rem;margin:0}
.case-meta{margin:6px 0 10px}
.empty{text-align:center;padding:44px 20px}
.timeline{list-style:none;margin:0;padding:0 0 0 10px;border-left:3px solid var(--primary-soft)}
.timeline li{position:relative;padding:0 0 20px 20px}
.timeline li:last-child{padding-bottom:0}
.timeline li::before{content:"";position:absolute;left:-17px;top:5px;width:15px;height:15px;
border-radius:50%;background:var(--primary);border:3px solid var(--surface)}
.desc{white-space:pre-wrap}
"""

LAYOUT = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ title }} | Public Voice</title>
  <style>{{ css|safe }}</style>
</head>
<body>
  <header class="site-header">
    <div class="container nav">
      <a class="brand" href="{{ url_for('home') }}">Public <span>Voice</span></a>
      <nav class="nav-links">
        <a href="{{ url_for('home') }}">Home</a>
        <a href="{{ url_for('submit.submit_page') }}">Submit Complaint</a>
        <a class="active" href="{{ url_for('track.track_page') }}">Track Status</a>
        <form action="{{ url_for('logout') }}" method="POST" style="margin:0">
          <button class="btn btn-outline" type="submit">Logout</button>
        </form>
      </nav>
    </div>
  </header>

  <main class="section">
    <div class="container">
      {{ content|safe }}
    </div>
  </main>

  <footer class="site-footer">
    <div class="container">&copy; 2026 Public Voice &mdash; Complaint &amp; Feedback System. Every voice counts.</div>
  </footer>
</body>
</html>
"""

LIST_BODY = """
<h1>Track Status</h1>
<p class="muted">Follow your complaints, <b>{{ user_name }}</b>. Click a case to see its full timeline.</p>

<div class="stats">
  <div class="card stat"><div class="num">{{ total }}</div><div class="muted">Total</div></div>
  {% for s in statuses %}
  <div class="card stat"><div class="num">{{ counts[s] }}</div><div class="muted">{{ s }}</div></div>
  {% endfor %}
</div>

<div class="filters">
  <a class="filter {% if not current %}active{% endif %}" href="{{ url_for('track.track_page') }}">All</a>
  {% for s in statuses %}
  <a class="filter {% if current == s %}active{% endif %}" href="{{ url_for('track.track_page', status=s) }}">{{ s }}</a>
  {% endfor %}
</div>

{% if complaints %}
  {% for c in complaints %}
  <div class="card case">
    <div class="case-head">
      <h2>{{ c.title }}</h2>
      <span class="badge {{ status_class.get(c.status, 'badge-pending') }}">{{ c.status }}</span>
    </div>
    <p class="muted case-meta">Case #{{ c.id }} &middot; {{ c.category }} &middot; {{ c.created_at }}</p>
    <p>{{ c.description|truncate(140) }}</p>
    <a class="btn btn-outline" href="{{ url_for('track.track_detail', complaint_id=c.id) }}">View details</a>
  </div>
  {% endfor %}
{% else %}
  <div class="card empty">
    {% if current %}
      <p class="muted">You have no complaints with the status <b>{{ current }}</b>.</p>
    {% else %}
      <p class="muted">You haven't submitted any complaints yet.</p>
      <a class="btn btn-primary" href="{{ url_for('submit.submit_page') }}">Submit a complaint</a>
    {% endif %}
  </div>
{% endif %}
"""

DETAIL_BODY = """
<p><a href="{{ url_for('track.track_page') }}">&larr; Back to all complaints</a></p>

<div class="card">
  <div class="case-head">
    <h1 style="font-size:1.6rem">{{ c.title }}</h1>
    <span class="badge {{ status_class.get(c.status, 'badge-pending') }}">{{ c.status }}</span>
  </div>
  <p class="muted case-meta">Case #{{ c.id }} &middot; {{ c.category }} &middot; Submitted {{ c.created_at }}</p>

  <h2 style="font-size:1.1rem">Description</h2>
  <p class="desc">{{ c.description }}</p>

  {% if c.attachment %}
  <p><b>Attachment:</b>
    <a href="{{ url_for('track.attachment', complaint_id=c.id) }}" target="_blank" rel="noopener">View file</a></p>
  {% endif %}
</div>

<h2 style="margin-top:32px">Case timeline</h2>
<div class="card">
  <ul class="timeline">
    {% for step in timeline %}
    <li>
      <b>{{ step.title }}</b>
      <div class="muted">{{ step.date }}</div>
      {% if step.message %}<p style="margin:6px 0 0">{{ step.message }}</p>{% endif %}
    </li>
    {% endfor %}
  </ul>
</div>
"""


def render_page(title, body, **context):
    content = render_template_string(
        body, user_name=session.get("user_name", ""), status_class=STATUS_CLASS,
        statuses=STATUSES, **context)
    return render_template_string(
        LAYOUT, title=title, css=BASE_CSS + EXTRA_CSS, content=content)


def get_own_complaint(complaint_id):
    """Return the complaint only if it belongs to the logged-in user, else 404."""
    for complaint in load_complaints():
        if complaint["id"] == complaint_id and complaint["user_id"] == session["user_id"]:
            return complaint
    abort(404)


# ---------------- list of my complaints ----------------
@track_bp.route("/track")
@login_required
def track_page():
    mine = [c for c in load_complaints() if c["user_id"] == session["user_id"]]
    mine.sort(key=lambda c: c["id"], reverse=True)  # newest first

    counts = {s: sum(1 for c in mine if c["status"] == s) for s in STATUSES}

    current = request.args.get("status", "")
    if current in STATUSES:
        shown = [c for c in mine if c["status"] == current]
    else:
        current = ""
        shown = mine

    return render_page("Track Status", LIST_BODY, complaints=shown,
                       counts=counts, total=len(mine), current=current)


# ---------------- one complaint ----------------
@track_bp.route("/track/<int:complaint_id>")
@login_required
def track_detail(complaint_id):
    complaint = get_own_complaint(complaint_id)

    # first step is always the submission, then every update added by staff
    timeline = [{"title": "Complaint submitted", "date": complaint["created_at"], "message": ""}]
    for update in complaint.get("updates", []):
        timeline.append({
            "title": update.get("status", "Update"),
            "date": update.get("date", ""),
            "message": update.get("message", ""),
        })

    return render_page(f"Case #{complaint['id']}", DETAIL_BODY, c=complaint, timeline=timeline)


# ---------------- attachment (owner only) ----------------
@track_bp.route("/track/<int:complaint_id>/attachment")
@login_required
def attachment(complaint_id):
    complaint = get_own_complaint(complaint_id)
    if not complaint.get("attachment"):
        abort(404)
    return send_from_directory(UPLOAD_FOLDER, complaint["attachment"])


# ---------------- connect to the main app ----------------
def init_track(app):
    app.register_blueprint(track_bp)
