from django.core.management.base import BaseCommand
from orders.models import EmailDelivery
from orders.notifications import send_order_email


class Command(BaseCommand):
    help = 'Retry pending/failed order email; recover stale sending records.'

    def handle(self, *args, **options):
        for order_id in EmailDelivery.objects.exclude(status='sent').values_list('order_id', flat=True):
            send_order_email(order_id)
        self.stdout.write('Email retry completed. Review EmailDelivery statuses in admin.')
