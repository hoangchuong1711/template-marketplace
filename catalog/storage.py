"""Private Supabase objects; only Django holds the server key."""
import hashlib
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

from django.conf import settings


class StorageError(Exception):
    pass


class NoRedirect(HTTPRedirectHandler):
    # Never forward server credentials to a redirect destination.
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def storage_request(method, key, data=None, content_type='application/octet-stream'):
    base = settings.SUPABASE_URL
    parsed = urlsplit(base)
    if (parsed.scheme != 'https' or not parsed.hostname
            or not parsed.hostname.endswith('.supabase.co') or parsed.path not in ('', '/')
            or parsed.query or parsed.fragment or parsed.username or parsed.port):
        raise StorageError('SUPABASE_URL phải là địa chỉ HTTPS của project Supabase.')
    if not settings.SUPABASE_SECRET_KEY or not settings.SUPABASE_STORAGE_BUCKET:
        raise StorageError('Thiếu cấu hình kho tệp Supabase.')
    bucket = quote(settings.SUPABASE_STORAGE_BUCKET, safe='')
    prefix = '/object/authenticated/' if method == 'GET' else '/object/'
    url = f'{base}/storage/v1{prefix}{bucket}/{quote(key, safe="/")}'
    headers = {'apikey': settings.SUPABASE_SECRET_KEY, 'Content-Type': content_type}
    # Legacy service_role is a JWT; new sb_secret keys use the apikey header.
    if not settings.SUPABASE_SECRET_KEY.startswith('sb_secret_'):
        headers['Authorization'] = 'Bearer ' + settings.SUPABASE_SECRET_KEY
    request = Request(url, data=data, headers=headers, method=method)
    try:
        with build_opener(NoRedirect()).open(request, timeout=30) as response:
            result = response.read(5 * 1024 * 1024 + 1)
            if len(result) > 5 * 1024 * 1024:
                raise StorageError('Tệp trong kho vượt giới hạn 5 MiB.')
            return result
    except HTTPError as exc:
        raise StorageError(f'Kho tệp Supabase trả lỗi HTTP {exc.code}.') from None
    except (URLError, OSError, TimeoutError):
        raise StorageError('Không kết nối được kho tệp. Vui lòng thử lại.') from None


def upload_file(version_id, data, extension, content_type):
    # Immutable names avoid replacing a file referenced by an approved version.
    key = f'versions/{version_id}/{uuid.uuid4().hex}.{extension}'
    storage_request('POST', key, data, content_type)
    return key


def save_asset_files(asset, zip_file=None, image=None):
    if zip_file:
        data, checksum = zip_file
        if settings.ASSET_STORAGE == 'supabase':
            asset.zip_object_key = upload_file(asset.version_id, data, 'zip', 'application/zip')
            asset.zip_data = b''
        else:
            asset.zip_object_key = ''
            asset.zip_data = data
        asset.sha256 = checksum
        asset.zip_size = len(data)
    if image:
        if settings.ASSET_STORAGE == 'supabase':
            asset.image_object_key = upload_file(asset.version_id, image, 'jpg', 'image/jpeg')
            asset.image_data = b''
        else:
            asset.image_object_key = ''
            asset.image_data = image


def read_zip(asset):
    if asset.zip_object_key:
        data = storage_request('GET', asset.zip_object_key)
    else:
        data = bytes(asset.zip_data)
    if not data or hashlib.sha256(data).hexdigest() != asset.sha256:
        raise StorageError('ZIP bị thiếu hoặc không khớp mã kiểm tra.')
    return data


def read_image(asset):
    if asset.image_object_key:
        return storage_request('GET', asset.image_object_key)
    return bytes(asset.image_data)
