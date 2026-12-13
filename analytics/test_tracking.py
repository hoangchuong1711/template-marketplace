import base64
import io
import json
import uuid
from datetime import timedelta
from django.core.cache import cache
from django.core.management import call_command
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings, Client
from django.utils import timezone
from accounts.models import User
from catalog.models import Category, Product, ProductVersion, VersionAsset
from orders.models import Order, PaymentAttempt
from orders import vnpay
from .forms import ReportFilterForm
from .models import Event
from .traffic import traffic_summary


@override_settings(VNPAY_TMN_CODE='TESTCODE', VNPAY_HASH_SECRET='test-secret',
    VNPAY_PAYMENT_URL='https://sandbox.vnpayment.vn/paymentv2/vpcpay.html',
    VNPAY_QUERY_URL='https://sandbox.vnpayment.vn/merchant_webapi/api/transaction',
    VNPAY_RETURN_URL='https://shop.example/payments/vnpay/return/', LICENSE_KEY_ID='test-key',
    LICENSE_PRIVATE_KEY_BASE64=base64.b64encode(b'x' * 32).decode())
class TrackingTests(TestCase):
    def setUp(self):
        cache.clear()
        self.author = User.objects.create_user(username='author', email='author@example.test')
        self.buyer = User.objects.create_user(username='buyer', email='buyer@example.test')
        self.category = Category.objects.create(name='Blog', slug='blog')
        self.product = Product.objects.create(author=self.author, category=self.category, slug='blog')
        self.version = ProductVersion.objects.create(product=self.product, title='Blog', version_label='1', price_vnd=100001, status='approved')
        self.product.current_version = self.version
        self.product.save()
        VersionAsset.objects.create(version=self.version, zip_data=b'fixture', sha256='fixture')

    def test_utm_survives_login_and_purchase_uses_order_snapshot(self):
        affiliate = User.objects.create_user(username='ref', email='ref@example.test', affiliate_code='REF')
        affiliate.groups.add(Group.objects.create(name='Affiliate'))
        response = self.client.get('/templates/blog/?ref=REF&utm_source=tiktok&utm_medium=social&utm_campaign=launch', HTTP_USER_AGENT='iPhone Mobile')
        identity = self.client.session['analytics_session']
        self.client.force_login(self.buyer)
        self.client.post(f'/cart/add/{self.product.pk}/')
        self.client.get('/checkout/')
        self.client.post('/checkout/', {'checkout_token': self.client.session['checkout_token'], 'accept_terms': 'yes'}, HTTP_USER_AGENT='iPhone Mobile')
        order = Order.objects.get()
        self.assertEqual((order.source, order.medium, order.campaign, order.affiliate), ('tiktok','social','launch',affiliate))
        self.assertEqual(order.session_identifier, identity)
        self.assertEqual(order.items.get().affiliate_amount, 10000)
        self.client.get('/?utm_source=changed')
        attempt = PaymentAttempt.objects.get()
        # Pure settlement function is tested here; signature boundary has separate payment tests.
        vnpay.apply_result({'vnp_TxnRef': attempt.merchant_reference, 'vnp_Amount': '10000100',
            'vnp_ResponseCode': '00', 'vnp_TransactionStatus': '00', 'vnp_TransactionNo': '919191'})
        purchase = Event.objects.get(name='purchase')
        self.assertEqual((purchase.source,purchase.campaign,purchase.device_type), ('tiktok','launch','mobile'))
        self.assertIn(('tiktok', 'tiktok'), ReportFilterForm().fields['source'].choices)

    def test_expired_campaign_and_self_ref_do_not_attribute(self):
        self.buyer.affiliate_code = 'SELF'
        self.buyer.save()
        self.buyer.groups.add(Group.objects.create(name='Affiliate'))
        self.client.force_login(self.buyer)
        session = self.client.session
        session['campaign_attribution'] = {'source':'old', 'medium':'old', 'campaign':'old',
            'time':(timezone.now()-timedelta(days=31)).isoformat()}
        session.save()
        page = self.client.get('/templates/blog/?ref=SELF')
        from django.core import signing
        context = signing.loads(page.context['browser_tracking']['token'],salt='public-page-event')
        self.assertEqual(context['source'], 'direct')
        self.assertNotIn('affiliate', self.client.session)

    def test_browser_events_whitelist_idempotency_session_and_csrf(self):
        response = self.client.get('/templates/blog/')
        token = response.context['browser_tracking']['token']
        data = {'token':token,'event_id':str(uuid.uuid4()),'name':'product_view'}
        for _ in range(2):
            self.assertEqual(self.client.post('/events/', data=json.dumps(data), content_type='application/json').status_code,200)
        self.assertEqual(Event.objects.filter(name='product_view').count(),1)
        data['name'] = 'purchase'
        self.assertEqual(self.client.post('/events/',data=json.dumps(data),content_type='application/json').status_code,400)
        data['name'] = 'page_view'
        self.assertEqual(Client().post('/events/',data=json.dumps(data),content_type='application/json').status_code,400)
        self.assertEqual(Client(enforce_csrf_checks=True).post('/events/',data=json.dumps(data),content_type='application/json').status_code,403)
        data['user_id'] = self.buyer.pk
        self.assertEqual(self.client.post('/events/',data=json.dumps(data),content_type='application/json').status_code,400)

    def test_throttle_and_no_private_page_token(self):
        response = self.client.get('/')
        token = response.context['browser_tracking']['token']
        cache.set('tracking:'+self.client.session['analytics_session'],120,60)
        self.assertEqual(self.client.post('/events/', data=json.dumps({'token':token,'name':'page_view','event_id':str(uuid.uuid4())}), content_type='application/json').status_code,429)
        self.client.force_login(self.buyer)
        self.assertNotContains(self.client.get('/library/'), 'id="browser-tracking"')

    @override_settings(DEMO_MODE=True)
    def test_nonbuyer_seed_is_repeatable_and_separate_from_real(self):
        self.product.is_simulated = True
        self.product.save()
        Event.objects.create(event_id='foliomarket-seed-v1',name='seed_complete',is_simulated=True,
            occurred_at=timezone.now()-timedelta(days=20))
        Event.objects.create(event_id='real',name='page_view',source='tiktok',session_identifier='real-session')
        for _ in range(2):
            call_command('enrich_demo_traffic',stdout=io.StringIO())
        self.assertEqual(Event.objects.filter(event_id__startswith='seed-traffic-v1:').count(),360)
        self.assertEqual(traffic_summary({'data':'real'})['sessions'],1)
        self.assertEqual(traffic_summary({'data':'simulated'})['sessions'],180)
        self.assertEqual(traffic_summary({'data':'real','source':'facebook'})['counts']['page_view'],0)
