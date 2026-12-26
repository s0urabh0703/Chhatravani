from datetime import datetime, timezone

from extensions import db


class ComplaintSupport(db.Model):

    __tablename__ = "complaint_supports"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    complaint_id = db.Column(
        db.Integer,
        db.ForeignKey("complaints.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False
    )

    __table_args__ = (
        db.UniqueConstraint(
            "complaint_id",
            "user_id",
            name="uq_complaint_user_support"
        ),
    )

    def __repr__(self):
        return (
            f"<ComplaintSupport "
            f"complaint={self.complaint_id} "
            f"user={self.user_id}>"
        )