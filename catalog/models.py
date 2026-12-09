from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    slug = models.SlugField(unique=True)
    current_version = models.ForeignKey('ProductVersion', null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    is_listed = models.BooleanField(default=True)
    is_simulated = models.BooleanField(default=False)

    def clean(self):
        if self.current_version_id:
            if self.current_version.product_id != self.pk or self.current_version.status != 'approved':
                raise ValidationError('Bản công khai phải thuộc sản phẩm và đã được duyệt.')

    def __str__(self):
        return self.slug


class ProductVersion(models.Model):
    STATUS = [('draft', 'Bản nháp'), ('pending_review', 'Chờ duyệt'), ('approved', 'Đã duyệt'), ('rejected', 'Bị từ chối')]
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='versions')
    version_label = models.CharField('Phiên bản', max_length=40)
    title = models.CharField('Tên template', max_length=200)
    description = models.TextField('Mô tả')
    price_vnd = models.PositiveIntegerField('Giá (VND)', default=0)
    preview_url = models.URLField('Demo HTTPS', blank=True)
    image_path = models.CharField(max_length=250, blank=True)
    zip_path = models.CharField(max_length=250, blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default='draft')
    rejection_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_simulated = models.BooleanField(default=False)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['product', 'version_label'], name='unique_product_version')]

    def clean(self):
        if self.preview_url and not self.preview_url.startswith('https://'):
            raise ValidationError({'preview_url': 'Demo phải sử dụng HTTPS.'})

    def __str__(self):
        return f'{self.title} · {self.version_label}'
