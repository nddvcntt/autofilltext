# Triển khai BaoQS offline

## Build và đóng gói

```powershell
Set-Location D:\TTNT\BaoQS\staging
.\build-offline.ps1 -Tag baoqs-web:20261130-ui-sso
```

Chạy trên máy có Docker Engine và truy cập Docker Hub/PyPI hoặc mirror nội bộ. Chuyển file `.tar`, manifest, `compose.yaml` và bốn tệp SQL bên dưới sang production. Tạo `shared.env` trực tiếp trên máy đích. Xác nhận kiến trúc image khớp với máy production.

## Nạp image trên production

```bash
sha256sum baoqs-web_20261130-ui-sso.tar
docker load --input baoqs-web_20261130-ui-sso.tar
docker image inspect baoqs-web:20261130-ui-sso --format '{{.Id}}'
```

Chỉ tiếp tục khi checksum trùng manifest.

## shared.env

```dotenv
DATABASE_URL=postgresql://baoqs_web:<password>@maillocal_db:5432/maillocal
BAOQS_MAIL_LOGIN_URL=https://maillocal.example/api/auth/login
BAOQS_SESSION_SECRET=<random-secret-at-least-32-characters>
PLANNER_LOGIN=<optional-official-planner-username>
BAOQS_SSO_AUTHORITY=https://sso.elego.vn
BAOQS_SSO_CLIENT_ID=<client-id>
BAOQS_SSO_CLIENT_SECRET=<client-secret>
BAOQS_SSO_CALLBACK_URL=https://<public-host>/api/auth/sso/callback
```

`BAOQS_SSO_CLIENT_SECRET` lấy từ confidential client BaoQS trên Elego. Chỉ cấu hình nhóm OIDC khi máy chủ và trình duyệt truy cập được Elego và callback HTTPS đã đăng ký. Với mạng cách ly, bỏ nhóm OIDC và dùng API đăng nhập HTTPS MailLocal nội bộ. Kiểm tra DNS và chứng chỉ của API từ container. Dịch vụ cần Docker network `maillocal_maillocal_net` và reverse proxy HTTPS cho trình duyệt.

## Database

```bash
pg_dump "$DB_OWNER_DSN" -Fc -n baoqs -f baoqs-before-upgrade.dump
psql "$DB_OWNER_DSN" --single-transaction -v ON_ERROR_STOP=1 -v app_role=baoqs_web \
  -f db.sql -f legacy.sql -f grants.sql -f legacy_grants.sql
```

## Khởi chạy và kiểm tra

```bash
export BAOQS_IMAGE=baoqs-web:20261130-ui-sso
docker compose up -d --pull never
docker compose ps
curl --fail http://127.0.0.1:1494/healthz
```

Mở `/login`, đăng nhập MailLocal, kiểm tra `/report`, `/today`, `/summary`. Khi đủ năm biến SSO, `/healthz` phải trả `sso_ready=true`. Kiểm tra callback Elego và logout.

## Rollback

```bash
export BAOQS_IMAGE=baoqs-web:previous-tested-tag
docker compose up -d --pull never
```

Không rollback schema nếu chưa xác định migration tương thích. Dùng dump đã kiểm thử để khôi phục dữ liệu.
