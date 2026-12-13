import hashlib
import hmac
from urllib.parse import urlencode

from django.test import TestCase, override_settings

from .models import Order, License


@override_settings(VNPAY_TMN_CODE='TESTMERCHANT', VNPAY_HASH_SECRET='test-secret')
class SandboxPreparationTests(TestCase):
    def signed_query(self):
        fields = {'vnp_TmnCode': 'TESTMERCHANT', 'vnp_TxnRef': 'test-1',
                  'vnp_Amount': '10000000', 'vnp_ResponseCode': '00',
                  'vnp_TransactionStatus': '00', 'vnp_OrderInfo': 'Thanh toan FM1'}
        query = urlencode(sorted(fields.items()))
        signature = hmac.new(b'test-secret', query.encode(), hashlib.sha512).hexdigest()
        return query + '&vnp_SecureHash=' + signature

    def test_unconfigured_endpoint_is_reachable_and_does_not_confirm(self):
        with override_settings(VNPAY_HASH_SECRET=''):
            response = self.client.get('/payments/vnpay/ipn/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['RspCode'], '99')

    def test_invalid_signature_and_duplicate_fields_are_rejected(self):
        self.assertEqual(self.client.get('/payments/vnpay/ipn/').json()['RspCode'], '97')
        query = self.signed_query() + '&vnp_Amount=1'
        self.assertEqual(self.client.get('/payments/vnpay/ipn/?' + query).json()['RspCode'], '97')
        response = self.client.get('/payments/vnpay/ipn/', {
            'vnp_TmnCode': 'TESTMERCHANT', 'vnp_SecureHash': '\u0111',
        })
        self.assertEqual(response.json()['RspCode'], '97')

    def test_valid_callback_repeats_never_create_rights_during_preparation(self):
        for _ in range(2):
            response = self.client.get('/payments/vnpay/ipn/?' + self.signed_query())
            self.assertEqual(response.json()['RspCode'], '99')
        self.assertFalse(Order.objects.exists())
        self.assertFalse(License.objects.exists())

    def test_return_never_claims_paid_from_query(self):
        self.assertEqual(self.client.get('/payments/vnpay/return/').status_code, 200)
        response = self.client.get('/payments/vnpay/return/?' + self.signed_query())
        self.assertContains(response, 'chưa mở xử lý giao dịch')
        self.assertEqual(self.client.get('/payments/vnpay/return/?status=paid').status_code, 400)
        self.assertFalse(Order.objects.exists())
