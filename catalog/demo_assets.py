import hashlib
import html
import io
import zipfile
from .models import VersionAsset


def prepare_demo_asset(version):
    if not version.is_simulated or version.status != 'approved' or VersionAsset.objects.filter(version=version).exists():
        return
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('index.html', '<!doctype html><html lang="vi"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>' + html.escape(version.title)
            + '</title><link rel="stylesheet" href="style.css"><main><p>FolioMarket · Demo</p><h1>'
            + html.escape(version.title) + '</h1><p>Gói template tối giản để thử tải và license.</p></main></html>')
        archive.writestr('style.css', 'body{font:18px system-ui;background:#f7f5ef;color:#24362d}'
            'main{max-width:880px;margin:12vh auto;padding:32px}h1{font-size:clamp(32px,6vw,64px)}')
        archive.writestr('README.txt', 'Original FolioMarket demo source. Open index.html. '
            'This minimal package is not the full catalog preview design.')
    data = output.getvalue()
    VersionAsset.objects.create(version=version, zip_data=data, sha256=hashlib.sha256(data).hexdigest())
