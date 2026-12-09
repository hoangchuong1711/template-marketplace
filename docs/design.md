# Thiết kế hệ thống

Đây là thiết kế trước khi code. Tên bảng và route là quy ước dự kiến, không khẳng định đã tồn tại. Quy tắc nghiệp vụ tham chiếu [business-rules.md](business-rules.md).

## 1. Công nghệ và tổ chức

| Thành phần | Lựa chọn và lý do |
|---|---|
| Backend và HTML | Django + Django Templates: ORM, auth, session, CSRF và admin trong cùng framework |
| Giao diện | Bootstrap và JavaScript thuần cho form, tracking, biểu đồ; không cần SPA |
| Dữ liệu | SQLite cho demo local, ORM/migration để quản lý schema |
| Biểu đồ | Chart.js; dữ liệu lấy từ endpoint admin truy vấn database |
| File | Thư mục private ngoài static/public; ảnh đã kiểm tra có thể phục vụ công khai |
| Thanh toán | VNPay Sandbox; đối chiếu tài liệu chính thức và tài khoản được cấp trước lúc code |
| Chữ ký | Thư viện cryptography, Ed25519; dùng public key kiểm tra, private key chỉ ở server |
| Chứng từ | ReportLab tạo PDF, nhúng font Unicode có giấy phép phù hợp cho tiếng Việt |
| Email | SMTP thử nghiệm; console email chỉ dùng phát triển, không thay bằng chứng tích hợp SMTP |

Đây là lựa chọn thiết kế nhằm giảm số thành phần, không phải khẳng định phiên bản thư viện mới nhất. Khi khởi tạo, kiểm tra tài liệu chính thức, chọn phiên bản tương thích và khóa dependency đã kiểm thử. Không viết thuật toán băm, mật mã hoặc chữ ký thanh toán riêng.

Tổ chức dự kiến:

```text
config/                 cấu hình và URL gốc
accounts/               tài khoản, quyền tác giả/Affiliate
catalog/                danh mục, sản phẩm, phiên bản, upload và duyệt
orders/                 giỏ, checkout, payment, license, tải, PDF và email
analytics/              Affiliate, event, truy vấn Dashboard và seed
templates/              layout và trang HTML
static/                 CSS/JS và tài nguyên công khai
private_media/          ZIP, không phục vụ trực tiếp (không commit)
docs/                   tài liệu dự án
```

Dùng model, form, view và URL theo Django. Chỉ tách các hàm nghiệp vụ cần thiết như xác nhận thanh toán/cấp license để dùng chung trong callback và đối soát. Không thêm repository, interface, microservice hoặc queue ở giai đoạn này. Dùng Django Admin cho quản trị danh mục, tài khoản và duyệt; Dashboard là trang admin riêng.

```mermaid
flowchart LR
    Browser[Trình duyệt] --> App[Django: HTML và endpoint]
    App --> DB[(SQLite)]
    App --> Files[ZIP private / ảnh công khai]
    App --> Pay[VNPay Sandbox]
    Pay -->|Thông báo backend| App
    App --> Mail[SMTP thử nghiệm]
    App --> Sign[Thư viện ký license]
    App --> PDF[Thư viện tạo PDF]
```

## 2. ERD và dữ liệu chính

```mermaid
erDiagram
    USER ||--o{ PRODUCT : authors
    CATEGORY ||--o{ PRODUCT : classifies
    PRODUCT ||--o{ PRODUCT_VERSION : versions
    USER ||--o{ ORDER : buys
    USER o|--o{ ORDER : refers
    ORDER ||--|{ ORDER_ITEM : contains
    PRODUCT_VERSION ||--o{ ORDER_ITEM : purchased_version
    ORDER ||--o{ PAYMENT_ATTEMPT : attempts
    ORDER_ITEM ||--o| LICENSE : grants
    LICENSE o|--o{ DOWNLOAD : authorizes
    USER ||--o{ DOWNLOAD : downloads
    PRODUCT_VERSION ||--o{ DOWNLOAD : delivered
    USER ||--o{ AFFILIATE_CLICK : earns_clicks
    USER o|--o{ EVENT : performs
    PRODUCT o|--o{ EVENT : concerns
    ORDER o|--o{ EVENT : converts
    ORDER ||--o| EMAIL_DELIVERY : confirmation
    USER o|--o{ AUDIT_LOG : acts
```

