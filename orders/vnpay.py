import hashlib
import hmac
import ipaddress
import json
import logging
import uuid
from datetime import timedelta
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET

from analytics.models import AuditLog, Event
from .models import Order, PaymentAttempt, License, EmailDelivery
from .signing import private_key, sign_license

logger = logging.getLogger(__name__)


def checksum(value):
    return hmac.new(settings.VNPAY_HASH_SECRET.encode('utf-8'), value.encode('utf-8'), hashlib.sha512).hexdigest()


def valid_signature(parameters):
    if not settings.VNPAY_HASH_SECRET or not settings.VNPAY_TMN_CODE:
        return False
    fields = {}
    for key in parameters:
        if not key.startswith('vnp_'):
            continue
        if len(parameters.getlist(key)) != 1:
            return False
        if key not in ('vnp_SecureHash', 'vnp_SecureHashType'):
            fields[key] = parameters[key]
    if fields.get('vnp_TmnCode') != settings.VNPAY_TMN_CODE:
        return False
    expected = checksum(urlencode(sorted(fields.items())))
    return hmac.compare_digest(expected.encode(), parameters.get('vnp_SecureHash', '').lower().encode())


def configuration_error():
    if not all([settings.VNPAY_TMN_CODE, settings.VNPAY_HASH_SECRET, settings.VNPAY_RETURN_URL,
                settings.VNPAY_PAYMENT_URL, settings.VNPAY_QUERY_URL]):
        return 'Chưa cấu hình đủ kết nối VNPay Sandbox.'
    for url in [settings.VNPAY_PAYMENT_URL, settings.VNPAY_QUERY_URL]:
        parts = urlsplit(url)
        if parts.scheme != 'https' or parts.hostname not in {'sandbox.vnpayment.vn', 'pay.vnpaytest.vn'}:
            return 'URL VNPay phải thuộc môi trường Sandbox.'
    if not 1 <= settings.VNPAY_EXPIRE_MINUTES <= 15:
        return 'Thời hạn thanh toán Sandbox phải từ 1 đến 15 phút.'
    try:
        private_key()
    except ImproperlyConfigured:
        return 'Chưa cấu hình khóa ký license. Vui lòng liên hệ quản trị viên.'
    return ''


def client_ip(request):
    try:
        return str(ipaddress.ip_address(request.META.get('REMOTE_ADDR', '127.0.0.1')))
    except ValueError:
        return '127.0.0.1'


def gateway_time(value):
    return value.astimezone(ZoneInfo('Asia/Ho_Chi_Minh')).strftime('%Y%m%d%H%M%S')


def new_attempt(order):
    now = timezone.now()
    return PaymentAttempt.objects.create(order=order, merchant_reference=uuid.uuid4().hex,
        expected_amount=order.total_vnd, status='pending', created_at=now,
        expires_at=now + timedelta(minutes=settings.VNPAY_EXPIRE_MINUTES))


def payment_url(attempt, ip):
    fields = {'vnp_Version': '2.1.0', 'vnp_Command': 'pay', 'vnp_TmnCode': settings.VNPAY_TMN_CODE,
        'vnp_Amount': str(attempt.expected_amount * 100), 'vnp_CurrCode': 'VND',
        'vnp_TxnRef': attempt.merchant_reference, 'vnp_OrderInfo': f'Thanh toan don FM{attempt.order_id}',
        'vnp_OrderType': 'other', 'vnp_Locale': 'vn', 'vnp_ReturnUrl': settings.VNPAY_RETURN_URL,
        'vnp_IpAddr': ip, 'vnp_CreateDate': gateway_time(attempt.created_at),
        'vnp_ExpireDate': gateway_time(attempt.expires_at)}
    query = urlencode(sorted(fields.items()))
    return settings.VNPAY_PAYMENT_URL + '?' + query + '&vnp_SecureHash=' + checksum(query)


