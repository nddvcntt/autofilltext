"""Attendance storage beside maillocal's live, read-only personnel directory."""
from __future__ import annotations

import os
import re
import unicodedata
from collections import Counter
from calendar import monthrange
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row

# Directory roots: the institute and the whole-institute viewer groups.
ROOT_UNIT = 255
BGD_UNIT = 368
THAM_MUOU_UNIT = 67
THAM_MUOU_COMMAND_UNIT = 371
# Legacy duplicate units from the pre-reorganization directory: folded into the modern same-name institute.
LEGACY_MAP = {24: 382, 259: 380, 262: 386, 263: 384, 264: 390, 265: 388}
# Specialized institutes: the only branches whose sub-units (rooms/bans) file separate reports.
# Every other top unit (BGD, the co quan) files ONE report covering its whole subtree.
SPECIALIZED_INSTITUTES = frozenset(LEGACY_MAP.values())


def _active_legacy_map(units):
    """Return legacy->modern pairs only when the legacy unit is inactive and
    the modern replacement is an active top-level institute under ROOT_UNIT."""
    if not units:
        return {}
    return {
        old: new for old, new in LEGACY_MAP.items()
        if old in units and not units[old].get('is_active', True)
        and new in units and units[new].get('is_active', True)
        and units[new].get('parent_id') == ROOT_UNIT
    }


def _specialized_institutes(units):
    """Return active specialized institute top-level IDs for this directory.

    Uses the modern ID when the legacy pair has folded (production), or the
    active pre-reorganization top-level ID otherwise (e.g. test server).
    """
    if not units:
        return SPECIALIZED_INSTITUTES
    folded = _active_legacy_map(units)
    result = set()
    for old, new in LEGACY_MAP.items():
        if old in folded:
            result.add(new)
        else:
            if old in units and units[old].get('is_active', True) and units[old].get('parent_id') == ROOT_UNIT:
                result.add(old)
            if new in units and units[new].get('is_active', True) and units[new].get('parent_id') == ROOT_UNIT:
                result.add(new)
    return frozenset(result)


def _is_legacy_unit(unit_id, units):
    """True for the pre-reorganization duplicate units and their descendants.

    Under the current establishment they no longer exist as report points:
    their members belong to the modern same-name institute.
    """
    folded = _active_legacy_map(units)
    cursor, seen = unit_id, set()
    while cursor is not None:
        if cursor in seen:
            return False
        seen.add(cursor)
        if cursor in folded:
            return True
        row = units.get(cursor) if units else None
        if row is None:
            return False
        cursor = row['parent_id']
    return False
STATUSES = ('present', 'duty', 'study', 'leave', 'sick', 'waiting', 'maternity')
# Historical statuses kept in the database for truthful display; they are no longer reportable.
LEGACY_STATUSES = ('unexplained',)


def now_vn():
    return datetime.now(ZoneInfo('Asia/Ho_Chi_Minh'))


def today():
    return now_vn().date()


def _day(value):
    if value is None:
        return today()
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else date.fromisoformat(value)


def _connect():
    return psycopg.connect(os.environ['DATABASE_URL'], row_factory=dict_row)


def _directory(conn):
    rows = conn.execute('SELECT id,code,name,parent_id,is_active,sort_order FROM public.units').fetchall()
    units = {row['id']: row for row in rows}
    folded = _active_legacy_map(units)
    mapping = {}
    for row in rows:
        cursor, seen = row['id'], set()
        while cursor is not None:
            if cursor in seen:
                break
            if cursor in folded:
                # Deactivated legacy duplicate: fold into the modern same-name institute.
                mapping[row['id']] = folded[cursor]
                break
            if cursor not in units or not units[cursor]['is_active']:
                break
            seen.add(cursor)
            if cursor == ROOT_UNIT:
                mapping[row['id']] = ROOT_UNIT
                break
            if units[cursor]['parent_id'] == ROOT_UNIT:
                mapping[row['id']] = cursor
                break
            cursor = units[cursor]['parent_id']
    return units, mapping


def _unit_key(units, mapping, unit_id):
    return (units[mapping[unit_id]]['sort_order'], units[unit_id]['sort_order'], units[unit_id]['name'], unit_id)


def _subtree(root, units, allowed):
    descendants = {root}
    while True:
        expanded = descendants | {i for i in allowed if units[i]['parent_id'] in descendants}
        if expanded == descendants:
            return sorted(descendants & set(allowed), key=lambda i: (units[i]['sort_order'], units[i]['name'], i))
        descendants = expanded


