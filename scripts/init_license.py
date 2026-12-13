"""Create a stable Ed25519 key in ignored .env; never print the private key."""
import base64
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

path = Path(__file__).resolve().parent.parent / '.env'
if not path.exists():
    raise SystemExit('Run scripts/init_local.py first.')
lines = path.read_text(encoding='utf-8-sig').splitlines()
existing = {}
for line in lines:
    if '=' in line and not line.lstrip().startswith('#'):
        name, value = line.split('=', 1)
        existing[name.strip()] = value.strip()
if existing.get('LICENSE_PRIVATE_KEY_BASE64') or existing.get('LICENSE_PRIVATE_KEY_PATH'):
    raise SystemExit('Existing license key configuration preserved. No changes.')
key = Ed25519PrivateKey.generate()
raw = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
values = {'LICENSE_PRIVATE_KEY_BASE64': base64.b64encode(raw).decode(),
          'LICENSE_KEY_ID': existing.get('LICENSE_KEY_ID') or 'foliomarket-v1'}
lines = [line for line in lines if line.split('=', 1)[0].strip() not in values]
lines += [name + '=' + value for name, value in values.items()]
path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('License key saved to ignored .env. Copy LICENSE_PRIVATE_KEY_BASE64 and LICENSE_KEY_ID to Render Environment.')
