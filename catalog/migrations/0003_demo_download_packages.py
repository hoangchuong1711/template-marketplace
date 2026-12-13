import hashlib
import html
import io
import zipfile
from django.db import migrations


def add_demo_packages(apps, schema_editor):
    Version = apps.get_model('catalog', 'ProductVersion')
    Asset = apps.get_model('catalog', 'VersionAsset')
    alias = schema_editor.connection.alias
    # Only seed products get original, clearly labelled sample source packages.
    # No old simulated order/license is converted into an actual entitlement.
    for version in Version.objects.using(alias).filter(is_simulated=True, status='approved'):
        if Asset.objects.using(alias).filter(version=version).exists():
            continue
        output = io.BytesIO()
        with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('index.html', '<!doctype html><html lang="vi"><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width,initial-scale=1">'
                '<link rel="stylesheet" href="style.css"><title>' + html.escape(version.title) + '</title>'
                '<main><p>FolioMarket · Template demo</p><h1>' + html.escape(version.title) + '</h1>'
                '<p>Gói mã nguồn tối giản tự tạo để kiểm tra mua, tải và license. '
                'Không phải bản triển khai đầy đủ của ảnh minh họa catalog.</p></main></html>')
            archive.writestr('style.css', 'body{margin:0;background:#f7f5ef;color:#24362d;font:18px system-ui}'
                'main{max-width:880px;margin:12vh auto;padding:32px}h1{font-size:clamp(32px,6vw,64px)}')
            archive.writestr('README.txt', 'FolioMarket original demonstration source. Open index.html locally. '
                'This minimal package is not the full catalog preview design.')
        data = output.getvalue()
        Asset.objects.using(alias).create(version=version, zip_data=data, sha256=hashlib.sha256(data).hexdigest())


class Migration(migrations.Migration):
    dependencies = [('catalog', '0002_versionasset')]
    operations = [migrations.RunPython(add_demo_packages, migrations.RunPython.noop)]