def _scope(actor, units, mapping):
    if not actor['can_view_summary']:
        return []
    if actor['can_view_all']:
        return sorted(mapping, key=lambda i: _unit_key(units, mapping, i))
    if actor['unit_id'] == ROOT_UNIT:
        return [ROOT_UNIT] if ROOT_UNIT in mapping else []
    return sorted((i for i in mapping if mapping[i] == actor['top_unit_id']), key=lambda i: _unit_key(units, mapping, i))


_FUNCTIONAL_TOKENS = frozenset({'admin', 'tbkh', 'tlkh', 'tbth'})


def _norm_name(name):
    return ' '.join(unicodedata.normalize('NFC', name or '').strip().casefold().split())


def _is_functional_account(row):
    if row.get('role') == 'admin':
        return True
    parts = [p for p in re.split(r'[._-]+', (row.get('username') or '').strip().casefold()) if p]
    return any(p in _FUNCTIONAL_TOKENS for p in parts)


def _active_roster_users(conn, units, mapping):
    """Active non-admin users counted in attendance rosters.

    Excludes admin/functional accounts attached directly to a specialized
    institute (or its folded legacy duplicate unit) when the same person already
    has an active account in a sub-unit (room/ban) of that same institute, and
    deduplicates repeated functional direct-institute accounts.
    """
    rows = conn.execute(
        "SELECT id,username,full_name,unit_id,role FROM public.users WHERE is_active AND username<>'admin' ORDER BY full_name,id"
    ).fetchall()
    institutes = _specialized_institutes(units)
    sub_names = {}
    direct_personal_names = {}
    for r in rows:
        uid = r['unit_id']
        top = mapping.get(uid)
        nkey = _norm_name(r['full_name'])
        if top in institutes and nkey:
            if uid != top and not _is_legacy_unit(uid, units):
                sub_names.setdefault(top, set()).add(nkey)
            elif not _is_functional_account(r):
                direct_personal_names.setdefault(top, set()).add(nkey)
    seen_direct_func = set()
    result = []
    for r in rows:
        uid = r['unit_id']
        top = mapping.get(uid)
        if top in institutes and (uid == top or _is_legacy_unit(uid, units)):
            nkey = _norm_name(r['full_name'])
            if _is_functional_account(r) and nkey:
                if (
                    nkey in sub_names.get(top, ())
                    or nkey in direct_personal_names.get(top, ())
                    or (top, nkey) in seen_direct_func
                ):
                    continue
                seen_direct_func.add((top, nkey))
        result.append(r)
    return result


def _direct_counts(conn, units=None, mapping=None):
    if units is not None and mapping is not None:
        return dict(Counter(r['unit_id'] for r in _active_roster_users(conn, units, mapping)))
    return {r['unit_id']: r['count'] for r in conn.execute(
        "SELECT unit_id,count(*) AS count FROM public.users WHERE is_active AND username<>'admin' GROUP BY unit_id").fetchall()}


def _point_units(unit_id, units, mapping):
    """Units whose members are covered by this report point's roster."""
    top = mapping.get(unit_id)
    institutes = _specialized_institutes(units)
    if top == unit_id and unit_id != ROOT_UNIT and unit_id not in institutes:
        # A non-institute top unit (co quan): one report covers the whole subtree.
        return [i for i in mapping if mapping[i] == unit_id]
    if top == unit_id and unit_id in institutes:
        # The modern institute covers its direct members plus the members of the
        # pre-reorganization duplicate units (current establishment).
        return [unit_id] + [i for i in mapping if mapping[i] == unit_id and _is_legacy_unit(i, units)]
    return [unit_id]


def _point_size(unit_id, units, mapping, counts):
    return sum(counts.get(i, 0) for i in _point_units(unit_id, units, mapping))


def _is_report_point(unit_id, units, mapping, counts):
    """A unit files its own daily report.

    - co quan (non-institute top unit): one report for the whole subtree;
    - specialized institute: the modern institute covers its direct members and
      the members of the pre-reorganization duplicate units (current
      establishment); each modern room/ban files separately;
    - legacy duplicate units (and their descendants) never report — their
      people are counted in the modern institute's report;
    - sub-units of a co quan never report (their people are counted in the
      co quan's single report).
    """
    top = mapping.get(unit_id)
    if top is None:
        return counts.get(unit_id, 0) > 0
    institutes = _specialized_institutes(units)
    if top in institutes:
        if _is_legacy_unit(unit_id, units):
            return False
        if top == unit_id:
            return _point_size(unit_id, units, mapping, counts) > 0
        return counts.get(unit_id, 0) > 0
    if top == unit_id:
        if unit_id == ROOT_UNIT:
            return counts.get(unit_id, 0) > 0
        return _point_size(unit_id, units, mapping, counts) > 0
    return False


