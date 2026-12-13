import json
import uuid
from datetime import timedelta

from django.core import signing
from django.core.cache import cache
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.utils.deprecation import MiddlewareMixin
from django.views.decorators.http import require_POST
from .models import Event

PUBLIC_ROUTES = {'home', 'catalog', 'free', 'detail'}


def attribution(request):
    stored = request.session.get('campaign_attribution', {})
    stamp = parse_datetime(stored.get('time', ''))
    now = timezone.now()
    if stamp and timezone.is_aware(stamp) and now - timedelta(days=30) <= stamp <= now:
        return {key: stored.get(key, '') for key in ['source', 'medium', 'campaign']}
    return {'source': 'direct', 'medium': '', 'campaign': ''}


def session_identifier(request):
    if not request.session.get('analytics_session'):
        request.session['analytics_session'] = uuid.uuid4().hex
    return request.session['analytics_session']


def device_type(request):
    agent = request.META.get('HTTP_USER_AGENT', '').lower()
    if not agent:
        return 'unknown'
    if 'ipad' in agent or 'tablet' in agent or ('android' in agent and 'mobile' not in agent):
        return 'tablet'
    if 'mobile' in agent or 'iphone' in agent:
        return 'mobile'
    return 'desktop'


def event_context(request):
    return {**attribution(request), 'session_identifier': session_identifier(request), 'device_type': device_type(request)}


def record_event(request, name, product=None, order=None, event_id=None):
    context = event_context(request)
    if order:
        context.update({key: getattr(order, key) for key in ['source', 'medium', 'campaign']})
    return Event.objects.get_or_create(event_id=event_id or uuid.uuid4().hex, defaults={
        'name': name, 'user': request.user if request.user.is_authenticated else None,
        'product': product, 'order': order, **context})


class AttributionMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method != 'GET' or request.resolver_match.url_name not in PUBLIC_ROUTES:
            return
        if any(key in request.GET for key in ['utm_source', 'utm_medium', 'utm_campaign']):
            # Limits match database columns. Never persist entire query strings.
            request.session['campaign_attribution'] = {
                'source': request.GET.get('utm_source', '').strip()[:100] or 'direct',
                'medium': request.GET.get('utm_medium', '').strip()[:100],
                'campaign': request.GET.get('utm_campaign', '').strip()[:200],
                'time': timezone.now().isoformat(),
            }


def browser_tracking(request):
    match = request.resolver_match
    if not match or match.url_name not in PUBLIC_ROUTES or request.method != 'GET':
        return {}
    if match.url_name == 'detail' and not getattr(request, 'tracking_product_id', None):
        return {}
    # A signed page token binds browser events to an actual rendered public page.
    data = {**event_context(request), 'path': request.path[:300],
            'product_id': getattr(request, 'tracking_product_id', None)}
    token = signing.dumps(data, salt='public-page-event', compress=True)
    names = ['page_view']
    if data['product_id']:
        names.append('product_view')
    return {'browser_tracking': {'token': token, 'names': names, 'csrf': get_token(request)}}


@require_POST
def events(request):
    if len(request.body) > 8192:
        return JsonResponse({'error': 'Dữ liệu quá lớn.'}, status=400)
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict) or set(data) != {'token', 'event_id', 'name'}:
            raise ValueError()
        name = data['name']
        if name not in {'page_view', 'product_view'}:
            raise ValueError()
        identifier = str(uuid.UUID(data['event_id']))
        page = signing.loads(data['token'], salt='public-page-event', max_age=1800)
        if page['session_identifier'] != request.session.get('analytics_session'):
            raise ValueError()
        if name == 'product_view' and not page.get('product_id'):
            raise ValueError()
    except (ValueError, TypeError, KeyError, AttributeError, signing.BadSignature):
        return JsonResponse({'error': 'Sự kiện không hợp lệ.'}, status=400)
    key = 'tracking:' + page['session_identifier']
    cache.add(key, 0, 60)
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, 60)
        count = 1
    if count > 120:
        return JsonResponse({'error': 'Quá nhiều sự kiện.'}, status=429)
    # No client timestamps, user IDs, order IDs or simulated flags are accepted.
    _, created = Event.objects.get_or_create(event_id=f"web:{page['session_identifier']}:{identifier}:{name}", defaults={
        'name': name, 'user': request.user if request.user.is_authenticated else None,
        'product_id': page.get('product_id'), 'page_path': page['path'],
        **{key: page[key] for key in ['source', 'medium', 'campaign', 'session_identifier', 'device_type']}})
    return JsonResponse({'recorded': created})
