# Form quân số trong ngày kiểu cũ (viện/ban) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task (project has NO git repo — see Global Constraints). Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Render the "quân số trong ngày" form for institute/department-scoped accounts as a flat per-room table with a "Người báo" column, a named total row, and a "Quản số vắng chi tiết" grid — matching the reference "Quản số trong ngày" form.

**Architecture:** Additive data + template branching. `store._unit_row` exposes each unit's roster size; `summary_context` carries it into every day row; `summary.html`/`today.html` render the new flat form when the actor is NOT whole-institute (and the period is day), otherwise the existing layout stays byte-for-behavior unchanged. No schema, permission, or report-flow changes.

**Tech Stack:** FastAPI + Jinja2 + pytest/TestClient (offline UI tests via `FixtureStore`; DB tests against isolated PostgreSQL on 192.168.0.224), Docker offline image build.

**Spec:** `D:\BaoQS\.sdlc\design-20261201-form-quan-so-vien-ban.md`

## Global Constraints

- No git in `D:\BaoQS`: no commits/worktrees. Checkpoints = SHA256 of changed files recorded in the ledger; rollback via image tags (`.sdlc/release.md`).
- Every test run happens on 192.168.0.224 in a throwaway container (offline). Sync local `D:\BaoQS\staging` → `/tmp/baoqs-test/staging` (zip + scp — same pattern as `C:\Users\Pc-One\AppData\Local\Temp\opencode\run_red.py`), then run the suite with `C:\Users\Pc-One\AppData\Local\Temp\opencode\run_full_suite.py` (docker run on `maillocal_maillocal_net`, `PYTHONPATH=/t/pydeps`, `BAOQS_TEST_DATABASE_URL` from maillocal_db env; ~11s).
- PowerShell mangles inline bash/Python: always write helper `.py` files to `C:\Users\Pc-One\AppData\Local\Temp\opencode\` and run them. Never print DB passwords or SSO secrets.
- Keep the current UI palette (`--ws-*` tokens; reuse existing `total-row`, `workspace-table`, `unit-cell` classes). Match the reference structurally only. No "Chấp nhận" button anywhere.
- Whole-institute accounts (`can_view_all`) and week/month/range periods keep the CURRENT layout — every existing test on those paths must stay green.
- Column set (reference): Phòng | Tổng | Có mặt | Vắng | Phép | Ốm | Công tác | Đi học | Không lý do | Người báo; 2-row header with group labels "Quản số" (over Tổng/Có mặt/Vắng) and "Lý do vắng mặt" (over the 5 reason columns); section title "Quản số vắng chi tiết"; grid columns Phòng | Phép | Ốm | Công tác | Đi học | Không lý do.
- Room rows keep the app's `<small>Mã đơn vị {{ row.unit_id }}</small>` convention (existing tests assert it).
- Vietnamese UI copy; status keys: present/leave/sick/duty/study/unexplained.

## Review Focus

1. Non-whole-institute member filters one room (`/summary?unit_id=430`): table shows only that room's row; the total row is labeled with the room name (`selected_unit_name`), not the institute.
2. Reported room: "Tổng" column = the report's total; "Người báo" cell = `reporter_name`, auto-escaped (a name containing `<script>` renders escaped — Jinja autoescape, already project-wide).
3. Unreported room: "Tổng" = roster size, count columns "—", "Người báo" = "Chưa báo"; the total row sums only reported rooms (`day.totals` is report-based already).
4. One room, several absent people under different reasons on the same day: each name lands in its own reason column; multiple names in one cell joined with `"; "`.
5. Whole-institute viewer (default fixture actor) on `/summary` (day) and `/today`: NONE of the new markers ("Người báo", "Quản số vắng chi tiết", header "Lý do vắng mặt") appear; all existing sections (rollup, "Cán bộ vắng hôm nay", "Chi tiết vắng mặt") remain.

---

### Task 1: Roster size + selected-unit name in the summary context

**Files:**
- Modify: `D:\BaoQS\staging\store.py` — `_unit_row` (line 98)
- Modify: `D:\BaoQS\staging\app.py` — `summary_context` row build (line 63), `/summary` route context (line 362-367)
- Modify: `D:\BaoQS\staging\tests\test_ui.py` — `FixtureStore`
- Test: `D:\BaoQS\staging\test_store.py` — assertion inside existing `test_daily_overview_is_today_institute_read_only`

**Interfaces:**
- Produces: `data["units"][i]["roster_size"]` (int — active direct members, same source as `requires_report`); `result["days"][d]["rows"][r]["roster_size"]` (int, default 0); `/summary` context key `selected_unit_name` (str; `""` when the unit filter is empty); `FixtureStore.report_rows` (list of report dicts, default `[]`).

- [ ] **Step 1: Write the failing test + fixture support in `tests/test_ui.py`**

In `FixtureStore.fixture_units()`, add `roster_size` to every unit dict: 67→2, 368→1, 259→0, 430→3, 431→2, 432→4, 23→1.

In `FixtureStore.__init__`, add `self.report_rows = []`. In `FixtureStore.summary()`: replace `reports=[]` with `reports=list(self.report_rows)`, and clamp absences to the selected range (before the return):
```python
absences = [row for row in absences if start <= row["day"] <= end]
```
(New test — the two existing absences rows are `day=start` and `start+1`; for period=day only the first survives, matching the real store's range filter):
```python
def test_summary_context_exposes_roster_size(ui):
    client, store, settings = ui
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True)
    data = store.summary(store.actor, local_today(), "day")
    result = summary_context(data)
    rows = {row["unit_id"]: row for row in result["days"][0]["rows"]}
    assert rows[430]["roster_size"] == 3 and rows[431]["roster_size"] == 2
