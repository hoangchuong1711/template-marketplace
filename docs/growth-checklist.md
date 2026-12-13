# Phát hành PDF, SEO và tracking

Ngày 13/12/2026. Không cần đăng ký lại VNPay hoặc đổi khóa license. Không chạy lại seed_demo hay xóa dữ liệu Neon.

## Deploy

Kiểm tra diff, chạy từ repo:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/commit-growth.ps1
```

Script commit theo task Tứ/Luân/Chương rồi push origin HEAD, chỉ stage danh sách file cụ thể, không stage .env/.local. Không chạy script commit-payment-flow.ps1 cũ cho đợt này.

Render: build command cần cài `pip install -r requirements-deploy.txt` và collectstatic như cấu hình đang dùng. requirements-deploy.txt bao gồm ReportLab mới. Giữ migrate trước gunicorn trong lệnh start hiện có. Hai migration mới là analytics 0002 và orders 0003. Nếu Auto Deploy tắt, chọn Manual Deploy → Deploy latest commit.

Giữ PUBLIC_BASE_URL=https://foliomarket-staging.onrender.com, các biến VNPay, Neon, Brevo và Ed25519 hiện có. Không thêm secret mới. Chỉ test khi deployment mới báo Live. Nếu lỗi dependency/migrate, xử lý log trước khi nhận đơn mới.

## Kiểm tra sau deploy

1. Đăng nhập chủ đơn FM00403, mở chi tiết và tải PDF. Kiểm tra tên, sản phẩm, 149.000 VND, license. Tài khoản khác không được tải. Không cần thanh toán lại để thử PDF.
2. Mở `/sitemap.xml`, `/robots.txt`. Sitemap chỉ có trang công khai. Xem source trang sản phẩm để kiểm tra canonical/JSON-LD; canonical không chứa ref/UTM. Đơn/thư viện có noindex.
3. Mở catalog với `?utm_source=facebook&utm_medium=social&utm_campaign=demo-december`. Xem sản phẩm, thêm giỏ, đăng nhập, checkout Sandbox. Dashboard chọn dữ liệu thật, ngày hiện tại, nguồn facebook. Đối chiếu event và nguồn đơn.
4. Thử ref của Affiliate khác người mua. Checkout giữ ref/UTM. Tự mua qua ref chính mình không hưởng hoa hồng.
5. Tải free thật rồi mua sản phẩm paid. Kiểm tra download/purchase/cohort. Cohort 30 ngày chưa đủ tuổi không được coi là kết quả hoàn tất.
6. Kiểm tra Brevo logs và Inbox/Spam. Email mới có link PDF yêu cầu đăng nhập. Lỗi email không làm mất đơn/license. Gửi lại qua send_order_emails theo hướng dẫn VNPay, không sửa paid bằng tay.

## Traffic không mua, tùy chọn cho demo

Chỉ chạy trên môi trường demo/staging có dataset seed khi cần minh họa:

```text
python manage.py enrich_demo_traffic
```

Cần DEMO_MODE hoặc STAGING_SEED_ENABLED. Lần đầu thêm 360 event cho 180 phiên không mua; lần sau không trùng. Chỉ tạo simulated event. Bộ lọc dữ liệu thật phải loại chúng ra.

## Nghiệm thu tiếp

Chuẩn bị ZIP khớp preview. Demo upload → duyệt → mua → PDF/email → tải → kích hoạt domain → verify. Thu ảnh/log đã lọc secret, Lighthouse, kiểm thử PostgreSQL đồng thời và đối chiếu Dashboard trước khi kết luận hoàn thành.
