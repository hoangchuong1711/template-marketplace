"""Read-only smoke checks against the existing local demo database."""
import os
import sys
from pathlib import Path
from html.parser import HTMLParser

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()

from django.test import Client, override_settings
from django.utils import timezone
from django.db.models import Sum
from accounts.models import User
from catalog.models import Product, ProductVersion
from orders.models import Order, License, Download
from analytics.models import Event
from analytics.reports import dashboard_report


class AssetParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        value = attrs.get('src', '')
        if tag == 'link':
            value = attrs.get('href', '')
        if value.startswith('/static/'):
            self.assets.append(value.removeprefix('/static/'))
        if tag == 'a':
            assert attrs.get('href') != '#', 'Dead placeholder link'


def main():
    client = Client(HTTP_HOST='localhost')
    routes = ['/', '/templates/', '/free/', '/cart/', '/accounts/login/', '/accounts/register/',
              '/templates/?q=no-such-result', '/templates/?maximum=bad']
    routes += [f'/templates/{p.slug}/' for p in Product.objects.filter(current_version__isnull=False)]
    checked = 0

    def visit(url):
        nonlocal checked
        response = client.get(url)
        assert response.status_code == 200, (url, response.status_code)
        parser = AssetParser()
        parser.feed(response.content.decode())
        for asset in parser.assets:
            assert (Path('static') / asset).exists(), asset
        checked += 1

    for route in routes:
        visit(route)
    for role in ['buyer', 'empty', 'author', 'affiliate', 'admin']:
        user = User.objects.get(email=f'{role}@folio.test')
        client.force_login(user)
        visit('/orders/')
        visit('/library/')
        if role == 'buyer':
            for order in Order.objects.filter(buyer=user)[:3]:
                visit(f'/orders/{order.pk}/')
                visit(f'/payments/results/{order.pk}/')
            license = License.objects.filter(order_item__order__buyer=user).first()
            visit(f'/licenses/{license.pk}/')
            product = Product.objects.filter(current_version__price_vnd__gt=0).first()
            client.post(f'/cart/add/{product.pk}/')
            visit('/cart/')
            visit('/checkout/')
        if role == 'author':
            visit('/author/products/')
            visit('/author/products/new/')
            visit('/author/sales/')
            draft = ProductVersion.objects.filter(product__author=user, status='draft').first()
            visit(f'/author/versions/{draft.pk}/edit/')
        if role == 'affiliate':
            visit('/affiliate/')
        if role == 'admin':
            visit('/admin/dashboard/')
            visit('/admin/dashboard/?data=real')
            visit('/admin/dashboard/?start=2020-01-01&end=2020-01-02')
            data = client.get('/admin/dashboard/data/').json()
            assert len(data['charts']) == 6
            assert client.get('/admin/').status_code == 200
        client.logout()
    now = timezone.now()
    for order in Order.objects.filter(is_simulated=True).prefetch_related('items'):
        assert order.created_at <= now
        assert order.total_vnd == sum(i.unit_price_vnd for i in order.items.all())
        if order.status == 'paid':
            assert order.created_at <= order.paid_at <= now
            assert License.objects.filter(order_item__order=order).count() == order.items.count()
        else:
            assert not License.objects.filter(order_item__order=order).exists()
    for license in License.objects.filter(is_simulated=True).select_related('order_item__order'):
        assert license.issued_at >= license.order_item.order.paid_at
        if license.activated_at:
            assert license.issued_at <= license.activated_at <= now
    for download in Download.objects.filter(is_simulated=True).select_related('license__order_item__order'):
        assert download.occurred_at <= now
        if download.license:
            assert download.occurred_at >= download.license.order_item.order.paid_at
    assert not Event.objects.filter(is_simulated=True, occurred_at__gt=now).exists()
    report = dashboard_report({'data': 'simulated'})
    expected = Order.objects.filter(is_simulated=True, status='paid').aggregate(total=Sum('total_vnd'))['total']
    assert report['total'] == expected
    with override_settings(DEBUG=False):
        assert client.get('/not-a-real-page/').status_code == 404
    print(f'PASS: {checked} rendered pages; local assets exist; no placeholder links.')
    print('PASS: order totals, paid/license relationships, download/activation chronology, no future events.')
    print(f'PASS: dashboard = paid order total = {expected:,} VND; 6 database charts.')


if __name__ == '__main__':
    main()
