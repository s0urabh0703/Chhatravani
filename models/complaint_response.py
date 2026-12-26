from datetime import datetime, timezone
from extensions import db


class ComplaintResponse(db.Model):
    __tablename__ = 'complaint_responses'

    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey('complaints.id'), nullable=False, index=True)
    responded_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    response_text = db.Column(db.Text, nullable=False)
    response_type = db.Column(db.String(30), nullable=False)
    evidence_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    complaint = db.relationship('Complaint', backref='official_responses')
    author = db.relationship('User', foreign_keys=[responded_by])
