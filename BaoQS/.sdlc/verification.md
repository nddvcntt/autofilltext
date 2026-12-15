# Kiểm chứng bản test 26/11/2026

Image đã phát hành vượt qua 17 kiểm thử bằng pytest trên máy chủ Linux với PostgreSQL 16 tạm thời. Bộ kiểm thử gồm phiên và CSRF, cập nhật báo cáo, phân quyền theo đơn vị, lịch sử chuyển đơn vị, kiểm tra quyền SQL theo cột và luồng chọn vai trò.

Kiểm tra qua HTTPS từ ngoài máy chủ đạt cho cả năm vai trò. Tài khoản đơn vị nhận 403 ở tổng hợp. Cán bộ Tham mưu thường nhận 403 khi báo cho Ban Giám đốc. Trợ lý và Ban Giám đốc mở được biểu mẫu đó. Admin xem được tổng hợp. Microsoft Edge đã mở trang chọn vai trò, vào tổng hợp bằng vai trò trợ lý, gửi biểu mẫu Ban Giám đốc và nhận URL xác nhận saved=1.

Đối chiếu endpoint đăng nhập đang hoạt động của maillocal và gb thấy cả hai trả 302 đến sso.elego.vn, scope openid profile và PKCE S256. Hai client có callback riêng theo host. Chưa thử OIDC bằng tài khoản thật của BaoQS vì chưa có đăng ký client.

Đã xác nhận lỗi mixed content của bản cũ (URL CSS/JS http ở trang https). Bản mới dùng đường dẫn cùng origin. Edge kiểm tra trang chọn vai trò, báo cáo và tổng hợp ở 320, 390, 768, 1024, 1440, 1920 px, không tràn ngang toàn trang. Lưu báo cáo thử Ban Giám đốc thành công. Bộ kiểm thử local đạt 14 ca, 3 ca PostgreSQL bỏ qua do thiếu DSN local.

32 kiểm thử đạt trên PostgreSQL 16 tạm. Thử qua HTTPS bằng 7 tài khoản mẫu, hai phòng cùng viện không xem chéo hoặc xem cấp trên; viện mẹ xem được hai phòng và bị từ chối ở viện khác; tham mưu và giám đốc xem toàn bộ; admin kỹ thuật không xem báo cáo. Giao diện MVC cũ đã render cục bộ bằng DLL gốc và dữ liệu tổng hợp.

49 kiểm thử đạt trên PostgreSQL 16 cách ly. Máy chủ dùng database maillocal, role baoqs_web không thể đọc password_hash hoặc cập nhật public.users. Trang HTTPS trả 200, người chưa đăng nhập truy cập tổng hợp được chuyển về login, tài khoản thử không tồn tại bị MailLocal từ chối. Truy vấn chỉ đọc theo bốn phạm vi phòng, viện chuyên ngành, Tham mưu và Ban Giám đốc trên danh bạ thật đạt. Chưa đăng nhập thành công bằng mật khẩu thật của cán bộ.

27/11/2026: 49 kiểm thử đạt trên PostgreSQL 16 tạm. Edge kiểm tra trang đăng nhập triển khai ở chiều rộng 360, 1024, 1440 px và chức năng hiện/ẩn mật khẩu. Các màn hình sau đăng nhập dùng dữ liệu kiểm thử để đối chiếu hiển thị.

54 kiểm thử đạt trên PostgreSQL 16 cách ly. Mục /today đã triển khai, yêu cầu đăng nhập và từ chối tham số lịch sử. Kiểm tra danh bạ cho thấy username được yêu cầu chưa khớp chính xác.

55 kiểm thử đạt, gồm cấp/thu hồi quyền tối cao. Kiểm tra quyền hiệu lực trên máy chủ xác nhận xem toàn viện, quản lý ngày lễ và báo cho đủ 90 đơn vị đang hoạt động.

27/11/2026 — Đã đăng nhập thành công vào cổng Elego bằng tài khoản thử được chỉ định. Kiểm tra chỉ đọc trên server test xác nhận đúng một tài khoản hoạt động trùng username và quyền can_view_summary=true. Endpoint SSO của MailLocal và Giao ban trả 302 tới Elego, lần lượt dùng mail-web và gb-web với callback riêng, scope openid profile và PKCE S256. Container baoqs-shared thiếu cả bốn biến BAOQS_SSO_*, /healthz báo sso_ready=false, /summary trả 303 sang /login và endpoint khởi tạo OIDC trả 404.

Bản sửa so khớp username từ UserInfo sau xác minh token và subject. Chạy toàn bộ pytest staging trên server test với PostgreSQL 16 cô lập đạt 78 ca, một cảnh báo deprecation của Starlette. Các ca OIDC dùng nhà cung cấp giả lập. Luồng thật từ Elego về /summary còn chờ cấu hình client BaoQS và triển khai.

27/11/2026 — Sau kích hoạt, kiểm tra bằng trình duyệt từ trang đăng nhập Elego và bấm ô Báo quân số đã lưu. /Go/baoqs trả 302, BaoQS khởi tạo OIDC, Elego chuyển về callback đã đăng ký, /summary trả 200 và hiển thị Tổng hợp quân số toàn viện. Username của phiên khớp tài khoản thử được chỉ định. Tải lại trang trả 200.

27/11/2026 — Giao diện navy dùng logo Viện trùng SHA256 với tệp của Lịch công tác. Kiểm tra giao diện tổng hợp với dữ liệu giả lập trên 1366×768 và 1920×1080: trang không tràn ngang; bộ lọc và nhóm đơn vị dùng được bằng bàn phím. Đã bỏ chú thích hướng dẫn trên màn tổng hợp.
Bộ pytest chạy trên PostgreSQL 16 cách ly đạt 81 ca, có kiểm tra gửi mới, sửa báo cáo sau hạn và ngoại lệ admin. Sau triển khai đã đối chiếu hash của tám tệp và kiểm tra /healthz cùng đường chuyển hướng SSO.
10/12/2026 — Rà soát toàn bộ UI/UX (26 view, 2 layout, css/dashboard.css) theo yêu cầu: giao diện sạch nhất, thu nhỏ khoảng cách dòng, tối ưu nội dung hiển thị (plan: "UI pass 2").