def _unit_row(unit_id, units, mapping, counts):
    roster = (_point_size(unit_id, units, mapping, counts) if _is_report_point(unit_id, units, mapping, counts)
              else counts.get(unit_id, 0))
    return dict(id=unit_id, name=units[unit_id]['name'], parent_id=units[unit_id]['parent_id'],
                branch_id=mapping[unit_id], requires_report=roster > 0,
                roster_size=roster)


def _actor(conn, user_id):
    user = conn.execute("""
        SELECT u.id,u.username,u.full_name,u.unit_id,u.role,u.sso_sub,u.is_active,
               a.user_id IS NOT NULL AS local_admin, coalesce(a.is_superadmin,false) AS superadmin
        FROM public.users u LEFT JOIN baoqs.admins a ON a.user_id=u.id WHERE u.id=%s
    """, (user_id,)).fetchone()
    if not user or not user['is_active']:
        raise PermissionError('Tài khoản đã bị khóa hoặc không còn tồn tại.')
    units, mapping = _directory(conn)
    unit = user['unit_id']
    admin = user['local_admin'] or (user['username'] == 'admin' and user['role'] == 'admin')
    superadmin = user['superadmin']
    top = mapping.get(unit)
    if top is None:
        if unit is None:
            raise PermissionError('Tài khoản chưa được gán đơn vị trong danh bạ.')
        if unit not in units or not units[unit]['is_active']:
            raise PermissionError('Đơn vị đã ngừng hoạt động.')
        top = unit
    institute_wide = (superadmin or top == BGD_UNIT
                      or (user['role'] == 'unit_leader' and unit == THAM_MUOU_COMMAND_UNIT))
    planner = top == THAM_MUOU_UNIT and user['username'] == os.getenv('PLANNER_LOGIN', '')
    counts = _direct_counts(conn, units, mapping)
    if superadmin:
        report_units = sorted((i for i in mapping if _is_report_point(i, units, mapping, counts)),
                              key=lambda i: (i != unit, _unit_key(units, mapping, i)))
    else:
        # Members of a co quan (and of its sub-units) file the co quan's single report.
        point = unit if _is_report_point(unit, units, mapping, counts) else top
        report_units = [point] if _is_report_point(point, units, mapping, counts) else []
        if planner and point != BGD_UNIT and _is_report_point(BGD_UNIT, units, mapping, counts):
            report_units.append(BGD_UNIT)
    # Preserve direct unit membership; the institute-level top unit sets the read scope.
    return dict(id=user['id'], username=user['username'], full_name=user['full_name'], unit_id=unit,
                unit_name=units.get(unit, {}).get('name'),
                top_unit_id=top, can_view_summary=True,
                can_view_all=institute_wide, can_manage_holidays=admin,
                local_admin=bool(user['local_admin']), superadmin=superadmin,
                report_unit_ids=report_units)


def bind_identity(issuer, subject, username, sso_unit_id):
    """Call only after the authentication layer verifies the issuer's token."""
    if not all(isinstance(v, str) and v and len(v) <= 512 for v in (issuer, subject, username)):
        raise PermissionError('Định danh SSO không hợp lệ.')
    try:
        external_unit = int(sso_unit_id)
    except (TypeError, ValueError):
        raise PermissionError('SSO thiếu đơn vị hợp lệ.') from None
    try:
        with _connect() as conn:
            user = conn.execute('SELECT id,unit_id,sso_sub FROM public.users WHERE username=%s', (username,)).fetchone()
            if not user:
                raise PermissionError('Tài khoản SSO chưa có trong danh bạ.')
            actor = _actor(conn, user['id'])
            if external_unit != user['unit_id']:
                raise PermissionError('Đơn vị SSO không khớp danh bạ hiện tại.')
            if user['sso_sub'] and user['sso_sub'] != subject:
                raise PermissionError('Subject SSO không khớp danh bạ.')
            conn.execute('INSERT INTO baoqs.identities(issuer,subject,user_id) VALUES(%s,%s,%s) ON CONFLICT DO NOTHING', (issuer, subject, user['id']))
            binding = conn.execute('SELECT user_id FROM baoqs.identities WHERE issuer=%s AND subject=%s', (issuer, subject)).fetchone()
            if not binding or binding['user_id'] != user['id']:
                raise PermissionError('Định danh SSO đã liên kết với tài khoản khác.')
            return actor
    except psycopg.errors.UniqueViolation:
        raise PermissionError('Tài khoản đã có liên kết SSO khác.') from None


