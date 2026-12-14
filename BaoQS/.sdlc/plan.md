# Kế hoạch
1. Xác nhận hợp đồng danh bạ, OIDC và môi trường triển khai maillocal.
2. Xây dựng dịch vụ web, giao diện tiếng Việt, migration PostgreSQL, quyền runtime giới hạn.
3. Kiểm thử quyền đọc/ghi, sửa báo cáo, thống kê ngày/tuần, phiên đăng nhập, dữ liệu rỗng và lỗi cấu hình.
4. Xác minh máy chủ đích, HTTPS, DNS, client SSO. Triển khai dịch vụ test theo cấu hình thực tế và kiểm tra từ bên ngoài.
5. Ghi kết quả thực tế, phương thức khôi phục và các hạng mục cần người quản trị cung cấp.

Đổi giao diện trang chọn vai trò, dùng chung kiểu chữ và điều hướng trên báo cáo/tổng hợp. Kiểm thử tài nguyên, chọn vai trò và responsive trên bản thử công khai.

Đối chiếu Razor cũ, phục hồi mã C# từ gói đã phát hành, chuyển luồng nhập vắng và đăng ký sang bản PostgreSQL, kiểm thử đăng nhập đúng/sai, quyền và luồng lưu từ trình duyệt.

Rà soát giao diện vận hành từ bản đang chạy: tinh chỉnh đăng nhập, nhận biết vị trí trong menu, thông báo biểu mẫu, đọc báo cáo tuần và đăng ký. Kiểm tra trên trình duyệt máy tính bằng dữ liệu tổng hợp trước khi cập nhật bản test.

Kiểm thử đọc ngang cấp ngày hiện tại, từ chối bộ lọc lịch sử, chặn ghi ngang cấp và cấp quyền admin theo đúng tài khoản đã xác minh.

Kiểm tra quyền admin thường, admin tối cao, thu hồi quyền và gán cho username hoạt động khớp chính xác.


## UI pass
Thay stylesheet dùng chung, layout điều hướng, trang đăng nhập, trang chủ và bảng quân số đại diện. Kiểm tra detector và rà placeholder.

## UI pass 2 — rà toàn bộ giao diện (10/12/2026)
Yêu cầu: giao diện sạch nhất, thu nhỏ khoảng cách giữa các dòng, tối ưu nội dung hiển thị. Giữ nguyên route, model, action.

1. `css/dashboard.css`: thu nhỏ thang spacing (line-height 1.55→1.45, padding bảng 13px→9px, form-group 20px→14px, padding .main 42/48/64→32/40/48, tiêu đề h2/h3 giảm khoảng cách), bổ sung token còn thiếu cho `h1`, `.btn-primary`, `tr.info`, `table-striped`, `form-inline/filter-bar`, `.alert`, intro/login panel thay cho inline style.
2. `Views/Shared/_Layout.cshtml`: đánh dấu menu mục đang xem (active state), bỏ `<h5>` rỗng, jQuery dùng bản local cùng origin thay CDN.
3. Sửa nút bấm hỏng: 5 view gọi `onclick="return Validate()"` nhưng không định nghĩa `Validate` (QuanSoTrongNgay, NghiPhep, VangMat, ToanVien, KhongBaoQuanSo) — gỡ onclick để form gửi được.
4. Chuẩn hoá bảng: bọc `<thead>/<tbody>`, bỏ hàng trống `<tr><td colspan=...>` tạo khoảng hở, hàng tổng dùng `class="info"`, bỏ `<hr/>` thừa giữa form và bảng, thêm tiêu đề `h3` cho danh sách đã đăng ký (CongTac, NghiPhep, RaNgoai).
5. Nội dung: sửa lỗi chính tả "Quấn số"→"Quân số", "Back to List"→"Quay lại danh sách", trang Error tiếng Việt, tiêu đề Login, nút Đăng xuất SSO kiểu nút.

