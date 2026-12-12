# Nghiệm thu, kiểm thử và demo

**Trạng thái hiện tại: chưa chạy các ca dưới đây vì chưa có ứng dụng.** Tài liệu này là kế hoạch kiểm tra, không phải báo cáo test đạt. Mỗi kết quả cần ghi ngày, commit, môi trường, dữ liệu đầu vào, mong đợi, thực tế và đường dẫn minh chứng.

## Điều kiện nghiệm thu

| Mã | Ca thành công | Lỗi/biên quan trọng và kết quả mong đợi |
|---|---|---|
| A01 | README, scope, quy tắc và ERD mô tả cùng một mô hình | Đối chiếu R01–R10 không bỏ yêu cầu; các giả định ghi rõ |
| A02 | Seed 60 template/400 đơn/sáu tháng, thống kê phân bố và event thật mới | Không ngày tương lai, không license của đơn chưa trả; chạy seed lại không nhân đôi; lọc mô phỏng/thực đúng |
| A03 | Đăng ký, login/logout, admin cấp quyền tác giả/Affiliate | Password được hash; không tự cấp quyền bằng request; phiên cũ xử lý đúng sau logout; sai login không lộ tài khoản |
| A04 | Tìm kiếm, lọc kết hợp, phân trang; catalog/chi tiết trên mobile | Không thấy phiên bản chờ duyệt; lọc không có kết quả hiện trạng thái trống |
| A05 | Giỏ → snapshot đơn; mua lại trong đơn khác có license mới | Double-click/cùng checkout token chỉ một đơn; giá client bị sửa không ảnh hưởng; giỏ có sản phẩm ngừng bán bị chặn; không tự mua sản phẩm của mình |
| A06 | ZIP hợp lệ → chờ duyệt → admin duyệt → catalog; sửa tạo bản mới | ZIP giả, zip-slip, symlink, ZIP bomb, encrypted/nested ZIP, file cấm và ảnh giả bị chặn; bản cũ vẫn bán khi bản mới chờ duyệt |
| A07 | Giao dịch VNPay Sandbox thật xác minh thành paid, snapshot tiền đúng | Chữ ký/số tiền/merchant/reference sai không cấp quyền; callback lặp và đồng thời chỉ cấp một lần; thất bại sau thành công không đảo paid; callback mất có đối soát; thành công muộn được ghi nhận và audit |
| A08 | Mỗi order item paid có một license; kích hoạt domain và API kiểm tra đúng | Sửa payload/chữ ký sai bị từ chối; domain khác sai; kích hoạt lặp không đếm thêm; revoked không hợp lệ; key không tồn tại không lộ dữ liệu cá nhân |
| A09 | Chủ đơn tải đúng ZIP đã mua và PDF tiếng Việt đúng số tiền | Người khác/anonymous/đơn unpaid không tải; không truy cập direct media; ngừng bán vẫn tải bản cũ; revoked chặn ZIP |
| A10 | Email gửi qua Brevo đến hộp thư thật của người nhận; PDF và nội dung đơn khớp | SMTP lỗi vẫn giữ paid/license; lưu failed/pending và gửi lại được; không gửi email trước commit |
| A11 | Quyền backend, CSRF, escaping, audit hoạt động | Thử ID đơn/license của người khác, đổi author ID, CSRF thiếu token, XSS trong mô tả, SQLi ở tìm kiếm đều không vượt quyền/thực thi; secret không trong Git/log; throttle trả 429 |
| A12 | Affiliate cuối trong 30 ngày, snapshot vào đơn, chia 70/10/20 | Ref hết hạn/không hợp lệ không trả hoa hồng; tự giới thiệu/tác giả tự giới thiệu sản phẩm không hưởng; click lặp trong 30 phút không tăng; tiền lẻ tổng vẫn đúng |
| A13 | Login tải miễn phí → paid trong 30 ngày tính một người chuyển đổi | Nhiều lượt tải/đơn không nhân người; paid trước free hoặc sau cửa sổ không tính; cohort chưa đủ tuổi tách riêng; client gửi purchase giả bị từ chối |
| A14 | URL slug, title/description/OG/canonical, robots/sitemap, Product/Breadcrumb JSON-LD hợp lệ | Sitemap không chứa nháp/private page; JSON-LD không có rating giả hoặc injection; UTM theo đơn paid; đo Lighthouse thật |
| A15 | Sáu biểu đồ từ CSDL, bộ lọc chung, click kênh và drill-down, tooltip | Tổng khớp truy vấn đối chiếu; join nhiều attempt/event không nhân tiền; danh mục đa dòng đếm distinct đơn; mẫu số 0 và cohort gần đây hiển thị đúng; khách không đọc endpoint admin |
| A16 | Báo cáo đủ 8 chương và ≥40 trang không gồm mục lục/phụ lục code | Có nguồn IEEE, sơ đồ, ảnh thật, luồng thuật toán; không bịa kết quả hoặc sao chép thiếu trích dẫn |
| A17 | Demo thật đầu–cuối và video HD có thuyết minh/phụ đề | Thử lại kịch bản dự phòng; có bảng đánh giá SEO, bảo mật, độ trễ và nhận xét từ Dashboard |

