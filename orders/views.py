import uuid
from datetime import timedelta
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_http_methods
from catalog.views import public_products
from accounts.models import User
from analytics.models import Event
from analytics.tracking import event_context, record_event
from catalog.models import VersionAsset
from .models import Order, OrderItem, License
from . import vnpay


def cart_products(request):
    stored = request.session.get('cart', {})
    products = list(public_products().filter(pk__in=stored.keys(), current_version__price_vnd__gt=0))
    if request.user.is_authenticated:
        products = [p for p in products if p.author_id != request.user.pk]
    changed = len(products) != len(stored)
    for product in products:
        previous = stored.get(str(product.pk), {})
        if previous != {'version': product.current_version_id, 'price': product.current_version.price_vnd}:
            changed = True
    total = sum(p.current_version.price_vnd for p in products)
    return products, total, changed


def cart(request):
    products, total, changed = cart_products(request)
    return render(request, 'orders/cart.html', {'title': 'Giỏ hàng của bạn', 'products': products, 'total': total, 'changed': changed})


@require_POST
def add_cart(request, product_id):
    product = get_object_or_404(public_products(), pk=product_id)
    if product.current_version.price_vnd == 0:
        messages.error(request, 'Tài nguyên miễn phí không cần thêm vào giỏ hàng.')
    elif request.user.is_authenticated and product.author_id == request.user.pk:
        messages.error(request, 'Bạn không thể mua sản phẩm của chính mình.')
    else:
        cart = request.session.get('cart', {})
        added = str(product.pk) not in cart
        cart[str(product.pk)] = {'version': product.current_version_id, 'price': product.current_version.price_vnd}
        request.session['cart'] = cart
        if added:
            record_event(request, 'add_to_cart', product=product)
        messages.success(request, 'Đã thêm template vào giỏ hàng.')
    return redirect('cart')


@require_POST
def remove_cart(request, product_id):
    cart = request.session.get('cart', {})
    cart.pop(str(product_id), None)
    request.session['cart'] = cart
    return redirect('cart')


@require_POST
def refresh_cart(request):
    products, _, _ = cart_products(request)
    request.session['cart'] = {str(p.pk): {'version': p.current_version_id, 'price': p.current_version.price_vnd} for p in products}
    messages.success(request, 'Đã cập nhật giỏ theo phiên bản và giá hiện tại.')
    return redirect('cart')


@login_required
@require_http_methods(['GET', 'POST'])
def checkout(request):
    token = request.session.get('checkout_token')
    if request.method == 'POST':
        try:
            submitted_token = uuid.UUID(request.POST.get('checkout_token', ''))
        except (ValueError, TypeError):
            submitted_token = None
        if submitted_token:
            existing = Order.objects.filter(checkout_token=submitted_token, buyer=request.user).first()
            if existing:
                return redirect('order_detail', order_id=existing.pk)
    products, total, changed = cart_products(request)
    if not products or changed:
        messages.error(request, 'Vui lòng kiểm tra và cập nhật giỏ hàng trước khi tiếp tục.')
        return redirect('cart')
    notice = vnpay.configuration_error()
    ready_assets = VersionAsset.objects.filter(version_id__in=[p.current_version_id for p in products]).count()
    if ready_assets != len(products):
        notice = 'Một template chưa có gói ZIP để giao. Vui lòng chọn lại sản phẩm hoặc liên hệ quản trị viên.'
    if not token or request.method == 'GET':
        # Keep an unused token across refreshes; rotate after a completed checkout.
        if not token or Order.objects.filter(checkout_token=token).exists():
            token = str(uuid.uuid4())
            request.session['checkout_token'] = token
    status = 200
    if request.method == 'POST':
        if notice:
            status = 503
        elif request.POST.get('checkout_token') != token or request.POST.get('accept_terms') != 'yes':
            notice = 'Vui lòng xác nhận điều khoản và tải lại trang checkout nếu phiên đã hết hạn.'
            status = 400
        else:
            with transaction.atomic():
                # Serializes this buyer's checkout requests on PostgreSQL.
                User.objects.select_for_update().get(pk=request.user.pk)
                existing = Order.objects.filter(checkout_token=token, buyer=request.user).first()
                if existing:
                    return redirect('order_detail', order_id=existing.pk)
                list(public_products().filter(pk__in=[p.pk for p in products]).select_for_update(of=('self',)))
                products, total, changed = cart_products(request)
                if changed or not products:
                    messages.error(request, 'Giỏ hàng đã thay đổi. Vui lòng kiểm tra lại.')
                    return redirect('cart')
                affiliate = None
                attribution = request.session.get('affiliate', {})
                stamp = parse_datetime(attribution.get('time', ''))
                if stamp and timezone.is_aware(stamp) and timezone.now() - timedelta(days=30) <= stamp <= timezone.now():
                    affiliate = User.objects.filter(pk=attribution.get('id'), groups__name='Affiliate', is_active=True).exclude(pk=request.user.pk).first()
                context = event_context(request)
                order = Order.objects.create(buyer=request.user, checkout_token=token, total_vnd=total, affiliate=affiliate, **context)
                for product in products:
                    version = product.current_version
                    author_amount = version.price_vnd * 70 // 100
                    affiliate_amount = 0
                    if affiliate and affiliate.pk != product.author_id:
                        affiliate_amount = version.price_vnd * 10 // 100
                    OrderItem.objects.create(order=order, product=product, version=version, title=version.title,
                        category=product.category, author=product.author, unit_price_vnd=version.price_vnd,
                        author_amount=author_amount, affiliate_amount=affiliate_amount,
                        platform_amount=version.price_vnd - author_amount - affiliate_amount)
                attempt = vnpay.new_attempt(order)
                record_event(request, 'begin_checkout', order=order, event_id=f'checkout:{order.pk}')
            request.session['cart'] = {}
            return redirect(vnpay.payment_url(attempt, vnpay.client_ip(request)))
    return render(request, 'orders/checkout.html', {'title': 'Xác nhận đơn hàng', 'products': products,
        'total': total, 'notice': notice, 'checkout_token': token}, status=status)


