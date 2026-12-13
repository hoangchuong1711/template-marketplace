from django.test import TestCase
from django.utils import timezone
from accounts.models import User
from catalog.models import Category, Product, ProductVersion
from .models import Order, OrderItem, License
from .receipts import build_receipt, register_fonts


class ReceiptTests(TestCase):
    def setUp(self):
        self.buyer=User.objects.create_user(username='buyer',email='buyer@example.test',first_name='Nguyễn Lê Hoàng Chương')
        self.other=User.objects.create_user(username='other',email='other@example.test')
        category=Category.objects.create(name='Blog',slug='blog')
        self.product=Product.objects.create(author=self.other,category=category,slug='test')
        self.version=ProductVersion.objects.create(product=self.product,title='Thiết kế tiếng Việt & HTML',version_label='1',status='approved')
        self.order=Order.objects.create(buyer=self.buyer,status='paid',paid_at=timezone.now(),total_vnd=149000)
        self.item=OrderItem.objects.create(order=self.order,product=self.product,version=self.version,title=self.version.title,
            category=category,author=self.other,unit_price_vnd=149000,author_amount=104300,affiliate_amount=0,platform_amount=44700)
        self.license=License.objects.create(order_item=self.item,signing_key_id='test-key')

    def test_owner_receipt_and_unicode_font(self):
        self.client.force_login(self.buyer)
        response=self.client.get(f'/orders/{self.order.pk}/receipt/')
        self.assertEqual(response.status_code,200)
        self.assertTrue(b''.join(response.streaming_content).startswith(b'%PDF-'))
        self.assertEqual(response['Cache-Control'],'private, no-store')
        self.assertIn('attachment',response['Content-Disposition'])
        register_fonts()
        from reportlab.pdfbase import pdfmetrics
        characters=pdfmetrics.getFont('FolioSans').face.charToGlyph
        for char in 'Nguyễn Lê Hoàng Chương xác nhận giấy phép đồng':
            self.assertIn(ord(char),characters)

    def test_other_buyer_pending_and_simulated_orders_cannot_get_receipt(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(f'/orders/{self.order.pk}/receipt/').status_code,404)
        self.client.force_login(self.buyer)
        self.order.status='pending'
        self.order.save()
        self.assertEqual(self.client.get(f'/orders/{self.order.pk}/receipt/').status_code,404)
        self.order.status='paid'
        self.order.is_simulated=True
        self.order.save()
        self.assertEqual(self.client.get(f'/orders/{self.order.pk}/receipt/').status_code,404)

    def test_markup_is_text_and_missing_license_does_not_claim_complete_receipt(self):
        self.item.title='<img src="https://example.test/private"> & tên'
        self.item.save()
        self.assertTrue(build_receipt(self.order,[self.license]).read().startswith(b'%PDF-'))
        self.license.delete()
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get(f'/orders/{self.order.pk}/receipt/').status_code,409)
