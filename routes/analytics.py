from datetime import datetime, timedelta, timezone
from io import BytesIO, StringIO
import csv
from flask import Blueprint, abort, request, render_template, send_file
from flask_login import current_user, login_required
from sqlalchemy import func
from extensions import db
from models import College, Complaint, ComplaintActivity, ComplaintResponse, User
from routes.management_auth import approved
from utils.analytics import summarize

analytics = Blueprint('analytics', __name__)

def safe_cell(value):
    if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')): return "'"+value
    return value

@analytics.get('/<role>/analytics')
@login_required
def dashboard(role):
    if not current_user.is_active: abort(403)
    q = db.session.query(Complaint.id, Complaint.created_at, Complaint.status, Complaint.category, Complaint.department, College.state, College.district, College.name, Complaint.acknowledged_at, Complaint.resolved_at, Complaint.closed_at, Complaint.escalated_at).join(College, College.id==Complaint.college_id).filter(College.is_archived.is_(False))
    if role=='student' and current_user.role=='student':
        q=q.filter(Complaint.student_id==current_user.id)
    elif role=='management' and current_user.role=='management' and approved(current_user):
        q=q.filter(Complaint.college_id==current_user.college_id)
    elif role=='authority' and current_user.role=='higher_authority':
        # Existing authority access is escalated cases only.
        q=q.filter(Complaint.escalated_at.isnot(None))
    else: abort(403)
    filters={k:request.args.get(k,'').strip() for k in ('start','end','category','department','state','district')}
    # Authority aggregate is fixed-scope, without arbitrary differencing filters.
    if role=='authority' and any(filters.values()): abort(400)
    now=datetime.now(timezone.utc).replace(tzinfo=None)
    q=q.filter(Complaint.created_at<=now)
    try:
        start=datetime.strptime(filters['start'],'%Y-%m-%d') if filters['start'] else None
        end=datetime.strptime(filters['end'],'%Y-%m-%d')+timedelta(days=1) if filters['end'] else None
    except (ValueError,OverflowError): abort(400)
    if start and end and start>=end: abort(400)
    if start: q=q.filter(Complaint.created_at>=start)
    if end: q=q.filter(Complaint.created_at<end)
    for key,col in [('category',Complaint.category),('department',Complaint.department),('state',College.state),('district',College.district)]:
        if len(filters[key])>100: abort(400)
        if filters[key]: q=q.filter(col==filters[key])
    ids=q.with_entities(Complaint.id)
    first=dict(db.session.query(ComplaintResponse.complaint_id,func.min(ComplaintResponse.created_at)).join(User,User.id==ComplaintResponse.responded_by).join(Complaint,Complaint.id==ComplaintResponse.complaint_id).filter(User.role=='management',ComplaintResponse.complaint_id.in_(ids),ComplaintResponse.created_at>=Complaint.created_at,ComplaintResponse.created_at<=now).group_by(ComplaintResponse.complaint_id))
    resolutions=dict(db.session.query(ComplaintActivity.complaint_id,func.min(ComplaintActivity.created_at)).join(Complaint,Complaint.id==ComplaintActivity.complaint_id).filter(ComplaintActivity.complaint_id.in_(ids),ComplaintActivity.new_status=='Resolved',ComplaintActivity.created_at>=Complaint.created_at,ComplaintActivity.created_at<=now).group_by(ComplaintActivity.complaint_id))
    records=[]
    for cid,created,status,category,department,state,district,college,ack,resolved,closed,escalated in q.yield_per(1000):
        valid=lambda t: t if t and created<=t<=now else None
        response=min([t for t in (valid(ack),first.get(cid)) if t],default=None)
        records.append((created,status,category,department,state,district,college,response,resolutions.get(cid) or valid(resolved),valid(closed),valid(escalated)))
    report=summarize(records,minimum=10 if role=='authority' else 1)
    fmt=request.args.get('format','')
    if fmt:
        if role=='student': abort(403)
        if fmt=='csv':
            stream=StringIO(); writer=csv.writer(stream); writer.writerow(['Section','Metric','Value'])
            for section,rows in report['tables'].items():
                for key,value in rows: writer.writerow([safe_cell(section),safe_cell(key),safe_cell(value)])
            output=BytesIO(stream.getvalue().encode('utf-8-sig')); mime='text/csv'
        elif fmt=='xlsx':
            from openpyxl import Workbook
            book=Workbook(); sheet=book.active; sheet.title='Analytics'; sheet.append(['Section','Metric','Value'])
            for section,rows in report['tables'].items():
                for key,value in rows: sheet.append([safe_cell(section),safe_cell(key),safe_cell(value)])
            output=BytesIO(); book.save(output); output.seek(0); mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        else: abort(400)
        response=send_file(output,mimetype=mime,as_attachment=True,download_name='chhatravani_analytics.'+fmt,max_age=0)
    else:
        from flask import make_response
        response=make_response(render_template('analytics.html',report=report,role=role,filters=filters))
    response.headers['Cache-Control']='private, no-store'
    return response
