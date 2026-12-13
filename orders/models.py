import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class Order(models.Model):
    STATUS = [('pending', 'Chờ xác nhận'), ('paid', 'Đã thanh toán'), ('cancelled', 'Đã hủy'), ('expired', 'Hết hạn')]
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(max_length=12, choices=STATUS, default='pending', db_index=True)
    checkout_token = models.UUIDField(default=uuid.uuid4, unique=True)
    total_vnd = models.PositiveIntegerField()
    affiliate = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='referred_orders')
    source = models.CharField(max_length=100, default='direct')
    medium = models.CharField(max_length=100, blank=True)
    campaign = models.CharField(max_length=200, blank=True)
    session_identifier = models.CharField(max_length=64, blank=True)
    device_type = models.CharField(max_length=10, default='unknown')
    created_at = models.DateTimeField(default=timezone.now)
    paid_at = models.DateTimeField(null=True, blank=True, db_index=True)
    is_simulated = models.BooleanField(default=False)

    def __str__(self):
        return f'FM{self.pk:05d}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name='items')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    version = models.ForeignKey('catalog.ProductVersion', on_delete=models.PROTECT)
    title = models.CharField(max_length=200)
    category = models.ForeignKey('catalog.Category', on_delete=models.PROTECT)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    unit_price_vnd = models.PositiveIntegerField()
    author_amount = models.PositiveIntegerField()
    affiliate_amount = models.PositiveIntegerField()
    platform_amount = models.PositiveIntegerField()
    is_simulated = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['order', 'product'], name='one_product_per_order'),
            models.CheckConstraint(condition=models.Q(unit_price_vnd=models.F('author_amount') + models.F('affiliate_amount') + models.F('platform_amount')), name='shares_equal_price')]


class PaymentAttempt(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name='attempts')
    merchant_reference = models.CharField(max_length=100, unique=True)
    expected_amount = models.PositiveIntegerField()
    status = models.CharField(max_length=15, choices=[('pending', 'Đang chờ'), ('succeeded', 'Thành công'), ('failed', 'Thất bại')])
    created_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)
    failure_code = models.CharField(max_length=50, blank=True)
    is_simulated = models.BooleanField(default=False)
    expires_at = models.DateTimeField(null=True, blank=True)
    provider_transaction_id = models.CharField(max_length=32, null=True, blank=True, unique=True)
    currency = models.CharField(max_length=3, default='VND')
    last_queried_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['order'], condition=models.Q(status='pending'),
                                              name='one_pending_attempt_per_order')]


class License(models.Model):
    order_item = models.OneToOneField(OrderItem, on_delete=models.PROTECT, related_name='license')
    key = models.UUIDField(default=uuid.uuid4, unique=True)
    status = models.CharField(max_length=15, choices=[('issued', 'Chưa kích hoạt'), ('active', 'Đã kích hoạt'), ('revoked', 'Đã thu hồi')], default='issued')
    domain = models.CharField(max_length=253, blank=True)
    issued_at = models.DateTimeField(default=timezone.now)
    activated_at = models.DateTimeField(null=True, blank=True)
    revoked_reason = models.TextField(blank=True)
    is_simulated = models.BooleanField(default=False)
    payload = models.JSONField(default=dict, blank=True)
    signature = models.TextField(blank=True)
    signing_key_id = models.CharField(max_length=100, blank=True)


class Download(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    version = models.ForeignKey('catalog.ProductVersion', on_delete=models.PROTECT)
    license = models.ForeignKey(License, null=True, blank=True, on_delete=models.PROTECT)
    occurred_at = models.DateTimeField(default=timezone.now)
    source = models.CharField(max_length=100, default='direct')
    medium = models.CharField(max_length=100, blank=True)
    campaign = models.CharField(max_length=200, blank=True)
    is_simulated = models.BooleanField(default=False)


class EmailDelivery(models.Model):
    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name='email_delivery')
    status = models.CharField(max_length=12, default='pending', choices=[
        ('pending', 'Đang chờ'), ('sending', 'Đang gửi'), ('sent', 'Đã gửi'), ('failed', 'Thất bại')])
    attempt_count = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(default=timezone.now)
    sent_at = models.DateTimeField(null=True, blank=True)
    error_code = models.CharField(max_length=80, blank=True)
