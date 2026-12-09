from django.test import TestCase
from django.utils import timezone
from accounts.models import User
from catalog.models import Category, Product, ProductVersion
from .models import Order, OrderItem, License


class OrderTests(TestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(username='buyer', email='buyer@example.test')
        self.author = User.objects.create_user(username='author', email='author@example.test')
        self.category = Category.objects.create(name='Blog', slug='blog')
        self.product = Product.objects.create(author=self.author, category=self.category, slug='blog')
        self.version = ProductVersion.objects.create(product=self.product, title='Blog', description='Text', version_label='1', status='approved', price_vnd=100000)
        self.product.current_version = self.version
        self.product.save()

    def test_cart_unique_remove_and_server_price(self):
        url = f'/cart/add/{self.product.pk}/'
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url, {'price': 1})
        self.client.post(url, {'price': 1})
        self.assertEqual(len(self.client.session['cart']), 1)
        self.assertContains(self.client.get('/cart/'), '100.000 ₫')
        self.client.post(f'/cart/remove/{self.product.pk}/')
        self.assertEqual(self.client.session['cart'], {})

    def test_free_self_and_unpublished_not_buyable(self):
        self.client.force_login(self.author)
        self.client.post(f'/cart/add/{self.product.pk}/')
        self.assertFalse(self.client.session.get('cart'))
        self.client.force_login(self.buyer)
        self.version.price_vnd = 0
        self.version.save()
        self.client.post(f'/cart/add/{self.product.pk}/')
        self.assertFalse(self.client.session.get('cart'))
        self.version.status = 'draft'
        self.version.save()
        self.assertEqual(self.client.post(f'/cart/add/{self.product.pk}/').status_code, 404)

    def test_checkout_blocked_without_integrations_or_after_price_change(self):
        self.client.force_login(self.buyer)
        self.client.post(f'/cart/add/{self.product.pk}/')
        self.assertEqual(self.client.get('/checkout/').status_code, 200)
        self.assertEqual(self.client.post('/checkout/', {'status': 'paid'}).status_code, 503)
        self.assertFalse(Order.objects.exists())
        self.version.price_vnd += 1
        self.version.save()
        self.assertRedirects(self.client.get('/checkout/'), '/cart/', fetch_redirect_response=False)
        self.client.post('/cart/refresh/')
        self.assertEqual(self.client.get('/checkout/').status_code, 200)

    def test_order_license_ownership_and_query_cannot_pay(self):
        order = Order.objects.create(buyer=self.buyer, status='paid', total_vnd=100000, paid_at=timezone.now())
        item = OrderItem.objects.create(order=order, product=self.product, version=self.version, title='Blog', category=self.category,
            author=self.author, unit_price_vnd=100000, author_amount=70000, affiliate_amount=0, platform_amount=30000)
        license = License.objects.create(order_item=item)
        self.client.force_login(self.author)
        for url in [f'/orders/{order.pk}/', f'/licenses/{license.pk}/', f'/payments/results/{order.pk}/']:
            self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get(f'/licenses/{license.pk}/').status_code, 200)
        order.status = 'pending'
        order.save()
        self.assertContains(self.client.get(f'/payments/results/{order.pk}/?status=paid&vnp_ResponseCode=00'), 'Đang chờ xác nhận')
        self.assertEqual(self.client.get(f'/licenses/{license.pk}/').status_code, 404)
        self.assertEqual(self.client.get('/private_media/test.zip').status_code, 404)