## Bộ lý do nghỉ mới + fix lỗi + backtest + redeploy (11/12/2026)
Yêu cầu: bộ lý do nghỉ = nghỉ chờ, nghỉ thai sản, nghỉ phép, ốm, công tác. Quyết định người dùng: áp dụng cả MVC lẫn staging; dữ liệu lịch sử dùng **mã mới + cột mới** (mã 5=Nghỉ chờ, 6=Thai sản; mã 3/4 cũ giữ nguyên trong DB, không hiển thị cột riêng; danh sách chi tiết vẫn hiện đúng lý do lịch sử). Mục tiêu phụ: không còn lỗi nghiệp vụ/hiển thị, redeploy staging lên server maillocal 192.168.0.224 (đã được người dùng uỷ quyền trong mục tiêu).

### A. Staging (Python — dịch vụ đang chạy trên server)
1. `app.py`: `STATUSES` mới `{'present':Có mặt,'waiting':Nghỉ chờ,'maternity':Nghỉ thai sản,'leave':Nghỉ phép,'sick':Ốm,'duty':Công tác}`; thêm `LEGACY_STATUSES` `{'study':Đi học,'unexplained':Không lý do}` chỉ để hiển thị lịch sử; `COUNTS` = (total,present,absent,waiting,maternity,leave,sick,duty).
2. `store.py`: `STATUSES` tuple mới + `LEGACY_STATUSES`; truy vấn lịch sử `get_report` thêm bộ đếm FILTER `waiting`/`maternity`; `save_report` chỉ chấp nhận `STATUSES` mới (tự động qua tham chiếu).
3. `db.sql`: mở rộng CHECK `status IN (6 giá trị cũ + 'waiting','maternity')`.
4. Templates: `report.html` (bảng lịch sử 5 cột lý do mới), `today.html` + `summary.html` (mảng label/key mới: ['Tổng','Có mặt','Vắng','Nghỉ chờ','Thai sản','Phép','Ốm','Công tác']; lưới vắng chi tiết thêm cột "Lý do lịch sử" chỉ hiện khi có bản ghi study/unexplained).
5. Tests: cập nhật fixture `test_ui.py` (khóa study/unexplained → waiting/maternity); thêm test hồi quy `test_store.py`: lưu báo cáo với waiting/maternity, bản ghi lịch sử study/unexplained vẫn tồn tại và tính vào tổng vắng.
6. Kiểm thử: chạy **toàn bộ pytest trên PostgreSQL Docker thật** (không skip).

