from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from catalog.views import require_author, public_products
from orders.models import OrderItem
from .forms import ReportFilterForm
from .models import AffiliateClick
from .reports import dashboard_report, paid_items
from .traffic import traffic_summary


@login_required
def sales(request):
    require_author(request.user)
    form = ReportFilterForm(request.GET)
    items = paid_items(form.cleaned_data, request.user) if form.is_valid() else []
    return render(request, 'analytics/sales.html', {'title': 'Doanh số của tôi', 'account': True, 'form': form,
        'items': items, 'total': sum(i.unit_price_vnd for i in items), 'earnings': sum(i.author_amount for i in items), 'count': len({i.order_id for i in items})})


@login_required
def affiliate(request):
    if not request.user.is_affiliate:
        raise PermissionDenied
    items = OrderItem.objects.filter(order__status='paid', order__affiliate=request.user, affiliate_amount__gt=0).select_related('order')
    products = public_products().filter(current_version__price_vnd__gt=0).exclude(author=request.user)
    return render(request, 'analytics/affiliate.html', {'title': 'Không gian Affiliate', 'account': True,
        'products': products, 'base_url': settings.PUBLIC_BASE_URL, 'items': items,
        'clicks': AffiliateClick.objects.filter(affiliate=request.user).count(), 'conversions': len({i.order_id for i in items}),
        'commission': sum(i.affiliate_amount for i in items)})


@login_required
def dashboard(request, data=False):
    if not request.user.is_staff:
        raise PermissionDenied
    form = ReportFilterForm(request.GET)
    valid = form.is_valid()
    report = dashboard_report(form.cleaned_data) if valid else {'charts': [], 'items': [], 'attempts': [], 'audit': []}
    if data:
        return JsonResponse({'charts': report['charts'], 'traffic': traffic_summary(form.cleaned_data) if valid else {},
                             'errors': form.errors}, status=200 if valid else 400)
    items = report['items']
    month = request.GET.get('month')
    product = request.GET.get('product')
    day = request.GET.get('day')
    if month:
        items = [i for i in items if timezone.localtime(i.order.paid_at).strftime('%Y-%m') == month]
    if product:
        items = [i for i in items if str(i.product_id) == product]
    if day:
        report['attempts'] = [a for a in report['attempts'] if timezone.localtime(a.resolved_at).strftime('%Y-%m-%d') == day]
        report['activity_details'] = [a for a in report.get('activity_details', []) if timezone.localtime(a['time']).strftime('%Y-%m-%d') == day]
    report['detail_items'] = items
    report['traffic'] = traffic_summary(form.cleaned_data) if valid else {}
    report.update({'title': 'Tổng quan kinh doanh', 'form': form, 'dashboard': True})
    return render(request, 'analytics/dashboard.html', report)
