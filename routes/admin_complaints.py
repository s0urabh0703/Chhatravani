"""Nationwide complaint review on the existing owner-only blueprint."""
import csv
import io
from flask import abort, request, render_template, Response
from sqlalchemy import or_
from models import Complaint, College
from routes.admin import admin
from routes.admin_records import audit, confirm, commit


def filtered():
    q = Complaint.query.join(College, Complaint.college_id == College.id)
    filters = {k: request.values.get(k, '').strip()[:200] for k in ('q','state','district','category','status','visibility')}
    if filters['q']:
        term = filters['q']
        q = q.filter(or_(Complaint.complaint_id.contains(term, autoescape=True), Complaint.title.contains(term, autoescape=True), College.name.contains(term, autoescape=True)))
    for k in ('state','district'):
        if filters[k]: q = q.filter(getattr(College,k) == filters[k])
    for k in ('category','status','visibility'):
        if filters[k]: q = q.filter(getattr(Complaint,k) == filters[k])
    return q.order_by(Complaint.id.desc()), filters

@admin.get('/complaints')
def complaints():
    q, filters = filtered()
    page = q.paginate(page=max(1,min(request.args.get('page',1,type=int),100000)),per_page=30,error_out=False)
    return render_template('admin/complaints.html',page=page,filters=filters)

@admin.get('/complaints/<int:record_id>')
def complaint_record(record_id):
    c = Complaint.query.get_or_404(record_id)
    audit('complaint.view',c.id,{}, {},'Owner complaint detail access'); commit()
    return render_template('admin/complaint.html',c=c,reveal=False)

@admin.post('/complaints/<int:record_id>/identity')
def complaint_identity(record_id):
    reason = confirm()
    c = Complaint.query.get_or_404(record_id)
    audit('complaint.identity',c.id,{}, {},reason); commit()
    return render_template('admin/complaint.html',c=c,reveal=True)


def safe_cell(value):
    s = str(value if value is not None else '')
    if s.lstrip().startswith(('=','+','-','@')) or s.startswith(('\t','\r','\n')):
        return "'" + s
    return s

@admin.post('/complaints/export')
def complaint_export():
    reason = confirm()
    q, filters = filtered()
    rows = q.filter(College.is_archived.is_(False)).limit(5001).all()
    if len(rows)>5000: abort(400,'Narrow filters to at most 5000 complaints.')
    out = io.StringIO(newline='')
    writer = csv.writer(out)
    writer.writerow(['Complaint ID','College','State','District','Category','Status','Visibility','Anonymous','Submitted UTC'])
    for c in rows:
        writer.writerow([safe_cell(v) for v in (c.complaint_id,c.college.name,c.college.state,c.college.district,c.category,c.status,c.visibility,c.is_anonymous,c.created_at)])
    audit('complaint.export',0,{}, {'filters':filters,'count':len(rows)},reason); commit()
    return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=complaints.csv','Cache-Control':'no-store'})

@admin.post('/complaints/<int:record_id>/evidence')
def complaint_evidence(record_id):
    from utils.private_files import download
    reason = confirm()
    c = Complaint.query.get_or_404(record_id)
    response = download('complaint_images', c.evidence_image)
    audit('complaint.evidence',c.id,{}, {},reason); commit()
    return response
