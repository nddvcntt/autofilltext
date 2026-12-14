# Thiết kế
Dịch vụ web Python riêng trong staging/, dùng cùng công nghệ PostgreSQL/SQLAlchemy và OIDC như maillocal. Chỉ đọc các cột danh bạ cần thiết. Ghi báo cáo và chi tiết theo ngày vào schema baoqs. Xác thực lại đơn vị trong mọi yêu cầu. Lưu đơn vị khi báo để bảo toàn lịch sử. Quyền báo thay được cấu hình theo tài khoản chính thức.
Các phạm vi và mã đơn vị lấy từ Documents/SSO-BaoQS.md. Mỗi người có một trạng thái/ngày báo của đơn vị. Thống kê tuần thứ Hai–Chủ nhật, giờ Việt Nam. Chưa báo hiển thị riêng.
Giữ bản MVC và dữ liệu lịch sử để đối soát khi chuyển hệ thống. Tách dữ liệu thử và sản xuất khi đưa vào vận hành.

Giao diện responsive dùng chung cho điện thoại, máy tính bảng và máy tính. URL tài nguyên cùng origin phải hoạt động sau proxy HTTPS. Bảng rộng cuộn trong vùng riêng; các nút chọn vai trò và lưu báo cáo hỗ trợ bàn phím.

Bản mở rộng dành cho toàn Viện Khoa học. Màn hình máy tính kế thừa thanh tiêu đề, menu trái và biểu mẫu của BaoQS Viện CNTT-ĐT. Bản test xác thực tên đăng nhập và mật khẩu riêng của tài khoản mẫu; vai trò do máy chủ xác định.

Quyền báo dùng mã phòng/đơn vị trực tiếp trong danh bạ. Báo cáo của các phòng con được cộng khi xem ở cấp viện. Tài khoản chỉ đọc cây đơn vị của mình; toàn viện giới hạn ở Phòng Tham mưu và Ban Giám đốc. Quyền admin kỹ thuật không cấp quyền đọc quân số. Trợ lý kế hoạch được chỉ định có thêm quyền báo Ban Giám đốc.

Bản dùng chung đọc public.users và public.units ngay trong database maillocal. Xác thực qua API MailLocal, dùng chính mật khẩu hiện hành. Schema baoqs lưu nghiệp vụ và tham chiếu ID người/đơn vị. Bản mẫu là bản thử độc lập trong lịch sử triển khai.

Mục Quân số trong ngày hiển thị các phòng cùng đầu mối, theo ngày hiện tại tại Việt Nam. Quyền mở rộng này chỉ áp dụng cho màn đọc trực ban. Admin BaoQS được gán theo ID MailLocal riêng trong schema baoqs.

Quyền admin tối cao BaoQS gắn theo ID MailLocal trong baoqs.admins, cho phép xem và báo mọi đơn vị đang hoạt động trong 14 đầu mối, cùng quyền quản trị ngày lễ.


## UI system update
Nền sáng ấm, chữ mực đậm, xanh lục quân đội làm màu nhận diện. Sidebar, form và bảng dùng token chung, responsive và hỗ trợ focus bằng bàn phím.

## Địa điểm và thời gian vắng theo khoảng ngày (14/12/2026)
- Bảng `baoqs.entries` lưu thêm `location` (text, mặc định `''`, tối đa 255 ký tự), `absent_from` (`date`) và `absent_to` (`date`) với ràng buộc `absent_to >= absent_from`; trạng thái `present` lưu `location = ''`, `absent_from = NULL`, `absent_to = NULL`.
- Khi lưu báo cáo (`save_report`), khoảng thời gian vắng mặc định là `day..day` nếu bỏ trống và phải thỏa mãn `absent_from <= day <= absent_to`.
- Khi mở `/report` cho ngày chưa nộp báo cáo (`report is None`), `get_report` tra bản ghi gần nhất trước `day` của từng cán bộ trong danh sách: nếu đang vắng (`status != 'present'`) và `absent_from <= day <= absent_to`, tự động điền sẵn trạng thái, địa điểm và khoảng ngày (`carried = True`); nếu ngày trước đó đã sửa về `present` hoặc hết hạn thì không tự động điền.
- Hiển thị địa điểm và khoảng thời gian vắng trên màn `/today` và `/summary`.
- Bổ sung (14/12/2026): trên `/today` và `/summary`, các đầu mối chưa nộp báo cáo ngày vẫn tự động hiển thị số vắng mặc định từ các kỳ nghỉ dài ngày còn hiệu lực (`absent_from <= day <= absent_to`) cho tới hết ngày kết thúc hoặc khi đơn vị cập nhật lại; thứ tự cột lý do: `Công tác | Đi học | Phép | Ốm | Nghỉ chờ | Thai sản`; thu hẹp cột `Đơn vị`.
