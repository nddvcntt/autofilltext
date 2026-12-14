# Mục tiêu
Đưa ứng dụng Báo quân số vào thử nghiệm tại https://qs.vcntt.tech. Dùng SSO Elego và danh bạ hiện hành của maillocal trên cùng PostgreSQL, không triển khai thêm dịch vụ CSDL.
Người dùng báo theo 14 đầu mối. Trợ lý kế hoạch được chỉ định của Phòng Tham mưu báo thêm cho Ban Giám đốc. Admin, Phòng Tham mưu và Ban Giám đốc xem ngày, tuần, người ốm/nghỉ và đơn vị chưa báo. Bản test không tự công bố dữ liệu cá nhân hoặc cấp tài khoản demo công khai.


## UI redesign scope
Chuẩn hoá lớp giao diện vận hành, bỏ placeholder và giữ nguyên nghiệp vụ MVC hiện hữu.

## Bổ sung địa điểm, khoảng thời gian vắng và tự động điền các buổi sau (14/12/2026)
- Trong màn báo quân số `/report`, mỗi cán bộ vắng gồm: họ tên, lý do vắng, địa điểm và thời gian (`từ ngày` – `đến ngày`).
- Nếu không chọn thời gian, mặc định từ hôm nay đến hôm nay; nếu chọn nhiều ngày, các buổi báo cáo sau trong khoảng thời gian đó tự động điền sẵn trạng thái vắng (kèm lý do, địa điểm, khoảng ngày) để người báo chỉ cần rà soát hoặc sửa nếu có thay đổi.
