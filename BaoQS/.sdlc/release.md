# Bản triển khai thử ngày 26/11/2026

Địa chỉ https://qs.vcntt.tech/preview trên máy test.vcntt.tech. Artifact baoqs-stage-5b9b5c90e4f73cb3.tar.gz, SHA-256 5b9b5c90e4f73cb35e975c8c7f88dd5dcaee4da2b342ef9f17f298e49a3ee561. Image baoqs-web:5b9b5c90e4f73cb3, ID sha256:27b3da6c68cf83340846bf660d0df7be32e521dc3b09b522997cb6a2cb3b3865. Source snapshot được giữ tại ~/baoqs/releases/5b9b5c90e4f73cb3 trên máy chủ.

Container baoqs-preview chạy staging.preview:create_preview_app, một worker, cổng 127.0.0.1:1494; baoqs-ingress phục vụ tên miền qua FRP. Chỉ danh bạ và báo cáo giả lập trong database baoqs_ui_test của container PostgreSQL maillocal_db. Bản đầu tạo database mới. Chuyển bản kế tiếp giữ dữ liệu mẫu. Đã kiểm tra /healthz, bộ kiểm thử và thao tác từ trình duyệt.

Để khôi phục ứng dụng thử trước đó, dừng baoqs-preview rồi khởi động baoqs-preview-previous. Kiểm tra /healthz và đăng nhập lại qua /preview. Bản này chưa nhập lịch sử SQL Server và chưa bật đăng nhập thật.

Giao diện responsive được cập nhật trên qs.vcntt.tech. Artifact 6022045aff520c406aab9fe836e1b421de7f31f45ca1f0792a10a941e8c2eaad, image dfe7541c2dadabba804858e74fbd23391f17eb7c10884ba38b7cc54e56efcb03. Container để quay lại giao diện trước là baoqs-preview-pre-design.

Bản test phân cấp ngày 26/11 chạy image 78fa3e0001f51deb1cca143e33eb8739409b13241ff579c64fc01e28abb2c3a7, artifact 505ad688e2b619abf3ea7b27693a27d0d23aabe2767e1b9271b795c2181eecff. Đăng nhập tài khoản mẫu riêng tại /login. Bản rollback có tên baoqs-preview-flat-scope.

Bản dùng chung MailLocal đã thay bản dữ liệu mẫu tại https://qs.vcntt.tech/login. Artifact 1791b396986abda55e98f793797ed8afe190f89a912873916c6332c279a3cbbf; image sha256:924ca5d92985ac94dac1cb7b3b2ba16dd13f04a56f8a2abf43ad1d73fad11f34. Chạy baoqs-shared với shared.env; rollback kỹ thuật bằng container baoqs-preview-before-shared (dữ liệu mẫu). Migration schema mới và quyền runtime thực hiện theo một transaction. Dịch vụ MailLocal tiếp tục quản lý mật khẩu.

27/11/2026: giao diện BaoQS tại qs.vcntt.tech đã cập nhật sang bản 44526ed7bb136d17 (image sha256:5d78d7a7d5300cea0a9725e4b9f36ff7c466e32155c3183e569a64a988c0bb27). Container trước cập nhật là baoqs-before-44526ed7bb136d17.

Bản trực ban 8525363488bbde1a, image cb67efcd9103f2be009cf92742cc60e127c7d78d9285fa3e5ff5f8ca27bc7500. Chỉ mở rộng đọc cùng nhánh tại /today. Role runtime chỉ có quyền đọc bảng baoqs.admins.

Bản 8b8f91d1cdc44965 hỗ trợ quyền tối cao riêng của BaoQS trên tài khoản đã được xác nhận. Khóa phân quyền là ID người dùng MailLocal.

27/11/2026 — Kích hoạt client baoqs-web và ô Báo quân số (/Go/baoqs) cho qs.vcntt.tech. Image sha256:33ae346891a41b55544572d8fbeb1b0cb4bc4a7bef78772c5b08da1d52c113f5 dựa trên image đang chạy và cập nhật staging/auth.py, staging/app.py, staging/store.py. Trạng thái sso_ready=true. Đã kiểm tra callback bằng tài khoản thật từ ô trên cổng. Container quay lại baoqs-before-oidc-8a8abfaad17767a8 cùng bản shared.env.before-oidc-8a8abfaad17767a8 trên máy chủ test.

