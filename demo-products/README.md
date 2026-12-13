# Gói thử nghiệm Leaf Studio

leaf-studio chứa template tĩnh tự tạo, chạy bằng cách mở index.html. Không chứa secret, thư viện ngoài hoặc database.

Đóng gói từ thư mục repo:

```powershell
Compress-Archive -Path demo-products/leaf-studio/* -DestinationPath .local/leaf-studio-1.0.zip -Force
```

Tên đề xuất: Leaf Studio Demo, phiên bản 1.0, Landing page, giá Sandbox 10.000 VND. Ảnh minh họa: .local/leaf-studio-preview.png.

Ngày 13/12/2026: ZIP đã vượt qua validate_zip. Form upload staging đã điền, công cụ trình duyệt mất kết nối tại bước gắn ZIP, chưa gửi duyệt. Chưa xác nhận sản phẩm được xuất bản.

Kiểm tra trước đó trên staging: tải PDF FM00403 đúng sản phẩm và số tiền 149.000 VND; ZIP sản phẩm đã mua mở hợp lệ; canonical loại UTM, Product JSON-LD đúng giá; robots và sitemap phản hồi được. Lần kiểm tra HTTP hiện tại: healthz 200/7,425 giây; robots 200/4,337 giây; sitemap 200/5,999 giây. Bao gồm đường truyền, không phải thời gian xử lý server.

Đợt đo trang chủ nhận được 7 mẫu đầu HTTP 200 từ 3,887 đến 5,804 giây. Chưa thu đủ 20 mẫu nên chưa công bố p95. Chưa đo Lighthouse, tải đồng thời PostgreSQL hoặc xác nhận toàn luồng sản phẩm mới.
