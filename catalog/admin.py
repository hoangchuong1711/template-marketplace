from django.contrib import admin
from .models import Category, Product, ProductVersion

admin.site.register(Category)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('slug', 'author', 'category', 'is_listed', 'is_simulated')
    list_filter = ('category', 'is_listed', 'is_simulated')
    search_fields = ('slug', 'author__email')
    readonly_fields = ('current_version',)

@admin.register(ProductVersion)
class VersionAdmin(admin.ModelAdmin):
    list_display = ('title', 'version_label', 'status', 'price_vnd', 'is_simulated')
    list_filter = ('status', 'product__category', 'is_simulated')
    search_fields = ('title',)

    def get_readonly_fields(self, request, obj=None):
        # Publication stays blocked until upload validation and review are complete.
        if obj and obj.status == 'approved':
            return [field.name for field in self.model._meta.fields]
        return ('status', 'image_path', 'zip_path', 'is_simulated')

    def has_delete_permission(self, request, obj=None):
        return False
