import calendar
import random
import secrets
from datetime import datetime, date, time, timedelta
from pathlib import Path
from django.conf import settings
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from accounts.models import User
from catalog.models import Category, Product, ProductVersion
from catalog.demo_assets import prepare_demo_asset
from orders.models import Order, OrderItem, PaymentAttempt, License, Download
from analytics.models import Event, AffiliateClick, AuditLog
from analytics.previews import preview_svg


class Command(BaseCommand):
    help = 'Create an isolated, labelled demo dataset; never reset existing data.'

    def add_arguments(self, parser):
        parser.add_argument('--end-date', type=date.fromisoformat, help='Last day of a completed month (YYYY-MM-DD).')
        parser.add_argument('--staging', action='store_true', help='Seed a dedicated staging PostgreSQL database.')

    def handle(self, *args, **options):
        staging = options['staging']
        if staging:
            if not settings.STAGING_SEED_ENABLED or settings.DEBUG or settings.DATABASES['default']['ENGINE'] != 'django.db.backends.postgresql':
                raise CommandError('Staging seed requires explicit opt-in, DEBUG=False and PostgreSQL.')
        elif not settings.DEMO_MODE:
            raise CommandError('Seed requires DJANGO_DEBUG=True and DEMO_MODE=True.')
        if Event.objects.filter(event_id='foliomarket-seed-v1').exists():
            self.stdout.write('Dataset already exists. No changes made.')
            return
        today = timezone.localdate()
        end = options['end_date'] or today.replace(day=1) - timedelta(days=1)
        if end >= today.replace(day=1) or end.day != calendar.monthrange(end.year, end.month)[1]:
            raise CommandError('End date must be the last day of a completed month.')
        start_month = end.year * 12 + end.month - 1 - 5
        start = date(start_month // 12, start_month % 12 + 1, 1)
        start_at = timezone.make_aware(datetime.combine(start, time(8)))
        if User.objects.filter(email__endswith='@folio.test').exists() or Product.objects.filter(slug__startswith='demo-').exists():
            raise CommandError('Demo identifiers already exist; refusing to overwrite existing data.')
        rng = random.Random(42)
        password = None if staging else secrets.token_urlsafe(18)
        previews = Path(settings.BASE_DIR) / 'static' / 'previews'
        if staging:
            if any(not (previews / f'template-{index}.svg').is_file() for index in range(1, 61)):
                raise CommandError('Staging requires the 60 tracked preview assets.')
        else:
            previews.mkdir(parents=True, exist_ok=True)
        with transaction.atomic():
            author_group, _ = Group.objects.get_or_create(name='Tác giả')
            affiliate_group, _ = Group.objects.get_or_create(name='Affiliate')
            users = {}
            for role, name in [('buyer', 'Minh Anh'), ('author', 'Linh Studio'), ('author2', 'An Design'),
                               ('author3', 'Nam Creative'), ('affiliate', 'Quỳnh'), ('admin', 'Quản trị'), ('empty', 'Tài khoản mới')]:
                user = User.objects.create_user(username=f'{role}@folio.test', email=f'{role}@folio.test',
                    password=password, first_name=name, is_simulated=True)
                if role.startswith('author'):
                    user.groups.add(author_group)
                if role == 'affiliate':
                    user.groups.add(affiliate_group)
                    user.affiliate_code = 'FOLIO-DEMO'
                if role == 'admin':
                    user.is_staff = True
                    user.is_superuser = True
                user.save()
                users[role] = user
            buyers = [users['buyer']]
            for index in range(29):
                user = User.objects.create_user(username=f'seed{index}@folio.test', email=f'seed{index}@folio.test',
                    password=None, first_name=f'Người mua mẫu {index+1}', is_simulated=True)
                buyers.append(user)
            category_names = [('Landing page', 'landing-page'), ('Portfolio', 'portfolio'), ('Doanh nghiệp', 'doanh-nghiep'),
                              ('Bán hàng', 'ban-hang'), ('Blog', 'blog'), ('Dashboard', 'dashboard')]
            prefixes = ['Forma', 'Muse', 'Vertex', 'Sora', 'Sunday', 'Metric']
            themes = ['Studio', 'Minimal', 'Creative', 'Essential', 'Modern', 'Fresh', 'Canvas', 'Origin', 'Flow', 'Light']
            paid_products, free_products = [], []
            for index in range(60):
                category_index = index % 6
                category, _ = Category.objects.get_or_create(slug=category_names[category_index][1], defaults={'name': category_names[category_index][0]})
                product = Product.objects.create(author=users[['author', 'author2', 'author3'][index % 3]],
                    category=category, slug=f'demo-{prefixes[category_index].lower()}-{index+1}', is_simulated=True)
                title = prefixes[category_index] + ' ' + themes[index // 6]
                image_path = f'previews/template-{index+1}.svg'
                if not staging:
                    (previews / f'template-{index+1}.svg').write_text(preview_svg(index, title, category_index), encoding='utf-8')
                price = 0 if index >= 48 else rng.choice([149000, 199000, 249000, 299000, 399000, 499000])
                version = ProductVersion.objects.create(product=product, version_label='1.0', title=title,
                    description=f'{title} là thiết kế mẫu dành cho {category.name.lower()}. Bố cục có phân cấp rõ ràng, khoảng trắng thoáng và màu sắc dễ tùy biến.\n\nPreview được tự tạo cho FolioMarket, không sao chép giao diện thương mại. Gói ZIP đi kèm là HTML/CSS tối giản để thử luồng tải, không phải bản đầy đủ của ảnh minh họa.',
                    price_vnd=price, image_path=image_path, status='approved', is_simulated=True)
                prepare_demo_asset(version)
                ProductVersion.objects.filter(pk=version.pk).update(created_at=start_at - timedelta(days=1))
                product.current_version = version
                product.save()
                if price:
                    paid_products.append(product)
                else:
                    free_products.append(product)
                if index < 6:
                    status = ['draft', 'pending_review', 'rejected'][index % 3]
                    ProductVersion.objects.create(product=product, version_label='2.0', title=title + ' / phiên bản mới',
                        description='Bản thử nghiệm cho quy trình quản lý phiên bản.', price_vnd=price,
                        status=status, rejection_reason='Cần bổ sung ảnh xem trước rõ ràng.' if status == 'rejected' else '', is_simulated=True)
            sources = ['direct', 'facebook', 'google', 'newsletter']
            # Cohorts intentionally include converted, unconverted, and prior-paid users.
            for index, buyer in enumerate(buyers):
                when = start_at + timedelta(days=index * 4, hours=1)
                Download.objects.create(user=buyer, version=free_products[index % 12].current_version,
                    occurred_at=when, source=sources[index % 4], is_simulated=True)
            window = (end - start).days - 2
            for index in range(400):
                when = start_at + timedelta(days=(index * 7) % window, hours=index % 12)
                buyer = buyers[index % len(buyers)]
                status = 'paid'
                if index >= 300:
                    status = 'cancelled' if index < 360 else 'expired'
                source = sources[(index // 7) % 4]
                affiliate = users['affiliate'] if index % 3 == 0 else None
                selected = rng.sample(paid_products, 2 if index % 5 == 0 else 1)
                total = sum(p.current_version.price_vnd for p in selected)
                paid_at = when + timedelta(minutes=5) if status == 'paid' else None
                order = Order.objects.create(buyer=buyer, status=status, total_vnd=total, affiliate=affiliate,
                    source=source, created_at=when, paid_at=paid_at, is_simulated=True)
                for product in selected:
                    price = product.current_version.price_vnd
                    author_amount = price * 70 // 100
                    affiliate_amount = price * 10 // 100 if affiliate else 0
                    item = OrderItem.objects.create(order=order, product=product, version=product.current_version,
                        title=product.current_version.title, category=product.category, author=product.author,
                        unit_price_vnd=price, author_amount=author_amount, affiliate_amount=affiliate_amount,
                        platform_amount=price-author_amount-affiliate_amount, is_simulated=True)
                    if status == 'paid':
                        active = index % 3 != 0
                        license = License.objects.create(order_item=item, issued_at=paid_at,
                            status='active' if active else 'issued', domain=f'project-{item.pk}.example.test' if active else '',
                            activated_at=paid_at+timedelta(hours=2) if active else None, is_simulated=True)
                        if index % 2 == 0:
                            Download.objects.create(user=buyer, version=item.version, license=license,
                                occurred_at=paid_at+timedelta(hours=1), source=source, is_simulated=True)
                if affiliate:
                    AffiliateClick.objects.create(affiliate=affiliate, product=selected[0], session_identifier=f'seed-{index}',
                        occurred_at=when-timedelta(minutes=15), is_simulated=True)
                if index % 4 == 0 or status != 'paid':
                    PaymentAttempt.objects.create(order=order, merchant_reference=f'SIM-{index}-failed', expected_amount=total,
                        status='failed', created_at=when, resolved_at=when+timedelta(minutes=2), failure_code='SIM_DECLINED', is_simulated=True)
                if status == 'paid':
                    PaymentAttempt.objects.create(order=order, merchant_reference=f'SIM-{index}-success', expected_amount=total,
                        status='succeeded', created_at=when+timedelta(minutes=3), resolved_at=paid_at, is_simulated=True)
                for offset, event_name in enumerate(['page_view', 'product_view', 'add_to_cart', 'begin_checkout']):
                    Event.objects.create(event_id=f'seed-{index}-{event_name}', name=event_name, user=buyer,
                        product=selected[0], order=order, occurred_at=when-timedelta(minutes=4-offset), source=source, is_simulated=True)
                if status == 'paid':
                    Event.objects.create(event_id=f'seed-{index}-purchase', name='purchase', user=buyer, order=order,
                        occurred_at=paid_at, source=source, is_simulated=True)
                if index % 20 == 0:
                    AuditLog.objects.create(action='Đăng nhập', outcome='Thất bại', occurred_at=when, is_simulated=True)
            Event.objects.create(event_id='foliomarket-seed-v1', name='seed_complete', occurred_at=timezone.make_aware(datetime.combine(end, time(23))), is_simulated=True)
        if not staging:
            local = Path(settings.BASE_DIR) / '.local'
            local.mkdir(exist_ok=True)
            (local / 'demo-accounts.txt').write_text('LOCAL DEMO ONLY\nPassword: ' + password + '\n\n' + '\n'.join(user.email for user in users.values()), encoding='utf-8')
            self.stdout.write('Credentials: .local/demo-accounts.txt')
        self.stdout.write(self.style.SUCCESS(f'Created 60 products (48 paid / 12 free), 400 orders (300 paid / 60 cancelled / 40 expired).\nPeriod: {start} to {end}. 6 categories; 4 sources.'))
