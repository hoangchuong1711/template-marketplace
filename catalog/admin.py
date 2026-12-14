from django.contrib import admin
from django.db import transaction
from django.utils.html import format_html
from django.template.defaultfilters import filesizeformat
from django.core.exceptions import ValidationError
from analytics.models import AuditLog
from .assets import validate_zip
from .storage import StorageError, read_zip
from .models import Category, Product, ProductVersion, VersionAsset

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('slug', 'author', 'category', 'is_listed', 'is_simulated')
    list_filter = ('category', 'is_listed', 'is_simulated')
    search_fields = ('slug', 'author__email')
    readonly_fields = ('current_version',)

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.current_version_id:
            return ('current_version', 'author', 'category', 'is_simulated')
        return ('current_version', 'is_simulated')

@admin.register(ProductVersion)
class VersionAdmin(admin.ModelAdmin):
    list_display = ('title', 'version_label', 'version_author', 'status', 'price_vnd', 'created_at', 'is_simulated')
    list_select_related = ('product__author',)
    ordering = ('-created_at',)
    list_filter = ('status', 'product__category', 'is_simulated')
    search_fields = ('title', 'product__slug', 'product__author__email')
    fieldsets = (
        ('Thông tin sản phẩm', {'fields': ('product', 'title', 'version_label', 'description', 'price_vnd', 'preview_url')}),
        ('Tệp đính kèm', {'fields': ('preview_image', 'zip_information')}),
        ('Kiểm duyệt', {'fields': ('status', 'rejection_reason', 'is_simulated')}),
    )

    @admin.display(description='Tác giả', ordering='product__author__email')
    def version_author(self, obj):
        return obj.product.author.email

    @admin.display(description='Ảnh xem trước')
    def preview_image(self, obj):
        if not obj or not obj.image_url:
            return 'Chưa có ảnh'
        return format_html('<img src="{}" alt="Ảnh xem trước" style="max-width:100%;width:480px;height:auto;border-radius:8px">', obj.image_url)

    @admin.display(description='Thông tin ZIP')
    def zip_information(self, obj):
        if not obj:
            return 'Chưa có ZIP'
        asset = VersionAsset.objects.filter(version=obj).only('zip_data', 'sha256', 'zip_size').first()
        if not asset:
            return 'Chưa có ZIP'
        return format_html('{} · SHA-256: {}', filesizeformat(asset.zip_size or len(asset.zip_data)), asset.sha256)

    actions = ['approve', 'reject']

    @admin.action(description='Duyệt phiên bản đã kiểm tra')
    def approve(self, request, queryset):
        approved_count = 0
        for selected in queryset:
            with transaction.atomic():
                product = Product.objects.select_for_update().get(pk=selected.product_id)
                version = ProductVersion.objects.select_for_update().get(pk=selected.pk)
                if version.status != 'pending_review' or product.author_id == request.user.pk:
                    self.message_user(request, 'Chỉ duyệt bản chờ duyệt của tác giả khác.', level='ERROR')
                    continue
                asset = VersionAsset.objects.filter(version=version).first()
                try:
                    if not asset:
                        raise ValidationError('Thiếu ZIP.')
                    if validate_zip(read_zip(asset)) != asset.sha256:
                        raise ValidationError('ZIP thay đổi checksum.')
                except StorageError as exc:
                    self.message_user(request, str(exc), level='ERROR')
                    continue
                except ValidationError as exc:
                    self.message_user(request, exc.messages[0], level='ERROR')
                    continue
                version.status = 'approved'
                version.rejection_reason = ''
                version.save(update_fields=['status', 'rejection_reason'])
                product.current_version = version
                product.save(update_fields=['current_version'])
                AuditLog.objects.create(actor=request.user, action='Duyệt phiên bản', target=str(version.pk), outcome='approved')
                approved_count += 1
        if approved_count:
            self.message_user(request, f'Đã duyệt {approved_count} phiên bản.', level='SUCCESS')

    @admin.action(description='Từ chối (nhập lý do trong phiên bản trước)')
    def reject(self, request, queryset):
        rejected_count = 0
        for selected in queryset:
            with transaction.atomic():
                version = ProductVersion.objects.select_for_update().get(pk=selected.pk)
                if version.status != 'pending_review' or not version.rejection_reason.strip():
                    self.message_user(request, 'Cần bản chờ duyệt và lý do từ chối.', level='ERROR')
                    continue
                version.status = 'rejected'
                version.save(update_fields=['status'])
                AuditLog.objects.create(actor=request.user, action='Từ chối phiên bản', target=str(version.pk), outcome='rejected')
                rejected_count += 1
        if rejected_count:
            self.message_user(request, f'Đã từ chối {rejected_count} phiên bản.', level='SUCCESS')

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.status == 'approved':
            return [field.name for field in self.model._meta.fields] + ['preview_image', 'zip_information']
        if obj and obj.status == 'pending_review':
            return [field.name for field in self.model._meta.fields if field.name != 'rejection_reason'] + ['preview_image', 'zip_information']
        return ('status', 'image_path', 'zip_path', 'is_simulated', 'preview_image', 'zip_information')

    def has_delete_permission(self, request, obj=None):
        return False
