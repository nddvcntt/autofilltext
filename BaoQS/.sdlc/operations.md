# Vận hành bản dùng chung danh bạ MailLocal

Bản tại https://qs.vcntt.tech/login chạy staging.app:create_shared_app trên máy chủ test. Cấu hình của dịch vụ nằm trong ~/baoqs/shared.env, gồm DATABASE_URL với role baoqs_web, BAOQS_MAIL_LOGIN_URL và BAOQS_SESSION_SECRET. BaoQS gửi yêu cầu xác thực tới API HTTPS của MailLocal. API áp dụng chính sách mật khẩu, tài khoản hoạt động và khóa tạm của MailLocal. Phiên BaoQS liên kết ID tài khoản và username. Mỗi yêu cầu tải lại thông tin đơn vị và quyền.

CSDL PostgreSQL maillocal hiện hữu chứa public.users và public.units. Bản dùng chung đọc các cột được cấp quyền trong grants.sql. Chạy db.sql, legacy.sql, grants.sql và legacy_grants.sql cùng transaction khi chuẩn bị database. Tạo các báo cáo mới trong schema baoqs. Danh mục 14 đầu mối dùng ID hiện hành. Danh mục phòng con được lấy từ parent_id. PLANNER_LOGIN là tùy chọn để cấp quyền báo thay Ban Giám đốc cho trợ lý được xác định chính thức ở nhánh Tham mưu.

Dịch vụ baoqs-shared có Docker healthcheck, tự khởi động lại và chạy tại 127.0.0.1:1494. baoqs-ingress phục vụ tên miền. Kiểm tra trang /login và /healthz. Trạng thái sso_ready mô tả client Elego, độc lập với luồng mật khẩu MailLocal. SSO Elego có thể bật thêm khi nhận client riêng.

Để sao lưu dữ liệu nghiệp vụ, chạy pg_dump -Fc -n baoqs trên database maillocal; kiểm tra bằng pg_restore vào database thử có danh bạ tương thích trước khi phục hồi. Khôi phục ứng dụng bằng image đã kiểm thử với cùng shared.env. Bản dữ liệu giả lập cũ nằm riêng trong baoqs_ui_test.

Đối với bản FastAPI ở qs.vcntt.tech, cấu hình confidential client của BaoQS trong shared.env với BAOQS_SSO_AUTHORITY=https://sso.elego.vn, BAOQS_SSO_CLIENT_ID và BAOQS_SSO_CLIENT_SECRET từ bản đăng ký Elego, BAOQS_SSO_CALLBACK_URL=https://qs.vcntt.tech/api/auth/sso/callback. Client dùng authorization code, PKCE S256 và scope openid profile. Compose hiện chạy một worker lưu state ngắn hạn trong bộ nhớ.

Địa chỉ mở ô BaoQS trên cổng là https://qs.vcntt.tech/api/auth/sso/login?prompt=none&next=/summary để mỗi lần mở ô đều xác thực lại phiên cổng hiện hành. Sau khi lưu cần mở lại bản ghi để kiểm tra URL, rồi đổi tài khoản trên cổng và kiểm tra tài khoản hiển thị tại BaoQS. Khi mở /summary trực tiếp mà chưa có phiên, BaoQS cho phép Elego hiển thị màn hình đăng nhập. Quyền xem được đọc từ danh bạ nội bộ sau callback.

Bản sản xuất 1/12/2026 tại https://baoqs.vienkhcnqs.bqp/ chạy create_app trên máy chủ maillocal (192.168.0.224), cấu hình trong ~/baoqs/deploy/shared.env: DATABASE_URL với role baoqs_web trên maillocal_db, BAOQS_SSO_AUTHORITY=https://sso.vienkhcnqs.bqp, BAOQS_SSO_CLIENT_ID=baoqs-web, BAOQS_SSO_CLIENT_SECRET theo đăng ký SSO, BAOQS_SSO_CALLBACK_URL=https://baoqs.vienkhcnqs.bqp/api/auth/sso/callback, BAOQS_SESSION_SECRET. Đăng nhập luôn qua SSO của Viện (authorization code, PKCE S256, scope openid profile); không có đăng nhập mật khẩu cục bộ. Username SSO (claim preferred_username/UserName) phải khớp public.users.username của MailLocal, tài khoản không có trong danh bạ nhận 403. Container giải phân tích SSO qua extra_hosts sso.vienkhcnqs.bqp:192.168.0.246 và bắt buộc xác minh TLS (verify_tls không tắt được); nếu chứng chỉ SSO (hết hạn 30/10/2031) hoặc CA front-proxy đổi, build lại image từ build context ~/baoqs/buildctx. Kiểm tra định kỳ: /healthz (sso_ready), /auth/login phải 307 về authorize với đúng redirect_uri, và một lần đăng nhập thật bằng tài khoản cán bộ. Đổi secret hoặc callback: cập nhật shared.env rồi docker compose up -d --force-recreate tại ~/baoqs/deploy.

Phân quyền viện/ban (từ 1/12/2026, bản perm-20261201-1533): mọi tài khoản hoạt động trong cây 255 đăng nhập và xem trọn top unit (đơn vị con trực tiếp của 255) của mình; đơn vị legacy trùng tên (24/259/262/263/264/265 — đã khóa trong danh bạ) tự gộp về viện mới cùng tên (24→382, 259→380, 262→386, 263→384, 264→390, 265→388), không cần sửa dữ liệu MailLocal. Xem toàn viện + quản trị chỉ cho: Ban Giám đốc (368), thủ trưởng Phòng Tham mưu (role `unit_leader` của 371), và các tài khoản `is_superadmin=true` trong `baoqs.admins` (hiện: admin 104, hoandm 797, vcnttdt.dond 265).

Cấp/thu hồi quyền toàn viện cho cá nhân (qua `baoqs.admins` — role runtime baoqs_web cố tình không ghi được bảng này):
```
docker exec maillocal_db psql -U maillocal -d maillocal -c \
  "INSERT INTO baoqs.admins(user_id,is_superadmin) VALUES(<user_id>, true) ON CONFLICT (user_id) DO UPDATE SET is_superadmin=true;"
docker exec maillocal_db psql -U maillocal -d maillocal -c \
  "DELETE FROM baoqs.admins WHERE user_id=<user_id>;"
```
Hiệu lực ngay sau lần đăng nhập/ tải trang kế tiếp, không cần restart. Kiểm tra: `SELECT a.user_id, u.username, a.is_superadmin FROM baoqs.admins a JOIN public.users u ON u.id=a.user_id;`

Tài khoản chưa gán đơn vị (`unit_id IS NULL`): bị chặn ở tầng đăng nhập (thông báo từ dịch vụ đăng nhập). Muốn cho dùng BaoQS phải gán đơn vị trong danh bạ MailLocal — sau đó quyền áp dụng tự động theo top unit. Nhóm tổng hợp trên trang tổng hợp sinh từ các top unit hiện có trong danh mục (14 đơn vị chính + UBKT Đảng 333 nếu có + 255), không hardcode.