```

- [ ] **Step 2: Run the suite — expect RED**

Sync staging, run `run_full_suite.py`. Expected: `test_summary_context_exposes_roster_size` FAILS (`KeyError: 'roster_size'`); all pre-existing tests pass (the absences clamp must not change any existing expectation — `test_summary_week_filter_and_counts` still sees both absence days in a week).

- [ ] **Step 3: Implement**

- `store.py` `_unit_row`: add `roster_size=counts.get(unit_id, 0)` to the returned dict.
- `app.py` `summary_context`: in the `rows.append(dict(report or {}, ...))` call, add `roster_size=unit.get("roster_size", 0)`.
- `app.py` `/summary` route: in the `context.update({...})` block add
  `"selected_unit_name": next((u["name"] for u in data["units"] if str(u["id"]) == str(unit_id)), "")`.

- [ ] **Step 4: Pin the real store in `test_store.py`**

In existing `test_daily_overview_is_today_institute_read_only`, after `overview = store.daily_overview(normal)`, add:
```python
    by_unit = {u["id"]: u for u in overview["units"]}
    assert by_unit[999]["roster_size"] == 2 and by_unit[444]["roster_size"] == 1
```
(999 holds synthetic users 1,2; 444 holds user 13 — see the fixture at the top of `test_store.py`.)

- [ ] **Step 5: Run the suite — expect GREEN** (95 passed)

---

### Task 2: New day form in `summary.html` (+ CSS)

**Files:**
- Modify: `D:\BaoQS\staging\templates\summary.html` — day section (lines 44-90) and "Chi tiết vắng mặt" section (lines 125-139)
- Modify: `D:\BaoQS\staging\static\summary.css`
- Test: `D:\BaoQS\staging\tests\test_ui.py`

**Interfaces:**
- Consumes: Task 1 (`row.roster_size`, context `selected_unit_name`, `FixtureStore.report_rows`).
- Produces: the pinned day-form markup (Task 3 reuses the identical table + grid in `today.html`).

Render the new form **iff `period == 'day' and not actor.can_view_all`**; otherwise keep the current markup untouched. Inside the day's `.day-content`, the new form replaces `.summary-group-rollup` + `.summary-unit-groups`:

```jinja
<table class="workspace-table institute-day-table">
  <caption>Quân số trong ngày {{ day.label }} — {{ selected_unit_name if selected_unit_name else day.groups[0].name }}</caption>
  <thead>
    <tr><th scope="col" rowspan="2">Phòng</th>
        <th scope="colgroup" colspan="3">Quản số</th>
        <th scope="colgroup" colspan="5">Lý do vắng mặt</th>
        <th scope="col" rowspan="2">Người báo</th></tr>
    <tr>{% for label in ['Tổng','Có mặt','Vắng','Phép','Ốm','Công tác','Đi học','Không lý do'] %}<th scope="col" class="number">{{ label }}</th>{% endfor %}</tr>
  </thead>
  <tbody>
    {% for row in day.rows %}
    <tr><td class="unit-cell">{{ row.unit_name }}<small>Mã đơn vị {{ row.unit_id }}</small></td>
        <td class="number">{{ row.total if row.reported else row.roster_size }}</td>
        {% for key in ['present','absent','leave','sick','duty','study','unexplained'] %}
        <td class="number">{{ row[key] if row.reported else '—' }}</td>{% endfor %}
        <td>{% if row.reported %}{{ row.reporter_name }}{% else %}Chưa báo{% endif %}</td></tr>
    {% endfor %}
    <tr class="total-row"><th scope="row">{{ selected_unit_name if selected_unit_name else day.groups[0].name }}</th>
        {% for key in ['total','present','absent','leave','sick','duty','study','unexplained'] %}<td class="number">{{ day.totals[key] }}</td>{% endfor %}
        <td></td></tr>
  </tbody>
