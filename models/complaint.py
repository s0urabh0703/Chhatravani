from extensions import db
from datetime import datetime, timezone


class Complaint(db.Model):
    __tablename__ = "complaints"

    # ---------------------------------------------------------
    # BASIC IDENTIFICATION
    # ---------------------------------------------------------

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    complaint_id = db.Column(
        db.String(30),
        unique=True,
        nullable=False
    )

    # ---------------------------------------------------------
    # COMPLAINT INFORMATION
    # ---------------------------------------------------------

    title = db.Column(
        db.String(200),
        nullable=False
    )

    description = db.Column(
        db.Text,
        nullable=False
    )

    category = db.Column(
        db.String(100),
        nullable=False
    )

    subcategory = db.Column(
        db.String(100),
        nullable=True
    )

    department = db.Column(
        db.String(100),
        nullable=True
    )

    location = db.Column(
        db.String(200),
        nullable=True
    )

    priority = db.Column(
        db.String(30),
        default="Medium",
        nullable=False
    )

    # ---------------------------------------------------------
    # COMPLAINT STATUS
    # ---------------------------------------------------------

    status = db.Column(
        db.String(30),
        default="Submitted",
        nullable=False
    )

    # ---------------------------------------------------------
    # VISIBILITY
    # ---------------------------------------------------------

    visibility = db.Column(
        db.String(30),
        default="Private",
        nullable=False
    )
    is_anonymous = db.Column(
    db.Boolean,
    nullable=False,
    default=False,
    server_default="0"
)

    # ---------------------------------------------------------
    # EVIDENCE
    # ---------------------------------------------------------

    evidence_image = db.Column(
        db.String(255),
        nullable=True
    )

    # ---------------------------------------------------------
    # STUDENT AND COLLEGE
    # ---------------------------------------------------------

    student_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    college_id = db.Column(
        db.Integer,
        db.ForeignKey("colleges.id"),
        nullable=False
    )

    # ---------------------------------------------------------
    # IMPORTANT TIMESTAMPS
    # ---------------------------------------------------------

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False
    )

    acknowledged_at = db.Column(
        db.DateTime,
        nullable=True
    )

    in_progress_at = db.Column(
        db.DateTime,
        nullable=True
    )

    resolved_at = db.Column(
        db.DateTime,
        nullable=True
    )

    closed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # ---------------------------------------------------------
    # ESCALATION TIMESTAMPS
    # ---------------------------------------------------------

    escalation_eligible_at = db.Column(
        db.DateTime,
        nullable=True
    )

    escalated_at = db.Column(
        db.DateTime,
        nullable=True
    )

    higher_authority_reviewed_at = db.Column(
        db.DateTime,
        nullable=True
    )

    # ---------------------------------------------------------
    # ESCALATION INFORMATION
    # ---------------------------------------------------------

    escalation_state = db.Column(
        db.String(40),
        default="Not Eligible",
        nullable=False
    )

    escalation_reason = db.Column(
        db.Text,
        nullable=True
    )

    escalated_by = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    # ---------------------------------------------------------
    # COLLEGE RESPONSE
    # ---------------------------------------------------------

    college_response = db.Column(
        db.Text,
        nullable=True
    )

    # ---------------------------------------------------------
    # HIGHER AUTHORITY RESPONSE
    # ---------------------------------------------------------

    higher_authority_response = db.Column(
        db.Text,
        nullable=True
    )

    higher_authority_action_deadline = db.Column(
        db.DateTime,
        nullable=True
    )

    # ---------------------------------------------------------
    # REPRESENTATION
    # ---------------------------------------------------------

    def __repr__(self):
        return f"<Complaint {self.complaint_id}>"