"""
Public Voice - Public Complaint & Feedback System (single-file Flask app)

Run:
    pip install flask
    python app.py
Then open http://127.0.0.1:5000  (overview)  and  http://127.0.0.1:5000/design  (design base)
"""

from flask import Flask, Response, render_template_string

app = Flask(__name__)

SITE_NAME = "Public Voice"
TAGLINE = "Complaint & Feedback System"

# ---------------------------------------------------------------- colors (CSS color NAMES - edit here)
# Any standard CSS color name works: https://developer.mozilla.org/en-US/docs/Web/CSS/named-color
# Save the file and refresh the browser: the whole site picks up the new colors.
PALETTE = {
    "primary": "royalblue",
    "primary-dark": "midnightblue",
    "primary-soft": "lightblue",
    "accent": "teal",
    "accent-soft": "paleturquoise",
    "bg": "ghostwhite",
    "surface": "white",
    "text": "black",
    "muted": "slategray",
    "border": "gainsboro",
    "pending": "saddlebrown",
    "pending-bg": "lemonchiffon",
    "progress": "royalblue",
    "progress-bg": "aliceblue",
    "resolved": "darkgreen",
    "resolved-bg": "honeydew",
    "rejected": "firebrick",
    "rejected-bg": "mistyrose",
}


def tokens_css():
    """CSS variables built from PALETTE, so colors live only in Python."""
    lines = [f"  --{name}: {color};" for name, color in PALETTE.items()]
    lines += [
        "  --radius: 12px;",
        "  --shadow: 0 1px 3px color-mix(in srgb, black 8%, transparent),"
        " 0 8px 24px color-mix(in srgb, black 6%, transparent);",
        '  --font: "Segoe UI", system-ui, -apple-system, Roboto, Arial, sans-serif;',
    ]
    return ":root {\n" + "\n".join(lines) + "\n}\n"


# ---------------------------------------------------------------- routes
@app.context_processor
def inject_globals():
    return {"site_name": SITE_NAME, "tagline": TAGLINE, "palette": PALETTE}


@app.route("/style.css")
def style_css():
    response = Response(tokens_css() + CSS, mimetype="text/css")
    response.headers["Cache-Control"] = "no-cache"
    return response


def render_page(title, page_template):
    body = render_template_string(page_template)
    return render_template_string(BASE, title=title, content=body)


@app.route("/")
def overview():
    return render_page("Overview", OVERVIEW)


@app.route("/design")
def design():
    return render_page("Design Base", DESIGN)



