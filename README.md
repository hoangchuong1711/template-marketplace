> Cập nhật 13/12/2026: xem [tiến độ hiện tại](docs/implementation-status.md) và [phát hành PDF, SEO, tracking](docs/growth-checklist.md). Luồng thanh toán/cấp quyền: [VNPay Sandbox](docs/vnpay-sandbox.md). Cần cài dependency và migrate trước khi chạy bản mới.

# FolioMarket — Template Marketplace

Đồ án môn Thương mại điện tử (ECOM430984): sàn bán giao diện website HTML/CSS/JavaScript có sẵn, hỗ trợ nhiều tác giả. Khách mua quyền sử dụng không độc quyền, tải ZIP và nhận License Key có chữ ký số.

**Trạng thái:** đã có ứng dụng Django local, giao diện S01–S16 ở mức giai đoạn đầu, database/seed và các luồng nền tảng. Chưa tích hợp VNPay, upload/download, ký license, PDF hoặc email giao dịch. Xem [trạng thái triển khai](docs/implementation-status.md) để biết kết quả kiểm tra và giới hạn cụ thể.

## Định hướng

- Mô hình B2C marketplace, giả định tác giả là bên kinh doanh và khách mua là cá nhân.
- Một ứng dụng Django với Django Templates, Bootstrap, Chart.js và SQLite cho demo local. Không tách frontend/backend thành hai dự án.
- Một tiền tệ VND, một cổng VNPay Sandbox, một loại license cho một dự án/domain.
- Ưu tiên code dễ giải thích, giao diện tiếng Việt dễ dùng, hoàn thành yêu cầu môn học.

Luồng chính: link chiến dịch/Affiliate → xem template hoặc tải tài nguyên miễn phí → giỏ hàng → thanh toán sandbox được backend xác minh → tải ZIP, nhận license và chứng từ → kích hoạt license → xem dữ liệu trên Dashboard.

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [AGENTS.md](AGENTS.md) | Quy tắc làm việc và viết code |
| [Scope](docs/scope.md) | Phạm vi, đối chiếu đề, kế hoạch từng bước |
| [Business rules](docs/business-rules.md) | Quy tắc giao dịch, license, Affiliate, cách tính chỉ số |
| [Design](docs/design.md) | Kiến trúc, ERD, dữ liệu, luồng xử lý và bảo mật |
| [Screens](docs/screens.md) | Màn hình, thao tác, trạng thái và quy ước giao diện |
| [Acceptance](docs/acceptance.md) | Điều kiện nghiệm thu, kiểm thử, demo và báo cáo |

Đọc theo thứ tự scope → business rules → design → screens → acceptance trước khi triển khai. Khi thay đổi nghiệp vụ, cập nhật tài liệu liên quan trong cùng thay đổi với code.

## Cấu trúc dự án

```text
template-marketplace/
├── config/                 Cấu hình Django, URL gốc và WSGI
├── accounts/               Tài khoản, đăng ký/đăng nhập và quyền truy cập
├── catalog/                Danh mục, sản phẩm, phiên bản và catalog
│   └── templatetags/       Bộ lọc hiển thị tiền VND trong template
├── orders/                 Giỏ hàng, đơn, license và màn hình checkout
├── analytics/              Affiliate, dữ liệu biểu đồ và lệnh seed_demo
│   └── management/commands/  Lệnh quản lý chạy qua manage.py
├── templates/              HTML dùng chung và các màn hình theo chức năng
│   ├── accounts/ catalog/ orders/ analytics/
│   ├── includes/           Card, form, trạng thái trống dùng lại
│   └── errors/             Trang 403, 404, 500
├── static/                 CSS, JavaScript, preview mẫu và thư viện giao diện
├── scripts/                Tạo .env local và kiểm tra dữ liệu demo
├── docs/                   Phạm vi, quy tắc, thiết kế, nghiệm thu và trạng thái
├── manage.py               Điểm chạy lệnh Django
├── requirements.txt        Dependency Python đã khóa phiên bản
└── .env.example            Mẫu biến cấu hình, không chứa secret thật
```

Trong mỗi app Django, `models.py` định nghĩa dữ liệu, `views.py` xử lý request, `forms.py` kiểm tra input, `admin.py` cấu hình Django Admin, và `tests.py` kiểm tra các luồng quan trọng. Thư mục `migrations/` lưu lịch sử thay đổi database. Các file `__init__.py` rỗng là dấu nhận diện package Python cho app, migration, template tag và lệnh quản lý; chúng không chứa nghiệp vụ nhưng cần giữ để Django nhận đúng cấu trúc.

`.venv/`, `.env`, `db.sqlite3`, `.local/` và `private_media/` là dữ liệu local được `.gitignore` loại khỏi Git. Preview seed được tạo trong `static/previews/` khi chạy `seed_demo`.

## Chạy local (PowerShell)

Để tạo bản staging cho cả nhóm, xem [Deploy FolioMarket lên Render Free](docs/deploy-staging.md).

Đã kiểm tra với Python 3.13.0 trên Windows, Django 5.2.20 và SQLite. Bootstrap 5.3.8 và Chart.js 4.5.1 được lưu local, không cần npm/build hoặc CDN khi chạy.

```powershell
python -m venv .venv
.\.venv\Scripts\python -X utf8 -m pip install -r requirements.txt
.\.venv\Scripts\python -X utf8 scripts/init_local.py
.\.venv\Scripts\python -X utf8 manage.py migrate
.\.venv\Scripts\python -X utf8 manage.py seed_demo
.\.venv\Scripts\python -X utf8 manage.py runserver 127.0.0.1:8000
```

