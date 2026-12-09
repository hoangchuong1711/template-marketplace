from collections import defaultdict
from datetime import timedelta
from django.utils import timezone
from orders.models import OrderItem, PaymentAttempt, Download, License, Order
from .models import AuditLog


def in_period(moment, filters):
    if moment is None:
        return False
    day = timezone.localtime(moment).date()
    return (not filters.get('start') or day >= filters['start']) and (not filters.get('end') or day <= filters['end'])


def matches_data(record, filters):
    if filters.get('data') == 'simulated':
        return record.is_simulated
    if filters.get('data') == 'real':
        return not record.is_simulated
    return True


def matches_product(category_id, source, filters):
    category = filters.get('category')
    return (not category or category_id == category.pk) and (not filters.get('source') or source == filters['source'])


def paid_items(filters, author=None):
    queryset = OrderItem.objects.filter(order__status='paid').select_related('order', 'product', 'version', 'category')
    if author:
        queryset = queryset.filter(author=author)
    return [item for item in queryset if in_period(item.order.paid_at, filters)
            and matches_data(item.order, filters) and matches_product(item.category_id, item.order.source, filters)]


def chart(title, labels, series, kind='bar', links=None):
    colors = ['#596348', '#9CAA85', '#404A3B', '#C2AD83']
    datasets = []
    for index, (label, values) in enumerate(series.items()):
        datasets.append({'label': label, 'data': values, 'backgroundColor': colors[index], 'borderColor': colors[index], 'borderWidth': 2})
    rows = []
    for index, label in enumerate(labels):
        rows.append({'label': label, 'values': [values[index] for values in series.values()], 'link': links[index] if links else ''})
    return {'title': title, 'type': kind, 'labels': labels, 'datasets': datasets, 'rows': rows, 'headers': list(series), 'links': links or []}


