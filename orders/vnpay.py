"""VNPay callback boundary used while preparing the Sandbox merchant."""

import hashlib
import hmac
from urllib.parse import urlencode

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET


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
    signed_data = urlencode(sorted(fields.items()))
    expected = hmac.new(settings.VNPAY_HASH_SECRET.encode('utf-8'),
                        signed_data.encode('utf-8'), hashlib.sha512).hexdigest()
    supplied = parameters.get('vnp_SecureHash', '')
    return hmac.compare_digest(expected.encode('ascii'), supplied.lower().encode('utf-8'))


@require_GET
def ipn(request):
    # Acknowledging success would stop VNPay retrying before fulfillment exists.
    if not settings.VNPAY_HASH_SECRET or not settings.VNPAY_TMN_CODE:
        return JsonResponse({'RspCode': '99', 'Message': 'Merchant not configured'})
    if not valid_signature(request.GET):
        return JsonResponse({'RspCode': '97', 'Message': 'Invalid signature'})
    return JsonResponse({'RspCode': '99', 'Message': 'Payment processing not enabled'})


@require_GET
def payment_return(request):
    configured = bool(settings.VNPAY_HASH_SECRET and settings.VNPAY_TMN_CODE)
    valid = configured and valid_signature(request.GET)
    status = 200
    message = 'Thanh toán Sandbox đang được chuẩn bị. Vui lòng quay lại sau.'
    if request.GET and configured:
        if valid:
            message = 'Đã nhận thông tin từ cổng thanh toán. Hệ thống chưa mở xử lý giao dịch.'
        else:
            message = 'Không xác minh được thông tin trả về từ cổng thanh toán.'
            status = 400
    return render(request, 'orders/vnpay_return.html', {
        'title': 'Kết quả VNPay Sandbox', 'payment_message': message,
    }, status=status)
