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

# Synthetic directory mirrors the production shape (current establishment):
# root 255, flat ban/cơ quan (23), Tham mưu (67) with its command unit (371),
# BGD (368), the modern institute 380 with rooms 278/999/998, and the modern
# institute 382 with room 444. Legacy duplicates 259 and 24 (direct children
# of 255, like production, deactivated in the directory, with direct members
# but NO sub-units) fold into the modern same-name institutes and no longer
# file reports of their own.
ROOT = 255
ALL_UNITS = {255, 23, 67, 371, 368, 380, 278, 382, 259, 999, 998, 24, 444}
INSTITUTE_380 = {259, 999, 998, 380, 278}
INSTITUTE_382 = {382, 24, 444}
THAM_MUOU = {67, 371}
# Report points: co quan file one report for the subtree (67 covers 371); each
# modern room/ban under a specialized institute files its own; the modern
# institute files for its direct members plus the legacy duplicate's members
# (380 covers 259, 382 covers 24); legacy units themselves never file.
# 255/23/278 have no non-admin members; 382 has none directly.
REPORT_POINTS = {67, 368, 380, 999, 998, 382, 444}
INSTITUTE_380_POINTS = {380, 999, 998}
INSTITUTE_382_POINTS = {382, 444}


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
                # Current establishment: rooms are children of the MODERN institutes;
                # the legacy duplicates are inactive leaf shells (direct members only).
                for unit, parent, uname in [(255, None, 'Viện'), (23, 255, 'Unit 23'), (67, 255, 'Tham mưu'),
                                            (371, 67, 'Unit 371'), (368, 255, 'BGD'),
                                            (380, 255, 'Unit 380'), (278, 380, 'Unit 278'), (382, 255, 'Unit 382'),
                                            (259, 255, 'Unit 259'), (999, 380, 'Child'), (998, 380, 'Sibling'),
                                            (24, 255, 'Viện Tên lửa cũ'), (444, 382, 'Unit 444')]:
                    conn.execute('INSERT INTO public.units(id,code,name,parent_id)VALUES(%s,%s,%s,%s)',
                                 (unit, str(unit), uname, parent))
                # Production deactivates the legacy duplicate units; keep 24 and 259 inactive.
                conn.execute('UPDATE public.units SET is_active=false WHERE id IN (24, 259)')
                for row in [(1, 'reporter', 'Reporter', 999, 'member'), (2, 'person', 'Original name', 999, 'member'),
                            (3, 'staff', 'Staff', 67, 'member'), (4, 'planner', 'Planner', 67, 'member'),
                            (5, 'leader', 'Leader', 371, 'unit_leader'), (6, 'director', 'Director', 368, 'member'),
                            (7, 'parent', 'Parent', 259, 'member'), (8, 'sibling', 'Sibling', 998, 'member'),
                            (9, 'admin', 'Admin', 255, 'admin'), (10, 'super', 'Super', 380, 'member'),
                            (11, 'legacy', 'Legacy', 24, 'member'), (13, 'nested', 'Nested', 444, 'member')]:
                    conn.execute('INSERT INTO public.users(id,username,full_name,unit_id,role)VALUES(%s,%s,%s,%s,%s)', row)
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
    units = {'reporter': 999, 'person': 999, 'parent': 259, 'sibling': 998, 'staff': 67, 'planner': 67,
             'leader': 371, 'director': 368, 'admin': 255, 'super': 380, 'legacy': 24, 'nested': 444}
    return store.bind_identity('https://sso.example', 'subject-' + username, username, units[username])


def entries(sick=True):
    return [dict(user_id=1, status='present'), dict(user_id=2, status='sick' if sick else 'leave')]