Phát hiện và đã sửa:
- Nút submit hỏng trên 5 trang (QuanSoTrongNgay, NghiPhep, VangMat, ToanVien, KhongBaoQuanSo): gọi `onclick="return Validate()"` nhưng hàm không được định nghĩa → ReferenceError chặn gửi form. Đã gỡ onclick ở 5 view đó; 4 view còn lại (BaoQuanSo, BQSThuTruong, CongTac, RaNgoai) tự định nghĩa Validate nên giữ nguyên.
- Rác giao diện: `admin-lte/` (30 tệp, không view nào tham chiếu) — chỉ báo cáo, chưa xoá chờ người dùng quyết định.
- Không đồng bộ theme: `.btn-primary` (xanh Bootstrap 3), `tr.info` (nền #d9edf7), `h1` không có luật CSS, `.form-inline` thô — đã bổ sung token trong dashboard.css.
- Khoảng cách dòng: body line-height 1.55→1.45; padding ô bảng 13px→9px; form-group 20px→14px; padding .main 42/48/64→32/40/48; h2 mb 22→14; h3 mt 34→20; sidebar padding 30/18/24→24/16/20; link menu 10px→8px; input 44→42px; nút 42→40px.
- Chuẩn hoá bảng: bọc `<thead>/<tbody>` cho toàn bộ bảng, bỏ 2 hàng trống `<tr><td colspan="10">` (QuanSoTrongNgay, ToanVien), hàng tổng dùng `class="info"`, bỏ 3 thẻ `<hr/>` thừa (CongTac, NghiPhep, RaNgoai), thêm tiêu đề h3 cho 3 danh sách đã đăng ký, bảng lịch sử và các bảng dữ liệu bọc `.table-responsive`.
- Nội dung: sửa "Quấn số"→"Quân số"; "Back to List"→"Quay lại danh sách"; trang Error tiếng Việt kèm nút về trang chính; tiêu đề trang Login; nút "Đăng nhập bằng SSO" sau đăng xuất; bỏ script chết (Edit/Delete rỗng) ở NgayLe; bỏ inline style ở Home/Login (chuyển sang class `.intro`, `.login-panel`).
- Điều hướng: thêm active state cho menu trong cả 2 layout (CSS đã có luật sẵn nhưng chưa được set); bỏ `<h5></h5>` rỗng (đặt nhãn "Tài khoản").
- Script: jQuery 1.11.0 từ Google CDN → bản local `Scripts/jquery-2.1.3.min.js` (đúng yêu cầu tài nguyên cùng origin trong spec); script jQuery+Bootstrap chuyển lên `<head>` để các view con dùng validate trước; bỏ tham chiếu `jquery-1.10.2.min.js` không tồn tại (404) ở NgayLe Create/Edit.

Checks run:
- Script Python kiểm tra cân bằng thẻ (div/table/thead/tbody/tr) trên toàn bộ 26 view: tất cả cân bằng (2 ca ban đầu bị báo FAIL là do script cắt Razor không đúng — đếm lại trực tiếp xác nhận cân bằng, ví dụ QuanSoTrongNgay: div 8/8, table 2/2, thead 2/2, tbody 2/2, tr 8/8).
- Grep xác nhận không còn `style=` trong Views; `onclick="return Validate()"` chỉ còn ở 4 view có định nghĩa hàm.

Limitations: môi trường không có MSBuild/dotnet (bản ghi cũ) nên không compile được Razor và không chụp screenshot trình duyệt; cần người vận hành mở nhanh 2–3 trang trên máy test (Quân số trong ngày, Đăng ký nghỉ phép, Thống kê đi làm) để xác nhận nút bấm hoạt động và menu active.

# Verification

## Checks run

- `impeccable detect --json` returned `[]` for the current project.
- Repository search found no remaining generic dashboard copy in `Views/`.
- Reviewed changed Razor views for balanced layout/form/table wrappers.

## Limitations

The repository has no solution/project file or available MSBuild command in this environment, so server-side Razor compilation and browser screenshots could not be run here.

30/11/2026 — Pytest staging đạt 83 ca, bỏ qua 9 ca PostgreSQL vì thiếu DSN test cô lập. Image được build từ commit 0fe31700, chạy thử bằng user không đặc quyền và xác nhận đọc được danh bạ MailLocal. Sau triển khai đã kiểm tra container healthy, HTTPS /healthz báo sso_ready=true, endpoint SSO trả 307 tới Elego và hash tài nguyên summary-period.js khớp mã nguồn. Các tệp trong gói offline đều qua SHA256SUMS. Chưa kiểm thử callback bằng tài khoản thật trong lần triển khai này.

1/12/2026 — Triển khai BaoQS trên máy chủ maillocal (192.168.0.224), tên miền baoqs.vienkhcnqs.bqp. Dùng chung database maillocal qua role baoqs_web (không đọc được password_hash, không sửa public.users); schema baoqs gồm 8 bảng cùng grants trên public.users và public.units (971 người, 96 đơn vị). Image baoqs-web:sso-202612011113 build offline từ maillocal-app:0.1.0, thêm Jinja2/MarkupSafe và nạp hai CA tin cậy vào certifi: wildcard front-proxy *.vienkhcnqs.bqp và chứng chỉ tự ký của SSO (CN=sso.vienkhcnqs.bqp, hết hạn 30/10/2031). Thêm bản ghi DNS và server block front-proxy, đều có backup timestamped, nginx -t đạt.

Client baoqs-web đăng ký trong console quản trị SSO (sso.vienkhcnqs.bqp, trang /Oidc/Clients): authorization_code, bắt buộc client secret và PKCE, redirect URI https://baoqs.vienkhcnqs.bqp/api/auth/sso/callback, post-logout redirect https://baoqs.vienkhcnqs.bqp/ và /login. Ứng dụng mở cả route /auth/callback và /api/auth/sso/callback (cùng endpoint) nên BAOQS_SSO_CALLBACK_URL dùng đường đã đăng ký, không cần sửa client.

Kiểm chứng trên máy chủ: container deploy-web-1 healthy, /healthz báo sso_ready=true; /auth/login và /api/auth/sso/login trả 307 tới authorize của SSO với đúng redirect_uri đã đăng ký, scope openid profile, PKCE S256. Gọi authorize từ ngoài (chưa có phiên) trả 303 về /Account/Login, không còn /home/error invalid_request. Gọi token endpoint bằng mã giả từ trong container trả 400 invalid_grant (không phải bad_client), xác nhận client_id và secret hợp lệ. TLS từ container tới SSO với verify=True đạt (discovery 200). HTTPS công khai https://baoqs.vienkhcnqs.bqp/healthz trả 200.

Hạn chế: chưa xác nhận đăng nhập end-to-end bằng tài khoản thật từ phía triển khai — console quản trị SSO từ chối yêu cầu đăng nhập HTTP từ máy ngoài (cùng một tài khoản, trình duyệt nội mạng vào được, máy triển khai không; client do người vận hành đăng ký tay qua trình duyệt). Chờ kiểm tra bằng trình duyệt: mở https://baoqs.vienkhcnqs.bqp/, đăng nhập SSO và xác nhận trang tổng hợp.

1/12/2026 — Model phân quyền theo viện/ban (design-20261201-phan-quyen-vien): 94/94 kiểm thử pytest đạt trên PostgreSQL cách ly ở .224 (container tạm, gói test offline), gồm 2 ca mới: đơn vị legacy đã khóa (24) vẫn gộp về viện mới cùng tên (382), và tài khoản chưa gán đơn vị bị từ chối với thông báo rõ. Xác minh quyền trên danh bạ thật (971 tài khoản, 96 đơn vị) bằng `store._actor` trong image mới: `admin`(104), `hoandm`(797), `vcnttdt.dond`(265) xem toàn viện; `lamlh`(781, unit_leader 371) và BGD(368) xem toàn viện với report=[đơn vị mình]; `vcnttdt.quyendt`(826) và `vcnttdt.admin`(229) phạm vi 380, `hungnc`(817) phạm vi 67, đều report=[đơn vị mình]. Phát hiện 23 tài khoản hoạt động ngoài cây 255: 15 trong các đơn vị legacy đã khóa (24/259/262/263/265) — đã sửa để gộp đúng về viện mới (24→382, 259→380, 262→386, 263→384, 265→388); 8 tài khoản `unit_id=NULL` (gdvkhcnqs, pgdkh.vkhcnqs, pgddt.vkhcnqs, vvlshmt.manhnt.bt, pgdhckt.vkhcnqs, pgdct.vkhcnqs, vcnnd.thanhnth, pqlkhcn) bị chặn ở tầng đăng nhập — muốn dùng phải gán đơn vị trong danh bạ MailLocal. Sau sửa: 971 active, chỉ còn 8 ngoài cây (đều NULL). /healthz `sso_ready=true` (trong container lẫn HTTPS công khai), /auth/login 307 với redirect_uri đã đăng ký.

Hạn chế lần này: chưa đăng nhập end-to-end bằng tài khoản thật — chờ người vận hành kiểm tra trình duyệt với 3–4 tài khoản (thành viên viện, admin, vcnttdt.dond, thủ trưởng Tham mưu).

1/12/2026 — Review fresh-context (một reviewer độc lập đọc design/plan/store.py/test và chạy lại `store.py` thật trên mock psycopg, phủ cả các ca edge: đơn vị lồng trong legacy đã khóa, phòng con của BGD, forged actor, lọc top-unit của viện khác). Kết luận: **không có lỗ hổng nâng quyền** — mọi entry point tái sinh actor sống từ DB, `_subtree` chặn chu trình, lọc top-unit của viện khác bị từ chối trước khi mở rộng phạm vi, forged actor vô hiệu. Đã bổ sung 2 ca test lock-down (đơn vị 444 lồng trong legacy 24 đã khóa; tài khoản không đơn vị bị từ chối trên cả đường SSO `bind_identity`/`bind_oidc_username`) và xác minh cấu trúc 368 (phòng con 369/370 hiện 0 người, 6 thành viên trực thuộc 368). Sau bổ sung: 94/94 kiểm thử đạt trên PostgreSQL cách ly ở .224; `store.py` không đổi nên không cần build/deploy lại.

1/12/2026 — Form "quân số trong ngày" kiểu hệ thống cũ cho tài khoản viện/ban (design-20261201-form-quan-so-vien-ban): 99/99 kiểm thử pytest đạt trên PostgreSQL cách ly ở .224 (94 cũ + 5 mới: roster_size trong context, form mới /summary cho tài khoản cấp đơn vị, tài khoản toàn viện giữ layout cũ, người báo + phòng chưa báo, form mới /today). Không đổi schema, không đổi phân quyền, không đổi luồng báo cáo. Sau triển khai: container deploy-web-1 healthy, /healthz `sso_ready=true` (cả trong container :8100 lẫn HTTPS công khai), /auth/login 307 với redirect_uri đã đăng ký, SHA256 của 5 tệp đổi (store.py, app.py, summary.html, today.html, summary.css) trong image `baoqs-web:form-20261201-1701` khớp mã nguồn.

Hạn chế lần này: chưa đăng nhập end-to-end bằng tài khoản thật để nhìn form mới — chờ người vận hành kiểm tra trình duyệt với `vcnttdt.quyendt` (phải thấy form phẳng của Viện CNTT-ĐT: mỗi phòng một dòng, cột "Người báo", hàng tổng tên viện, "Quản số vắng chi tiết"), `admin` (layout toàn viện không đổi), và nếu được `lamlh` (không đổi).

2/12/2026 — Sửa lỗi không vào được sau SSO ("Dịch vụ tạm thời chưa sẵn sàng"): bằng chứng từ log deploy-web-1 — 12 lỗi `ImmatureSignatureError: The token is not yet valid (iat)` trong khoảng 07:30–08:32 VN (00:30–01:32 UTC) ngày 2/12, số 0 ngày 1/12 — khớp đúng "tối qua vào được, sáng nay không".

Nguyên nhân gốc (bản chính xác sau khi đối chiếu với cơ chế đồng bộ sẵn có): .224 **ĐÃ có** "poor-man NTP" — cron `/etc/cron.d/sync_clock` chạy `/usr/local/bin/sync_clock.sh` mỗi 30 phút (cài từ 26/11), set đồng hồ theo header Date của SSO (.246) **chỉ khi lệch > 5 giây**; nó chạy đều không lỗi (log `/var/log/sync_clock.log`, có entry mỗi 30 phút). Lỗi thật là **vết khớp sai dung sai giữa hai thành phần**: sync chịu đựng lệch tới 5s (không step khi ≤ 5s), trong khi `jwt.decode` trong `auth.py` không có `leeway` -> dung sai 0s. Vết chết = lệch 1–5s theo hướng SSO nhanh hơn: đăng nhập hỏng nhưng sync (đúng thiết kế) không can thiệp. Log sync xác nhận đúng chuỗi sự kiện: ngày 1/12 delta 0..-2s (.224 NHIỀU giờ hơn SSO -> `iat` ở quá khứ -> đăng nhập OK); 2/12 00:00–07:00 delta -2..-3s (vẫn OK); 07:30 delta **+1s** (đồng hồ hai máy "cắt nhau", SSO nhanh hơn) -> bắt đầu lỗi; 08:00/08:30 +2s -> vẫn lỗi, luôn dưới ngưỡng 5s.

Phát hiện bổ sung (forensic): script thiết kế 26/11 (`/home/cds/ntp_setup.sh`) ghi rõ "Leeway=120s (đã deploy) là lưới an toàn" — thiết kế luôn định có lưới an toàn leeway phủ ngưỡng 5s của sync, nhưng leeway **chưa bao giờ có mặt** trong code .224 đã deploy: `auth.py` trước sự cố (backup `auth.py.bak-20261202-pre-leeway`) và cả các image `sso-202612011113` / `perm-20261201-1533` / `form-20261201-1701` đều không có leeway (đã kiểm tra trong từng image) — lưới an toàn bị thiếu từ bản production đầu 1/12.

Sửa: khôi phục đúng thiết kế đã ghi — thêm `leeway=120` vào `jwt.decode` (120s = 24 lần ngưỡng step 5s của sync). TDD: 2 test trong `tests/test_oidc_provider.py` — token `iat` nhanh hơn 30 giây PHẢI được chấp nhận (RED: đúng lỗi `ImmatureSignatureError` ở `auth.py:194`, leeway=0, giống hệt lỗi production), token `iat` nhanh hơn 180 giây PHẢI bị từ chối (khóa biên ngoài leeway 120s). RED: 1 failed, 100 passed. GREEN: 101/101 đạt trên PostgreSQL cách ly ở .224. (Bước trung gian: ban đầu deploy leeway=60 ở image `clockfix-20261202-0840`; sau khi đọc `ntp_setup.sh` thấy thiết kế ghi 120s nên chỉnh về 120 cho khớp tài liệu thiết kế.)

Sau triển khai image cuối `baoqs-web:leeway120-20261202-0850`: container deploy-web-1 healthy, /healthz `sso_ready=true` (cả trong container :8100 lẫn HTTPS công khai), /auth/login 307 với redirect_uri đã đăng ký, SHA256 của `auth.py` (`690da78b0d78d517378b2a8cb446df4e14b338064b071a8b3a4c44ba42c5bde1`) trong image khớp mã nguồn, xác nhận `leeway=120` có mặt trong image đang chạy. Không đổi schema, không đổi phân quyền. Backup: `auth.py.bak-20261202-pre-leeway` (bản gốc không leeway, SHA-256 `806de6c16ae94580c60488d7cde72fded64a2077e522ca1e62ce1d7265540268`), `auth.py.bak-20261202-leeway60` (trung gian), `.env.bak-20261202-leeway120-0850`.

Xác nhận cuối: người vận hành đã đăng nhập SSO thành công từ trình duyệt sau khi deploy `leeway120-20261202-0850` (sáng 2/12/2026) — sự cố đăng nhập khép lại. Về đồng hồ: poor-man NTP (cron 30 phút, ngưỡng 5s, có sẵn từ 26/11) giữ lệch trong ~5s và leeway=120 phủ với biên 24 lần — không cần hành động gì thêm về đồng hồ.

2/12/2026 — Xác minh form mới: người vận hành đã nhìn form "quân số trong ngày" mới từ trình duyệt. Phản hồi giao diện: (1) form không hiển thị "số lượng đơn vị trực tiếp"; (2) thực tế mỗi phòng/ban của viện và BGD chỉ có một đầu mối báo quân số. Đang làm rõ yêu cầu trước khi đổi form (đúng quy trình: thiết kế lại trước khi code).

2/12/2026 — Chụp màn hình hiển thị của 10 viện/ban (đăng nhập SSO bằng tài khoản đầu mối của từng đơn vị), lưu tại `C:\Users\Pc-One\AppData\Local\Temp\opencode\shots\` (10 bộ .png + .html). Kết quả: 8 đơn vị hiển thị form phẳng đúng thiết kế; 2 tài khoản (bgd.anhvt, lamlh) là tài khoản toàn viện nên hiển thị tổng hợp toàn viện — đúng mô hình quyền, không phải lỗi. Phát hiện: `btc.admin`, `duannn`, `dungnt` không có trong `public.users` nên bị 403 ở callback dù SSO xác thực thành công; màn hình 02 (Ban Tài chính) chụp bằng `btc.qltb` — cần người vận hành quyết định có thêm 3 tài khoản còn thiếu vào danh mục không.

11/12/2026 — Bộ lý do nghỉ mới (nghỉ chờ, nghỉ thai sản, nghỉ phép, ốm, công tác) cho cả MVC và staging, cùng sửa lỗi nghiệp vụ/hiển thị còn lại (plan: "Bộ lý do nghỉ mới + fix lỗi + backtest + redeploy (11/12/2026)").

Staging — backtest trên server .224 bằng `staging/server_test.py` (standalone, không cần pytest — môi trường không có wheel pytest): chạy trong image `baoqs-web` với PostgreSQL 16-alpine tạm thời, kết quả **26/26 PASS**:
- store (PostgreSQL thật): lưu báo cáo `waiting`/`maternity` (revision tăng); từ chối mã lý do cũ `study` (ValueError); roster hiển thị đúng trạng thái mới; lịch sử và tổng hợp ngày có cột `waiting`/`maternity`; bản ghi lịch sử `study` vẫn tính vào tổng vắng, chi tiết vắng giữ nguyên lý do gốc.
- UI (TestClient): /healthz ok; form /report có đủ 5 lý do mới và không còn "Đi học"/"Không lý do"; /today có 5 cột mới (Nghỉ chờ, Thai sản, Phép, Ốm, Công tác), không còn cột cũ; /summary hiện cột "Lý do lịch sử" và hiển thị đúng "Cán bộ mẫu (Đi học)" khi có dòng legacy.
- Bản test repository: `tests/test_ui.py` thêm `test_new_reason_set_offered_and_shown` và `test_historical_reasons_stay_truthful_in_details` (dùng đơn vị 430 — đơn vị 259 có `requires_report=False` nên bị bỏ khỏi `day.rows` khi chưa có báo cáo); `test_store.py` thêm `test_new_reason_statuses_and_historical_entries`. Pytest đầy đủ không chạy được offline (giới hạn được ghi nhận).

MVC (không có LocalDB/sqlcmd/dotnet — biên dịch bằng `csc.exe` Framework64 v4.0.30319, refs từ `bin/` + framework):
- Biên dịch toàn bộ `App_Data/LegacySource` + `App_Code` → `BaoQS.test.dll` (181248 bytes, EXIT 0), thêm `System.ComponentModel.DataAnnotations.dll`.
- Surface diff với `bin/BaoQS.dll` gốc: NEW chỉ là các controller Institute* (từ App_Code, chưa từng có trong DLL cũ); DEL là stub chết `Delete(string, NgayLe)`; `NgayLeController.Delete(DateTime)` nay có `[HttpPost]`.
- Reflection: `BaoQuanSo` có `NghiCho`/`ThaiSan`; enum `VangMat+eLydo` kết thúc `...,NghiCho,ThaiSan`; `viewBQS`, `viewQuanSoTrongNgay`, `viewToanVien` đều có cả hai properties.
- Giới hạn: không chạy được runtime DB của MVC; T-SQL đã rà soát thủ công, script schema tại `App_Data/schema_20261211.sql` (idempotent). Người vận hành xác nhận (11/12): bản MVC cũ không còn được chạy ở đâu, chỉ lưu mã nguồn — không cần áp schema ở bất kỳ nơi nào; hệ thống phục vụ trên .224 chỉ dùng PostgreSQL `maillocal` dùng chung với MailLocal/Giao ban.

Sửa lỗi đã xác minh bằng biên dịch/so surface:
- NgayLe: Xóa bằng POST form + confirm, `[HttpPost]` cho action thật, bỏ stub POST chết (giải phóng ambiguity).
- Thêm confirm cho 3 form Xóa: CongTac, NghiPhep, RaNgoai.
- Xoá thư mục rác `admin-lte/` (30 tệp, không view nào tham chiếu — được đề xuất từ bản 10/12).
- 3 view placeholder (DiLam, LamViecPhong, LichLamViec) chuyển thành trạng thái trống tiếng Việt lịch sự.
- InstituteSummary: Reports SELECT không còn DiHoc/KhongLyDo → view đổi sang 7 cột (CoMat, VangMat, NghiCho, ThaiSan, Phep, Om, CongTac), `reasons[]` theo mã 0..6; nếu không sửa sẽ crash runtime.
- QuanSoTrongNgay: bảng chính 5 cột mới; lưới chi tiết 7 cột (5 mới + "Đi học (lịch sử)" + "Không lý do (lịch sử)") với switch padding khớp số cột mới.

Deploy staging lên .224 — bằng chứng:
- Image `baoqs-web:reasons-20261211-0805` build offline từ `~/baoqs/buildctx` (Dockerfile.baoqs, base `maillocal-app:0.1.0`); SHA-256 trong image: `app.py` `cb4ab9e8c52d1503af188f985f98c1cc2817f1b6be8b9147075f2c6eee7a1c39`, `store.py` `56f25abb7858f241d6e7fbe663c3380fc286c260f0a7d9ac048f54d1e75daea7` — khớp mã nguồn (HASH MATCH).
- Migration `baoqs.entries` trong một transaction: `entries_status_check` thay bằng `CHECK (status = ANY (ARRAY['present','waiting','maternity','leave','sick','duty','study','unexplained']::text[]))`; bảng có 0 dòng nên an toàn.
- `deploy-web-1` recreate trên image mới, healthy (lần thử 3); /healthz `{"status":"ok","sso_ready":true}`; /login trả 200 kèm form đăng nhập và cookie CSRF (chế độ shared: 303 về / xảy ra khi POST form thành công — đúng thiết kế).

11/12/2026 — Theo phản hồi người dùng: bỏ nhãn "Mã đơn vị" dưới tên đơn vị trên giao diện (không giải quyết gì mà tốn diện tích) và thu hẹp độ rộng cột đơn vị.
- Template: xoá `<small>Mã đơn vị {{ row.unit_id }}</small>` ở 7 vị trí (today.html ×3, summary.html ×4 — gồm cả dòng "· Trực thuộc {{ row.parent_id }}"); bộ lọc chọn đơn vị giữ nguyên dạng "Tên (mã)" vì mã ở đó giúp phân biệt các phòng cùng tên.
- CSS: thu hẹp cột `.unit-cell` — workspace.css `min-width 190→140px, max-width 285→220px`; summary.css `min-width 250→150px`; app.css `min-width 190→140px`.
- Test: `tests/test_ui.py` đổi assertion dựa trên mã đơn vị sang tên đơn vị (dùng đếm xuất hiện để giữ kiểm tra phạm vi: tên phòng trong phạm vi hiện ở cả selector và dòng kết quả, phòng ngoài phạm vi chỉ ở selector); `server_test.py` thêm 3 ca "không hiển thị mã đơn vị" cho /report, /today, /summary.
- Backtest trên server .224: **30/30 PASS** (26 cũ + 3 ca mới).
- Deploy image `baoqs-web:ui-20261211-1054`: `deploy-web-1` healthy, /healthz ok, /login 200; grep trong image xác nhận không còn nhãn "Mã đơn vị" ở templates; SHA-256 của 7 tệp (app.py, store.py, 2 template, 3 CSS) trong image khớp mã nguồn (HASH MATCH).

11/12/2026 — Bản "Đi học + đầu mối báo cáo": (1) khôi phục lý do "Đi học" (mã `study` hợp lệ để báo cáo; "Không lý do" `unexplained` giữ ở chế độ chỉ hiển thị) và (2) tái cấu trúc đầu mối báo cáo: mỗi cơ quan (BGD 368, các đơn vị trực thuộc viện 255: 67, 23, 68, 63, 104, 105, 333, 64) chỉ nộp MỘT báo cáo cho toàn bộ cây đơn vị; chỉ các viện chuyên ngành (380, 382, 384, 386, 388, 390) mới tách báo cáo theo phòng/ban. Bỏ toàn bộ văn bản "đơn vị trực tiếp".

Logic (staging/store.py + app.py):
- Hằng mới `SPECIALIZED_INSTITUTES = frozenset(LEGACY_MAP.values())` = {380, 382, 384, 386, 388, 390}.
- `STATUSES` thêm `study`; `LEGACY_STATUSES` chỉ còn `unexplained`. CHECK constraint production (`entries_status_check`) đã cho phép cả `study` và `unexplained` nên **không cần migration**; xác nhận `baoqs.reports`/`baoqs.entries` production có **0 dòng** — tái cấu trúc không đụng dữ liệu lịch sử.
- Quy tắc đầu mối (`_is_report_point`): top đơn vị không phải viện chuyên ngành = một đầu mối phủ toàn subtree (`_point_units`); viện chuyên ngành = bản thân viện chỉ khi có thành viên trực tiếp (tài khoản qltb, dữ liệu SSO — xử lý như thành viên thường) và mỗi phòng/ban là một đầu mối riêng; đơn vị con của cơ quan (371, 372…379, 369/370…) không bao giờ là đầu mối.
- `_actor`: thành viên cơ quan (kể cả đơn vị con) nhận `report_units = [đầu mối của cơ quan]`; planner thêm BGD nếu BGD là đầu mối; superadmin nhận toàn bộ đầu mối. `directory()` chỉ còn liệt kê đầu mối; `_roster` của cơ quan phủ toàn subtree (cán bộ 371 nằm trong form của 67); `_read_summary` tính unreported/required_units/units/groups theo đầu mối.

Kiểm chứng:
- Logic thuần (stub psycopg, không DB): cấu trúc fixture và production — điểm đúng như thiết kế, `point_size(67)=41` production, phòng con cơ quan không phải điểm, phòng dưới viện là điểm, hằng số đúng.
- Backtest trên server .224 (`staging/server_test.py`, PostgreSQL 16-alpine tạm thời, image `baoqs-web` chạy /tmp/baoqs_src): **34/34 PASS**, gồm các ca mới: từ chối `unexplained` (ValueError), lưu `study` (revision tăng), lịch sử + tổng hợp có cột `study`; UI form /report có "Đi học" và không còn "Không lý do"; /today có cột "Đi học"; /summary không còn "đơn vị trực tiếp"; chi tiết vắng hiển thị cả "Không lý do" (legacy) và "Đi học" (cột thường).
- Test repository cập nhật đồng bộ: `tests/test_ui.py` (đủ nhãn "Đi học"; ca legacy chi tiết chuyển sang đơn vị 430 — đơn vị 259 có `requires_report=False` nên chưa từng render dòng trong lưới, một bug tiềm ẩn của ca cũ đã sửa); `staging/test_store.py` (REPORT_POINTS = {67, 368, 259, 999, 998, 380, 24, 444}; 259 inactive như production; 371 không còn tự báo — lưu báo cáo 371 bị PermissionError; cơ quan 67 bao phủ cả thành viên 371; superadmin/daily-overview theo bộ đầu mối). Pytest đầy đủ không chạy được offline (giới hạn đã ghi).
- Xác minh trên **danh bạ thật** (one-off container `maillocal_maillocal_net` chạy `store._directory`/`_is_report_point` với image mới): **82 đầu mối báo cáo** — 10 cơ quan (67 roster=41 gộp 371 và 9 đơn vị con; 255=5 chỉ thành viên trực thuộc viện; 368=6; 23=20; 68=23; 63=23; 104=11; 105=7; 333=2; 64=13), 6 viện chuyên ngành (roster=1 — tài khoản qltb trực thuộc), ~66 phòng/ban. Các đơn vị con của cơ quan (371–379) không còn tự báo — đúng yêu cầu.
- Quan sát (tồn tại trước bản này, không phải lỗi của bản): các đơn vị legacy trùng tên 24/259/262/263/265 (đã inactive trong danh bạ, gộp về viện mới theo `LEGACY_MAP`) vẫn hiển thị như các "phòng" riêng dưới các viện chuyên ngành vì còn vài thành viên — chờ người vận hành quyết định gộp vào báo cáo của viện hay giữ như hiện tại.

Deploy staging lên .224 — bằng chứng:
- Image `baoqs-web:study-reports-20261211-1329` build offline từ `~/baoqs/buildctx` (Dockerfile.baoqs, base `maillocal-app:0.1.0`). SHA-256 trong image (HASH MATCH với mã nguồn): `app.py` `94e2b31f91977c5697ca18fbb6127d1e129399cad249252b699fd0a7908089a2`, `store.py` `1ebb67fda585443c94122e933072d4305548cd327600d20d83a4828abebf3149`, `templates/today.html` `307e9415913db2a7d909bcbe1bc81b6146f8c4dfe910148961fef462696056c0`, `templates/summary.html` `d90255fb1478892796ea23022d4f67db8dca4f77044e26bdf45dff6cfbb9b4f9`, `templates/report.html` `7ecb28fa08b9fa81373a473fc050acef0e7cb508776f246175e6325205ff71ac`.
- `deploy-web-1` recreate trên image mới, healthy (lần thử 3); /healthz ok; /login trả 200.
- Grep trong image: "Đi học" có mặt (today ×3, summary ×4, report ×1); "đơn vị trực tiếp" và "Mã đơn vị" không còn.

14/12/2026 — Kiểm chứng đẩy Git (`codex/baoqs-test-20261214`, commit `f170d3039c554ef7d1f2d46a5e6291ac12b7f330`) và triển khai trên server test (`https://qs.vcntt.tech`, image `baoqs-web:f170d303`):

- Kiểm thử cục bộ: `python -m pytest -q staging` đạt **92 passed, 12 skipped** (12 ca PostgreSQL bỏ qua do thiếu `BAOQS_TEST_DATABASE_URL` cục bộ).
- Kiểm thử tích hợp PostgreSQL 16 trên server test (`staging/server_test.py` chạy trong `baoqs-web:f170d303` gắn `--network container:<pg16>`): **34/34 PASS** (`RESULT: PASS — mọi ca kiểm tra đạt`), xác nhận lưu/sửa báo cáo `waiting`/`maternity`/`study`, từ chối `unexplained`, giữ dữ liệu lịch sử trung thực và hiển thị UI mới.
- Kiểm tra danh bạ thật chỉ đọc trên `maillocal_db` (`store._directory`/`_is_report_point`): **92 đơn vị ánh xạ, 10 đầu mối báo cáo** (9 đầu mối trực thuộc 255 + 1 phòng/ban).
- Đối chiếu SHA-256 của 6 tệp chính (`app.py`, `auth.py`, `store.py`, `templates/report.html`, `templates/summary.html`, `templates/today.html`) trong container `baoqs-shared` đang chạy khớp 100% với gói lưu trữ từ commit `f170d303` (nội dung khớp blob Git).
- Kiểm tra HTTPS công khai sau triển khai:
  - `GET https://qs.vcntt.tech/healthz` → `200`, `{"status":"ok","sso_ready":true}`
  - `GET https://qs.vcntt.tech/login` → `200` (chứa form đăng nhập)
  - `GET https://qs.vcntt.tech/api/auth/sso/login` và `/auth/login?next=/summary` → `307` chuyển tới `https://sso.elego.vn/connect/authorize` với `redirect_uri=https%3A%2F%2Fqs.vcntt.tech%2Fapi%2Fauth%2Fsso%2Fcallback`
  - `GET https://qs.vcntt.tech/summary` → `303 /auth/login?next=/summary`; `/today` và `/report` → `303 /login`
  - Tài nguyên tĩnh `/static/{summary.css,workspace.css,app.css}` → `200`
- Hạn chế: chưa đăng nhập SSO end-to-end qua trình duyệt bằng tài khoản Elego thật trong lần triển khai này.

14/12/2026 (bản vá 2) — Kiểm chứng sửa lỗi `KeyError: 390` (commit `5a0755d305137898e41e44ff265ede152ee108cf`, image `baoqs-web:5a0755d3`):

- Pytest cục bộ (`python -m pytest -q staging`): **93 passed, 12 skipped** (thêm `test_pre_reorganization_directory_does_not_fold_active_institutes`).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:5a0755d3`): **34/34 PASS**.
- Kiểm tra danh bạ thật chỉ đọc trên `maillocal_db` (`store._directory`/`_is_report_point`): **82 đầu mối báo cáo** (`14` đơn vị cấp trên + `68` phòng/ban trực thuộc viện), **92 đơn vị ánh xạ**, không còn lỗi `KeyError`.
- Kiểm thử `TestClient` (tạo cookie phiên `baoqs_shared_session` trong container `baoqs-shared` đang chạy) cho cả 3 nhóm vai trò (`superadmin` uid=265, `co_quan` uid=1005, `institute_room` uid=230): `/summary`, `/today`, `/report` đều trả `200 OK`, không còn thông báo `"Dịch vụ tạm thời chưa sẵn sàng"` hay `"Mã đơn vị"`, `/summary` hiển thị `"Tổng hợp quân số toàn viện"`, `"Nghỉ chờ"`, `"Thai sản"`, `"Đi học"`.
- SHA-256 của `/srv/staging/store.py` trong `baoqs-shared` (`36e69262ad5796c1548699c580334ef89db68e3e5c588187d419b9da0a293cac`) khớp gói lưu trữ từ commit `5a0755d3`.
- HTTPS công khai: `/healthz` (`200`, `sso_ready=true`), `/login` (`200`), `/api/auth/sso/login` (`307` tới Elego), `/summary` (`303 /auth/login?next=/summary`), `/today` và `/report` (`303 /login`).
- Hạn chế: kiểm chứng sau đăng nhập dùng session cookie tạo bằng `SharedLoginSettings` trong container vì chưa bấm đăng nhập mật khẩu/SSO trực tiếp trên trình duyệt người dùng.

14/12/2026 (bản vá 3) — Kiểm chứng trang chủ `/today` và giao diện gọn mật độ (commit `9cd043da6a790e988a7e455931e7d0b5119a5c67`, image `baoqs-web:9cd043da`):

- Pytest cục bộ (`python -m pytest -q staging`): **94 passed, 12 skipped** (thêm `test_signed_in_home_redirects_to_today`).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:9cd043da`): **34/34 PASS**.
- Kiểm thử `TestClient` trong container `baoqs-shared` cho 3 vai trò (`superadmin` uid=265, `co_quan` uid=1005, `institute_room` uid=230): `GET /` trả `303 /today`; `/today`, `/summary`, `/report` đều trả `200 OK`, không còn nhãn `"Mã đơn vị"`.
- Đối chiếu SHA-256: 7 tệp thay đổi (`app.py`, `auth.py`, `templates/today.html`, `static/app.css`, `static/portal.css`, `static/workspace.css`, `static/summary.css`) trong `baoqs-shared` khớp gói lưu trữ từ commit `9cd043da`.
- HTTPS công khai: `/healthz`, `/login`, `/static/{workspace,summary,portal,app}.css` đều trả `200`.
- Hạn chế: chưa chụp/đo lại pixel trực tiếp trên trình duyệt sau khi triển khai `9cd043da`.

