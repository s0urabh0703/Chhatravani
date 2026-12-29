from flask import Flask, render_template, session
from flask_login import login_required, current_user
from flask_migrate import Migrate

from config import Config
from extensions import db, login_manager
from models import College, User, Complaint
from utils.decorators import role_required

migrate = Migrate()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    from production_security import configure_security
    configure_security(app.config)

    from owner_gateway import install_owner_gateway
    install_owner_gateway(app)

    from security_monitor import install_security_monitor
    install_security_monitor(app)

    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    login_manager.login_view = "auth.student_login"

    from routes.auth import auth
    from routes.complaint import complaint

    app.register_blueprint(auth)
    app.register_blueprint(complaint)
    from routes.directory import directory
    from routes.management_auth import management
    from utils.management_commands import register_commands
    from utils.form_security import form_token
    app.register_blueprint(directory)
    app.register_blueprint(management)
    app.jinja_env.globals['form_token'] = form_token
    register_commands(app)
    from routes.workflow import workflow
    from flask import request, abort
    app.register_blueprint(workflow)
    from routes.authority import authority, eligible, overdue
    from utils.authority_commands import register_authority_commands
    app.register_blueprint(authority)
    app.jinja_env.globals.update(escalation_eligible=eligible, escalation_overdue=overdue)
    register_authority_commands(app)
    from routes.accountability import accountability
    app.register_blueprint(accountability)
    from routes.analytics import analytics
    app.register_blueprint(analytics)
    from routes.ml_assistant import ml_assistant
    app.register_blueprint(ml_assistant)
    from routes.ml_readiness import ml_readiness
    app.register_blueprint(ml_readiness)

    from routes.admin import admin, register_admin_commands
    app.register_blueprint(admin)
    register_admin_commands(app)

    @app.before_request
    def require_production_https():
        if app.config["APP_ENV"] == "production" and not request.is_secure:
            abort(400)

    @app.before_request
    def enforce_csrf():
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            from utils.form_security import check_form
            check_form()
            if request.endpoint in ("auth.student_login", "management.login", "authority.login", "admin.login"):
                from utils.login_security import throttle_login
                if request.endpoint == "admin.login":
                    from utils.owner_turnstile import verify_owner_challenge
                    verify_owner_challenge()
                throttle_login()

    @app.before_request
    def block_direct_evidence():
        if request.endpoint == "static":
            name = request.view_args.get("filename", "").replace(chr(92), "/")
            if any(part in ("complaint_images", "profile_photos", "resolution_evidence") for part in name.lower().split("/")):
                abort(404)

    @app.after_request
    def private_evidence_cache(response):
        from browser_security import apply_browser_security
        apply_browser_security(
            response.headers,
            production=app.config['APP_ENV'] == 'production',
            secure=request.is_secure,
            static=request.endpoint == 'static',
        )
        return response

    @app.route("/")
    def home():
        return render_template("home.html")

    
    @app.route("/student/dashboard")
    @role_required("student")
    def student_dashboard():

        complaints = Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(
            student_id=current_user.id
        )

        total_complaints = complaints.count()

        pending_complaints = complaints.filter(
            Complaint.status.in_([
                "Submitted",
                "Under Review",
                "Acknowledged",
                "In Progress",
                "Reopened"
            ])
        ).count()

        resolved_complaints = complaints.filter(
            Complaint.status.in_([
                "Resolved",
                "Closed"
            ])
        ).count()

        recent_complaints = complaints.order_by(
            Complaint.created_at.desc()
        ).limit(5).all()

        return render_template(
            "student_dashboard.html",
            user=current_user,
            total_complaints=total_complaints,
            pending_complaints=pending_complaints,
            resolved_complaints=resolved_complaints,
            verified_issues=0,
            recent_complaints=recent_complaints
        )


    return app


app = create_app()



@login_manager.user_loader
def load_user(user_id):

    # Validate the session user ID
    try:
        user_id = int(user_id)

        if user_id <= 0 or user_id > 2147483647:
            raise ValueError

    except (TypeError, ValueError, OverflowError):
        session.clear()
        session["_remember"] = "clear"
        return None

    # Retrieve the user from the database
    user = db.session.get(User, user_id)

    # Reject nonexistent or inactive accounts
    if user is None or not user.is_active:
        session.clear()
        session["_remember"] = "clear"
        return None

    from utils.login_security import session_valid
    if not session_valid(user):
        session.clear()
        session["_remember"] = "clear"
        return None
    if user.role == "management":
        from routes.management_auth import approved
        if not approved(user):
            session.clear()
            session["_remember"] = "clear"
            return None

    # Return the authenticated active user
    return user



if __name__ == "__main__":
    if app.config["APP_ENV"] == "production":
        raise SystemExit("Use the approved production WSGI server, not python app.py")
    app.run(host="127.0.0.1", debug=False)