27/11/2026 — Giao diện navy, logo Viện từ Lịch công tác và khóa báo cáo từ 08:00 đã triển khai trên qs.vcntt.tech, image sha256:c9aa602efda8a9b37c47580a71a738a958e2d050d7d9b890ef2ac39576d9c5db. Container quay lại baoqs-before-deadline-6f8ee329fd2b5d99.

30/11/2026 — Triển khai test BaoQS từ commit 0fe31700c57f349211aee0902b6ddec029a71dd2 trên nhánh codex/baoqs-test-20261130. Image linux/amd64 baoqs-web:0fe31700, ID sha256:827a754cf5d266b09dee9d57a2adcbdc218dce3ff942f8748633e16c42fdd234. Container baoqs-shared healthy, tiếp tục dùng shared.env và mạng MailLocal hiện hữu. Lần triển khai này không chạy migration. Container rollback baoqs-before-0fe31700 đang dừng. Khi cần quay lại, dừng container mới, đổi tên nó, trả lại tên baoqs-shared cho container cũ, khởi động và kiểm tra /healthz cùng đường dẫn SSO.

Gói offline lưu trên máy test tại ~/baoqs/releases/0fe31700/baoqs-offline-0fe31700.tar. SHA-256 0f5f7942c8ab384507acec6befead2b5a8387c88584d1f9742d1a52a1aeca836. Gồm image, Compose, hướng dẫn, SQL và SHA256SUMS.

1/12/2026 — Triển khai sản xuất đầu tiên tại https://baoqs.vienkhcnqs.bqp/ trên máy chủ maillocal 192.168.0.224 (lần đầu có BaoQS trên máy này; trước đó chỉ có gói zip staging). Image baoqs-web:sso-202612011113 build offline từ maillocal-app:0.1.0, bundle Jinja2/MarkupSafe và hai CA (front-proxy wildcard + SSO tự ký). Container deploy-web-1 chạy uvicorn staging.app:create_app, một worker, cổng 127.0.0.1:1494, mạng maillocal_maillocal_net, read_only, tmpfs /tmp, cap_drop ALL, no-new-privileges, healthcheck /healthz, restart unless-stopped. DNS baoqs.vienkhcnqs.bqp trỏ 192.168.0.224; front-proxy (nginx host-mode 80/443) có server block riêng; cả hai đều có backup timestamped trước sửa.

Cấu hình nằm trong ~/baoqs/deploy/shared.env (DATABASE_URL role baoqs_web, BAOQS_SSO_AUTHORITY/CLIENT_ID/CLIENT_SECRET/CALLBACK_URL, BAOQS_SESSION_SECRET); image tag trong ~/baoqs/deploy/.env. Đăng ký lại client hoặc đổi secret: quản trị SSO tại /Oidc/Clients, tạo secret mới rồi cập nhật shared.env và docker compose up -d --force-recreate. Rollback: dừng deploy-web-1; chưa có bản trước trên máy này. Build context offline tại ~/baoqs/buildctx (Dockerfile.baoqs, ca.crt, sso-leaf.crt, source, jinja2, markupsafe); SQL đã áp dụng gồm db.sql, legacy.sql, grants.sql, legacy_grants.sql.

1/12/2026 — Bản phân quyền viện/ban trên https://baoqs.vienkhcnqs.bqp/ (192.168.0.224). Image `baoqs-web:perm-20261201-1533`, build offline từ `~/baoqs/buildctx` (Dockerfile.baoqs); `store.py` SHA-256 `fe5ffa438428e0210625bb494e456d0b2c6aaa0fede2ea74e63d3f485fad2203`, `templates/summary.html` SHA-256 `391747e5811206d59ea1f10ca5878783cc56021948b48a746dd0f315fe3dec18` (đã đối chiếu hash trong image). Bản trung gian `perm-20261201-1526` chỉ dùng để xác minh phát hiện đơn vị legacy, không phải điểm rollback. Backup: `~/baoqs/deploy/.env.bak-20261201-perm-1528` (giá trị cũ `BAOQS_IMAGE=baoqs-web:sso-202612011113`), `~/baoqs/buildctx/store.py.bak-20261201-perm`, `~/baoqs/buildctx/templates/summary.html.bak-20261201-perm`.

Rollback: đặt lại `BAOQS_IMAGE=baoqs-web:sso-202612011113` trong `~/baoqs/deploy/.env` (hoặc khôi phục bản backup) rồi `docker compose up -d` tại `~/baoqs/deploy`. Không đổi schema; 3 dòng `baoqs.admins` (104/265/797, is_superadmin) tồn tại an toàn trên cả hai bản nên không cần thu hồi khi rollback.

