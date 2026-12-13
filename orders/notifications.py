from datetime import timedelta
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from analytics.models import AuditLog
from .models import EmailDelivery


def send_order_email(order_id):
    with transaction.atomic():
        delivery = EmailDelivery.objects.select_for_update(of=('self',)).select_related('order__buyer').get(order_id=order_id)
        if delivery.status == 'sent':
            return
        if delivery.status == 'sending' and delivery.updated_at > timezone.now() - timedelta(minutes=5):
            return
        delivery.status = 'sending'
        delivery.attempt_count += 1
        delivery.updated_at = timezone.now()
        delivery.save()
    try:
        if settings.EMAIL_BACKEND.endswith(('dummy.EmailBackend', 'console.EmailBackend')):
            raise ValueError('Email delivery backend not configured')
        order = delivery.order
        count = send_mail(f'FolioMarket: xác nhận đơn {order}',
            f'Đơn {order} đã thanh toán {order.total_vnd:,} VND.\n'
            f'Tải template và kích hoạt license tại {settings.PUBLIC_BASE_URL}/library/\n'
            f'Chứng từ PDF (cần đăng nhập): {settings.PUBLIC_BASE_URL}/orders/{order.pk}/receipt/\n'
            'Đây là giao dịch VNPay Sandbox phục vụ đồ án.', settings.DEFAULT_FROM_EMAIL, [order.buyer.email])
        if count != 1:
            raise RuntimeError('Email not accepted')
        delivery.status = 'sent'
        delivery.sent_at = timezone.now()
        delivery.error_code = ''
    except Exception as exc:
        delivery.status = 'failed'
        delivery.error_code = type(exc).__name__
    delivery.updated_at = timezone.now()
    delivery.save(update_fields=['status', 'sent_at', 'error_code', 'updated_at'])
    AuditLog.objects.create(action='Email xác nhận đơn', target=str(order_id), outcome=delivery.status)
