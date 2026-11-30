"""Legacy routes render real templates against isolated synthetic registration fixtures."""
from copy import deepcopy
from datetime import date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.testclient import TestClient

from staging import legacy

TODAY = date(2026, 11, 26)


class Result:
    def __init__(self, rows=None, rowcount=0):
        self.rows, self.rowcount = rows or [], rowcount
    def fetchone(self):
        return self.rows[0] if self.rows else None
    def fetchall(self):
        return self.rows


class FixtureDatabase:
    def __init__(self):
        self.admin = False
        self.queries = []
        self.records = {kind: [] for kind in legacy.KINDS}
    def __enter__(self):
        self.before = deepcopy(self.records)
        return self
    def __exit__(self, kind, *args):
        if kind:
            self.records = self.before
    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        if 'pg_advisory_xact_lock' in sql:
            return Result()
        if 'FROM public.users' in sql:
            return Result([{'id': params[0]}] if self.admin else [])
        kind = next(key for key, definition in legacy.KINDS.items() if definition[1] in sql)
        rows = self.records[kind]
        if sql.startswith('SELECT'):
            if kind == 'holiday':
                return Result(deepcopy(rows))
            assert 'user_id=%s' in sql
            selected = [row for row in rows if row['user_id'] == params[0]]
            if sql.startswith('SELECT id FROM'):
                if kind == 'outing':
                    selected = [row for row in selected if row['day'] == params[1] and row['from_hour'] <= params[2] and row['to_hour'] >= params[3]]
                else:
                    selected = [row for row in selected if row['from_day'] <= params[1] and row['to_day'] >= params[2]]
            return Result(deepcopy(selected))
        if sql.startswith('INSERT'):
            fields = {'leave': ['user_id','from_day','to_day','location'], 'duty': ['user_id','from_day','to_day','location','work'],
                      'outing': ['user_id','day','from_hour','to_hour','pass_no','destination','work'], 'holiday': ['day','reason','created_by']}[kind]
            row = dict(zip(fields, params))
            if kind == 'holiday':
                self.records[kind] = [item for item in rows if item['day'] != row['day']]
            else:
                row['id'] = len(rows) + 1
            self.records[kind].append(row)
            return Result(rowcount=1)
        if sql.startswith('DELETE'):
            if kind == 'holiday':
                removed = [row for row in rows if row['day'] == params[0]]
            else:
                assert 'user_id=%s' in sql
                removed = [row for row in rows if row['id'] == params[0] and row['user_id'] == params[1]]
                if kind == 'outing':
                    removed = [row for row in removed if row['day'] > params[2] or (row['day'] == params[3] and row['from_hour'] > params[4])]
                else:
                    removed = [row for row in removed if row['from_day'] >= params[2]]
            self.records[kind] = [row for row in rows if row not in removed]
            return Result(rowcount=len(removed))
        raise AssertionError(sql)


@pytest.fixture
def fixture(monkeypatch):
    monkeypatch.setattr(legacy, '_now', lambda: datetime(2026, 11, 26, 9, 30, tzinfo=ZoneInfo('Asia/Ho_Chi_Minh')))
    database = FixtureDatabase()
    state = SimpleNamespace(actor=dict(id=1,username='fixture',full_name='Cán bộ mẫu',unit_id=67,report_unit_ids=[67],can_view_all=True))
    app = FastAPI()
    templates = Jinja2Templates(directory=str(Path(__file__).parents[1] / 'templates'))
    def render(request, name, context):
        return templates.TemplateResponse(request=request,name=name,context=dict(context,request=request))
    legacy.install_legacy(app, SimpleNamespace(), lambda request: state.actor, render, lambda: database,
                          lambda request, token: token == 'fixture-csrf' and request.cookies.get('baoqs_csrf') == token)
    client = TestClient(app,base_url='https://fixture.example')
    client.cookies.set('baoqs_csrf','fixture-csrf')
    return client, database, state


def post(client, path, **fields):
    return client.post(path,data=dict(csrf_token='fixture-csrf',**fields),follow_redirects=False)


def test_legacy_sql_is_scoped_to_baoqs_schema():
    sql = (Path(__file__).parents[1] / 'legacy.sql').read_text()
    for table in ('leave_request','duty_request','outing_request','holiday'):
        assert 'baoqs.'+table in sql
    assert 'public.users' in sql
    grants = (Path(__file__).parents[1] / 'legacy_grants.sql').read_text()
    assert 'ON ALL SEQUENCES' not in grants


def test_legacy_module_exposes_install_hook():
    from staging.legacy import install_legacy
    assert callable(install_legacy)


def test_all_four_get_pages_render_forms_and_scoped_history(fixture):
    client, database, state = fixture
    database.records['leave'] = [dict(id=1,user_id=2,from_day=TODAY,to_day=TODAY,location='FOREIGN-PERSON'),
                                 dict(id=2,user_id=1,from_day=TODAY,to_day=TODAY,location='<script>')]
    for kind in legacy.KINDS:
        response = client.get('/legacy/'+kind)
        assert response.status_code == 200
        assert legacy.KINDS[kind][0] in response.text
        assert 'name="csrf_token"' in response.text
    response = client.get('/legacy/leave')
    assert 'FOREIGN-PERSON' not in response.text
    assert '&lt;script&gt;' in response.text
    assert '/legacy/leave/2/delete' in response.text
    assert '/legacy/leave/1/delete' not in response.text
    assert 'chưa được đối chiếu' in client.get('/legacy/outing').text


