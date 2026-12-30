from extensions import db
from datetime import datetime, timezone


class College(db.Model):
    __tablename__ = "colleges"
    __table_args__ = (
    db.UniqueConstraint(
        "aishe_code",
        name="uq_colleges_aishe_code"
    ),
)

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(300), nullable=False)

    aishe_code = db.Column(
    db.String(50),
    nullable=True
)

    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=True)

    # Institutional location
    address = db.Column(db.String(300), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    district = db.Column(db.String(100), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    pin_code = db.Column(db.String(6), nullable=True)

    # Institutional classification
    institution_type = db.Column(
        db.String(100),
        nullable=True
    )

    ownership_type = db.Column(
        db.String(100),
        nullable=True
    )

    affiliated_university = db.Column(
        db.String(250),
        nullable=True
    )

    website = db.Column(
        db.String(255),
        nullable=True
    )

    # Directory source
    data_source = db.Column(
        db.String(100),
        nullable=True
    )

    # Institution verification
    verification_status = db.Column(
        db.String(30),
        nullable=False,
        default="Pending"
    )

    is_active = db.Column(
        db.Boolean,
        default=True
    )

    is_archived = db.Column(db.Boolean, nullable=False, default=False, server_default="0")

    created_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None)
    )

    # Existing relationships
    students = db.relationship(
        "User",
        backref="college",
        lazy=True
    )

    complaints = db.relationship(
        "Complaint",
        backref="college",
        lazy=True
    )

    def __repr__(self):
        return f"<College {self.name}>"
