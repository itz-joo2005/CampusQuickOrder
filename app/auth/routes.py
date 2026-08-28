import re

from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from app.extensions import db
from app.models import User

auth_bp = Blueprint("auth", __name__)

USN_RE = re.compile(r"^[A-Za-z0-9]{3,20}$")


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        usn_raw = request.form.get("usn", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        usn = usn_raw.upper()  # normalize so "1mp23ai036" and "1MP23AI036" are the same account

        if not USN_RE.match(usn):
            flash("USN must be 3-20 letters/numbers with no spaces.", "error")
            return render_template("auth/signup.html")

        if len(password) < 4:
            flash("Password must be at least 4 characters.", "error")
            return render_template("auth/signup.html")

        if User.query.filter_by(usn=usn).first():
            flash("An account with that USN already exists.", "error")
            return render_template("auth/signup.html")

        user = User(usn=usn, full_name=full_name, email=email, role="student", coin_balance=100)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        session.clear()
        session["user_id"] = user.id
        session["role"] = user.role
        flash("Welcome! You're successfully signed up and logged in.", "success")
        return redirect(url_for("student.dashboard"))

    return render_template("auth/signup.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usn = request.form.get("usn", "").strip().upper()
        password = request.form.get("password", "")

        user = User.query.filter_by(usn=usn).first()
        if user and user.check_password(password):
            session.clear()
            session["user_id"] = user.id
            session["role"] = user.role
            if user.is_staff:
                flash("Welcome back! You're logged in as staff.", "success")
                return redirect(url_for("staff.orders"))
            flash("Welcome back!", "success")
            return redirect(url_for("student.dashboard"))

        flash("Invalid USN or password.", "error")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
