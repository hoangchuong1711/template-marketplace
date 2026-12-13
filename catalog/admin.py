from django.contrib import admin
from django.db import transaction
from django.core.exceptions import ValidationError
from analytics.models import AuditLog
from .assets import validate_zip
from .models import Category, Product, ProductVersion, VersionAsset

admin.site.register(Category)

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
    list_display = ('title', 'version_label', 'status', 'price_vnd', 'is_simulated')
    list_filter = ('status', 'product__category', 'is_simulated')
    search_fields = ('title',)
    actions = ['approve', 'reject']

    @admin.action(description='Duyệt phiên bản đã kiểm tra')
    def approve(self, request, queryset):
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
                    if validate_zip(bytes(asset.zip_data)) != asset.sha256:
                        raise ValidationError('ZIP thay đổi checksum.')
                except ValidationError as exc:
                    self.message_user(request, exc.messages[0], level='ERROR')
                    continue
                version.status = 'approved'
                version.rejection_reason = ''
                version.save(update_fields=['status', 'rejection_reason'])
                product.current_version = version
                product.save(update_fields=['current_version'])
                AuditLog.objects.create(actor=request.user, action='Duyệt phiên bản', target=str(version.pk), outcome='approved')

    @admin.action(description='Từ chối (nhập lý do trong phiên bản trước)')
    def reject(self, request, queryset):
        for selected in queryset:
            with transaction.atomic():
                version = ProductVersion.objects.select_for_update().get(pk=selected.pk)
                if version.status != 'pending_review' or not version.rejection_reason.strip():
                    self.message_user(request, 'Cần bản chờ duyệt và lý do từ chối.', level='ERROR')
                    continue
                version.status = 'rejected'
                version.save(update_fields=['status'])
                AuditLog.objects.create(actor=request.user, action='Từ chối phiên bản', target=str(version.pk), outcome='rejected')

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.status == 'approved':
            return [field.name for field in self.model._meta.fields]
        if obj and obj.status == 'pending_review':
            return [field.name for field in self.model._meta.fields if field.name != 'rejection_reason']
        return ('status', 'image_path', 'zip_path', 'is_simulated')

    def has_delete_permission(self, request, obj=None):
        return False