# ================================================================ STYLESHEET
CSS = """
/* ===== Base ===== */
* { box-sizing: border-box; }
body {
  margin: 0; font-family: var(--font); color: var(--text);
  background: var(--bg); line-height: 1.6;
}
a { color: var(--primary); text-decoration: none; }
a:hover { text-decoration: underline; }
h1, h2, h3 { line-height: 1.25; margin: 0 0 .5rem; }
h1 { font-size: clamp(2rem, 4vw, 3rem); }
h2 { font-size: 1.6rem; }
h3 { font-size: 1.15rem; }
p { margin: 0 0 1rem; }
.container { max-width: 1100px; margin: 0 auto; padding: 0 20px; }
.section { padding: 56px 0; }
.section-title { text-align: center; margin-bottom: 32px; }
.section-title p { color: var(--muted); }
.muted { color: var(--muted); }

/* ===== Header / nav ===== */
.site-header {
  background: var(--surface); border-bottom: 1px solid var(--border);
  position: sticky; top: 0; z-index: 10;
}
.nav { display: flex; align-items: center; justify-content: space-between; height: 64px; }
.brand { font-weight: 700; font-size: 1.2rem; color: var(--primary-dark); }
.brand span { color: var(--accent); }
.nav-links { display: flex; gap: 22px; align-items: center; }
.nav-links a { color: var(--text); font-weight: 500; }
.nav-links a.active { color: var(--primary); border-bottom: 2px solid var(--primary); }

/* ===== Buttons ===== */
.btn {
  display: inline-block; padding: 10px 20px; border-radius: 8px; border: 2px solid transparent;
  font: inherit; font-weight: 600; cursor: pointer; transition: .15s;
}
.btn:hover { text-decoration: none; transform: translateY(-1px); }
.btn-primary { background: var(--primary); color: white; }
.btn-primary:hover { background: var(--primary-dark); }
.btn-outline { background: transparent; color: var(--primary); border-color: var(--primary); }
.btn-outline:hover { background: var(--primary-soft); }
.btn-accent { background: var(--accent); color: white; }
.btn-danger { background: var(--rejected); color: white; }
.btn-lg { padding: 14px 28px; font-size: 1.05rem; }
.btn[disabled] { opacity: .5; cursor: not-allowed; }

/* ===== Hero ===== */
.hero {
  background: linear-gradient(135deg, var(--primary-dark), var(--primary) 60%, var(--accent));
  color: white; padding: 80px 0; text-align: center;
}
.hero p { max-width: 640px; margin: 0 auto 28px; font-size: 1.15rem; opacity: .92; }
.hero .btn-outline { color: white; border-color: white; }
.hero .btn-outline:hover { background: color-mix(in srgb, white 15%, transparent); }
.hero-actions { display: flex; gap: 14px; justify-content: center; flex-wrap: wrap; }

/* ===== Grid + cards ===== */
.grid { display: grid; gap: 20px; }
.grid-2 { grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); }
.grid-3 { grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
.grid-4 { grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); }
.card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 24px; box-shadow: var(--shadow);
}
.card .icon {
  width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center;
  background: var(--primary-soft); color: var(--primary); font-weight: 700; margin-bottom: 12px;
}
.stat { text-align: center; }
.stat .num { font-size: 2.2rem; font-weight: 700; color: var(--primary); }

.chip {
  display: inline-block; padding: 6px 14px; border-radius: 999px;
  background: var(--accent-soft); color: var(--accent); font-weight: 600; font-size: .9rem;
}
.chips { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; }

.cta { background: var(--primary-soft); text-align: center; border-radius: var(--radius); padding: 40px 20px; }

/* ===== Badges / alerts ===== */
.badge { display: inline-block; padding: 3px 12px; border-radius: 999px; font-size: .82rem; font-weight: 600; }
.badge-pending  { color: var(--pending);  background: var(--pending-bg); }
.badge-progress { color: var(--progress); background: var(--progress-bg); }
.badge-resolved { color: var(--resolved); background: var(--resolved-bg); }
.badge-rejected { color: var(--rejected); background: var(--rejected-bg); }

.alert { padding: 14px 18px; border-radius: 8px; border-left: 4px solid; margin-bottom: 12px; }
.alert-info    { background: var(--progress-bg); border-color: var(--progress); color: var(--primary-dark); }
.alert-success { background: var(--resolved-bg); border-color: var(--resolved); color: var(--resolved); }
.alert-warning { background: var(--pending-bg);  border-color: var(--pending);  color: var(--pending); }
.alert-error   { background: var(--rejected-bg); border-color: var(--rejected); color: var(--rejected); }

/* ===== Forms ===== */
.form-group { margin-bottom: 18px; }
label { display: block; font-weight: 600; margin-bottom: 6px; }
input[type=text], input[type=email], select, textarea {
  width: 100%; padding: 10px 12px; font: inherit; color: var(--text);
  border: 1px solid var(--border); border-radius: 8px; background: white;
}
input:focus, select:focus, textarea:focus {
  outline: 3px solid var(--primary-soft); border-color: var(--primary);
}
textarea { min-height: 120px; resize: vertical; }
.hint { font-size: .85rem; color: var(--muted); margin-top: 4px; }
.rating { display: flex; gap: 8px; }
.rating label { font-weight: 500; margin: 0; }

/* ===== Table ===== */
table { width: 100%; border-collapse: collapse; background: var(--surface);
        border-radius: var(--radius); overflow: hidden; box-shadow: var(--shadow); }
th, td { padding: 12px 16px; text-align: left; border-bottom: 1px solid var(--border); }
th { background: whitesmoke; font-size: .85rem; text-transform: uppercase; letter-spacing: .04em; color: var(--muted); }
tr:last-child td { border-bottom: none; }

/* ===== Design page helpers ===== */
.swatches { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 14px; }
.swatch { border-radius: 10px; overflow: hidden; border: 1px solid var(--border); background: white; }
.swatch .color { height: 70px; }
.swatch .meta { padding: 8px 10px; font-size: .82rem; }
.swatch .meta b { display: block; }
.demo-row { display: flex; gap: 12px; flex-wrap: wrap; align-items: center; }
.spec { margin-bottom: 40px; }
.spec > h2 { padding-bottom: 8px; border-bottom: 2px solid var(--border); margin-bottom: 20px; }
code { background: whitesmoke; padding: 2px 6px; border-radius: 4px; font-size: .9em; }

/* ===== Footer ===== */
.site-footer { background: var(--primary-dark); color: lightgray; padding: 28px 0; margin-top: 40px; text-align: center; }

@media (max-width: 640px) {
  .nav { flex-direction: column; height: auto; padding: 10px 0; gap: 8px; }
  .nav-links { gap: 14px; flex-wrap: wrap; justify-content: center; }
}
"""


