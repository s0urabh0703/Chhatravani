import re
import click
from werkzeug.security import check_password_hash, generate_password_hash
from extensions import db
from models import User

def register_authority_commands(app):
    @app.cli.command('create-higher-authority')
    @click.argument('email')
    @click.argument('admin_email')
    def create(email,admin_email):
        admin=User.query.filter_by(email=admin_email.strip().lower(),role='system_admin',is_active_user=True).first()
        if not admin or not check_password_hash(admin.password_hash,click.prompt('System administrator password',hide_input=True)): raise click.ClickException('Invalid administrator credentials.')
        email=email.strip().lower()
        if len(email)>120 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) or User.query.filter_by(email=email).first(): raise click.ClickException('Invalid or existing email.')
        click.confirm('Authorize nationwide access to escalated complaints?',abort=True)
        password=click.prompt('New authority password',hide_input=True,confirmation_prompt=True)
        if not 12<=len(password)<=128: raise click.ClickException('Password must contain 12–128 characters.')
        db.session.add(User(name='Higher Authority',email=email,password_hash=generate_password_hash(password),role='higher_authority',is_active_user=True)); db.session.commit(); click.echo('Higher authority created.')
