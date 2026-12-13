# Staging verification — 2026-12-13

Code inspected: `fd985b5`. Target: https://foliomarket-staging.onrender.com/.
Times below use Asia/Ho_Chi_Minh. This is a partial test record, not full acceptance.

## Observed results

| Check | Actual result | Status |
|---|---|---|
| Local regression | 53 tests passed in 10.964 seconds using isolated SQLite test DB and in-memory email backend | Pass locally only |
| Model migration drift | `makemigrations --check --dry-run`: No changes detected | Pass; does not verify deployed migration history |
| Leaf Studio submission | Product 61, version 67, title Leaf Studio Demo, version 1.0, price 10,000 VND; pending review; submission audit at 21:06 | Existing submission confirmed |
| Self-approval | Logged-in author/admin 38 attempted approval; response: “Chỉ duyệt bản chờ duyệt của tác giả khác.” Version remained pending | Pass |
| Real revenue filter | Dashboard: 1 paid order, 149,000 VND sales, 44,700 VND platform share; detail row FM00403 / Vertex Studio / direct | Pass for this sample |
| Order drill-down | FM00403 admin detail: paid, 149,000 VND, no affiliate, direct, non-simulated | Matches Dashboard |
| Free download | Forma Flow, version 55 downloaded through the UI as template-49-v55.zip | Pass |
| ZIP integrity | CRC check returned no bad member; index.html, style.css, README.txt present | Pass for minimal seed ZIP |
| UTM persistence | Download 214 at 21:31, user 38, version 55, no license, non-simulated; source qa, medium manual, campaign acceptance-20261213 | Pass |
| Dashboard download drill-down | Filter real + qa shows the 21:31 Forma Flow free-download row; 0 paid orders and 0 revenue | Pass |
| Cohort display | Same filter shows 1 cohort under observation | Observed; conversion not tested |

Downloaded ZIP SHA-256: `343c3c17ff4fc853ff9ed15588d02122572404c1f887c126d45646e4fc6e762d`.

## Blockers after the first session (historical)

- Current admin is also Leaf Studio's author. A different existing administrator must sign in to approve it; do not reassign the author or bypass the rule for this test.
- Leaf Studio purchase, ZIP comparison, receipt, activation and verification remain pending.
- Affiliate attribution, commission and free-to-paid conversion remain pending.
- Email audit says sent for the prior order; actual inbox delivery has not been verified in this session.
- No new Lighthouse, 20-sample latency or concurrent PostgreSQL payment test results were collected. Shell outbound requests were blocked (WinError 10013); browser UI remained available.
- Deployed commit and applied migration history have not been independently verified.
- UI contains stale copy saying upload/free downloads are still being completed, although the tested download works. Seed description also says ZIP is unavailable before a later paragraph describes the minimal ZIP. Needs copy correction in a subsequent change.
- Instructor service-count confirmation and report/video preparation are excluded from this task.

## Continuation: Leaf Studio purchase

| Check | Actual result | Status |
|---|---|---|
| Approval | A separate administrator, `Admin` (user 40), approved version 67. Public detail page showed Leaf Studio Demo at 10,000 VND. | Pass |
| Checkout | Buyer `chuong17112005@gmail.com` saw version 1.0 and 10,000 VND. User completed VNPay Sandbox payment manually. | Pass |
| Payment result | FM00404 displayed `Đã thanh toán`; one successful attempt at 21:37, 10,000 VND. | Pass |
| Delivery | Library showed one license (ID 362) and download button; `template-61-v67.zip` downloaded. CRC passed and all four member hashes matched the source Leaf Studio directory. ZIP SHA-256 `aa76621d6700d54c2adc4e0209f13df5eaa6b49680149aa0a7fcdce74874517a`. | Pass |
| Receipt | `FolioMarket-FM00404.pdf`, 46,639 bytes, one page. Extracted text confirms buyer, Leaf Studio Demo 1.0, 10,000 VND, license key, 21:37 GMT+7. It shows the issuance-time unactivated status. | Pass |
| Activation | License 362 activated on `localhost`; status and domain changed accordingly. Signed JSON payload contained product 61/version 67 and `localhost`; Ed25519 signature verified offline against its included public key using the app's canonical JSON format. | Pass |
| Dashboard | Real-only filter displayed FM00403 and FM00404, 2 paid orders, 159,000 VND and platform share 47,700 VND. | Pass |
| Email record | Admin delivery row for FM00404 showed `Đã gửi`, attempt count 1 at 21:37. Recipient inbox was not inspected. | Partial |

## Continuation: Affiliate click and PDF

| Check | Actual result | Status |
|---|---|---|
| Affiliate access | Buyer/admin `Admin` without Affiliate group received 403 on `/affiliate/`. | Pass |
| Referral click | Public Leaf Studio URL with `ref=FOLIO-DEMO` and affiliate UTM created non-simulated AffiliateClick 135 at 21:40, linked to the seeded Affiliate user and product 61. Repeating the URL in the same session left 135 as the latest click. | Pass for click/dedup |
| PDF content | Extracted the downloaded PDF. Order FM00404, recipient email, 10,000 VND, version 1.0 and license 362 key matched the order and signed payload. | Pass |

Remaining: call staging `POST /api/licenses/verify/` with correct/wrong domain; check actual recipient inbox; test Affiliate attribution/commission in a new buyer's purchase; gather Lighthouse, latency and concurrent PostgreSQL payment results. Seed Affiliate has no password, and the logged-in buyer/admin does not have Affiliate group. No account permission was changed. Earlier approval and purchase blockers are resolved.

## Continuation: browser page-load samples

Measurement: 20 sequential `goto` navigations per page in the authenticated in-app browser on 2026-12-13, same warm Render instance and network session. Elapsed wall time around each browser navigation includes browser command overhead and network; it is not server processing time, Core Web Vitals, or a load test. No concurrent requests were generated.

| Page | Samples | Median | Nearest-rank p95 | Range |
|---|---:|---:|---:|---:|
| `/templates/` | 20 | 383.5 ms | 824 ms | 201–2,894 ms |
| `/admin/dashboard/?data=real` | 20 | 1,297 ms | 1,999 ms | 1,123–2,020 ms |

Local shell cannot connect to Neon or staging HTTP (`WinError 10013`); a read-only PostgreSQL query returned `OperationalError` before reaching the database. This prevents direct staging API POST, concurrent PostgreSQL callback tests, and backend query timing from that environment. Lighthouse was not installed locally; no Lighthouse report or score is claimed. Existing 53 Django tests cover several security and idempotency paths in isolated SQLite, not the live concurrent case.

An offline check of the downloaded signed license verified the original Ed25519 signature and rejected the same signature after changing its payload domain to `other.example`. This checks tamper detection of the artifact, but does not exercise the staging HTTP verify endpoint or database status check.

No application code or account permissions were changed. Staging now contains the approved product, a real sandbox order and an activated demo license.
