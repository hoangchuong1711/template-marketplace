from django.contrib import admin
from .models import Order, OrderItem, PaymentAttempt, License, Download, EmailDelivery
from analytics.models import AuditLog
from django.db import transaction
from .notifications import send_order_email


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

@admin.register(EmailDelivery)
class EmailAdmin(ReadOnlyAdmin):
    list_display = ('order', 'status', 'attempt_count', 'error_code', 'sent_at')
    actions = ['resend']
    list_filter = ('status',)
    search_fields = ('order__buyer__email',)
    list_select_related = ('order',)

    @admin.action(description='Gửi lại email chưa thành công')
    def resend(self, request, queryset):
        for delivery in queryset.exclude(status='sent'):
            send_order_email(delivery.order_id)


@admin.register(License)
class LicenseAdmin(ReadOnlyAdmin):
    list_display = ('id', 'order_item', 'status', 'domain', 'is_simulated')
    actions = ['revoke']
    list_filter = ('status', 'is_simulated')
    search_fields = ('domain', 'order_item__order__buyer__email', 'order_item__title')
    list_select_related = ('order_item',)

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields if field.name != 'revoked_reason']

    @admin.action(description='Thu hồi license (nhập lý do trước)')
    def revoke(self, request, queryset):
        for selected in queryset:
            with transaction.atomic():
                license = License.objects.select_for_update().get(pk=selected.pk)
                if not license.revoked_reason.strip():
                    self.message_user(request, 'Cần nhập lý do thu hồi.', level='ERROR')
                    continue
                license.status = 'revoked'
                license.save(update_fields=['status'])
                AuditLog.objects.create(actor=request.user, action='Thu hồi license', target=str(license.pk), outcome='revoked')


@admin.register(OrderItem)
class OrderItemAdmin(ReadOnlyAdmin):
    list_display = ('order', 'title', 'version', 'unit_price_vnd', 'author_amount', 'affiliate_amount', 'platform_amount')
    search_fields = ('order__buyer__email', 'title')
    list_select_related = ('order', 'version')


@admin.register(PaymentAttempt)
class PaymentAttemptAdmin(ReadOnlyAdmin):
    list_display = ('merchant_reference', 'order', 'expected_amount', 'status', 'failure_code', 'created_at')
    list_filter = ('status', 'is_simulated')
    search_fields = ('merchant_reference', 'provider_transaction_id', 'order__buyer__email')
    list_select_related = ('order',)


@admin.register(Download)
class DownloadAdmin(ReadOnlyAdmin):
    list_display = ('user', 'version', 'source', 'occurred_at', 'is_simulated')
    list_filter = ('is_simulated', 'source')
    search_fields = ('user__email', 'version__title')
    list_select_related = ('user', 'version')
