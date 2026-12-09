from django.test import TestCase
from django.contrib.auth.models import Group
from accounts.models import User
from .models import Category, Product, ProductVersion


class CatalogTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user(username='author', email='author@example.test')
        self.author.groups.add(Group.objects.create(name='Tác giả'))
        self.category = Category.objects.create(name='Portfolio', slug='portfolio')
        self.product = Product.objects.create(author=self.author, category=self.category, slug='studio')
        self.version = ProductVersion.objects.create(product=self.product, version_label='1.0', title='Studio',
            description='<script>alert(1)</script>', price_vnd=100000, status='approved')
        self.product.current_version = self.version
        self.product.save()

    def test_public_catalog_and_escaping(self):
        response = self.client.get('/templates/studio/')
        self.assertContains(response, '&lt;script&gt;')
        self.assertNotContains(response, '<script>alert(1)</script>')

    def test_private_versions_and_unlisted_are_hidden(self):
        self.version.status = 'pending_review'
        self.version.save()
        self.assertEqual(self.client.get('/templates/studio/').status_code, 404)
        self.assertNotContains(self.client.get('/templates/'), '>Studio<')
        self.version.status = 'approved'
        self.version.save()
        self.product.is_listed = False
        self.product.save()
        self.assertEqual(self.client.get('/templates/studio/').status_code, 404)

    def test_filters_empty_invalid_and_sql_text(self):
        self.assertContains(self.client.get('/templates/?q=nonexistent'), 'Chưa tìm thấy')
        self.assertContains(self.client.get('/templates/?minimum=200&maximum=100'), 'Giá đến phải')
        self.assertContains(self.client.get('/templates/?q=%27%20OR%201=1'), 'Chưa tìm thấy')
        self.assertContains(self.client.get('/templates/?minimum=50000&maximum=100000'), 'Studio')

    def test_create_edit_draft_and_ownership(self):
        self.client.force_login(self.author)
        data = {'title': 'New', 'version_label': '2.0', 'category': self.category.pk, 'description': 'New description', 'price_vnd': 200000}
        response = self.client.post(f'/author/products/{self.product.pk}/version/', data)
        self.assertEqual(response.status_code, 302)
        draft = ProductVersion.objects.get(version_label='2.0')
        self.assertEqual(draft.status, 'draft')
        self.product.refresh_from_db()
        self.assertEqual(self.product.current_version, self.version)
        other = User.objects.create_user(username='other', email='other@example.test')
        other.groups.add(Group.objects.get(name='Tác giả'))
        self.client.force_login(other)
        self.assertEqual(self.client.post(f'/author/versions/{draft.pk}/edit/', data).status_code, 404)
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(f'/author/versions/{self.version.pk}/edit/').status_code, 404)

    def test_duplicate_version_form_error(self):
        self.client.force_login(self.author)
        response = self.client.post(f'/author/products/{self.product.pk}/version/', {'title': 'New', 'version_label': '1.0', 'category': self.category.pk, 'description': 'Text', 'price_vnd': 1})
        self.assertContains(response, 'Phiên bản này đã tồn tại')