# ================================================================ PAGE LAYOUT (header + footer)
BASE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ title }} | {{ site_name }}</title>
  <link rel="stylesheet" href="{{ url_for('style_css') }}">
</head>
<body>
  <header class="site-header">
    <div class="container nav">
      <a class="brand" href="{{ url_for('overview') }}">{{ site_name.split()[0] }} <span>{{ site_name.split()[1] }}</span></a>
      <nav class="nav-links">
        <a href="{{ url_for('overview') }}"{% if request.endpoint == 'overview' %} class="active"{% endif %}>Overview</a>
        <a href="{{ url_for('design') }}"{% if request.endpoint == 'design' %} class="active"{% endif %}>Design Base</a>
        <a href="#">Submit Complaint</a>
        <a href="#">Track Status</a>
        <a class="btn btn-primary" href="#">Login</a>
      </nav>
    </div>
  </header>

  {{ content|safe }}

  <footer class="site-footer">
    <div class="container">&copy; 2026 {{ site_name }} &mdash; {{ tagline }}. Every voice counts.</div>
  </footer>
</body>
</html>
"""


# ================================================================ OVERVIEW PAGE
OVERVIEW = """
  <main>
    <section class="hero">
      <div class="container">
        <h1>Your voice, heard and tracked.</h1>
        <p>A simple, transparent way to report problems and share feedback with public services, and to see what happens next.</p>
        <div class="hero-actions">
          <a class="btn btn-accent btn-lg" href="#">Submit a Complaint</a>
          <a class="btn btn-outline btn-lg" href="#">Track My Case</a>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="grid grid-3">
      <div class="card stat"><div class="num">—</div><div class="muted">Complaints received</div></div>
      <div class="card stat"><div class="num">—</div><div class="muted">Resolved cases</div></div>
      <div class="card stat"><div class="num">—</div><div class="muted">Average response time</div></div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="section-title"><h2>How it works</h2><p>Four clear steps from report to resolution.</p></div>
        <div class="grid grid-4">
      <div class="card"><div class="icon">1</div><h3>Submit</h3><p class="muted">Describe your complaint or feedback and attach photos or documents if needed.</p></div>
      <div class="card"><div class="icon">2</div><h3>Review</h3><p class="muted">Your submission is checked and routed to the responsible department.</p></div>
      <div class="card"><div class="icon">3</div><h3>Action</h3><p class="muted">Staff investigate and post updates you can follow in real time.</p></div>
      <div class="card"><div class="icon">4</div><h3>Resolve</h3><p class="muted">Get a final response, then rate how your case was handled.</p></div>
        </div>
      </div>
    </section>

    <section class="section">
      <div class="container">
        <div class="section-title"><h2>What can you report?</h2><p>Choose the category that fits best.</p></div>
        <div class="chips">
      <span class="chip">Roads &amp; Transport</span>
      <span class="chip">Water &amp; Electricity</span>
      <span class="chip">Health</span>
      <span class="chip">Education</span>
      <span class="chip">Sanitation</span>
      <span class="chip">Public Safety</span>
      <span class="chip">Government Services</span>
      <span class="chip">Other</span>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="section-title"><h2>Who uses the system</h2></div>
        <div class="grid grid-3">
      <div class="card"><h3>Citizen</h3><p class="muted">Submit complaints, track progress, give feedback and rate the response.</p></div>
      <div class="card"><h3>Staff</h3><p class="muted">Review assigned cases, update status, reply to citizens and close cases.</p></div>
      <div class="card"><h3>Admin</h3><p class="muted">Manage users, categories and departments, and view reports and statistics.</p></div>
        </div>
      </div>
    </section>

    <section class="section" style="padding-top:0">
      <div class="container">
        <div class="cta">
          <h2>Ready to be heard?</h2>
          <p class="muted">It takes less than two minutes to file a complaint.</p>
          <a class="btn btn-primary btn-lg" href="#">Get Started</a>
        </div>
      </div>
    </section>
  </main>
