from django.contrib import admin
from orders.admin import ReadOnlyAdmin
from .models import AffiliateClick, Event, AuditLog


@admin.register(AffiliateClick)
class AffiliateClickAdmin(ReadOnlyAdmin):
    list_display = ('affiliate', 'product', 'occurred_at', 'is_simulated')
    list_filter = ('is_simulated',)
    search_fields = ('affiliate__email', 'product__slug')
    list_select_related = ('affiliate', 'product')


@admin.register(Event)
class EventAdmin(ReadOnlyAdmin):
    list_display = ('name', 'user', 'source', 'campaign', 'occurred_at', 'is_simulated')
    list_filter = ('name', 'is_simulated', 'source')
    search_fields = ('event_id', 'user__email', 'campaign', 'page_path')
    list_select_related = ('user',)


@admin.register(AuditLog)
class AuditLogAdmin(ReadOnlyAdmin):
    list_display = ('actor', 'action', 'target', 'outcome', 'occurred_at', 'is_simulated')
    list_filter = ('is_simulated', 'outcome')
    search_fields = ('actor__email', 'action', 'target')
    list_select_related = ('actor',)