| Bảng | Trường nghiệp vụ chính và ràng buộc |
|---|---|
| User | Auth Django, email duy nhất, nhóm quyền; affiliate_code nullable và unique; không lưu password rõ |
| Category | name, slug unique |
| Product | author_id, category_id, slug unique, current_version_id nullable, is_listed; current_version phải thuộc sản phẩm và đã duyệt |
| ProductVersion | product_id, version_label, title, description, price_vnd, preview_url, image_path, zip_path, zip_sha256, status, rejection_reason, reviewed_by/at; unique(product_id, version_label) |
| Order | buyer_id, status, checkout_token unique, total_vnd, affiliate_id nullable, utm_source/medium/campaign, created_at, paid_at nullable |
| OrderItem | order_id, product_version_id, product_id, title/category/author snapshot, unit_price_vnd, author_amount, affiliate_amount, platform_amount; unique(order_id, product_id) |
| PaymentAttempt | order_id, merchant_reference unique, provider_transaction_id nullable unique, expected_amount, currency, status, created_at, resolved_at, failure_code; không lưu bí mật từ request |
| License | order_item_id unique, key unique, status, domain nullable, payload, signature, signing_key_id, issued_at, activated_at, revoked_at/reason |
| Download | user_id, product_version_id, license_id nullable cho miễn phí, occurred_at, source/medium/campaign snapshot |
| AffiliateClick | affiliate_id, product_id, session_identifier, occurred_at; khử trùng bằng truy vấn trong cửa sổ quy định |
| Event | event_id unique, name, occurred_at, received_at, session_identifier, user_id/product_id/order_id nullable, utm_source/medium/campaign, device_type; purchase unique theo order_id |
| EmailDelivery | order_id unique, status pending/sent/failed, attempt_count, sent_at, error_code đã lọc thông tin nhạy cảm |
| AuditLog | actor_id nullable, action, target_type/id, outcome, occurred_at, chi tiết đã lọc; chỉ admin đọc |

Các bản ghi seed nghiệp vụ, download, event, click và audit có `is_simulated`. Dữ liệu phát sinh từ request thật luôn do server đặt false, client không được điều khiển. Sản phẩm/tài khoản demo cũng được gắn nhãn. Bộ lọc báo cáo dựa trên cờ của bản ghi giao dịch/event, không dựa trên tài khoản: một tài khoản demo vẫn có thể tạo giao dịch sandbox thật.

Tiền dùng số nguyên, có check không âm; giá paid > 0. Tổng khoản chia của mỗi dòng bằng giá dòng; tổng đơn bằng tổng dòng. Khóa ngoại bảo vệ dữ liệu lịch sử. Index cho paid_at/status, event name/occurred_at, download user/time và các FK dùng lọc. Giỏ là dữ liệu session, không cần bảng Cart riêng.

## 3. Trạng thái

| Đối tượng | Chuyển trạng thái |
|---|---|
| Phiên bản | draft → pending_review → approved hoặc rejected; rejected sửa lại thành draft; approved bất biến |
| Sản phẩm | Chưa có bản approved: không bán; có bản approved và is_listed: đang bán; is_listed=false: ngừng bán |
| Đơn | pending → paid / cancelled / expired; confirmed success muộn cho cancelled/expired → paid và audit |
| PaymentAttempt | pending → succeeded / failed; kết quả thành công đã xác minh không bị callback thất bại ghi đè |
| License | issued → active → revoked; issued cũng có thể revoked; không khôi phục trong scope |

Thời hạn cổng và đối soát phải được triển khai theo tài liệu VNPay đã xác minh. Lỗi mạng giữ pending. Chưa có kết quả xác định thì không tạo payment attempt mới.

## 4. Luồng thanh toán và cấp quyền

```mermaid
sequenceDiagram
    participant U as Người mua
    participant W as Django
    participant D as Database
    participant P as VNPay Sandbox
    U->>W: Xác nhận checkout + token
    W->>D: Tạo/lấy đơn, snapshot, payment attempt
    W-->>U: URL thanh toán
    U->>P: Thanh toán sandbox
    P->>W: Thông báo giao dịch
    W->>W: Xác minh chữ ký, merchant, số tiền, tham chiếu
    W->>D: Transaction: paid + license + purchase + email pending
    W-->>P: Phản hồi theo giao thức
    U->>W: Xem kết quả / thư viện
    W->>D: Kiểm tra chủ đơn và trạng thái
    W-->>U: Quyền tải, license, PDF
```

