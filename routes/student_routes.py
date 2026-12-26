from flask import Blueprint, render_template, request, redirect, url_for, flash

from werkzeug.security import generate_password_hash

from extensions import db
from models import User, College


student_bp = Blueprint(
    "student",
    __name__,
    url_prefix="/student"
)


@student_bp.route("/login")
def login():
    return render_template("student/login.html")


@student_bp.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        student_id = request.form.get("student_id", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        college_name = request.form.get("college_name", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Basic validation
        if not name or not student_id or not email or not college_name:
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("student.register"))

        # Password validation
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("student.register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("student.register"))

        # Check duplicate email
        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("An account with this email already exists.", "danger")
            return redirect(url_for("student.register"))

        # Check duplicate student ID
        existing_student = User.query.filter_by(
            student_id=student_id
        ).first()

        if existing_student:
            flash("This Student ID is already registered.", "danger")
            return redirect(url_for("student.register"))

        # Find existing college
        college = College.query.filter(
            db.func.lower(College.name) == college_name.lower()
        ).first()

        # Create college if it does not exist
        if not college:

            college = College(
                name=college_name,
                verification_status="Pending"
            )

            db.session.add(college)
            db.session.flush()

        # Create student
        new_user = User(
            name=name,
            email=email,
            phone=phone,
            student_id=student_id,
            password_hash=generate_password_hash(password),
            role="student",
            college_id=college.id
        )

        db.session.add(new_user)
        db.session.commit()

        flash(
            "Account created successfully. You can now log in.",
            "success"
        )

        return redirect(url_for("student.login"))

    return render_template("student/register.html")