14/12/2026 (bản vá 4) — Kiểm chứng bổ sung địa điểm, thời gian vắng và tự động điền nhiều ngày (commit `359335f4109686741fcb5f8c6ffb494d8be28b65`, image `baoqs-web:359335f4`):

- Pytest cục bộ (`python -m pytest -q staging`): **95 passed, 13 skipped** (thêm `test_report_form_has_location_and_date_range_and_validation` trong `tests/test_ui.py` và `test_absence_location_date_range_and_multiday_carryover` trong `test_store.py` chạy qua PostgreSQL thật).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:359335f4`): **38/38 PASS**, xác nhận từ chối `absent_to < absent_from`, tự động điền vắng nhiều ngày sang hôm sau (`carried_count == 1`), và khi sửa lại về `present` thì buổi kế tiếp không tự động điền nữa (`carried_count == 0`).
- Migration `maillocal_db`: kiểm tra `\d baoqs.entries` xác nhận đủ 3 cột mới, `entries_absent_range_check` và index `entries_user_day`.
- Kiểm thử `TestClient` trong `baoqs-shared` cho 3 vai trò (`superadmin` uid=265, `co_quan` uid=1005, `institute_room` uid=230): `/report`, `/today`, `/summary` trả `200 OK`; `/report` có đủ `"Địa điểm"`, `"Thời gian"`, `absent_from_`, `absent_to_`.
- Đối chiếu SHA-256: 7 tệp thay đổi (`store.py`, `app.py`, `templates/{report,today,summary}.html`, `static/{app.js,workspace.css}`) trong `baoqs-shared` khớp gói lưu trữ từ commit `359335f4`.
- HTTPS công khai: `/healthz`, `/login`, `/static/app.js`, `/static/workspace.css` trả `200`.
- Hạn chế: chưa bấm thao tác bảng JS trực tiếp trên trình duyệt thật sau deploy `359335f4`.

14/12/2026 (bản vá 5) — Kiểm chứng bỏ dòng `(tổng)` và gộp quân số Viện KH-CN quân sự (commit `f9e413c2b951266c5cbd7a830b44ef7d78b2d68b`, image `baoqs-web:f9e413c2`):

- Pytest cục bộ (`python -m pytest -q staging`): **96 passed, 13 skipped** (thêm `test_today_whole_institute_rolls_up_root_without_tong_suffix`).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:f9e413c2`): **38/38 PASS**.
- Kiểm thử `TestClient` trong `baoqs-shared`:
  - `superadmin` (uid=265) trên `/today`: không còn `(tổng)` hay `Tổng đã báo`, hàng đầu tiên `Viện Khoa học và Công nghệ quân sự` hiển thị `0 / 82 đã báo` với tổng quân số `963` (cộng từ toàn bộ các đầu mối), `Ban Giám đốc` chỉ xuất hiện 1 dòng trong bảng.
  - `co_quan` (uid=1005) và `institute_room` (uid=230): `/today`, `/summary`, `/report` đều trả `200 OK`.