1. Checkout đọc giá từ phiên bản approved, kiểm tra quyền mua và tạo snapshot trong transaction. Token checkout unique chống tạo đơn lặp.
2. Tạo reference payment riêng; server tạo URL ký theo tài liệu cổng. Không tin tổng tiền từ JavaScript.
3. Callback xác minh toàn bộ dữ liệu quan trọng trước khi ghi. Chuyển đơn paid bằng cập nhật có điều kiện trong transaction; ràng buộc unique là chốt cuối chống cấp trùng. Không dựa riêng vào khóa dòng vì SQLite không cung cấp cùng hành vi như mọi database khác.
4. Cùng transaction tạo một license mỗi dòng, một event purchase và một EmailDelivery pending. Lỗi ký/cấp license phải rollback để callback có thể được xử lý lại; không để đơn paid nhưng thiếu quyền.
5. Sau commit mới gửi email. Có management command gửi lại bản ghi pending/failed để phục hồi khi tiến trình dừng; không cần queue. Email có thể gửi trùng khi SMTP đã nhận nhưng kết nối bị đứt trước khi server ghi sent; không hứa exactly-once cho email.
6. Không lưu raw callback chứa dữ liệu nhạy cảm; log tham chiếu, kết quả, lỗi đã lọc. Nếu callback mất, luồng đối soát dùng cùng hàm hoàn tất đơn sau khi xác minh phản hồi cổng.

## 5. File và bảo mật

- Dùng password hash, session và CSRF middleware của Django. Rotate session khi login; HttpOnly/SameSite; bật Secure và HTTPS khi deploy. Secret, khóa ký, credentials nằm ngoài Git; cấu hình lỗi thiếu secret phải báo rõ.
- Quyền kiểm tra trong từng backend view/query: buyer ownership, author ownership, admin. Không dựa vào việc ẩn nút. ORM dùng tham số, không ghép SQL từ đầu vào.
- Template autoescape, mô tả là plain text; không dùng safe với nội dung người bán. JSON-LD/JSON script phải serialize và escape đúng ngữ cảnh, không nối chuỗi HTML.
- POST sửa dữ liệu dùng CSRF. Callback cổng có ngoại lệ CSRF riêng vì không có browser session, nhưng bắt buộc xác minh chữ ký. API kiểm tra license không thay đổi dữ liệu; endpoint kích hoạt của chủ license vẫn yêu cầu auth và CSRF.
- Kiểm tra ZIP bằng nội dung/magic và thư viện đọc archive, không chỉ phần mở rộng. Chỉ cho tài nguyên template: HTML, CSS, JS, JSON, TXT/MD, ảnh raster, SVG và font; chặn executable, script server, symlink, đường dẫn tuyệt đối/`..`, archive lồng và ZIP mã hóa.
- Giới hạn kỹ thuật ban đầu để tránh ZIP bomb: 50 MiB file nén, 200 MiB tổng giải nén, 2.000 entry; kiểm tra cả metadata lẫn số byte đọc thực tế, dừng khi vượt. Đây là giới hạn bảo vệ tài nguyên, có thể điều chỉnh sau đo thử. Không giải nén vào web root.
- Ảnh public chỉ JPEG/PNG/WebP được decode và ghi lại bằng thư viện ảnh; không phục vụ SVG/HTML tác giả dưới origin ứng dụng. SVG/JS nằm trong ZIP được giao dưới dạng attachment, không thực thi trên server.
- ZIP lưu tên nội bộ ngẫu nhiên, đường dẫn do server quyết định; route tải kiểm tra quyền rồi stream attachment với nosniff. Không trả filesystem path cho client.
- Private key ngoài static/media public; chỉ công khai public key và key ID. License ký không chứa email. Không log password, secret, cookie hay toàn bộ license key.
- Throttle login, tracking và API license theo user/session/IP với ngưỡng cấu hình khi triển khai; trả 429 rõ ràng. Không coi throttle local là chống DDoS.
- Audit login thành công/thất bại, từ chối quyền, duyệt sản phẩm, callback không hợp lệ, thu hồi license và gửi lại email. Không cung cấp nút sửa/xóa audit trong UI.

## 6. Tracking, seed và Dashboard

### Event

Các tên event: page_view, product_view, add_to_cart, begin_checkout, purchase, affiliate_click, free_download, paid_download, license_activate. JavaScript ghi page_view/product_view; các hành động nghiệp vụ còn lại do backend ghi khi hành động thành công. Endpoint client chỉ nhận whitelist event trình duyệt, không cho gửi purchase giả.

event_id chống ghi lặp khi retry. Server gắn user/session, timestamp nhận, attribution, device desktop/mobile/tablet/unknown; không tin user_id từ client. Không lưu query string toàn phần có token. Khi đăng nhập giữ attribution của session nhưng không tự gán toàn bộ lịch sử anonymous thành giao dịch người dùng.

### Seed dữ liệu

