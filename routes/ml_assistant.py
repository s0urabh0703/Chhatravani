from flask import Blueprint, request, jsonify, abort
from flask_login import current_user
from models import Complaint
from utils.decorators import role_required
from utils.form_security import check_form
from utils.ml_assistant import recommend, similar

ml_assistant = Blueprint('ml_assistant', __name__)

@ml_assistant.post('/student/complaint/assist')
@role_required('student')
def assist():
    check_form()
    if current_user.college_id is None: abort(403)
    text = (request.form.get('title','')+' '+request.form.get('description','')).strip()
    if not text or len(text)>5000: abort(400)
    result = recommend(text)
    rows = Complaint.query.filter(Complaint.college.has(is_archived=False)).filter_by(college_id=current_user.college_id, visibility='Public').order_by(Complaint.id.desc()).limit(500).all()
    result['similar'] = similar(text, [(c.complaint_id, (c.title or '')+' '+(c.description or '')[:5000]) for c in rows])
    response = jsonify(result)
    response.headers['Cache-Control'] = 'private, no-store'
    return response