- Đối chiếu SHA-256: 4 tệp thay đổi (`app.py`, `templates/today.html`, `templates/summary.html`, `static/workspace.css`) trong `baoqs-shared` khớp gói lưu trữ từ commit `f9e413c2`.
- HTTPS công khai: `/healthz`, `/login`, `/static/workspace.css` trả `200`.
- Hạn chế: kiểm chứng HTML bảng thực tế bằng `TestClient` trong container; chưa chụp ảnh lại từ trình duyệt sau khi deploy `f9e413c2`.

14/12/2026 (bản vá 6) — Kiểm chứng thu hẹp cột Đơn vị, đổi thứ tự cột lý do và hiển thị vắng dài ngày trên `/today` & `/summary` (commit `2b948a98f9bff0d4b35239c635d7c829b12349a6`, image `baoqs-web:2b948a98`):

- Pytest cục bộ (`python -m pytest -q staging`): **97 passed, 13 skipped** (thêm `test_reason_column_order_and_carried_absences_on_today`, mở rộng `test_absence_location_date_range_and_multiday_carryover` kiểm tra `daily_overview` và `summary` khi đơn vị chưa báo).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:2b948a98`): **40/40 PASS** (kiểm tra thật trên PostgreSQL: `daily_overview` tự động hiển thị vắng dài ngày ở đơn vị chưa báo, sau khi sửa về `present` thì biến mất; thứ tự cột `Công tác < Đi học < Nghỉ chờ < Thai sản`).
- Kiểm thử `TestClient` trong `baoqs-shared` cho 3 vai trò (`uid=265`, `uid=1005`, `uid=230`): `/today`, `/summary`, `/report` đều `200 OK`; đúng thứ tự cột `Công tác | Đi học | Phép | Ốm | Nghỉ chờ | Thai sản` trên `/today` và `/summary`.
- Đối chiếu SHA-256: 7 tệp thay đổi (`store.py`, `app.py`, `templates/{today,summary,report}.html`, `static/{workspace,summary}.css`) khớp 100%.
- HTTPS công khai: `/healthz`, `/login`, `/static/summary.css`, `/static/workspace.css` trả `200`.
- Hạn chế: kiểm chứng HTML/CSS trên `/today` và `/summary` bằng `TestClient` trong container; chưa chụp ảnh lại từ trình duyệt sau deploy `2b948a98`.

14/12/2026 (bản vá 7 — `/impeccable` UI polish & sửa độ rộng cột Đơn vị 1 dòng) — Kiểm chứng trên commit `448f3e95e476272690ec623f7fc937f19c5d199e`, image `baoqs-web:448f3e95`:

- Quét tĩnh `impeccable detect staging --json`: trước sửa có 1 cảnh báo `overused-font` (`Inter` ở `staging/static/app.css`); sau sửa trả về `[]` (exit code 0, không còn cảnh báo).
- Pytest cục bộ (`python -m pytest -q staging`): **97 passed, 13 skipped** (cả trên workspace chính lẫn worktree trước commit).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:448f3e95` gắn `--network container:<pg16>`): **40/40 PASS** (`RESULT: PASS — mọi ca kiểm tra đạt`).
- Đối chiếu SHA-256 của toàn bộ 9 tệp thay đổi (`static/{app,workspace,summary,forms,portal}.css`, `templates/{today,summary,report,legacy}.html`) trong container `baoqs-shared` đang chạy (`healthy`) khớp 100% với gói lưu trữ từ commit `448f3e95`.
- Kiểm thử `TestClient` trong container `baoqs-shared` cho 3 vai trò (`uid=265`, `1005`, `230`): tất cả 8 đường dẫn (`/`, `/today`, `/summary`, `/report`, `/legacy/duty`, `/legacy/leave`, `/legacy/outing`, `/legacy/holiday`) đều `200 OK`; xác nhận `unit-cell`, `table-scroll`, `workspace-surface legacy-history`, `surface-footnote` xuất hiện đúng.
- HTTPS công khai: `/healthz`, `/login`, `/static/{app,portal,workspace,summary,forms}.css` đều trả `200`; `/static/workspace.css` chứa `min-width: max-content` và `/static/app.css` chứa `"Be Vietnam Pro"`.
- Hạn chế: kiểm chứng sau triển khai dùng quét tĩnh + `TestClient` trong container + HTTPS công khai; chưa chụp ảnh hiển thị trực tiếp từ trình duyệt của người dùng sau bản vá 7.