def test_identity_live_roles_and_column_privileges(database):
    normal, staff, planner, leader, director, admin = [actor(name) for name in
        ('reporter', 'staff', 'planner', 'leader', 'director', 'admin')]
    assert normal['unit_id'] == 999 and normal['top_unit_id'] == 380 and normal['report_unit_ids'] == [999]
    assert not normal['can_view_all']
    assert staff['top_unit_id'] == 67 and staff['report_unit_ids'] == [67] and not staff['can_view_all']
    assert planner['report_unit_ids'] == [67, 368]
    assert leader['can_view_all'] and director['can_view_all']
    assert admin['can_view_summary'] and not admin['can_view_all']
    with pytest.raises(PermissionError):
        store.bind_identity('https://sso.example', 'different', 'reporter', 999)
    with pytest.raises(PermissionError):
        store.bind_identity('https://wrong.example', 'subject-reporter', 'reporter', 999)
    with pytest.raises(PermissionError):
        store.bind_identity('https://sso.example', 'subject-reporter', 'person', 259)
    with pytest.raises(PermissionError):
        store.bind_identity('https://sso.example', 'subject-person', 'person', 67)
    with store._connect() as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute('SELECT password_hash FROM public.users')
    with store._connect() as conn:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("UPDATE public.users SET full_name='wrong'")
    with psycopg.connect(database) as conn:
        conn.execute("UPDATE public.users SET unit_id=67 WHERE username='reporter'")
        conn.execute("UPDATE public.users SET is_active=false WHERE username='planner'")
    assert store.load_actor('https://sso.example', 'subject-reporter')['top_unit_id'] == 67
    assert store.load_actor('https://sso.example', 'subject-planner') is None


def test_hierarchical_scope_and_cross_branch_rejections(database):
    normal, staff, parent, admin = actor('reporter'), actor('staff'), actor('parent'), actor('admin')
    # Legacy 259 members and 380 members share the folded institute 380; the
    # visible units are the report points of the folded family.
    assert {row['id'] for row in store.directory(parent)['units']} == INSTITUTE_380_POINTS
    assert {row['id'] for row in store.directory(normal)['units']} == INSTITUTE_380_POINTS
    # A co quan member sees the co quan's single report point (371 files with 67).
    assert {row['id'] for row in store.directory(staff)['units']} == {67}
    # In-institute unit filters are allowed...
    assert {row['id'] for row in store.summary(normal, unit_id=998)['units']} == {998}
    assert {row['id'] for row in store.summary(normal, unit_id=380)['units']} == INSTITUTE_380_POINTS
    # ...across institutes never.
    for target in (67, 23, 368):
        with pytest.raises(PermissionError):
            store.summary(normal, unit_id=target)
        with pytest.raises(PermissionError):
            store.save_report(normal, target, [])
    # A root-level account without superadmin sees no report point (the root
    # only files a report when it has direct members; 'admin' does not count).
    assert {row['id'] for row in store.directory(admin)['units']} == set()
    with pytest.raises(PermissionError):
        store.summary(admin, unit_id=67)


def test_inactive_legacy_unit_folds_into_modern_institute(database):
    legacy = actor('legacy')
    # Even though unit 24 is deactivated in the directory, its members map to the
    # modern same-name institute 382 and keep full institute visibility.
    assert legacy['unit_id'] == 24 and legacy['top_unit_id'] == 382
    assert legacy['can_view_summary'] and not legacy['can_view_all']
    # Current establishment: the legacy unit no longer files its own report; its
    # member files the modern institute's report (roster: 382's direct members
    # plus the legacy unit's members — here only user 11).
    assert legacy['report_unit_ids'] == [382]
    assert {row['id'] for row in store.directory(legacy)['units']} == INSTITUTE_382_POINTS
    # A modern room of the folded institute keeps its own report.
    nested = actor('nested')
    assert nested['unit_id'] == 444 and nested['top_unit_id'] == 382
    assert nested['report_unit_ids'] == [444]
    assert {row['id'] for row in store.directory(nested)['units']} == INSTITUTE_382_POINTS
    # Files the modern institute's report covering the legacy member...
    store.save_report(legacy, 382, [dict(user_id=11, status='present')])
    # ...but can never file the legacy unit's own report...
    with pytest.raises(PermissionError):
        store.save_report(legacy, 24, [dict(user_id=11, status='present')])
    # ...view the folded modern institute...
    assert {row['id'] for row in store.summary(legacy, unit_id=382)['units']} == INSTITUTE_382_POINTS
    # Filtering by the legacy unit shows the modern institute's family.
    assert {row['id'] for row in store.summary(legacy, unit_id=24)['units']} == INSTITUTE_382_POINTS
    # ...but never another institute.
    for target in (380, 259, 67, 23, 368):
        with pytest.raises(PermissionError):
            store.summary(legacy, unit_id=target)
        with pytest.raises(PermissionError):
            store.save_report(legacy, target, [])


