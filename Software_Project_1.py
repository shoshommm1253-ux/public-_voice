from flask import Flask, request, redirect, url_for, session, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash
import json
import os
import threading

from submit import init_submit  # Submit Complaint page (submit.py)
from track import init_track    # Track Status pages (track.py)
from admin_page import init_admin_page  # Admin pages (admin_page.py)

app = Flask(__name__)
app.secret_key = "public-voice-secret-key"
init_submit(app)  # registers /submit and creates complaints.json + uploads/
init_track(app)   # registers /track (list + details of my complaints)
init_admin_page(app)  # registers /admin, /admin/login and creates admins.json


# ---------------- JSON storage (replaces the database) ----------------
# users.json is kept next to this file, like complaints.json and admins.json
USERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.json")
file_lock = threading.Lock()  # prevents two requests writing at the same time


def create_database():
    # Create an empty users.json file if it doesn't exist yet
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)


def load_users():
    # Read all users from the JSON file
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_users(users):
    # Write to a temp file first, then replace (so the file never gets corrupted)
    temp_file = USERS_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=4, ensure_ascii=False)
    os.replace(temp_file, USERS_FILE)


def find_user_by_email(users, email):
    # Email comparison is case-insensitive (same as COLLATE NOCASE before)
    for user in users:
        if user["email"].lower() == email.lower():
            return user
    return None


create_database()


# Simple page design
STYLE = """
<style>
body {
    font-family: Arial, sans-serif;
    background: #f0f4f8;
    margin: 0;
    padding: 40px 15px;
}
.card {
    background: white;
    max-width: 400px;
    margin: auto;
    padding: 25px;
    border-radius: 12px;
    box-shadow: 0 4px 15px #0001;
}
h1 { color: royalblue; text-align: center; }
input {
    box-sizing: border-box;
    width: 100%;
    padding: 12px;
    margin: 8px 0;
    border: 1px solid #ccc;
    border-radius: 6px;
}
button {
    width: 100%;
    padding: 12px;
    margin-top: 10px;
    background: royalblue;
    color: white;
    border: none;
    border-radius: 6px;
    cursor: pointer;
}
a { color: royalblue; }
.message { text-align: center; color: firebrick; }
.success { color: darkgreen; }
</style>
"""


# Sign Up page
@app.route("/signup", methods=["GET", "POST"])
def signup():
    message = ""

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not name or not email or not password:
            message = "Please fill in all fields."

        elif len(password) < 6:
            message = "Password must be at least 6 characters."

        else:
            with file_lock:
                users = load_users()

                if find_user_by_email(users, email):
                    message = "Email already used. Please choose another."
                else:
                    new_id = max([u["id"] for u in users], default=0) + 1
                    users.append({
                        "id": new_id,
                        "name": name,
                        "email": email,
                        "password": generate_password_hash(password)
                    })
                    save_users(users)
                    return redirect(url_for("login", registered="yes"))

    return render_template_string("""
{{ style|safe }}
<div class="card">
    <h1>Create Account</h1>
    <p class="message">{{ message }}</p>

    <form method="POST">
        <input type="text" name="name"
               placeholder="Full Name" required>
        <input type="email" name="email"
               placeholder="Email Address" required>
        <input type="password" name="password"
               placeholder="Password (min 6 characters)" required>
        <button type="submit">Sign Up</button>
    </form>

    <p>Already have an account?
       <a href="/login">Login</a>
    </p>
</div>
""", style=STYLE, message=message)


# Login page
@app.route("/login", methods=["GET", "POST"])
def login():
    message = ""

    if request.args.get("registered") == "yes":
        message = "Account created successfully! Please login."

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        users = load_users()
        user = find_user_by_email(users, email)

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            # go back to the page the user wanted (e.g. /submit), only if it is a local path
            next_page = request.args.get("next", "")
            if next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)
            return redirect(url_for("home"))

        message = "Incorrect email or password."

    return render_template_string("""
{{ style|safe }}
<div class="card">
    <h1>Login</h1>
    <p class="message">{{ message }}</p>

    <form method="POST">
        <input type="email" name="email"
               placeholder="Email Address" required>
        <input type="password" name="password"
               placeholder="Password" required>
        <button type="submit">Login</button>
    </form>

    <p>Don't have an account?
       <a href="/signup">Sign Up</a>
    </p>
    <p><a href="/admin/login">Admin Login</a></p>
</div>
""", style=STYLE, message=message)


# Home page
@app.route("/")
def home():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template_string("""
{{ style|safe }}
<div class="card">
    <h1>Welcome, {{ name }}!</h1>
    <p class="success">You are logged in successfully.</p>
    <p>This is your Public Voice account.</p>

    <a href="/submit"><button type="button">Submit a Complaint</button></a>
    <a href="/track"><button type="button">Track Status</button></a>

    <form action="/logout" method="POST">
        <button type="submit">Logout</button>
    </form>
</div>
""", style=STYLE, name=session["user_name"])


# Logout
@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
