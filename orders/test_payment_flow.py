import base64
import io
import json
import zipfile
from datetime import timedelta
from unittest.mock import patch, MagicMock
from urllib.parse import urlencode, urlsplit, parse_qs
from django.test import TestCase, override_settings
from django.utils import timezone
from accounts.models import User
from analytics.models import Event
from catalog.models import Category, Product, ProductVersion, VersionAsset
from catalog.assets import validate_zip
from .models import Order, PaymentAttempt, License, EmailDelivery, Download
from . import vnpay
from .signing import signature_valid
from .notifications import send_order_email


@override_settings(VNPAY_TMN_CODE='TESTCODE', VNPAY_HASH_SECRET='test-secret',
    VNPAY_PAYMENT_URL='https://sandbox.vnpayment.vn/paymentv2/vpcpay.html',
    VNPAY_QUERY_URL='https://sandbox.vnpayment.vn/merchant_webapi/api/transaction',
    VNPAY_RETURN_URL='https://shop.example/payments/vnpay/return/', LICENSE_KEY_ID='test-key',
    LICENSE_PRIVATE_KEY_BASE64=base64.b64encode(b'x' * 32).decode(), EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PaymentFlowTests(TestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(username='buyer', email='buyer@example.test')
        self.author = User.objects.create_user(username='author', email='author@example.test')
        category = Category.objects.create(name='Blog', slug='blog')
        self.product = Product.objects.create(author=self.author, category=category, slug='template')
        self.version = ProductVersion.objects.create(product=self.product, title='Template', description='Demo',
            version_label='1', status='approved', price_vnd=100000)
        self.product.current_version = self.version
        self.product.save()
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, 'w') as archive:
            archive.writestr('index.html', '<h1>Test</h1>')
        data = buffer.getvalue()
        VersionAsset.objects.create(version=self.version, zip_data=data, sha256=validate_zip(data))
        self.client.force_login(self.buyer)

    def checkout(self):
        self.client.post(f'/cart/add/{self.product.pk}/')
        self.client.get('/checkout/')
        token = self.client.session['checkout_token']
        response = self.client.post('/checkout/', {'checkout_token': token, 'accept_terms': 'yes', 'total': '1'})
        self.assertEqual(response.status_code, 302)
        return response, token, PaymentAttempt.objects.latest('pk')

    def fields(self, attempt, **changes):
        fields = {'vnp_TmnCode': 'TESTCODE', 'vnp_TxnRef': attempt.merchant_reference,
            'vnp_Amount': str(attempt.expected_amount * 100), 'vnp_ResponseCode': '00',
            'vnp_TransactionStatus': '00', 'vnp_TransactionNo': str(90000 + attempt.pk),
            'vnp_OrderInfo': f'Thanh toan don FM{attempt.order_id}'}
        fields.update(changes)
        return fields

    def callback(self, fields, endpoint='ipn'):
        query = urlencode(sorted(fields.items()))
        return self.client.get(f'/payments/vnpay/{endpoint}/?{query}&vnp_SecureHash={vnpay.checksum(query)}')

    def test_checkout_snapshot_and_repeat_token(self):
        response, token, attempt = self.checkout()
        params = parse_qs(urlsplit(response.url).query)
        self.assertEqual(params['vnp_Amount'], ['10000000'])
        self.assertEqual(params['vnp_CurrCode'], ['VND'])
        self.assertEqual(attempt.order.total_vnd, 100000)
        self.client.post('/checkout/', {'checkout_token': token, 'accept_terms': 'yes'})
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(PaymentAttempt.objects.count(), 1)
        self.assertEqual(License.objects.count(), 0)

    def test_missing_terms_and_forged_token(self):
        self.client.post(f'/cart/add/{self.product.pk}/')
        self.client.get('/checkout/')
        response = self.client.post('/checkout/', {'checkout_token': 'forged', 'accept_terms': 'yes'})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_ipn_duplicate_success_and_download_activation(self):
        _, _, attempt = self.checkout()
        fields = self.fields(attempt)
        self.assertEqual(self.callback(fields).json()['RspCode'], '00')
        self.assertEqual(self.callback(fields).json()['RspCode'], '02')
        self.assertEqual(License.objects.count(), 1)
        self.assertEqual(Event.objects.filter(name='purchase').count(), 1)
        self.assertEqual(EmailDelivery.objects.count(), 1)
        license = License.objects.get()
        self.assertTrue(signature_valid(license))
        self.assertContains(self.client.get('/library/'), 'Tải ZIP')
        self.assertContains(self.client.get(f'/licenses/{license.pk}/'), 'Tải license đã ký')
        self.assertEqual(self.client.get(f'/orders/{attempt.order_id}/').status_code, 200)
        response = self.client.post(f'/downloads/{self.version.pk}/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(b''.join(response.streaming_content).startswith(b'PK'))
        self.assertEqual(Download.objects.count(), 1)
        for _ in range(2):
            self.client.post(f'/licenses/{license.pk}/activate/', {'domain': 'Example.COM'})
        license.refresh_from_db()
        self.assertEqual(license.domain, 'example.com')
        self.assertTrue(signature_valid(license))
        self.assertEqual(Event.objects.filter(name='license_activate').count(), 1)
        self.client.post(f'/licenses/{license.pk}/activate/', {'domain': 'other.com'})
        license.refresh_from_db()
        self.assertEqual(license.domain, 'example.com')
        response = self.client.post('/api/licenses/verify/', data=json.dumps({'license': str(license.key), 'domain': 'example.com'}), content_type='application/json')
        self.assertTrue(response.json()['valid'])
        license.status = 'revoked'
        license.save()
        self.assertEqual(self.client.post(f'/downloads/{self.version.pk}/').status_code, 403)
        self.assertFalse(self.client.post('/api/licenses/verify/', data=json.dumps({'license': str(license.key), 'domain': 'example.com'}), content_type='application/json').json()['valid'])

    def test_invalid_signature_amount_unknown_ref_and_return_do_not_pay(self):
        _, _, attempt = self.checkout()
        self.assertEqual(self.client.get('/payments/vnpay/ipn/?vnp_SecureHash=fake').json()['RspCode'], '97')
        self.assertEqual(self.callback(self.fields(attempt, vnp_Amount='1')).json()['RspCode'], '04')
        self.assertEqual(self.callback(self.fields(attempt, vnp_TxnRef='missing')).json()['RspCode'], '01')
        self.assertEqual(self.callback(self.fields(attempt), endpoint='return').status_code, 302)
        attempt.order.refresh_from_db()
        self.assertEqual(attempt.order.status, 'pending')
        self.assertFalse(License.objects.exists())

    def test_failure_retry_late_success_never_revokes_paid(self):
        _, _, first = self.checkout()
        failure = self.fields(first, vnp_ResponseCode='24', vnp_TransactionStatus='02')
        self.assertEqual(self.callback(failure).json()['RspCode'], '00')
        self.client.post(f'/orders/{first.order_id}/pay/')
        second = PaymentAttempt.objects.latest('pk')
        self.assertNotEqual(first.pk, second.pk)
        self.callback(self.fields(first))
        self.callback(self.fields(second))
        self.callback(failure)
        first.order.refresh_from_db()
        self.assertEqual(first.order.status, 'paid')
        self.assertEqual(License.objects.count(), 1)
        self.assertEqual(Event.objects.filter(name='purchase').count(), 1)

    def test_signing_failure_rolls_back_fulfillment(self):
        _, _, attempt = self.checkout()
        with patch('orders.vnpay.sign_license', side_effect=RuntimeError):
            self.assertEqual(self.callback(self.fields(attempt)).json()['RspCode'], '99')
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, 'pending')
        self.assertFalse(License.objects.exists())
        self.assertFalse(EmailDelivery.objects.exists())

    def test_ownership_and_simulated_rights(self):
        _, _, attempt = self.checkout()
        self.callback(self.fields(attempt))
        license = License.objects.get()
        self.client.force_login(self.author)
        self.assertEqual(self.client.post(f'/downloads/{self.version.pk}/').status_code, 403)
        self.assertEqual(self.client.get(f'/licenses/{license.pk}/payload/').status_code, 404)
        self.assertEqual(self.client.post(f'/licenses/{license.pk}/activate/', {'domain': 'localhost'}).status_code, 404)
        self.assertEqual(self.client.post(f'/orders/{attempt.order_id}/pay/').status_code, 404)

    def test_email_failure_does_not_lose_rights_and_can_retry(self):
        _, _, attempt = self.checkout()
        self.callback(self.fields(attempt))
        with patch('orders.notifications.send_mail', side_effect=OSError):
            send_order_email(attempt.order_id)
        self.assertEqual(EmailDelivery.objects.get().status, 'failed')
        self.assertEqual(License.objects.count(), 1)
        send_order_email(attempt.order_id)
        self.assertEqual(EmailDelivery.objects.get().status, 'sent')

    def test_signed_query_response_confirms_without_ipn(self):
        _, _, attempt = self.checkout()
        fields = self.fields(attempt, vnp_ResponseId='response1', vnp_Command='querydr', vnp_TransactionType='01')
        fields['vnp_SecureHash'] = vnpay.checksum('|'.join(fields.get(key, '') for key in vnpay.QUERY_RESPONSE_FIELDS))
        mocked = MagicMock()
        mocked.__enter__.return_value.read.return_value = json.dumps(fields).encode()
        with patch('orders.vnpay.urlopen', return_value=mocked):
            vnpay.reconcile(attempt, '127.0.0.1')
        attempt.order.refresh_from_db()
        self.assertEqual(attempt.order.status, 'paid')

    def test_query_timeout_keeps_pending_and_blocks_new_attempt(self):
        _, _, attempt = self.checkout()
        with patch('orders.vnpay.urlopen', side_effect=TimeoutError):
            vnpay.reconcile(attempt, '127.0.0.1')
        attempt.refresh_from_db()
        attempt.expires_at = timezone.now() - timedelta(minutes=1)
        attempt.save()
        self.client.post(f'/orders/{attempt.order_id}/pay/')
        self.client.post(f'/orders/{attempt.order_id}/cancel/')
        self.assertEqual(PaymentAttempt.objects.count(), 1)
        attempt.order.refresh_from_db()
        self.assertEqual(attempt.order.status, 'pending')

    def test_unresolved_status_does_not_enable_retry(self):
        _, _, attempt = self.checkout()
        self.assertEqual(self.callback(self.fields(attempt, vnp_ResponseCode='07', vnp_TransactionStatus='07')).json()['RspCode'], '99')
        attempt.refresh_from_db()
        self.assertEqual(attempt.status, 'pending')
        self.client.post(f'/orders/{attempt.order_id}/pay/')
        self.assertEqual(PaymentAttempt.objects.count(), 1)

    def test_free_download_and_owned_unlisted_version(self):
        _, _, attempt = self.checkout()
        self.callback(self.fields(attempt))
        self.product.is_listed = False
        self.product.save()
        response = self.client.post(f'/downloads/{self.version.pk}/')
        self.assertEqual(response.status_code, 200)
        response.close()
        self.product.is_listed = True
        self.product.save()
        self.version.price_vnd = 0
        self.version.save()
        self.client.force_login(self.author)
        response = self.client.post(f'/downloads/{self.version.pk}/')
        self.assertEqual(response.status_code, 200)
        response.close()
        self.assertTrue(Event.objects.filter(name='free_download', user=self.author).exists())

    def test_reconciliation_rejects_forged_response(self):
        _, _, attempt = self.checkout()
        mocked = MagicMock()
        mocked.__enter__.return_value.read.return_value = json.dumps(self.fields(attempt)).encode()
        with patch('orders.vnpay.urlopen', return_value=mocked):
            vnpay.reconcile(attempt, '127.0.0.1')
        attempt.order.refresh_from_db()
        self.assertEqual(attempt.order.status, 'pending')
        self.assertFalse(License.objects.exists())
