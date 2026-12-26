from datetime import datetime, timezone
from extensions import db


class ComplaintActivity(db.Model):
    __tablename__ = 'complaint_activity'

    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey('complaints.id'), nullable=False, index=True)
    performed_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    action_type = db.Column(db.String(50), nullable=False)
    old_status = db.Column(db.String(30), nullable=True)
    new_status = db.Column(db.String(30), nullable=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    complaint = db.relationship('Complaint', backref='activity_history')
    actor = db.relationship('User', foreign_keys=[performed_by])
