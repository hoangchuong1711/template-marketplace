# Màn hình và giao diện

Đây là đặc tả để triển khai, chưa phải giao diện đã xây dựng. Nội dung hướng người dùng bằng tiếng Việt; không đưa thuật ngữ database hay callback vào thông báo mua hàng.

## Quy ước chung

- Nền sáng #F8FAFC, chữ chính #0F172A, màu nút chính #1D4ED8; trạng thái thành công/lỗi luôn có chữ hoặc icon, không chỉ khác màu.
- Font hệ thống hỗ trợ tiếng Việt; nội dung tối đa khoảng 1200px, khoảng cách đều theo bội 8px. Card sản phẩm cùng tỷ lệ ảnh; tiền định dạng VND.
- Ưu tiên một nút chính mỗi khu vực. Form có label, lỗi cạnh trường, giữ dữ liệu hợp lệ khi submit thất bại; không giữ lại password.
- Mobile một cột, tablet hai cột, desktop ba hoặc bốn cột; bảng dài có vùng cuộn riêng, trang không tràn ngang. Menu thu gọn trên điện thoại.
- Điều hướng bằng bàn phím, focus nhìn rõ, ảnh có alt, biểu đồ có bảng số liệu thay thế. Kiểm tra tương phản khi triển khai.
- Trạng thái chung cho mọi trang có dữ liệu: đang tải, trống kèm hành động phù hợp, lỗi kèm thử lại, thành công rõ ràng. Nút đang submit tạm vô hiệu nhưng backend vẫn phải chống trùng.

## Danh sách màn hình

| Mã | Màn hình / quyền | Nội dung và thao tác | Trống, lỗi, thành công |
|---|---|---|---|
| S01 | Trang chủ / công khai | Giới thiệu ngắn, tìm kiếm, danh mục, template nổi bật, CTA tài nguyên miễn phí | Chưa có sản phẩm: vẫn hiện giới thiệu và danh mục |
| S02 | Catalog / công khai | Card tên/ảnh/tác giả/giá; lọc danh mục, khoảng giá, miễn phí/trả phí; sắp giá/mới nhất và phân trang | Không khớp: nút xóa lọc; giá lọc sai: báo cạnh trường |
| S03 | Chi tiết / công khai | Ảnh, mô tả, phiên bản, tác giả, giấy phép, giá, xem demo, thêm giỏ hoặc tải miễn phí | Chưa duyệt: 404 cho khách; ngừng bán: thông báo và không cho mua |
| S04 | Tài nguyên miễn phí / công khai | Danh sách và chi tiết, lợi ích tải, CTA đăng nhập/tải | Tải lỗi hiển thị thử lại; không ép đồng ý marketing |
| S05 | Đăng ký/đăng nhập | Email, mật khẩu, xác nhận mật khẩu khi đăng ký; quay lại trang đang mua sau login | Trùng email; sai thông tin đăng nhập thông báo chung; đăng nhập thành công |
| S06 | Giỏ / khách | Dòng template, phiên bản, giá, xóa, tổng, tới checkout | Giỏ rỗng về catalog; giá/bản thay đổi yêu cầu xem lại |
| S07 | Checkout / người mua | Danh sách snapshot dự kiến, tổng, điều khoản license, nút thanh toán sandbox | Lỗi tạo thanh toán: giữ đơn để kiểm tra/thử lại theo trạng thái |
| S08 | Kết quả thanh toán / chủ đơn | Mã đơn, pending/paid/failed attempt; liên kết thư viện hoặc kiểm tra lại | Pending: “Đang chờ xác nhận”; không báo thành công chỉ từ URL |
| S09 | Đơn và chi tiết / chủ đơn | Lịch sử, trạng thái, từng dòng, lần thanh toán, tổng, PDF; hủy/thử lại khi đủ điều kiện | Chưa mua: về catalog; không có quyền: không lộ nội dung đơn |
| S10 | Thư viện / người mua | Template đã mua, phiên bản, tải ZIP, mở license | Chưa mua: CTA; license thu hồi: lý do phù hợp, chặn tải |
| S11 | License / chủ license | Key, trạng thái, payload ký tải về, domain, form kích hoạt, kết quả API mẫu | Domain khác: lỗi; kích hoạt lặp đúng domain: hiển thị hiện tại |
| S12 | Sản phẩm tác giả / tác giả | Bản đang bán, bản chờ duyệt, tạo/sửa nháp, gửi duyệt, ngừng bán | Chưa đăng: CTA; từ chối: lý do; upload sai: lỗi cụ thể |
| S13 | Doanh số tác giả / tác giả | Sản phẩm, số đơn paid, doanh số, phần tác giả, lọc ngày | Không có doanh số: số 0; không hiện dữ liệu tác giả khác |
| S14 | Affiliate / Affiliate | Mã, tạo/copy link sản phẩm, click hợp lệ, đơn chuyển đổi, hoa hồng | Chưa có click/đơn: hướng dẫn dùng link; không hiển thị email người mua |
| S15 | Quản trị / admin | User/quyền, danh mục, hàng chờ duyệt, kiểm tra ZIP/demo, duyệt/từ chối, đơn/license, email lỗi | Từ chối/thu hồi cần lý do; thao tác lỗi không báo thành công |
| S16 | Dashboard / admin | KPI, bộ lọc, sáu biểu đồ, bảng drill-down/audit, chú thích dữ liệu | Không có dữ liệu; lỗi truy vấn; filter có nút đặt lại |

## Phác bố cục các trang chính

```text
Catalog (desktop)
[Logo] [Danh mục] [Miễn phí]                 [Giỏ] [Tài khoản]
[Tìm template.............................................]
[Lọc danh mục/giá] [Sắp xếp] [Số kết quả]
[Card ảnh + tên + giá] [Card] [Card]
[Phân trang]

Chi tiết
[Breadcrumb]
[Ảnh xem trước lớn]       [Tên / tác giả / phiên bản]
[Mô tả / nội dung ZIP]    [Giá / license một dự án]
[Thông tin tương thích]  [Thêm giỏ] [Xem demo]

Checkout
[Danh sách sản phẩm + phiên bản + giá]
[Điều khoản quyền sử dụng] [Tổng VND]
[Thanh toán qua VNPay Sandbox]

Dashboard
[Ngày] [Danh mục] [Kênh] [Mô phỏng/Thực/Tất cả] [Đặt lại]
[Doanh số] [Phần sàn] [Đơn paid] [Free → paid]
[Doanh thu & chia tiền]      [Tải & kích hoạt]
[Cohort free → paid]         [Kênh marketing]
[Top sản phẩm]               [Lỗi thanh toán]
[Bảng chi tiết/audit + chú thích phạm vi lọc]
```

Trên mobile xếp các vùng theo thứ tự đọc, không thu nhỏ nguyên dashboard desktop. Trang công khai dùng title/description riêng, canonical và Open Graph; chi tiết có Product và Breadcrumb JSON-LD khớp nội dung thật. Không tạo Review/rating giả khi không có chức năng đánh giá.
