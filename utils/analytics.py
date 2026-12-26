"""Pure aggregate calculations; timestamps are UTC, durations in elapsed days."""

COLUMNS = ['created','status','category','department','state','district','college','response','resolution','closed','escalated']

def summarize(records, minimum=1):
    import pandas as pd
    import numpy as np
    df = pd.DataFrame(records, columns=COLUMNS)
    for col in ('created','response','resolution','closed','escalated'):
        df[col] = pd.to_datetime(df[col], errors='coerce')
    n = len(df)
    if minimum > 1 and n < minimum:
        return {'suppressed': True, 'tables': {}}
    tables = {}
    closed = int(df.status.eq('Closed').sum())
    tables['Overview'] = [['Submitted',n],['Currently closed',closed],['Currently resolved (awaiting closure)',int(df.status.eq('Resolved').sum())],['Other open cases',int((~df.status.isin(['Closed','Resolved'])).sum())],['Ever escalated',int(df.escalated.notna().sum())],['Current closure percentage',round(100*closed/n,2) if n else None]]
    for col in ('status','category','department','state','district','college'):
        counts = df[col].fillna('Unknown').replace('', 'Unknown').value_counts()
        # Suppress entire breakdown if any small cell could be inferred from totals.
        if minimum > 1 and any(counts < minimum): continue
        tables[col.title()] = [[str(k),int(v)] for k,v in counts.items()]
    for label,fmt in [('Daily','%Y-%m-%d'),('Weekly',None),('Monthly','%Y-%m'),('Yearly','%Y')]:
        keys = df.created.dt.to_period('W-SUN').astype(str) if fmt is None else df.created.dt.strftime(fmt)
        counts = keys.value_counts().sort_index()
        if minimum > 1 and any(counts < minimum): continue
        tables[label+' submissions'] = [[str(k),int(v)] for k,v in counts.items()]
    for col in ('response','resolution','closed'):
        days = (df[col]-df.created).dt.total_seconds()/86400
        values = days[days.ge(0)].dropna().to_numpy(dtype=float)
        if len(values) < minimum: continue
        tables[col.title()+' duration (days)'] = [['Observed cases',len(values)],['Mean',round(float(np.mean(values)),3)],['Median',round(float(np.median(values)),3)],['Minimum',round(float(np.min(values)),3)],['Maximum',round(float(np.max(values)),3)],['Population standard deviation',round(float(np.std(values)),3)],['Population variance (days squared)',round(float(np.var(values)),3)]] + [[f'P{p}',round(float(np.percentile(values,p)),3)] for p in (25,75,90,95)]
    if minimum > 1:
        # Avoid revealing small status/event cells through overview or duration counts.
        tables.pop('Overview',None)
        tables = {k:v for k,v in tables.items() if 'duration' not in k}
    return {'suppressed':False,'tables':tables}