def test_user_without_unit_is_rejected_with_clear_message(database):
    with psycopg.connect(database) as conn:
        conn.execute("INSERT INTO public.users(id,username,full_name,unit_id,role)VALUES(12,'nodept','No Dept',NULL,'member')")
    with pytest.raises(PermissionError, match='chưa được gán đơn vị'):
        store.bind_shared_profile('nodept', None)
    # The OIDC/SSO path also refuses a unitless account (its profile has no unit).
    with pytest.raises(PermissionError):
        store.bind_identity('https://sso.example', 'subject-nodept', 'nodept', None)
    with pytest.raises(PermissionError):
        store.bind_oidc_username('nodept')


def test_report_edits_and_rejections(database):
    normal, staff, planner, leader = actor('reporter'), actor('staff'), actor('planner'), actor('leader')
    saved = store.save_report(normal, 999, entries(), expected_revision=0)
    assert saved['report']['revision'] == 1
    assert len(saved['roster']) == 2
    with pytest.raises(ValueError):
        store.save_report(normal, 999, entries(False), expected_revision=0)
    assert store.save_report(normal, 999, entries(False), expected_revision=1)['report']['revision'] == 2
    for bad in [[dict(user_id=3, status='present')], [dict(user_id=1, status='present')]*2,
                [dict(user_id=1, status='invalid'), dict(user_id=2, status='present')], []]:
        with pytest.raises(ValueError):
            store.save_report(normal, 999, bad)
    with pytest.raises(PermissionError):
        store.save_report(normal, 67, [])
    # A sub-unit of a co quan (371) no longer files its own report.
    with pytest.raises(PermissionError):
        store.save_report(leader, 371, [dict(user_id=5, status='present')])
    with pytest.raises(PermissionError):
        store.save_report(staff, 368, [dict(user_id=6, status='present')])
    store.save_report(planner, 368, [dict(user_id=6, status='present')])
    with pytest.raises(ValueError):
        store.save_report(normal, 999, entries(), day=store.today() - timedelta(days=1))
    assert {u["id"] for u in store.summary(normal)["units"]} == INSTITUTE_380_POINTS
    result = store.summary(leader)
    report = next(r for r in result['reports'] if r['unit_id'] == 999)
    assert report['total'] == 2 and report['present'] == 1 and report['leave'] == 1 and report['sick'] == 0
    assert len(result['absences']) == 1
    # The co quan files one report for its whole subtree (371 is not a point);
    # legacy units 259/24 never appear (their members file with 380/382).
    assert {row['unit_id'] for row in result['unreported']} == {67, 380, 998, 382, 444}
    assert store.summary(leader, user_id=1)['absences'] == []


