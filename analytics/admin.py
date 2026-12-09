from django.contrib import admin
from orders.admin import ReadOnlyAdmin
from .models import AffiliateClick, Event, AuditLog

for model in [AffiliateClick, Event, AuditLog]:
    admin.site.register(model, ReadOnlyAdmin)
