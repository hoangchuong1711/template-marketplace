# Explicit task file lists. Never stages .env or .local.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
git rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0) { throw 'Not a Git repository.' }
$alreadyStaged = git diff --cached --name-only
if ($alreadyStaged) { throw 'Review existing staged changes before running.' }

function Save-Task($Files, $Name, $Email, $Message) {
    git add -- $Files
    if ($LASTEXITCODE -ne 0) { throw 'Could not stage task files.' }
    git diff --cached --quiet
    if ($LASTEXITCODE -eq 1) {
        git -c "user.name=$Name" -c "user.email=$Email" commit -m $Message
        if ($LASTEXITCODE -ne 0) { throw 'Commit failed.' }
    } elseif ($LASTEXITCODE -ne 0) { throw 'Could not inspect staged changes.' }
}

Save-Task @(
    'orders/receipts.py', 'orders/test_receipts.py', 'orders/notifications.py',
    'templates/orders/order_detail.html', 'requirements.txt',
    'assets/fonts/DejaVuSans.ttf', 'assets/fonts/DejaVuSans-Bold.ttf', 'assets/fonts/LICENSE_DEJAVU'
) 'PhamLongTu' 'phamlongtu1910@gmail.com' 'feat: add authenticated Vietnamese PDF transaction receipts'

Save-Task @(
    'analytics/forms.py', 'analytics/models.py', 'analytics/views.py',
    'analytics/tracking.py', 'analytics/traffic.py', 'analytics/test_tracking.py',
    'analytics/management/commands/enrich_demo_traffic.py',
    'analytics/migrations/0002_event_campaign_event_device_type_event_medium_and_more.py',
    'catalog/views.py', 'catalog/seo.py', 'catalog/test_seo.py',
    'orders/fulfillment.py', 'orders/models.py', 'orders/views.py', 'orders/vnpay.py',
    'orders/migrations/0003_download_campaign_download_medium_order_campaign_and_more.py',
    'templates/analytics/dashboard.html', 'templates/base.html', 'static/js/tracking.js'
) 'ml007vl' 'minhluan010526@gmail.com' 'feat: track campaign attribution and behavior with public page SEO'

Save-Task @(
    'config/settings.py', 'config/urls.py', 'README.md',
    'docs/implementation-status.md', 'docs/growth-checklist.md',
    'docs/scope.md', 'docs/setup-services.md', 'scripts/commit-growth.ps1'
) 'hoangchuong1711' 'nguyenlehoangchuong1711@gmail.com' 'feat: integrate growth and receipt routes with deployment checklist'

# All three dependent task commits must finish before deployment.
git push origin HEAD
if ($LASTEXITCODE -ne 0) { throw 'Push failed. Local commits are preserved.' }
