"""Run against a PostgreSQL admin test DSN via BAOQS_TEST_DATABASE_URL.

Each run creates and drops a separate synthetic database and restricted app role.
"""
import os
import uuid
from datetime import timedelta
from pathlib import Path

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from staging import store


@pytest.fixture
def database(monkeypatch):
    dsn = os.getenv('BAOQS_TEST_DATABASE_URL')
    if not dsn:
        pytest.skip('BAOQS_TEST_DATABASE_URL is required for isolated PostgreSQL tests')
    name = 'baoqs_test_' + uuid.uuid4().hex
    role = name + '_app'
    with psycopg.connect(dsn, autocommit=True) as admin:
        admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
        app_dsn = make_conninfo(dsn, dbname=name)
        try:
            admin.execute(sql.SQL('CREATE ROLE {} NOLOGIN').format(sql.Identifier(role)))
            with psycopg.connect(app_dsn) as conn:
                conn.execute('''CREATE TABLE public.units(id integer PRIMARY KEY, code varchar(64) UNIQUE NOT NULL,
                    name varchar(255) NOT NULL,parent_id integer REFERENCES public.units(id),
                    is_active boolean NOT NULL DEFAULT true,sort_order integer NOT NULL DEFAULT 50);
                    CREATE TABLE public.users(id integer PRIMARY KEY,username varchar(128) UNIQUE NOT NULL,
                    full_name varchar(255) NOT NULL,unit_id integer REFERENCES public.units(id),
                    role varchar(32) NOT NULL DEFAULT 'member',sso_sub varchar(64),
                    is_active boolean NOT NULL DEFAULT true,password_hash varchar(128));''')
                for unit in store.UNIT_IDS + (255,):
                    conn.execute('INSERT INTO public.units(id,code,name) VALUES(%s,%s,%s)', (unit, str(unit), f'Unit {unit}'))
                conn.execute("INSERT INTO public.units(id,code,name,parent_id)VALUES(999,'child','Child',259),(998,'sibling','Sibling',259)")
                for row in [(1,'reporter','Reporter',999,'member'),(2,'person','Original name',999,'member'),
                            (3,'staff','Staff',67,'member'),(4,'planner','Planner',67,'member'),
                            (5,'director','Director',368,'member'),(6,'admin','Admin',255,'admin'),(7,'parent','Parent',259,'member'),(8,'sibling','Sibling',998,'member')]:
                    conn.execute('INSERT INTO public.users(id,username,full_name,unit_id,role)VALUES(%s,%s,%s,%s,%s)',row)
                conn.execute(Path(__file__).with_name('db.sql').read_text(encoding='utf-8-sig'))
                grants = Path(__file__).with_name('grants.sql').read_text().replace(':"app_role"', sql.Identifier(role).as_string(conn))
                conn.execute(grants)
            monkeypatch.setenv('DATABASE_URL', app_dsn)
            monkeypatch.setenv('PLANNER_LOGIN', 'planner')
            monkeypatch.setattr(store, '_connect', lambda: psycopg.connect(app_dsn, row_factory=psycopg.rows.dict_row, options=f'-c role={role}'))
            yield app_dsn
        finally:
            admin.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(name)))
            admin.execute(sql.SQL('DROP ROLE IF EXISTS {}').format(sql.Identifier(role)))


@pytest.fixture(autouse=True)
def edit_window(monkeypatch):
    monkeypatch.setattr(store, 'now_vn', lambda: store.datetime(2026, 11, 27, 7, 30, tzinfo=store.ZoneInfo('Asia/Ho_Chi_Minh')))


def actor(username):
    units = {'reporter':999,'person':999,'parent':259,'sibling':998,'staff':67,'planner':67,'director':368,'admin':255}
    return store.bind_identity('https://sso.example', 'subject-'+username, username, units[username])


def entries(sick=True):
    return [dict(user_id=1,status='present'), dict(user_id=2,status='sick' if sick else 'leave')]