1/12/2026 — Bản form "quân số trong ngày" kiểu cũ (viện/ban) trên https://baoqs.vienkhcnqs.bqp/ (192.168.0.224). Image `baoqs-web:form-20261201-1701`, build offline từ `~/baoqs/buildctx` (Dockerfile.baoqs) với 5 tệp đổi: `store.py` SHA-256 `d0220b5a3dc53ac93c0a2bf7dcf561c8737e7138df9ae4145609d086b79717e4` (thêm `roster_size` vào `_unit_row`), `app.py` `375e2a6318fe41c83febb735a0db454d3069e6f5e348067ed4a301f59a99c2cc` (roster_size trong `summary_context`, `selected_unit_name` trong context /summary), `templates/summary.html` `22cf3e18d665168e29b5ae56076bc4f6a09933883324f9841cde7d182f2043bd`, `templates/today.html` `65bb513436392b3ed2f55c6f7d16f163caedcbdfde3fa9703997e6283d52b3a0`, `static/summary.css` `96bd73858168cb816900b8a290c00778b42171c4040c533d9b5de7c9b7a054d2` — đã đối chiếu hash trong image. Chỉ đổi trình bày cho tài khoản cấp đơn vị ở view trong ngày; tài khoản toàn viện, các kỳ tuần/tháng/khoảng, luồng báo cáo và phân quyền không đổi.

Backup: `~/baoqs/deploy/.env.bak-20261201-form-1701` (giá trị cũ `BAOQS_IMAGE=baoqs-web:perm-20261201-1533`), và 5 tệp `~/baoqs/buildctx/*.bak-20261201-form` (store.py, app.py, templates/summary.html, templates/today.html, static/summary.css).

Rollback: đặt lại `BAOQS_IMAGE=baoqs-web:perm-20261201-1533` trong `~/baoqs/deploy/.env` (hoặc khôi phục `.env.bak-20261201-form-1701`) rồi `docker compose up -d` tại `~/baoqs/deploy`. Không đổi schema nên không cần thu hồi gì khi rollback.

2/12/2026 — Sửa lỗi đăng nhập SSO bị `ImmatureSignatureError` (lệch giờ giữa SSO trên 192.168.0.246 và BaoQS trên 192.168.0.224) trên https://baoqs.vienkhcnqs.bqp/ (192.168.0.224). Image `baoqs-web:leeway120-20261202-0850`, build offline từ `~/baoqs/buildctx` (Dockerfile.baoqs) với 1 tệp đổi: `auth.py` SHA-256 `690da78b0d78d517378b2a8cb446df4e14b338064b071a8b3a4c44ba42c5bde1` (thêm `leeway=120` cho `jwt.decode` — khôi phục lưới an toàn đã ghi trong thiết kế `ntp_setup.sh`, phù hợp với poor-man NTP 30 phút/5s đã có sẵn từ 26/11) — đã đối chiếu hash trong image và xác nhận `leeway=120` có mặt trong image đang chạy. Bản trung gian `clockfix-20261202-0840` (leeway=60) chỉ dùng để xác minh bước đầu, không phải điểm rollback. Không đổi schema, không đổi phân quyền, không đổi luồng báo cáo.

Backup: `~/baoqs/deploy/.env.bak-20261202-leeway120-0850` (giá trị cũ `BAOQS_IMAGE=baoqs-web:clockfix-20261202-0840`), `~/baoqs/buildctx/auth.py.bak-20261202-pre-leeway` (bản gốc không leeway, SHA-256 `806de6c16ae94580c60488d7cde72fded64a2077e522ca1e62ce1d7265540268`) và `~/baoqs/buildctx/auth.py.bak-20261202-leeway60` (trung gian).

Rollback: đặt lại `BAOQS_IMAGE=baoqs-web:form-20261201-1701` trong `~/baoqs/deploy/.env` rồi `docker compose up -d` tại `~/baoqs/deploy`. Không đổi schema nên không cần thu hồi gì khi rollback.

11/12/2026 — Bản bộ lý do nghỉ mới (nghỉ chờ = `waiting`/mã 5, nghỉ thai sản = `maternity`/mã 6; thứ tự hiển thị: Nghỉ chờ | Thai sản | Phép | Ốm | Công tác) trên https://baoqs.vienkhcnqs.bqp/ (192.168.0.224). Image `baoqs-web:reasons-20261211-0805`, build offline từ `~/baoqs/buildctx` (Dockerfile.baoqs); tệp đổi: `app.py` SHA-256 `cb4ab9e8c52d1503af188f985f98c1cc2817f1b6be8b9147075f2c6eee7a1c39`, `store.py` SHA-256 `56f25abb7858f241d6e7fbe663c3380fc286c260f0a7d9ac048f54d1e75daea7`, `templates/report.html`, `templates/today.html`, `templates/summary.html` (cột lý do mới; lưới chi tiết vắng có cột "Lý do lịch sử" chỉ hiện khi có dòng mã cũ) — đã đối chiếu hash trong image.

