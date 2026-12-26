from utils.login_security import authenticate, start_session
import os
import uuid
import re

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from flask import current_app

from utils.decorators import role_required

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image

from models.user import User
from models.college import College

from extensions import db
from routes.directory import resolve_college
from utils.form_security import check_form

auth = Blueprint("auth", __name__)
ALLOWED_PROFILE_EXTENSIONS = {
    "jpg",
    "jpeg",
    "png",
    "webp"
}

MAX_PROFILE_PHOTO_SIZE = 5 * 1024 * 1024


@auth.route("/student/login", methods=["GET", "POST"])
def student_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if not authenticate(user, password) or user.role != "student" or not start_session(user):
            flash("Invalid credentials or account unavailable.", "danger")
            return render_template("login.html")

        return redirect(url_for("student_dashboard"))

    return render_template("login.html")


@auth.route("/student/register", methods=["GET", "POST"])
def student_register():

    colleges = []

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        student_id = request.form.get("student_id", "").strip()
        college_id = request.form.get("college_id", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password", ""
        )

        # Validate required fields
        if not name or not email or not password:
            flash(
                "Please fill in all required fields.",
                "danger"
            )
            return render_template(
                "register.html",
                colleges=colleges
            )

        # Validate field lengths
        if (
            len(name) > 150
            or len(email) > 120
            or len(phone) > 20
            or len(student_id) > 100
        ):
            flash(
                "One or more fields exceed the allowed length.",
                "danger"
            )
            return render_template(
                "register.html",
                colleges=colleges
            )

        # Validate basic email format
        email_pattern = r"[^@\s]+@[^@\s]+\.[^@\s]+"

        if not re.fullmatch(email_pattern, email):
            flash("Please enter a valid email address.", "danger")
            return render_template(
                "register.html",
                colleges=colleges
            )

        # Validate password length
        if len(password) < 8 or len(password) > 128:
            flash(
                "Password must contain 8 to 128 characters.",
                "danger"
            )
            return render_template(
                "register.html",
                colleges=colleges
            )

        # Validate password confirmation
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template(
                "register.html",
                colleges=colleges
            )

        # Check for an existing account
        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:
            flash(
                "An account with this email already exists.",
                "danger"
            )
            return render_template(
                "register.html",
                colleges=colleges
            )

        try:
            check_form()
            selected_college = resolve_college(request.form)
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), 'danger')
            return render_template('register.html', colleges=colleges)
        except SQLAlchemyError:
            db.session.rollback()
            flash('Unable to register institution. Please retry.', 'danger')
            return render_template('register.html', colleges=colleges)

        # Create the student account
        new_user = User(
            name=name,
            email=email,
            phone=phone,
            student_id=student_id,
            college_id=selected_college.id,
            password_hash=generate_password_hash(password),
            role="student",
            is_active_user=True
        )

        try:
            db.session.add(new_user)
            db.session.commit()

        except IntegrityError:
            db.session.rollback()

            if User.query.filter_by(email=email).first():
                flash(
                    "An account with this email already exists.",
                    "danger"
                )
            else:
                current_app.logger.exception(
                    "Student registration integrity error"
                )
                flash(
                    "Registration could not be completed.",
                    "danger"
                )

            return render_template(
                "register.html",
                colleges=colleges
            )

        except SQLAlchemyError:
            db.session.rollback()

            current_app.logger.exception(
                "Student registration failed"
            )

            flash(
                "Registration failed. Please try again later.",
                "danger"
            )
            return render_template(
                "register.html",
                colleges=colleges
            )

        flash(
            "Registration successful! You can now log in.",
            "success"
        )

        return redirect(url_for("auth.student_login"))

    return render_template(
        "register.html",
        colleges=colleges
    )

@auth.route("/student/profile", methods=["GET", "POST"])
@role_required("student")
def student_profile():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        student_id = request.form.get("student_id", "").strip()

        if not name:
            flash("Name cannot be empty.", "danger")

            return render_template(
                "profile.html",
                user=current_user
            )
        

        # Validate profile field lengths
        if (
            len(name) > 150
            or len(phone) > 20
            or len(student_id) > 100
        ):
            flash(
                "One or more fields exceed the allowed length.",
                "danger"
            )

            return render_template(
                "profile.html",
                user=current_user
            )


        # Update basic profile information
        current_user.name = name
        current_user.phone = phone
        current_user.student_id = student_id


        # Handle profile photo
        photo = request.files.get("profile_photo")

        if photo and photo.filename:

            # Check file size
            photo.seek(0, os.SEEK_END)
            file_size = photo.tell()
            photo.seek(0)

            if file_size > MAX_PROFILE_PHOTO_SIZE:

                flash(
                    "Profile photo must be smaller than 5 MB.",
                    "danger"
                )

                return render_template(
                    "profile.html",
                    user=current_user
                )


            # Check extension
            original_filename = secure_filename(photo.filename)

            if "." not in original_filename:

                flash(
                    "Invalid profile photo format.",
                    "danger"
                )

                return render_template(
                    "profile.html",
                    user=current_user
                )


            extension = original_filename.rsplit(".", 1)[1].lower()

            if extension not in ALLOWED_PROFILE_EXTENSIONS:

                flash(
                    "Only JPG, JPEG, PNG and WEBP images are allowed.",
                    "danger"
                )

                return render_template(
                    "profile.html",
                    user=current_user
                )


            from utils.private_files import save_image
            try:
                new_filename, file_path = save_image(photo, 'profile_photos')
            except (OSError, ValueError, Image.DecompressionBombError):
                flash('Invalid or unsupported profile image.', 'danger')
                return render_template('profile.html', user=current_user)
            current_user.profile_photo = new_filename
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            if photo and photo.filename: file_path.unlink(missing_ok=True)
            raise

        flash(
            "Profile updated successfully.",
            "success"
        )

        return redirect(
            url_for("auth.student_profile")
        )


    return render_template(
        "profile.html",
        user=current_user
    )

@auth.route("/student/logout", methods=["POST"])
@role_required("student")
def student_logout():

    logout_user()

    return redirect(url_for("home"))