Mở **http://127.0.0.1:8000/**. Dùng trực tiếp Python của venv nên không cần thay PowerShell execution policy. `-X utf8` tránh lỗi console với đường dẫn tiếng Việt. `init_local.py` tạo `.env` với secret ngẫu nhiên, không ghi đè file đã có. Không commit `.env`, SQLite, khóa, private media hoặc `.local/`.

Seed chỉ chạy khi DEBUG và DEMO_MODE đều True. Mặc định tạo 60 sản phẩm (48 trả phí/12 miễn phí) và 400 đơn trong sáu tháng lịch hoàn chỉnh trước tháng chạy. Có thể truyền `--end-date 2026-11-30`; ngày phải là cuối một tháng đã hoàn tất. Chạy lại không nhân đôi hoặc xóa dữ liệu. Không dùng seed để xác nhận thanh toán thật.

### Trải nghiệm theo vai trò

Mật khẩu ngẫu nhiên được ghi **chỉ ở máy local** trong `.local/demo-accounts.txt`. Mở file để lấy mật khẩu chung của các tài khoản demo dưới đây.

| Email | Trải nghiệm |
|---|---|
| `buyer@folio.test` | Giỏ, checkout bị chặn đúng trạng thái, đơn, thư viện và license mô phỏng |
| `author@folio.test` | `/author/products/`: lưu/sửa nháp và tạo phiên bản; `/author/sales/`: doanh số của mình |
| `author2@folio.test`, `author3@folio.test` | Tác giả khác để đối chiếu phân quyền |
| `affiliate@folio.test` | `/affiliate/`: chọn/copy link, click và hoa hồng |
| `admin@folio.test` | `/admin/` quản trị dữ liệu; `/admin/dashboard/` sáu biểu đồ và bảng chi tiết |
| `empty@folio.test` | Thư viện và lịch sử đơn trống |

Đăng xuất bằng nút trên header (POST). Quyền bổ sung được admin cấp qua nhóm **Tác giả** / **Affiliate**. Với Affiliate mới, admin điền mã duy nhất ở `affiliate_code`. Đăng nhập bằng email, kể cả tài khoản admin. Đăng ký công khai chỉ tạo người mua.

### Các luồng đang hoạt động

- Đăng ký/login/logout, hash mật khẩu, session/CSRF, kiểm tra vai trò và quyền sở hữu.
- Catalog đọc bản hiện hành đã duyệt, tìm/lọc/sắp xếp/phân trang; mô tả được escape.
- Giỏ session mỗi sản phẩm một dòng, giá từ server; chặn miễn phí/tự mua và yêu cầu cập nhật khi giá/bản thay đổi.
- Tác giả lưu nháp thật; bản approved cũ giữ nguyên. Upload/gửi duyệt hiện bị khóa và có giải thích.
- Đơn/thư viện/license truy vấn đúng người dùng; seed có nhãn mô phỏng và không cho tải thật.
- Dashboard, doanh số và Affiliate lấy dữ liệu từ model. Click ref thật được ghi và khử trùng 30 phút; attribution/checkout đầy đủ còn thiếu.

Điền credential **không tự bật thanh toán**: POST checkout trả 503, không tạo đơn/license. Không có nút thanh toán thành công giả hoặc thao tác admin đánh dấu paid.

### Kiểm tra

```powershell
.\.venv\Scripts\python -X utf8 manage.py check
.\.venv\Scripts\python -X utf8 manage.py makemigrations --check --dry-run
.\.venv\Scripts\python -X utf8 manage.py test
.\.venv\Scripts\python -X utf8 scripts/verify_local.py
```

`verify_local.py` cần dataset demo đã seed; render trang theo vai trò, kiểm tra asset/quan hệ/thời gian và đối chiếu doanh số, không gọi dịch vụ ngoài. Kết quả: 20 test đạt, 95 lượt render trang đạt; tổng doanh số seed khớp 104.290.000 VND. Chi tiết trình duyệt và phần **chưa kiểm tra** nằm trong [implementation-status.md](docs/implementation-status.md).

### Cấu hình và phát triển tiếp

Xem [.env.example](.env.example) và [hướng dẫn dịch vụ](docs/setup-services.md) cho VNPay Sandbox, Brevo SMTP, private media, Ed25519 và ReportLab. Tài liệu ghi rõ biến đang dùng/biến dự phòng, nguồn chính thức, phần thiếu code và tiêu chí bốn dịch vụ cần xác nhận với giảng viên.

SQLite phù hợp demo local. Chưa có cấu hình production, tích hợp thanh toán hoặc tự động chi tiền tác giả. Không dùng bản này hay dữ liệu mô phỏng để tuyên bố hoàn tất nghiệm thu môn học.

## Quản lý công việc

Backlog ban đầu nằm trong [lộ trình triển khai](docs/scope.md#lộ-trình-triển-khai). Mỗi lần làm một luồng có thể kiểm tra độc lập; gắn mã yêu cầu và ca nghiệm thu vào công việc. Có thể chuyển từng bước thành GitHub Issue với các cột Todo / Doing / Done. Repo hiện chưa được tạo Issue hoặc Project từ tài liệu này.

Chỉ đánh dấu hoàn thành khi code chạy được, kiểm tra thành công và lỗi quan trọng, có minh chứng phù hợp. Không dùng dữ liệu mô phỏng để thay cho bằng chứng thanh toán sandbox, email hay kiểm thử thực tế.
