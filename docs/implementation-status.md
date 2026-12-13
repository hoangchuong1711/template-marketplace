> Cập nhật 13/12/2026: đã bổ sung code luồng upload/duyệt, checkout VNPay, IPN/đối soát, ký/kích hoạt license, tải ZIP và email xác nhận. Xem [hướng dẫn kiểm tra](vnpay-sandbox.md). Chưa nghiệm thu giao dịch Sandbox thật của bản code mới. Phần bên dưới lưu kết quả giai đoạn trước, không dùng làm trạng thái mới nhất.

# Trạng thái triển khai giai đoạn đầu

Cập nhật 05/12/2026. Windows, Python 3.13.0, Django 5.2.20, SQLite. Đây là bản nền tảng và giao diện local, **chưa hoàn thành A01–A17**. Không có giao dịch VNPay, email SMTP, ZIP tải thật, license ký hoặc PDF được nghiệm thu. Báo cáo môn học và video chưa thuộc lần bàn giao này.

## Đối chiếu màn hình

| Mã | Giao diện và backend đang có | Seed / chờ cấu hình / còn thiếu code |
|---|---|---|
| S01 | Trang chủ: hero gọn, tìm kiếm, sáu danh mục, sản phẩm, tài nguyên miễn phí; đọc database | 60 sản phẩm và preview SVG tự thiết kế |
| S02 | Tìm kiếm, lọc danh mục/khoảng giá/free/paid, sắp xếp, 12 sản phẩm/trang; lỗi lọc và trạng thái trống | Chỉ current version approved thuộc đúng product và đang bán được công khai |
| S03 | Ảnh, mô tả escaped, tác giả, phiên bản, giá VND, điều khoản và thêm giỏ | Seed chưa có ZIP/demo HTTPS thật; nút tải/demo vô hiệu hóa có giải thích; ngừng bán hiện 404 |
| S04 | Catalog miễn phí dùng database và bộ lọc | Download miễn phí và ghi event chưa có; không thêm giỏ/checkout |
| S05 | Đăng ký bằng email, email unique không phân biệt hoa thường, hash password, login theo email, safe next, logout POST, CSRF | Group tác giả/Affiliate do admin cấp; throttle login local 10 lần/5 phút; chưa hoàn thiện throttle toàn hệ thống |
| S06 | Giỏ session mỗi sản phẩm một dòng, thêm/xóa/tổng theo server, chặn free/tự mua/bản không công khai; xác nhận cập nhật giỏ khi giá/bản đổi | Không lưu tổng tiền client |
| S07 | Checkout có tổng, phiên bản, điều khoản và thông báo chưa khả dụng; yêu cầu login, kiểm tra giỏ lại | POST trả 503, không tạo đơn. VNPay cần cả credential **và mã tích hợp**, không chỉ điền `.env` |
| S08 | Trang kết quả lấy trạng thái của đơn từ database và kiểm tra chủ đơn | Seed paid/cancelled/expired; pending được test. Không có return/IPN thật, không nhận paid từ query |
| S09 | Danh sách/chi tiết đơn, dòng snapshot, lịch sử attempt, nhãn mô phỏng | PDF, retry/hủy/đối soát vô hiệu hóa; không sửa paid bằng admin |
| S10 | Thư viện theo chủ đơn paid, ảnh, phiên bản, license, nhãn mô phỏng, nội dung revoked nếu có | Không cấp file thật từ seed; download trả phí chưa có |
| S11 | Key, trạng thái, domain, ngày cấp, form và nút kích hoạt/verify/payload bị khóa có lý do | Chưa có ký số, payload, chuẩn hóa/kích hoạt domain, API, thu hồi có audit |
| S12 | Danh sách sản phẩm/phiên bản, tạo sản phẩm/bản nháp, sửa draft/rejected, giữ bản approved cũ; quyền tác giả/ownership backend | Upload ZIP/ảnh, gửi duyệt, duyệt/từ chối/ngừng bán qua luồng tác giả chưa có. Trường upload bị khóa rõ ràng |
| S13 | Bảng doanh số, tiền tác giả 70%, đơn paid distinct, lọc ngày/danh mục/kênh/loại dữ liệu | Truy vấn đúng tác giả; lịch sử từ seed, không chi tiền thật |
| S14 | Mã, chọn template, tạo/copy link, tổng click/chuyển đổi/hoa hồng, bảng không lộ email buyer | Ghi click thật, khử trùng 30 phút; lưu ref cuối và thời điểm vào session. Chưa hoàn thiện UTM, hết hạn 30 ngày và snapshot ref khi checkout |
| S15 | Django Admin quản lý tài khoản/quyền, danh mục, sản phẩm, xem phiên bản và nghiệp vụ; đơn/license/attempt/audit chỉ đọc | Bản approved chỉ đọc. Chưa mở duyệt vì chưa có validation upload. Chưa có EmailDelivery, gửi lại email, thu hồi license |
| S16 | Sáu Chart.js từ database, bộ lọc chung, KPI, bảng thay thế, chọn tháng/kênh/sản phẩm/ngày, bảng chi tiết và audit | Endpoint JSON có kiểm tra staff. Tính toán phù hợp seed local, dùng ORM và vòng lặp Python, chưa tối ưu dữ liệu lớn; chưa có cập nhật bất đồng bộ |

## Dữ liệu và cách tính

