from datetime import timedelta

WEIGHTS = dict(closure=25, response=20, resolution=20, escalation=15, deadline=10, reopening=10)
MIN_CASES = 10
RESPONSE_WINDOW = timedelta(days=5)
RESOLUTION_WINDOW = timedelta(days=30)

def calculate(cases, now):
    totals = {k: [0, 0] for k in WEIGHTS}
    def add(k, ok):
        totals[k][0] += int(bool(ok)); totals[k][1] += 1
    for c in cases:
        created = c['created']; first = c['first_response']; resolved = c['first_resolution']
        if now >= created + RESPONSE_WINDOW:
            add('response', first is not None and first <= created + RESPONSE_WINDOW)
            add('escalation', not c['escalated'])
        if now >= created + RESOLUTION_WINDOW:
            add('closure', c['status'] == 'Closed')
            add('resolution', resolved is not None and resolved <= created + RESOLUTION_WINDOW)
        if resolved is not None and now >= resolved + timedelta(days=7):
            add('reopening', not c['reopened'])
        for deadline, met in c['deadlines']:
            if deadline <= now: add('deadline', met)
    rates = {k: (100*a/b if b else None) for k,(a,b) in totals.items()}
    coverage = sum(WEIGHTS[k] for k,v in rates.items() if v is not None)
    score = None
    if len(cases) >= MIN_CASES and coverage >= 90 and all(totals[k][1]>=MIN_CASES for k in ('closure','response','resolution','escalation')):
        score = round(sum(WEIGHTS[k]*v for k,v in rates.items() if v is not None)/coverage, 2)
    return dict(total=len(cases), rates=rates, totals=totals, coverage=coverage, score=score)