def load_actor(issuer, subject):
    with _connect() as conn:
        row = conn.execute('''SELECT i.user_id,u.sso_sub FROM baoqs.identities i
            JOIN public.users u ON u.id=i.user_id WHERE i.issuer=%s AND i.subject=%s''', (issuer, subject)).fetchone()
        if not row or (row['sso_sub'] and row['sso_sub'] != subject):
            return None
        try:
            return _actor(conn, row['user_id'])
        except PermissionError:
            return None


def bind_oidc_username(username):
    """Resolve a verified OIDC username to one current local account."""
    if not isinstance(username, str) or not username.strip() or len(username) > 128:
        raise PermissionError('Tên đăng nhập SSO không hợp lệ.')
    with _connect() as conn:
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        users = conn.execute(
            'SELECT id,username FROM public.users WHERE lower(username)=lower(%s) AND is_active=true',
            (username.strip(),),
        ).fetchall()
        if len(users) != 1:
            raise PermissionError('Tài khoản SSO chưa có hoặc trùng trong danh bạ hiện hành.')
        return _actor(conn, users[0]['id'])


def bind_shared_profile(username, unit_id, remote_id=None):
    """Resolve only a profile returned by the configured trusted MailLocal login."""
    with _connect() as conn:
        conn.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ')
        user = conn.execute('SELECT id,username,unit_id FROM public.users WHERE username=%s', (username,)).fetchone()
        if (not user or user['username'] != username or user['unit_id'] != unit_id
                or (remote_id is not None and user['id'] != remote_id)):
            raise PermissionError('Tài khoản hoặc đơn vị đăng nhập không khớp danh bạ hiện tại.')
        return _actor(conn, user['id'])


def load_shared_actor(user_id, username):
    with _connect() as conn:
        try:
            actor = _actor(conn, user_id)
            return actor if actor['username'] == username else None
        except PermissionError:
            return None


def directory(actor):
    with _connect() as conn:
        current = _actor(conn, actor['id'])
        units, mapping = _directory(conn)
        counts = _direct_counts(conn, units, mapping)
        points = [i for i in _scope(current, units, mapping) if _is_report_point(i, units, mapping, counts)]
        return dict(units=[_unit_row(i, units, mapping, counts) for i in points],
                    report_units=[_unit_row(i, units, mapping, counts) for i in current['report_unit_ids'] if i in mapping])


def _report_access(conn, actor, unit_id):
    current = _actor(conn, actor['id'])
    if unit_id not in current['report_unit_ids']:
        raise PermissionError('Chỉ được báo quân số cho đơn vị được phân công.')
    units, mapping = _directory(conn)
    if unit_id not in mapping:
        raise PermissionError('Đơn vị đã ngừng hoạt động.')
    return current, units, mapping


def report_editable(actor, now=None):
    """Return whether the current local time still permits report changes."""
    current = now or now_vn()
    return current.hour < 8 or bool(actor.get('local_admin') or actor.get('superadmin'))


def _roster(conn, unit_id, units, mapping):
    rows = _active_roster_users(conn, units, mapping)
    # A co quan's roster covers its whole subtree; the modern institute covers
    # its direct members plus the legacy duplicate units; every other report
    # point (room/ban) covers its direct members only.
    covered = _point_units(unit_id, units, mapping)
    return [dict(user_id=r['id'], username=r['username'], name=r['full_name']) for r in rows if r['unit_id'] in covered]


