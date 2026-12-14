import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class Order(models.Model):
    STATUS = [('pending', 'Chờ xác nhận'), ('paid', 'Đã thanh toán'), ('cancelled', 'Đã hủy'), ('expired', 'Hết hạn')]
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='orders', verbose_name='Người mua')
    status = models.CharField(max_length=12, choices=STATUS, default='pending', db_index=True, verbose_name='Trạng thái')
    checkout_token = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='Mã chống trùng đơn')
    total_vnd = models.PositiveIntegerField(verbose_name='Tổng tiền (VND)')
    affiliate = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='referred_orders', verbose_name='Người giới thiệu')
    source = models.CharField(max_length=100, default='direct', verbose_name='Nguồn truy cập')
    medium = models.CharField(max_length=100, blank=True, verbose_name='Kênh tiếp thị')
    campaign = models.CharField(max_length=200, blank=True, verbose_name='Chiến dịch')
    session_identifier = models.CharField(max_length=64, blank=True, verbose_name='Mã phiên truy cập')
    device_type = models.CharField(max_length=10, default='unknown', verbose_name='Loại thiết bị')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='Ngày tạo')
    paid_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name='Ngày thanh toán')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')

    def __str__(self):
        return f'FM{self.pk:05d}'

    class Meta:
        verbose_name = 'Đơn hàng'
        verbose_name_plural = 'Đơn hàng'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name='items', verbose_name='Đơn hàng')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT, verbose_name='Sản phẩm')
    version = models.ForeignKey('catalog.ProductVersion', on_delete=models.PROTECT, verbose_name='Phiên bản')
    title = models.CharField(max_length=200, verbose_name='Tên sản phẩm')
    category = models.ForeignKey('catalog.Category', on_delete=models.PROTECT, verbose_name='Danh mục')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, verbose_name='Tác giả')
    unit_price_vnd = models.PositiveIntegerField(verbose_name='Đơn giá (VND)')
    author_amount = models.PositiveIntegerField(verbose_name='Phần tác giả (VND)')
    affiliate_amount = models.PositiveIntegerField(verbose_name='Hoa hồng (VND)')
    platform_amount = models.PositiveIntegerField(verbose_name='Phần nền tảng (VND)')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')

    def __str__(self):
        return f'FM{self.order_id:05d} — {self.title}'

    class Meta:
        verbose_name = 'Chi tiết đơn hàng'
        verbose_name_plural = 'Chi tiết đơn hàng'
        constraints = [models.UniqueConstraint(fields=['order', 'product'], name='one_product_per_order'),
            models.CheckConstraint(condition=models.Q(unit_price_vnd=models.F('author_amount') + models.F('affiliate_amount') + models.F('platform_amount')), name='shares_equal_price')]


class PaymentAttempt(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name='attempts', verbose_name='Đơn hàng')
    merchant_reference = models.CharField(max_length=100, unique=True, verbose_name='Mã tham chiếu thanh toán')
    expected_amount = models.PositiveIntegerField(verbose_name='Số tiền yêu cầu (VND)')
    status = models.CharField(max_length=15, choices=[('pending', 'Đang chờ'), ('succeeded', 'Thành công'), ('failed', 'Thất bại')], verbose_name='Trạng thái')
    created_at = models.DateTimeField(default=timezone.now, verbose_name='Ngày tạo')
    resolved_at = models.DateTimeField(null=True, blank=True, verbose_name='Ngày xử lý')
    failure_code = models.CharField(max_length=50, blank=True, verbose_name='Mã lỗi')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')
    expires_at = models.DateTimeField(null=True, blank=True, verbose_name='Ngày hết hạn')
    provider_transaction_id = models.CharField(max_length=32, null=True, blank=True, unique=True, verbose_name='Mã giao dịch nhà cung cấp')
    currency = models.CharField(max_length=3, default='VND', verbose_name='Đơn vị tiền')
    last_queried_at = models.DateTimeField(null=True, blank=True, verbose_name='Lần đối soát gần nhất')

    class Meta:
        verbose_name = 'Lần thanh toán'
        verbose_name_plural = 'Lần thanh toán'
        constraints = [models.UniqueConstraint(fields=['order'], condition=models.Q(status='pending'),
                                              name='one_pending_attempt_per_order')]


class License(models.Model):
    order_item = models.OneToOneField(OrderItem, on_delete=models.PROTECT, related_name='license', verbose_name='Chi tiết đơn hàng')
    key = models.UUIDField(default=uuid.uuid4, unique=True, verbose_name='Khóa license')
    status = models.CharField(max_length=15, choices=[('issued', 'Chưa kích hoạt'), ('active', 'Đã kích hoạt'), ('revoked', 'Đã thu hồi')], default='issued', verbose_name='Trạng thái')
    domain = models.CharField(max_length=253, blank=True, verbose_name='Tên miền kích hoạt')
    issued_at = models.DateTimeField(default=timezone.now, verbose_name='Ngày cấp')
    activated_at = models.DateTimeField(null=True, blank=True, verbose_name='Ngày kích hoạt')
    revoked_reason = models.TextField(blank=True, verbose_name='Lý do thu hồi')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')
    payload = models.JSONField(default=dict, blank=True, verbose_name='Dữ liệu đã ký')
    signature = models.TextField(blank=True, verbose_name='Chữ ký số')
    signing_key_id = models.CharField(max_length=100, blank=True, verbose_name='Mã khóa ký')

    class Meta:
        verbose_name = 'Giấy phép sử dụng'
        verbose_name_plural = 'Giấy phép sử dụng'


class Download(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, verbose_name='Người dùng')
    version = models.ForeignKey('catalog.ProductVersion', on_delete=models.PROTECT, verbose_name='Phiên bản')
    license = models.ForeignKey(License, null=True, blank=True, on_delete=models.PROTECT, verbose_name='Giấy phép')
    occurred_at = models.DateTimeField(default=timezone.now, verbose_name='Thời điểm')
    source = models.CharField(max_length=100, default='direct', verbose_name='Nguồn truy cập')
    medium = models.CharField(max_length=100, blank=True, verbose_name='Kênh tiếp thị')
    campaign = models.CharField(max_length=200, blank=True, verbose_name='Chiến dịch')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')

    class Meta:
        verbose_name = 'Lượt tải'
        verbose_name_plural = 'Lượt tải'


class EmailDelivery(models.Model):
    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name='email_delivery', verbose_name='Đơn hàng')
    status = models.CharField(max_length=12, default='pending', choices=[
        ('pending', 'Đang chờ'), ('sending', 'Đang gửi'), ('sent', 'Đã gửi'), ('failed', 'Thất bại')], verbose_name='Trạng thái')
    attempt_count = models.PositiveIntegerField(default=0, verbose_name='Số lần gửi')
    updated_at = models.DateTimeField(default=timezone.now, verbose_name='Cập nhật lúc')
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name='Gửi lúc')
    error_code = models.CharField(max_length=80, blank=True, verbose_name='Mã lỗi')

    class Meta:
        verbose_name = 'Email giao dịch'
        verbose_name_plural = 'Email giao dịch'
