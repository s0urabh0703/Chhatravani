import re
from flask import Blueprint, request, jsonify
from sqlalchemy import func, or_
from models import College
from extensions import db

directory = Blueprint('directory', __name__)

STATES = "Andaman and Nicobar Islands|Andhra Pradesh|Arunachal Pradesh|Assam|Bihar|Chandigarh|Chhattisgarh|Dadra and Nagar Haveli and Daman and Diu|Delhi|Goa|Gujarat|Haryana|Himachal Pradesh|Jammu and Kashmir|Jharkhand|Karnataka|Kerala|Ladakh|Lakshadweep|Madhya Pradesh|Maharashtra|Manipur|Meghalaya|Mizoram|Nagaland|Odisha|Puducherry|Punjab|Rajasthan|Sikkim|Tamil Nadu|Telangana|Tripura|Uttar Pradesh|Uttarakhand|West Bengal".split('|')


@directory.app_context_processor
def states():
    return {'india_states': STATES}


@directory.get('/api/colleges')
def search():
    q = selectable_colleges()

    term = request.args.get('q', '').strip()[:300]
    state = request.args.get('state', '').strip()[:100]
    district = request.args.get('district', '').strip()[:100]

    if state:
        q = q.filter_by(state=state)

    if district:
        q = q.filter_by(district=district)

    city = request.args.get('city', '').strip()[:100]
    if city:
        q = q.filter_by(city=city)

    if term:
        q = q.filter(
            or_(
                College.name.contains(term, autoescape=True),
                College.aishe_code.contains(term, autoescape=True)
            )
        )

    return jsonify([
        dict(
            id=c.id,
            name=c.name,
            district=c.district,
            state=c.state,
            city=c.city,
            aishe_code=c.aishe_code,
            institution_type=c.institution_type,
            affiliated_university=c.affiliated_university,
            address=c.address,
            pin=c.pin_code,
            status=c.verification_status
        )
        for c in q.order_by(College.name, College.id).limit(100)
    ])


@directory.get('/api/college-locations')
def locations():
    state = request.args.get('state', '').strip()[:100]
    district = request.args.get('district', '').strip()[:100]
    if state not in STATES:
        return jsonify(districts=[], cities=[])
    q = selectable_colleges().filter_by(state=state)
    districts = [v for (v,) in q.with_entities(College.district).filter(College.district.isnot(None), College.district != '').distinct().order_by(College.district).all()]
    cities = []
    if district:
        cities = [v for (v,) in q.filter_by(district=district).with_entities(College.city).filter(College.city.isnot(None), College.city != '').distinct().order_by(College.city).all()]
    return jsonify(districts=districts, cities=cities)


def selectable_colleges():
    # Imported pending records remain selectable; user proposals do not.
    return College.query.filter(College.is_active.is_(True), College.is_archived.is_(False), or_(
        College.data_source.is_(None), College.data_source != "User submitted",
        College.verification_status == "Verified"))

def resolve_college(form):
    value = form.get('college_id', '')

    if value != 'others':
        if (
            not value.isascii()
            or not value.isdigit()
            or len(value) > 10
            or not 0 < int(value) <= 2147483647
        ):
            raise ValueError('Select a valid college.')

        college = selectable_colleges().filter_by(id=int(value)).with_for_update().first()

        if not college:
            raise ValueError('College unavailable.')

        return college

    name = ' '.join(form.get('college_name', '').split())
    state = form.get('state', '').strip()
    district = ' '.join(form.get('district', '').split())
    city = ' '.join(form.get('city', '').split())
    address = form.get('college_address', '').strip()
    pin = form.get('pin_code', '').strip()

    if (
        not name
        or len(name) > 300
        or state not in STATES
        or not district
        or len(district) > 100
        or len(city) > 100
        or not address
        or len(address) > 300
        or not re.fullmatch(r'[1-9][0-9]{5}', pin)
    ):
        raise ValueError(
            'Enter a valid college name, state, district, '
            'address and six-digit PIN.'
        )

    existing = College.query.filter(
        func.lower(College.name) == name.lower(),
        func.lower(College.state) == state.lower(),
        func.lower(College.district) == district.lower()
    ).all()

    if existing:
        raise ValueError(
            'A matching institution already exists. '
            'Search and select it, or contact the administrator '
            'for a correction.'
        )

    college = College(
        name=name,
        state=state,
        district=district,
        city=city or None,
        address=address,
        pin_code=pin,
        data_source='User submitted',
        verification_status='Pending',
        is_active=False
    )

    db.session.add(college)
    db.session.flush()

    return college