15/12/2026 (bản vá 8 — loại bỏ tài khoản trực tiếp viện chuyên ngành trùng tên với phòng/ban con) — Kiểm chứng trên commit `80b791bc3fdc204e6a5d5a973291bc76b0a64c10`, image `baoqs-web:80b791bc`:

- Pytest cục bộ (`python -m pytest -q staging`): **98 passed, 13 skipped** (bổ sung `test_direct_institute_duplicate_names_excluded_from_counts_and_roster` trong `test_store.py`).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:80b791bc`): **41/41 PASS** (bổ sung ca kiểm tra tài khoản trực tiếp viện trùng tên với phòng con bị loại khỏi `_direct_counts` và `_roster`).
- Kiểm tra trên dữ liệu thực tế `maillocal_db` trong container `baoqs-shared` đang chạy (`healthy`):
  - Số đầu mối báo cáo giảm từ `82` xuống **`79`**, tổng quân số giảm từ `963` xuống **`947`** (đã loại 16 tài khoản trực tiếp viện bị trùng trong cùng viện).
  - Các viện `24` (Viện Tên lửa), `263` (Viện Tự động hóa), `265` (Viện Vật liệu, sinh học và môi trường) không còn đầu mối trực tiếp viện (`count=0`, `is_point=False`).
  - `259` (Viện CNTT-ĐT) còn `1` (`cntt.tbth` — Thái Văn Quốc Sỹ, trùng tên ở đơn vị khác nhánh `395`) và `262` (Viện Khí tài) còn `1` (`vlkt.tbkh` — Trần Tân Tiến, trùng tên ở cơ quan khác nhánh `63`).
  - `TestClient` trong `baoqs-shared`: `uid=265`, `1005`, `230` đạt `200 OK` trên `/today`, `/summary`, `/report`; tài khoản chức năng bị loại khỏi quân số (`uid=955` `admin.vtl`) có `report_units=0` và vẫn vào `/today`, `/summary` trả `200 OK`.
- Đối chiếu SHA-256 `staging/store.py` (`e0fbf66ce1fdff908df2c2a4124a72f87ad8facb54ee2877a19b0da6328b942a`) khớp 100%; HTTPS công khai `/healthz` và `/login` trả `200`.
- Hạn chế: kiểm chứng dữ liệu và màn hình sau đăng nhập thực hiện qua `TestClient` trong container và truy vấn chỉ đọc; chưa chụp lại giao diện trình duyệt sau bản vá 8.

15/12/2026 (bản vá 9 — siết chặt Tuỳ chọn A: chỉ loại tài khoản quản trị/chức danh trùng tên ở cấp viện) — Kiểm chứng trên commit `9ef1adf905ada0f9007af1db1b5cd65ad06f14ce`, image `baoqs-web:9ef1adf9`:

- Pytest cục bộ (`python -m pytest -q staging`): **98 passed, 13 skipped** (cập nhật `test_direct_institute_duplicate_names_excluded_from_counts_and_roster` xác nhận loại tài khoản `admin`/`tlkh`, giữ lại tài khoản cá nhân `member` trùng tên).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:9ef1adf9`): **41/41 PASS** (xác nhận loại `dup_admin` nhưng giữ `nested_personal`).
- Kiểm tra trên dữ liệu thực tế `maillocal_db` trong `baoqs-shared` (`healthy`): vẫn giữ chính xác **`79` đầu mối báo cáo** và **`947` quân số** (`24/263/265` = `0`, `259/262` = `1`), `TestClient` `200 OK` cho `uid=230, 265, 955, 1005`.
- Đối chiếu SHA-256 `staging/store.py` (`2810ee9552b61308d6c8830ca103b410443672536ff5bcd6530cd2a9a35e8c8d`) khớp 100%; HTTPS công khai `/healthz` và `/login` trả `200`.
- Hạn chế: kiểm chứng trên `TestClient` và truy vấn chỉ đọc; chưa chụp lại trình duyệt trực tiếp sau bản vá 9.

