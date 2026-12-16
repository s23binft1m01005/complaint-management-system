import os
import sqlite3
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, g, abort
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "instance", "acms.sqlite3")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-secret-key")
app.config["DATABASE"] = DATABASE
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

CATEGORIES = [
    "Academic", "Administration", "Facilities", "IT Support",
    "Finance", "Student Services", "Other"
]
PRIORITIES = ["Low", "Medium", "High"]
STATUSES = ["Pending", "In Progress", "Resolved"]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    os.makedirs(os.path.dirname(DATABASE), exist_ok=True)
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        phone TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'User' CHECK(role IN ('User','Admin')),
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_code TEXT UNIQUE,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        category TEXT NOT NULL,
        priority TEXT NOT NULL CHECK(priority IN ('Low','Medium','High')),
        status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending','In Progress','Resolved')),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """)
    db.commit()
    db.close()


def current_user():
    if "user_id" not in session:
        return None
    return get_db().execute(
        "SELECT id, full_name, email, phone, role FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()


@app.context_processor
def inject_globals():
    return {
        "current_user": current_user(),
        "categories": CATEGORIES,
        "priorities": PRIORITIES,
        "statuses": STATUSES,
        "year": datetime.now().year
    }


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        if current_user() is None:
            session.clear()
            flash("Your session has expired. Please log in again.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def role_required(role):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            user = current_user()
            if user["role"] != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def generate_complaint_code(complaint_id):
    return f"ACMS-{datetime.now().year}-{complaint_id:05d}"


@app.route("/")
def index():
    if session.get("user_id"):
        user = current_user()
        if user and user["role"] == "Admin":
            return redirect(url_for("admin_dashboard"))
        if user:
            return redirect(url_for("user_dashboard"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        errors = []
        if len(full_name) < 2:
            errors.append("Enter your full name.")
        if "@" not in email or "." not in email.split("@")[-1]:
            errors.append("Enter a valid email address.")
        if len(phone) < 7:
            errors.append("Enter a valid phone number.")
        if len(password) < 8:
            errors.append("Password must contain at least 8 characters.")
        if password != confirm_password:
            errors.append("Passwords do not match.")

        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template("register.html")

        db = get_db()
        try:
            cursor = db.execute(
                """INSERT INTO users (full_name,email,password_hash,phone,role,created_at)
                   VALUES (?,?,?,?,?,?)""",
                (full_name, email, generate_password_hash(password), phone, "User",
                 datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("An account with this email address already exists.", "danger")
            return render_template("register.html")

        session.clear()
        session["user_id"] = cursor.lastrowid
        flash("Your account has been created successfully.", "success")
        return redirect(url_for("user_dashboard"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            flash(f"Welcome back, {user['full_name'].split()[0]}.", "success")
            return redirect(url_for("admin_dashboard" if user["role"] == "Admin" else "user_dashboard"))
        flash("Invalid email address or password.", "danger")
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


@app.route("/dashboard")
@role_required("User")
def user_dashboard():
    db = get_db()
    user_id = session["user_id"]
    complaints = db.execute(
        "SELECT * FROM complaints WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,)
    ).fetchall()
    stats = {
        "total": len(complaints),
        "pending": sum(c["status"] == "Pending" for c in complaints),
        "progress": sum(c["status"] == "In Progress" for c in complaints),
        "resolved": sum(c["status"] == "Resolved" for c in complaints),
    }
    return render_template("user_dashboard.html", complaints=complaints, stats=stats)


@app.route("/complaints/new", methods=["GET", "POST"])
@role_required("User")
def new_complaint():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "")
        priority = request.form.get("priority", "")
        errors = []
        if len(title) < 4:
            errors.append("Complaint title must contain at least 4 characters.")
        if len(description) < 10:
            errors.append("Please provide a description of at least 10 characters.")
        if category not in CATEGORIES:
            errors.append("Select a valid complaint category.")
        if priority not in PRIORITIES:
            errors.append("Select a valid priority level.")
        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template("new_complaint.html")

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db = get_db()
        cursor = db.execute(
            """INSERT INTO complaints
               (user_id,title,description,category,priority,status,created_at,updated_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (session["user_id"], title, description, category, priority, "Pending", now, now)
        )
        complaint_id = cursor.lastrowid
        code = generate_complaint_code(complaint_id)
        db.execute("UPDATE complaints SET complaint_code = ? WHERE id = ?", (code, complaint_id))
        db.commit()
        flash(f"Complaint submitted successfully. Your Complaint ID is {code}.", "success")
        return redirect(url_for("complaint_detail", complaint_id=complaint_id))
    return render_template("new_complaint.html")


@app.route("/complaints/track", methods=["GET", "POST"])
@role_required("User")
def track_complaint():
    if request.method == "POST":
        code = request.form.get("complaint_code", "").strip().upper()
        complaint = get_db().execute(
            "SELECT id FROM complaints WHERE complaint_code = ? AND user_id = ?",
            (code, session["user_id"])
        ).fetchone()
        if complaint:
            return redirect(url_for("complaint_detail", complaint_id=complaint["id"]))
        flash("No complaint with that ID was found in your account.", "warning")
    return render_template("track.html")


@app.route("/complaints/<int:complaint_id>")
@role_required("User")
def complaint_detail(complaint_id):
    complaint = get_db().execute(
        "SELECT * FROM complaints WHERE id = ? AND user_id = ?",
        (complaint_id, session["user_id"])
    ).fetchone()
    if not complaint:
        abort(404)
    return render_template("complaint_detail.html", complaint=complaint)


@app.route("/admin")
@role_required("Admin")
def admin_dashboard():
    db = get_db()
    complaints = db.execute(
        """SELECT c.*, u.full_name, u.email
           FROM complaints c JOIN users u ON u.id = c.user_id
           ORDER BY CASE c.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                    c.created_at DESC"""
    ).fetchall()
    counts = db.execute("""
        SELECT COUNT(*) AS total,
        SUM(CASE WHEN status='Pending' THEN 1 ELSE 0 END) AS pending,
        SUM(CASE WHEN status='In Progress' THEN 1 ELSE 0 END) AS progress,
        SUM(CASE WHEN status='Resolved' THEN 1 ELSE 0 END) AS resolved
        FROM complaints
    """).fetchone()
    users_count = db.execute("SELECT COUNT(*) FROM users WHERE role='User'").fetchone()[0]
    return render_template("admin_dashboard.html", complaints=complaints, counts=counts, users_count=users_count)


@app.route("/admin/complaints/<int:complaint_id>", methods=["GET", "POST"])
@role_required("Admin")
def admin_complaint_detail(complaint_id):
    db = get_db()
    complaint = db.execute(
        """SELECT c.*, u.full_name, u.email, u.phone
           FROM complaints c JOIN users u ON u.id=c.user_id WHERE c.id=?""",
        (complaint_id,)
    ).fetchone()
    if not complaint:
        abort(404)

    if request.method == "POST":
        status = request.form.get("status", "")
        priority = request.form.get("priority", "")
        if status not in STATUSES or priority not in PRIORITIES:
            flash("Choose valid status and priority values.", "danger")
            return redirect(url_for("admin_complaint_detail", complaint_id=complaint_id))
        db.execute(
            "UPDATE complaints SET status=?, priority=?, updated_at=? WHERE id=?",
            (status, priority, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), complaint_id)
        )
        db.commit()
        flash("Complaint updated successfully.", "success")
        return redirect(url_for("admin_complaint_detail", complaint_id=complaint_id))
    return render_template("admin_complaint_detail.html", complaint=complaint)


@app.route("/admin/complaints/<int:complaint_id>/delete", methods=["POST"])
@role_required("Admin")
def delete_complaint(complaint_id):
    db = get_db()
    complaint = db.execute("SELECT id FROM complaints WHERE id=?", (complaint_id,)).fetchone()
    if not complaint:
        abort(404)
    db.execute("DELETE FROM complaints WHERE id=?", (complaint_id,))
    db.commit()
    flash("Complaint deleted successfully.", "success")
    return redirect(url_for("admin_dashboard"))


@app.errorhandler(403)
def forbidden(_error):
    return render_template("error.html", code=403, message="You do not have permission to access this page."), 403


@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", code=404, message="The page or complaint you requested could not be found."), 404


@app.cli.command("init-db")
def init_db_command():
    init_db()
    print("Database initialized.")


@app.cli.command("create-admin")
def create_admin_command():
    """Create an administrator account interactively."""
    full_name = input("Admin full name: ").strip()
    email = input("Admin email: ").strip().lower()
    phone = input("Admin phone: ").strip()
    password = input("Admin password (minimum 8 characters): ")
    if not full_name or "@" not in email or len(phone) < 7 or len(password) < 8:
        print("Invalid details. Admin was not created.")
        return
    try:
        db = sqlite3.connect(DATABASE)
        db.execute(
            """INSERT INTO users (full_name,email,password_hash,phone,role,created_at)
               VALUES (?,?,?,?,?,?)""",
            (full_name,email,generate_password_hash(password),phone,"Admin",
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        db.commit()
        db.close()
        print("Admin account created.")
    except sqlite3.IntegrityError:
        print("That email address is already registered.")


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