Migration schema (một transaction, bảng `baoqs.entries` lúc áp dụng có 0 dòng): `entries_status_check` thay bằng `CHECK (status = ANY (ARRAY['present','waiting','maternity','leave','sick','duty','study','unexplained']::text[]))` — giữ mã legacy `study`/`unexplained` ở chế độ chỉ hiển thị để dữ liệu lịch sử trung thực.

MVC (bản cũ, chưa deploy trên .224): mã nguồn đã cập nhật toàn bộ (models, viewmodels, controllers LegacySource + App_Code, 8 view, schema `App_Data/schema_20261211.sql` idempotent); xác minh bằng biên dịch `csc.exe` + surface diff + reflection (xem verification 11/12). Lưu ý: `web.config` của bản MVC trỏ LocalDB (`QLHC_VCNTT.mdf`), không phải SQL Server mạng; hệ thống đang phục vụ trên .224 chỉ dùng PostgreSQL `maillocal` dùng chung với MailLocal/Giao ban qua role `baoqs_web` (migration 11/12 chỉ chạm bảng `baoqs.entries` của chính BaoQS, 0 dòng, không đụng dữ liệu Giao ban). Người vận hành xác nhận 11/12/2026: bản MVC cũ không còn được chạy ở đâu, chỉ lưu mã nguồn — **không cần chạy schema hay thay DLL ở bất kỳ nơi nào**; thay đổi MVC chỉ là cập nhật mã nguồn lưu trữ.

Backup: `~/baoqs/deploy/.env.bak-20261211` (giá trị cũ `BAOQS_IMAGE=baoqs-web:leeway120-20261202-0850`), `~/baoqs/buildctx/app.py.bak-20261211`, `store.py.bak-20261211`, `templates.bak-20261211/` (nguồn cũ, giữ nguyên).

Rollback: đặt lại `BAOQS_IMAGE=baoqs-web:leeway120-20261202-0850` trong `~/baoqs/deploy/.env` (hoặc khôi phục `.env.bak-20261211`) rồi `docker compose up -d` tại `~/baoqs/deploy`. Migration không cần thu hồi — constraint mới là tập mở rộng (bổ sung `waiting`/`maternity`), mọi giá trị hợp lệ của bản cũ vẫn hợp lệ; bản cũ từ chối 2 mã mới, không phải ngược lại.

11/12/2026 — Bản UI gọn: bỏ nhãn "Mã đơn vị" dưới tên đơn vị và thu hẹp cột đơn vị (theo phản hồi người dùng) trên https://baoqs.vienkhcnqs.bqp/ (192.168.0.224). Image `baoqs-web:ui-20261211-1054`, build offline từ `~/baoqs/buildctx`; 5 tệp đổi: `templates/today.html` `42c79719bbdb3c70391f1c3d5529538cd0204969ba5c9d75e3078ea9334c68d8`, `templates/summary.html` `af692a90c3ce0468ad940ca323c0506d2daa78e5eab31808018a0bf441b8407a`, `static/workspace.css` `e782a7a17cd5de41c98468c07ee9708fa9f63b63c4d917ac5f711efad1eee27b`, `static/summary.css` `da8df2e95a3256acce6dd80e336b57e6c033a2e41fb7456e35c1b9e945511dca`, `static/app.css` `d7d848ac4dffc359f156cf0ad1dcd2699d03d4d159bbad915f0798a00f0a3cf3` — đã đối chiếu hash trong image. Không đổi logic, phân quyền, schema hay luồng báo cáo. Backtest 30/30 PASS.

Backup: `~/baoqs/deploy/.env.bak-20261211-ui` (giá trị cũ `BAOQS_IMAGE=baoqs-web:reasons-20261211-0805`), `~/baoqs/buildctx/templates.bak-20261211-ui/`, `~/baoqs/buildctx/static.bak-20261211-ui/`.

Rollback: đặt lại `BAOQS_IMAGE=baoqs-web:reasons-20261211-0805` trong `~/baoqs/deploy/.env` rồi `docker compose up -d` tại `~/baoqs/deploy`. Không đổi schema.

