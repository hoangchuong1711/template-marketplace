# Kiểm tra luồng VNPay Sandbox

Cập nhật 13/12/2026. Tứ phụ trách giao dịch/email. Chương phụ trách ZIP/license và cấu hình chung.

## Trạng thái code

Đã nối checkout → đơn pending → URL VNPay → IPN/đối soát → paid → license Ed25519 → tải ZIP và kích hoạt domain. Return không cập nhật paid. Callback lặp không cấp thêm quyền/purchase. Email chạy sau transaction, lỗi email không mất đơn/license.

Có upload ZIP/ảnh, gửi duyệt và admin duyệt/từ chối. ZIP và ảnh đã xử lý lưu trong bảng VersionAsset ở PostgreSQL để tồn tại qua deploy Render Free. Giới hạn ZIP demo 5 MiB/file, 2.000 mục, tối đa 200 MiB giải nén. Đây là phương án cho đồ án nhỏ, cần theo dõi dung lượng Neon và chuyển sang object storage khi mở rộng. Không phải dịch vụ quét virus.

Migration bổ sung ZIP HTML/CSS tối giản tự tạo cho các phiên bản seed đã duyệt. Không chuyển đơn/license mô phỏng thành quyền thật. Gói này dùng để kiểm tra giao file, không khớp đầy đủ ảnh minh họa catalog. Muốn demo sản phẩm hoàn chỉnh, tác giả upload ZIP thật và admin duyệt.

## Cấu hình trước khi test

1. Cài `pip install -r requirements-deploy.txt`.
2. Chạy `python scripts/init_license.py` một lần. Script thêm LICENSE_PRIVATE_KEY_BASE64 và LICENSE_KEY_ID vào .env đã được Git ignore. Không in private key. Nếu đã có cấu hình khóa, script giữ nguyên.
3. Copy hai biến trên từ .env local vào Render Environment. Giữ cùng một khóa qua các lần deploy; không tạo khóa mới mỗi lần start. Đổi khóa hiện tại sẽ khiến license cũ không còn xác minh được. Chưa có quy trình xoay nhiều khóa.
4. Giữ VNPAY_TMN_CODE, VNPAY_HASH_SECRET đã được cấp. Không gửi secret lên chat/Git. Kiểm tra VNPAY_PAYMENT_URL và VNPAY_QUERY_URL theo email Sandbox được cấp; code chỉ chấp nhận host sandbox.vnpayment.vn hoặc pay.vnpaytest.vn, HTTPS.
5. PUBLIC_BASE_URL=https://foliomarket-staging.onrender.com
6. VNPAY_RETURN_URL=https://foliomarket-staging.onrender.com/payments/vnpay/return/
7. VNPAY_IPN_URL=https://foliomarket-staging.onrender.com/payments/vnpay/ipn/
8. Cập nhật IPN trong tài khoản VNPay. Biến VNPAY_IPN_URL chỉ ghi cấu hình của dự án, không tự đăng ký URL với VNPay.
9. VNPAY_EXPIRE_MINUTES=15 là thời hạn lựa chọn cho URL thanh toán demo. vnp_CreateDate/vnp_ExpireDate dùng GMT+7. Hết hạn URL không tự kết luận giao dịch thất bại.
10. EMAIL_BACKEND=accounts.email_backend.BrevoEmailBackend, BREVO_API_KEY và DEFAULT_FROM_EMAIL hợp lệ để nhận email thật.

Render Build Command:

```sh
pip install -r requirements-deploy.txt && python manage.py collectstatic --noinput
```

Render Start Command:

```sh
python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
```

Chờ deploy thành công. Mở IPN không kèm tham số trả HTTP 200, RspCode 97 khi đã có merchant, 99 khi chưa có merchant. Đây là hành vi đúng, không phải bằng chứng đã xử lý giao dịch thật.

## Test trên website