15/12/2026 (bản vá 10 — `/impeccable` cải thiện toàn diện UI-UX chế độ Operate) — Kiểm chứng trên commit `be51ac6953061d7cfa5543fbbb7ea5401cab0de0`, image `baoqs-web:be51ac69`:

- Quét tĩnh `impeccable detect staging --json`: **`[]`** (exit code 0, không có cảnh báo).
- Kiểm tra ảnh chụp trình duyệt Chrome headless trên dữ liệu xem trước ở cả `1440×960` (desktop) và `390×844` (mobile CDP `Emulation.setDeviceMetricsOverride`):
  - Xác nhận thanh điều hướng mobile gọn 1 dòng cuộn ngang; `document.documentElement.scrollWidth == 390` trên `/today`, `/summary`, `/legacy/duty`; lưới 4 nút chuyển trang ở `/legacy/*` hiển thị 2×2 gọn gàng; thẻ KPI, bảng phân cấp (`.unit-row` tách khỏi `.branch-row`), thanh lọc nhanh trên `/today`, form `/report` (`+ Thêm cán bộ vắng`, nút `×` xoá dòng), và `/login` đều cân đối, không lồng thẻ card ở view đơn vị.
  - Trên `/report` mobile `390×844`: khung sheet và thanh lưu vừa vặn 390px, bảng `#tblVang` cuộn ngang nội bộ trong `#divVangMat` (`table-scroll`), `scrollWidth` tài liệu còn `686` do chiều rộng nội tại của bảng cuộn ngang bên trong form nhưng giao diện hiển thị vừa khít khung 390px.
