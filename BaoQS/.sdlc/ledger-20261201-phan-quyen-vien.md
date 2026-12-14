# SDD ledger — plan: D:\BaoQS\.sdlc\plan-20261201-phan-quyen-vien.md

Adaptation: dự án KHÔNG có git repo → không worktree/commit; "commit" = backup
timestamped + SHA256 các file đổi (ghi release.md). Chạy test trên .224 bằng
`docker exec deploy-web-1 python -m pytest` (RED→GREEN thật, không mock DB).

Pre-flight: interfaces chia sẻ — Task 2 (pytest) tiêu dùng store.py + test_store.py
của Task 1 với các hằng số ALL_UNITS/INSTITUTE_380/THAM_MUOU; Task 4 (build) tiêu
dùng buildctx đã sync ở Task 2; Task 5 (xác minh) tiêu dùng seed của Task 3 + image
của Task 4. Không phát hiện xung đột: giá trị hằng số trong plan khớp giữa test và
code được mô tả; fixture DB (db.sql/grants.sql) giữ nguyên.

## Nhật ký thực thi (01/12/2026)

- Task 1 (mã + test): xong. store.py viết lại theo model top-unit; 1 dòng label
  summary.html; test_store.py viết lại (10 ca).
- Task 2 (pytest .224): RED 7F/85P trên store cũ → GREEN 92P (store
  `3cef119c…`, test `656eca4c…`); container tạm offline trên network maillocal,
  pydeps từ venv local.
- Task 3 (seed): `baoqs.admins` = {104, 265, 797} is_superadmin=true — đã xác minh.
- Task 4 (build + deploy): image `perm-20261201-1526`; backup `.env.bak-20261201-perm-1528`;
  healthy; healthz `sso_ready=true`; login 307.
- Task 5 (xác minh live): 8 tài khoản đúng — NHƯNG phát hiện 23 active ngoài cây 255:
  15 trong legacy units **đã bị khóa** (design yêu cầu gộp về viện mới) + 8 `unit_id=NULL`.
- Sửa lỗi (TDD): fixture thêm unit 24 (inactive, con 255) + user 11 'legacy'; 2 ca mới;
  RED 5F/7P → GREEN 12P (store `fe5ffa43…`, test `9069e847…`); full suite **94P**.
  `_directory`: kiểm tra LEGACY_MAP TRƯỚC kiểm tra is_active; `_actor`: unit NULL →
  "Tài khoản chưa được gán đơn vị trong danh bạ."
- Deploy lại: image `perm-20261201-1533` (store `fe5ffa43…` trong image — đã đối chiếu);
  healthy; spot-check v2: 15 legacy fold đúng (930→382, 935→380, 940→388, 965→384);
  8 NULL-unit bị chặn thông báo rõ; 971 active, chỉ còn 8 ngoài cây (đều NULL).
- Task 6 (tài liệu): cập nhật verification/release/operations/design + ledger này.
- Review fresh-context (subagent general, chạy lại store.py thật trên mock):
  **không có BLOCKING** — không tìm được cách mở rộng phạm vi; mọi entry point
  tái sinh actor sống từ DB; `_subtree` chặn chu trình; forged actor không hiệu lực.
  Xử lý 3 điểm non-blocking:
  (1) `top == BGD_UNIT` vs `unit == BGD_UNIT` — probe live: 368 có 2 phòng con
      369/370 **0 người**, cả 6 BGD trực thuộc 368 → 2 cách hiểu hiện tương đương;
      giữ `top == BGD_UNIT` (xem ruling). (2) Thêm test đơn vị 444 lồng trong
      legacy 24 đã khóa + user 13 'nested' — lock-down hành vi reviewer đã xác nhận
      chạy đúng (không cần RED vì hành vi đã có trong code). (3) Thêm 2 assertion
      SSO-path (`bind_identity`/`bind_oidc_username` với nodept) vào ca NULL-unit.
  Test sau bổ sung: `4fb3063f…`, full suite **94 passed** lại trên .224.
  Không đổi store.py → không cần build/deploy lại (image `perm-20261201-1533` giữ nguyên).
- Dọn `/tmp/baoqs-test` trên .224 (scratch) sau khi review xong.

## Ruling

- Patch bản pydeps `_pytest/compat.py` (`import py` → `LEGACY_PATH = None`): API fspath
  deprecated không dùng trong suite; chỉ ảnh hưởng gói test offline, không chạm image app.
- Đổi tên biến vòng lặp fixture `name` → `uname`: shadow tên DB `name` gây DROP DATABASE
  sai tên + 19 DB/role mồ côi (đã dọn, xác nhận còn 0).
- Kỳ vọng `unreported` 3→4 trong `test_moves_history`: đơn vị 259 có thành viên (user 7)
  nên thuộc nhóm bắt buộc báo cáo.
- `groups` tổng hợp sinh từ dữ liệu (các top unit có mặt trong selection), không cứng 14:
  bao gồm UBKT Đảng 333 (2 người) và 255 khi người xem toàn viện.
- 8 tài khoản `unit_id=NULL`: đã bị chặn ở tầng `auth.py` (đòi unit_id int > 0 khi đăng
  nhập); thông báo mới trong `_actor` là chốt an toàn thứ hai. Mở cho họ = gán đơn vị
  trong danh bạ MailLocal (sửa dữ liệu phía vận hành, không phải code BaoQS).
- Legacy units (24/259/262/263/264/265) fold qua LEGACY_MAP **bất kể is_active** — phát
  hiện live: cả 6 đã khóa nhưng còn 15 active users; design đã chốt "gán về viện mới
  cùng tên" nên đây là sửa lỗi, không phải thay đổi scope.
- BGD toàn viện dùng `top == 368` (cả cây, gồm 369/370) thay vì `unit == 368`:
  khớp design "tài khoản **thuộc** Ban Giám đốc" — người được bố trí vào 369 (Giám
  đốc) hay 370 (Phó Giám đốc) vẫn là lãnh đạo viện, xứng toàn viện. Hiện 369/370 có
  0 người nên hành vi tương đương; khác với Tham mưu (chỉ `unit_leader` của 371)
  đúng như yêu cầu đã chốt.
- admin(104) toàn viện chỉ qua `baoqs.admins.is_superadmin` (không hardcode) —
  đã xác minh live: dòng 104 có `is_superadmin=t`, spot-check `view_all=True`.
