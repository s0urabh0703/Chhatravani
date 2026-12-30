"""Owner-only records, registered on the existing MFA-protected blueprint."""
import json
from datetime import datetime, timezone
from flask import abort, request, render_template, redirect, url_for
from flask_login import current_user
from sqlalchemy import or_, text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash
from extensions import db
from models import College, User, ManagementProfile, Complaint
from routes.admin import admin
from routes.directory import STATES
from utils.login_security import revoke_sessions
import re

FIELDS = {'name':300,'state':100,'district':100,'city':100,'address':300,'pin_code':6,'aishe_code':50}

def audit(action, target, before, after, reason):
    db.session.execute(text('INSERT INTO owner_audit (actor_id, action, target_id, before_data, after_data, reason, created_at) VALUES (:actor,:action,:target,:before,:after,:reason,:now)'), dict(actor=current_user.id,action=action,target=target,before=json.dumps(before),after=json.dumps(after),reason=reason,now=datetime.now(timezone.utc).replace(tzinfo=None)))

def confirm():
    from utils.login_security import throttle_login
    throttle_login()
    password=request.form.get('password','')
    reason=request.form.get('reason','').strip()
    if not 1 <= len(password) <= 128 or not check_password_hash(current_user.password_hash,password): abort(403)
    if not 5 <= len(reason) <= 500: abort(400,'Provide a reason (5–500 characters).')
    return reason

def commit():
    try: db.session.commit()
    except IntegrityError:
        db.session.rollback(); abort(409,'Conflicting record. No changes saved.')

@admin.get('/colleges')
def colleges():
    q=College.query
    term=request.args.get('q','').strip()[:300]
    if term: q=q.filter(or_(College.name.contains(term,autoescape=True),College.aishe_code.contains(term,autoescape=True),College.district.contains(term,autoescape=True)))
    state=request.args.get('state','')
    if state: q=q.filter_by(state=state)
    pending=request.args.get('pending')=='1'
    if pending: q=q.filter_by(data_source='User submitted',verification_status='Pending',is_archived=False)
    page=q.order_by(College.id).paginate(page=max(1,min(request.args.get('page',1,type=int),100000)),per_page=30,error_out=False)
    return render_template('admin/records.html',kind='colleges',page=page,term=term,state=state,pending=pending)

@admin.route('/colleges/<int:record_id>',methods=['GET','POST'])
@admin.route('/colleges/new',defaults={'record_id':None},methods=['GET','POST'])
def college_record(record_id):
    c=College.query.filter_by(id=record_id).with_for_update().first() if record_id is not None and request.method=='POST' else (db.session.get(College,record_id) if record_id is not None else None)
    if record_id is not None and c is None: abort(404)
    if request.method=='POST':
        reason=confirm(); action=request.form.get('action')
        before={k:getattr(c,k) for k in (*FIELDS,'verification_status','is_active','is_archived')} if c else {}
        if c and c.is_archived and action != 'restore': abort(409,'Restore institution first.')
        if c and action=='archive':
            if c.is_active or User.query.filter_by(college_id=c.id,is_active_user=True).with_for_update().first() or ManagementProfile.query.filter_by(approved_college_id=c.id).first(): abort(409,'Deactivate institution and accounts first.')
            c.is_archived=True
        elif c and action=='restore':
            if not c.is_archived: abort(409)
            c.is_archived=False; c.is_active=False
        elif action=='save':
            values={k:request.form.get(k,'').strip() or None for k in FIELDS}
            if any(v and len(v)>FIELDS[k] for k,v in values.items()) or not values['name'] or values['state'] not in STATES or not values['district'] or (values['pin_code'] and not re.fullmatch(r'[1-9][0-9]{5}',values['pin_code'])): abort(400,'Invalid college fields.')
            duplicate=College.query.filter_by(name=values['name'],state=values['state'],district=values['district'])
            if c: duplicate=duplicate.filter(College.id!=c.id)
            if duplicate.first(): abort(409,'Matching institution exists.')
            if c is None:
                c=College(data_source='Owner submitted',verification_status='Pending',is_active=False,**values); db.session.add(c)
            else:
                for k,v in values.items(): setattr(c,k,v)
        elif c and action=='verify': c.verification_status='Verified'; c.is_active=True
        elif c and action in ('reject','deactivate'):
            if ManagementProfile.query.filter_by(approved_college_id=c.id).first(): abort(409,'Suspend approved management first.')
            c.is_active=False
            if action=='reject':
                if c.verification_status!='Pending': abort(409,'Only pending colleges can be rejected.')
                c.verification_status='Rejected'
        else: abort(400)
        try: db.session.flush()
        except IntegrityError: db.session.rollback(); abort(409,'Duplicate institution code.')
        audit('college.'+action,c.id,before,{k:getattr(c,k) for k in (*FIELDS,'verification_status','is_active','is_archived')},reason); commit()
        return redirect(url_for('admin.college_record',record_id=c.id))
    return render_template('admin/college.html',c=c,fields=FIELDS)