def get_report(actor, unit_id, day=None):
    unit_id, day = int(unit_id), _day(day)
    with _connect() as conn:
        _, units, mapping = _report_access(conn, actor, unit_id)
        report = conn.execute('SELECT * FROM baoqs.reports WHERE unit_id=%s AND day=%s', (unit_id, day)).fetchone()
        entries = conn.execute(
            'SELECT user_id,username,name,status,location,absent_from,absent_to '
            'FROM baoqs.entries WHERE unit_id=%s AND day=%s ORDER BY name,user_id',
            (unit_id, day),
        ).fetchall()
        by_user = {r['user_id']: r for r in entries}
        if day == today():
            roster_people = _roster(conn, unit_id, units, mapping)
            carried_map = {}
            if report is None and roster_people:
                prior_rows = conn.execute(
                    '''SELECT DISTINCT ON (user_id) user_id, status, location, absent_from, absent_to
                       FROM baoqs.entries
                       WHERE day < %s AND user_id = ANY(%s)
                       ORDER BY user_id, day DESC''',
                    (day, [r['user_id'] for r in roster_people]),
                ).fetchall()
                for row in prior_rows:
                    if (row['status'] in STATUSES and row['status'] != 'present'
                            and row['absent_from'] is not None and row['absent_to'] is not None
                            and row['absent_from'] <= day <= row['absent_to']):
                        carried_map[row['user_id']] = row
            roster = []
            for r in roster_people:
                uid = r['user_id']
                if report is not None:
                    saved = by_user.get(uid)
                    if saved and saved['status'] != 'present':
                        a_from = saved['absent_from'] or day
                        a_to = saved['absent_to'] or day
                        roster.append(dict(
                            r,
                            status=saved['status'],
                            location=saved.get('location') or '',
                            absent_from=a_from.isoformat(),
                            absent_to=a_to.isoformat(),
                            carried=False,
                        ))
                    else:
                        roster.append(dict(
                            r,
                            status=saved['status'] if saved else 'present',
                            location='',
                            absent_from=day.isoformat(),
                            absent_to=day.isoformat(),
                            carried=False,
                        ))
                else:
                    carried = carried_map.get(uid)
                    if carried is not None:
                        roster.append(dict(
                            r,
                            status=carried['status'],
                            location=carried.get('location') or '',
                            absent_from=carried['absent_from'].isoformat(),
                            absent_to=carried['absent_to'].isoformat(),
                            carried=True,
                        ))
                    else:
                        roster.append(dict(
                            r,
                            status='present',
                            location='',
                            absent_from=day.isoformat(),
                            absent_to=day.isoformat(),
                            carried=False,
                        ))
        else:
            roster = [
                dict(
                    r,
                    location=r.get('location') or '',
                    absent_from=r['absent_from'].isoformat() if r.get('absent_from') else day.isoformat(),
                    absent_to=r['absent_to'].isoformat() if r.get('absent_to') else day.isoformat(),
                    carried=False,
                )
                for r in entries
            ]
        history = conn.execute('''SELECT r.*,count(e.user_id)::integer AS total,
            count(e.user_id) FILTER(WHERE e.status='present')::integer AS present,
            count(e.user_id) FILTER(WHERE e.status<>'present')::integer AS absent,
            count(e.user_id) FILTER(WHERE e.status='waiting')::integer AS waiting,
            count(e.user_id) FILTER(WHERE e.status='maternity')::integer AS maternity,
            count(e.user_id) FILTER(WHERE e.status='leave')::integer AS leave,
            count(e.user_id) FILTER(WHERE e.status='sick')::integer AS sick,
            count(e.user_id) FILTER(WHERE e.status='duty')::integer AS duty,
            count(e.user_id) FILTER(WHERE e.status='study')::integer AS study,
            count(e.user_id) FILTER(WHERE e.status='unexplained')::integer AS unexplained
            FROM baoqs.reports r LEFT JOIN baoqs.entries e USING(unit_id,day)
            WHERE r.unit_id=%s GROUP BY r.unit_id,r.day ORDER BY r.day DESC LIMIT 31''', (unit_id,)).fetchall()
        carried_count = sum(1 for item in roster if item.get('carried'))
        return dict(unit_id=unit_id, unit_name=units[unit_id]['name'], day=day, roster=roster, report=report, history=history, carried_count=carried_count)


def _normalize_absence_entry(entry, day):
    """Validate and normalize location and date range for one report entry."""
    if entry['status'] == 'present':
        return '', None, None
    loc = str(entry.get('location') or '').strip()
    if len(loc) > 255:
        raise ValueError('Địa điểm không được vượt quá 255 ký tự.')
    raw_from = entry.get('absent_from')
    raw_to = entry.get('absent_to')
    try:
        a_from = _day(raw_from) if raw_from not in (None, '') else day
        a_to = _day(raw_to) if raw_to not in (None, '') else day
    except (TypeError, ValueError) as exc:
        raise ValueError('Khoảng thời gian vắng không hợp lệ.') from exc
    if a_to < a_from:
        raise ValueError('Ngày kết thúc không được nhỏ hơn ngày bắt đầu.')
    if not (a_from <= day <= a_to):
        raise ValueError('Thời gian vắng phải bao gồm ngày báo cáo.')
    return loc, a_from, a_to