def test_identity_live_roles_and_column_privileges(database):
    normal, staff, planner, director, admin = [actor(name) for name in ('reporter','staff','planner','director','admin')]
    assert normal['unit_id'] == 999 and normal['branch_id'] == 259 and normal['report_unit_ids'] == [999]
    assert not normal['can_view_all']
    assert staff['can_view_all'] and staff['report_unit_ids'] == [67]
    assert planner['report_unit_ids'] == [67,368]
    assert director['can_view_all'] and not admin['can_view_summary'] and not admin['can_view_all']
    with pytest.raises(PermissionError):
        store.bind_identity('https://sso.example','different','reporter',999)
    with pytest.raises(PermissionError):
        store.bind_identity('https://wrong.example','subject-reporter','reporter',999)
    with pytest.raises(PermissionError):
        store.bind_identity('https://sso.example','subject-reporter','person',259)
    with pytest.raises(PermissionError):
        store.bind_identity('https://sso.example','subject-person','person',67)
    with store._connect() as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute('SELECT password_hash FROM public.users')
    with store._connect() as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE public.users SET full_name='wrong'")
    with psycopg.connect(database) as conn:
        conn.execute("UPDATE public.users SET unit_id=67 WHERE username='reporter'")
        conn.execute("UPDATE public.users SET is_active=false WHERE username='planner'")
    assert store.load_actor('https://sso.example','subject-reporter')['unit_id'] == 67
    assert store.load_actor('https://sso.example','subject-planner') is None


def test_hierarchical_scope_and_cross_branch_rejections(database):
    normal, staff = actor('reporter'), actor('staff')
    assert {row['id'] for row in store.directory(actor('parent'))['units']} == {259,998,999}
    for target in (998,259,67):
        with pytest.raises(PermissionError):
            store.summary(normal,unit_id=target)
        with pytest.raises(PermissionError):
            store.save_report(normal,target,[])
    with pytest.raises(PermissionError):
        store.summary(actor('admin'))
    directory = store.directory(normal)
    assert {row['id'] for row in directory['units']} == {999}
    assert {row['id'] for row in store.directory(staff)['units']} == set(store.UNIT_IDS) | {998,999}
    with pytest.raises(PermissionError):
        store.save_report(normal, 67, [])
    with pytest.raises(PermissionError):
        store.summary(normal, unit_id=67)


def test_report_edits_and_rejections(database):
    normal, staff, planner = actor('reporter'), actor('staff'), actor('planner')
    saved = store.save_report(normal,999,entries(),expected_revision=0)
    assert saved['report']['revision'] == 1
    assert len(saved['roster']) == 2
    with pytest.raises(ValueError):
        store.save_report(normal,999,entries(False),expected_revision=0)
    assert store.save_report(normal,999,entries(False),expected_revision=1)['report']['revision'] == 2
    for bad in [[dict(user_id=3,status='present')], [dict(user_id=1,status='present')]*2,
                [dict(user_id=1,status='invalid'), dict(user_id=2,status='present')], []]:
        with pytest.raises(ValueError):
            store.save_report(normal,999,bad)
    with pytest.raises(PermissionError):
        store.save_report(normal,67,[])
    with pytest.raises(PermissionError):
        store.save_report(staff,368,[dict(user_id=5,status='present')])
    store.save_report(planner,368,[dict(user_id=5,status='present')])
    with pytest.raises(ValueError):
        store.save_report(normal,999,entries(),day=store.today()-timedelta(days=1))
    assert {u["id"] for u in store.summary(normal)["units"]} == {999}
    result=store.summary(staff)
    report=next(r for r in result['reports'] if r['unit_id']==999)
    assert report['total']==2 and report['present']==1 and report['leave']==1 and report['sick']==0
    assert len(result['absences'])==1
    assert len(result['unreported'])==3
    assert store.summary(staff,user_id=1)['absences']==[]


