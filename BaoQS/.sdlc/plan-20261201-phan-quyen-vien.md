# Kế hoạch triển khai: Phân quyền theo viện/ban (01/12/2026)

Mục tiêu: mọi tài khoản MailLocal đều đăng nhập được; mỗi người xem trọn đơn vị
cấp Viện của mình; toàn viện + admin chỉ cho Ban Giám đốc (368), thủ trưởng Phòng
Tham mưu (unit_leader của 371) và 2 tài khoản chỉ định (hoandm 797, vcnttdt.dond 265)
+ admin (104) theo `baoqs.admins`. Thiết kế nguồn: `design-20261201-phan-quyen-vien.md`
(đã được người vận hành phê duyệt, thực thi inline theo yêu cầu "làm luôn").

## Bối cảnh kỹ thuật (đã xác minh 01/12/2026)

- Source thật: `D:\BaoQS\staging/` (khớp SHA256 với build context local
  `C:\Users\Pc-One\AppData\Local\Temp\opencode\baoqs_zip\`). Remote build context
  `.224:/home/cds/baoqs/buildctx/` là **layout phẳng** (store.py, app.py, templates/,
  static/ ở gốc), Dockerfile `Dockerfile.baoqs` copy vào package `staging` trong image.
- Image đang chạy: `baoqs-web:sso-202612011113`, container `deploy-web-1`,
  `.224:/home/cds/baoqs/deploy/.env` chỉ có `BAOQS_IMAGE=...`.
- `.224` không có pytest (host lẫn container); có pytest + pluggy + iniconfig +
  packaging (pure Python, đủ cho Python 3.12) trong `D:\Gb\.venv\Lib\site-packages`.
- Admin DSN chạy pytest: từ `deploy-web-1` kết nối TCP `maillocal@maillocal_db:5432`
  (superuser, có thể CREATE DATABASE/ROLE) — đã kiểm tra "ADMIN TCP OK".
- Schema DB **không đổi** (8 bảng `baoqs.*` giữ nguyên); không sửa dữ liệu MailLocal.
- Seed quyền làm thao tác vận hành qua `docker exec maillocal_db psql -U maillocal`
  (socket trust) — role runtime `baoqs_web` cố tình không được INSERT `baoqs.admins`.

## Thay đổi mã

### 1. `staging/store.py` — thay model "14 đầu mối" bằng "đơn vị cấp Viện"

Thay `UNIT_IDS` bằng:
```python
ROOT_UNIT = 255                # Viện KH&CNQS
BGD_UNIT = 368                 # Ban Giám đốc: toàn viện
THAM_MUOU_COMMAND_UNIT = 371   # "Chỉ huy phòng" của Phòng Tham mưu: unit_leader = toàn viện
LEGACY_MAP = {24: 382, 259: 380, 262: 386, 263: 384, 264: 390, 265: 388}
```

- `_top_unit(unit_id, units)`: đi ngược cha đến con trực tiếp của 255 (hoặc 255);
  áp `LEGACY_MAP` để gán đơn vị cũ về viện mới cùng tên; `None` nếu ngoài cây 255
  hoặc tổ tiên ngừng hoạt động.
- `_directory`: `mapping[unit] = top` với **mọi** unit trong cây 255 (trước đây chỉ
  14 nhánh). `mapping[255] = 255`.
- `_unit_key(units, mapping, i)`: thứ tự (sort_order của top, sort_order unit, name, id).
- `_scope`: `can_view_all` → toàn bộ mapping; `unit_id == 255` → `[255]`;
  ngược lại → các unit có `mapping[i] == actor['top_unit_id']` (trọn viện/ban,
  kể cả cây legacy đã gán về cùng viện).
- `_actor`:
  - Không còn 403 cho đơn vị ngoài danh mục: mọi user active có `can_view_summary=True`.
    Unit không theo ra được 255 mà vẫn active → `top = unit` (chỉ thấy đơn vị mình).
  - `institute_wide = superadmin or top == 368 or (role=='unit_leader' and unit_id == 371)`.
  - `report_unit_ids`: superadmin → toàn bộ mapping (unit mình đầu tiên); khác →
    `[unit]` (+368 nếu `PLANNER_LOGIN` khớp, giữ nguyên cơ chế cũ).
  - Trỏ về `top_unit_id` thay cho `branch_id` trong actor (template không dùng
    `actor.branch_id` — đã kiểm tra).
- `summary`: `selected` khi lọc `unit_id`: unit đó là top hiệu lực → cả "gia đình"
  top (gộp cả legacy); ngược lại → `_subtree` thật như cũ. Từ chối nếu ngoài `allowed`.
- `daily_overview`: `selected = _scope(...)` (bỏ so khớp branch cũ).
- `_read_summary`: `groups` = các top hiệu lực khác nhau trong `selected`, sắp theo
  sort_order của top (trên danh bạ thật: 15 nhóm = 14 đơn vị chính + UBKT Đảng 333).

### 2. `staging/templates/summary.html` (1 dòng)

Line 24: nhãn mặc định cho người không toàn viện:
`Đơn vị và đơn vị trực thuộc` → `Đơn vị của bạn và trực thuộc`.

`app.py`, `base.html`, `legacy.py`, schema, SSO/CSRF/phiên: **không đổi**.

### 3. `staging/test_store.py` — viết lại bộ fixture + assertions theo model mới

Fixture tổng hợp (mimic cây thật):
```
255 root
  23 (ban phẳng)      67 Tham mưu (con 371)      368 BGD
  380 Viện CNTT (con 278)   382 Viện Tên lửa
  259 legacy→380 (con 999, 998)
```
Users: 1 reporter(999), 2 person(999), 3 staff(67), 4 planner(67), 5 leader(371,
unit_leader), 6 director(368), 7 parent(259), 8 sibling(998), 9 admin(255, role
admin), 10 super(380). Hằng số: `ALL_UNITS = {255,23,67,371,368,380,382,259,999,998}`,
`INSTITUTE_380 = {259,999,998,380,278}`, `THAM_MUOU = {67,371}`.

Các ca (giữ intent cũ, cập nhật kỳ vọng):
- `test_identity_live_roles_and_column_privileges`: reporter top=380 report=[999];
  staff top=67 report=[67] KHÔNG toàn viện; planner report=[67,368]; leader/director
  toàn viện; admin(255) `can_view_summary=True` nhưng KHÔNG toàn viện; lỗi SSO mismatch;
  quyền cột SQL (password_hash, UPDATE users) vẫn bị từ chối; cập nhật DB sống (chuyển
  đơn vị, khóa tài khoản) có hiệu lực ngay.
- `test_hierarchical_scope_and_cross_branch_rejections`: parent(259) và reporter(999)
  thấy đúng `INSTITUTE_380` (legacy gán về 380); staff thấy `THAM_MUOU`; lọc unit
  trong viện được phép (998, 380); cross viện (67, 23, 368) bị từ chối cả summary/save;
  admin(255) chỉ thấy `{255}`.
- `test_report_edits_and_rejections`: revision/roster/invalid không đổi;
  planner báo 368 được; staff thường báo 368 bị từ chối; leader đọc chéo 999;
  unreported = {67,371,259,998,380}.
- `test_deadline_blocks_new_and_update_but_registered_admin_can_update`: không đổi.
- `test_moves_history_and_missing_reports`: person(2) chuyển về 67 → roster 67 =
  {2,3,4}; lịch sử giữ tên/đơn vị cũ; unreported của reporter = 3.
- `test_daily_overview_is_today_institute_read_only`: overview của reporter =
  `INSTITUTE_380`, reports ngày {998,999,259}; cross viện bị từ chối (xem được 998
  nhưng KHÔNG báo được 998); leader/director toàn bộ `ALL_UNITS`; admin(255) chỉ
  `{255}`; forged actor không mở rộng phạm vi (reload actor sống); chuyển user 1 về
  371 role unit_leader → toàn viện; khóa user → PermissionError.
- `test_daily_overview_scope_and_fixed_day_without_database`: mapping mới, units có
  sort_order/name, kỳ vọng INSTITUTE_380 / toàn mapping / PermissionError / TypeError.
- `test_scoped_application_admin`: không đổi.
- `test_superadmin_grant_and_revocation`: dùng user 10 'super'; report_unit_ids =
  `ALL_UNITS`; cấp/thu hồi hiệu lực ngay.
- `test_range_pages_keep_complete_period_and_scope`: không đổi (67 vẫn cross viện).

## Các bước thực thi

### Task 1 — Viết mã + test
1. Sửa `D:\BaoQS\staging\store.py` (mục "Thay đổi mã" 1).
2. Sửa 1 dòng label `D:\BaoQS\staging\templates\summary.html`.
3. Viết lại `D:\BaoQS\staging\test_store.py` (mục 3).
4. Chạy static check nhanh: `python -m py_compile staging\store.py staging\test_store.py`
   (Python local, không cần psycopg để compile).

### Task 2 — Chạy pytest đầy đủ trên `.224`
1. Gộp build context local: copy `staging/*` vào `C:\Users\Pc-One\AppData\Local\Temp\opencode\baoqs_zip\`
   (source mới + tests + templates + static).
2. scp sang `.224:/home/cds/baoqs/buildctx/` (chỉ các file đổi: store.py,
   test_store.py, summary.html) và `.224:/tmp/baoqs-test/` (bản staging đầy đủ để chạy pytest).
3. Copy 4 gói pure-Python từ `D:\Gb\.venv\Lib\site-packages` (pytest, pluggy,
   iniconfig, packaging) vào `.224:/tmp/baoqs-test/pydeps/`.
4. Chạy trong container:
   `docker exec -e PYTHONPATH=/tmp/baoqs-test/pydeps -e BAOQS_TEST_DATABASE_URL=... deploy-web-1 python -m pytest /tmp/baoqs-test/staging -q`
   (admin DSN: host lấy từ DATABASE_URL của container, user `maillocal`, password từ
   env `POSTGRES_PASSWORD` của `maillocal_db`; không in password ra log).
   Yêu cầu: **tất cả ca đạt** (số ca ≥ 78 như bản trước, không skip ca PostgreSQL).

### Task 3 — Seed quyền trên DB thật
`docker exec maillocal_db psql -U maillocal -d maillocal`:
```sql
INSERT INTO baoqs.admins (user_id, is_superadmin) VALUES (797, true), (265, true)
ON CONFLICT (user_id) DO UPDATE SET is_superadmin = true;
SELECT a.user_id, u.username, a.is_superadmin FROM baoqs.admins a JOIN public.users u ON u.id=a.user_id;
```
(Kết quả kỳ vọng: 104 admin, 797 hoandm, 265 vcnttdt.dond — cả 3 true.)

### Task 4 — Build image mới + deploy
1. `docker build -t baoqs-web:perm-20261201-<HHMM> -f Dockerfile.baoqs .` tại buildctx
   (buildctx đã có store.py mới ở Task 2).
2. Ghi `BAOQS_IMAGE=baoqs-web:perm-20261201-<HHMM>` vào
   `/home/cds/baoqs/deploy/.env` (backup `.env` timestamped trước).
3. `docker compose up -d` trong `/home/cds/baoqs/deploy`; đợi healthy.

### Task 5 — Xác minh trên môi trường thật
1. `/healthz` (từ container và HTTPS công khai) = 200, `sso_ready=true`;
   `/auth/login` = 307 với đúng redirect_uri.
2. Script spot-check quyền trong container (gọi `store._actor` thẳng trên DB thật,
   không in mật khẩu):
   - 104 admin (255, superadmin): `can_view_all=True`, report = mọi unit.
   - 797 hoandm (373→67, superadmin): `can_view_all=True`.
   - 265 vcnttdt.dond (281→380, superadmin): `can_view_all=True`.
   - 781 lamlh (371, unit_leader): `can_view_all=True`, report=[371].
   - 775 bgd.* (368): `can_view_all=True`.
   - 826 vcnttdt.quyendt (381→380): `top_unit_id=380`, `can_view_all=False`, report=[381].
   - 229 vcnttdt.admin (278→380): `can_view_all=False`.
   - 817 hungnc (378→67): `can_view_all=False`, report=[378].
   - Đếm user active KHÔNG theo ra được 255 (kỳ vọng 0).
3. Người vận hành test trình duyệt với: 1 thành viên viện (vd vcnttdt.quyendt),
   `admin`, `vcnttdt.dond`, 1 thủ trưởng tham mưu (lamlh).

### Task 6 — Cập nhật tài liệu `.sdlc`
- `verification.md`: kết quả pytest + spot-check (không chứa credential).
- `release.md`: image mới, thời điểm, bước khôi phục (image cũ + .env backup).
- `operations.md`: cập nhật mục phân quyền (4 nhóm toàn viện; cách cấp/thu hồi qua
  `baoqs.admins`; ai là người làm).
- Sửa 1 dòng trong `design-20261201-phan-quyen-vien.md`: nhóm tổng hợp = các đơn vị
  cấp Viện hiện có trong danh mục (14 chính + UBKT Đảng 333 nếu có), không cứng 14.

## Rủi ro & giới hạn đã biết

- Không có git ở đây: "commit" = backup timestamped + hash SHA256 của file đổi,
  ghi vào release.md (như các lần trước).
- Người vận hành là reviewer cuối cho quyền thực tế; spot-check DB thay thế reviewer
  độc lập cho logic phân quyền (tự công khai self-review).
- Unit ngoài cây 255 (hiện 0 người): vào được, xem đơn vị mình; báo cáo cần unit
  nằm trong danh mục (giữ guard cũ).
- `PLANNER_LOGIN` giữ nguyên: nếu có trong shared.env, tài khoản đó vẫn báo thêm 368.
