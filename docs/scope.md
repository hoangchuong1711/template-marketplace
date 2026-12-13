# Phạm vi dự án

## Định nghĩa hệ thống

Sàn bán template website HTML/CSS/JavaScript có sẵn, hỗ trợ nhiều tác giả. Người mua nhận quyền sử dụng không độc quyền cho một dự án, file ZIP và license có chữ ký số. Đây là đồ án học tập, không phải hệ thống thương mại vận hành thực tế.

Nguồn yêu cầu là đề ECOM430984 và phần trao đổi chuẩn bị dự án trong file text người dùng cung cấp. Các lựa chọn bên dưới là quyết định của dự án được bổ sung để có thể bắt đầu code; không phải tất cả đều là quy định nguyên văn của giảng viên.

| Thành phần | Quyết định |
|---|---|
| Mô hình | B2C marketplace; giả định tác giả là bên kinh doanh, khách là cá nhân |
| Người dùng | Khách vãng lai, người mua, tác giả, Affiliate, quản trị viên |
| Sản phẩm | Template tĩnh, ZIP, ảnh xem trước, mô tả, danh mục, phiên bản, demo do tác giả cung cấp |
| Giá trị | Tìm template → mua quyền sử dụng → nhận file/license → tải lại và kiểm tra license |
| Tiếp thị | SEO trang sản phẩm, Affiliate, lead magnet, UTM và event tracking |
| Phân tích | Doanh thu và phân chia tiền, traffic, lượt tải, kích hoạt, chuyển đổi free → paid, lỗi vận hành |

## Đối chiếu yêu cầu môn học

| Mã | Yêu cầu | Cách đáp ứng và giới hạn | Nghiệm thu |
|---|---|---|---|
| R01 | Mô hình và chuỗi giá trị | Bảng định nghĩa trên, luồng đầu–cuối và quy tắc nghiệp vụ | A01 |
| R02 | Dữ liệu có cấu trúc và đủ lớn | ERD; mục tiêu 60 sản phẩm, 400 đơn trong 6 tháng; seed có kịch bản và event thật | A02 |
| R03 | Web TMĐT đầy đủ | Tài khoản, tìm kiếm, lọc danh mục/giá/miễn phí, giỏ, checkout, đơn, quản trị và responsive | A03–A05 |
| R04 | Đặc thù tài sản số | Upload ZIP, kiểm tra định dạng, kiểm duyệt, phiên bản, tải có quyền | A06 |
| R05 | Thanh toán và dịch vụ hỗ trợ | VNPay Sandbox, ký số license/API, chứng từ PDF, email giao dịch | A07–A10 |
| R06 | Bảo mật thực tế | Hash mật khẩu, session, quyền backend, CSRF/XSS/SQLi, xác minh thanh toán và audit | A11 |
| R07 | Tiếp thị và SEO | Affiliate và lead magnet là hai cơ chế chính; UTM, metadata, sitemap, robots, JSON-LD | A12–A14 |
| R08 | Dashboard tương tác | Sáu biểu đồ, lọc động, drill-down, tooltip, phần giám sát vận hành | A15 |
| R09 | Báo cáo khoa học | 8 chương, tối thiểu 40 trang, sơ đồ, ảnh và nguồn IEEE | A16 |
| R10 | Demo và đánh giá | Demo thật đầu–cuối, video HD dự phòng, bảng kết quả thực đo | A17 |

60 sản phẩm và 400 đơn là mục tiêu nhóm chọn theo mức khuyến khích trong đề. Không coi chúng là số tối thiểu nguyên văn của môn học. Các yêu cầu bảo mật và demo không được bỏ vì lý do đồ án.

## Chức năng trong phạm vi

