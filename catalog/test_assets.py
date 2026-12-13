import io
import stat
import zipfile
from django.test import TestCase, RequestFactory
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from accounts.models import User
from .models import Category, Product, ProductVersion, VersionAsset
from .assets import validate_zip, clean_image
from .admin import VersionAdmin


def package(name='index.html', content='<h1>Template</h1>'):
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, content)
    data = output.getvalue()
    # Windows ZipInfo normalizes backslashes when constructing an archive.
    # Restore the raw malicious filename in both directory records for this test.
    if isinstance(name, str) and '\\' in name:
        data = data.replace(name.replace('\\', '/').encode(), name.encode())
    return data


class AssetTests(TestCase):
    def test_archive_guards(self):
        self.assertEqual(len(validate_zip(package())), 64)
        for path in ['../index.html', '/index.html', 'C:/index.html', 'x\\index.html', 'app.php', 'nested.zip', 'run.exe']:
            with self.subTest(path=path), self.assertRaises(ValidationError):
                validate_zip(package(path))
        link = zipfile.ZipInfo('link.html')
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        with self.assertRaises(ValidationError):
            validate_zip(package(link, 'target'))
        with self.assertRaises(ValidationError):
            validate_zip(b'not a zip')
        with self.assertRaises(ValidationError):
            clean_image(b'<svg></svg>')

    def test_author_upload_submit_admin_approve_and_version_immutability(self):
        author = User.objects.create_user(username='author', email='author@example.test')
        author.groups.add(Group.objects.create(name='Tác giả'))
        category = Category.objects.create(name='Blog', slug='blog')
        self.client.force_login(author)
        response = self.client.post('/author/products/new/', {'title': 'Test', 'description': 'Demo', 'version_label': '1',
            'price_vnd': 100000, 'category': category.pk, 'action': 'submit',
            'zip_file': SimpleUploadedFile('template.zip', package())})
        self.assertEqual(response.status_code, 302)
        version = ProductVersion.objects.get()
        self.assertEqual(version.status, 'pending_review')
        self.assertEqual(VersionAsset.objects.count(), 1)
        self.assertEqual(self.client.get(f'/templates/{version.product.slug}/').status_code, 404)
        staff = User.objects.create_superuser(username='admin', email='admin@example.test', password='test')
        request = RequestFactory().post('/admin/')
        request.user = staff
        VersionAdmin(ProductVersion, AdminSite()).approve(request, ProductVersion.objects.filter(pk=version.pk))
        version.refresh_from_db()
        self.assertEqual(version.status, 'approved')
        self.assertEqual(self.client.get(f'/templates/{version.product.slug}/').status_code, 200)
        self.assertEqual(self.client.post(f'/author/versions/{version.pk}/edit/', {'title': 'Changed'}).status_code, 404)
        self.assertEqual(self.client.post(f'/downloads/{version.pk}/').status_code, 403)
