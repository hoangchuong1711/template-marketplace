# Hướng dẫn phát triển dự án

## Bối cảnh

Đây là đồ án môn học, phục vụ học tập và demo.
Ưu tiên code rõ ràng, dễ đọc, dễ giải thích và dễ sửa.
Không xây dựng ở mức hệ thống thương mại quy mô lớn.

Các yêu cầu bắt buộc của môn học vẫn phải được đáp ứng.
Phạm vi chức năng được quy định trong docs/scope.md.

## Nguyên tắc triển khai

- Chỉ triển khai chức năng được yêu cầu hoặc đã có trong scope.
- Không tự thêm nghiệp vụ dựa trên suy đoán.
- Chọn cách triển khai đơn giản nhất đáp ứng đúng yêu cầu.
- Ưu tiên sự rõ ràng hơn số dòng code ít.
- Giữ cách tổ chức và phong cách thống nhất với code hiện có.
- Không sửa hoặc tái cấu trúc phần không liên quan đến nhiệm vụ.

## Phong cách code

- Ưu tiên if/else, vòng lặp và các hàm có tên rõ nghĩa.
- Tránh toán tử ba ngôi lồng nhau và chuỗi xử lý quá dài.
- Tách biểu thức phức tạp thành các biến trung gian dễ hiểu.
- Không dùng thủ thuật hoặc cú pháp ít quen thuộc chỉ để rút ngắn code.
- Có thể dùng hàm có sẵn của ngôn ngữ khi cách đó rõ ràng hơn.
- Đặt tên biến và hàm theo nghiệp vụ, không dùng tên mơ hồ.
- Mỗi hàm xử lý một nhiệm vụ dễ mô tả.
- Comment giải thích lý do hoặc quy tắc nghiệp vụ;
  không comment lại từng câu lệnh hiển nhiên.

## Kiến trúc và thư viện

- Dùng ít tầng và ít thành phần nhất phù hợp với framework đang dùng.
- Không tự thêm design pattern, interface, base class, generic
  hoặc cơ chế plugin nếu chưa có nhu cầu cụ thể.
- Không tạo hàm dùng chung chỉ để bọc một câu lệnh đơn giản.
- Không cài thêm thư viện khi khả năng sẵn có đã đáp ứng rõ ràng.
- Dùng thư viện phù hợp cho mật khẩu, xác thực, thanh toán
  và chữ ký số; không tự viết thuật toán bảo mật.

## Validation và xử lý lỗi

- Chỉ thêm validation xuất phát từ scope, tính đúng đắn dữ liệu
  hoặc yêu cầu bảo mật.
- Không tự đặt giới hạn độ dài, độ phức tạp hoặc định dạng
  nếu chưa có lý do nghiệp vụ.
- Kiểm tra dữ liệu quan trọng tại backend.
- Thông báo lỗi ngắn gọn, dễ hiểu.
- Không nuốt lỗi hoặc báo thành công khi xử lý thất bại.
- Không thêm nhiều lớp kiểm tra trùng lặp mà không có mục đích rõ.

## Những phần không được bỏ vì lý do demo

- Băm mật khẩu bằng thư viện phù hợp.
- Xác thực và phân quyền ở backend.
- Kiểm tra quyền truy cập đơn hàng, file tải và license.
- Xác minh kết quả thanh toán ở backend.
- Tránh tạo trùng đơn hoặc license khi nhận lại thông báo thanh toán.
- Bảo vệ khóa bí mật và thông tin cấu hình nhạy cảm.
- Các yêu cầu bảo mật bắt buộc khác trong đề môn học.

## Cách làm việc

- Trước khi sửa, đọc phần code liên quan và xác định phạm vi thay đổi.
- Triển khai từng luồng nhỏ có thể chạy và kiểm tra độc lập.
- Nếu yêu cầu còn thiếu, nêu rõ giả định.
- Chỉ hỏi lại khi quyết định ảnh hưởng đáng kể đến phạm vi
  hoặc quy tắc nghiệp vụ.
- Kiểm tra luồng thành công và các lỗi quan trọng.
- Sau khi làm xong, giải thích:
  1. Đã thay đổi gì.
  2. Luồng xử lý hoạt động như thế nào.
  3. Đã kiểm tra gì.
  4. Những giới hạn còn lại.