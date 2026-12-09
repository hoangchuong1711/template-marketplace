from pathlib import Path
import secrets
import sys

sys.stdout.reconfigure(encoding='utf-8')

root = Path(__file__).resolve().parent.parent
target = root / '.env'
if target.exists():
    print('.env đã tồn tại, giữ nguyên.')
else:
    content = (root / '.env.example').read_text(encoding='utf-8')
    content = content.replace('replace-with-generated-secret', secrets.token_urlsafe(64))
    target.write_text(content, encoding='utf-8')
    print('Đã tạo .env local với secret ngẫu nhiên.')
