from django.contrib import admin
from .models import Order, OrderItem, PaymentAttempt, License, Download


class ReadOnlyAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(ReadOnlyAdmin):
    list_display = ('id', 'buyer', 'status', 'total_vnd', 'paid_at', 'is_simulated')
    list_filter = ('status', 'is_simulated', 'source')
    search_fields = ('buyer__email',)

for model in [OrderItem, PaymentAttempt, License, Download]:
    admin.site.register(model, ReadOnlyAdmin)
