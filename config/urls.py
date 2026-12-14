from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.http import HttpResponse
from django.urls import path
from django.shortcuts import render
from accounts import views as accounts
from accounts.forms import AdminEmailLoginForm
from catalog import views as catalog
from orders import views as orders
from orders import vnpay
from orders import fulfillment
from orders import receipts
from analytics import views as analytics
from analytics import tracking
from catalog import seo

admin.site.login_form = AdminEmailLoginForm
admin.site.site_header = 'FolioMarket · Quản trị dữ liệu'
admin.site.site_title = 'FolioMarket Admin'
admin.site.index_title = 'Quản lý dữ liệu và quyền truy cập'


def health(request):
    return HttpResponse('OK', content_type='text/plain')

urlpatterns = [
    path('events/', tracking.events, name='events'),
    path('robots.txt', seo.robots, name='robots'),
    path('sitemap.xml', seo.sitemap, name='sitemap'),
    path('healthz/', health, name='health'),
    path('', catalog.home, name='home'),
    path('templates/', catalog.catalog, name='catalog'),
    path('templates/<slug:slug>/', catalog.detail, name='detail'),
    path('free/', catalog.catalog, {'free': True}, name='free'),
    path('accounts/register/', accounts.register, name='register'),
    path('accounts/login/', accounts.EmailLoginView.as_view(), name='login'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
    path('cart/', orders.cart, name='cart'),
    path('cart/add/<int:product_id>/', orders.add_cart, name='add_cart'),
    path('cart/remove/<int:product_id>/', orders.remove_cart, name='remove_cart'),
    path('cart/refresh/', orders.refresh_cart, name='refresh_cart'),
    path('checkout/', orders.checkout, name='checkout'),
    path('payments/vnpay/ipn/', vnpay.ipn, name='vnpay_ipn'),
    path('payments/vnpay/return/', vnpay.payment_return, name='vnpay_return'),
    path('orders/<int:order_id>/pay/', orders.pay_order, name='pay_order'),
    path('orders/<int:order_id>/receipt/', receipts.receipt, name='receipt'),
    path('orders/<int:order_id>/reconcile/', orders.reconcile_order, name='reconcile_order'),
    path('orders/<int:order_id>/cancel/', orders.cancel_order, name='cancel_order'),
    path('licenses/<int:license_id>/activate/', fulfillment.activate, name='activate_license'),
    path('licenses/<int:license_id>/payload/', fulfillment.payload, name='license_payload'),
    path('api/licenses/verify/', fulfillment.verify, name='verify_license'),
    path('downloads/<int:version_id>/', fulfillment.download, name='download'),
    path('previews/<int:version_id>/', catalog.preview_image, name='preview_image'),
    path('orders/', orders.order_list, name='orders'),
    path('orders/<int:order_id>/', orders.order_detail, name='order_detail'),
    path('payments/results/<int:order_id>/', orders.order_detail, {'result': True}, name='payment_result'),
    path('library/', orders.library, name='library'),
    path('licenses/<int:license_id>/', orders.license_detail, name='license'),
    path('author/products/', catalog.author_products, name='author_products'),
    path('author/products/new/', catalog.draft, name='new_product'),
    path('author/products/<int:product_id>/version/', catalog.draft, name='new_version'),
    path('author/versions/<int:version_id>/edit/', catalog.draft, name='edit_draft'),
    path('author/sales/', analytics.sales, name='sales'),
    path('affiliate/', analytics.affiliate, name='affiliate'),
    path('admin/dashboard/', analytics.dashboard, name='dashboard'),
    path('admin/dashboard/data/', analytics.dashboard, {'data': True}, name='dashboard_data'),
    path('admin/', admin.site.urls),
]

def forbidden(request, exception):
    return render(request, 'errors/403.html', status=403)

def not_found(request, exception):
    return render(request, 'errors/404.html', status=404)

def server_error(request):
    return render(request, 'errors/500.html', status=500)

handler403 = forbidden
handler404 = not_found
handler500 = server_error
