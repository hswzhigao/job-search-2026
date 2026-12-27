from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError

from app import accounts, google_login
from app.account_profile_migration import migrate
from app.accounts import UserAccount
from app.activity import Activity, now_utc, purge
from app.google_login import GoogleProfile
from app.main import app
from .test_accounts import BODY, CODE, WEB, SITE, challenge
from .test_google_login import begin, callback, configure
from .test_workspace import account_client

REPORT = '/api/workspace/admin/activity'


def test_email_uniqueness(client, db, monkeypatch):
    monkeypatch.setattr(accounts, "captcha_code", lambda: CODE)
    with TestClient(app, base_url=SITE, headers=WEB) as browser:
        def signup(name,email):
            return browser.post('/api/account/register', json={
                **BODY, **challenge(browser), 'username':name, 'email':email})
        assert signup('alice','').status_code == 422
        assert signup('alice','  Alice@Example.ORG ').json()['email'] == 'alice@example.org'
        assert signup('bob','alice@example.org').status_code == 409
        assert signup('bob','bob@example.org').status_code == 201
        uid = browser.get('/api/account/me').json()['id']
        data = dict(account_id=uid,username='bob',display_name='Bob',email='ALICE@example.org')
        assert browser.post('/api/account/profile',json=data).status_code == 409
        assert browser.post('/api/account/profile',json={**data,'email':'BOB@example.org'}).status_code == 200
        assert len(db.scalars(select(Activity)).all()) == 2
        assert browser.post('/api/account/login',json={**BODY, **challenge(browser),'username':'bob'}).status_code == 200
        assert db.scalars(select(Activity).where(Activity.event=='login')).one().user_id == uid


def test_google_never_uses_email_to_merge_accounts(client, db, monkeypatch):
    configure(monkeypatch)
    db.add(UserAccount(id='local',username='existing',email='same@example.org'))
    db.commit()
    with TestClient(app, base_url=SITE) as browser:
        def sign_in(email):
            monkeypatch.setattr(google_login, 'verified_google_profile',
                                lambda *_: GoogleProfile('sub','Someone',email,True))
            return callback(browser,state=begin(browser)['state'],code='code')
        assert sign_in('SAME@example.org').headers['location'].endswith('google=email_taken')
        assert browser.get('/api/account/me').status_code == 401
        assert sign_in('unique@example.org').headers['location'] == '/'
        assert sign_in('unique@example.org').headers['location'] == '/'
        assert [(e.event,e.detail) for e in db.scalars(select(Activity).order_by(Activity.id))] == [
            ('register','Google'),('login','Google')]
        assert len(db.scalars(select(UserAccount)).all()) == 2


def test_owner_only_and_limits(client, db, monkeypatch):
    assert client.get(REPORT).status_code == 401
    with account_client(db,'manager') as admin, account_client(db,'alice') as alice:
        uid = admin.get('/api/account/me').json()['id']
        monkeypatch.setenv('WORKSPACE_SUPERADMIN_ID',uid)
        assert alice.get(REPORT).status_code == 403
        for browser,allowed in [(alice,False),(admin,True)]:
            nav = browser.get('/api/workspace/navigation').json()
            assert any(m['id']=='admin' for m in nav['modules']) == allowed
        assert client.get('/api/account/me',headers={'X-Workspace-Page':'account'}).status_code == 401
        alice.get('/api/workspace/navigation',headers={'X-Workspace-Page':'notes','X-Real-IP':'203.0.113.7'})
        admin.get('/api/workspace/home',headers={'X-Workspace-Page':'home'})
        assert admin.get(REPORT+'?period=week').json()['summary']['visits'] == 3
        assert db.scalar(select(Activity).where(Activity.detail=='home')).user_id == uid
        data = admin.get(REPORT+'?period=week&exclude_self=true')
        assert 'no-store' in data.headers['cache-control']
        result = data.json()
        assert result['summary']['visits']==2 and result['summary']['members']==1
        assert [i['username'] for i in result['items']]==['alice',None]
        assert '203.0.113.7' not in data.text
        assert 'email' not in data.text and 'password' not in data.text
        assert admin.get(REPORT+'?kind=accounts').json()['total']==2
        monkeypatch.setenv('WORKSPACE_SUPERADMIN_ID','manager')
        assert admin.get(REPORT).status_code==403
        monkeypatch.setenv('WORKSPACE_SUPERADMIN_ID',uid)
        db.add(Activity(at=now_utc()-timedelta(days=32),event='visit',detail='account',device='未知'))
        purge(db)
        assert len(db.scalars(select(Activity)).all())==3


def test_migration_duplicate_preflight():
    engine = create_engine('sqlite://')
    with engine.begin() as c:
        c.execute(text('CREATE TABLE user_account(id TEXT PRIMARY KEY, email TEXT)'))
        c.execute(text("INSERT INTO user_account VALUES ('a', ' A@x.cn '), ('b', 'a@x.cn')"))
    with pytest.raises(RuntimeError):
        migrate(engine)
    with engine.begin() as c:
        assert c.scalar(text("SELECT email FROM user_account WHERE id='a'"))==' A@x.cn '
        c.execute(text("UPDATE user_account SET email='' WHERE id='b'"))
    migrate(engine)
    migrate(engine)
    with engine.begin() as c:
        assert c.scalar(text("SELECT email FROM user_account WHERE id='a'"))=='a@x.cn'
        assert c.scalar(text("SELECT email FROM user_account WHERE id='b'")) is None
        with pytest.raises(IntegrityError):
            c.execute(text("INSERT INTO user_account VALUES ('c','a@x.cn',NULL,0)"))