11/12/2026 — Bản "Đi học + đầu mối báo cáo" trên https://baoqs.vienkhcnqs.bqp/ (192.168.0.224). Image `baoqs-web:study-reports-20261211-1329`, build offline từ `~/baoqs/buildctx` (Dockerfile.baoqs); 5 tệp đổi, SHA-256 đã đối chiếu trong image (HASH MATCH): `app.py` `94e2b31f91977c5697ca18fbb6127d1e129399cad249252b699fd0a7908089a2` (STATUSES/COUNTS thêm `study`, LEGACY_STATUSES chỉ còn `unexplained`), `store.py` `1ebb67fda585443c94122e933072d4305548cd327600d20d83a4828abebf3149` (`SPECIALIZED_INSTITUTES`; quy tắc đầu mối `_is_report_point`/`_point_units`/`_point_size`; cơ quan nộp một báo cáo cho toàn subtree, chỉ viện chuyên ngành tách phòng/ban), `templates/today.html` `307e9415913db2a7d909bcbe1bc81b6146f8c4dfe910148961fef462696056c0`, `templates/summary.html` `d90255fb1478892796ea23022d4f67db8dca4f77044e26bdf45dff6cfbb9b4f9` (cột "Đi học" + bỏ "đơn vị trực tiếp"), `templates/report.html` `7ecb28fa08b9fa81373a473fc050acef0e7cb508776f246175e6325205ff71ac` (lịch sử có cột "Đi học"). Không đổi schema: CHECK production đã cho phép `study`/`unexplained` từ trước, và `baoqs.reports`/`baoqs.entries` có 0 dòng tại thời điểm deploy. Backtest 34/34 PASS; xác minh danh bạ thật: 82 đầu mối (10 cơ quan + 6 viện chuyên ngành + ~66 phòng/ban), 67=41 gộp 371.

Backup: `~/baoqs/deploy/.env.bak-20261211-study` (giá trị cũ `BAOQS_IMAGE=baoqs-web:ui-20261211-1054`), `~/baoqs/buildctx/.bak-study/` (5 tệp cũ: `app.py`, `store.py`, `templates_today.html`, `templates_summary.html`, `templates_report.html`).

Rollback: đặt lại `BAOQS_IMAGE=baoqs-web:ui-20261211-1054` trong `~/baoqs/deploy/.env` (hoặc khôi phục `.env.bak-20261211-study`) rồi `docker compose up -d` tại `~/baoqs/deploy`. Không đổi schema, không cần thu hồi gì.

14/12/2026 — Đồng bộ toàn bộ các tính năng cập nhật (01–11/12/2026), push lên Git nhánh `codex/baoqs-test-20261214` (commit `f170d3039c554ef7d1f2d46a5e6291ac12b7f330`, tag image `baoqs-web:f170d303`, ID `sha256:591b0799744c708e60cff1fbf575f9921fc152397b50daff7185060ce5c1c833`) và triển khai lên server test (`https://qs.vcntt.tech`).

- Nội dung phát hành: phân quyền viện/ban & gộp đơn vị legacy (`LEGACY_MAP`), form quân số trong ngày, sửa lệch giờ OIDC (`leeway=120`), bộ lý do nghỉ mới (`waiting`/`maternity` + khôi phục `study`), bỏ nhãn "Mã đơn vị" & thu hẹp cột đơn vị, quy tắc đầu mối báo cáo (`SPECIALIZED_INSTITUTES`), bổ sung `staging/conftest.py` và sửa fixture `staging/server_test.py`.
- Migration DB trên `maillocal_db` (một transaction, trước khi đổi container): sao lưu schema `baoqs` ra `~/baoqs/releases/f170d303/baoqs-before-f170d303.dump` (19K); cập nhật `entries_status_check` thành `CHECK (status IN ('present','waiting','maternity','leave','sick','duty','study','unexplained'))`.
- Container chạy `baoqs-shared` trên mạng `maillocal_maillocal_net`, cổng `127.0.0.1:1494:8100`, `--env-file /home/qldv/baoqs/shared.env`, read-only, tmpfs `/tmp`, `cap_drop ALL`, `no-new-privileges`, `healthy`.
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-f170d303 baoqs-shared && docker start baoqs-shared`, kiểm tra `/healthz` và `/login`. Constraint `entries_status_check` là tập mở rộng nên tương thích ngược hoàn toàn với bản `baoqs-web:0fe31700` (bảng `baoqs.entries` trước triển khai có 0 dòng).

14/12/2026 (bản vá 2) — Sửa lỗi `KeyError: 390` (HTTP 503 trên `/summary`) do danh bạ server test vẫn dùng cây đơn vị trước tái tổ chức (các mã viện `24, 259, 262, 263, 264, 265` đang active dưới `255`, không có `388/390`).

- Commit sửa lỗi: `5a0755d305137898e41e44ff265ede152ee108cf` trên nhánh `codex/baoqs-test-20261214` (`staging/store.py` bổ sung `_active_legacy_map` và `_specialized_institutes` chỉ gộp mã cũ khi đơn vị cũ đã khóa và đơn vị mới active dưới gốc `255`; thêm test hồi quy trong `staging/test_store.py`).
- Docker image: `baoqs-web:5a0755d3` (`sha256:c35897079a026167ee973e596a234cf5b42e28e41303c75d76128db6464c8eae`), container `baoqs-shared` đang `healthy` (cùng cấu hình `shared.env`, không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-5a0755d3 baoqs-shared && docker start baoqs-shared`.