def apply_result(fields):
    """Only accepts fields after IPN or querydr signature verification."""
    attempt = PaymentAttempt.objects.filter(merchant_reference=fields.get('vnp_TxnRef'), is_simulated=False).first()
    if not attempt:
        return '01'
    amount = fields.get('vnp_Amount', '')
    if not amount.isascii() or not amount.isdigit() or int(amount) != attempt.expected_amount * 100:
        return '04'
    if attempt.currency != 'VND' or fields.get('vnp_CurrCode', 'VND') != 'VND':
        return '04'
    response = fields.get('vnp_ResponseCode', '')
    status = fields.get('vnp_TransactionStatus', '')
    if len(response) != 2 or len(status) != 2 or not response.isdigit() or not status.isdigit():
        return '99'
    # Unknown, processing, suspicious and refund states need manual review.
    # Only a definitive failed payment (02) may enable a new attempt.
    if status not in {'00', '02'} or (status == '00' and response != '00'):
        return '99'
    success = response == '00' and status == '00'
    provider_id = fields.get('vnp_TransactionNo', '')
    if success and (not provider_id.isascii() or not provider_id.isdigit() or provider_id == '0' or len(provider_id) > 15):
        return '99'
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=attempt.order_id)
        attempt = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
        if attempt.status == 'succeeded' or (attempt.status == 'failed' and not success):
            return '02'
        if order.is_simulated or order.total_vnd != attempt.expected_amount:
            return '04'
        if success:
            if PaymentAttempt.objects.filter(provider_transaction_id=provider_id).exclude(pk=attempt.pk).exists():
                return '99'
            attempt.status = 'succeeded'
            attempt.provider_transaction_id = provider_id
            attempt.failure_code = ''
            if order.status == 'paid':
                AuditLog.objects.create(action='Thanh toán trùng', target=str(order.pk), outcome='Cần xử lý thủ công')
            else:
                if order.status in {'cancelled', 'expired'}:
                    AuditLog.objects.create(action='Thanh toán đến muộn', target=str(order.pk), outcome='Khôi phục paid')
                items = list(order.items.select_related('version'))
                if not items or sum(item.unit_price_vnd for item in items) != order.total_vnd:
                    return '04'
                for item in items:
                    license, _ = License.objects.get_or_create(order_item=item)
                    sign_license(license)
                order.status = 'paid'
                order.paid_at = timezone.now()
                order.save(update_fields=['status', 'paid_at'])
                Event.objects.get_or_create(event_id=f'purchase:{order.pk}', defaults={
                    'name': 'purchase', 'user_id': order.buyer_id, 'order': order,
                    **{key: getattr(order, key) for key in ['source', 'medium', 'campaign', 'session_identifier', 'device_type']}})
                EmailDelivery.objects.get_or_create(order=order)
                from .notifications import send_order_email
                transaction.on_commit(lambda: send_order_email(order.pk), robust=True)
        else:
            attempt.status = 'failed'
            attempt.failure_code = response + '/' + status
        attempt.resolved_at = timezone.now()
        attempt.save(update_fields=['status', 'provider_transaction_id', 'failure_code', 'resolved_at'])
        AuditLog.objects.create(action='VNPay xác nhận', target=attempt.merchant_reference, outcome=attempt.status)
    return '00'


@require_GET
def ipn(request):
    if not settings.VNPAY_HASH_SECRET or not settings.VNPAY_TMN_CODE:
        return JsonResponse({'RspCode': '99', 'Message': 'Merchant not configured'})
    if not valid_signature(request.GET):
        AuditLog.objects.create(action='VNPay IPN', outcome='Chữ ký không hợp lệ')
        return JsonResponse({'RspCode': '97', 'Message': 'Invalid signature'})
    try:
        code = apply_result(request.GET)
    except Exception as exc:
        logger.error('VNPay IPN processing failed: %s', type(exc).__name__)
        code = '99'
    labels = {'00': 'Confirm Success', '01': 'Order not found', '02': 'Already confirmed',
              '04': 'Invalid amount', '99': 'Unable to confirm'}
    return JsonResponse({'RspCode': code, 'Message': labels[code]})