def save_report(actor, unit_id, entries, day=None, expected_revision=None):
    unit_id, day = int(unit_id), _day(day)
    if day != today():
        raise ValueError('Chỉ được cập nhật báo cáo trong ngày.')
    if not isinstance(entries, list) or any(not isinstance(e, dict) or type(e.get('user_id')) is not int or e.get('status') not in STATUSES for e in entries):
        raise ValueError('Danh sách cán bộ hoặc trạng thái không hợp lệ.')
    normalized = {}
    for entry in entries:
        normalized[entry['user_id']] = (entry['status'], *_normalize_absence_entry(entry, day))
    try:
        with _connect() as conn:
            conn.execute('SET TRANSACTION ISOLATION LEVEL SERIALIZABLE')
            conn.execute('SELECT pg_advisory_xact_lock(%s)', (day.toordinal(),))
            current, units, mapping = _report_access(conn, actor, unit_id)
            locked_today = today()
            if day != locked_today:
                raise ValueError('Chỉ được cập nhật báo cáo trong ngày.')
            if not report_editable(current, now_vn()):
                raise PermissionError('Đã quá 08:00. Báo cáo chỉ còn quyền xem, liên hệ quản trị viên nếu cần điều chỉnh.')
            roster = _roster(conn, unit_id, units, mapping)
            if len(entries) != len(roster) or {e['user_id'] for e in entries} != {r['user_id'] for r in roster}:
                raise ValueError('Danh sách cán bộ đã thay đổi. Vui lòng tải lại báo cáo.')
            prior = conn.execute('SELECT revision FROM baoqs.reports WHERE unit_id=%s AND day=%s FOR UPDATE', (unit_id, day)).fetchone()
            revision = prior['revision'] if prior else 0
            if expected_revision is not None and expected_revision != revision:
                raise ValueError('Báo cáo đã được cập nhật bởi người khác. Vui lòng tải lại.')
            conn.execute('''INSERT INTO baoqs.reports(unit_id,day,unit_name,reporter_id,reporter_name)
                VALUES(%s,%s,%s,%s,%s) ON CONFLICT(unit_id,day) DO UPDATE SET unit_name=EXCLUDED.unit_name,
                reporter_id=EXCLUDED.reporter_id,reporter_name=EXCLUDED.reporter_name,
                revision=baoqs.reports.revision+1,updated_at=now()''', (unit_id, day, units[unit_id]['name'], current['id'], current['full_name']))
            conn.execute('DELETE FROM baoqs.entries WHERE unit_id=%s AND day=%s', (unit_id, day))
            people = {r['user_id']: r for r in roster}
            with conn.cursor() as cursor:
                cursor.executemany(
                    'INSERT INTO baoqs.entries(unit_id,day,user_id,name,username,status,location,absent_from,absent_to) '
                    'VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                    [(unit_id, day, e['user_id'], people[e['user_id']]['name'], people[e['user_id']]['username'],
                      *normalized[e['user_id']]) for e in entries],
                )
    except psycopg.errors.UniqueViolation:
        raise ValueError('Cán bộ đã có báo cáo tại đơn vị khác trong ngày. Đơn vị cũ cần cập nhật báo cáo.') from None
    except psycopg.errors.SerializationFailure:
        raise ValueError('Danh bạ hoặc báo cáo vừa thay đổi. Vui lòng tải lại và lưu báo cáo.') from None
    return get_report(actor, unit_id, day)


def _summary_bounds(day, period, month=None, start=None, end=None):
    day = _day(day)
    if period == 'day':
        return day, day + timedelta(days=1)
    if period == 'week':
        first = day - timedelta(days=day.weekday())
        return first, first + timedelta(days=7)
    if period == 'month':
        if month:
            if not isinstance(month, str) or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', month):
                raise ValueError('Tháng không hợp lệ.')
            try:
                year, number = (int(part) for part in month.split('-'))
                first = date(year, number, 1)
            except (TypeError, ValueError):
                raise ValueError('Tháng không hợp lệ.') from None
        else:
            first = day.replace(day=1)
        if first.year == 9999 and first.month == 12:
            raise ValueError('Tháng không hợp lệ.')
        return first, first + timedelta(days=monthrange(first.year, first.month)[1])
    if period == 'range':
        if start is None or end is None:
            raise ValueError('Khoảng ngày cần có ngày bắt đầu và kết thúc.')
        if any(not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value) for value in (start, end)):
            raise ValueError('Khoảng ngày không hợp lệ.')
        try:
            first, last = _day(start), _day(end)
        except (TypeError, ValueError):
            raise ValueError('Khoảng ngày không hợp lệ.') from None
        if last < first or last == date.max:
            raise ValueError('Khoảng ngày không hợp lệ.')
        return first, last + timedelta(days=1)
    raise ValueError('Khoảng thời gian không hợp lệ.')


