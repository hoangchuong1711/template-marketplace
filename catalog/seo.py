import json
from urllib.parse import urljoin
from xml.etree.ElementTree import Element, SubElement, tostring
from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.deprecation import MiddlewareMixin

PUBLIC_ROUTES = {'home', 'catalog', 'free', 'detail'}


def absolute(path):
    return urljoin(settings.PUBLIC_BASE_URL + '/', path)


def is_indexable(request):
    match = request.resolver_match
    if not match or match.url_name not in PUBLIC_ROUTES:
        return False
    return not any(request.GET.get(key) for key in ['q', 'category', 'minimum', 'maximum', 'kind', 'sort'])


def metadata(request):
    description = 'Khám phá template HTML, CSS và JavaScript. Mua quyền sử dụng, tải mã nguồn và quản lý license tại FolioMarket.'
    canonical = absolute(request.path)
    match = request.resolver_match
    if match and match.url_name in {'catalog', 'free'}:
        page = request.GET.get('page', '')
        if len(page) <= 5 and page.isascii() and page.isdigit() and 1 < int(page) < 100000:
            canonical += '?page=' + str(int(page))
    data = {'seo_description': description, 'seo_canonical': canonical, 'seo_indexable': is_indexable(request),
            'seo_image': '', 'seo_type': 'website'}
    product = getattr(request, 'seo_product', None)
    if product:
        version = product.current_version
        description = ' '.join(version.description.split())[:160] or description
        image = absolute(version.image_url) if version.image_url else ''
        structured = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Product', 'name': version.title, 'description': description,
             'sku': str(product.pk), 'url': canonical,
             'offers': {'@type': 'Offer', 'url': canonical, 'priceCurrency': 'VND',
                        'price': version.price_vnd, 'availability': 'https://schema.org/InStock'}},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'Trang chủ', 'item': absolute('/')},
                {'@type': 'ListItem', 'position': 2, 'name': 'Template', 'item': absolute(reverse('catalog'))},
                {'@type': 'ListItem', 'position': 3, 'name': version.title, 'item': canonical},
            ]},
        ]}
        if image:
            structured['@graph'][0]['image'] = image
        # Escape script delimiters before marking serialized JSON safe for HTML.
        encoded = json.dumps(structured, ensure_ascii=True).replace('<', '\\u003C').replace('>', '\\u003E').replace('&', '\\u0026')
        data.update(seo_description=description, seo_image=image, seo_type='product', seo_jsonld=mark_safe(encoded))
    return data


class SearchHeadersMiddleware(MiddlewareMixin):
    def process_response(self, request, response):
        if response.status_code >= 400 or not is_indexable(request):
            response['X-Robots-Tag'] = 'noindex, nofollow'
        return response


def sitemap(request):
    from .views import public_products
    root = Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    paths = [reverse('home'), reverse('catalog'), reverse('free')]
    paths += [reverse('detail', args=[slug]) for slug in public_products().values_list('slug', flat=True)]
    for path in paths:
        SubElement(SubElement(root, 'url'), 'loc').text = absolute(path)
    return HttpResponse(tostring(root, encoding='utf-8', xml_declaration=True), content_type='application/xml')


def robots(request):
    return HttpResponse('User-agent: *\nDisallow: /admin/\nDisallow: /api/\nDisallow: /payments/\n'
        'Disallow: /downloads/\nSitemap: ' + absolute('/sitemap.xml') + '\n', content_type='text/plain')