### B. MVC (C# — nguồn gốc trong App_Data/LegacySource + App_Code + Views root)
1. Models: `VangMat.eLydo` += `NghiCho, ThaiSan`; `BaoQuanSo` += cột `NghiCho, ThaiSan` (int).
2. ViewModels: `viewBQS`, `viewQuanSoTrongNgay`, `viewToanVien` += `NghiCho, ThaiSan`.
3. Controllers (LegacySource): `BaoQuanSoController` + `BQSThuTruongController` (switch case 5/6, gán cột, chiếu dữ liệu), `QuanSoTrongNgayController` (chiếu + tổng 2 chỗ), `ToanVienController` (tổng).
4. App_Code: `InstituteReportController` (giới hạn Reason ≤ 6, đếm 7 mã, INSERT thêm 2 cột, lịch sử SELECT + Range(4,7)); `InstituteSummaryController` (SELECT thêm b.NghiCho, b.ThaiSan).
5. Views root: `BaoQuanSo`/`BQSThuTruong` (JS `LyDo` + mã [5,6,0,1,2], bảng 5 cột lý do mới theo thứ tự: Nghỉ chờ | Thai sản | Phép | Ốm | Công tác), `QuanSoTrongNgay`, `ToanVien`, `VangMat` (switch thêm case 5/6, giữ label cũ 0–4), `InstituteReport` (bộ mã {-1,0,1,2,5,6}), `InstituteSummary` (mảng reasons + danh sách cột).
6. Schema SQL Server: script `App_Data/schema_20261211.sql` — `ALTER TABLE BaoQuanSo ADD NghiCho INT NOT NULL DEFAULT 0, ThaiSan INT NOT NULL DEFAULT 0`.
7. Kiểm thử: biên dịch nguồn phục hồi bằng `csc.exe` (C#5, tham chiếu từ `bin/`); Docker SQL Server gắn bản sao `QLHC_VCNTT.mdf`, áp schema, seed dòng Lydo 5/6 và chạy đúng truy vấn tổng hợp để đối chiếu.

### C. Fix lỗi còn lại (báo cáo UI)
1. `NgayLe`: nút Xóa là ActionLink GET → chuyển form POST + xác nhận; action `Delete(DateTime id)` thêm `[HttpPost]`.
2. `CongTac`/`NghiPhep`/`RaNgoai`: form Xóa đã POST nhưng chưa có xác nhận → thêm `onsubmit confirm`.
3. Xoá thư mục `admin-lte/` (30 tệp không view nào tham chiếu).
4. 3 view placeholder `DiLam`/`LamViecPhong`/`LichLamViec` (menu đã comment) → thay nội dung "Index" trống bằng thông báo tiếng Việt lịch sự.

### D. Redeploy staging lên server 192.168.0.224 (đã uỷ quyền)
1. Build image offline từ `staging/` (build-offline.ps1) sau khi toàn bộ test pass.
2. Migration trên DB server (một transaction): đổi CHECK constraint của `baoqs.entries` cho phép 'waiting'/'maternity' (chạy bằng role maillocal như các lần trước).
3. Transfer tar → `docker load`, backup `~/baoqs/deploy/.env`, đặt `BAOQS_IMAGE` mới, `docker compose up -d` tại `~/baoqs/deploy`.
4. Xác minh: `/healthz`, trang /login, đối chiếu SHA-256 của `store.py`/`app.py`/templates trong image với nguồn, kiểm tra cột lý do mới trên trang /summary (nếu có phiên SSO) — ít nhất xác nhận image đang chạy là image mới và constraint đã mở rộng.
5. Ghi `.sdlc/release.md` + rollback (image cũ `leeway120-20261202-0850`).

Kết quả: hoàn thành — image `baoqs-web:reasons-20261211-0805`, backtest 26/26 PASS (kèm bản UI gọn `ui-20261211-1054`, backtest 30/30).

## Đi học + đầu mối báo cáo theo cơ quan (11/12/2026) — đã hoàn thành
Yêu cầu (người dùng xác nhận): (1) đưa lý do "Đi học" trở lại bộ lý do (còn "Không lý do" chỉ hiển thị lịch sử); (2) mỗi **cơ quan** (BGD 368; các đơn vị trực thuộc viện 255: 67, 23, 68, 63, 104, 105, 333, 64) nộp **một** báo cáo cho toàn bộ cây đơn vị — các đơn vị con (371–379, 369/370…) không tự báo; chỉ các **viện chuyên ngành** (380, 382, 384, 386, 388, 390) tách báo cáo theo phòng/ban; (3) tài khoản `*.qltb` của các viện là dữ liệu SSO (thành viên thường) — viện có người trực tiếp vẫn tự báo một người; (4) bỏ văn bản "đơn vị trực tiếp" trên giao diện.

### Thực hiện (staging — dịch vụ đang chạy; MVC là kho mã nguồn không deploy)
1. `store.py`: hằng `SPECIALIZED_INSTITUTES = frozenset(LEGACY_MAP.values())`; `STATUSES` += `study`, `LEGACY_STATUSES = ('unexplained',)`; quy tắc đầu mối `_is_report_point`/`_point_units`/`_point_size` (cơ quan = phủ subtree, viện = trực tiếp + phòng/ban, đơn vị con cơ quan không bao giờ là điểm); `_actor` report_units theo đầu mối, `_roster` cơ quan phủ subtree, `directory()` và `_read_summary` (unreported/required_units/units/groups) chỉ theo đầu mối.
2. `app.py`: STATUSES/COUNTS thêm `study`, LEGACY_STATUSES chỉ còn `unexplained`.
3. Templates: `today.html` (3 bảng), `summary.html` (4 bảng + bỏ "đơn vị trực tiếp"), `report.html` (bảng lịch sử) thêm cột "Đi học".
4. Không migration: CHECK production đã cho phép `study`/`unexplained`; `baoqs.reports`/`baoqs.entries` = 0 dòng (xác nhận trên production trước deploy).
5. Tests: `server_test.py` (unexplained bị từ chối, study được lưu, ca UI mới, 259 inactive), `test_store.py` (bộ REPORT_POINTS, 371 không tự báo, cơ quan bao phủ 371), `tests/test_ui.py` (đủ "Đi học"; ca legacy chuyển sang đơn vị 430 — sửa bug tiềm ẩn: 259 có `requires_report=False` nên chưa từng render dòng).

### Kiểm chứng + phát hành
- Logic thuần (stub psycopg) + backtest server .224: **34/34 PASS**.
- Xác minh danh bạ thật (one-off container, image mới): **82 đầu mối** — 10 cơ quan (67=41 gộp 371 + 9 đơn vị con; 255=5; 368=6; 23=20; 68=23; 63=23; 104=11; 105=7; 333=2; 64=13), 6 viện chuyên ngành (roster=1), ~66 phòng/ban.
- Quan sát mở (chờ quyết định người vận hành): các đơn vị legacy trùng tên 24/259/262/263/265 (đã inactive, gộp về viện mới) vẫn hiển thị như phòng riêng dưới viện vì còn vài thành viên — giữ hiện trạng, có thể gộp vào báo cáo của viện nếu cần.
- Deploy: image `baoqs-web:study-reports-20261211-1329`, `deploy-web-1` healthy, /healthz ok, /login 200, 5 hash khớp (HASH MATCH), "Đi học" có mặt, "đơn vị trực tiếp"/"Mã đơn vị" không còn. Rollback: `BAOQS_IMAGE=baoqs-web:ui-20261211-1054` + `docker compose up -d` (không đổi schema).

## Địa điểm, thời gian vắng và tự động điền theo khoảng ngày (14/12/2026)
1. Schema (`staging/db.sql`): bổ sung cột `location`, `absent_from`, `absent_to`, ràng buộc `absent_to >= absent_from` và index `entries_user_day(user_id, day DESC)`.
2. Lưu trữ (`staging/store.py`): `save_report` xác thực và lưu địa điểm/khoảng ngày (mặc định `day..day` khi bỏ trống); `get_report` tự động điền sẵn người vắng nhiều ngày từ lần báo trước khi ngày hiện tại nằm trong `[absent_from, absent_to]` và chưa nộp báo cáo hôm nay.
3. Giao diện & controller (`app.py`, `templates/{report,today,summary}.html`, `static/{app.js,workspace.css}`): thêm trường Địa điểm và Thời gian (Từ ngày – Đến ngày) trên `/report`, hiển thị địa điểm/thời gian trên `/today` và `/summary`.
4. Kiểm thử & triển khai: bổ sung test trong `test_store.py`, `tests/test_ui.py`, `server_test.py`; push nhánh `codex/baoqs-test-20261214`, sao lưu & migration DB trên `maillocal_db`, build/backtest và cập nhật `baoqs-shared` trên server test.

## Cột Đơn vị gọn, đổi thứ tự cột lý do & hiển thị vắng dài ngày trên /today, /summary (14/12/2026)
1. `store.py`: đổi thứ tự `STATUSES`, thêm `_carried_for_page` và gọi trong `_read_summary` để tổng hợp `carried_reports` + `carried_absences` cho đầu mối chưa báo nhưng có người đang trong khoảng `absent_from <= day <= absent_to`.
2. `app.py`: đổi thứ tự `STATUSES`/`COUNTS` (`duty, study, leave, sick, waiting, maternity`); đưa `carried_reports` vào `summary_context` (`has_carried=True`).
3. Templates (`today.html`, `summary.html`, `report.html`) & CSS (`workspace.css`, `summary.css`): thu hẹp cột `Đơn vị`/`Đầu mối`, sắp xếp 6 cột lý do mới, hiển thị số liệu vắng mặc định ở đầu mối chưa báo và nhãn `Mặc định theo kỳ nghỉ` ở danh sách vắng.
4. Kiểm thử & triển khai: cập nhật `test_store.py`, `tests/test_ui.py`, `server_test.py`; chạy `pytest`, push Git, backtest PostgreSQL 16 và redeploy lên server test.
