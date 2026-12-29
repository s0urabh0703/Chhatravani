from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from flask import Blueprint, abort, current_app, request, render_template, redirect, url_for, flash, send_from_directory
from flask_login import current_user, login_required
from PIL import Image
from extensions import db
from models import Complaint, ComplaintActivity, ComplaintResponse, ComplaintSupport
from routes.management_auth import approved
from utils.form_security import check_form

workflow = Blueprint('workflow', __name__)
TRANSITIONS = {'Submitted': ['Acknowledged'], 'Under Review': ['Acknowledged'], 'Acknowledged': ['In Progress'], 'In Progress': ['Resolved'], 'Reopened': ['In Progress']}

def management_only():
    if not approved(current_user): abort(403)

def record(cid, management=False, lock=False):
    q = Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(complaint_id=cid)
    if management:
        management_only(); q = q.filter_by(college_id=current_user.college_id)
    else:
        if current_user.role != 'student' or not current_user.is_active: abort(403)
        q = q.filter_by(student_id=current_user.id)
    return (q.with_for_update() if lock else q).first_or_404()

def history(c):
    return (ComplaintResponse.query.filter_by(complaint_id=c.id).order_by(ComplaintResponse.id).all(), ComplaintActivity.query.filter_by(complaint_id=c.id).order_by(ComplaintActivity.id).all())

def activity(c, old, action, description):
    db.session.add(ComplaintActivity(complaint_id=c.id, performed_by=current_user.id, action_type=action, old_status=old, new_status=c.status, description=description))

@workflow.route('/management/complaints/<cid>', methods=['GET','POST'])
@login_required
def detail(cid):
    c = record(cid, True, request.method == 'POST')
    if request.method == 'POST':
        check_form()
        action = request.form.get('action',''); message = request.form.get('message','').strip(); old = c.status
        if old in ('Closed','Resolved') or action not in ['Reply'] + TRANSITIONS.get(old, []): abort(400)
        if not message or len(message)>5000: abort(400)
        upload = request.files.get('evidence'); filename = None; path = None
        if upload and upload.filename:
            if action != 'Resolved': abort(400)
            from utils.private_files import save_image
            try: filename,path=save_image(upload.stream,'resolution_evidence')
            except (OSError, ValueError, Image.DecompressionBombError): abort(400)
        now=datetime.now(timezone.utc).replace(tzinfo=None)
        if action!='Reply': c.status=action
        if action=='Acknowledged' and not c.acknowledged_at: c.acknowledged_at=now
        if action=='In Progress' and not c.in_progress_at: c.in_progress_at=now
        if action=='Resolved': c.resolved_at=now
        c.college_response=message
        db.session.add(ComplaintResponse(complaint_id=c.id,responded_by=current_user.id,response_text=message,response_type=action,evidence_path=filename))
        activity(c,old,action,'Official administration response recorded.')
        try: db.session.commit()
        except Exception:
            db.session.rollback()
            if path: path.unlink(missing_ok=True)
            raise
        flash('Complaint updated.','success'); return redirect(url_for('workflow.detail',cid=cid))
    responses, activities=history(c)
    return render_template('management_detail.html',c=c,responses=responses,activities=activities,actions=TRANSITIONS.get(c.status,[]),support=ComplaintSupport.query.filter_by(complaint_id=c.id).count())

@workflow.post('/student/complaint/<cid>/resolution')
@login_required
def resolution(cid):
    check_form(); c=record(cid,lock=True)
    if c.status!='Resolved': abort(400)
    action=request.form.get('action'); reason=request.form.get('reason','').strip()
    if action=='close': c.status='Closed'; c.closed_at=datetime.now(timezone.utc).replace(tzinfo=None); reason='Student accepted resolution.'; c.escalation_state='Closed' if c.escalated_at else c.escalation_state
    elif action=='reopen' and 0<len(reason)<=5000: c.status='Reopened'; c.closed_at=None
    else: abort(400)
    activity(c,'Resolved',c.status,reason); db.session.commit(); flash('Resolution decision recorded.','success')
    return redirect(url_for('complaint.complaint_details',complaint_id=cid))

def evidence_record(cid):
    return record(cid, current_user.role=='management')

@workflow.get('/evidence/<cid>')
@login_required
def evidence(cid):
    c=evidence_record(cid)
    if not c.evidence_image or (current_user.role=='management' and c.is_anonymous): abort(404)
    from utils.private_files import download
    return download('complaint_images',c.evidence_image)

@workflow.get('/evidence/<cid>/response/<int:rid>')
@login_required
def response_evidence(cid,rid):
    c=evidence_record(cid); r=ComplaintResponse.query.filter_by(id=rid,complaint_id=c.id).first_or_404()
    if not r.evidence_path: abort(404)
    from utils.private_files import download
    return download('resolution_evidence',r.evidence_path)

@workflow.get('/private/profile-photo')
@login_required
def profile_photo():
    from utils.private_files import download
    return download('profile_photos',current_user.profile_photo,False)