def test_new_reason_statuses_and_historical_entries(database):
    normal = actor('reporter')
    saved = store.save_report(normal, 999, [dict(user_id=1, status='waiting'), dict(user_id=2, status='maternity')],
                              expected_revision=0)
    assert saved['report']['revision'] == 1
    # The deprecated status can no longer be entered in a report.
    with pytest.raises(ValueError):
        store.save_report(normal, 999, [dict(user_id=1, status='unexplained'), dict(user_id=2, status='present')],
                          expected_revision=1)
    # Study (Di hoc) is a regular reason again.
    saved_study = store.save_report(normal, 999, [dict(user_id=1, status='study'), dict(user_id=2, status='present')],
                                    expected_revision=1)
    assert saved_study['report']['revision'] == 2
    report = store.get_report(normal, 999)
    assert {r['user_id']: r['status'] for r in report['roster']} == {1: 'study', 2: 'present'}
    history = report['history'][0]
    assert history['study'] == 1 and history['present'] == 1 and history['absent'] == 1
    row = next(r for r in store.summary(normal)['reports'] if r['unit_id'] == 999)
    assert row['study'] == 1 and row['absent'] == 1
    # Historical entries keep their true status, still count as absent, and show the old label.
    with psycopg.connect(database) as conn:
        yesterday = store.today() - timedelta(days=1)
        conn.execute("INSERT INTO baoqs.reports(unit_id,day,unit_name,reporter_id,reporter_name) VALUES(999,%s,'Child',1,'Reporter')", (yesterday,))
        conn.execute("INSERT INTO baoqs.entries(unit_id,day,user_id,name,username,status) VALUES(999,%s,2,'Original name','person','study')", (yesterday,))
    historic = store.summary(normal, day=yesterday)
    row = next(r for r in historic['reports'] if r['unit_id'] == 999)
    assert row['absent'] == 1 and row['waiting'] == 0 and row['maternity'] == 0
    assert historic['absences'][0]['status'] == 'study'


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


def test_moves_history_and_missing_reports(database, monkeypatch):
    real_today = store.today()
    monkeypatch.setattr(store, 'today', lambda: real_today - timedelta(days=7))
    normal, staff = actor('reporter'), actor('staff')
    store.save_report(normal, 999, entries())
    monkeypatch.setattr(store, 'today', lambda: real_today)
    with psycopg.connect(database) as conn:
        conn.execute("UPDATE public.users SET unit_id=67,full_name='New name' WHERE id=2")
        conn.execute("UPDATE public.units SET name='Renamed unit' WHERE id=999")
    current = store.get_report(normal, 999)
    assert [r['user_id'] for r in current['roster']] == [1]
    historic = store.summary(normal, day=real_today - timedelta(days=7))
    assert historic['absences'][0]['name'] == 'Original name'
    assert historic['absences'][0]['unit_name'] == 'Child'
    # Family 380 report points: 380 (covers 259's member), 999, 998.
    assert len(store.summary(normal)['unreported']) == 3
    store.save_report(normal, 999, [dict(user_id=1, status='present')])
    # The co quan's single report covers the command unit (371) as well.
    store.save_report(staff, 67, [dict(user_id=2, status='sick'), dict(user_id=3, status='present'),
                                  dict(user_id=4, status='present'), dict(user_id=5, status='present')])
    assert store.summary(staff, period='week', unit_id=67, user_id=2)['absences'][0]['name'] == 'New name'


