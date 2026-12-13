# Chuẩn bị đăng ký VNPay Sandbox

Cập nhật: 13/12/2026. Phụ trách: Tứ (thanh toán).

## Trạng thái

Code đã có hai endpoint GET công khai. Phải deploy commit này và kiểm tra URL trước khi đăng ký.

- Website: https://foliomarket-staging.onrender.com
- IPN: https://foliomarket-staging.onrender.com/payments/vnpay/ipn/
- Return: https://foliomarket-staging.onrender.com/payments/vnpay/return/

IPN trả HTTP 200 với JSON `RspCode=99` khi chưa cấu hình merchant hoặc chưa mở xử lý giao dịch. Khi đã có merchant, chữ ký sai trả `97`. Đây là endpoint chuẩn bị kết nối, chưa phải tích hợp thanh toán hoàn chỉnh. Không trả `00` vì chưa xử lý đơn hàng.

Return hiển thị trạng thái chuẩn bị. Endpoint kiểm tra chữ ký khi có cấu hình và tham số trả về. Không ghi nhận thanh toán, tạo đơn hoặc cấp license từ URL trình duyệt.

## Các bước đăng ký và cấu hình

1. Đợi Render báo deploy thành công. Mở hai URL trên. IPN phải trả JSON, Return phải hiển thị trang kết quả, không còn 404.
2. Đăng ký tại https://sandbox.vnpayment.vn/devreg/ với website và IPN ở trên. Nếu biểu mẫu yêu cầu Return URL, dùng URL Return ở trên.
3. Khi nhận thông tin merchant, đặt `VNPAY_TMN_CODE` và `VNPAY_HASH_SECRET` trong Render Environment. Không commit secret vào Git.
4. Đặt `VNPAY_RETURN_URL` và `VNPAY_IPN_URL` bằng hai URL tương ứng. Giữ các endpoint thanh toán và truy vấn ở môi trường Sandbox theo thông tin VNPay cấp.
5. Deploy lại sau khi sửa biến môi trường. Chỉ thêm credential chưa mở được checkout.

## Phần cần làm sau khi nhận merchant

- Snapshot giỏ hàng, tạo đơn pending và PaymentAttempt, chống tạo trùng checkout.
- Tạo URL thanh toán có chữ ký theo tài liệu VNPay.
- IPN xác minh chữ ký, merchant, mã tham chiếu, số tiền và kết quả giao dịch.
- Cập nhật đơn và cấp quyền/license trong transaction, callback lặp không cấp trùng.
- Bổ sung đối soát, retry, hủy/hết hạn theo scope.
- Kiểm tra giao dịch Sandbox thực tế, sai số tiền, giả chữ ký, IPN lặp và mất IPN.

Tài liệu: https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html

Render Free có cơ chế ngủ khi không hoạt động. Khi thử giao dịch cần kiểm tra website đã phản hồi trước, theo dõi IPN và đối soát. Chưa nghiệm thu thanh toán chỉ dựa trên việc mở được hai URL.