def dashboard_report(filters):
    items = paid_items(filters)
    monthly = defaultdict(lambda: [0, 0, 0, 0])
    sources = defaultdict(lambda: [0, set()])
    products = defaultdict(lambda: [0, ''])
    for item in items:
        month = timezone.localtime(item.order.paid_at).strftime('%Y-%m')
        for index, amount in enumerate([item.author_amount, item.affiliate_amount, item.platform_amount, item.unit_price_vnd]):
            monthly[month][index] += amount
        sources[item.order.source][0] += item.unit_price_vnd
        sources[item.order.source][1].add(item.order_id)
        products[item.product_id][0] += item.unit_price_vnd
        products[item.product_id][1] = item.title
    months = sorted(monthly)
    revenue = chart('Doanh số và phân chia tiền', months, {name: [monthly[m][i] for m in months] for i, name in enumerate(['Tác giả (VND)', 'Affiliate (VND)', 'Sàn (VND)', 'Tổng (VND)'])}, links=['month=' + m for m in months])
    revenue['datasets'][3]['type'] = 'line'
    revenue['stacked'] = True
    activity = defaultdict(lambda: [0, 0, 0])
    activity_details = []
    downloads = list(Download.objects.select_related('version__product').order_by('occurred_at', 'pk'))
    for download in downloads:
        if in_period(download.occurred_at, filters) and matches_data(download, filters) and matches_product(download.version.product.category_id, download.source, filters):
            index = 1 if download.license_id else 0
            activity[timezone.localtime(download.occurred_at).strftime('%Y-%m-%d')][index] += 1
            activity_details.append({'time': download.occurred_at, 'action': 'Tải trả phí' if download.license_id else 'Tải miễn phí',
                'title': download.version.title, 'simulated': download.is_simulated})
    for license in License.objects.exclude(activated_at=None).select_related('order_item__order'):
        item = license.order_item
        if in_period(license.activated_at, filters) and matches_data(license, filters) and matches_product(item.category_id, item.order.source, filters):
            activity[timezone.localtime(license.activated_at).strftime('%Y-%m-%d')][2] += 1
            activity_details.append({'time': license.activated_at, 'action': 'Kích hoạt license', 'title': item.title,
                'simulated': license.is_simulated})
    days = sorted(activity)
    usage = chart('Lượt tải và kích hoạt', days, {name: [activity[d][i] for d in days] for i, name in enumerate(['Tải miễn phí', 'Tải trả phí', 'Kích hoạt'])}, 'line', ['day=' + d for d in days])
    # Determine the FIRST free download before applying date/category/source filters.
    first_downloads = {}
    for download in downloads:
        if download.license_id is None and download.version.price_vnd == 0 and matches_data(download, filters):
            first_downloads.setdefault(download.user_id, download)
    cohort = defaultdict(lambda: [0, 0, 0])
    paid_by_user = defaultdict(list)
    for order in Order.objects.filter(status='paid'):
        if matches_data(order, filters):
            paid_by_user[order.buyer_id].append(order.paid_at)
    for user_id, download in first_downloads.items():
        if not in_period(download.occurred_at, filters) or not matches_product(download.version.product.category_id, download.source, filters):
            continue
        month = timezone.localtime(download.occurred_at).strftime('%Y-%m')
        deadline = download.occurred_at + timedelta(days=30)
        if deadline > timezone.now():
            cohort[month][2] += 1
        else:
            cohort[month][0] += 1
            if any(download.occurred_at < paid <= deadline for paid in paid_by_user[user_id]):
                cohort[month][1] += 1
    cohorts = sorted(cohort)
    conversion = chart('Cohort miễn phí → trả phí (30 ngày)', cohorts, {
        'Đủ 30 ngày': [cohort[m][0] for m in cohorts], 'Chuyển đổi': [cohort[m][1] for m in cohorts],
        'Đang quan sát': [cohort[m][2] for m in cohorts],
        'Tỷ lệ (%)': [round(cohort[m][1] * 100 / cohort[m][0], 2) if cohort[m][0] else None for m in cohorts]})
    conversion['datasets'][3].update({'type': 'line', 'yAxisID': 'rate'})
    channels = sorted(sources)
    marketing = chart('Doanh số theo kênh', channels, {'Doanh số (VND)': [sources[s][0] for s in channels]}, links=['source=' + s for s in channels])
    marketing['horizontal'] = True
    marketing['headers'] += ['Đơn paid', 'Giá trị trung bình (VND)']
    for row in marketing['rows']:
        total, order_ids = sources[row['label']]
        row['values'] += [len(order_ids), round(total / len(order_ids))]
    top = sorted(products, key=lambda product_id: products[product_id][0], reverse=True)[:10]
    ranking = chart('Top 10 template theo doanh số', [products[p][1] for p in top], {'Doanh số (VND)': [products[p][0] for p in top]}, links=['product=' + str(p) for p in top])
    ranking['horizontal'] = True
    failures = defaultdict(lambda: [0, 0])
    attempts = []
    for attempt in PaymentAttempt.objects.exclude(status='pending').select_related('order').prefetch_related('order__items'):
        if not in_period(attempt.resolved_at, filters) or not matches_data(attempt, filters):
            continue
        if not any(matches_product(item.category_id, attempt.order.source, filters) for item in attempt.order.items.all()):
            continue
        attempts.append(attempt)
        day = timezone.localtime(attempt.resolved_at).strftime('%Y-%m-%d')
        failures[day][1] += 1
        if attempt.status == 'failed':
            failures[day][0] += 1
    days = sorted(failures)
    safety = chart('Tỷ lệ lần thanh toán thất bại', days, {'Thất bại / đã kết thúc (%)': [round(failures[d][0] * 100 / failures[d][1], 2) for d in days]}, 'line', ['day=' + d for d in days])
    safety['headers'] += ['Thất bại', 'Đã kết thúc']
    for row in safety['rows']:
        row['values'] += failures[row['label']]
    audit = [a for a in AuditLog.objects.select_related('actor').order_by('-occurred_at') if in_period(a.occurred_at, filters) and matches_data(a, filters)]
    return {'charts': [revenue, usage, conversion, marketing, ranking, safety], 'items': items,
        'attempts': attempts, 'activity_details': activity_details, 'audit': audit[:100], 'total': sum(i.unit_price_vnd for i in items),
        'platform': sum(i.platform_amount for i in items), 'order_count': len({i.order_id for i in items}),
        'cohort_waiting': sum(c[2] for c in cohort.values())}
