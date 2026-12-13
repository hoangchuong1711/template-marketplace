# Cấu hình dịch vụ FolioMarket

> Cập nhật 13/12/2026: các phần "chưa triển khai" phía dưới là ghi chú lịch sử. Render dùng Brevo API; giao dịch, license và email đã có code. PDF bổ sung trong đợt mới. Xem [hướng dẫn VNPay](vnpay-sandbox.md), [phát hành phần mới](growth-checklist.md) và [tiến độ nghiệm thu](implementation-status.md).

Ngày kiểm tra nguồn chính thức: 05/12/2026. Đây là hướng dẫn chuẩn bị cho giai đoạn tiếp theo, không phải bằng chứng nghiệm thu tích hợp. Ứng dụng hiện chạy local khi chưa có VNPay hoặc SMTP.

## 1. Cấu hình Django và đường dẫn

Chạy `python scripts/init_local.py` để tạo `.env` từ `.env.example`, với secret ngẫu nhiên. Chạy lại giữ nguyên file. Bộ đọc cấu hình chỉ hỗ trợ một dòng `KEY=value`, không dùng dấu nháy, nội suy biến hoặc comment cuối dòng. Biến môi trường của tiến trình có ưu tiên cao hơn `.env`.

| Biến | Cách điền / tác dụng hiện tại |
|---|---|
| `DJANGO_SECRET_KEY` | Secret ngẫu nhiên do script tạo; bắt buộc, không commit |
| `DJANGO_DEBUG` | `True` cho local; không dùng cấu hình demo để triển khai công khai |
| `DJANGO_ALLOWED_HOSTS` | Hostname phân cách bằng dấu phẩy, không có scheme; local: `localhost,127.0.0.1` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Origin có scheme, phân cách bằng dấu phẩy; thêm origin HTTPS khi triển khai |
| `PUBLIC_BASE_URL` | URL gốc dùng tạo link Affiliate, không có dấu `/` cuối |
| `DEMO_MODE` | Chỉ cho chạy seed khi cả biến này và DEBUG đều `True` |
| `PRIVATE_MEDIA_ROOT` | Đường dẫn kho ZIP riêng tư; đã nạp cấu hình nhưng chưa có upload/download. Nên dùng đường dẫn tuyệt đối khi triển khai |

Session, CSRF, password hashing và escaping do Django đảm nhiệm. Cookie Secure bật khi DEBUG=False. Khi triển khai cần HTTPS, web server phục vụ static, cấu hình proxy đúng và rà soát `check --deploy`; chưa có cấu hình production trong đợt này.

## 2. VNPay Sandbox

Trạng thái triển khai, cấu hình khóa license và các bước kiểm tra: [vnpay-sandbox.md](vnpay-sandbox.md).

Code đã nối checkout, IPN/Return, đối soát có chữ ký và cấp quyền. Cần deploy migration, cấu hình khóa ký riêng và kiểm tra Sandbox thật trước nghiệm thu. Các phần bên dưới là tài liệu thiết kế trước đây; đối chiếu hướng dẫn cập nhật để biết trạng thái hiện tại.

## 3. Brevo SMTP — gửi email thật, email giao dịch chưa có

Cập nhật phần Brevo: 12/12/2026. Mục đích: gửi xác nhận đơn đến email người mua sau khi backend ghi nhận thanh toán. Django chạy local có Internet vẫn gửi được, không cần deploy backend.

Nguồn chính thức:

- [Gửi email qua Brevo SMTP](https://help.brevo.com/hc/en-us/articles/7924908994450-Send-transactional-emails-using-Brevo-SMTP).
- [Cấu hình SMTP relay](https://developers.brevo.com/docs/smtp-integration).
- [Xử lý lỗi và xác minh người gửi](https://help.brevo.com/hc/en-us/articles/115000188150-Troubleshooting-Issues-with-Brevo-SMTP).

1. Thêm và xác minh địa chỉ người gửi (sender) trong Brevo. Nếu tài khoản yêu cầu xác thực domain hoặc kích hoạt Transactional, hoàn tất yêu cầu đó trước khi gửi.
2. Mở SMTP & API, tab SMTP; lấy SMTP login và tạo SMTP key. Login có thể khác email đăng nhập Brevo. Dùng SMTP key, không dùng API key hoặc mật khẩu tài khoản.
3. Điền cấu hình sau vào `.env`, thay giá trị mẫu bằng thông tin của bạn. Không commit hoặc chia sẻ SMTP key:

```dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp-relay.brevo.com
EMAIL_PORT=587
EMAIL_HOST_USER=YOUR_BREVO_SMTP_LOGIN
EMAIL_HOST_PASSWORD=YOUR_BREVO_SMTP_KEY
EMAIL_USE_TLS=True
EMAIL_USE_SSL=False
DEFAULT_FROM_EMAIL=your-verified-sender@example.com
```

Cổng 587 dùng STARTTLS; không bật đồng thời TLS và SSL. Địa chỉ From phải là sender đã xác minh, không dùng SMTP login kỹ thuật làm người gửi. Khi triển khai luồng giao dịch, backend lấy địa chỉ người nhận từ tài khoản chủ đơn hàng.

4. Khởi động lại Django. Chạy lệnh sau với địa chỉ hộp thư thật dùng để kiểm tra:

```powershell
.\.venv\Scripts\python -X utf8 manage.py sendtestemail recipient@example.com
```

5. Kiểm tra Transactional logs trên Brevo và thư đến/Spam của người nhận. Lệnh không báo lỗi chưa chứng minh thư đã đến. Kiểm tra lỗi sai SMTP key hoặc sender chưa xác minh, sau đó khôi phục cấu hình đúng; không báo thành công khi gửi lỗi.

`.env.example` giữ console backend để chạy local khi chưa có credential. Đăng ký tài khoản hợp lệ đã gửi email chào mừng tới địa chỉ vừa đăng ký sau khi lưu thành công; lỗi SMTP được ghi log và không hủy tài khoản. Email xác nhận đơn sau thanh toán vẫn chưa triển khai: còn thiếu `EmailDelivery`, gửi sau commit, lưu lỗi đã lọc và command gửi lại. Lỗi gửi email không được làm mất trạng thái paid/license. Chuyển cấu hình chưa phải nghiệm thu gửi thư Brevo.

Lỗi thường gặp: nhầm API key với SMTP key; sai SMTP login; sender chưa xác minh; Transactional chưa kích hoạt; hết hạn mức; port/firewall hoặc SSL sai. Không đưa SMTP key vào log.

## 4. Ed25519 — tạo khóa local, không cần nhà cung cấp

[Tài liệu cryptography Ed25519](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/) mô tả `Ed25519PrivateKey.generate()`, ký và kiểm tra chữ ký. Giai đoạn tiếp theo sẽ cài và khóa bản cryptography đã thử trên môi trường này; hiện chưa thêm thư viện vì chưa có luồng ký.

Quy trình tích hợp: tạo khóa bằng `Ed25519PrivateKey.generate()`, lưu private key ở dạng PEM/PKCS8 trong thư mục `keys/` riêng tư, xuất public key để kiểm tra; không tự viết thuật toán mật mã. Đặt đường dẫn private key vào `LICENSE_PRIVATE_KEY_PATH` và mã nhận diện vào `LICENSE_KEY_ID` (ví dụ `local-demo-1`). Hai biến hiện **chưa được dùng ký**. Không cần đăng ký dịch vụ ngoài.

Còn phải viết: command tạo khóa không ghi đè, schema payload/signature/key ID, serialization cố định, cấp/kích hoạt/thu hồi, chuẩn hóa domain, API verify và throttle. Khóa/license seed hiện chỉ là dữ liệu hiển thị, không có chữ ký. Khi triển khai phải kiểm tra payload sửa, domain sai, revoked, lặp kích hoạt và rollback khi ký thất bại. Lỗi đọc PEM/key ID không khớp cần báo rõ; không âm thầm sinh khóa mới.

## 5. ReportLab — PDF local, không cần tài khoản ngoài

[Tài liệu ReportLab](https://docs.reportlab.com/) và [PDF User Guide](https://www.reportlab.com/docs/reportlab-userguide.pdf) là nguồn chuẩn bị. Chưa cài ReportLab/chưa có route xuất PDF. Giai đoạn tiếp theo chọn bản đã thử, nhúng font Unicode có giấy phép phù hợp, render và kiểm tra tiếng Việt, tiền, mã đơn và license.

Không cần API key hay nhà cung cấp. PDF là xác nhận giao dịch, không phải hóa đơn thuế. Chỉ chủ đơn paid được tải; không công khai đường dẫn. Lỗi mất dấu tiếng Việt cần kiểm tra font nhúng; lỗi quyền tải phải trả từ chối, không xuất PDF trống.

## 6. Tiêu chí bốn dịch vụ còn chờ xác nhận

Theo scope, chưa có xác nhận của giảng viên rằng ký số local, PDF local và Brevo SMTP được tính thành ba dịch vụ riêng bên cạnh VNPay. Cần hỏi giảng viên trước nghiệm thu. Không bổ sung dịch vụ AI/bản đồ hoặc ngoài phạm vi để tự đáp ứng cách đếm.

## 7. Phiên bản giao diện và framework đã dùng

- Django 5.2.20, chọn nhánh LTS từ [trang phát hành chính thức](https://www.djangoproject.com/download/); Python kiểm thử 3.13.0.
- Bootstrap 5.3.8: [hướng dẫn chính thức](https://getbootstrap.com/docs/5.3/getting-started/introduction/).
- Chart.js 4.5.1: dùng script UMD theo [hướng dẫn tích hợp](https://www.chartjs.org/docs/latest/getting-started/integration.html).

CSS/JS vendor được lưu local trong `static/vendor/`; không cần CDN khi mở ứng dụng. Bốn dependency Python đã khóa trong `requirements.txt`. Không coi các thư viện dự kiến ký/PDF là đã cài hoặc đã kiểm thử.