1. Đăng nhập bằng tài khoản người mua; không dùng tài khoản tác giả mua sản phẩm chính mình.
2. Thêm template vào giỏ → checkout → đồng ý điều khoản → Thanh toán qua VNPay Sandbox.
3. Dùng thông tin thẻ thử từ tài liệu hoặc email VNPay hiện hành. Không nhập thẻ thật.
4. Sau thanh toán, Return đưa về trang đơn. Nếu IPN chưa tới, trạng thái vẫn pending. Bấm Kiểm tra kết quả VNPay để đối soát. Mỗi attempt chỉ truy vấn lại sau 5 phút.
5. Khi đơn paid, mở thư viện → tải ZIP → mở index.html trong file tải được.
6. Mở license, kích hoạt localhost hoặc example.com. Kích hoạt lại cùng domain không tăng event; domain khác bị từ chối.
7. Tải license JSON để có payload, chữ ký Ed25519 và public key. API POST /api/licenses/verify/ nhận JSON {"license":"UUID", "domain":"localhost"}, trả valid và ID sản phẩm/phiên bản, không trả email.
8. Kiểm tra email xác nhận. Nếu lỗi, admin xem Email deliveries và chọn gửi lại; hoặc chạy `python manage.py send_order_emails`.
9. Dashboard chọn dữ liệu thực và khoảng ngày chứa hôm test. Giao dịch Sandbox mới có is_simulated=False dù mua sản phẩm seed.

## Test lỗi cần nghiệm thu trên Sandbox

- Hủy tại VNPay: chỉ cho thử lại khi backend nhận thất bại xác định. Nút thanh toán lại tái dùng attempt pending, không tạo attempt mới vì timeout.
- Mất IPN: đối soát phản hồi có chữ ký rồi dùng chung luồng hoàn tất đơn.
- Đơn pending chưa có kết quả rõ: không hủy cưỡng bức, không sửa paid bằng Admin.
- Callback sai chữ ký/số tiền không cấp license; callback lặp không tăng doanh thu/purchase/license.
- Người khác không tải được ZIP/license; license thu hồi không tải/kích hoạt/xác minh được.
- Lỗi email không rollback paid. Việc gửi lại có thể trùng email nếu nhà cung cấp đã nhận nhưng kết nối đứt trước khi ghi sent.

## Kiểm chứng và phần tiếp theo

42 test tự động đã đạt, migration không còn thay đổi chưa tạo. Test dùng SQLite tạm, credential giả, khóa Ed25519 thử và mock phản hồi VNPay. Không dùng giao dịch mock để tuyên bố đã nghiệm thu Sandbox. Chưa kiểm tra cạnh tranh trên PostgreSQL, callback VNPay thật hoặc email thực của bản code này.

PDF chứng từ chưa triển khai. Chưa có job đối soát/expire tự động; các trạng thái không xác định giữ pending để tránh trả tiền hai lần. API license có giới hạn theo IP trong cache của từng process, không phải rate limit phân tán. Tracking đầy đủ, SEO, các tiêu chí báo cáo/video và nghiệm thu toàn bộ PDF vẫn thuộc bước sau.

Tài liệu giao thức chính thức:
- https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html
- https://sandbox.vnpayment.vn/apis/docs/truy-van-hoan-tien/querydr%26refund.html
- https://sandbox.vnpayment.vn/apis/docs/bang-ma-loi/

## Commit theo phần việc

Chạy `./scripts/commit-payment-flow.ps1` trong PowerShell sau khi xem diff. Script tạo commit giao dịch/email tên Tứ, commit sản phẩm/license và tích hợp chung tên Chương, rồi push nhánh hiện tại. Hai commit phụ thuộc nhau và chỉ push sau khi cả hai hoàn tất. Script không stage .env hoặc file ngoài danh sách. Phần seed trong đợt này chỉ bổ sung gói file demo cho sản phẩm, thuộc Chương, chưa phải triển khai tracking/SEO của Luân.