def summary(actor, day=None, period='day', unit_id=None, user_id=None, month=None, start=None, end=None, page=1):
    day = _day(day)
    start_date, end_date = _summary_bounds(day, period, month, start, end)
    unit_id = int(unit_id) if unit_id not in (None, '') else None
    user_id = int(user_id) if user_id not in (None, '') else None
    with _connect() as conn:
        current = _actor(conn, actor['id'])
        if not current['can_view_summary']:
            raise PermissionError('Không có quyền xem tổng hợp toàn Viện.')
        units, mapping = _directory(conn)
        folded = _active_legacy_map(units)
        allowed = _scope(current, units, mapping)
        if unit_id is not None and unit_id not in allowed:
            raise PermissionError('Đơn vị nằm ngoài phạm vi được xem.')
        if unit_id is None:
            selected = allowed
        elif unit_id in folded:
            # The pre-reorganization duplicate unit no longer exists in the current
            # establishment; its people belong to the modern same-name institute.
            selected = [u for u in allowed if mapping[u] == folded[unit_id]]
        elif mapping[unit_id] == unit_id:
            # An institute-level unit pulls in its whole family (including legacy duplicates).
            selected = [u for u in allowed if mapping[u] == unit_id]
        else:
            selected = _subtree(unit_id, units, allowed)
        return _read_summary(conn, units, mapping, selected, day, period, start_date, end_date, user_id, page)


def daily_overview(actor):
    day = today()
    with _connect() as conn:
        current = _actor(conn, actor['id'])
        if not current['can_view_summary']:
            raise PermissionError('Không có quyền xem quân số trong ngày.')
        units, mapping = _directory(conn)
        selected = _scope(current, units, mapping)
        return _read_summary(conn, units, mapping, selected, day, 'day', day, day + timedelta(days=1), None)


def _carried_for_page(conn, units, mapping, points, reported, page_start, page_end, as_of):
    """Build carried absence rows and unit rollups for unreported days within active ranges."""
    last_day = min(page_end - timedelta(days=1), as_of)
    if not points or last_day < page_start:
        return [], []
    point_members = {p: [] for p in points}
    covered_to_point = {}
    for p in points:
        for cu in _point_units(p, units, mapping):
            covered_to_point[cu] = p
    users = _active_roster_users(conn, units, mapping)
    all_user_ids = []
    for u in users:
        pt = covered_to_point.get(u['unit_id'])
        if pt is not None:
            point_members[pt].append(u)
            all_user_ids.append(u['id'])
    if not all_user_ids:
        return [], []
    rows = conn.execute(
        '''SELECT user_id, day, status, location, absent_from, absent_to FROM (
               SELECT DISTINCT ON (user_id) user_id, day, status, location, absent_from, absent_to
               FROM baoqs.entries
               WHERE day < %s AND user_id = ANY(%s)
               ORDER BY user_id, day DESC
           ) AS before_page
           UNION ALL
           SELECT user_id, day, status, location, absent_from, absent_to
           FROM baoqs.entries
           WHERE day >= %s AND day < %s AND user_id = ANY(%s)
           ORDER BY user_id, day ASC''',
        (page_start, all_user_ids, page_start, page_end, all_user_ids),
    ).fetchall()
    by_user = {}
    explicit = set()
    for row in rows:
        by_user.setdefault(row['user_id'], []).append(row)
        if page_start <= row['day'] < page_end:
            explicit.add((row['user_id'], row['day']))

    carried_reports = []
    carried_absences = []
    day_cursor = page_start
    while day_cursor <= last_day:
        for pt in points:
            if (pt, day_cursor) in reported:
                continue
            counts = Counter()
            for member in point_members[pt]:
                uid = member['id']
                if (uid, day_cursor) in explicit:
                    continue
                prev = None
                for candidate in by_user.get(uid, ()):
                    if candidate['day'] < day_cursor:
                        prev = candidate
                    else:
                        break
                if (prev and prev['status'] in STATUSES and prev['status'] != 'present'
                        and prev['absent_from'] is not None and prev['absent_to'] is not None
                        and prev['absent_from'] <= day_cursor <= prev['absent_to']):
                    counts[prev['status']] += 1
                    carried_absences.append(dict(
                        unit_id=pt,
                        unit_name=units[pt]['name'],
                        branch_id=mapping.get(pt),
                        day=day_cursor,
                        user_id=uid,
                        name=member['full_name'],
                        username=member['username'],
                        status=prev['status'],
                        location=prev.get('location') or '',
                        absent_from=prev['absent_from'],
                        absent_to=prev['absent_to'],
                        carried=True,
                    ))
            if counts:
                summary_row = dict(
                    unit_id=pt,
                    day=day_cursor,
                    unit_name=units[pt]['name'],
                    branch_id=mapping.get(pt),
                    carried=True,
                    total=0,
                    present=0,
                    absent=sum(counts.values()),
                )
                for status in STATUSES:
                    if status != 'present':
                        summary_row[status] = counts[status]
                carried_reports.append(summary_row)
        day_cursor += timedelta(days=1)
    return carried_reports, carried_absences


