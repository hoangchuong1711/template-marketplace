# Quy tắc nghiệp vụ

Các quy tắc này là phương án mặc định của đồ án, được chốt để triển khai nhất quán. Đơn vị tiền là số nguyên VND; lưu thời gian UTC, hiển thị và gom nhóm báo cáo theo Asia/Ho_Chi_Minh.

## 1. Tài khoản và quyền

- Đăng ký công khai chỉ tạo người mua. Mỗi tài khoản có thể đồng thời mua hàng, làm tác giả và Affiliate; chỉ admin được cấp hai quyền bổ sung.
- Người mua chỉ xem đơn, license, chứng từ và tải file thuộc tài khoản mình. Tác giả chỉ quản lý sản phẩm/doanh số của mình, không được tự duyệt.
- Admin duyệt sản phẩm, quản lý quyền, xem Dashboard/audit và thu hồi license khi cần xử lý vi phạm. Không có thao tác đánh dấu đơn đã trả tiền bằng tay.

## 2. Sản phẩm và phiên bản

- Một sản phẩm thuộc một tác giả, một danh mục; gồm tên, slug duy nhất, mô tả văn bản, giá, ảnh, URL demo và ZIP phiên bản. Giá trả phí lớn hơn 0; miễn phí có giá 0.
- Các danh mục ban đầu: Landing page, Portfolio, Doanh nghiệp, Bán hàng, Blog và Dashboard. Không bắt buộc template có backend hoạt động.
- Tác giả cung cấp demo HTTPS; admin mở kiểm tra thủ công. Server không fetch URL, không chạy mã nguồn upload. Demo mở tab mới với thuộc tính liên kết an toàn.
- Mỗi lần sửa nội dung bán hàng, giá, ảnh, demo hoặc ZIP tạo bản nháp phiên bản mới. Bản đang được duyệt vẫn bán bình thường; chỉ thay bản hiện hành khi admin duyệt bản mới.
- Phiên bản đã duyệt bất biến. Nhãn phiên bản duy nhất trong sản phẩm. Đơn giữ phiên bản đã mua; không tự được cập nhật sang bản mới.
- Ngừng bán chỉ ẩn khỏi catalog và chặn mua mới; người mua cũ vẫn tải bản đã mua. Không xóa file đang được đơn tham chiếu. ZIP nguy hiểm phải bị chặn trước lúc xuất bản.
- Kiểm tra định dạng ZIP là kiểm tra phòng vệ, không đảm bảo file không chứa mã độc. Chi tiết giới hạn kỹ thuật trong design.

## 3. Giỏ và checkout

- Giỏ lưu trong session; đăng nhập trước checkout. Mỗi sản phẩm chỉ có một dòng, số lượng luôn 1; tài nguyên miễn phí tải riêng, không đưa vào checkout.
- Cho phép mua lại sản phẩm trong đơn khác để có license cho dự án khác. Không cho tác giả tự mua sản phẩm của mình.
- Backend kiểm tra lại sản phẩm đang bán, phiên bản, giá và quyền khi checkout. Nếu giá/phiên bản thay đổi so với màn hình giỏ, yêu cầu xem lại giỏ trước khi xác nhận.
- Đơn lưu snapshot tên, phiên bản, danh mục, tác giả, giá và phân chia tiền; không tính lại đơn cũ từ giá hiện hành.
- Mỗi lần xác nhận checkout có token duy nhất gắn với tài khoản. Gửi lại cùng token trả về cùng đơn, kể cả khi double-click.

## 4. Thanh toán và trạng thái đơn

