from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST, require_http_methods
from catalog.views import public_products
from .models import Order, License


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
        cart[str(product.pk)] = {'version': product.current_version_id, 'price': product.current_version.price_vnd}
        request.session['cart'] = cart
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
    products, total, changed = cart_products(request)
    if not products or changed:
        messages.error(request, 'Vui lòng kiểm tra và cập nhật giỏ hàng trước khi tiếp tục.')
        return redirect('cart')
    notice = 'Thanh toán chưa khả dụng. Bạn có thể giữ giỏ hàng và quay lại sau.'
    if request.method == 'POST':
        messages.error(request, notice)
    return render(request, 'orders/checkout.html', {'title': 'Xác nhận đơn hàng', 'products': products, 'total': total, 'notice': notice}, status=503 if request.method == 'POST' else 200)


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