## Cách kiểm tra phù hợp

- Dùng test backend cho quyền truy cập, số tiền/chia tiền, trạng thái payment, callback lặp/đồng thời, license, cohort và upload nguy hiểm. Mock cổng chỉ kiểm tra logic nội bộ; A07 vẫn cần giao dịch sandbox thật.
- Kiểm tra transaction rollback khi ký license thất bại; không để lại paid thiếu license. Kiểm tra tranh chấp ghi trên database đang dùng, không coi test callback tuần tự là test đồng thời.
- Kiểm tra thủ công giao diện trên viewport 375px, 768px, 1440px; form, bàn phím, loading/empty/error, mở demo tab mới và PDF hiển thị đủ tiếng Việt.
- Dashboard đối chiếu với một bộ dữ liệu nhỏ biết trước số tiền và người chuyển đổi, sau đó chạy trên seed đầy đủ. Kiểm tra mốc nửa đêm theo múi giờ và biên đủ 30 ngày.
- Không cần test mỗi dòng HTML hoặc wrapper đơn giản. Mỗi thay đổi phải chạy các test liên quan và ca lỗi quan trọng, lưu kết quả thật.

## Kịch bản demo đầu–cuối

1. Chuẩn bị một Affiliate, một người mua chưa có lịch sử tải, một tác giả, một admin; seed có cohort đủ tuổi và có sản phẩm paid/free đã duyệt.
2. Mở session người mua mới bằng link có `ref`, `utm_source`, `utm_medium`, `utm_campaign`. Xem trang miễn phí, đăng ký/đăng nhập và tải một tài nguyên.
3. Tìm template trả phí, lọc danh mục/giá, xem chi tiết và demo; thêm giỏ, checkout. Giải thích license một dự án và giá snapshot.
4. Thanh toán tại VNPay Sandbox. Quay về trang chờ hoặc thành công tùy kết quả backend. Không sửa database để làm đơn paid.
5. Mở thư viện, tải ZIP/PDF, xem email trong hộp thư thật và đối chiếu log Brevo, kích hoạt license với domain demo. Gọi API kiểm tra đúng domain, sai domain và thử payload đã sửa.
6. Mở lại callback thử nghiệm có kiểm soát để chứng minh chỉ một license/purchase; đăng nhập tài khoản khác để chứng minh không tải được đơn của người mua.
7. Chuyển admin: dữ liệu mới xuất hiện ở bộ lọc thực; mở doanh thu, khoản chia Affiliate/tác giả/sàn, tải và kích hoạt. Click nguồn traffic, mở chi tiết đơn và xem log.
8. Chỉ rõ cohort người mua vừa demo chưa đủ 30 ngày nên chưa vào tỷ lệ chính; dùng dữ liệu mô phỏng đủ tuổi để trình bày biểu đồ chuyển đổi.
9. Trình bày ngắn tác giả gửi phiên bản mới → admin duyệt và khách cũ vẫn giữ bản đã mua. Chỉ ra lỗi thanh toán trong dữ liệu và giới hạn mô hình demo.

Quay video HD có thuyết minh hoặc phụ đề, không lộ secret. Nếu mạng/cổng lỗi khi bảo vệ, dùng video được quay từ lần chạy thật; ghi rõ đây là bản dự phòng.

## Minh chứng và đánh giá

