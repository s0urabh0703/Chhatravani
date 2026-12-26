from datetime import datetime, timezone
from extensions import db


class ManagementProfile(db.Model):
    __tablename__ = 'management_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    designation = db.Column(db.String(150), nullable=True)
    verification_status = db.Column(db.String(30), nullable=False, default='Pending')
    # Only approved profiles occupy this unique college slot.
    approved_college_id = db.Column(db.Integer, db.ForeignKey('colleges.id'), unique=True, nullable=True)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    approved_at = db.Column(db.DateTime, nullable=True)
    rejection_reason = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    user = db.relationship('User', foreign_keys=[user_id], backref=db.backref('management_profile', uselist=False))
    __table_args__ = (db.CheckConstraint("(verification_status = 'Approved' AND approved_college_id IS NOT NULL) OR (verification_status IN ('Pending', 'Rejected', 'Suspended') AND approved_college_id IS NULL)", name='ck_management_approval_slot'),)
