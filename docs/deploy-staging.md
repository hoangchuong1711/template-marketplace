# Deploy FolioMarket lên Render Free

Staging chạy Django trên Render và PostgreSQL trên Neon. Máy local dùng SQLite nếu không đặt `DATABASE_URL`. Các bước dưới đây dùng repo `template-marketplace` và một database Neon riêng cho staging.

## Neon và Render

1. Trong [Neon Console](https://console.neon.tech/), tạo project Free tên `foliomarket-staging` ở Singapore. Mở **Connect**, chọn kết nối trực tiếp và sao chép URI PostgreSQL. Giữ các tham số SSL có sẵn.
2. Commit và push code lên nhánh dùng cho staging. Trong [Render Dashboard](https://dashboard.render.com/), chọn **New → Web Service**, kết nối `template-marketplace` và chọn nhánh vừa push. Chọn **Python**, **Singapore**, **Free**. Để trống **Root Directory**.
3. Điền các trường sau và deploy. Trong **Advanced**, đặt **Health Check Path** thành `/healthz/`.

| Trường | Giá trị |
|---|---|
| Build Command | `pip install -r requirements-deploy.txt && python manage.py collectstatic --noinput` |
| Start Command | `python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT` |
| `DATABASE_URL` | URI từ Neon |
| `DJANGO_SECRET_KEY` | Nhấn **Generate** tại Render để tạo secret riêng |
| `DJANGO_DEBUG` | `False` |

Django tự dùng hostname Render cho allowed hosts, CSRF origin và URL gốc. Nếu thêm tên miền riêng, cập nhật `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` và `PUBLIC_BASE_URL` theo tên miền muốn dùng.

## Nạp catalog mẫu và tạo admin

Render Free chạy migration khi service khởi động. Sau khi Deploy Logs báo thành công, cài `requirements-deploy.txt` trong môi trường Python của máy local. Mở một cửa sổ PowerShell riêng ở thư mục repo rồi chạy các lệnh dưới đây. URI và Django secret được nhập qua prompt ẩn. Lệnh seed chỉ chạy với PostgreSQL, `DEBUG=False` và cờ bật rõ ràng, đồng thời giữ nguyên dữ liệu đã có. Tài khoản mẫu trên staging không có mật khẩu đăng nhập. Tạo tài khoản quản trị riêng bằng prompt của Django.

```powershell
.\.venv\Scripts\python -m pip install -r requirements-deploy.txt
$env:DJANGO_DEBUG = 'False'
$env:STAGING_SEED_ENABLED = 'True'
$env:DATABASE_URL = Read-Host 'Neon staging connection string' -MaskInput
$env:DJANGO_SECRET_KEY = Read-Host 'Django staging secret' -MaskInput
.\.venv\Scripts\python -X utf8 manage.py seed_demo --staging
.\.venv\Scripts\python -X utf8 manage.py createsuperuser
Remove-Item Env:DATABASE_URL,Env:DJANGO_SECRET_KEY,Env:DJANGO_DEBUG,Env:STAGING_SEED_ENABLED
```

Mở `/healthz/` để kiểm tra service, `/templates/` để kiểm tra ảnh preview và `/admin/dashboard/` để kiểm tra dữ liệu mẫu. Redeploy một lần và xác nhận catalog cùng tài khoản quản trị vẫn còn. Chỉ lưu static đi kèm code trên Render Free. Tính năng upload ZIP sau này cần kho riêng có lưu trữ bền vững.

## Brevo API

1. Trong [Brevo](https://app.brevo.com/), xác minh sender hoặc domain theo yêu cầu tài khoản. Mở **SMTP & API → API Keys**, tạo key riêng cho staging.
2. Thêm ba biến sau vào **Environment** của Render rồi lưu cấu hình và deploy lại.

| Biến | Giá trị |
|---|---|
| `EMAIL_BACKEND` | `accounts.email_backend.BrevoEmailBackend` |
| `BREVO_API_KEY` | API key Brevo |
| `DEFAULT_FROM_EMAIL` | `FolioMarket <email-gui-da-xac-minh>` |

3. Đăng ký bằng địa chỉ kiểm thử do nhóm kiểm soát. Xem Transactional Logs trong Brevo và hộp thư đến hoặc Spam. Khi gửi thất bại, Django ghi lỗi và tài khoản vẫn được lưu. Khi chưa đặt `EMAIL_BACKEND`, Render dùng chế độ không gửi mail. Local giữ backend console hoặc SMTP theo `.env`.

Staging hiện dùng Brevo API cho email chào mừng dạng văn bản. Email xác nhận đơn sẽ nối vào luồng thanh toán sau. Giữ khóa Brevo và URI Neon trong biến môi trường của dịch vụ hoặc prompt riêng khi cần chạy lệnh quản trị.
