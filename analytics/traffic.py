from .models import Event
from .reports import in_period, matches_data, matches_product


def traffic_summary(filters):
    counts = {'page_view': 0, 'product_view': 0, 'add_to_cart': 0, 'begin_checkout': 0, 'purchase': 0}
    sessions = set()
    devices = {'desktop': 0, 'mobile': 0, 'tablet': 0, 'unknown': 0}
    events = Event.objects.filter(name__in=counts).select_related('product')
    for event in events:
        category_id = event.product.category_id if event.product else None
        if not in_period(event.occurred_at, filters) or not matches_data(event, filters):
            continue
        if not matches_product(category_id, event.source, filters):
            continue
        counts[event.name] += 1
        if event.name == 'page_view':
            if event.session_identifier:
                sessions.add(event.session_identifier)
            device = event.device_type if event.device_type in devices else 'unknown'
            devices[device] += 1
    return {'counts': counts, 'sessions': len(sessions), 'devices': devices}