@require_GET
def payment_return(request):
    if not request.GET:
        return render(request, 'orders/vnpay_return.html', {'payment_message': 'Chưa có thông tin giao dịch.'})
    if not valid_signature(request.GET):
        return render(request, 'orders/vnpay_return.html', {
            'payment_message': 'Không xác minh được thông tin trả về từ VNPay.'}, status=400)
    attempt = PaymentAttempt.objects.filter(merchant_reference=request.GET.get('vnp_TxnRef'), is_simulated=False).first()
    if not attempt:
        return render(request, 'orders/vnpay_return.html', {'payment_message': 'Không tìm thấy giao dịch.'}, status=404)
    return redirect('payment_result', order_id=attempt.order_id)


QUERY_REQUEST_FIELDS = ['vnp_RequestId', 'vnp_Version', 'vnp_Command', 'vnp_TmnCode', 'vnp_TxnRef',
                        'vnp_TransactionDate', 'vnp_CreateDate', 'vnp_IpAddr', 'vnp_OrderInfo']
QUERY_RESPONSE_FIELDS = ['vnp_ResponseId', 'vnp_Command', 'vnp_ResponseCode', 'vnp_Message', 'vnp_TmnCode',
    'vnp_TxnRef', 'vnp_Amount', 'vnp_BankCode', 'vnp_PayDate', 'vnp_TransactionNo', 'vnp_TransactionType',
    'vnp_TransactionStatus', 'vnp_OrderInfo', 'vnp_PromotionCode', 'vnp_PromotionAmount']


def reconcile(attempt, ip):
    if attempt.is_simulated or configuration_error():
        return 'Không thể đối soát giao dịch này.'
    now = timezone.now()
    with transaction.atomic():
        locked = PaymentAttempt.objects.select_for_update().get(pk=attempt.pk)
        if locked.last_queried_at and locked.last_queried_at > now - timedelta(minutes=5):
            return 'Vừa kiểm tra giao dịch. Vui lòng đợi 5 phút trước khi kiểm tra lại.'
        locked.last_queried_at = now
        locked.save(update_fields=['last_queried_at'])
    fields = {'vnp_RequestId': uuid.uuid4().hex, 'vnp_Version': '2.1.0', 'vnp_Command': 'querydr',
        'vnp_TmnCode': settings.VNPAY_TMN_CODE, 'vnp_TxnRef': attempt.merchant_reference,
        'vnp_TransactionDate': gateway_time(attempt.created_at), 'vnp_CreateDate': gateway_time(now),
        'vnp_IpAddr': ip, 'vnp_OrderInfo': f'Kiem tra don FM{attempt.order_id}'}
    fields['vnp_SecureHash'] = checksum('|'.join(fields[key] for key in QUERY_REQUEST_FIELDS))
    request = Request(settings.VNPAY_QUERY_URL, data=json.dumps(fields).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urlopen(request, timeout=10) as response:
            result = json.loads(response.read(65536))
        if not isinstance(result, dict) or any(not isinstance(v, str) for v in result.values()):
            raise ValueError('Invalid response')
        expected = checksum('|'.join(result.get(key, '') for key in QUERY_RESPONSE_FIELDS))
        if not hmac.compare_digest(expected.encode(), result.get('vnp_SecureHash', '').lower().encode()):
            raise ValueError('Invalid signature')
        if (result.get('vnp_TmnCode') != settings.VNPAY_TMN_CODE or result.get('vnp_Command') != 'querydr'
                or result.get('vnp_TxnRef') != attempt.merchant_reference):
            raise ValueError('Invalid transaction')
        if result.get('vnp_ResponseCode') != '00':
            return 'VNPay chưa trả kết quả xác định. Đơn giữ nguyên trạng thái, không thanh toán lại.'
        if result.get('vnp_TransactionType') != '01':
            raise ValueError('Invalid transaction type')
        code = apply_result(result)
        if code in {'00', '02'}:
            return 'Đã cập nhật kết quả từ VNPay. Xem trạng thái đơn bên dưới.'
        return 'Giao dịch chưa đủ điều kiện xác nhận. Vui lòng kiểm tra lại sau.'
    except Exception as exc:
        logger.error('VNPay reconciliation failed: %s', type(exc).__name__)
        AuditLog.objects.create(action='VNPay đối soát', target=attempt.merchant_reference, outcome='Chưa xác định kết quả')
        return 'Chưa lấy được kết quả hợp lệ từ VNPay. Đơn giữ nguyên trạng thái.'
