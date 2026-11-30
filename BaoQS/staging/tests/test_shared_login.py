"""Shared MailLocal login uses synthetic responses and never contacts a live service."""
import json
import time

import httpx
import pytest
from fastapi.testclient import TestClient
from starlette.requests import Request

from staging import auth, store
from staging.app import create_shared_app
from staging.tests.test_ui import FixtureStore


class SharedStore(FixtureStore):
    def __init__(self):
        super().__init__()
        self.active = True
        self.bindings = []

    def bind_shared_profile(self, username, unit_id, remote_id=None):
        self.bindings.append((username, unit_id, remote_id))
        if (not self.active or username != self.actor['username'] or unit_id != self.actor['unit_id']
                or remote_id not in (None, self.actor['id'])):
            raise PermissionError('disabled or mismatched')
        return self.actor.copy()

    def load_shared_actor(self, user_id, username):
        return self.actor.copy() if self.active and (user_id, username) == (self.actor['id'], self.actor['username']) else None

    def bind_identity(self, *args):
        raise AssertionError('Shared password login must not modify Elego bindings')


@pytest.fixture
def setup(monkeypatch):
    for key in ('BAOQS_SSO_AUTHORITY','BAOQS_SSO_CLIENT_ID','BAOQS_SSO_CLIENT_SECRET','BAOQS_SSO_CALLBACK_URL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv('BAOQS_MAIL_LOGIN_URL','https://mailtest.vcntt.tech/api/auth/login')
    monkeypatch.setenv('BAOQS_SESSION_SECRET','synthetic-session-secret-with-48-characters-minimum')
    backend = SharedStore()
    calls = []
    reply = {'status':200,'data':{'token':'MAIL_JWT_MUST_NOT_ESCAPE','must_change_password':True,
                                'user':{'username':'fixture_planner','unit_id':67}}}

    def transport(request):
        calls.append(request)
        assert str(request.url) == 'https://mailtest.vcntt.tech/api/auth/login'
        assert request.method == 'POST'
        assert json.loads(request.content) == {'username':'fixture_planner','password':' secret with spaces '}
        if reply.get('timeout'):
            raise httpx.ReadTimeout('PRIVATE upstream failure',request=request)
        return httpx.Response(reply['status'],json=reply['data'])

    upstream_http = httpx.Client(transport=httpx.MockTransport(transport),follow_redirects=False)
    upstream = auth.MailLoginClient(auth.SharedLoginSettings.from_env(),upstream_http)
    app=create_shared_app(backend,mail_client=upstream)
    with TestClient(app,base_url='https://baoqs.example') as client:
        yield client, backend, calls, reply, app
    upstream_http.close()


def login(client):
    client.get('/login')
    return client.post('/login',data={'username':'fixture_planner','password':' secret with spaces ',
                       'csrf_token':client.cookies.get('baoqs_csrf')},follow_redirects=False)


def test_success_stable_local_session_and_no_mail_credentials(setup):
    client,backend,calls,reply,app=setup
    page=client.get('/login')
    assert 'MailLocal' in page.text and 'type="password"' in page.text
    assert 'thử nghiệm' not in page.text
    assert client.get('/report',follow_redirects=False).headers['location']=='/login'
    assert client.get('/summary',follow_redirects=False).headers['location']=='/login'
    response=login(client)
    assert response.status_code==303 and response.headers['location']=='/'
    assert backend.bindings==[('fixture_planner',67,None)]
    assert len(calls)==1
    assert 'MAIL_JWT_MUST_NOT_ESCAPE' not in response.text+str(response.headers)+str(client.cookies)
    assert 'secret with spaces' not in response.text+str(response.headers)+str(client.cookies)
    cookie=client.cookies.get('baoqs_shared_session')
    assert json.loads(auth._unb64(cookie.split('.')[0]))['id']==backend.actor['id']
    assert 'Secure' in response.headers['set-cookie'] and 'HttpOnly' in response.headers['set-cookie']
    assert client.get('/report').status_code==200
    backend.actor['report_unit_ids']=[368]
    assert client.get('/report?unit_id=67').status_code==403
    backend.active=False
    assert client.get('/report',follow_redirects=False).headers['location']=='/login'


@pytest.mark.parametrize('status',[401,403,429,500,302])
def test_upstream_auth_errors_never_create_session(setup,status):
    client,backend,calls,reply,app=setup
    reply.update(status=status,data={'detail':'MAIL_JWT_MUST_NOT_ESCAPE'})
    response=login(client)
    assert response.status_code==(status if status in (401,403,429) else 503)
    assert not client.cookies.get('baoqs_shared_session') and not backend.bindings
    assert 'MAIL_JWT_MUST_NOT_ESCAPE' not in response.text


def test_timeout_and_disabled_local_directory(setup):
    client,backend,calls,reply,app=setup
    reply['timeout']=True
    assert login(client).status_code==503
    reply['timeout']=False
    backend.active=False
    assert login(client).status_code==403
    assert not client.cookies.get('baoqs_shared_session')


@pytest.mark.parametrize('profile',[{'username':'other','unit_id':67},
                                  {'username':'fixture_planner','unit_id':True},
                                  {'username':'fixture_planner','unit_id':68},
                                  {'username':'fixture_planner','unit_id':67,'id':2},
                                  {'username':'fixture_planner','unit_id':67,'is_active':False}])
def test_response_and_database_mapping_rejected(setup,profile):
    client,backend,calls,reply,app=setup
    reply['data']['user']=profile
    assert login(client).status_code in (403,503)
    assert not client.cookies.get('baoqs_shared_session')


def test_csrf_signature_and_logout(setup):
    client,backend,calls,reply,app=setup
    assert client.post('/login',data={'username':'fixture_planner','password':'bad','csrf_token':'bad'}).status_code==403
    assert not calls
    assert login(client).status_code==303
    valid=client.cookies.get('baoqs_shared_session')
    client.cookies.clear()
    client.cookies.set('baoqs_shared_session',valid+'tampered')
    assert client.get('/report',follow_redirects=False).headers['location']=='/login'
    client.cookies.clear()
    assert login(client).status_code==303
    assert client.post('/auth/logout',data={'csrf_token':'bad'}).status_code==403
    response=client.post('/auth/logout',data={'csrf_token':client.cookies.get('baoqs_csrf')},follow_redirects=False)
    assert response.status_code==303 and not client.cookies.get('baoqs_shared_session')
    assert client.get('/report',follow_redirects=False).headers['location']=='/login'


def test_shared_cookie_expiration_and_payload_validation(monkeypatch):
    settings=auth.SharedLoginSettings('https://mailtest.vcntt.tech/api/auth/login','x'*48)
    for data in ({'kind':'baoqs-shared-mail','id':True,'username':'a','exp':int(time.time())+30},
                 {'kind':'baoqs-shared-mail','id':1,'username':'a','exp':0}, [], {'exp':'invalid'}):
        encoded=auth._b64(json.dumps(data).encode())
        cookie=encoded+'.'+auth._sign(encoded,settings.session_secret)
        request=Request({'type':'http','headers':[(b'cookie',('baoqs_shared_session='+cookie).encode())]})
        assert auth.read_shared_session(request,settings) is None


def test_settings_fail_closed(monkeypatch):
    monkeypatch.setenv('BAOQS_SESSION_SECRET','x'*48)
    for endpoint in ('','http://mailtest.vcntt.tech/api/auth/login','https://name:password@host/api/auth/login',
                     'https://mailtest.vcntt.tech/api/auth/login?next=https://other'):
        monkeypatch.setenv('BAOQS_MAIL_LOGIN_URL',endpoint)
        with pytest.raises(RuntimeError):
            create_shared_app(SharedStore())
    monkeypatch.setenv('BAOQS_MAIL_LOGIN_URL','https://mailtest.vcntt.tech/api/auth/login')
    monkeypatch.setenv('BAOQS_SESSION_SECRET','short')
    with pytest.raises(RuntimeError):
        create_shared_app(SharedStore())


def test_store_shared_mapping_reads_db_identity_without_elego_bind(monkeypatch):
    class Connection:
        def __enter__(self): return self
        def __exit__(self,*args): pass
        def execute(self,query,params=None):
            if query == 'SET TRANSACTION ISOLATION LEVEL REPEATABLE READ':
                return self
            assert 'FROM public.users WHERE username=%s' in query
            assert params==('canonical',)
            return self
        def fetchone(self): return dict(id=15,username='canonical',unit_id=999)
    monkeypatch.setattr(store,'_connect',lambda:Connection())
    monkeypatch.setattr(store,'_actor',lambda conn,id:dict(id=id,username='canonical'))
    assert store.bind_shared_profile('canonical',999)['id']==15
    with pytest.raises(PermissionError): store.bind_shared_profile('canonical',259)
    with pytest.raises(PermissionError): store.bind_shared_profile('canonical',999,16)
    assert store.load_shared_actor(15,'canonical')['id']==15
    assert store.load_shared_actor(15,'renamed') is None


def test_oidc_routes_preserved_and_separate_cookies(monkeypatch,setup):
    client,backend,calls,reply,app=setup
    settings=auth.AuthSettings('https://sso.example','client','secret','https://baoqs.example/auth/callback','x'*48)
    monkeypatch.setattr(auth.OIDCClient,'authorize_url',lambda *args:'https://sso.example/authorize')
    oidc_app=create_shared_app(backend,settings=settings)
    with TestClient(oidc_app,base_url='https://baoqs.example') as oidc_client:
        oidc_client.cookies.set('baoqs_shared_session','old-shared-cookie',domain='baoqs.example',path='/')
        response=oidc_client.get('/auth/login',follow_redirects=False)
        assert response.status_code==307 and response.headers['location']=='https://sso.example/authorize'
        assert not oidc_client.cookies.get('baoqs_shared_session')
        assert '/api/auth/sso/callback' in {getattr(route,'path',None) for route in oidc_app.routes}

