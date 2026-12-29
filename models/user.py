from extensions import db
from flask_login import UserMixin
from datetime import datetime, timezone


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(150), nullable=False)

    email = db.Column(db.String(120), unique=True, nullable=False)

    phone = db.Column(db.String(20), nullable=True)

    password_hash = db.Column(db.String(255), nullable=False)

    profile_photo = db.Column(db.String(255), nullable=True)

    student_id = db.Column(db.String(100), nullable=True)

    role = db.Column(
        db.String(30),
        nullable=False,
        default="student"
    )

    college_id = db.Column(
        db.Integer,
        db.ForeignKey("colleges.id"),
        nullable=True
    )

    is_active_user = db.Column(
        db.Boolean,
        default=True
    )

    session_version = db.Column(db.String(64), nullable=False, default="0", server_default="0")

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )

    complaints = db.relationship(
        "Complaint",
        foreign_keys="Complaint.student_id",
        backref="student",
        lazy=True
    )

    # -------------------------------------------------
    # FLASK-LOGIN ACCOUNT ACTIVATION
    # -------------------------------------------------

    @property
    def is_active(self):
        return bool(self.is_active_user and (self.college_id is None or (self.college and not self.college.is_archived)))

    def __repr__(self):
        return f"<User {self.email}>"