def _read_summary(conn, units, mapping, selected, day, period, start, end, user_id, page=1):
    all_reports = conn.execute('SELECT * FROM baoqs.reports WHERE day>=%s AND day<%s AND unit_id=ANY(%s) ORDER BY day,unit_id', (start, end, selected)).fetchall()
    if not 1 <= page <= ((end - start).days + 30) // 31:
        raise ValueError('Trang báo cáo không hợp lệ.')
    page_start = start + timedelta(days=(page - 1) * 31)
    page_end = page_start + timedelta(days=min(31, (end - page_start).days))
    reports = [row for row in all_reports if page_start <= row['day'] < page_end]
    entries = conn.execute('''SELECT e.*,r.unit_name FROM baoqs.entries e JOIN baoqs.reports r USING(unit_id,day)
        WHERE e.day>=%s AND e.day<%s AND e.unit_id=ANY(%s) ORDER BY e.day,e.unit_id,e.name,e.user_id''', (start, end, selected)).fetchall()
    by_report = {}
    for entry in entries:
        by_report.setdefault((entry['unit_id'], entry['day']), Counter())[entry['status']] += 1
    for report in reports:
        counts = by_report.get((report['unit_id'], report['day']), Counter())
        report.update({status: counts[status] for status in STATUSES})
        report.update(total=sum(counts.values()), absent=sum(counts.values()) - counts['present'])
    all_reported = {(r['unit_id'], r['day']) for r in all_reports}
    reported = {(r['unit_id'], r['day']) for r in reports}
    direct_counts = _direct_counts(conn, units, mapping)
    points = [i for i in selected if _is_report_point(i, units, mapping, direct_counts)]
    as_of = today()
    unreported = [dict(unit_id=i, unit_name=units[i]['name'], day=page_start+timedelta(days=n))
                  for n in range((page_end-page_start).days) for i in points
                  if (page_start+timedelta(days=n)) <= as_of and (i, page_start+timedelta(days=n)) not in reported]
    absences = [e for e in entries if e['status'] != 'present' and (user_id is None or e['user_id'] == user_id)]
    for row in reports + absences + unreported:
        row['branch_id'] = mapping.get(row['unit_id'])
    all_carried_reports, carried_absences = _carried_for_page(conn, units, mapping, points, all_reported, start, end, as_of)
    carried_reports = [row for row in all_carried_reports if page_start <= row['day'] < page_end]
    if user_id is not None:
        carried_absences = [row for row in carried_absences if row['user_id'] == user_id]
    absences.extend(carried_absences)
    absences.sort(key=lambda row: (row['day'], row['unit_id'], row['name'], row['user_id']))
    elapsed_days = max(0, (min(end - timedelta(days=1), as_of) - start).days + 1)
    required_units = set(points)
    expected_count = elapsed_days * len(required_units) + sum(
        row['unit_id'] not in required_units and row['day'] <= as_of for row in all_reports
    )
    tops = sorted({mapping[u] for u in selected}, key=lambda t: (units[t]['sort_order'], units[t]['name'], t))
    return dict(day=day, period=period, start=start, end=end-timedelta(days=1), page=page,
                detail_start=page_start, detail_end=page_end-timedelta(days=1),
                has_previous=page > 1, has_next=page_end < end,
                reported_count=len(all_reports), expected_count=expected_count,
                units=[_unit_row(i, units, mapping, direct_counts) for i in points],
                groups=[dict(id=t, name=units[t]['name'], unit_ids=[u for u in points if mapping[u] == t])
                        for t in tops],
                reports=reports, carried_reports=carried_reports, absences=absences, unreported=unreported)
