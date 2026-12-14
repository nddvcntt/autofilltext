# Thiết kế: Form quân số trong ngày kiểu hệ thống cũ (01/12/2026)

## Ý định

Người vận hành yêu cầu: khi đăng nhập các tài khoản thuộc viện/ban (tài khoản cấp đơn vị,
không phải tài khoản toàn viện), form "quân số trong ngày" phải hiển thị đúng kiểu form
"Quản số trong ngày" của hệ thống cũ (ảnh tham chiếu: trang `QuanSoTrongNgay/Index`):
một bảng phẳng mỗi phòng một dòng, có cột **Người báo**, hàng tổng màu xanh mang tên viện,
và section **"Quản số vắng chi tiết"** liệt kê tên người theo phòng × lý do. Không có
nút "Chấp nhận" (đã xác nhận với người vận hành).

## Phạm vi

**Đổi form** — tài khoản cấp đơn vị (mọi top unit: 6 viện + các ban/cơ quan; tức actor
`can_view_summary` nhưng KHÔNG `can_view_all`), ở view **Trong ngày**:
- Trang `/summary` (kỳ `day` — mặc định sau đăng nhập)
- Trang `/today` (Quân số trong ngày)

**Giữ nguyên** —
- Tài khoản toàn viện (`can_view_all`: admin, BGD 368, `unit_leader` 371, các
  `is_superadmin`): layout hiện tại, mỗi đầu mối (top unit) một dòng ở bảng tổng hợp.
- Các kỳ Tuần / Tháng / Khoảng thời gian: layout hiện tại (form mới chỉ hợp với 1 ngày).
- Toàn bộ luồng báo cáo, phân quyền, dữ liệu: không đổi.

## Cấu trúc form (khớp ảnh tham chiếu)

### Bảng chính — 1 bảng phẳng, mỗi phòng một dòng

| Phòng | Tổng | Có mặt | Vắng | Phép | Ốm | Công tác | Đi học | Không lý do | Người báo |

- Header 2 tầng như ảnh: "Quản số" đè (Tổng, Có mặt, Vắng); "Lý do vắng mặt" đè 5 cột lý do.
- Hàng = các đơn vị trong phạm vi (cần báo cáo — có cán bộ trực thuộc), thứ tự danh mục.
  Người xem cả viện/ban của mình thấy đủ phòng của viện đó (kể cả phòng legacy đã gộp,
  ví dụ 259 trong phạm vi 380).
- **Tổng** = quân số biên chế của phòng (số cán bộ hoạt động trong danh mục), hiển thị
  cả khi phòng chưa báo cáo. (Quyết định của tôi — ảnh tham chiếu mọi phòng đều có số;
  hiển thị biên chế giúp thấy ngay phòng nào thiếu báo.)
- Các cột còn lại lấy từ báo cáo của ngày; phòng chưa báo cáo hiện "—" (trừ cột Tổng).
- **Người báo** = `reporter_name` trong `baoqs.reports` (đã có sẵn); phòng chưa báo cáo
  hiện "Chưa báo".
- **Hàng tổng màu xanh**: nhãn = tên top unit (vd "Viện CNTT-ĐT") — nếu đang lọc một đơn
  vị con thì nhãn là tên đơn vị đã lọc — cộng dồn cả 8 cột số.
- Giữ nguyên: tiêu đề trang, bộ lọc (kỳ/ngày/đơn vị/cán bộ), các thẻ metric, section
  "Ốm, nghỉ theo đơn vị", "Thống kê từng cán bộ".

### Section "Quản số vắng chi tiết" (thay cho "Chi tiết vắng mặt" ở view trong ngày)

| Phòng | Phép | Ôm | Công tác | Đi học | Không lý do |

- Chỉ hiện các phòng **có người vắng** (khớp ảnh tham chiếu); ô = tên cán bộ vắng vì lý
  do đó, tách bằng "; " (dữ liệu: `baoqs.entries` trạng thái khác `present`, đã có sẵn
  tên + đơn vị).
- Ở tài khoản toàn viện và các kỳ khác: section "Chi tiết vắng mặt" phẳng hiện tại giữ
  nguyên.

## Dữ liệu

Không đổi schema. Mọi thứ cần đã có:
- `baoqs.reports.reporter_name` (người báo) — đã được ghi khi lưu báo cáo.
- `baoqs.entries` (tên, đơn vị, trạng thái) — cho grid vắng chi tiết.
- Số biên chế theo đơn vị — truy vấn `public.users` (hàm `_direct_counts` hiện có trong
  `store.py`) — cần thêm vào context render (1 trường `roster_size` cho mỗi dòng đơn vị
  trong `summary_context` của `app.py`).

## File thay đổi

- `staging/templates/summary.html` — form mới cho tài khoản cấp đơn vị ở kỳ ngày.
- `staging/templates/today.html` — form mới cho tài khoản cấp đơn vị.
- `staging/app.py` — `summary_context`: thêm `roster_size` vào mỗi dòng đơn vị.
- `staging/static/summary.css` — header 2 tầng, hàng tổng nổi bật, grid vắng chi tiết.
  **Giữ nguyên bảng màu/giao diện hiện có của app, chỉ khớp cấu trúc với ảnh tham chiếu**
  (quyết định của người vận hành 01/12/2026).
- `staging/test_auth.py` (hoặc file test app phù hợp) — test render.

## Tiêu chí chấp nhận (quan sát được)

1. Đăng nhập tài khoản cấp đơn vị (vd `vcnttdt.quyendt`) → `/summary` (kỳ ngày): bảng
   phẳng mỗi phòng của Viện CNTT-ĐT một dòng, có cột "Người báo" (tên người đã báo /
   "Chưa báo"), hàng tổng xanh "Viện CNTT-ĐT" cộng đúng; section "Quản số vắng chi tiết"
   hiện tên theo phòng × lý do. `/today` cùng form.
2. Đăng nhập tài khoản toàn viện (vd `admin`) → `/summary` không đổi: bảng tổng hợp mỗi
   đầu mối một dòng như hiện tại; section "Chi tiết vắng mặt" phẳng giữ nguyên.
3. Chọn kỳ Tuần/Tháng/Khoảng → layout hiện tại, không đổi (cả hai loại tài khoản).
4. Phòng chưa báo cáo: cột Tổng = biên chế, các cột số "—", Người báo = "Chưa báo";
   hàng tổng chỉ cộng các phòng đã báo.
5. Toàn bộ suite pytest hiện có vẫn đạt + test render mới đạt; xác minh trình duyệt với
   tài khoản thật trên `.224`.

## Ghi chú

**Đã chốt với người vận hành (01/12/2026):**
- Không có nút "Chấp nhận".
- Tài khoản toàn viện giữ layout hiện tại (mỗi đầu mối một dòng, không xếp chồng form).
- Chỉ đổi form cho tài khoản cấp viện/ban, ở view trong ngày.
- Giữ nguyên bảng màu hiện tại của app, chỉ khớp cấu trúc với ảnh tham chiếu.
- Grid "Quản số vắng chi tiết" chỉ liệt kê phòng có người vắng (như ảnh tham chiếu).

**Quyết định của tôi (không ảnh hưởng quyền/dữ liệu, có thể chỉnh):**
- "Tổng" của phòng chưa báo cáo hiển thị số biên chế (thay vì "—").
- Form mới áp dụng cả `/today` (không chỉ `/summary` kỳ ngày).