- Pytest cục bộ (`python -m pytest -q staging`): **98 passed, 13 skipped**.
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:be51ac69`): **41/41 PASS**.
- Đối chiếu SHA-256 10/10 tệp thay đổi (`static/{app,portal,workspace,summary,forms}.css`, `static/app.js`, `templates/{today,summary,report,login}.html`) trong container `baoqs-shared` (`healthy`) khớp 100%.
- `TestClient` trong `baoqs-shared` cho 4 vai trò (`uid=230, 265, 955, 1005`): `/today`, `/summary`, `/legacy/duty`, `/legacy/holiday`, `/report` (các tài khoản có quyền) đều `200 OK`; xác nhận `metric-bar`, `today-toolbar`, `unit-row`, `add-absence-btn` xuất hiện đúng.
- HTTPS công khai: `/healthz`, `/login` và 6 tài nguyên tĩnh (`/static/{app,portal,workspace,summary,forms}.css`, `/static/app.js`) đều trả `200`.
- Hạn chế: ảnh chụp trình duyệt chạy trên mock preview store cục bộ trước khi đóng gói image; kiểm chứng trên server test sau deploy dùng `TestClient` trong container và HTTPS công khai.

15/12/2026 (bản vá 11 — chuẩn hoá hiển thị và nhập ngày `dd/mm/yyyy` trên mọi trình duyệt) — Kiểm chứng trên commit `ee31b331d8ad4117ecb9e58e727a830a0ad84a64`, image `baoqs-web:ee31b331`:

- Kiểm tra logic nối tiếp nhiều ngày trong `staging/store.py` (`get_report`, `_carried_for_page`, `_normalize_absence_entry`): xác nhận báo cáo vắng nhiều ngày (`absent_from <= day <= absent_to`) đã tự động hiển thị trên `/today`, `/summary` (`Mặc định theo kỳ nghỉ`) và tự điền sẵn trên `/report` cho ngày hôm sau khi đơn vị chưa nộp báo cáo mới.
- Quét tĩnh `impeccable detect staging --json`: **`[]`** (exit code 0, không có cảnh báo).
- Kiểm tra trình duyệt Chrome headless (`--lang=en-US`) + CDP ở `1440×960` và `390×844` trên mock fixture store cục bộ:
  - `/report`: các ô ngày hiển thị đúng `15/12/2026` – `18/12/2026` (`dd/mm/yyyy`) kèm biểu tượng lịch SVG nội bộ, `.vi-date-display` không mang thuộc tính `name`, nhập `20/12/2026` đồng bộ sang input gốc `2026-12-20`, nút `+ Thêm cán bộ vắng` tự gắn bộ hiển thị `dd/mm/yyyy` cho dòng mới, nhập ngày sai `32/13/2026` đặt `aria-invalid="true"` và hiển thị thông báo lỗi tại `#absence-error`, không tràn ngang desktop (`overflow=false`).
  - `/summary`: chuyển đổi `#summary-period` từ `day` sang `range` đồng bộ đúng giá trị `15/12/2026`, thuộc tính `disabled` và `required` sang các ô `.vi-date-display`.