@admin.get('/accounts/<role>')
def accounts(role):
    if role not in ('student','management','higher_authority'): abort(404)
    term=request.args.get('q','').strip()[:120]
    q=User.query.filter_by(role=role)
    if term: q=q.filter(or_(User.name.contains(term,autoescape=True),User.email.contains(term,autoescape=True)))
    page=q.order_by(User.id).paginate(page=max(1,min(request.args.get('page',1,type=int),100000)),per_page=30,error_out=False)
    return render_template('admin/records.html',kind=role,page=page,term=term)

@admin.route('/account/<int:record_id>',methods=['GET','POST'])
def account_record(record_id):
    u=User.query.filter_by(id=record_id).with_for_update().first() if request.method=='POST' else db.session.get(User,record_id)
    if not u or u.role not in ('student','management','higher_authority'): abort(404)
    p=ManagementProfile.query.filter_by(user_id=u.id).first() if u.role=='management' else None
    if request.method=='POST':
        if u.role=='management' and not p: abort(409,'Management profile missing.')
        reason=confirm(); action=request.form.get('action'); before={'active':u.is_active_user,'approval':p.verification_status if p else None}
        if action in ('approve','reactivate') and u.college_id is not None:
            college=College.query.filter_by(id=u.college_id).with_for_update().first()
            if not college or college.is_archived: abort(409,'Restore institution first.')
        if action=='suspend' and u.is_active_user and (not p or p.verification_status=='Approved'):
            u.is_active_user=False
            if p: p.verification_status='Suspended'; p.approved_college_id=None
        elif action=='reject' and p and p.verification_status=='Pending':
            p.verification_status='Rejected'; p.approved_college_id=None; p.rejection_reason=reason; u.is_active_user=False
        elif action=='revoke':
            pass
        elif action=='reactivate' and not u.is_active_user and not p:
            u.is_active_user=True
        elif p and ((action=='approve' and p.verification_status=='Pending') or (action=='reactivate' and p.verification_status=='Suspended' and not u.is_active_user)):
            c=College.query.filter_by(id=u.college_id).with_for_update().first()
            if not c or not c.is_active or c.verification_status!='Verified': abort(409,'Verify institution first.')
            p.verification_status='Approved'; p.approved_college_id=c.id; p.approved_by=current_user.id; p.approved_at=datetime.now(timezone.utc).replace(tzinfo=None); u.is_active_user=True
        else: abort(400)
        revoke_sessions(u)
        audit('account.'+action,u.id,before,{'active':u.is_active_user,'approval':p.verification_status if p else None},reason); commit()
        return redirect(url_for('admin.account_record',record_id=u.id))
    audit('account.view',u.id,{}, {},'Owner account detail access'); commit()
    complaints=Complaint.query.filter_by(student_id=u.id).order_by(Complaint.id.desc()).limit(30).all() if u.role=='student' else []
    return render_template('admin/account.html',u=u,p=p,complaints=complaints)

@admin.get('/audit')
def audit_log():
    rows=db.session.execute(text('SELECT id, actor_id, action, target_id, reason, created_at FROM owner_audit ORDER BY id DESC LIMIT 100')).mappings().all()
    return render_template('admin/audit.html',rows=rows)
