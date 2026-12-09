from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.contrib.auth.models import Group
from accounts.models import User
from catalog.models import Category, Product, ProductVersion
from orders.models import Order, OrderItem, PaymentAttempt, Download
from .models import AffiliateClick
from .reports import dashboard_report


class ReportingTests(TestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(username='buyer', email='buyer@example.test')
        self.author = User.objects.create_user(username='author', email='author@example.test')
        self.category = Category.objects.create(name='Blog', slug='blog')
        self.product = Product.objects.create(author=self.author, category=self.category, slug='blog')
        self.version = ProductVersion.objects.create(product=self.product, title='Blog', version_label='1', price_vnd=100001, status='approved')
        self.product.current_version = self.version
        self.product.save()
        self.now = timezone.now()
        self.order = Order.objects.create(buyer=self.buyer, status='paid', total_vnd=100001, paid_at=self.now-timedelta(days=39), source='direct')
        OrderItem.objects.create(order=self.order, product=self.product, version=self.version, category=self.category, author=self.author,
            title='Blog', unit_price_vnd=100001, author_amount=70000, affiliate_amount=0, platform_amount=30001)

    def test_retries_do_not_duplicate_revenue_and_failed_denominator(self):
        for index, status in enumerate(['failed', 'succeeded', 'pending']):
            PaymentAttempt.objects.create(order=self.order, merchant_reference=str(index), expected_amount=100001, status=status, resolved_at=self.order.paid_at)
        report = dashboard_report({})
        self.assertEqual(report['total'], 100001)
        self.assertEqual(report['platform'], 30001)
        self.assertEqual(report['order_count'], 1)
        self.assertEqual(report['charts'][5]['datasets'][0]['data'], [50.0])
        self.assertEqual(dashboard_report({'data': 'simulated'})['total'], 0)

    def test_cohort_first_download_and_window(self):
        free = ProductVersion.objects.create(product=self.product, version_label='free', title='Free', price_vnd=0)
        Download.objects.create(user=self.buyer, version=free, occurred_at=self.now-timedelta(days=40))
        Download.objects.create(user=self.buyer, version=free, occurred_at=self.now-timedelta(days=38))
        cohort = dashboard_report({})['charts'][2]
        self.assertEqual(sum(cohort['datasets'][0]['data']), 1)
        self.assertEqual(sum(cohort['datasets'][1]['data']), 1)
        self.order.paid_at = self.now-timedelta(days=9)
        self.order.save()
        self.assertEqual(sum(dashboard_report({})['charts'][2]['datasets'][1]['data']), 0)

    def test_affiliate_click_deduplication(self):
        affiliate = User.objects.create_user(username='affiliate', email='affiliate@example.test', affiliate_code='CODE')
        affiliate.groups.add(Group.objects.create(name='Affiliate'))
        for _ in range(2):
            self.client.get('/templates/blog/?ref=CODE')
        self.assertEqual(AffiliateClick.objects.count(), 1)
        self.assertFalse(AffiliateClick.objects.first().is_simulated)

    def test_admin_cannot_manually_mark_paid(self):
        admin = User.objects.create_superuser(username='admin', email='admin@example.test', password='demo')
        self.client.force_login(admin)
        response = self.client.post(f'/admin/orders/order/{self.order.pk}/change/', {'status': 'pending', '_save': 'Save'})
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'paid')
