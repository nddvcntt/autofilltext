# SDD ledger — plan: D:\BaoQS\.sdlc\plan-20261201-form-quan-so-vien-ban.md

Note: project has NO git (established convention): a "commit" = timestamped backups +
SHA256 of changed files recorded here; rollback via image tags (.sdlc/release.md).
BASE = N/A; the review range is the file diff against the baseline hashes below.

Baseline (before Task 1) — SHA256 of the 5 files the plan touches:
(store.py, app.py, templates/summary.html, templates/today.html, static/summary.css,
tests/test_ui.py, test_store.py) — recorded at Task 1 start.

Pre-flight:
- Task 1 -> Task 2: Task 1 produces day-row `roster_size`, context key `selected_unit_name`,
  and `FixtureStore.report_rows`; Task 2's pinned markup/tests consume exactly those. Consistent.
- Task 2 -> Task 3: Task 3 reuses Task 2's pinned table+grid; today.html context has no
  `period`/`selected_unit_name`, so per plan the total-row label is always `day.groups[0].name`. Consistent.
- Task 1: ruling — the plan's pin `by_unit[444]` taken from `overview` (normal actor) is not
  executable: line 261 asserts overview['units'] == INSTITUTE_380, and 444 belongs to the 382
  chain (INSTITUTE_382). Decision: pin via `leader`'s daily_overview (scope == ALL_UNITS,
  already asserted at line 284):
  `all_units[999]['roster_size'] == 2 and all_units[444]['roster_size'] == 1`.
  Cost if wrong: pinning against the wrong actor's scope — but both units are inside the
  leader's scope and counts come from _direct_counts (whole DB), so the assertion is sound.
- Task 1: the test_store.py pin was moved into step 1 (with the other tests) so the RED run
  covers the real DB store too. No other change to the plan.

Task 1: RED verified — 2 failed (KeyError 'roster_size' in test_store.py::test_daily_overview_is_today_institute_read_only
and tests/test_ui.py::test_summary_context_exposes_roster_size), 93 passed.
Task 1: complete (tests: pytest /t/staging on .224 -> 95 passed, 0 failed).
  Files changed: store.py (d0220b5a...), app.py (375e2a63...), tests/test_ui.py (88abee27...), test_store.py (851b3b34...).

Task 2: RED verified — 2 failed (test_summary_day_form_for_institute_member, test_summary_day_form_reporter_and_unreported;
the whole-institute test already passed, per plan), 96 passed.
Task 2: complete (tests: pytest /t/staging on .224 -> 98 passed, 0 failed).
  Files changed: templates/summary.html + static/summary.css (hashes in Task 4 record); pre-existing
  test_parent_and_nested_rooms_have_exact_subtree_scope and test_summary_week_filter_and_counts stay green.