"""


# ================================================================ DESIGN BASE PAGE
DESIGN = """
  <main>
    <section class="section">
      <div class="container">
        <div class="section-title">
          <h1>Design Base</h1>
          <p>Design tokens and reusable components. Every page of the system builds on these.</p>
        </div>

        <div class="spec">
          <h2>1. Colors</h2>
          <div class="swatches">
{% for name, color in palette.items() %}
            <div class="swatch"><div class="color" style="background: {{ color }}"></div><div class="meta"><b>{{ name.replace('-', ' ').title() }}</b>{{ color }}<br><code>--{{ name }}</code></div></div>
{% endfor %}
          </div>
        </div>

        <div class="spec">
          <h2>2. Typography</h2>
          <div class="card">
            <h1>Heading 1: Report a problem</h1>
            <h2>Heading 2: Complaint details</h2>
            <h3>Heading 3: Case timeline</h3>
            <p>Body text: Your complaint has been received and assigned to the Roads department.</p>
            <p class="muted">Muted text: Submitted on 10 Oct 2026 &middot; Case #1042</p>
          </div>
        </div>

        <div class="spec">
          <h2>3. Buttons</h2>
          <div class="demo-row">
            <button class="btn btn-primary">Primary</button>
            <button class="btn btn-outline">Outline</button>
            <button class="btn btn-accent">Accent</button>
            <button class="btn btn-danger">Danger</button>
            <button class="btn btn-primary" disabled>Disabled</button>
            <button class="btn btn-primary btn-lg">Large</button>
          </div>
        </div>

        <div class="spec">
          <h2>4. Status badges</h2>
          <div class="demo-row">
            <span class="badge badge-pending">Pending</span>
            <span class="badge badge-progress">In progress</span>
            <span class="badge badge-resolved">Resolved</span>
            <span class="badge badge-rejected">Rejected</span>
          </div>
        </div>

        <div class="spec">
          <h2>5. Alerts</h2>
          <div class="alert alert-info">Info: Your complaint is being reviewed.</div>
          <div class="alert alert-success">Success: Your complaint was submitted. Case #1042.</div>
          <div class="alert alert-warning">Warning: Please attach a photo to speed up processing.</div>
          <div class="alert alert-error">Error: Description must be at least 20 characters.</div>
        </div>

        <div class="spec">
          <h2>6. Complaint form</h2>
          <div class="card">
            <form onsubmit="return false">
              <div class="grid grid-2">
                <div class="form-group"><label for="name">Full name</label>
                  <input id="name" type="text" placeholder="Your name"></div>
                <div class="form-group"><label for="email">Email</label>
                  <input id="email" type="email" placeholder="you@example.com"></div>
              </div>
              <div class="form-group"><label for="cat">Category</label>
                <select id="cat">
                  <option>Roads &amp; Transport</option><option>Water &amp; Electricity</option>
                  <option>Health</option><option>Education</option><option>Other</option>
                </select></div>
              <div class="form-group"><label for="desc">Description</label>
                <textarea id="desc" placeholder="Describe the problem in detail"></textarea>
                <div class="hint">Minimum 20 characters.</div></div>
              <div class="form-group"><label for="file">Attachment (optional)</label>
                <input id="file" type="file"></div>
              <button class="btn btn-primary" type="submit">Submit complaint</button>
            </form>
          </div>
        </div>

        <div class="spec">
          <h2>7. Complaint card</h2>
          <div class="grid grid-2">
            <div class="card">
              <div class="demo-row" style="justify-content:space-between">
                <h3>Broken street light</h3><span class="badge badge-progress">In progress</span>
              </div>
              <p class="muted">Case #1042 &middot; Roads &amp; Transport &middot; 10 Oct 2026</p>
              <p>The street light on the main road has been out for a week.</p>
              <a class="btn btn-outline" href="#">View details</a>
            </div>
            <div class="card">
              <div class="demo-row" style="justify-content:space-between">
                <h3>Water leak</h3><span class="badge badge-resolved">Resolved</span>
              </div>
              <p class="muted">Case #1017 &middot; Water &amp; Electricity &middot; 3 Oct 2026</p>
              <p>A pipe leak near the school entrance was repaired.</p>
              <a class="btn btn-outline" href="#">View details</a>
            </div>
          </div>
        </div>

        <div class="spec">
          <h2>8. Table</h2>
          <table>
            <thead><tr><th>Case</th><th>Title</th><th>Category</th><th>Status</th></tr></thead>
            <tbody>
              <tr><td>#1042</td><td>Broken street light</td><td>Roads</td><td><span class="badge badge-progress">In progress</span></td></tr>
              <tr><td>#1041</td><td>Garbage not collected</td><td>Sanitation</td><td><span class="badge badge-pending">Pending</span></td></tr>
              <tr><td>#1017</td><td>Water leak</td><td>Water</td><td><span class="badge badge-resolved">Resolved</span></td></tr>
              <tr><td>#1009</td><td>Duplicate report</td><td>Other</td><td><span class="badge badge-rejected">Rejected</span></td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>
  </main>
"""


if __name__ == "__main__":
    app.run(debug=True)