14/12/2026 (bản vá 3) — Đặt `/today` ("Quân số trong ngày") làm trang chủ mặc định khi đăng nhập và tối ưu mật độ hiển thị trên toàn ứng dụng (`app.py`, `auth.py`, `templates/today.html`, `static/{app,portal,workspace,summary}.css`).

- Commit: `9cd043da6a790e988a7e455931e7d0b5119a5c67` trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:9cd043da` (`sha256:b2798f5ba35b8b66df701da077f84e5ddcd4931cab3bc584099afd14c7d00cdf`), container `baoqs-shared` đang `healthy` (không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-9cd043da baoqs-shared && docker start baoqs-shared`.

14/12/2026 (bản vá 4) — Bổ sung địa điểm, khoảng thời gian vắng (mặc định từ hôm nay đến hôm nay) và tự động điền vắng nhiều ngày cho các buổi báo cáo sau trên `/report`, hiển thị trên `/today` và `/summary`.

- Commit: `359335f4109686741fcb5f8c6ffb494d8be28b65` trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:359335f4` (`sha256:8c1b3db1733fcb4e307bf9c1eaeb659fac62ae7ee11255e85357ff84268c727a`), container `baoqs-shared` đang `healthy`.
- Sao lưu & Migration DB (`maillocal_db`): dump schema `baoqs` ra `/home/qldv/baoqs/releases/359335f4/baoqs-before-359335f4.dump` (19K); chạy trong một transaction: thêm cột `location`, `absent_from`, `absent_to`, ràng buộc `entries_absent_range_check` (`absent_to >= absent_from`) và index `entries_user_day(user_id, day DESC)`.
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-359335f4 baoqs-shared && docker start baoqs-shared`. Migration DB là bổ sung cột/index mới (nullable / default `''`), không ảnh hưởng bản `9cd043da`.

14/12/2026 (bản vá 5) — Bỏ dòng `(tổng)` trùng lặp, hiển thị thẳng quân số của từng đầu mối (mặc định quân số biên chế khi chưa báo) và gộp hàng `Viện Khoa học và Công nghệ quân sự` bằng tổng quân số tất cả các đầu mối cộng lại (`app.py`, `templates/today.html`, `templates/summary.html`, `static/workspace.css`).

- Commit: `f9e413c2b951266c5cbd7a830b44ef7d78b2d68b` trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:f9e413c2` (`sha256:aa1a1feaa6b92617dfc35f87ada0607f42407c2d197dbe8b064ca0a900989825`), container `baoqs-shared` đang `healthy` (không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-f9e413c2 baoqs-shared && docker start baoqs-shared`.

14/12/2026 (bản vá 6) — Thu hẹp cột Đơn vị (`~205px`), đổi thứ tự cột lý do (`Công tác | Đi học | Phép | Ốm | Nghỉ chờ | Thai sản`) và tự động hiển thị người vắng dài ngày (`absent_from <= day <= absent_to`) lên số liệu & chi tiết của `/today` và `/summary` ngay cả khi đơn vị chưa nộp báo cáo ngày đó.

- Commit: `2b948a98f9bff0d4b35239c635d7c829b12349a6` trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:2b948a98` (`sha256:8d0d8cc0e82c1f2756e8892b411b8724de47b68794a2b7e5078b7e6a42bacf91`), container `baoqs-shared` đang `healthy` (không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-2b948a98 baoqs-shared && docker start baoqs-shared`.