def test_daily_overview_is_today_institute_read_only(database, monkeypatch):
    current_day = store.today()
    normal, sibling, parent, staff, leader, director, admin = [actor(name) for name in
        ('reporter', 'sibling', 'parent', 'staff', 'leader', 'director', 'admin')]
    monkeypatch.setattr(store, 'today', lambda: current_day - timedelta(days=1))
    store.save_report(sibling, 998, [dict(user_id=8, status='leave')])
    monkeypatch.setattr(store, 'today', lambda: current_day)
    store.save_report(normal, 999, entries())
    store.save_report(sibling, 998, [dict(user_id=8, status='sick')])
    # Current establishment: the legacy unit 259 member files the modern
    # institute 380's report, whose roster also covers 380's own member (10).
    store.save_report(parent, 380, [dict(user_id=7, status='present'), dict(user_id=10, status='present')])
    # The co quan's single report covers the command unit (371) as well.
    store.save_report(staff, 67, [dict(user_id=3, status='present'), dict(user_id=4, status='present'),
                                  dict(user_id=5, status='present')])
    overview = store.daily_overview(normal)
    all_units = {u['id']: u for u in store.daily_overview(leader)['units']}
    assert all_units[999]['roster_size'] == 2 and all_units[444]['roster_size'] == 1
    assert all_units[67]['roster_size'] == 3  # co quan roster spans the command unit
    assert all_units[380]['roster_size'] == 2  # institute roster spans legacy unit 259
    assert overview['start'] == overview['end'] == overview['day'] == current_day
    assert overview['period'] == 'day'
    assert {unit['id'] for unit in overview['units']} == INSTITUTE_380_POINTS
    assert {row['unit_id'] for row in overview['reports']} == {380, 998, 999}
    assert {row['user_id'] for row in overview['absences']} == {2, 8}
    assert all(row['day'] == current_day for row in overview['reports'] + overview['absences'])
    assert store.summary(normal)['reports'][0]['unit_id'] == 380
    for target in (67, 368, 23, 382):
        with pytest.raises(PermissionError):
            store.summary(normal, unit_id=target)
        with pytest.raises(PermissionError):
            store.get_report(normal, target)
        with pytest.raises(PermissionError):
            store.save_report(normal, target, [])
    # Same-institute units are readable but still not reportable by members.
    assert {row['id'] for row in store.summary(normal, unit_id=998)['units']} == {998}
    with pytest.raises(PermissionError):
        store.get_report(normal, 998)
    with pytest.raises(PermissionError):
        store.save_report(normal, 998, [])
    with pytest.raises(TypeError):
        store.daily_overview(normal, day=current_day - timedelta(days=1))
    with pytest.raises(TypeError):
        store.daily_overview(normal, unit_id=67)
    for all_reader in (leader, director):
        assert {unit['id'] for unit in store.daily_overview(all_reader)['units']} == REPORT_POINTS
    assert {unit['id'] for unit in store.daily_overview(admin)['units']} == set()
    # Client-side role claims never widen the live actor's scope.
    forged = dict(normal, can_view_all=True, top_unit_id=380)
    assert {unit['id'] for unit in store.daily_overview(forged)['units']} == INSTITUTE_380_POINTS
    with psycopg.connect(database) as conn:
        conn.execute("UPDATE public.users SET unit_id=371, role='unit_leader' WHERE id=1")
    assert {unit['id'] for unit in store.daily_overview(normal)['units']} == REPORT_POINTS
    with psycopg.connect(database) as conn:
        conn.execute('UPDATE public.users SET is_active=false WHERE id=1')
    with pytest.raises(PermissionError):
        store.daily_overview(normal)


