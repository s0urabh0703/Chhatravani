"""Local-only, dry-run by default. Stop application before applying."""
import argparse, csv, hashlib, io, zipfile
from collections import Counter
from sqlalchemy import text
from app import app, db
from routes.directory import STATES
OLD = 'AISHE-derived third-party CSV'
NEW = 'Official AISHE via AIKosh v1'
SHA = '2b50efc34772710ef5db5fe7d2036e58da9985aebd0ea97e5bd105ea722e3d86'

def load(path):
    with zipfile.ZipFile(path) as z:
        raw = z.read('Chhatravani_National_Institution_Master.csv')
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('Unexpected master CSV hash')
    result = {}
    for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
        code = r['aishe_code'].strip().upper()
        state = r['state'].removeprefix('The ')
        row = dict(aishe_code=code, name=r['name'], state=state, district=r['district'], institution_type=r['institution_type'], ownership_type=r['management'] or None, affiliated_university=r['university_name'] or None, website=r['website'] or None, data_source=NEW)
        if code in result or not code or state not in STATES or not row['name'] or not row['district']:
            raise ValueError('Invalid or duplicate row: '+code)
        for k,n in dict(aishe_code=50,name=300,state=100,district=100,institution_type=100,ownership_type=100,affiliated_university=250,website=255).items():
            if len(row[k] or '') > n: raise ValueError('Field too long: '+code+' '+k)
        result[code] = row
    if len(result)!=70542: raise ValueError('Unexpected record count')
    return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('zip');parser.add_argument('--apply',action='store_true');args=parser.parse_args()
    rows=load(args.zip)
    with app.app_context():
        url=db.engine.url
        if app.config['APP_ENV']!='development' or url.host not in ('localhost','127.0.0.1') or url.database!='chhatravani': raise RuntimeError('Local development only')
        with db.engine.begin() as conn:
            rev=conn.execute(text('SELECT version_num FROM alembic_version')).scalar_one()
            if rev not in ('d27c01a00001','d28c01a00001') or (args.apply and rev!='d28c01a00001'): raise RuntimeError('Migration required')
            existing=conn.execute(text('SELECT id,aishe_code,data_source,is_archived,is_active,verification_status FROM colleges')).mappings().all()
            linked=set(conn.execute(text('SELECT college_id FROM users WHERE college_id IS NOT NULL UNION SELECT college_id FROM complaints WHERE college_id IS NOT NULL UNION SELECT approved_college_id FROM management_profiles WHERE approved_college_id IS NOT NULL')).scalars())
            counts=Counter(); updates=[]; inserts=[]; archives=[]; seen=set()
            for c in existing:
                code=(c['aishe_code'] or '').strip().upper()
                if code in rows:
                    if code in seen: raise RuntimeError('Duplicate normalized existing code')
                    seen.add(code)
                    if c['data_source'] not in (OLD,NEW) or c['is_archived'] or c['verification_status']!='Pending' or not c['is_active'] or c['id'] in linked:
                        counts['matched_preserved_for_review']+=1;continue
                    updates.append(dict(rows[code],id=c['id']));counts['update']+=1
                elif c['data_source']==OLD and not c['is_archived']:
                    if c['id'] in linked or c['verification_status']!='Pending': counts['unmatched_preserved_for_review']+=1;continue
                    archives.append(dict(id=c['id']));counts['archive']+=1
            for code,row in rows.items():
                if code not in seen: inserts.append(row);counts['insert']+=1
            print(dict(counts));print('Linked college IDs:',len(linked))
            if not args.apply: print('DRY RUN: no writes');return
            if counts['matched_preserved_for_review'] or counts['unmatched_preserved_for_review']: raise RuntimeError('Protected records require review before apply')
            fields=list(next(iter(rows.values())))
            for batch,sql in [(updates,'UPDATE colleges SET '+','.join(k+'=:'+k for k in fields)+' , address=NULL, city=NULL, pin_code=NULL WHERE id=:id'),(inserts,'INSERT INTO colleges ('+','.join(fields)+',is_active,is_archived,verification_status,created_at) VALUES ('+','.join(':'+k for k in fields)+",1,0,'Pending',UTC_TIMESTAMP())"),(archives,'UPDATE colleges SET is_active=0,is_archived=1 WHERE id=:id')]:
                for i in range(0,len(batch),500): conn.execute(text(sql),batch[i:i+500])
            total=conn.execute(text('SELECT COUNT(*) FROM colleges WHERE data_source=:s AND is_active=1 AND is_archived=0'),dict(s=NEW)).scalar_one()
            if total!=len(rows): raise RuntimeError('Official count mismatch; rollback')
        print('COMMITTED: official active records',total)

if __name__=='__main__': main()