def test_deadline_blocks_new_and_update_but_registered_admin_can_update(database, monkeypatch):
    normal = actor('reporter')
    monkeypatch.setattr(store, 'now_vn', lambda: store.datetime(2026, 11, 27, 8, 0, tzinfo=store.ZoneInfo('Asia/Ho_Chi_Minh')))
    with pytest.raises(PermissionError):
        store.save_report(normal, 999, entries(), expected_revision=0)
    monkeypatch.setattr(store, 'now_vn', lambda: store.datetime(2026, 11, 27, 7, 30, tzinfo=store.ZoneInfo('Asia/Ho_Chi_Minh')))
    store.save_report(normal, 999, entries(), expected_revision=0)
    monkeypatch.setattr(store, 'now_vn', lambda: store.datetime(2026, 11, 27, 8, 0, tzinfo=store.ZoneInfo('Asia/Ho_Chi_Minh')))
    with pytest.raises(PermissionError):
        store.save_report(normal, 999, entries(False), expected_revision=1)
    with psycopg.connect(database) as conn:
        conn.execute('INSERT INTO baoqs.admins(user_id) VALUES(%s)', (normal['id'],))
    admin = store.load_actor('https://sso.example', 'subject-reporter')
    assert admin['local_admin'] and not admin['superadmin']
    updated = store.save_report(admin, 999, entries(False), expected_revision=1)
    assert updated['report']['revision'] == 2


def test_moves_history_and_missing_reports(database,monkeypatch):
    real_today=store.today()
    monkeypatch.setattr(store,'today',lambda:real_today-timedelta(days=7))
    normal,staff=actor('reporter'),actor('staff')
    store.save_report(normal,999,entries())
    monkeypatch.setattr(store,'today',lambda:real_today)
    with psycopg.connect(database) as conn:
        conn.execute("UPDATE public.users SET unit_id=67,full_name='New name' WHERE id=2")
        conn.execute("UPDATE public.units SET name='Renamed unit' WHERE id=999")
    current=store.get_report(normal,999)
    assert [r['user_id'] for r in current['roster']]==[1]
    historic=store.summary(staff,day=real_today-timedelta(days=7))
    assert historic['absences'][0]['name']=='Original name'
    assert historic['absences'][0]['unit_name']=='Child'
    assert len(store.summary(staff)['unreported'])==5
    store.save_report(normal,999,[dict(user_id=1,status='present')])
    store.save_report(staff,67,[dict(user_id=2,status='sick'),dict(user_id=3,status='present'),dict(user_id=4,status='present')])
    assert store.summary(staff,period='week',unit_id=67,user_id=2)['absences'][0]['name']=='New name'


def test_daily_overview_is_today_branch_read_only(database, monkeypatch):
    current_day = store.today()
    normal, sibling, parent, staff, director, admin = [actor(name) for name in
        ('reporter','sibling','parent','staff','director','admin')]
    monkeypatch.setattr(store, 'today', lambda: current_day - timedelta(days=1))
    store.save_report(sibling,998,[dict(user_id=8,status='leave')])
    monkeypatch.setattr(store, 'today', lambda: current_day)
    store.save_report(normal,999,entries())
    store.save_report(sibling,998,[dict(user_id=8,status='sick')])
    store.save_report(parent,259,[dict(user_id=7,status='present')])
    store.save_report(staff,67,[dict(user_id=3,status='present'),dict(user_id=4,status='present')])
    overview = store.daily_overview(normal)
    assert overview['start'] == overview['end'] == overview['day'] == current_day
    assert overview['period'] == 'day'
    assert {unit['id'] for unit in overview['units']} == {259,998,999}
    assert {row['unit_id'] for row in overview['reports']} == {259,998,999}
    assert {row['user_id'] for row in overview['absences']} == {2,8}
    assert all(row['day'] == current_day for row in overview['reports'] + overview['absences'])
    assert store.summary(normal)['reports'][0]['unit_id'] == 999
    for target in (998,259,67):
        with pytest.raises(PermissionError): store.summary(normal,day=current_day-timedelta(days=1),unit_id=target)
        with pytest.raises(PermissionError): store.get_report(normal,target)
        with pytest.raises(PermissionError): store.save_report(normal,target,[])
    with pytest.raises(TypeError): store.daily_overview(normal,day=current_day-timedelta(days=1))
    with pytest.raises(TypeError): store.daily_overview(normal,unit_id=67)
    with pytest.raises(PermissionError): store.daily_overview(admin)
    for all_reader in (staff,director):
        assert {unit['id'] for unit in store.daily_overview(all_reader)['units']} == set(store.UNIT_IDS) | {998,999}
    # Client-side role claims never widen the live actor's scope.
    forged = dict(normal,can_view_all=True,branch_id=67)
    assert {unit['id'] for unit in store.daily_overview(forged)['units']} == {259,998,999}
    with psycopg.connect(database) as conn:
        conn.execute('UPDATE public.users SET unit_id=67 WHERE id=1')
    assert {unit['id'] for unit in store.daily_overview(normal)['units']} == set(store.UNIT_IDS) | {998,999}
    with psycopg.connect(database) as conn:
        conn.execute('UPDATE public.users SET is_active=false WHERE id=1')
    with pytest.raises(PermissionError): store.daily_overview(normal)