def test_daily_overview_scope_and_fixed_day_without_database(monkeypatch):
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): pass
    marker = Connection()
    monkeypatch.setattr(store, '_connect', lambda: marker)
    current = dict(id=1, unit_id=999, top_unit_id=380, can_view_summary=True, can_view_all=False)
    monkeypatch.setattr(store, '_actor', lambda conn, user_id: current.copy())
    mapping = {259: 380, 999: 380, 998: 380, 380: 380, 278: 380, 67: 67, 371: 67, 368: 368, 255: 255}
    units = {unit: dict(id=unit, name=f'Unit {unit}', sort_order=10) for unit in mapping}
    monkeypatch.setattr(store, '_directory', lambda conn: (units, mapping))
    calls = []
    def read(conn, directory, branches, selected, day, period, start, end, person, page=1):
        calls.append((selected, day, period, start, end, person))
        return {'selected': selected}
    monkeypatch.setattr(store, '_read_summary', read)
    fixed_day = store._day('2026-11-27')
    monkeypatch.setattr(store, 'today', lambda: fixed_day)
    assert set(store.daily_overview(dict(id=1, can_view_all=True))['selected']) == INSTITUTE_380
    assert calls[-1][1:] == (fixed_day, 'day', fixed_day, fixed_day + timedelta(days=1), None)
    current['can_view_all'] = True
    assert set(store.daily_overview(dict(id=1))['selected']) == set(mapping)
    current['can_view_summary'] = False
    with pytest.raises(PermissionError):
        store.daily_overview(dict(id=1))
    with pytest.raises(TypeError):
        store.daily_overview(dict(id=1), period='week')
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
    account = actor('super')
    with psycopg.connect(database) as conn:
        conn.execute("INSERT INTO baoqs.admins(user_id,is_superadmin) VALUES(%s,true)", (account['id'],))
    elevated = store.load_actor('https://sso.example', 'subject-super')
    assert elevated['can_manage_holidays'] and elevated['can_view_all']
    # Superadmins file for every report point (not for non-point sub-units).
    assert set(elevated['report_unit_ids']) == REPORT_POINTS
    store.save_report(elevated, 998, [dict(user_id=8, status='present')])
    assert store.summary(elevated, period='week', unit_id=998)['reports']
    with psycopg.connect(database) as conn:
        conn.execute("DELETE FROM baoqs.admins WHERE user_id=%s", (account['id'],))
    with pytest.raises(PermissionError):
        store.save_report(elevated, 998, [dict(user_id=8, status='present')])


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


def test_pre_reorganization_directory_does_not_fold_active_institutes(monkeypatch):
    """Test-server directories keep 259/264 active under 255 without 390."""
    units = {
        255: dict(id=255, code='255', name='Viện', parent_id=None, is_active=True, sort_order=0),
        67: dict(id=67, code='67', name='Tham mưu', parent_id=255, is_active=True, sort_order=20),
        371: dict(id=371, code='371', name='Chỉ huy TM', parent_id=67, is_active=True, sort_order=21),
        259: dict(id=259, code='259', name='Viện CNTT-ĐT', parent_id=255, is_active=True, sort_order=30),
        380: dict(id=380, code='380', name='QL Trang bị viện CNTT-ĐT', parent_id=259, is_active=True, sort_order=5),
        501: dict(id=501, code='501', name='Phòng A CNTT', parent_id=259, is_active=True, sort_order=31),
        264: dict(id=264, code='264', name='Viện CNNĐ', parent_id=255, is_active=True, sort_order=35),
        502: dict(id=502, code='502', name='Phòng B CNNĐ', parent_id=264, is_active=True, sort_order=36),
    }

    class FakeConn:
        def execute(self, *args, **kwargs):
            class Result:
                def fetchall(self_inner):
                    return list(units.values())
            return Result()

    assert store._active_legacy_map(units) == {}
    assert store._specialized_institutes(units) == frozenset({259, 264})
    assert not store._is_legacy_unit(259, units)
    assert not store._is_legacy_unit(380, units)

    parsed_units, mapping = store._directory(FakeConn())
    assert mapping == {255: 255, 67: 67, 371: 67, 259: 259, 380: 259, 501: 259, 264: 264, 502: 264}
    counts = {67: 10, 371: 2, 259: 3, 380: 1, 501: 5, 264: 0, 502: 4}
    assert store._is_report_point(67, parsed_units, mapping, counts)
    assert not store._is_report_point(371, parsed_units, mapping, counts)
    assert store._is_report_point(259, parsed_units, mapping, counts)
    assert store._is_report_point(380, parsed_units, mapping, counts)
    assert store._is_report_point(501, parsed_units, mapping, counts)
    assert not store._is_report_point(264, parsed_units, mapping, counts)
    assert store._is_report_point(502, parsed_units, mapping, counts)
    assert store._point_units(67, parsed_units, mapping) == [67, 371]
    assert store._point_units(259, parsed_units, mapping) == [259]