@login_required
@require_POST
def pay_order(request, order_id):
    notice = vnpay.configuration_error()
    if notice:
        messages.error(request, notice)
        return redirect('order_detail', order_id=order_id)
    with transaction.atomic():
        order = get_object_or_404(Order.objects.select_for_update(), pk=order_id, buyer=request.user, is_simulated=False)
        if order.status != 'pending':
            return redirect('order_detail', order_id=order.pk)
        attempt = order.attempts.filter(status='pending').first()
        if not attempt:
            attempt = vnpay.new_attempt(order)
        if not attempt.expires_at or attempt.expires_at <= timezone.now():
            messages.warning(request, 'Liên kết đã hết hạn. Kiểm tra kết quả VNPay trước khi thanh toán lại.')
            return redirect('order_detail', order_id=order.pk)
    return redirect(vnpay.payment_url(attempt, vnpay.client_ip(request)))


@login_required
@require_POST
def reconcile_order(request, order_id):
    order = get_object_or_404(Order, pk=order_id, buyer=request.user, is_simulated=False)
    attempt = order.attempts.order_by('-created_at').first()
    if attempt and order.status != 'paid':
        messages.info(request, vnpay.reconcile(attempt, vnpay.client_ip(request)))
    return redirect('order_detail', order_id=order.pk)


@login_required
@require_POST
def cancel_order(request, order_id):
    order = get_object_or_404(Order, pk=order_id, buyer=request.user, is_simulated=False)
    attempt = order.attempts.order_by('-created_at').first()
    if attempt and attempt.status != 'succeeded':
        messages.info(request, vnpay.reconcile(attempt, vnpay.client_ip(request)))
    with transaction.atomic():
        order = Order.objects.select_for_update().get(pk=order.pk)
        if order.status == 'pending' and not order.attempts.filter(status='pending').exists():
            order.status = 'cancelled'
            order.save(update_fields=['status'])
        elif order.status == 'pending':
            messages.warning(request, 'Chưa xác định kết quả thanh toán, chưa thể hủy đơn.')
    return redirect('order_detail', order_id=order.pk)


@login_required
def order_list(request):
    return render(request, 'orders/order_list.html', {'title': 'Đơn hàng của tôi', 'orders': Order.objects.filter(buyer=request.user).order_by('-created_at'), 'account': True})


@login_required
def order_detail(request, order_id, result=False):
    order = get_object_or_404(Order.objects.prefetch_related('items__version', 'attempts'), pk=order_id, buyer=request.user)
    return render(request, 'orders/order_detail.html', {'title': 'Kết quả thanh toán' if result else str(order), 'order': order, 'result': result, 'account': True})


@login_required
def library(request):
    licenses = License.objects.filter(order_item__order__buyer=request.user, order_item__order__status='paid').select_related('order_item__version', 'order_item__product', 'order_item__order').order_by('-issued_at')
    return render(request, 'orders/library.html', {'title': 'Thư viện của tôi', 'licenses': licenses, 'account': True})


@login_required
def license_detail(request, license_id):
    license = get_object_or_404(License.objects.select_related('order_item__version', 'order_item__order'), pk=license_id, order_item__order__buyer=request.user, order_item__order__status='paid')
    return render(request, 'orders/license.html', {'title': 'Giấy phép sử dụng', 'license': license, 'account': True})
