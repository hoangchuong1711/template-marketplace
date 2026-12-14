from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, verbose_name='Tên')
    slug = models.SlugField(unique=True, verbose_name='Đường dẫn định danh')

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'Danh mục'
        verbose_name_plural = 'Danh mục'


class Product(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, verbose_name='Tác giả')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name='Danh mục')
    slug = models.SlugField(unique=True, verbose_name='Đường dẫn định danh')
    current_version = models.ForeignKey('ProductVersion', null=True, blank=True, on_delete=models.PROTECT, related_name='+', verbose_name='Phiên bản đang bán')
    is_listed = models.BooleanField(default=True, verbose_name='Đang mở bán')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')

    def clean(self):
        if self.current_version_id:
            if self.current_version.product_id != self.pk or self.current_version.status != 'approved':
                raise ValidationError('Bản công khai phải thuộc sản phẩm và đã được duyệt.')

    def __str__(self):
        return self.slug

    class Meta:
        verbose_name = 'Sản phẩm'
        verbose_name_plural = 'Sản phẩm'


class ProductVersion(models.Model):
    STATUS = [('draft', 'Bản nháp'), ('pending_review', 'Chờ duyệt'), ('approved', 'Đã duyệt'), ('rejected', 'Bị từ chối')]
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='versions', verbose_name='Sản phẩm')
    version_label = models.CharField('Phiên bản', max_length=40)
    title = models.CharField('Tên template', max_length=200)
    description = models.TextField('Mô tả')
    price_vnd = models.PositiveIntegerField('Giá (VND)', default=0)
    preview_url = models.URLField('Demo HTTPS', blank=True)
    image_path = models.CharField(max_length=250, blank=True, verbose_name='Đường dẫn ảnh')
    zip_path = models.CharField(max_length=250, blank=True, verbose_name='Đường dẫn ZIP')
    status = models.CharField(max_length=20, choices=STATUS, default='draft', verbose_name='Trạng thái')
    rejection_reason = models.TextField(blank=True, verbose_name='Lý do từ chối')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Ngày tạo')
    is_simulated = models.BooleanField(default=False, verbose_name='Dữ liệu mô phỏng')

    class Meta:
        verbose_name = 'Phiên bản sản phẩm'
        verbose_name_plural = 'Phiên bản sản phẩm'
        constraints = [models.UniqueConstraint(fields=['product', 'version_label'], name='unique_product_version')]

    def clean(self):
        if self.preview_url and not self.preview_url.startswith('https://'):
            raise ValidationError({'preview_url': 'Demo phải sử dụng HTTPS.'})

    def __str__(self):
        return f'{self.title} · {self.version_label}'

    @property
    def image_url(self):
        from django.templatetags.static import static
        if self.image_path.startswith('/previews/'):
            return self.image_path
        if self.image_path:
            return static(self.image_path)
        return ''


class VersionAsset(models.Model):
    # Separate table keeps ZIP bytes out of catalog and dashboard queries.
    # Legacy bytes remain readable while files move to private object storage.
    version = models.OneToOneField(ProductVersion, on_delete=models.PROTECT, related_name='asset', verbose_name='Phiên bản')
    zip_data = models.BinaryField(blank=True, default=bytes, verbose_name='Nội dung ZIP')
    sha256 = models.CharField(max_length=64, verbose_name='Mã kiểm tra SHA-256')
    image_data = models.BinaryField(blank=True, default=bytes, verbose_name='Nội dung ảnh')

    zip_object_key = models.CharField(max_length=250, blank=True, verbose_name='Mã ZIP trên Supabase')
    image_object_key = models.CharField(max_length=250, blank=True, verbose_name='Mã ảnh trên Supabase')
    zip_size = models.PositiveIntegerField(default=0, verbose_name='Dung lượng ZIP (byte)')

    class Meta:
        verbose_name = 'Tệp phiên bản'
        verbose_name_plural = 'Tệp phiên bản'
