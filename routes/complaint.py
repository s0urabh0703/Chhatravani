import os
import uuid

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import current_user
from utils.decorators import role_required

from werkzeug.utils import secure_filename

from PIL import Image

from extensions import db
from models.complaint import Complaint
from models.complaint_support import ComplaintSupport
from sqlalchemy.exc import IntegrityError
from flask import abort, session
import secrets
import hmac


complaint = Blueprint("complaint", __name__)


# ---------------------------------------------------------
# COMPLAINT IMAGE SETTINGS
# ---------------------------------------------------------

ALLOWED_COMPLAINT_EXTENSIONS = {
    "jpg",
    "jpeg",
    "png",
    "webp"
}

MAX_COMPLAINT_IMAGE_SIZE = 5 * 1024 * 1024


# ---------------------------------------------------------
# SUBMIT COMPLAINT
# ---------------------------------------------------------

@complaint.route("/student/complaint/new", methods=["GET", "POST"])
@role_required("student")
def create_complaint():

    # Verify that the student belongs to a college
    if current_user.college_id is None or not current_user.college or not current_user.college.is_active or (current_user.college.data_source == "User submitted" and current_user.college.verification_status != "Verified"):
        abort(403)

    if request.method == "POST":

        # -------------------------------------------------
        # GET FORM DATA
        # -------------------------------------------------

        title = request.form.get("title", "").strip()

        description = request.form.get(
            "description",
            ""
        ).strip()

        category = request.form.get(
            "category",
            ""
        ).strip()

        subcategory = request.form.get(
            "subcategory",
            ""
        ).strip()

        department = request.form.get(
            "department",
            ""
        ).strip()

        location = request.form.get(
            "location",
            ""
        ).strip()

        priority = request.form.get(
            "priority",
            "Medium"
        ).strip()

        visibility = request.form.get(
            "visibility",
            "Private"
        ).strip()
        is_anonymous = request.form.get("is_anonymous") == "on"

        evidence = request.files.get(
            "evidence_image"
        )

        # -------------------------------------------------
        # BASIC VALIDATION
        # -------------------------------------------------

        if not title:

            flash(
                "Complaint title is required.",
                "danger"
            )

            return render_template(
                "create_complaint.html"
            )

        if not description:

            flash(
                "Complaint description is required.",
                "danger"
            )

            return render_template(
                "create_complaint.html"
            )

        if not category:

            flash(
                "Please select a complaint category.",
                "danger"
            )

            return render_template(
                "create_complaint.html"
            )

        # -------------------------------------------------
        # EVIDENCE IMAGE VALIDATION
        # -------------------------------------------------

        evidence_filename = None

        if evidence and evidence.filename:

            # ---------------------------------------------
            # Check file size
            # ---------------------------------------------

            evidence.seek(
                0,
                os.SEEK_END
            )

            file_size = evidence.tell()

            evidence.seek(0)

            if file_size > MAX_COMPLAINT_IMAGE_SIZE:

                flash(
                    "Evidence image must be smaller than 5 MB.",
                    "danger"
                )

                return render_template(
                    "create_complaint.html"
                )

            # ---------------------------------------------
            # Clean original filename
            # ---------------------------------------------

            original_filename = secure_filename(
                evidence.filename
            )

            if "." not in original_filename:

                flash(
                    "Invalid evidence image format.",
                    "danger"
                )

                return render_template(
                    "create_complaint.html"
                )

            extension = (
                original_filename
                .rsplit(".", 1)[1]
                .lower()
            )

            # ---------------------------------------------
            # Check allowed extension
            # ---------------------------------------------

            if extension not in ALLOWED_COMPLAINT_EXTENSIONS:

                flash(
                    "Only JPG, JPEG, PNG and WEBP images are allowed.",
                    "danger"
                )

                return render_template(
                    "create_complaint.html"
                )

            # ---------------------------------------------
            # Verify actual image content
            # ---------------------------------------------

            from utils.private_files import save_image
            try:
                evidence_filename, file_path = save_image(evidence, 'complaint_images')
            except (OSError, ValueError, Image.DecompressionBombError):
                flash('Invalid or unsupported evidence image.', 'danger')
                return render_template('create_complaint.html')

        # -------------------------------------------------
        # GENERATE COMPLAINT ID
        # -------------------------------------------------

        complaint_id = (
            f"CHH-{uuid.uuid4().hex[:8].upper()}"
        )

        # -------------------------------------------------
        # CREATE DATABASE RECORD
        # -------------------------------------------------

        new_complaint = Complaint(

            complaint_id=complaint_id,

            title=title,

            description=description,

            category=category,

            subcategory=subcategory or None,

            department=department or None,

            location=location or None,

            priority=priority,

            status="Submitted",

            visibility=visibility,
            is_anonymous=is_anonymous,

            evidence_image=evidence_filename,

            student_id=current_user.id,

            college_id=current_user.college_id
        )

        db.session.add(
            new_complaint
        )

        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            if evidence_filename: file_path.unlink(missing_ok=True)
            raise

        # -------------------------------------------------
        # SUCCESS MESSAGE
        # -------------------------------------------------

        flash(
            f"Complaint submitted successfully. "
            f"Complaint ID: {complaint_id}",
            "success"
        )

        return redirect(
            url_for(
                "complaint.create_complaint"
            )
        )

    return render_template(
        "create_complaint.html"
    )

