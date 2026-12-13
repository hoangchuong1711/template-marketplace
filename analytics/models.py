from django.conf import settings
from django.db import models
from django.utils import timezone


class AffiliateClick(models.Model):
    affiliate = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    session_identifier = models.CharField(max_length=100)
    occurred_at = models.DateTimeField(default=timezone.now)
    is_simulated = models.BooleanField(default=False)


class Event(models.Model):
    event_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=40)
    occurred_at = models.DateTimeField(default=timezone.now)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    product = models.ForeignKey('catalog.Product', null=True, blank=True, on_delete=models.PROTECT)
    order = models.ForeignKey('orders.Order', null=True, blank=True, on_delete=models.PROTECT)
    source = models.CharField(max_length=100, default='direct')
    is_simulated = models.BooleanField(default=False)
    medium = models.CharField(max_length=100, blank=True)
    campaign = models.CharField(max_length=200, blank=True)
    session_identifier = models.CharField(max_length=64, blank=True, db_index=True)
    device_type = models.CharField(max_length=10, default='unknown')
    page_path = models.CharField(max_length=300, blank=True)
    received_at = models.DateTimeField(default=timezone.now)


class AuditLog(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    action = models.CharField(max_length=100)
    target = models.CharField(max_length=100, blank=True)
    outcome = models.CharField(max_length=80)
    occurred_at = models.DateTimeField(default=timezone.now)
    is_simulated = models.BooleanField(default=False)
