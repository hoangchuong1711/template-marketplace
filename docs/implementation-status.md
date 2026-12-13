# Tiến độ FolioMarket

Cập nhật 13/12/2026. Phân biệt code local đã kiểm thử với tính năng đã xác nhận trên Render. Phát hành phần mới theo [growth-checklist.md](growth-checklist.md).

## Bằng chứng trên staging

Đã xem giao diện bằng phiên đăng nhập của người dùng: đơn FM00403, 149.000 VND, paid, attempt succeeded, thời điểm 13/12/2026 20:12; thư viện có Vertex Studio v1.0 và license 361 đã cấp. Đây là bằng chứng UI, chưa phải đối chiếu độc lập sao kê VNPay. Chưa tải file, kích hoạt license hay xác minh hộp thư của đơn này trong lần kiểm tra.

FM00401 và FM00402 vẫn pending, giữ nguyên. Đơn từ merchant cũ cần đối chiếu riêng, không dùng merchant mới để suy đoán kết quả.

## Đối chiếu yêu cầu

| Hạng mục | Đã có | Còn phải nghiệm thu |
|---|---|---|
| Website TMĐT | Tài khoản, catalog, giỏ, checkout, snapshot đơn, lịch sử attempt, thư viện | Demo đủ vai trò, responsive các màn hình |
| Upload/duyệt | ZIP/ảnh validation, private asset PostgreSQL, tác giả gửi/admin duyệt | Upload gói hoàn chỉnh thật trên staging, tải đúng phiên bản |
| VNPay Sandbox | HMAC, IPN, querydr, chống lặp; FM00403 thành công | Minh chứng callback, lỗi/hủy, đối soát và concurrency PostgreSQL |
| License | Ed25519, domain, verify API, tải có quyền, thu hồi | Kích hoạt/verify/tải qua hai tài khoản trên staging |
| PDF/email | PDF Unicode mới; email sau commit, lưu lỗi/gửi lại, Brevo API | Deploy PDF, tải FM00403, xác nhận email Inbox/Spam |
| Marketing | Affiliate snapshot, lead magnet tải free, UTM 30 ngày | Demo ref → mua, free → paid, cohort đủ thời gian |
| Tracking | Browser page_view/product_view; backend add_to_cart/begin_checkout/purchase/download/activation/affiliate_click | Kiểm tra event mới trên Neon sau deploy |
| Dashboard | Sáu biểu đồ, bộ lọc/drill-down, thêm thống kê traffic/thiết bị | Đối chiếu tổng dữ liệu thật, kiểm tra mobile |
| SEO | Canonical, metadata/Open Graph, JSON-LD, sitemap/robots, noindex trang riêng | Lighthouse, Rich Results/Search Console, ảnh minh chứng |
| Báo cáo/demo | Scope, thiết kế, hướng dẫn kỹ thuật | 8 chương tối thiểu 40 trang, IEEE, video HD, bảng đánh giá thực đo |

## Phần mới trong đợt này

- Hai migration bổ sung chiến dịch, phiên và thiết bị. Dữ liệu cũ giữ nguyên, không suy diễn UTM lịch sử.
- Token trang ký phía server, CSRF, whitelist event, chống trùng, giới hạn tần suất. Client không được ghi purchase hoặc tự gán user/order/is_simulated.
- PDF chỉ cho chủ đơn paid không thuộc seed. Nhúng DejaVu và giấy phép phân phối trong assets/fonts. Đây là xác nhận Sandbox, không phải hóa đơn thuế.
- enrich_demo_traffic bổ sung 180 phiên không mua/360 event có nhãn simulated. Chưa chạy trên Neon.
- Source filter nhận nguồn mới phát sinh. Giữ sáu biểu đồ chính.

## Kiểm chứng local

- 53 test đạt. Django system check không phát hiện lỗi. makemigrations --check --dry-run không thiếu migration.
- Test gồm thanh toán/IPN/chữ ký/quyền, upload, license, attribution qua login, snapshot purchase, CSRF/token/chống giả event, SEO escaping và quyền PDF.
- Trình duyệt local mở trang UTM rồi thêm giỏ. CSDL riêng ghi đúng page_view, product_view, add_to_cart với source=qa, medium=demo, campaign=review, device=desktop. Không ghi nhận lỗi JavaScript trong thao tác này.
- PDF mẫu 14 sản phẩm/14 license: đọc được tên Nguyễn Lê Hoàng Chương, tổng 2.086.000 VND và đủ 14 key. Đã xem trang đầu/cuối, chỉnh ngắt trang để giữ mỗi khối license liền nhau.
- Test dùng SQLite riêng, chưa kiểm thử concurrency PostgreSQL. Local sử dụng một số thư viện Python sẵn trên máy; Render cần cài requirements-deploy.txt đầy đủ.

## Giới hạn

ZIP seed là HTML/CSS tối giản để kiểm tra giao file, không phải toàn bộ thiết kế trong ảnh preview. Cần ít nhất một sản phẩm thật cho demo upload → duyệt → mua → tải.

Traffic dùng JavaScript/session, không phải số người duy nhất. Script blocker và nhiều thiết bị làm số đo khác thực tế. Device suy ra từ User-Agent. Rate limit dùng cache từng process, chưa phân tán. Lọc danh mục không tính event cấp đơn không gắn product. Dữ liệu cũ thiếu session/device không được bịa bổ sung.

Chưa đo Lighthouse, độ trễ, tải đồng thời hoặc kiểm thử bảo mật độc lập. Chưa xác nhận giảng viên tính PDF/Ed25519 local thành dịch vụ hỗ trợ riêng. Chưa đủ cơ sở kết luận đáp ứng toàn bộ PDF trước khi hoàn tất dịch vụ, báo cáo, video và minh chứng.

## Tiếp theo

1. Commit/push, Render build/migrate, kiểm tra PDF/SEO/tracking trên staging.
2. Demo ZIP thật qua hai tài khoản, kiểm tra tải/license/domain/verify/email.
3. Demo Affiliate/lead magnet, đối chiếu Dashboard dữ liệu thật.
4. Đo SEO/hiệu năng/bảo mật, xác nhận cách đếm dịch vụ với giảng viên.
5. Hoàn thiện báo cáo, ảnh minh chứng, video.