- Đơn mới `pending`; chỉ backend xác minh chữ ký, mã merchant, tham chiếu đơn, tiền tệ/số tiền và kết quả theo giao thức cổng mới chuyển `paid`.
- URL trình duyệt quay về chỉ hiển thị trạng thái từ database, không tự cấp quyền. Chưa có xác nhận backend thì hiển thị đang chờ xác nhận.
- Mỗi đơn chỉ có một lần thanh toán đang `pending`. Khi lần đó đã được cổng xác nhận thất bại, có thể tạo lần mới trên cùng đơn; mỗi lần có tham chiếu riêng. Timeout mạng không đồng nghĩa thất bại.
- Đơn hết thời hạn thanh toán trở thành `expired` sau khi đã đối soát không thành công. Hạn cụ thể dùng cấu hình/giao thức sandbox đã xác minh lúc tích hợp, không tự đoán trong tài liệu.
- Khách chỉ hủy đơn `pending` khi không còn lần thanh toán chưa xác định kết quả; backend đối soát trước khi hủy. Đơn `paid` không hủy/hoàn tiền trong đồ án.
- Callback lặp không sinh thêm đơn, license, doanh thu hoặc sự kiện purchase. Callback thất bại đến sau callback thành công không đảo trạng thái `paid`.
- Nếu xác nhận thành công hợp lệ đến muộn cho đơn đã `expired`/`cancelled`, phục hồi sang `paid` và cấp quyền, đồng thời audit sự kiện muộn. Nếu một lần thanh toán khác của đơn đã thành công, ghi nhận sự cố trả trùng để xử lý thủ công; không ghi doanh thu/cấp license lần hai. Chưa có hoàn tiền tự động.

## 5. License, tải file và hậu mãi

- Mỗi dòng của đơn `paid` có đúng một license, key ngẫu nhiên sinh bằng thư viện an toàn. Đơn chưa trả tiền không có quyền tải file trả phí.
- License là quyền không độc quyền dùng template cho một website/dự án; không cho bán lại nguyên gói. Đây là điều khoản demo, không phải cơ chế ngăn sao chép mã nguồn.
- License mới ở trạng thái `issued`, người mua kích hoạt với một domain để thành `active`. Chuẩn hóa hostname chữ thường/IDNA; không chấp nhận path, query hay port. Cho phép `localhost` để demo. Domain con là domain khác.
- Không hỗ trợ đổi domain hoặc kích hoạt nhiều domain. Gửi lại đúng domain đang kích hoạt trả kết quả hiện tại; domain khác bị từ chối.
- Payload ký chứa phiên bản cấu trúc, key ID của khóa ký, license key, product/version ID, thời điểm cấp và domain (null lúc chưa kích hoạt). Khi kích hoạt, ký lại payload có domain. Dùng serialization cố định, không ký tùy ý chuỗi JSON từ client.
- API kiểm tra nhận license và domain qua POST; kiểm tra chữ ký, trạng thái hiện tại trong CSDL, đơn đã thanh toán và domain. Không trả email hoặc thông tin cá nhân. Một chữ ký đúng không làm license đã thu hồi trở lại hợp lệ.
- Admin thu hồi license phải có lý do và audit. License `revoked` không kích hoạt/kiểm tra thành công và không tải ZIP; việc thu hồi không hoàn tiền, không sửa doanh thu lịch sử.
- Chủ đơn được tải bản đã mua khi license chưa bị thu hồi, kể cả chưa kích hoạt domain. PDF/license chỉ tải qua route kiểm tra quyền; không có URL public tới ZIP.
- Email thất bại không hủy đơn hoặc license. Người mua vẫn thấy quyền trong tài khoản; admin có thể gửi lại email thất bại và xem trạng thái.

## 6. Affiliate và nguồn traffic