</table>
{% if absences %}
<details class="workspace-surface summary-statistics" open>
  <summary><span class="disclosure-title">Quản số vắng chi tiết</span></summary>
  <div class="table-scroll">
    <table class="workspace-table absence-grid">
      <thead><tr><th scope="col">Phòng</th>
        {% for label in ['Phép','Ốm','Công tác','Đi học','Không lý do'] %}<th scope="col">{{ label }}</th>{% endfor %}</tr></thead>
      <tbody>
        {% for row in day.rows %}
        {% set unit_absences = absences|selectattr('unit_id','equalto',row.unit_id)|list %}
        {% if unit_absences %}
        <tr><td class="unit-cell">{{ row.unit_name }}<small>Mã đơn vị {{ row.unit_id }}</small></td>
          {% for key in ['leave','sick','duty','study','unexplained'] %}
          <td class="absence-names">{{ unit_absences|selectattr('status','equalto',key)|map(attribute='name')|join('; ') }}</td>{% endfor %}</tr>
        {% endif %}
        {% endfor %}
      </tbody>
    </table>
  </div>
</details>
{% endif %}
```

Also wrap the existing "Chi tiết vắng mặt" `<details>` (lines 125-139) in `{% if not (period=='day' and not actor.can_view_all) %} ... {% endif %}` so it disappears in the new-form case only. Keep everything else (heading, filter bar, metrics, pagination, "Ốm, nghỉ theo đơn vị", "Thống kê từng cán bộ") exactly as-is.

CSS (append to `summary.css`): make the 2-row thead sticky as a unit (pin the second row under the first), center the `colgroup` header cells, `.absence-names { white-space: normal; line-height: 1.6; }`. Reuse existing `.total-row` styling for the green total row — do NOT introduce new colors.

- [ ] **Step 1: Write the failing tests in `tests/test_ui.py`**

```python
def test_summary_day_form_for_institute_member(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[259])
    response = client.get("/summary")  # period=day is the default
    assert response.status_code == 200
    for marker in ("Quản số", "Lý do vắng mặt", "Người báo", "Quản số vắng chi tiết", "Chưa báo", "Cán bộ mẫu"):
        assert marker in response.text
    assert "Tổng hợp đầu mối ngày" not in response.text
    assert "Mã đơn vị 430" in response.text


def test_summary_day_form_whole_institute_unchanged(ui):
    client, store, settings = ui
    sign_in(client, settings)
    response = client.get("/summary")  # default fixture actor has can_view_all=True
    assert response.status_code == 200
    assert "Tổng hợp đầu mối ngày" in response.text
    assert "Lý do vắng mặt" not in response.text
    assert "Quản số vắng chi tiết" not in response.text
    assert ">Người báo<" not in response.text


def test_summary_day_form_reporter_and_unreported(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=259, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[259])
    store.report_rows = [dict(unit_id=432, day=local_today(), unit_name="Phòng B trực thuộc Viện CNTT",
                              reporter_name="Trần Văn Báo", total=4, present=3, absent=1,
                              leave=0, sick=1, duty=0, study=0, unexplained=0)]
    response = client.get("/summary")
    assert "Trần Văn Báo" in response.text
    assert "Chưa báo" in response.text  # rooms 430/431 did not report