def test_daily_overview_scope_and_fixed_day_without_database(monkeypatch):
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): pass
    marker = Connection()
    monkeypatch.setattr(store, '_connect', lambda: marker)
    current = dict(id=1,can_view_summary=True,can_view_all=False,branch_id=259)
    monkeypatch.setattr(store, '_actor', lambda conn, user_id: current.copy())
    mapping = {259:259,999:259,998:259,67:67,368:368,24:24}
    units = {unit:dict(id=unit) for unit in mapping}
    monkeypatch.setattr(store, '_directory', lambda conn: (units,mapping))
    calls = []
    def read(conn, directory, branches, selected, day, period, start, end, person):
        calls.append((selected, day, period, start, end, person))
        return {'selected':selected}
    monkeypatch.setattr(store, '_read_summary', read)
    fixed_day = store._day('2026-11-27')
    monkeypatch.setattr(store, 'today', lambda: fixed_day)
    assert set(store.daily_overview(dict(id=1,can_view_all=True))['selected']) == {259,999,998}
    assert calls[-1][1:] == (fixed_day,'day',fixed_day,fixed_day+timedelta(days=1),None)
    current['can_view_all'] = True
    assert set(store.daily_overview(dict(id=1))['selected']) == set(mapping)
    current['can_view_summary'] = False
    with pytest.raises(PermissionError): store.daily_overview(dict(id=1))
    with pytest.raises(TypeError): store.daily_overview(dict(id=1),period='week')
    assert len(calls) == 2
def test_scoped_application_admin(database):
    reporter = actor('reporter')
    assert not reporter['can_manage_holidays']
    with psycopg.connect(database) as conn:
        conn.execute("INSERT INTO baoqs.admins(user_id) VALUES(%s)", (reporter['id'],))
    refreshed = store.load_actor('https://sso.example', 'subject-reporter')
    assert refreshed['can_manage_holidays'] and not refreshed['can_view_all']
    assert refreshed['report_unit_ids'] == [999]
    with store._connect() as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("DELETE FROM baoqs.admins")


def test_superadmin_grant_and_revocation(database):
    account = actor('reporter')
    with psycopg.connect(database) as conn:
        conn.execute("INSERT INTO baoqs.admins(user_id,is_superadmin) VALUES(%s,true)", (account['id'],))
    elevated = store.load_actor('https://sso.example', 'subject-reporter')
    assert elevated['can_manage_holidays'] and elevated['can_view_all']
    assert set(elevated['report_unit_ids']) == set(store.UNIT_IDS) | {998,999}
    store.save_report(elevated, 998, [dict(user_id=8,status='present')])
    assert store.summary(elevated, period='week', unit_id=998)['reports']
    with psycopg.connect(database) as conn:
        conn.execute("DELETE FROM baoqs.admins WHERE user_id=%s", (account['id'],))
    with pytest.raises(PermissionError):
        store.save_report(elevated, 998, [dict(user_id=8,status='present')])


def test_range_pages_keep_complete_period_and_scope(database):
    reporter = actor('reporter')
    store.save_report(reporter, 999, entries())
    params = dict(period='range', start='2025-11-01', end='2026-11-27', unit_id=999)
    first = store.summary(reporter, **params)
    last = store.summary(reporter, page=13, **params)
    assert first['has_next'] and last['has_previous'] and not last['has_next']
    assert first['detail_end'] < last['detail_start']
    assert not first['reports'] and len(last['reports']) == 1
    for result in (first, last):
        assert result['reported_count'] == 1
        assert result['expected_count'] == (result['end'] - result['start']).days + 1
        assert len(result['absences']) == 1
    with pytest.raises(PermissionError):
        store.summary(reporter, **dict(params, unit_id=67))
    with pytest.raises(ValueError):
        store.summary(reporter, page=14, **params)