def test_leave_duty_save_validation_overlap_and_ownership(fixture):
    client, database, state = fixture
    for kind in ('leave','duty'):
        fields = dict(from_day='2026-11-26',to_day='2026-11-27',location='Hà Nội')
        if kind == 'duty': fields['work'] = 'Công tác'
        assert post(client,'/legacy/'+kind,**fields).status_code == 303
        assert database.records[kind][0]['user_id'] == state.actor['id']
        assert post(client,'/legacy/'+kind,**fields).status_code == 409
        assert post(client,'/legacy/'+kind,**dict(fields,to_day='2026-11-25')).status_code == 400
        assert post(client,'/legacy/'+kind,**dict(fields,from_day='bad')).status_code == 400
        database.records[kind].append(dict(id=99,user_id=2,from_day=TODAY,to_day=TODAY,location='Other'))
        assert post(client,f'/legacy/{kind}/99/delete').status_code == 404
        assert any(row['id']==99 for row in database.records[kind])
        assert post(client,f'/legacy/{kind}/1/delete').status_code == 303


def test_outing_save_and_delete_scope(fixture):
    client, database, state = fixture
    fields = dict(day='2026-11-26',from_hour='10',to_hour='11',pass_no='G-01',destination='Hà Nội',work='Công việc')
    assert post(client,'/legacy/outing',**fields).status_code == 303
    assert post(client,'/legacy/outing',**fields).status_code == 409
    assert post(client,'/legacy/outing',**dict(fields,from_hour='7')).status_code == 400
    assert post(client,'/legacy/outing',**dict(fields,to_hour='24')).status_code == 400
    assert post(client,'/legacy/outing',**dict(fields,day='2026-11-27')).status_code == 400
    assert post(client,'/legacy/outing',**dict(fields,pass_no=' ')).status_code == 400
    database.records['outing'].append(dict(id=99,user_id=2,day=TODAY,from_hour=12,to_hour=13,pass_no='X',destination='Other',work='Other'))
    assert post(client,'/legacy/outing/99/delete').status_code == 404
    assert post(client,'/legacy/outing/1/delete').status_code == 303


def test_holiday_requires_actual_admin_not_institute_viewer(fixture):
    client, database, state = fixture
    fields = dict(day='2027-01-01',reason='Tết Dương lịch')
    assert state.actor['can_view_all'] is True
    assert post(client,'/legacy/holiday',**fields).status_code == 403
    assert post(client,'/legacy/holiday/2027-01-01/delete').status_code == 403
    database.admin = True
    assert post(client,'/legacy/holiday',**fields).status_code == 303
    assert post(client,'/legacy/holiday',**dict(fields,reason='Cập nhật')).status_code == 303
    assert len(database.records['holiday']) == 1
    assert database.records['holiday'][0]['reason'] == 'Cập nhật'
    assert '/legacy/holiday/2027-01-01/delete' in client.get('/legacy/holiday').text
    assert post(client,'/legacy/holiday/2027-01-01/delete').status_code == 303


def test_csrf_unauthenticated_and_destructive_get_are_blocked(fixture):
    client, database, state = fixture
    for kind in legacy.KINDS:
        assert client.post('/legacy/'+kind,data={}).status_code == 403
        assert client.post('/legacy/'+kind+'/1/delete',data={}).status_code == 403
        assert client.get('/legacy/'+kind+'/1/delete').status_code in (404,405)
    state.actor = None
    assert client.get('/legacy/leave',follow_redirects=False).headers['location'] == '/login'
    assert client.post('/legacy/leave',data={},follow_redirects=False).headers['location'] == '/login'


def test_duplicate_form_fields_are_rejected(fixture):
    client, database, state = fixture
    response = client.post('/legacy/leave',content='csrf_token=fixture-csrf&from_day=2026-11-26&from_day=2026-11-27',
                           headers={'content-type':'application/x-www-form-urlencoded'})
    assert response.status_code == 400


def test_started_registrations_cannot_be_deleted(fixture):
    client, database, state = fixture
    yesterday = TODAY - timedelta(days=1)
    for kind in ('leave', 'duty'):
        database.records[kind].append(dict(id=7,user_id=1,from_day=yesterday,to_day=TODAY,location='Địa điểm',work='Công việc'))
        response = client.get('/legacy/'+kind)
        assert '/'+kind+'/7/delete' not in response.text
        assert post(client,f'/legacy/{kind}/7/delete').status_code == 404
        assert database.records[kind][0]['id'] == 7
    database.records['outing'].append(dict(id=8,user_id=1,day=TODAY,from_hour=9,to_hour=10,pass_no='P',destination='Địa điểm',work='Công việc'))
    assert '/outing/8/delete' not in client.get('/legacy/outing').text
    assert post(client,'/legacy/outing/8/delete').status_code == 404


def test_identity_form_fields_cannot_choose_another_actor(fixture):
    client, database, state = fixture
    response = post(client,'/legacy/leave',user_id='999',from_day='2026-11-26',to_day='2026-11-26',location='Địa điểm')
    assert response.status_code == 303
    assert database.records['leave'][0]['user_id'] == 1