- Management command có seed ngẫu nhiên cố định và ngày kết thúc truyền vào. Mặc định sáu tháng lịch hoàn chỉnh trước tháng chạy, không sinh ngày tương lai.
- Mục tiêu 60 template (48 trả phí, 12 miễn phí), sáu danh mục, nhiều tác giả; 400 đơn gồm ví dụ 300 paid, 60 cancelled, 40 expired. Payment attempt có cả thất bại, thành công và retry hợp lý.
- Sinh event lịch sử theo chuỗi visit → view → cart → checkout → payment; không phải mọi visit đều mua. Paid mới có license/purchase; tải và kích hoạt không trước paid_at. Click Affiliate trước checkout; free → paid trong đúng cửa sổ.
- Kênh và phân bố tháng khác nhau nhưng ghi rõ đây là kịch bản tổng hợp, không phải khách thật. ZIP mẫu tự tạo/có quyền sử dụng, không sao chép template thương mại.
- Seed chỉ chạy trong môi trường demo; chạy lại phải phát hiện dataset đã có và dừng rõ ràng, không nhân đôi hoặc tự xóa dữ liệu thật. Xuất thống kê số lượng, min/max ngày, phân bố danh mục/trạng thái/kênh để đưa vào báo cáo.

### Sáu biểu đồ

| Biểu đồ | Dữ liệu và hình thức | Tương tác |
|---|---|---|
| 1. Doanh thu và chia tiền | Cột chồng tháng: tác giả/Affiliate/sàn, đường tổng doanh số | Click tháng xem đơn paid; tooltip cả bốn số |
| 2. Tải và kích hoạt | Đường theo ngày, tách tải miễn phí/trả phí/kích hoạt | Click ngày xem các lần tải và license |
| 3. Free → paid | Cột cohort số người tải/chuyển đổi, đường tỷ lệ | Tooltip mẫu số, cửa sổ 30 ngày, cohort chưa đủ tuổi |
| 4. Kênh marketing | Thanh ngang doanh số theo source, tooltip đơn/giá trị trung bình | Click kênh áp bộ lọc chung |
| 5. Sản phẩm | Thanh ngang top 10 doanh số sản phẩm | Drill-down đơn chứa sản phẩm |
| 6. An toàn vận hành | Đường tỷ lệ payment failed theo ngày, bảng audit đi kèm | Click xem attempt lỗi, login thất bại và callback bị từ chối |

Bộ lọc chung: từ/đến ngày, danh mục, kênh, dữ liệu tất cả/mô phỏng/thực. Query tham số backend, kiểm tra admin. Lưu filter trong URL để quay lại chi tiết không mất ngữ cảnh. Ngày kết thúc bao gồm cả ngày địa phương, chuyển sang khoảng UTC nửa mở để truy vấn.

Doanh thu lọc trên dòng và paid_at; đơn nhiều danh mục đếm distinct, không nhân tổng bởi join payment/event. Payment lỗi theo resolved_at; khi lọc danh mục chọn attempt của đơn có ít nhất một dòng thuộc danh mục, đếm mỗi attempt một lần. Download/activation theo thời điểm phát sinh và sản phẩm tương ứng. Cohort theo quy tắc riêng trong business rules. Audit login không có danh mục/kênh: chỉ áp ngày và is_simulated, ghi chú ngay trên bảng.

KPI được tính từ database, không hardcode dữ liệu biểu đồ. Tooltip có đơn vị và mẫu số, không có dữ liệu thì hiển thị trạng thái trống. Drill-down người dùng chỉ mở cho admin, không xuất thông tin cá nhân lên biểu đồ công khai.

## 7. Route và cấu hình dự kiến

| Nhóm | Route chính |
|---|---|
| Catalog | `/`, `/templates/`, `/templates/<slug>/`, `/free/` |
| Tài khoản | `/accounts/register/`, `/accounts/login/`, `/accounts/logout/` (POST) |
| Giao dịch | `/cart/`, `/checkout/`, `/orders/`, `/orders/<id>/`, `/payments/vnpay/return/`, `/payments/vnpay/ipn/` |
| Quyền mua | `/library/`, `/licenses/<id>/`, `/licenses/<id>/activate/`, `/downloads/<version_id>/`, `/orders/<id>/receipt/` |
| Kiểm tra mẫu | POST `/api/licenses/verify/`, chỉ trả valid/reason và dữ liệu sản phẩm cần thiết |
| Tác giả/Affiliate | `/author/products/`, `/author/sales/`, `/affiliate/` |
| Admin/tracking | `/admin/`, `/admin/dashboard/`, `/admin/dashboard/data/`, POST `/events/` |
| SEO | `/robots.txt`, `/sitemap.xml` |

Các route thay đổi dữ liệu chỉ nhận method thích hợp; GET không được kích hoạt license, xóa giỏ hoặc hủy đơn. `.env.example` sau này có tên cấu hình cho Django secret/debug/hosts, VNPay merchant/secret/URLs, SMTP, private media, license key path và public base URL. Không thêm giá trị bí mật thật vào tài liệu.
