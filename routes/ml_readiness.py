from flask import Blueprint, abort, render_template, make_response
from flask_login import current_user
from sqlalchemy import func
from models import Complaint
from utils.decorators import role_required
from routes.management_auth import approved
from utils.ml_readiness import evaluate, readiness

ml_readiness=Blueprint('ml_readiness',__name__)

@ml_readiness.get('/management/ml-readiness')
@role_required('management')
def dashboard():
    if not approved(current_user): abort(403)
    q=Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(college_id=current_user.college_id)
    total=q.count()
    closed=q.filter(Complaint.status=='Closed',Complaint.closed_at.isnot(None)).count()
    escalated=q.filter(Complaint.escalated_at.isnot(None)).count()
    months=q.with_entities(func.year(Complaint.created_at),func.month(Complaint.created_at)).filter(Complaint.created_at.isnot(None)).distinct().count()
    response=make_response(render_template('ml_readiness.html',evaluation=evaluate(),checks=readiness(total,closed,escalated,months)))
    response.headers['Cache-Control']='private, no-store'
    return response