- 60 sản phẩm: 48 trả phí, 12 miễn phí; sáu danh mục, ba tác giả. Có thêm sáu phiên bản draft/pending_review/rejected bên cạnh bản approved đang bán.
- 400 đơn: 300 paid, 60 cancelled, 40 expired; một hoặc hai dòng/đơn, attempt thành công/thất bại/retry; 360 license, lịch sử tải/kích hoạt, click, event và audit mô phỏng.
- Seed mặc định sáu tháng lịch hoàn chỉnh trước tháng chạy. Lần chạy này: 01/06/2026–30/11/2026. Hỗ trợ `--end-date` là ngày cuối một tháng đã hoàn tất.
- Dữ liệu nghiệp vụ seed có `is_simulated`; request thật ghi click/audit không dùng cờ từ client. Tài khoản `empty@folio.test` phục vụ trạng thái trống. Các tài khoản lịch sử phụ có mật khẩu unusable.
- Marker dataset chặn seed lặp; xung đột định danh demo làm command dừng; không xóa/ghi đè dữ liệu thật. Preview seed là SVG do mã trong `analytics/previews.py` tự tạo; không phải upload SVG của tác giả.
- Tổng doanh số paid mô phỏng đã đối chiếu: **104.290.000 VND**, phần sàn **27.729.000 VND**. Tính trên dòng snapshot, không join attempt để cộng tiền. Đếm distinct order trong bộ lọc.
- Cohort tìm lần tải free đầu tiên theo user trong loại dữ liệu đang chọn trước khi lọc ngày/danh mục/kênh; chỉ người đủ 30 ngày vào mẫu số; một user tối đa một chuyển đổi trong cửa sổ. Loại dữ liệu simulated/real quyết định tập dữ liệu báo cáo. Chưa đủ tuổi được tách riêng.
- Tỷ lệ lỗi = failed / (failed + succeeded), lọc resolved_at. Audit chỉ áp ngày và loại dữ liệu. Chart có bảng thay thế, null mẫu số không hiển thị như 0%.
- Seed chưa mô phỏng đầy đủ mọi event tải/kích hoạt, traffic không mua, revoked hoặc cohort chưa đủ tuổi; không xem A02/A13 hoàn tất chỉ vì đủ số sản phẩm/đơn.

## Kiểm tra đã chạy

| Kiểm tra | Kết quả thực tế |
|---|---|
| Tạo venv, cài requirements | Thành công, bản khóa trong requirements.txt |
| `manage.py migrate` | Thành công tất cả migrations |
| `manage.py check` | Không phát hiện vấn đề |
| `manage.py makemigrations --check --dry-run` | No changes detected |
| `manage.py test` | 20 test đạt; đăng ký/login/logout/throttle/CSRF, sai quyền, dữ liệu người khác, escaping, lọc lỗi/trống, giỏ, giá đổi, thiếu tích hợp, nháp và biểu đồ |
| `seed_demo` lần đầu/lần hai | Tạo 60/400; lần hai dừng với “Dataset already exists. No changes made.” |
| `scripts/verify_local.py` | 95 lượt render trang thành công, asset local tồn tại, không link `#`; kiểm tra tổng đơn, license chỉ ở paid, thứ tự thời gian và không future event; tổng Dashboard khớp đơn |
| Chrome thực tế | Đã mở local; xem trang chủ desktop và 375px; menu 375px mở được; xem catalog 375/768/1440px, preview hiển thị, bố cục 1/2/3 cột, không thấy tràn ngang trong vùng kiểm tra; login admin và thấy Dashboard/biểu đồ tại 1440px |

Trình điều khiển tab báo browser host unavailable, nên đã kiểm tra bằng Chrome UI. Chưa kiểm tra **toàn bộ** S01–S16 ở cả ba kích thước; Dashboard 375/768px, bảng cuộn trên mobile, mọi focus bàn phím, copy clipboard, tương phản định lượng và các trang lỗi 403/500 trực quan còn cần kiểm tra. 404 production đã kiểm tra response qua Django client. Không có Lighthouse, đo độ trễ 20 lần, test concurrency thanh toán hoặc kiểm thử SMTP/VNPay/ZIP/PDF/ký số. Không dùng render test thay cho kiểm tra hình ảnh.

## Việc cần làm tiếp

1. Hoàn tất kiểm tra giao diện các màn hình còn lại, đặc biệt Dashboard mobile và bảng dài; thu minh chứng ảnh.
2. ZIP/ảnh validation đúng design, private storage và admin duyệt với audit, kiểm tra approved bất biến trong tất cả đường ghi; giao file có quyền.
3. Checkout snapshot/token/idempotency, VNPay Sandbox return/IPN/đối soát và test lỗi/lặp/đồng thời; không có nút paid thủ công.
4. Ed25519, domain, API verify/thu hồi; PDF Unicode; EmailDelivery và SMTP sau commit, gửi lại.
5. Attribution UTM/ref đầy đủ, tracking whitelist/idempotency/throttle; bổ sung seed cho các trường hợp còn thiếu; SEO canonical/OG/JSON-LD/sitemap/robots.
6. Kiểm chứng các ca A01–A15 còn lại; xác nhận cách tính bốn dịch vụ với giảng viên. A16–A17 thực hiện ở giai đoạn báo cáo/video riêng.

Xem [setup-services.md](setup-services.md) để phân biệt cấu hình đã dùng và biến dự phòng. Đừng triển khai công khai bản demo này trước khi hoàn thiện các luồng và cấu hình production.