- Pytest cục bộ (`python -m pytest -q staging`): **98 passed, 13 skipped** (cả workspace chính lẫn worktree trước khi commit `ee31b331`).
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:ee31b331`): **41/41 PASS** (`RESULT: PASS — mọi ca kiểm tra đạt`).
- Đối chiếu SHA-256 của 3 tệp thay đổi (`static/media/calendar.svg` `6cb93c70...`, `static/app.js` `25bbb1c1...`, `static/workspace.css` `8d32640e...`) trong container `baoqs-shared` đang chạy (`healthy`) và qua HTTPS công khai (`https://qs.vcntt.tech/static/...`) đều khớp 100%.
- `TestClient` trong `baoqs-shared` cho 4 vai trò (`uid=230, 265, 955, 1005`): `/today`, `/summary`, `/legacy/leave` đều trả `200 OK`; `/report` trả `200 OK` cho `uid=230, 265, 1005`.
- HTTPS công khai: `GET https://qs.vcntt.tech/healthz` trả `200` (`{"status":"ok","sso_ready":true}`).
- Hạn chế: ảnh chụp trình duyệt xác thực `dd/mm/yyyy` chạy trên `FixtureStore` cục bộ giả lập ngôn ngữ trình duyệt `en-US`; `/legacy/leave` đã xác minh `200 OK` qua `TestClient` nhưng chưa chụp ảnh trình duyệt riêng cho bản vá 11.

15/12/2026 (bản vá 12 — `/code-review` 2 trục Standards & Spec, sửa lỗi trước khi xuất image cho `.224`) — Kiểm chứng trên commit `78a48901a1ce93c8060ea21e861228bd17b58739`, image `baoqs-web:78a48901` (`linux/amd64`, `sha256:e365156d7b37154151da96e44ff63607aa14fd9f0a7a188f597b20914ff1cdbf`):

- Rà soát 2 subagent độc lập (`Standards Reviewer` và `Spec Reviewer`) trên diff `f170d30...74048fc` và đã khắc phục toàn bộ lỗi trọng yếu tìm thấy:
  - `staging/store.py`: khử phụ thuộc thứ tự `id` trong Option A (`_active_roster_users`) khi cùng một người có tài khoản chức năng `id` nhỏ hơn tài khoản cá nhân gắn trực tiếp viện chuyên ngành; tính `_carried_for_page` trên toàn khoảng `[start, end)` trong `_read_summary` rồi mới cắt phần `carried_reports` cho trang hiện tại để KPI và `unit_stats`/`person_stats` nhất quán giữa các trang (>31 ngày).
  - `staging/app.py`: bỏ lặp dòng đơn vị đơn lẻ trong `branch_stats` ở bảng `"Ốm, nghỉ theo đơn vị"` (`len(identifiers) > 1`).
  - `staging/templates/{today,summary}.html`: bổ sung khoảng ngày `dd/mm/yyyy` và nhãn `[mặc định]` ở màn cấp đơn vị (`not actor.can_view_all`); hiển thị hàng `"Trực thuộc Viện KH-CN quân sự"` dưới hàng tổng gốc `255` khi gốc có quân số trực thuộc (trường hợp `.224`).
  - `staging/static/app.js`: sửa hàm đọc tiêu đề bảng 2 dòng `thead` (`tableColumnHeaders`) cho `.institute-day-table` để highlight đúng cột `Vắng` thay vì cột `Phép`; bổ sung `aria-label` từ `<label>`, ràng buộc `min`/`max` hiển thị ngay trên `.vi-date-display`, bỏ qua `#roster-fallback` ẩn, đếm ID dòng tăng dần tránh trùng ID sau khi xoá dòng `×`, và trả lại giá trị `unitSelect` khi huỷ `confirm()`.
  - `staging/db.sql`: xoá ràng buộc `CHECK` không tên bị trùng với `entries_absent_range_check`.
- Quét tĩnh `impeccable detect staging --json`: **`[]`**.
- Pytest cục bộ (`python -m pytest -q staging`): **99 passed, 13 skipped** (thêm ca test trong `test_store.py` và `tests/test_ui.py`).
- Chrome headless (`--lang=en-US`) + CDP: xác nhận `.institute-day-table` đánh dấu đúng `Vắng` (`alert`), `Phép` (`active`), không trùng ID sau khi xoá/thêm dòng `/report`, đủ `aria-label` và ràng buộc `min` (`Ngày phải từ 20/12/2026 trở đi.`) trên `/summary`.
- Backtest PostgreSQL 16 trên server test (`staging/server_test.py` trong `baoqs-web:78a48901`): **41/41 PASS**.
- Kiểm chứng trực tiếp trên `test.vcntt.tech`: container `baoqs-shared` (`healthy`), SHA-256 của 5 tệp đổi trong image khớp 100%, `TestClient` 4 vai trò (`uid=230, 265, 955, 1005`) trả `200 OK`, `GET https://qs.vcntt.tech/healthz` trả `200` (`sso_ready=true`) và `https://qs.vcntt.tech/static/app.js` khớp SHA-256 (`42a17bc5...`).
- Xuất và tải về nội bộ gói image verified (`linux/amd64`): `D:\TTNT\BaoQS\artifacts\baoqs-web-78a48901.tar.gz` (`64,922,409` bytes, SHA-256 `2e67c68da268a7c55edfa950a551356a6bb565f082cc1efdb1c7df8773a2c6ea` khớp 100% checksum trên server) và gói triển khai offline đầy đủ `D:\TTNT\BaoQS\artifacts\baoqs-offline-78a48901.tar` (`64,952,320` bytes, SHA-256 `7cf353630e4edc50802971ee48a3e4e85865eb06068cc91cbd63975568193c80`).
- Hạn chế: kiểm chứng ảnh hưởng trên cây đơn vị hiện đại `.224` (`380..390` + thành viên trực thuộc `255`) dựa trên unit/UI test giả lập và kiểm tra cấu trúc tĩnh; cần chạy migration SQL + nạp CA nội bộ `sso.vienkhcnqs.bqp` khi triển khai thực tế trên `192.168.0.224`.
