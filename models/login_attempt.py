from extensions import db

class LoginAttempt(db.Model):
    __tablename__ = 'login_attempts'
    bucket = db.Column(db.String(64), primary_key=True)
    window_id = db.Column(db.BigInteger, primary_key=True)
    attempts = db.Column(db.Integer, nullable=False)
    __table_args__ = (db.Index('ix_login_attempts_window', 'window_id'),)
