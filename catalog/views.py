import uuid
from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, F
from django.shortcuts import get_object_or_404, redirect, render
from django.http import HttpResponse
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_http_methods
from accounts.models import User
from analytics.models import AffiliateClick, AuditLog
from analytics.tracking import record_event, session_identifier
from .storage import StorageError, save_asset_files, read_image
from .forms import CatalogFilterForm, DraftForm
from .models import Category, Product, ProductVersion, VersionAsset


def public_products():
    return Product.objects.filter(is_listed=True, current_version__status='approved',
        current_version__product_id=F('pk')).select_related('category', 'author', 'current_version')


def home(request):
    products = public_products()
    return render(request, 'catalog/home.html', {'title': 'Khởi đầu đẹp cho ý tưởng của bạn',
        'categories': Category.objects.all(), 'products': products.filter(current_version__price_vnd__gt=0)[:6],
        'free_products': products.filter(current_version__price_vnd=0)[:3]})


def catalog(request, free=False):
    form = CatalogFilterForm(request.GET)
    products = public_products()
    if free:
        products = products.filter(current_version__price_vnd=0)
    if form.is_valid():
        data = form.cleaned_data
        if data['q']:
            products = products.filter(Q(current_version__title__icontains=data['q']) | Q(current_version__description__icontains=data['q']))
        if data['category']:
            products = products.filter(category=data['category'])
        if data['minimum'] is not None:
            products = products.filter(current_version__price_vnd__gte=data['minimum'])
        if data['maximum'] is not None:
            products = products.filter(current_version__price_vnd__lte=data['maximum'])
        if data['kind'] == 'free':
            products = products.filter(current_version__price_vnd=0)
        elif data['kind'] == 'paid':
            products = products.filter(current_version__price_vnd__gt=0)
        sorting = {'price': 'current_version__price_vnd', '-price': '-current_version__price_vnd'}
        products = products.order_by(sorting.get(data['sort'], '-current_version__created_at'), 'pk')
    else:
        products = products.none()
    query = request.GET.copy()
    query.pop('page', None)
    return render(request, 'catalog/catalog.html', {'title': 'Tài nguyên miễn phí' if free else 'Khám phá template',
        'form': form, 'page': Paginator(products, 12).get_page(request.GET.get('page')), 'query': query.urlencode(), 'free': free})


def detail(request, slug):
    product = get_object_or_404(public_products(), slug=slug)
    request.tracking_product_id = product.pk
    request.seo_product = product
    code = request.GET.get('ref')
    if code:
        affiliate = User.objects.filter(affiliate_code=code, groups__name='Affiliate', is_active=True).first()
        if affiliate and affiliate.pk != product.author_id and affiliate.pk != request.user.pk:
            session_id = session_identifier(request)
            now = timezone.now()
            request.session['affiliate'] = {'id': affiliate.pk, 'time': now.isoformat()}
            clicks = AffiliateClick.objects.filter(affiliate=affiliate, product=product,
                session_identifier=session_id, occurred_at__gte=now-timedelta(minutes=30))
            if not clicks.exists():
                click = AffiliateClick.objects.create(affiliate=affiliate, product=product, session_identifier=session_id)
                record_event(request, 'affiliate_click', product=product, event_id=f'affiliate-click:{click.pk}')
    return render(request, 'catalog/detail.html', {'title': product.current_version.title, 'product': product})


def require_author(user):
    if not user.is_author:
        AuditLog.objects.create(actor=user, action='Truy cập khu vực tác giả', outcome='Từ chối')
        raise PermissionDenied


@login_required
def author_products(request):
    require_author(request.user)
    products = Product.objects.filter(author=request.user).select_related('category', 'current_version').prefetch_related('versions')
    return render(request, 'catalog/author_products.html', {'title': 'Sản phẩm của tôi', 'products': products, 'account': True})


@login_required
@require_http_methods(['GET', 'POST'])
def draft(request, product_id=None, version_id=None):
    require_author(request.user)
    product = None
    version = None
    initial = {}
    if product_id:
        product = get_object_or_404(Product, pk=product_id, author=request.user)
        initial['category'] = product.category
    if version_id:
        version = get_object_or_404(ProductVersion, pk=version_id, product__author=request.user, status__in=['draft', 'rejected'])
        product = version.product
        initial['category'] = product.category
    form = DraftForm(request.POST or None, request.FILES or None, instance=version, initial=initial)
    if product:
        form.fields['category'].disabled = True
    if request.method == 'POST' and form.is_valid():
        label = form.cleaned_data['version_label']
        existing = ProductVersion.objects.filter(product=product, version_label=label)
        if version:
            existing = existing.exclude(pk=version.pk)
        if product and existing.exists():
            form.add_error('version_label', 'Phiên bản này đã tồn tại.')
        else:
            try:
                with transaction.atomic():
                    if version:
                        locked = ProductVersion.objects.select_for_update().get(pk=version.pk)
                        if locked.status not in ['draft', 'rejected']:
                            raise PermissionDenied
                    if not product:
                        product = Product.objects.create(author=request.user, category=form.cleaned_data['category'],
                            slug=(slugify(form.cleaned_data['title'])[:35] or 'template') + '-' + uuid.uuid4().hex[:8])
                    saved = form.save(commit=False)
                    saved.product = product
                    saved.status = 'draft'
                    saved.save()
                    zip_file = form.cleaned_data.get('zip_file')
                    image = form.cleaned_data.get('preview_image')
                    asset = VersionAsset.objects.filter(version=saved).first()
                    if zip_file:
                        if not asset:
                            asset = VersionAsset(version=saved)
                    if asset:
                        save_asset_files(asset, zip_file, image)
                        if image:
                            saved.image_path = f'/previews/{saved.pk}/'
                            saved.save(update_fields=['image_path'])
                        asset.save()
                    if request.POST.get('action') == 'submit':
                        if not asset:
                            messages.error(request, 'Đã lưu nháp. Cần upload ZIP trước khi gửi duyệt.')
                        else:
                            saved.status = 'pending_review'
                            saved.save(update_fields=['status'])
                            AuditLog.objects.create(actor=request.user, action='Gửi duyệt phiên bản', target=str(saved.pk), outcome='pending_review')
                            messages.success(request, 'Đã gửi phiên bản để quản trị viên duyệt.')
                    else:
                        messages.success(request, 'Đã lưu bản nháp. Bản đang bán vẫn được giữ nguyên.')
            except StorageError as exc:
                messages.error(request, str(exc))
                return redirect('author_products')
            return redirect('author_products')
    return render(request, 'catalog/draft.html', {'title': 'Chỉnh sửa bản nháp' if version else 'Tạo phiên bản mới', 'form': form, 'account': True})


def preview_image(request, version_id):
    version = get_object_or_404(ProductVersion, pk=version_id)
    if version.status != 'approved' and not (request.user.is_authenticated and
            (request.user.is_staff or request.user.pk == version.product.author_id)):
        raise PermissionDenied
    asset = get_object_or_404(VersionAsset.objects.defer('zip_data'), version=version)
    try:
        data = read_image(asset)
    except StorageError:
        return HttpResponse('Không tải được ảnh. Vui lòng thử lại.', status=503)
    if not data:
        return HttpResponse(status=404)
    response = HttpResponse(data, content_type='image/jpeg')
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
