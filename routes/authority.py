from utils.login_security import authenticate, start_session
from datetime import datetime, timedelta, timezone
from flask import Blueprint, abort, request, render_template, redirect, url_for, flash
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash
from extensions import db
from models import Complaint, ComplaintResponse, User, College
from routes.workflow import activity, history, record
from utils.form_security import check_form

authority = Blueprint('authority', __name__)

def eligible(c):
    return bool(c.created_at and datetime.now(timezone.utc).replace(tzinfo=None) >= c.created_at + timedelta(days=5)
        and c.status in ('Submitted','Under Review') and not c.acknowledged_at
        and not c.college_response and not c.escalated_at
        and not ComplaintResponse.query.filter_by(complaint_id=c.id).first())

def overdue(c):
    return bool(c.escalated_at and c.higher_authority_action_deadline and c.status not in ('Resolved','Closed') and datetime.now(timezone.utc).replace(tzinfo=None) >= c.higher_authority_action_deadline)

@authority.post('/student/complaint/<cid>/escalate')
@login_required
def escalate(cid):
    check_form(); c=record(cid,lock=True)
    reason=request.form.get('reason','').strip()
    if not eligible(c) or not 0<len(reason)<=5000: abort(400)
    c.escalation_eligible_at=c.created_at+timedelta(days=5)
    c.escalated_at=datetime.now(timezone.utc).replace(tzinfo=None); c.escalated_by=current_user.id
    c.escalation_state='Escalated'; c.escalation_reason=reason
    activity(c,c.status,'Escalated',reason); db.session.commit()
    flash('Escalation submitted.','success')
    return redirect(url_for('complaint.complaint_details',complaint_id=cid))

@authority.route('/authority/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        check_form()
        u=User.query.filter_by(email=request.form.get('email','').strip().lower(),role='higher_authority',is_active_user=True).first()
        if authenticate(u,request.form.get('password','')) and start_session(u): return redirect(url_for('authority.dashboard'))
        flash('Invalid credentials.','danger')
    return render_template('authority_login.html')

def guard():
    if current_user.role!='higher_authority' or not current_user.is_active: abort(403)

@authority.post('/authority/logout')
@login_required
def logout():
    guard(); check_form(); logout_user(); return redirect(url_for('authority.login'))

@authority.get('/authority/dashboard')
@login_required
def dashboard():
    guard(); base=Complaint.query.filter(Complaint.college.has(is_archived=False)).filter(Complaint.escalated_at.isnot(None)); q=base
    college=request.args.get('college',type=int)
    if college: q=q.filter_by(college_id=college)
    if request.args.get('overdue')=='1': q=q.filter(Complaint.higher_authority_action_deadline<=datetime.now(timezone.utc).replace(tzinfo=None),Complaint.status.notin_(['Resolved','Closed']))
    page=q.order_by(Complaint.escalated_at.desc()).paginate(page=max(1,request.args.get('page',1,type=int)),per_page=25,error_out=False)
    return render_template('authority_dashboard.html',page=page,colleges=College.query.filter(College.id.in_(base.with_entities(Complaint.college_id))).order_by(College.name).all())

@authority.route('/authority/complaints/<cid>',methods=['GET','POST'])
@login_required
def detail(cid):
    guard(); q=Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(complaint_id=cid).filter(Complaint.escalated_at.isnot(None))
    c=(q.with_for_update() if request.method=='POST' else q).first_or_404()
    if request.method=='POST':
        check_form(); action=request.form.get('action'); message=request.form.get('message','').strip()
        if c.status in ('Closed','Resolved') or not 0<len(message)<=5000: abort(400)
        now=datetime.now(timezone.utc).replace(tzinfo=None)
        if action=='instruction':
            days=request.form.get('days',type=int)
            if days is None or not 1<=days<=90 or overdue(c): abort(400)
            c.higher_authority_action_deadline=now+timedelta(days=days); c.escalation_state='Under Review'
        elif action=='followup' and overdue(c):
            c.escalation_state='Further Intervention'
        else: abort(400)
        c.higher_authority_reviewed_at=c.higher_authority_reviewed_at or now
        c.higher_authority_response=message
        db.session.add(ComplaintResponse(complaint_id=c.id,responded_by=current_user.id,response_text=message,response_type='Authority instruction' if action=='instruction' else 'Authority follow-up'))
        activity(c,c.status,'Authority instruction' if action=='instruction' else 'Authority follow-up',message + (f' | Deadline UTC: {c.higher_authority_action_deadline}' if action=='instruction' else ' | Deadline missed'))
        db.session.commit(); flash('Intervention recorded.','success'); return redirect(url_for('authority.detail',cid=cid))
    responses,activities=history(c)
    return render_template('authority_detail.html',c=c,responses=responses,activities=activities)
