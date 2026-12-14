from django.conf import settings
from django.db import models
from django.utils import timezone


class AffiliateClick(models.Model):
    affiliate = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, verbose_name='Người giới thiệu')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT, verbose_name='Sản phẩm')
    session_identifier = models.CharField(max_length=100, verbose_name='Mã phiên truy cập')
    occurred_at = models.DateTimeField(default=timezone.now, verbose_name='Thời điểm')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')

    class Meta:
        verbose_name = 'Lượt nhấp Affiliate'
        verbose_name_plural = 'Lượt nhấp Affiliate'


class Event(models.Model):
    event_id = models.CharField(max_length=100, unique=True, verbose_name='Mã sự kiện')
    name = models.CharField(max_length=40, verbose_name='Tên')
    occurred_at = models.DateTimeField(default=timezone.now, verbose_name='Thời điểm')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, verbose_name='Người dùng')
    product = models.ForeignKey('catalog.Product', null=True, blank=True, on_delete=models.PROTECT, verbose_name='Sản phẩm')
    order = models.ForeignKey('orders.Order', null=True, blank=True, on_delete=models.PROTECT, verbose_name='Đơn hàng')
    source = models.CharField(max_length=100, default='direct', verbose_name='Nguồn truy cập')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')
    medium = models.CharField(max_length=100, blank=True, verbose_name='Kênh tiếp thị')
    campaign = models.CharField(max_length=200, blank=True, verbose_name='Chiến dịch')
    session_identifier = models.CharField(max_length=64, blank=True, db_index=True, verbose_name='Mã phiên truy cập')
    device_type = models.CharField(max_length=10, default='unknown', verbose_name='Loại thiết bị')
    page_path = models.CharField(max_length=300, blank=True, verbose_name='Trang truy cập')
    received_at = models.DateTimeField(default=timezone.now, verbose_name='Nhận lúc')

    class Meta:
        verbose_name = 'Sự kiện truy cập'
        verbose_name_plural = 'Sự kiện truy cập'


class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, verbose_name='Người thực hiện')
    action = models.CharField(max_length=100, verbose_name='Thao tác')
    target = models.CharField(max_length=100, blank=True, verbose_name='Đối tượng')
    outcome = models.CharField(max_length=80, verbose_name='Kết quả')
    occurred_at = models.DateTimeField(default=timezone.now, verbose_name='Thời điểm')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')

    class Meta:
        verbose_name = 'Nhật ký quản trị'
        verbose_name_plural = 'Nhật ký quản trị'