14/12/2026 (bản vá 7) — Sửa cột `Đơn vị` hiển thị 1 dòng dư nhẹ (`width: 1%; min-width: max-content; white-space: nowrap; padding-right: 28px` trên desktop, tự xuống dòng trên màn hình `<= 740px`) và chuẩn hoá toàn bộ giao diện theo `/impeccable` (chế độ Operate): thống nhất font `Be Vietnam Pro` trong `app.css`, đồng bộ token & chế độ dark-mode cho `.workspace`/`forms.css`/`app.css`, cân bằng chiều cao các ô nhập vắng trên `/report`, bọc `table-scroll` cho bảng phòng trên `/today` & `/summary`, chuẩn hoá thẻ card lịch sử `/report`, sửa đường viền kép ở `/legacy/outing` và định kiểu thẻ `.error-page`.

- Commit: `448f3e95e476272690ec623f7fc937f19c5d199e` trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:448f3e95` (`sha256:a18cfc97daea3f0c038dc2c70860eaf19ff1f8fdca146a996fc5100896b419f6`), container `baoqs-shared` đang `healthy` (không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-448f3e95 baoqs-shared && docker start baoqs-shared`.

15/12/2026 (bản vá 8) — Loại trừ khỏi quân số và danh sách báo cáo của BaoQS các tài khoản gắn trực tiếp vào viện chuyên ngành (hoặc đơn vị legacy đã gộp) nhưng trùng tên (`_norm_name`) với cán bộ đang hoạt động ở phòng/ban con trong cùng viện đó (`staging/store.py`: `_norm_name`, `_active_roster_users`, `_direct_counts`), giúp giữ nguyên quyền đăng nhập và xem tổng hợp của các tài khoản đó mà không làm phình quân số hay sinh dòng đầu mối thừa cho `Viện Tên lửa`, `Viện Tự động hóa` và `Viện Vật liệu, sinh học và môi trường`. Không sửa dữ liệu `public.users` của MailLocal.

- Commit: `80b791bc3fdc204e6a5d5a973291bc76b0a64c10` (mã nguồn chính ở `189643dc3babbad5c5ca66a63ad12ea3d0698975`) trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:80b791bc` (`sha256:4347a7b8c8a4623abd5b36a0d51fc820e1569228eae9ea74057cc2ed84126136`), container `baoqs-shared` đang `healthy` (`79` đầu mối báo cáo, `947` quân số; không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-80b791bc baoqs-shared && docker start baoqs-shared`.

15/12/2026 (bản vá 9 — Tuỳ chọn A) — Siết chặt điều kiện loại tài khoản trực tiếp viện trong `staging/store.py` (`_FUNCTIONAL_TOKENS`, `_is_functional_account`): chỉ loại khỏi quân số/báo cáo khi tài khoản trực tiếp viện vừa trùng tên trong cùng viện chuyên ngành vừa là tài khoản quản trị hoặc chức danh (`role == 'admin'` hoặc `username` chứa `admin`, `tbkh`, `tlkh`, `tbth`), bảo đảm tài khoản cá nhân thật trùng họ tên không bị lọc nhầm.

- Commit: `9ef1adf905ada0f9007af1db1b5cd65ad06f14ce` trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:9ef1adf9` (`sha256:2f097a56a70f5c7428e9506121799ebdc81b05b45fd6245a0233eccecd920eba`), container `baoqs-shared` đang `healthy` (`79` đầu mối báo cáo, `947` quân số; không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-9ef1adf9 baoqs-shared && docker start baoqs-shared`.

15/12/2026 (bản vá 10 — `/impeccable` UI-UX) — Nâng cấp toàn diện UI-UX chế độ Operate cho desktop & mobile trên 10 tệp (`static/{app,portal,workspace,summary,forms}.css`, `static/app.js`, `templates/{today,summary,report,login}.html`):

