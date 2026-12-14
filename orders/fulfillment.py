import base64
import io
import uuid
from cryptography.hazmat.primitives import serialization
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from analytics.models import Event
from analytics.tracking import attribution, record_event
from catalog.models import VersionAsset
from catalog.storage import StorageError, read_zip
from catalog.views import public_products
from .models import License, Download
from .signing import normalize_domain, private_key, signature_valid, sign_license


@login_required
@require_POST
def activate(request, license_id):
    try:
        domain = normalize_domain(request.POST.get('domain', ''))
        with transaction.atomic():
            license = get_object_or_404(License.objects.select_for_update(of=('self',)), pk=license_id,
                order_item__order__buyer=request.user, order_item__order__status='paid', is_simulated=False)
            if license.status == 'revoked' or not signature_valid(license):
                raise ValidationError('License không còn hợp lệ.')
            if license.domain and license.domain != domain:
                raise ValidationError('License đã gắn với domain khác.')
            if license.status == 'issued':
                license.domain = domain
                license.status = 'active'
                license.activated_at = timezone.now()
                license.save(update_fields=['domain', 'status', 'activated_at'])
                sign_license(license)
                record_event(request, 'license_activate', product=license.order_item.product,
                    order=license.order_item.order, event_id=f'activate:{license.pk}')
        messages.success(request, 'License đã kích hoạt cho ' + domain)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
    return redirect('license', license_id=license_id)


@login_required
@require_GET
def payload(request, license_id):
    license = get_object_or_404(License, pk=license_id, order_item__order__buyer=request.user,
        order_item__order__status='paid', is_simulated=False)
    if license.status == 'revoked' or not signature_valid(license):
        return JsonResponse({'error': 'License không hợp lệ.'}, status=403)
    public = private_key().public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    response = JsonResponse({'payload': license.payload, 'signature': license.signature,
                             'algorithm': 'Ed25519', 'public_key': base64.b64encode(public).decode()})
    response['Content-Disposition'] = f'attachment; filename="license-{license.pk}.json"'
    response['Cache-Control'] = 'private, no-store'
    return response


@csrf_exempt
@require_POST
def verify(request):
    # Read-only cross-site API. Activation remains authenticated and CSRF-protected.
    import json
    key = 'license-verify:' + request.META.get('REMOTE_ADDR', '')
    count = cache.get(key, 0)
    if count >= 60:
        return JsonResponse({'valid': False, 'reason': 'Thử lại sau một phút.'}, status=429)
    cache.set(key, count + 1, 60)
    try:
        if len(request.body) > 4096:
            raise ValueError()
        data = json.loads(request.body)
        license_key = uuid.UUID(data.get('license', ''))
        domain = normalize_domain(data.get('domain', ''))
    except (ValueError, TypeError, AttributeError, ValidationError):
        return JsonResponse({'valid': False, 'reason': 'Dữ liệu không hợp lệ.'}, status=400)
    license = License.objects.filter(key=license_key, status='active', domain=domain,
        order_item__order__status='paid', is_simulated=False).select_related('order_item').first()
    valid = bool(license and signature_valid(license))
    result = {'valid': valid}
    if valid:
        result.update(product_id=license.order_item.product_id, version_id=license.order_item.version_id)
    response = JsonResponse(result)
    response['Cache-Control'] = 'no-store'
    return response


@login_required
@require_POST
def download(request, version_id):
    license = License.objects.filter(order_item__version_id=version_id, order_item__order__buyer=request.user,
        order_item__order__status='paid', is_simulated=False).exclude(status='revoked').select_related('order_item__order').first()
    free_product = public_products().filter(current_version_id=version_id, current_version__price_vnd=0).first()
    if not free_product and (not license or not signature_valid(license)):
        return JsonResponse({'error': 'Bạn không có quyền tải phiên bản này.'}, status=403)
    asset = get_object_or_404(VersionAsset, version_id=version_id)
    try:
        zip_data = read_zip(asset)
    except StorageError:
        return JsonResponse({'error': 'Không tải được ZIP. Vui lòng thử lại.'}, status=503)
    if free_product:
        context = attribution(request)
        license = None
        product_id = free_product.pk
        event_name = 'free_download'
    else:
        context = {key: getattr(license.order_item.order, key) for key in ['source', 'medium', 'campaign']}
        product_id = license.order_item.product_id
        event_name = 'paid_download'
    with transaction.atomic():
        record = Download.objects.create(user=request.user, version_id=version_id, license=license, **context)
        product = free_product if free_product else license.order_item.product
        order = license.order_item.order if license else None
        record_event(request, event_name, product=product, order=order, event_id=f'download:{record.pk}')
    response = FileResponse(io.BytesIO(zip_data), as_attachment=True,
                            filename=f'template-{product_id}-v{version_id}.zip', content_type='application/zip')
    response['X-Content-Type-Options'] = 'nosniff'
    response['Cache-Control'] = 'private, no-store'
    return response
