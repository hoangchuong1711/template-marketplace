import random
from datetime import timedelta
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from analytics.models import Event
from catalog.models import Product


class Command(BaseCommand):
    help = 'Add labelled non-buying visits to the existing demo dataset; never modify real events.'

    def handle(self, *args, **options):
        if not (settings.DEMO_MODE or settings.STAGING_SEED_ENABLED):
            raise CommandError('Enable DEMO_MODE or STAGING_SEED_ENABLED in a dedicated demo environment.')
        marker = Event.objects.filter(event_id='foliomarket-seed-v1', is_simulated=True).first()
        products = list(Product.objects.filter(is_simulated=True, current_version__status='approved').order_by('pk'))
        if not marker or not products:
            raise CommandError('Run seed_demo first.')
        end = marker.occurred_at
        if end > timezone.now():
            raise CommandError('Seed period must not be in the future.')
        randomizer = random.Random(73)
        created_count = 0
        with transaction.atomic():
            for index in range(180):
                product = randomizer.choice(products)
                source = randomizer.choices(['direct', 'google', 'facebook', 'newsletter'], weights=[4,3,2,1])[0]
                when = end - timedelta(days=randomizer.randrange(180), minutes=randomizer.randrange(120))
                device = randomizer.choices(['desktop', 'mobile', 'tablet'], weights=[4,5,1])[0]
                for offset, name in enumerate(['page_view', 'product_view']):
                    _, created = Event.objects.get_or_create(event_id=f'seed-traffic-v1:{index}:{name}', defaults={
                        'name': name, 'occurred_at': when + timedelta(seconds=offset * 10),
                        'product': product, 'source': source, 'medium': 'demo', 'campaign': 'non-buying-visits',
                        'session_identifier': f'seed-visitor-{index}', 'device_type': device,
                        'page_path': f'/templates/{product.slug}/', 'is_simulated': True})
                    created_count += int(created)
        self.stdout.write(f'Added {created_count} simulated events, up to 180 non-buying sessions. Real data unchanged.')