# ---------------------------------------------------------
# MY COMPLAINTS
# ---------------------------------------------------------

@complaint.route("/student/complaints")
@role_required("student")
def my_complaints():

    complaints = Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(
        student_id=current_user.id
    ).order_by(
        Complaint.created_at.desc()
    ).all()

    return render_template(
        "my_complaints.html",
        complaints=complaints
    )


# ---------------------------------------------------------
# COMPLAINT DETAILS
# ---------------------------------------------------------

@complaint.route(
    "/student/complaint/<string:complaint_id>"
)
@role_required("student")
def complaint_details(complaint_id):

    complaint_record = Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(
        complaint_id=complaint_id,
        student_id=current_user.id
    ).first_or_404()

    return render_template(
        "complaint_details.html",
        complaint=complaint_record
    )


# ---------------------------------------------------------
# PUBLIC COMPLAINTS FEED
# ---------------------------------------------------------

@complaint.route("/student/public-complaints")
@role_required("student")
def public_complaints():

    # Fetch public complaints
    complaints = Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(
        visibility="Public"
    ).order_by(
        Complaint.created_at.desc()
    ).all()

    complaint_ids = [
        item.id for item in complaints
    ]

    # Fetch total support counts
    support_counts = dict(
        db.session.query(
            ComplaintSupport.complaint_id,
            db.func.count(ComplaintSupport.id)
        ).filter(
            ComplaintSupport.complaint_id.in_(
                complaint_ids
            )
        ).group_by(
            ComplaintSupport.complaint_id
        ).all()
    )

    # Fetch complaints supported by current student
    supported_complaints = {
        row[0]
        for row in db.session.query(
            ComplaintSupport.complaint_id
        ).filter(
            ComplaintSupport.user_id == current_user.id,
            ComplaintSupport.complaint_id.in_(
                complaint_ids
            )
        ).all()
    }

    # Generate CSRF security token
    support_csrf_token = get_support_csrf_token()

    return render_template(
        "public_complaints.html",
        complaints=complaints,
        support_counts=support_counts,
        supported_complaints=supported_complaints,
        support_csrf_token=support_csrf_token
    )

# ---------------------------------------------------------
# COMMUNITY SUPPORT SECURITY
# ---------------------------------------------------------

def get_support_csrf_token():

    from utils.form_security import form_token
    return form_token()

    # ---------------------------------------------------------
# ADD OR REMOVE COMPLAINT SUPPORT
# ---------------------------------------------------------

@complaint.route(
    "/student/complaint/<int:complaint_id>/support",
    methods=["POST"]
)
@role_required("student")
def support_complaint(complaint_id):

    # -------------------------------------------------
    # VERIFY COLLEGE ASSOCIATION
    # -------------------------------------------------

    if current_user.college_id is None:

        abort(403)

    # -------------------------------------------------
    # VERIFY CSRF TOKEN
    # -------------------------------------------------

    expected_token = session.get("registration_csrf", "")
    submitted_token = request.form.get("csrf_token", "")

    if not expected_token or not hmac.compare_digest(
        expected_token.encode("utf-8"),
        submitted_token.encode("utf-8")
    ):
        abort(400)

    # -------------------------------------------------
    # FIND ELIGIBLE PUBLIC COMPLAINT
    # -------------------------------------------------

    complaint_record = Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(
        id=complaint_id,
        visibility="Public",
        college_id=current_user.college_id
    ).first_or_404()

    # -------------------------------------------------
    # PREVENT SELF SUPPORT
    # -------------------------------------------------

    if complaint_record.student_id == current_user.id:

        flash(
            "You cannot support your own complaint.",
            "warning"
        )

        return redirect(
            url_for("complaint.public_complaints")
        )

    # -------------------------------------------------
    # VALIDATE REQUESTED ACTION
    # -------------------------------------------------

    action = request.form.get("action")

    if action not in ("add", "remove"):

        abort(400)

    # -------------------------------------------------
    # CHECK EXISTING SUPPORT
    # -------------------------------------------------

    existing_support = ComplaintSupport.query.filter_by(
        complaint_id=complaint_record.id,
        user_id=current_user.id
    ).first()

    # -------------------------------------------------
    # REMOVE SUPPORT
    # -------------------------------------------------

    if action == "remove":

        if existing_support:

            db.session.delete(existing_support)
            db.session.commit()

            flash(
                "Your support has been removed.",
                "success"
            )

        else:

            flash(
                "You have not supported this complaint.",
                "info"
            )

    # -------------------------------------------------
    # ADD SUPPORT
    # -------------------------------------------------

    elif action == "add":

        if existing_support:

            flash(
                "You have already supported this complaint.",
                "info"
            )

        else:

            new_support = ComplaintSupport(
                complaint_id=complaint_record.id,
                user_id=current_user.id
            )

            db.session.add(new_support)

            try:

                db.session.commit()

                flash(
                    "Your support has been recorded.",
                    "success"
                )

            except IntegrityError:

                db.session.rollback()

                existing_support = (
                    ComplaintSupport.query.filter_by(
                        complaint_id=complaint_record.id,
                        user_id=current_user.id
                    ).first()
                )

                if existing_support:

                    flash(
                        "You have already supported this complaint.",
                        "info"
                    )

                else:

                    raise

    # -------------------------------------------------
    # RETURN TO PUBLIC COMPLAINTS
    # -------------------------------------------------

    return redirect(
        url_for("complaint.public_complaints")
    )
