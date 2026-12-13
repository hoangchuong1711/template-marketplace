# Run from the repository after reviewing the changes. Never stages .env.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
git rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0) { throw 'Not a Git repository.' }
$alreadyStaged = git diff --cached --name-only
if ($alreadyStaged) { throw 'Review or unstage existing staged files before running this script.' }

$paymentFiles = @(
    'orders/views.py', 'orders/vnpay.py', 'orders/notifications.py',
    'orders/test_vnpay.py', 'orders/test_payment_flow.py',
    'orders/management/__init__.py', 'orders/management/commands/__init__.py',
    'orders/management/commands/send_order_emails.py',
    'templates/orders/checkout.html', 'templates/orders/order_detail.html'
)
git add -- $paymentFiles
if ($LASTEXITCODE -ne 0) { throw 'Could not stage payment files.' }
git diff --cached --quiet
if ($LASTEXITCODE -eq 1) {
    git -c user.name='PhamLongTu' -c user.email='phamlongtu1910@gmail.com' commit -m 'feat: implement VNPay checkout confirmation and order email'
    if ($LASTEXITCODE -ne 0) { throw 'Payment commit failed.' }
}

$productAndSharedFiles = @(
    'catalog/admin.py', 'catalog/forms.py', 'catalog/models.py', 'catalog/views.py',
    'catalog/assets.py', 'catalog/demo_assets.py', 'catalog/test_assets.py',
    'catalog/migrations/0002_versionasset.py', 'catalog/migrations/0003_demo_download_packages.py',
    'orders/signing.py', 'orders/fulfillment.py', 'orders/models.py', 'orders/admin.py',
    'orders/migrations/0002_emaildelivery_license_payload_license_signature_and_more.py',
    'config/settings.py', 'config/urls.py', '.env.example', 'requirements.txt',
    'analytics/management/commands/seed_demo.py',
    'templates/catalog/detail.html', 'templates/catalog/draft.html', 'templates/includes/card.html',
    'templates/orders/cart.html', 'templates/orders/library.html', 'templates/orders/license.html',
    'scripts/init_license.py', 'scripts/commit-payment-flow.ps1',
    'README.md', 'docs/vnpay-sandbox.md', 'docs/setup-services.md', 'docs/implementation-status.md'
)
git add -- $productAndSharedFiles
if ($LASTEXITCODE -ne 0) { throw 'Could not stage product and shared integration files.' }
git diff --cached --quiet
if ($LASTEXITCODE -eq 1) {
    git -c user.name='hoangchuong1711' -c user.email='nguyenlehoangchuong1711@gmail.com' commit -m 'feat: add reviewed private assets signed licenses and integrate purchase flow'
    if ($LASTEXITCODE -ne 0) { throw 'Product and integration commit failed.' }
}
# The two task commits form one deployable change. Push only after both succeed.
git push origin HEAD
if ($LASTEXITCODE -ne 0) { throw 'Push failed. Local commits are preserved.' }
