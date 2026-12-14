# Thiết kế: Phân quyền theo viện/ban (01/12/2026)

## Ý định

BaoQS dùng chung danh bạ MailLocal (971 tài khoản). Model cũ dựa trên 14 "đầu mối" (UNIT_IDS) khiến 812/971 người không vào được và quyền xem toàn viện bị gán nhầm. Người vận hành yêu cầu: **ai cũng vào được; mỗi người xem trọn viện/ban trực thuộc của mình; toàn viện chỉ cho Ban Giám đốc, thủ trưởng Phòng Tham mưu và 2 tài khoản chỉ định.**

## Model phân quyền (đã chốt với người vận hành)

**Đăng nhập:** mọi tài khoản hoạt động trong cây đơn vị của Viện (255) đều vào được. Không còn 403 "đơn vị chưa thuộc danh mục".

**Đơn vị cấp Viện (top unit):** đơn vị con trực tiếp của 255, gồm 14 đơn vị hiện hành:
- 6 viện chuyên ngành: 380 CNTT-ĐT, 382 Tên lửa, 384 Tự động hóa, 386 Khí tài, 388 Vật liệu, 390 Nhiệt đới
- 7 ban/cơ quan: 23 Quản lý KHCN, 63 Hậu cần-Kỹ thuật, 64 Tài chính, 67 Tham mưu, 68 Chính trị, 104 Đào tạo, 105 Tạp chí
- 368 Ban Giám đốc

Đơn vị cũ trùng tên (24, 259, 262, 263, 264, 265 — còn 15 người) được **gán về viện mới cùng tên** (24→382, 259→380, 262→386, 263→384, 264→390, 265→388), không sửa dữ liệu MailLocal. Lưu ý: trong danh bạ thật cả 6 đơn vị này đã **khóa** (`is_active=false`) nhưng vẫn còn tài khoản hoạt động, nên việc gộp phải áp dụng cả khi đơn vị legacy bị khóa. Tài khoản `unit_id=NULL` (không thuộc cây) bị chặn ở tầng đăng nhập; muốn dùng phải gán đơn vị trong danh bạ MailLocal.

**Phạm vi xem (mặc định):** người dùng thấy **toàn bộ cây của top unit mình thuộc** (mọi người trong viện thấy trọn viện; mọi người trong phòng/ban thấy trọn phòng/ban, kể cả đơn vị con). Top unit của tài khoản = tổ tiên trực tiếp của 255; tài khoản đứng tên ngay 255 (6 người) chỉ thấy đơn vị 255.

**Xem toàn viện + quyền admin** — chỉ:
1. Tài khoản thuộc Ban Giám đốc (368, 6 người)
2. Thủ trưởng Phòng Tham mưu = các `unit_leader` của "Chỉ huy phòng" (371: lamlh, thanvd, vinhn — cả 3)
3. 2 tài khoản chỉ định: `hoandm` (Đào Minh Hoàn, id 797), `vcnttdt.dond` (Ngô Duy Đô, id 265) — lưu trong `baoqs.admins (is_superadmin=true)`
4. `admin` (id 104) — đã cấp theo yêu cầu trước đó, giữ nguyên trong `baoqs.admins`

Quy tắc 1-2 gắn theo vị trí (đơn vị + role `unit_leader`) để tự áp dụng khi nhân sự thay; quy tắc 3-4 gắn theo người trong `baoqs.admins`.

**Báo cáo:** không đổi cơ chế — mỗi đơn vị báo quân số của chính đơn vị đó; tổng hợp cộng dồn theo cây. Mọi người đều báo được cho đơn vị của mình; nhóm toàn viện báo được mọi đơn vị.

**Giao diện:** trang tổng hợp nhóm theo các top unit **hiện có trong danh mục** (14 đơn vị chính, + UBKT Đảng 333 nếu có, + 255 — không hardcode 14). Nhãn "Tổng hợp toàn viện" chỉ hiện với nhóm toàn viện; người khác thấy "Tổng hợp đơn vị" (trọn viện/ban của họ).

## Phương án đã cân nhắc

1. **Mở rộng UNIT_IDS** (thêm 380-390, giữ cơ chế nhánh cũ) — loại: model "nhánh" gán 67/368 toàn viện cho cả phòng, không khớp yêu cầu; trùng lặp đơn vị cũ lộn xộn.
2. **Xây lại phạm vi theo top unit** (chọn) — khớp đúng lời yêu cầu, đơn giản, không đụng MailLocal.

## Thay đổi kỹ thuật

- `staging/store.py`: bỏ `UNIT_IDS`; thêm top-unit mapping (tổ tiên của 255 + LEGACY_MAP); `_actor`: mọi user hợp lệ, `can_view_summary=True`, `can_view_all` theo 4 điều kiện trên, `report_units=[đơn vị mình]` (superadmin: tất cả); `_scope`: cây top unit (hoặc toàn bộ); `groups` trong `_read_summary` theo 14 top unit.
- `baoqs.admins`: seed 797, 265 (104 đã có).
- `staging/app.py` + templates: nhãn, thông báo quyền.
- Kiểm thử: cập nhật bộ pytest staging theo model mới (login mọi tài khoản, phạm vi theo viện, 4 nhóm toàn viện, nhóm tổng hợp).

## Không làm

- Không sửa dữ liệu MailLocal (chỉ đọc).
- Không đổi luồng SSO, không đổi cơ chế báo cáo/CSRF/phiên.
- Không cho 6 tài khoản đứng tên 255 quyền toàn viện (nếu cần, thêm vào `baoqs.admins`).
