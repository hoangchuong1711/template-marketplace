# Lưu ZIP và ảnh bằng Supabase Storage

## Cấu hình

Giữ DATABASE_URL trỏ đến Neon. Bucket `foliomarket-assets` phải private;
không tạo policy cho anonymous đọc hoặc ghi. Django dùng secret key phía server.

Thêm vào .env và Environment của Render:

```dotenv
ASSET_STORAGE=supabase
SUPABASE_URL=https://otyapzjclvbdacoqjuzx.supabase.co
SUPABASE_STORAGE_BUCKET=foliomarket-assets
SUPABASE_SECRET_KEY=<secret key của project>
```

Không đưa secret key vào Git, template, JavaScript hoặc log.
ASSET_STORAGE mặc định là database; bật supabase sau khi áp dụng migration.

## Triển khai và chuyển dữ liệu

1. Deploy code và chạy `python manage.py migrate` trên đúng database Neon.
2. Cấu hình các biến trên rồi khởi động lại ứng dụng.
3. Xem danh sách file cần chuyển:
   `python manage.py move_assets_to_supabase`
4. Chuyển một phiên bản trước:
   `python manage.py move_assets_to_supabase --version-id <id> --apply`
5. Chuyển phần còn lại:
   `python manage.py move_assets_to_supabase --apply`

Lệnh tải lại từng object và so sánh byte trước khi lưu mã object vào DB.
Có thể chạy lại: tệp đã có mã object sẽ được bỏ qua. Không xóa byte cũ trong DB.
Ảnh seed ở static giữ nguyên. Lệnh cần mạng truy cập cả Neon và Supabase.

## Luồng xử lý

Upload vẫn kiểm tra ZIP và làm sạch ảnh trước khi lưu. Mỗi lần upload có tên
object mới để không ghi đè phiên bản đã bán. DB giữ mã object, checksum và kích thước.
Django kiểm tra quyền mua/license trước khi đọc ZIP từ Supabase và trả file.
Ảnh chưa duyệt vẫn chỉ dành cho tác giả hoặc staff. Không cấp URL công khai,
không cần CORS phía trình duyệt. PDF và license giữ nguyên cơ chế hiện tại.
Khi Supabase lỗi, không báo lưu thành công, không ghi lượt tải thành công.
File chưa có mã object tiếp tục đọc từ DB, kể cả khi bật Supabase.

## Giới hạn

- ZIP vẫn tối đa 5 MiB. Django trung chuyển file nên vẫn dùng băng thông Render.
- Nếu upload thành công nhưng transaction DB thất bại, có thể có object mồ côi.
  Không tự xóa để tránh xóa nhầm dữ liệu. Chưa triển khai dọn object.
- Bản cũ giữ trong DB nên dung lượng Neon chưa giảm sau khi chuyển.
- Tắt ASSET_STORAGE chỉ đổi nơi lưu upload mới; tệp đã có mã object vẫn cần
  Supabase để đọc. Không coi đây là thao tác rollback hoàn chỉnh.
- Chưa chạy test tự động hoặc kiểm thử tích hợp theo yêu cầu hiện tại.
