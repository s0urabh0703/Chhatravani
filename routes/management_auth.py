from utils.login_security import authenticate, start_session
import re
from flask import Blueprint, request, render_template, flash, redirect, url_for, abort
from flask_login import current_user, login_user, logout_user, login_required
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.exc import SQLAlchemyError
from models import User, College, ManagementProfile
from extensions import db
from routes.directory import resolve_college
from utils.form_security import check_form

management = Blueprint('management', __name__, url_prefix='/management')

def approved(user):
    p = user.management_profile
    return bool(user.role=='management' and user.is_active and p and p.verification_status=='Approved' and p.approved_college_id==user.college_id and user.college and user.college.is_active and user.college.verification_status=='Verified')

@management.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        check_form()
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); phone=request.form.get('phone','').strip(); password=request.form.get('password','')
        try:
            if not name or len(name)>150 or len(email)>120 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) or len(phone)>20 or not 8<=len(password)<=128 or password!=request.form.get('confirm_password'): raise ValueError('Check your registration details and passwords.')
            if User.query.filter_by(email=email).first(): raise ValueError('Email already registered.')
            college=resolve_college(request.form)
            if ManagementProfile.query.filter_by(approved_college_id=college.id).first(): raise ValueError('This college already has an approved administrator.')
            user=User(name=name,email=email,phone=phone,college_id=college.id,role='management',is_active_user=False,password_hash=generate_password_hash(password))
            db.session.add(user);db.session.flush();db.session.add(ManagementProfile(user_id=user.id,verification_status='Pending'));db.session.commit()
            flash('Registration submitted for manual approval.','success');return redirect(url_for('management.login'))
        except ValueError as exc: db.session.rollback();flash(str(exc),'danger')
        except SQLAlchemyError: db.session.rollback();flash('Registration could not be completed.','danger')
    return render_template('management_register.html')

@management.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        check_form()
        user=User.query.filter_by(email=request.form.get('email','').strip().lower(),role='management').first()
        if authenticate(user,request.form.get('password','')) and approved(user) and start_session(user): return redirect(url_for('management.dashboard'))
        flash('Invalid credentials or account unavailable.','danger')
    return render_template('management_login.html')

@management.get('/dashboard')
@login_required
def dashboard():
    if not approved(current_user): abort(403)
    from models import Complaint
    base = Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(college_id=current_user.college_id)
    counts = {key: base.filter_by(status=key).count() for key in ['Submitted','Acknowledged','In Progress','Resolved','Closed','Reopened']}
    counts.update(total=base.count(), public=base.filter_by(visibility='Public').count(), private=base.filter_by(visibility='Private').count())
    q=base
    for field in ('status','category','priority','visibility'):
        value=request.args.get(field,'').strip()
        if value: q=q.filter(getattr(Complaint,field)==value)
    search=request.args.get('q','').strip()[:200]
    if search: q=q.filter(db.or_(Complaint.title.contains(search,autoescape=True),Complaint.complaint_id.contains(search,autoescape=True)))
    page=q.order_by(Complaint.created_at.desc(),Complaint.id.desc()).paginate(page=request.args.get('page',1,type=int),per_page=25,error_out=False)
    categories=[x[0] for x in base.with_entities(Complaint.category).distinct().order_by(Complaint.category).all()]
    return render_template('management_dashboard.html',user=current_user,counts=counts,page=page,categories=categories)

@management.post('/logout')
@login_required
def logout():
    check_form();logout_user();return redirect(url_for('management.login'))