def test_absence_location_date_range_and_multiday_carryover(database, monkeypatch):
    reporter = actor('reporter')
    day1 = store.date(2026, 11, 27)
    monkeypatch.setattr(store, 'now_vn', lambda: store.datetime(2026, 11, 27, 7, 30, tzinfo=store.ZoneInfo('Asia/Ho_Chi_Minh')))

    # Invalid date ranges are rejected.
    with pytest.raises(ValueError, match='Ngày kết thúc'):
        store.save_report(reporter, 999, [
            dict(user_id=1, status='duty', location='Hà Nội', absent_from='2026-11-27', absent_to='2026-11-26'),
            dict(user_id=2, status='present'),
        ], expected_revision=0)
    with pytest.raises(ValueError, match='bao gồm ngày báo cáo'):
        store.save_report(reporter, 999, [
            dict(user_id=1, status='duty', location='Hà Nội', absent_from='2026-11-28', absent_to='2026-11-30'),
            dict(user_id=2, status='present'),
        ], expected_revision=0)

    # Save Day 1: user 1 multi-day duty with location; user 2 sick with omitted dates -> defaults to day1..day1.
    saved1 = store.save_report(reporter, 999, [
        dict(user_id=1, status='duty', location='Hà Nội', absent_from='2026-11-27', absent_to='2026-11-30'),
        dict(user_id=2, status='sick'),
    ], expected_revision=0)
    r1 = {row['user_id']: row for row in saved1['roster']}
    assert r1[1]['status'] == 'duty' and r1[1]['location'] == 'Hà Nội'
    assert r1[1]['absent_from'] == '2026-11-27' and r1[1]['absent_to'] == '2026-11-30'
    assert r1[2]['status'] == 'sick' and r1[2]['location'] == ''
    assert r1[2]['absent_from'] == '2026-11-27' and r1[2]['absent_to'] == '2026-11-27'

    # Advance to Day 2 (no report yet): user 1 carries over; user 2 resets to present.
    monkeypatch.setattr(store, 'now_vn', lambda: store.datetime(2026, 11, 28, 7, 30, tzinfo=store.ZoneInfo('Asia/Ho_Chi_Minh')))
    day2 = store.get_report(reporter, 999)
    assert day2['report'] is None and day2['carried_count'] == 1
    r2 = {row['user_id']: row for row in day2['roster']}
    assert r2[1]['status'] == 'duty' and r2[1]['location'] == 'Hà Nội'
    assert r2[1]['absent_from'] == '2026-11-27' and r2[1]['absent_to'] == '2026-11-30' and r2[1]['carried'] is True
    assert r2[2]['status'] == 'present' and r2[2]['location'] == '' and r2[2]['carried'] is False

    # Unreported Day 2 still surfaces user 1 on daily_overview and summary.
    overview2 = store.daily_overview(reporter)
    assert overview2['carried_reports'] and overview2['carried_reports'][0]['unit_id'] == 999
    assert overview2['carried_reports'][0]['absent'] == 1 and overview2['carried_reports'][0]['duty'] == 1
    assert any(a['user_id'] == 1 and a['status'] == 'duty' and a['location'] == 'Hà Nội' and a['carried'] for a in overview2['absences'])
    summary2 = store.summary(reporter)
    assert summary2['carried_reports'] and summary2['carried_reports'][0]['duty'] == 1
    assert any(a['user_id'] == 1 and a['carried'] for a in summary2['absences'])

    # Override user 1 back to present on Day 2 (early return) -> Day 3 no longer carries over.
    store.save_report(reporter, 999, [
        dict(user_id=1, status='present'),
        dict(user_id=2, status='present'),
    ], expected_revision=0)
    monkeypatch.setattr(store, 'now_vn', lambda: store.datetime(2026, 11, 29, 7, 30, tzinfo=store.ZoneInfo('Asia/Ho_Chi_Minh')))
    day3 = store.get_report(reporter, 999)
    assert day3['carried_count'] == 0
    assert all(row['status'] == 'present' and not row['carried'] for row in day3['roster'])
    overview3 = store.daily_overview(reporter)
    assert overview3['carried_reports'] == [] and overview3['absences'] == []