Khi triển khai có thể lưu ảnh/log đã lọc trong `docs/evidence/`; không tạo file kết quả giả trước khi chạy.

| Nhóm | Minh chứng cần thu thập |
|---|---|
| Dữ liệu | Output thống kê seed, khoảng ngày, phân bố trạng thái/danh mục/kênh, nguồn tự sinh và license tài nguyên |
| Thanh toán/dịch vụ | Reference sandbox đã che thông tin nhạy cảm, trạng thái backend, license ký, PDF, email nhận thật; xác nhận cách đếm dịch vụ |
| Bảo mật | Kết quả test phân quyền, CSRF/XSS/SQLi, upload, callback giả/lặp, chữ ký và quyền tải |
| SEO/hiệu năng | Báo cáo Lighthouse mobile/desktop cho trang chủ/catalog/chi tiết, ngày đo, URL và cấu hình; không tự đặt điểm đạt của giảng viên |
| Độ trễ | Đo ít nhất 20 lần catalog, tạo checkout nội bộ và truy vấn Dashboard trên seed; báo median/p95, máy đo, cache và điều kiện mạng; tách độ trễ cổng ngoài |
| Dashboard | Ảnh sáu biểu đồ, video thao tác lọc/drill-down, tổng đối chiếu và 2–3 nhận xét gắn với dữ liệu có nhãn mô phỏng/thực |
| Demo | Video HD, kịch bản, tài khoản demo riêng; không lưu password thật trong tài liệu công khai |

Mẫu bảng kết quả, để trống tới khi đo:

| Ca/chỉ số | Commit/môi trường/ngày | Mong đợi | Thực tế | Đạt/chưa đạt | Minh chứng |
|---|---|---|---|---|---|
| Chưa thực hiện | — | — | — | Chưa kiểm tra | — |

## Bố cục báo cáo

Phân bổ dưới đây là kế hoạch 42 trang nội dung gồm tài liệu tham khảo, không tính mục lục/phụ lục code. Kiểm tra lại số trang khi dàn trang; không kéo dài bằng mã nguồn hoặc ảnh trống.

| Chương bắt buộc | Nội dung dự kiến | Số trang dự kiến |
|---|---|---|
| 1. Giới thiệu đề tài | Bài toán, mô hình, người dùng, chuỗi giá trị, phạm vi | 4 |
| 2. Tổng quan lý thuyết | TMĐT tài sản số, license/chữ ký, Affiliate, tracking, trực quan hóa | 5 |
| 3. Phân tích & Thiết kế hệ thống | Nghiệp vụ, ERD, kiến trúc, luồng dữ liệu, trạng thái, màn hình | 8 |
| 4. Xây dựng hệ thống & Tích hợp dịch vụ | Upload, thanh toán, cấp license, download, PDF, email, bảo mật | 7 |
| 5. Triển khai Tiếp thị số & Phát triển Traffic | SEO, Affiliate, lead magnet, UTM và event | 4 |
| 6. Xây dựng Dashboard Tương tác Dữ liệu Trực quan | Dữ liệu, công thức KPI, bộ lọc, drill-down, nhận xét | 6 |
| 7. Kiểm thử, Đánh giá & Demo hệ thống | Kết quả thật, SEO, bảo mật, độ trễ, demo, hạn chế | 6 |
| 8. Tài liệu tham khảo | Nguồn đã thực sự đọc, trình bày IEEE | 2 |

Thu thập tài liệu chính thức của framework, VNPay, thư viện ký/PDF/biểu đồ và nguồn lý thuyết khi triển khai. Mỗi tài liệu ghi tác giả/tổ chức, tên, URL, thời điểm truy cập; đánh số trích dẫn theo lần xuất hiện. Không bịa nguồn hoặc kết quả thực nghiệm. Tuân thủ yêu cầu đạo đức nghiên cứu trong đề và hướng dẫn của trường.

## Điều kiện hoàn tất toàn đồ án

Chỉ đánh dấu hoàn tất khi A01–A17 có minh chứng, các tích hợp đã chạy thật ở môi trường demo, tiêu chí dịch vụ được xác nhận, báo cáo đủ yêu cầu và có video dự phòng. Bộ tài liệu chuẩn bị hiện tại không thay thế các đầu việc đó.
