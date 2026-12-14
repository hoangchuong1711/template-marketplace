import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
# Simple KEY=value configuration; environment variables take precedence.
env_file = BASE_DIR / '.env'
if env_file.exists():
    for line in env_file.read_text(encoding='utf-8-sig').splitlines():
        if line.strip() and not line.lstrip().startswith('#'):
            key, value = line.split('=', 1)
            os.environ.setdefault(key.strip(), value.strip())

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    raise ImproperlyConfigured('Thiếu DJANGO_SECRET_KEY. Chạy python scripts/init_local.py.')
DEBUG = os.environ.get('DJANGO_DEBUG', 'False').lower() == 'true'
ON_RENDER = os.environ.get('RENDER') == 'true'
render_host = os.environ.get('RENDER_EXTERNAL_HOSTNAME', '') if ON_RENDER else ''
render_origin = f'https://{render_host}' if render_host else ''
ALLOWED_HOSTS = os.environ.get('DJANGO_ALLOWED_HOSTS', render_host or 'localhost,127.0.0.1').split(',')
CSRF_TRUSTED_ORIGINS = [x for x in os.environ.get('DJANGO_CSRF_TRUSTED_ORIGINS', render_origin).split(',') if x]
PUBLIC_BASE_URL = os.environ.get('PUBLIC_BASE_URL', render_origin or 'http://127.0.0.1:8000').rstrip('/')
INSTALLED_APPS = ['django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
                  'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
                  'accounts', 'catalog', 'orders', 'analytics']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware', 'django.contrib.sessions.middleware.SessionMiddleware',
              'django.middleware.common.CommonMiddleware', 'django.middleware.csrf.CsrfViewMiddleware',
              'django.contrib.auth.middleware.AuthenticationMiddleware', 'django.contrib.messages.middleware.MessageMiddleware',
              'analytics.tracking.AttributionMiddleware',
              'catalog.seo.SearchHeadersMiddleware',
              'django.middleware.clickjacking.XFrameOptionsMiddleware']
if ON_RENDER:
    MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [BASE_DIR / 'templates'],
              'APP_DIRS': True, 'OPTIONS': {'context_processors': ['django.template.context_processors.request',
              'django.contrib.auth.context_processors.auth', 'django.contrib.messages.context_processors.messages',
              'accounts.context.navigation', 'analytics.tracking.browser_tracking', 'catalog.seo.metadata']}}]
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'db.sqlite3'}}
database_url = os.environ.get('DATABASE_URL', '')
if database_url:
    import dj_database_url

    DATABASES['default'] = dj_database_url.parse(database_url)
if ON_RENDER and DATABASES['default']['ENGINE'] != 'django.db.backends.postgresql':
    raise ImproperlyConfigured('Render yêu cầu DATABASE_URL của PostgreSQL.')
if ON_RENDER:
    DATABASES['default'].setdefault('OPTIONS', {}).setdefault('sslmode', 'require')
AUTH_USER_MODEL = 'accounts.User'
AUTHENTICATION_BACKENDS = ['accounts.backends.EmailBackend']
AUTH_PASSWORD_VALIDATORS = [{'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'}]
LANGUAGE_CODE = 'vi'
TIME_ZONE = 'Asia/Ho_Chi_Minh'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
if ON_RENDER:
    STORAGES = {
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
    }
PRIVATE_MEDIA_ROOT = Path(os.environ.get('PRIVATE_MEDIA_ROOT', str(BASE_DIR / 'private_media')))
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/library/'
LOGOUT_REDIRECT_URL = '/'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
if ON_RENDER:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = True
    SECURE_REDIRECT_EXEMPT = [r'^healthz/$']
    SECURE_HSTS_SECONDS = 31536000
X_FRAME_OPTIONS = 'DENY'
default_email_backend = 'django.core.mail.backends.console.EmailBackend'
if ON_RENDER:
    default_email_backend = 'django.core.mail.backends.dummy.EmailBackend'
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', default_email_backend)
EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True').lower() == 'true'
EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', 'False').lower() == 'true'
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'FolioMarket <no-reply@example.test>')
EMAIL_TIMEOUT = 10
BREVO_API_KEY = os.environ.get('BREVO_API_KEY', '')
# Sandbox payment and license signing. Secrets never belong in source control.
VNPAY_TMN_CODE = os.environ.get('VNPAY_TMN_CODE', '')
VNPAY_HASH_SECRET = os.environ.get('VNPAY_HASH_SECRET', '')
VNPAY_PAYMENT_URL = os.environ.get('VNPAY_PAYMENT_URL', '')
VNPAY_QUERY_URL = os.environ.get('VNPAY_QUERY_URL', '')
VNPAY_RETURN_URL = os.environ.get('VNPAY_RETURN_URL', '')
VNPAY_IPN_URL = os.environ.get('VNPAY_IPN_URL', '')
LICENSE_PRIVATE_KEY_PATH = os.environ.get('LICENSE_PRIVATE_KEY_PATH', '')
LICENSE_KEY_ID = os.environ.get('LICENSE_KEY_ID', '')
LICENSE_PRIVATE_KEY_BASE64 = os.environ.get('LICENSE_PRIVATE_KEY_BASE64', '')
VNPAY_EXPIRE_MINUTES = int(os.environ.get('VNPAY_EXPIRE_MINUTES', '15'))
# A demo budget for database-backed files, separate from the ZIP bomb limits.
MAX_DEMO_ZIP_BYTES = 5 * 1024 * 1024
DEMO_MODE = DEBUG and os.environ.get('DEMO_MODE', 'False').lower() == 'true'
STAGING_SEED_ENABLED = os.environ.get('STAGING_SEED_ENABLED', '').lower() == 'true'

# File bytes can move to Supabase while business data stays in DATABASE_URL.
ASSET_STORAGE = os.environ.get('ASSET_STORAGE', 'database')
SUPABASE_URL = os.environ.get('SUPABASE_URL', '').rstrip('/')
SUPABASE_STORAGE_BUCKET = os.environ.get('SUPABASE_STORAGE_BUCKET', 'foliomarket-assets')
SUPABASE_SECRET_KEY = os.environ.get('SUPABASE_SECRET_KEY', '')
if ASSET_STORAGE not in {'database', 'supabase'}:
    raise ImproperlyConfigured('ASSET_STORAGE phải là database hoặc supabase.')
if ASSET_STORAGE == 'supabase' and not (SUPABASE_URL and SUPABASE_SECRET_KEY and SUPABASE_STORAGE_BUCKET):
    raise ImproperlyConfigured('Thiếu cấu hình Supabase Storage.')
