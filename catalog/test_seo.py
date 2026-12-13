import json
import re
from xml.etree import ElementTree
from django.test import TestCase, override_settings
from accounts.models import User
from .models import Product, ProductVersion, Category


@override_settings(PUBLIC_BASE_URL='https://shop.example')
class SEOTests(TestCase):
    def setUp(self):
        author = User.objects.create_user(username='author',email='author@example.test')
        category = Category.objects.create(name='Blog',slug='blog')
        self.product = Product.objects.create(author=author,category=category,slug='public')
        self.version = ProductVersion.objects.create(product=self.product,version_label='1',title='Template tiếng Việt',
            description='Thiết kế dành cho doanh nghiệp',status='approved',price_vnd=149000)
        self.product.current_version=self.version
        self.product.save()

    def test_canonical_ignores_campaign_and_schema_has_snapshot_price(self):
        response=self.client.get('/templates/public/?utm_source=google&ref=CODE')
        self.assertContains(response,'<link rel="canonical" href="https://shop.example/templates/public/">',html=True)
        schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',response.content.decode(),re.S).group(1))
        self.assertEqual(schema['@graph'][0]['offers']['price'],149000)
        self.assertNotIn('aggregateRating',schema['@graph'][0])

    def test_jsonld_cannot_close_script(self):
        self.version.title='</script><script>alert(1)</script>'
        self.version.save()
        content=self.client.get('/templates/public/').content.decode()
        self.assertNotIn('</script><script>alert(1)</script>',content)
        schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',content,re.S).group(1))
        self.assertEqual(schema['@graph'][0]['name'],self.version.title)

    def test_sitemap_only_published_products_and_noindex_private_or_search(self):
        root=ElementTree.fromstring(self.client.get('/sitemap.xml').content)
        locations=[node.text for node in root.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        self.assertIn('https://shop.example/templates/public/',locations)
        self.assertNotIn('https://shop.example/library/',locations)
        self.product.is_listed=False
        self.product.save()
        self.assertNotContains(self.client.get('/sitemap.xml'),'templates/public/')
        self.assertContains(self.client.get('/robots.txt'),'https://shop.example/sitemap.xml')
        self.assertEqual(self.client.get('/accounts/login/')['X-Robots-Tag'],'noindex, nofollow')
        self.assertEqual(self.client.get('/templates/?q=search')['X-Robots-Tag'],'noindex, nofollow')
        self.assertEqual(self.client.get('/not-found/')['X-Robots-Tag'],'noindex, nofollow')
        self.assertNotIn('X-Robots-Tag',self.client.get('/'))