```

- [ ] **Step 2: Run the suite — expect RED** (the 3 new tests fail: new markers absent; the whole-institute test passes already)

- [ ] **Step 3: Implement template + CSS** per the pinned markup above.

- [ ] **Step 4: Run the suite — expect GREEN**, including the pre-existing `test_parent_and_nested_rooms_have_exact_subtree_scope` (asserts "Mã đơn vị 430/431", filter behavior — the new form must keep those) and `test_summary_week_filter_and_counts` (week layout untouched).

---

### Task 3: New day form in `today.html`

**Files:**
- Modify: `D:\BaoQS\staging\templates\today.html`
- Test: `D:\BaoQS\staging\tests\test_ui.py`

**Interfaces:**
- Consumes: Task 2's pinned table + grid markup.
- Condition: `not actor.can_view_all` (the page is always today; no period/`selected_unit_name` in context — total-row label is always `day.groups[0].name`).
- The new form replaces the current "Tình hình quân số từng đơn vị" table AND the "Cán bộ vắng hôm nay" section in the new-form case only; the metrics strip and the `Quân số trong ngày` heading stay.

- [ ] **Step 1: Write the failing test**

```python
def test_today_form_for_institute_member(ui):
    client, store, settings = ui
    sign_in(client, settings)
    store.actor.update(unit_id=430, branch_id=259, can_view_all=False, can_view_summary=True, report_unit_ids=[430])
    response = client.get("/today")
    assert response.status_code == 200
    for marker in ("Quân số trong ngày", "Quản số", "Lý do vắng mặt", "Người báo",
                   "Quản số vắng chi tiết", "Chưa báo", "Cán bộ mẫu"):
        assert marker in response.text
    assert "Cán bộ vắng hôm nay" not in response.text
```

- [ ] **Step 2: Run the suite — expect RED** (new test fails)

- [ ] **Step 3: Implement** — same table + grid as Task 2, wrapped per the condition above.

- [ ] **Step 4: Run the suite — expect GREEN**, including pre-existing `test_today_overview_is_authenticated_fixed_date_and_read_only` (whole-institute actor: "Cán bộ vắng hôm nay" must remain) and `test_today_branch_visibility_does_not_widen_summary_or_write`.

---

### Task 4: Verify on .224, rebuild, deploy, record

**Files:**
- Build context: `192.168.0.224:/home/cds/baoqs/buildctx/` (sync the 5 changed app files: `store.py`, `app.py`, `templates/summary.html`, `templates/today.html`, `static/summary.css` — back up each as `*.bak-20261201-form` first)
- Deploy: `192.168.0.224:/home/cds/baoqs/deploy/.env` (`BAOQS_IMAGE`)
- Docs: `D:\BaoQS\.sdlc\ledger-20261201-phan-quyen-vien.md`, `verification.md`, `release.md`

- [ ] **Step 1: Full suite on .224** — sync staging, `run_full_suite.py`; expect 99 passed, 0 failed.
- [ ] **Step 2: Rebuild + deploy** — backup buildctx files, copy the 5 changed files, `docker build -t baoqs-web:form-20261201-<HHMM> -f Dockerfile.baoqs .`, set `BAOQS_IMAGE` in deploy `.env` (backup the `.env` first as `.env.bak-20261201-form-<HHMM>`), `docker compose up -d`, wait for `healthy`.
- [ ] **Step 3: Verify** — `/healthz` (in-container :8100 + public HTTPS) `{"status":"ok","sso_ready":true}`; `/auth/login` 307 with the registered redirect_uri; `sha256sum` of the 5 files inside the new image == local hashes. No permission logic changed (only an additive `_unit_row` field) — no actor re-probe needed.
- [ ] **Step 4: Record** — ledger: execution log + SHA256 of the 5 files; `verification.md`: suite result + "chờ kiểm tra trình duyệt"; `release.md`: new image tag, backups, rollback = `baoqs-web:perm-20261201-1533` + `.env` backup.
- [ ] **Step 5: Hand off browser check** — ask the operator: `vcnttdt.quyendt` (must see the new flat form for Viện CNTT-ĐT: rows per phòng, "Người báo" column, named total row, "Quản số vắng chi tiết"), `admin` (whole-institute layout unchanged), optionally `lamlh` (whole-institute unchanged).