- Mỗi Affiliate có mã riêng; link `/templates/<slug>?ref=<code>&utm_source=...&utm_campaign=...`. Mã không hợp lệ bị bỏ qua, không làm trang sản phẩm lỗi.
- Ghi nhận Affiliate hợp lệ cuối cùng trong 30 ngày trước checkout. Click mới thay attribution cũ và tính lại thời hạn; truy cập không có ref không xóa ref còn hiệu lực.
- Lưu attribution trong session phía server. Chốt Affiliate vào đơn khi checkout; callback không đọc cookie để sửa nguồn của đơn.
- Không trả hoa hồng khi Affiliate là người mua hoặc tác giả của dòng sản phẩm đó. Nếu đơn có nhiều tác giả, xét theo từng dòng; không ghi hoa hồng cho sản phẩm miễn phí.
- Click hợp lệ cho thống kê được khử trùng theo Affiliate + session + sản phẩm trong 30 phút. Đây là giới hạn đếm lặp, không tuyên bố chống gian lận toàn diện.
- UTM lấy lần truy cập chiến dịch gần nhất trong 30 ngày, lưu source/medium/campaign; thiếu source thì `direct`. UTM và ref độc lập, không suy ra Affiliate từ utm_source. Chốt nguồn vào đơn để đo nguồn tạo doanh thu.
- Không chi tiền thật; màn hình hiển thị hoa hồng được ghi nhận từ các đơn đã trả tiền.

## 7. Phân chia tiền và chỉ số

Với giá snapshot của một dòng là P:

- Tiền tác giả = floor(P × 70 / 100).
- Hoa hồng Affiliate hợp lệ = floor(P × 10 / 100); nếu không hợp lệ thì bằng 0.
- Phần sàn giữ lại = P − tiền tác giả − hoa hồng Affiliate, nhận phần lẻ để tổng luôn bằng P.

Ví dụ 100.000đ có Affiliate: tác giả 70.000đ, Affiliate 10.000đ, sàn 20.000đ; không Affiliate thì sàn 30.000đ. Lưu số tiền chia tại checkout và chỉ ghi nhận doanh thu khi `paid`.

Dashboard gọi phần sàn giữ lại là **doanh thu ròng của sàn theo mô hình demo, trước phí cổng/thuế/chi phí vận hành**, không gọi là lợi nhuận ròng. Đồ án giả định chưa có phí, thuế, giảm giá và hoàn tiền; phải hiện chú thích này trên biểu đồ và báo cáo.

| Chỉ số | Quy tắc |
|---|---|
| Doanh số thanh toán | Tổng giá dòng của đơn paid, theo paid_at |
| Doanh thu sàn/tác giả/Affiliate | Tổng các khoản snapshot của dòng paid trong bộ lọc |
| Đơn từ kênh | Đếm distinct order ID paid theo nguồn đã chốt |
| Lượt tải | Số lần backend cho phép và bắt đầu trả file; không chứng minh người dùng tải hết byte |
| Kích hoạt | Lần chuyển issued → active đầu tiên, không đếm request lặp |
| Tỷ lệ lỗi thanh toán | Số payment attempt failed / số attempt đã kết thúc (failed + succeeded); pending loại khỏi mẫu số |
| Tỷ lệ free → paid | Theo cohort và cửa sổ bên dưới; mẫu số 0 hiển thị “Chưa có dữ liệu” |

## 8. Lead magnet và cohort

- Có nhóm template miễn phí được kiểm duyệt, người dùng đăng nhập để tải. Ghi lần tải đầu tiên theo tài khoản; không tự đăng ký nhận quảng cáo hoặc gửi marketing email.
- Cohort gồm tài khoản có lần tải miễn phí đầu tiên trong khoảng thời gian lọc. Chuyển đổi nếu có ít nhất một đơn trả phí paid sau lần tải đó và không quá 30 ngày sau; mỗi tài khoản tính một lần.
- Chỉ dùng cohort đã đủ 30 ngày quan sát để tính tỷ lệ chính. Cohort gần đây hiển thị số người đang chờ đủ cửa sổ riêng.
- Khi lọc danh mục, dùng danh mục của tài nguyên miễn phí đầu tiên; khi lọc kênh, dùng nguồn tại lần tải đó. Đơn paid có thể mua sản phẩm bất kỳ. Ghi rõ ý nghĩa này trong tooltip để không nhầm với biểu đồ doanh thu.
- Thời điểm chuyển đổi phải sau thời điểm tải; seed cũng tuân thủ. Không dùng page_view hoặc email chưa định danh để thay số người đã tải.
