import hashlib
import io
import stat
import warnings
import zipfile
from pathlib import PurePosixPath

from PIL import Image
from django.conf import settings
from django.core.exceptions import ValidationError

ALLOWED_EXTENSIONS = {'.html', '.htm', '.css', '.js', '.json', '.txt', '.md', '.png', '.jpg',
                      '.jpeg', '.gif', '.webp', '.ico', '.svg', '.woff', '.woff2', '.ttf', '.otf'}


def validate_zip(data):
    if not data or len(data) > settings.MAX_DEMO_ZIP_BYTES:
        raise ValidationError('ZIP demo tối đa 5 MiB.')
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if not entries or len(entries) > 2000:
                raise ValidationError('ZIP rỗng hoặc vượt 2.000 mục.')
            total = 0
            names = set()
            for entry in entries:
                path = PurePosixPath(entry.filename)
                mode = entry.external_attr >> 16
                if (path.is_absolute() or '..' in path.parts or '\\' in entry.orig_filename or ':' in entry.filename
                        or '\x00' in entry.orig_filename
                        or stat.S_ISLNK(mode) or entry.flag_bits & 1 or entry.filename in names):
                    raise ValidationError('ZIP chứa đường dẫn, liên kết hoặc mục mã hóa không được phép.')
                names.add(entry.filename)
                if entry.is_dir():
                    continue
                if path.suffix.lower() not in ALLOWED_EXTENSIONS:
                    raise ValidationError('ZIP chỉ nhận tài nguyên HTML/CSS/JS, ảnh, font và văn bản.')
                total += entry.file_size
                if total > 200 * 1024 * 1024:
                    raise ValidationError('ZIP vượt giới hạn giải nén 200 MiB.')
                actual = 0
                with archive.open(entry) as source:
                    while block := source.read(65536):
                        actual += len(block)
                        if actual > entry.file_size or actual > 200 * 1024 * 1024:
                            raise ValidationError('Kích thước ZIP không hợp lệ.')
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError) as exc:
        raise ValidationError('Không đọc được ZIP hợp lệ.') from exc
    return hashlib.sha256(data).hexdigest()


def clean_image(data):
    if len(data) > 5 * 1024 * 1024:
        raise ValidationError('Ảnh tối đa 5 MiB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                if image.format not in {'JPEG', 'PNG', 'WEBP'} or image.width * image.height > 16000000:
                    raise ValueError('Unsupported image')
                image.load()
                image.thumbnail((1600, 1600))
                output = io.BytesIO()
                image.convert('RGB').save(output, format='JPEG', quality=85)
                return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
        raise ValidationError('Ảnh JPEG, PNG hoặc WebP không hợp lệ, tối đa 16 triệu pixel.') from exc
