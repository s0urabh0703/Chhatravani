import csv
import click
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash
from sqlalchemy.exc import IntegrityError
from extensions import db
from models import User, College, ManagementProfile

def require_admin():
    from werkzeug.security import check_password_hash
    email = click.prompt("System administrator email").strip().lower()
    password = click.prompt("Administrator password", hide_input=True)
    admin = User.query.filter_by(email=email, role="system_admin", is_active_user=True).first()
    if not admin or not check_password_hash(admin.password_hash, password):
        raise click.ClickException("Invalid administrator credentials.")
    return admin

def register_commands(app):
    @app.cli.command('create-system-admin')
    @click.argument('email')
    @click.password_option()
    def create_admin(email,password):
        if User.query.filter_by(role="system_admin").first():
            raise click.ClickException("Administrator already exists; use owner-controlled recovery.")
        email=email.strip().lower()
        if len(password)<12 or len(password)>128 or len(email)>120 or '@' not in email: raise click.ClickException('Invalid email or password (12–128 characters).')
        if User.query.filter_by(email=email).first(): raise click.ClickException('Email exists.')
        db.session.add(User(name='System Administrator',email=email,password_hash=generate_password_hash(password),role='system_admin',is_active_user=True));db.session.commit();click.echo('System administrator created.')
    @app.cli.command('pending-management')
    def pending():
        require_admin()
        for p in ManagementProfile.query.filter_by(verification_status='Pending').filter(ManagementProfile.user.has(User.college.has(is_archived=False))).all(): click.echo(f'{p.id}: {p.user.email} | college {p.user.college_id}: {p.user.college.name}')
    @app.cli.command('pending-colleges')
    def pending_colleges():
        require_admin()
        for c in College.query.filter_by(data_source='User submitted', verification_status='Pending', is_archived=False).order_by(College.id):
            click.echo(f'{c.id}: {c.name!r} | {c.district!r}, {c.state!r} | {c.address!r} | {c.pin_code!r}')
    @app.cli.command('verify-college')
    @click.argument('college_id',type=int)
    def verify(college_id):
        require_admin()
        c=College.query.filter_by(id=college_id).with_for_update().first()
        if not c or c.is_archived or (not c.is_active and not (c.data_source == "User submitted" and c.verification_status == "Pending")): raise click.ClickException('College unavailable.')
        click.confirm(f'Have you independently verified {c.name}?',abort=True);c.verification_status='Verified';c.is_active=True;db.session.commit()
    @app.cli.command('approve-management')
    @click.argument('profile_id',type=int)
    @click.argument('admin_email')
    def approve(profile_id,admin_email):
        from werkzeug.security import check_password_hash
        admin=User.query.filter_by(email=admin_email.lower(),role='system_admin',is_active_user=True).first()
        if not admin or not check_password_hash(admin.password_hash,click.prompt('Administrator password',hide_input=True)): raise click.ClickException('Invalid administrator credentials.')
        p=ManagementProfile.query.filter_by(id=profile_id).with_for_update().first()
        if not p or p.verification_status!='Pending' or p.user.role!='management': raise click.ClickException('Not a pending management profile.')
        c=College.query.filter_by(id=p.user.college_id).with_for_update().first()
        if not c or c.is_archived or not c.is_active or c.verification_status!='Verified': raise click.ClickException('Verify institution first.')
        click.confirm(f'Have you verified authority of {p.user.email} to represent {c.name}?',abort=True)
        p.verification_status='Approved';p.approved_college_id=c.id;p.approved_by=admin.id;p.approved_at=datetime.now(timezone.utc).replace(tzinfo=None);p.user.is_active_user=True
        from utils.login_security import revoke_sessions
        revoke_sessions(p.user)
        try: db.session.commit()
        except IntegrityError: db.session.rollback();raise click.ClickException('College already has an approved administrator.')
        click.echo('Approved.')
    @app.cli.command('import-colleges')
    @click.argument('filename',type=click.Path(exists=True,dir_okay=False))
    def import_colleges(filename):
        require_admin()
        fields={'aishe_code':50,'name':200,'state':100,'district':100,'address':300,'pin_code':6,'institution_type':100,'ownership_type':100,'affiliated_university':250,'website':255,'data_source':100}
        added=skipped=0
        with open(filename,encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f)
            if not {'aishe_code','name','state','district'}.issubset(reader.fieldnames or []): raise click.ClickException('Required CSV headers missing.')
            for row in reader:
                values={k:(row.get(k) or '').strip() or None for k in fields}
                if not all(values[k] for k in ('aishe_code','name','state','district')) or any(v and len(v)>fields[k] for k,v in values.items()): skipped+=1;continue
                if College.query.filter_by(aishe_code=values['aishe_code']).first() or College.query.filter_by(name=values['name'],state=values['state'],district=values['district']).first(): skipped+=1;continue
                values['data_source']=values['data_source'] or 'CSV import';db.session.add(College(**values,verification_status='Pending',is_active=True));added+=1
            db.session.commit()
        click.echo(f'Added {added}; skipped {skipped}. Imported institutions remain pending verification.')