- Đăng ký người mua, đăng nhập/đăng xuất; admin cấp quyền tác giả và Affiliate.
- Tác giả tạo/sửa template, upload ZIP và ảnh, gửi duyệt, xem doanh số của mình. Admin quản lý danh mục, tài khoản/quyền và duyệt hoặc từ chối phiên bản.
- Catalog, chi tiết, link demo ngoài, giỏ mỗi sản phẩm một dòng; checkout, thanh toán sandbox, lịch sử đơn.
- Thư viện đã mua, tải phiên bản đã mua, license một domain, kích hoạt và API kiểm tra mẫu.
- Affiliate có link, click, đơn chuyển đổi và hoa hồng; tài nguyên miễn phí yêu cầu đăng nhập để tải và đo chuyển đổi.
- PDF xác nhận giao dịch có mã đơn và thông tin license; email xác nhận đơn đã thanh toán.
- SEO, tracking thật và lịch sử mô phỏng; Dashboard admin có sáu biểu đồ theo design.

### Dịch vụ hỗ trợ dự kiến

1. VNPay Sandbox: tạo giao dịch, nhận và xác minh thông báo backend.
2. Chữ ký số license bằng thư viện mật mã và API kiểm tra mẫu.
3. Chứng từ PDF: tải xác nhận giao dịch đã trả tiền; đây không phải hóa đơn thuế hợp pháp.
4. Brevo API: gửi email giao dịch trên Render, kiểm tra email đến hộp thư thật. SMTP là cấu hình thay thế cho môi trường hỗ trợ.

Đây là phương án triển khai bốn tích hợp, **chưa phải xác nhận của giảng viên về cách đếm dịch vụ**. Cần xác nhận sớm liệu ký số và PDF có được tính riêng, Brevo SMTP có đáp ứng tiêu chí hay không. Nếu cần thay một dịch vụ, cập nhật phạm vi trước khi code dịch vụ thay thế; không tự thêm bản đồ/AI không phục vụ nghiệp vụ.

## Ngoài phạm vi

Không bán hosting/domain, thiết kế thuê, trình kéo thả, subscription, chat, đánh giá sản phẩm, voucher/flash sale, AI gợi ý, vận chuyển, tồn kho vật lý hoặc đa tiền tệ. Không chạy ZIP của tác giả trên server để tạo preview. Không tự động chuyển tiền cho tác giả/Affiliate. Không làm quy trình hoàn tiền; đơn đã trả tiền không được hủy. Không tuyên bố chống sao chép tuyệt đối hay quét virus toàn diện.

## Lộ trình triển khai

Các bước dưới đây là kế hoạch ban đầu. Xem [tiến độ hiện tại](implementation-status.md) để phân biệt phần đã triển khai và phần chờ nghiệm thu.

| Bước | Công việc | Điều kiện xong |
|---|---|---|
| 1 | Khởi tạo Django, cấu hình môi trường, schema ban đầu, tài khoản/quyền | Đăng nhập, phân quyền chạy được; README có lệnh thật; A03/A11 liên quan đạt |
| 2 | Tác giả, upload, kiểm duyệt, catalog và giao diện responsive | A04/A06; khách không thấy bản chưa duyệt |
| 3 | Giỏ, snapshot đơn, VNPay Sandbox, xử lý callback lặp | A05/A07; có bằng chứng giao dịch sandbox thật |
| 4 | License, tải riêng tư, API kiểm tra, PDF và email | A08–A10; email lỗi không làm mất quyền mua |
| 5 | Affiliate, lead magnet, SEO và tracking | A12–A14; attribution đi xuyên suốt đơn |
| 6 | Seed sáu tháng, truy vấn và Dashboard | A02/A15; số tổng khớp CSDL |
| 7 | Kiểm thử toàn luồng, đo SEO/hiệu năng, báo cáo và video | A01–A17 có kết quả và minh chứng |

Ưu tiên xác nhận tài khoản sandbox và tiêu chí dịch vụ ngay từ bước 1. Nếu thiếu credential, chỉ kiểm thử nội bộ phần tích hợp và ghi rõ chưa nghiệm thu; không thay kết quả sandbox bằng nút “thanh toán thành công”.
