import hashlib
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from catalog.models import ProductVersion, VersionAsset
from catalog.storage import StorageError, upload_file, storage_request


class Command(BaseCommand):
    help = 'Copy legacy ZIP/images to private Supabase Storage; retain database bytes.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Upload and save object keys.')
        parser.add_argument('--version-id', type=int, help='Only migrate this version.')

    def handle(self, *args, **options):
        assets = VersionAsset.objects.order_by('pk')
        if options['version_id']:
            assets = assets.filter(version_id=options['version_id'])
        migrated = 0
        for asset_id, version_id in assets.values_list('pk', 'version_id').iterator():
            try:
                # Same version lock as editing/moderation; do not migrate stale bytes.
                with transaction.atomic():
                    ProductVersion.objects.select_for_update().get(pk=version_id)
                    asset = VersionAsset.objects.get(pk=asset_id)
                    zip_pending = not asset.zip_object_key and bool(asset.zip_data)
                    image_pending = not asset.image_object_key and bool(asset.image_data)
                    if not zip_pending and not image_pending:
                        continue
                    if not options['apply']:
                        self.stdout.write(f'Version {version_id}: ZIP={zip_pending}, image={image_pending}')
                        continue
                    if zip_pending:
                        data = bytes(asset.zip_data)
                        if hashlib.sha256(data).hexdigest() != asset.sha256:
                            raise StorageError('ZIP gốc không khớp checksum.')
                        key = upload_file(version_id, data, 'zip', 'application/zip')
                        if storage_request('GET', key) != data:
                            raise StorageError('ZIP sau chuyển không khớp bản gốc.')
                        asset.zip_object_key = key
                        asset.zip_size = len(data)
                    if image_pending:
                        data = bytes(asset.image_data)
                        key = upload_file(version_id, data, 'jpg', 'image/jpeg')
                        if storage_request('GET', key) != data:
                            raise StorageError('Ảnh sau chuyển không khớp bản gốc.')
                        asset.image_object_key = key
                    # No deletion: old bytes remain until a separate approved cleanup.
                    asset.save(update_fields=['zip_object_key', 'image_object_key', 'zip_size'])
                    migrated += 1
                    self.stdout.write(f'Version {version_id}: copied and verified.')
            except StorageError as exc:
                raise CommandError(f'Version {version_id}: {exc}') from None
        if options['apply']:
            self.stdout.write(self.style.SUCCESS(f'Migrated {migrated} versions; database bytes retained.'))
        else:
            self.stdout.write('Preview only. Use --apply to copy files.')
