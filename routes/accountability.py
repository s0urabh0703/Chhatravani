from collections import defaultdict
from datetime import datetime, timezone
from flask import Blueprint, abort, render_template
from flask_login import current_user, login_required
from extensions import db
from models import College, Complaint, ComplaintActivity, ComplaintResponse, User
from routes.management_auth import approved
from utils.accountability import calculate, WEIGHTS

accountability = Blueprint('accountability', __name__)

def report(college_id=None):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    colleges = College.query.filter_by(is_active=True, verification_status='Verified', is_archived=False)
    if college_id is not None: colleges = colleges.filter_by(id=college_id)
    colleges = colleges.order_by(College.name, College.id).all()
    ids = [c.id for c in colleges]
    cases = defaultdict(list)
    q = Complaint.query.filter(Complaint.college_id.in_(ids), Complaint.created_at <= now)
    responses = defaultdict(list); activities = defaultdict(list)
    for cid, stamp in db.session.query(ComplaintResponse.complaint_id, ComplaintResponse.created_at).join(User, User.id == ComplaintResponse.responded_by).filter(User.role=='management', ComplaintResponse.complaint_id.in_(q.with_entities(Complaint.id))):
        if stamp: responses[cid].append(stamp)
    for a in ComplaintActivity.query.filter(ComplaintActivity.complaint_id.in_(q.with_entities(Complaint.id))).order_by(ComplaintActivity.created_at, ComplaintActivity.id):
        activities[a.complaint_id].append(a)
    for c in q:
        events = activities[c.id]
        first = min([t for t in responses[c.id]+[c.acknowledged_at] if t and c.created_at <= t <= now], default=None)
        resolutions = [a.created_at for a in events if a.new_status=='Resolved' and a.old_status!='Resolved' and a.created_at]
        if not resolutions and c.resolved_at: resolutions=[c.resolved_at]
        resolutions = [t for t in resolutions if c.created_at <= t <= now]
        deadlines=[]
        # Recover historical instructions from the Phase 8 activity format.
        for a in events:
            if a.action_type=='Authority instruction' and ' | Deadline UTC: ' in (a.description or ''):
                try: deadline=datetime.fromisoformat(a.description.rsplit(' | Deadline UTC: ',1)[1])
                except ValueError: continue
                if deadline.tzinfo is None and a.created_at:
                    deadlines.append((deadline, any(a.created_at <= t <= deadline for t in resolutions)))
        cases[c.college_id].append(dict(created=c.created_at, first_response=first, first_resolution=min(resolutions,default=None), status=c.status, escalated=bool(c.escalated_at), reopened=any(a.new_status=='Reopened' for a in events), deadlines=deadlines))
    rows=[dict(college=c, **calculate(cases[c.id],now)) for c in colleges]
    rows.sort(key=lambda r:(r['score'] is None, -(r['score'] or 0), r['college'].name))
    return rows

@accountability.get('/management/accountability')
@login_required
def management_report():
    if current_user.role!='management' or not approved(current_user): abort(403)
    return render_template('accountability.html', rows=report(current_user.college_id), weights=WEIGHTS, nationwide=False)

@accountability.get('/authority/accountability')
@login_required
def authority_report():
    if current_user.role!='higher_authority' or not current_user.is_active: abort(403)
    return render_template('accountability.html', rows=report(), weights=WEIGHTS, nationwide=True)
