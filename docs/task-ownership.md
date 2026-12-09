# Phân công phụ trách chức năng

Tài liệu này xác định người phụ trách chính cho từng phần việc trong phạm vi của `docs/scope.md`. Người phụ trách chịu trách nhiệm hoàn thiện luồng của mình, gồm xử lý backend, giao diện liên quan và kiểm tra các trường hợp quan trọng. Phân công không thể hiện trạng thái đã hoàn thành.

| Người | Phần phụ trách | Công việc cụ thể |
|---|---|---|
| **SV1(Long Tứ) — Tài khoản, đơn hàng và thanh toán** | Luồng người mua và giao dịch | Đăng ký, đăng nhập, phân quyền tài khoản; giỏ hàng; checkout và snapshot đơn/giá/khoản chia; tích hợp VNPay Sandbox, xác minh kết quả ở backend, xử lý callback lặp, đối soát và trạng thái đơn; lịch sử đơn; PDF xác nhận giao dịch và email giao dịch. |
| **SV2(hoàng Chương) — Sản phẩm số và license** | Vòng đời sản phẩm từ tác giả đến người mua | Catalog, tìm kiếm/lọc và trang chi tiết; tác giả tạo/sửa phiên bản; upload, kiểm tra an toàn ZIP/ảnh và kiểm duyệt; lưu file riêng tư; thư viện và tải file miễn phí/trả phí đúng quyền; cấp và ký license, kích hoạt domain, API kiểm tra và thu hồi license. |
| **SV3(Trần MLuân)— Marketing, tracking và phân tích** | Nguồn truy cập và hiệu quả kinh doanh | SEO; Affiliate, UTM và attribution; ghi nhận sự kiện hành vi; lead magnet và đo chuyển đổi từ miễn phí sang trả phí; dữ liệu mô phỏng/seed và truy vấn phân tích; doanh số tác giả, hoa hồng Affiliate; Dashboard tương tác, bộ lọc, drill-down và giám sát an toàn vận hành. |

## Ranh giới phối hợp

| Việc liên quan nhiều người | Người phụ trách chính và điểm bàn giao |
|---|---|
| Thanh toán thành công và cấp license | SV1 xác minh thanh toán, hoàn tất đơn và gọi nghiệp vụ cấp quyền; SV2 cung cấp nghiệp vụ cấp/ký license. Cả hai kiểm tra trường hợp callback lặp và lỗi cấp quyền. |
| Affiliate và chia tiền | SV3 xác định Affiliate hợp lệ và quy tắc khoản chia; SV1 dùng kết quả để lưu snapshot tại checkout. |
| Sự kiện từ các thao tác nghiệp vụ | SV3 xác định cách ghi và dữ liệu sự kiện; SV1 ghi sự kiện giỏ, checkout, purchase; SV2 ghi sự kiện tải file và kích hoạt license tại luồng tương ứng. |
| Tải tài nguyên miễn phí | SV2 xử lý đăng nhập, quyền tải và giao file; SV3 xử lý attribution, ghi nhận sự kiện và đo chuyển đổi. |
| Bảo mật và nhật ký | Mỗi người kiểm tra quyền, dữ liệu đầu vào và ghi nhật ký cho chức năng mình phụ trách; SV1 điều phối cơ chế xác thực và phân quyền chung; SV3 tổng hợp dữ liệu giám sát trên Dashboard. |
| Dữ liệu dùng chung | Mỗi người phụ trách model và quy tắc dữ liệu của phần mình; cùng thống nhất quan hệ và ràng buộc tại các điểm bàn giao trước khi thay đổi schema. |