Task 3: RED verified — 1 failed (test_today_form_for_institute_member), 98 passed.
Task 3: complete (tests: pytest /t/staging on .224 -> 99 passed, 0 failed — the plan's expected final count).
  Files changed: templates/today.html.

Task 4: deployed as baoqs-web:form-20261201-1701 (healthy in 6s; healthz in-container :8100 and public
HTTPS both {"status":"ok","sso_ready":true}; /auth/login 307 with the registered redirect_uri).
SHA256 of the 5 files INSIDE the image == local:
  store.py              d0220b5a3dc53ac93c0a2bf7dcf561c8737e7138df9ae4145609d086b79717e4
  app.py                375e2a6318fe41c83febb735a0db454d3069e6f5e348067ed4a301f59a99c2cc
  templates/summary.html 22cf3e18d665168e29b5ae56076bc4f6a09933883324f9841cde7d182f2043bd
  templates/today.html   65bb513436392b3ed2f55c6f7d16f163caedcbdfde3fa9703997e6283d52b3a0
  static/summary.css     96bd73858168cb816900b8a290c00778b42171c4040c533d9b5de7c9b7a054d2
Test files (local, run on .224): tests/test_ui.py a50139f6eec101ac481f7fd9a5224dfb854ad35385c6fbcec13367b06dd90e0d,
test_store.py 851b3b344038fa9c989299a523d6206acb3e458615006121c7789467c9c22a03.
Backups: ~/baoqs/buildctx/{store.py,app.py,templates/summary.html,templates/today.html,static/summary.css}.bak-20261201-form;
~/baoqs/deploy/.env.bak-20261201-form-1701 (old value BAOQS_IMAGE=baoqs-web:perm-20261201-1533).
Task 4: complete (full suite on .224 -> 99 passed, 0 failed; deploy verified; docs updated).

Final review (fresh-context reviewer, model sglang/Qwen3.8-27B, diff package form-diff.txt + plan + spec + ledger):
- Review Focus 1-5: all PASS (evidence in review; items 1/2/4 are code-inspection passes — no test pins
  the filtered total-row label, the reporter-name escaping cell, or multi-name cells).
- Spec AC 1-4 met; AC 5 partially open by design (browser check = operator handoff).
- No Critical/Important findings. One Minor, deferred: see below.
- Reviewer verdict on the diff: strictly additive on data, old markup untouched except wrapper tags,
  permissions/schema/report flow unchanged, templates balanced, no unguarded lookups.

Final: minor (deferred): zero-padded `unit_id=0430` in the query string passes the route's isdigit() check and
filters correctly (store uses int conversion), but `selected_unit_name`'s string comparison (app.py) fails on the
padded form -> caption/total-row label falls back to the institute name instead of the room name. Cosmetic only,
unreachable from the UI (the dropdown emits bare integers). Fix direction if ever needed: compare against int(unit_id).

Final: Ruling: sticky second-header offset `top: calc(25px + 1.2rem)` (reviewer declined to judge) — stands as
implemented (plan-mandated). A reasonable user gets a 2-row header that pins as a unit; the offset is exact under
the app's current metrics (12px*2 padding, .8rem*1.5 line-height, 1px border — all rem-scaled together).
Cost if wrong: sub-pixel gap or overlap between the two header rows on unusual font rendering — cosmetic, no data impact.
Final: Ruling: main institute-day-table not wrapped in .table-scroll (reviewer declined) — stands as implemented
(plan-pinned markup; the reference form is a plain page table). Users get page scrolling with a viewport-pinned
header; the absence grid below keeps its capped scroll. Cost if wrong: on very large institutes the page scrolls
instead of an in-table scroll — no functional impact; wrapping is a one-line change if the operator objects.
Final: Ruling: `selectattr('unit_id','equalto',row.unit_id)` relies on both sides being ints (reviewer declined) —
acceptable: all current sources are ints (integer DB column, int fixture literals); the codebase's str comparisons
are defensive dict-index lookups, not the same pattern. Cost if wrong: a future string-typed source would silently
render an empty grid — noted as a latent trap for future maintainers, not a current bug.
Final: Ruling: browser verification with real accounts (reviewer declined) — open handoff to the operator, recorded
in verification.md; it is AC 5's documented closing step, not a claim the code makes. Cost if wrong: none — it is an
explicitly pending step, never asserted as done.
Final: Ruling: total-row color is the app's own `--ws-accent-soft` rather than the reference's green (reviewer declined)
— stands: the operator explicitly chose "giữ bảng màu hiện tại, chỉ khớp cấu trúc" (01/12/2026). Cost if wrong: the
operator may want a more saturated green like the reference — a one-line CSS change if they ask after the browser check.

## 02/12/2026 — Login outage (ImmatureSignatureError) — fix: leeway=120 in jwt.decode

Incident: 12 consecutive `ImmatureSignatureError: The token is not yet valid (iat)` in deploy-web-1 logs at
2026-12-02 00:30–01:32 UTC (07:30–08:32 VN), zero on 01/12 — matches "worked last night, broken this morning".

Initial root-cause pass (partially wrong, corrected below): SSO on .246 slightly ahead of .224; `jwt.decode`
(auth.py:194-195) with no leeway -> 0s tolerance. CORRECTION after the operator's prompt: .224 DOES have a
poor-man NTP — cron `/etc/cron.d/sync_clock` runs `/usr/local/bin/sync_clock.sh 5` every 30 min (installed 11/26),
stepping the host clock to the SSO Date header only when |delta| > 5s. It ran throughout, no failures
(/var/log/sync_clock.log, entries every 30 min). The real root cause is a TOLERANCE MISMATCH:
- sync tolerates up to 5s of drift (never steps below its 5s threshold),
- JWT (leeway=0) tolerates 0s of SSO-ahead drift,
- dead zone: 1–5s drift with SSO ahead -> every login fails, sync correctly does nothing.
Sync log confirms the crossing: 12/1 delta 0..-2s (.224 AHEAD of SSO -> iat in the past -> logins OK);
12/2 00:00-07:00 delta -2..-3s (still OK); 12/2 07:30 delta +1s (crossing: SSO now AHEAD) -> failures begin;
08:00/08:30 +2s -> still failing, always below the 5s step threshold.

Additional finding (forensic): the 11/26 design script (/home/cds/ntp_setup.sh) documents "Leeway=120s (đã
deploy) là lưới an toàn" — the design always intended a leeway safety net covering the sync's 5s threshold.
But leeway never made it into the deployed .224 code: the pre-incident buildctx auth.py
(auth.py.bak-20261202-pre-leeway) has no leeway, and images sso-202612011113 / perm-20261201-1533 /
form-20261201-1701 were all verified leeway-free. The intended safety net was missing from day one of the
.224 production deploy (12/1).

Ruling: restore the documented design — `leeway=120` in `jwt.decode` (matches ntp_setup.sh; 24x the sync's
5s step threshold). Side effect accepted: exp also gets 120s grace — negligible for an id_token consumed
once at login. (First deployed leeway=60 as tag clockfix-20261202-0840 before reading the design doc;
re-aligned to 120 so code and documented design agree. The 0840 tag is an intermediate, not a rollback point.)

TDD: two tests in tests/test_oidc_provider.py — iat=now+30 must be accepted (RED on leeway=0 was the
production error verbatim: ImmatureSignatureError at auth.py:194, the 500 the operator saw as "Dịch vụ
tạm thời chưa sẵn sàng"), and iat=now+180 must still be rejected (pins the boundary beyond the 120s leeway;
180, not 120, because iat <= now+leeway accepts exactly at the boundary).
RED: 1 failed, 100 passed. GREEN: 101 passed, 0 failed on .224 (PostgreSQL-isolated suite).

Deployed as `baoqs-web:leeway120-20261202-0850`: auth.py SHA-256 `690da78b0d78d517378b2a8cb446df4e14b338064b071a8b3a4c44ba42c5bde1`
(matched in-image); `leeway=120` confirmed present in the running image; container healthy; /healthz sso_ready=true
(in-container :8100 and public HTTPS). Rollback tag: `form-20261201-1701` (see release.md).

Backups: auth.py.bak-20261202-pre-leeway (SHA 806de6c1..., original no-leeway state), auth.py.bak-20261202-leeway60
(intermediate), .env.bak-20261202-clockfix-0840, .env.bak-20261202-leeway120-0850.

Outstanding: none on the code side. The poor-man NTP keeps drift within ~5s and leeway=120 covers that with a
24x margin; no further clock action required.