- **Mobile 390px**: thu gọn điều hướng từ khối bọc nhiều dòng (~390px) xuống 1 thanh cuộn ngang (~50px); đặt `grid-template-columns: minmax(0, 1fr)` cho `.workspace` và `min-width: 0` cho bộ lọc để không còn tràn ngang trên `/today` & `/summary`; sửa lưới nút điều hướng `/legacy/*` thành 2×2 gọn (`min-height: 38px`) thay vì các nút cao 150px.
- **Đọc nhanh số liệu (`/today` & `/summary`)**: xếp dọc nhãn-số cho 4 thẻ KPI kèm màu trạng thái và `<progress class="metric-bar">` thuần CSS; làm mờ số `0`/`—` và nhấn màu số `Vắng > 0` để nổi bật điểm bất thường; tách kiểu `.unit-row` (cơ quan đơn lẻ) khỏi `.branch-row` (tiêu đề viện nhiều phòng); bổ sung thanh tìm kiếm & lọc nhanh (`Tất cả | Chưa báo | Có vắng`) trên `/today`; bỏ lồng thẻ card ở view cấp đơn vị, đồng bộ tổng quân số biên chế ở hàng tổng cuối bảng và chuẩn hoá ngày `dd/mm/yyyy`.
- **Thao tác báo quân số (`/report` & `/login`)**: thêm nút `+ Thêm cán bộ vắng`, nút xoá từng dòng `×`, tự động chuyển đơn vị khi chưa sửa dở ở `.legacy-unit-picker`, và bổ sung mô tả cân đối màn hình `/login` khi chỉ bật SSO.

- Commit: `be51ac6953061d7cfa5543fbbb7ea5401cab0de0` trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:be51ac69` (`sha256:dbb6a6138f90cc709f01aa70a796109a1566807af4baca74ca6016864516ebe3`), container `baoqs-shared` đang `healthy` (không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-be51ac69 baoqs-shared && docker start baoqs-shared`.

15/12/2026 (bản vá 11 — chuẩn hoá định dạng ngày `dd/mm/yyyy`) — Chuẩn hoá hiển thị và nhập liệu theo định dạng `dd/mm/yyyy` cho toàn bộ trường chọn ngày trên `/report`, `/summary` và `/legacy/{duty,leave,outing,holiday}` (`staging/static/media/calendar.svg`, `staging/static/app.js`, `staging/static/workspace.css`), không phụ thuộc ngôn ngữ trình duyệt/OS, vẫn giữ nút lịch chọn ngày (`showPicker()`), gửi giá trị ISO `YYYY-MM-DD` về backend và tuân thủ nghiêm ngặt CSP (`style-src 'self'; script-src 'self'; img-src 'self'`).

- Commit: `ee31b331d8ad4117ecb9e58e727a830a0ad84a64` trên nhánh `codex/baoqs-test-20261214`.
- Docker image: `baoqs-web:ee31b331` (`sha256:470f1e5e2aa06b368482d055844b9ab57d15d708d22d32d64d1e1178b2a9fd61`), container `baoqs-shared` đang `healthy` (không đổi schema DB).
- Rollback: `docker stop baoqs-shared && docker rm baoqs-shared && docker rename baoqs-before-ee31b331 baoqs-shared && docker start baoqs-shared`.

15/12/2026 (bản vá 12 — sửa toàn bộ lỗi sau `/code-review` & xuất image offline cho `192.168.0.224`) — Commit `78a48901a1ce93c8060ea21e861228bd17b58739` trên nhánh `codex/baoqs-test-20261214`:

- Triển khai và kiểm chứng trên server test (`https://qs.vcntt.tech`): image `baoqs-web:78a48901` (`sha256:e365156d7b37154151da96e44ff63607aa14fd9f0a7a188f597b20914ff1cdbf`, `linux/amd64`), container `baoqs-shared` đang `healthy` (rollback trên test: `baoqs-before-78a48901`).
- Gói tải về cho máy chủ `192.168.0.224`:
  - `D:\TTNT\BaoQS\artifacts\baoqs-web-78a48901.tar.gz` (`64,922,409` bytes, SHA-256 `2e67c68da268a7c55edfa950a551356a6bb565f082cc1efdb1c7df8773a2c6ea`).
  - `D:\TTNT\BaoQS\artifacts\baoqs-offline-78a48901.tar` (`64,952,320` bytes, SHA-256 `7cf353630e4edc50802971ee48a3e4e85865eb06068cc91cbd63975568193c80`) gồm image, `IMAGE.txt`, `db.sql`, `grants.sql`, `legacy.sql`, `legacy_grants.sql`, `compose.yaml`, `migrate-224-20261215.sql`, `DEPLOY-224.md` và `SHA256SUMS`.
- Lưu ý triển khai `.224`: cần chạy `migrate-224-20261215.sql` trước khi bật container mới và nạp `~/baoqs/buildctx/ca.crt` + `sso-leaf.crt` thành tag `baoqs-web:78a48901-224` để xác thực TLS tới `sso.vienkhcnqs.bqp`. Rollback trên `.224`: khôi phục `BAOQS_IMAGE` trong `.env.bak-78a48901` rồi `docker compose up -d --pull never`.