def test_direct_institute_duplicate_names_excluded_from_counts_and_roster():
    import unicodedata
    units = {
        255: dict(id=255, code='255', name='Viện', parent_id=None, is_active=True, sort_order=0),
        63: dict(id=63, code='63', name='Phòng HCKT', parent_id=255, is_active=True, sort_order=10),
        259: dict(id=259, code='259', name='Viện CNTT-ĐT', parent_id=255, is_active=True, sort_order=20),
        501: dict(id=501, code='501', name='Phòng Nghiên cứu', parent_id=259, is_active=True, sort_order=21),
    }
    mapping = {255: 255, 63: 63, 259: 259, 501: 259}
    nfd_name = unicodedata.normalize('NFD', 'Nguyễn Cảnh Hùng')
    users = [
        dict(id=1, username='vcnttdt.hungnc', full_name='Nguyễn Cảnh Hùng', unit_id=501, role='member'),
        dict(id=2, username='vcnttdt.admin', full_name=nfd_name.upper(), unit_id=259, role='admin'),
        dict(id=3, username='cntt.tlkh', full_name='Nguyễn Cảnh Hùng', unit_id=259, role='member'),
        dict(id=4, username='vcnttdt.hungnc2', full_name='Nguyễn Cảnh Hùng', unit_id=259, role='member'),
        dict(id=5, username='cntt.tbth', full_name='Thái Văn Quốc Sỹ', unit_id=259, role='member'),
        dict(id=6, username='cntt.tlkh_extra', full_name='Thái Văn Quốc Sỹ', unit_id=259, role='member'),
        dict(id=7, username='hckt.tien', full_name='Trần Tân Tiến', unit_id=63, role='member'),
        dict(id=8, username='vlkt.tbkh', full_name='Trần Tân Tiến', unit_id=259, role='unit_leader'),
    ]

    class FakeConn:
        def execute(self, *args, **kwargs):
            class Result:
                def fetchall(self_inner):
                    return list(users)
            return Result()

    filtered = store._active_roster_users(FakeConn(), units, mapping)
    # 2 (admin) and 3 (tlkh) duplicate sub-unit 501; 4 (personal member) is KEPT;
    # 5 is kept, 6 (functional duplicate) is excluded; 8 (different branch 63) is kept.
    assert [u['id'] for u in filtered] == [1, 4, 5, 7, 8]
    counts = store._direct_counts(FakeConn(), units, mapping)
    assert counts[259] == 3 and counts[501] == 1 and counts[63] == 1
    assert store._is_report_point(259, units, mapping, counts)

    # When only duplicate functional direct accounts remain in 259, 259 stops being a report point.
    users[:] = [users[0], users[1], users[2]]
    counts_only_dup = store._direct_counts(FakeConn(), units, mapping)
    assert 259 not in counts_only_dup
    assert not store._is_report_point(259, units, mapping, counts_only_dup)
    assert store._roster(FakeConn(), 501, units, mapping) == [
        dict(user_id=1, username='vcnttdt.hungnc', name='Nguyễn Cảnh Hùng')
    ]

    # Order-independent Option A: smaller-id functional direct account is excluded
    # even when the larger-id personal direct account comes later in SQL order.
    users[:] = [
        dict(id=2, username='cntt.admin', full_name='Lê Văn An', unit_id=259, role='admin'),
        dict(id=9, username='vcnttdt.anlv', full_name='Lê Văn An', unit_id=259, role='member'),
    ]
    ordered = store._active_roster_users(FakeConn(), units, mapping)
    assert [u['id'] for u in ordered] == [9]



