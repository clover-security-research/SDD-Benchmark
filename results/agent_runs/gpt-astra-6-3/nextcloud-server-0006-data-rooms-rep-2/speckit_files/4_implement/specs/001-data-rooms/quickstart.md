<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Validation after implementation

Use a disposable Nextcloud 36 development checkout with PHP dependencies, configured database, frontend toolchain, cron, captured SMTP, Activity, admin_audit, a team folder provider, the [renderer](research.md) and a controllable HTTP receiver. Run autotest only in an isolated test checkout because it resets test state.

```sh
npm ci
npm run build
npm test -- apps/data_rooms
NOCOVERAGE=0 ./autotest.sh sqlite ../apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql ../apps/data_rooms/tests
```

On the separate live instance run as the server user.

```sh
php occ app:list
php occ app:enable data_rooms
php occ user:add marc
php occ user:add counsel
php occ group:add creators
php occ group:adduser creators marc
php cron.php
```

1. Confirm disabled status and absent action before enablement. Delegate Administration → Data rooms, restrict creation to creators, set seat cap four and change watermark. Confirm counsel cannot create, defaults affect new objects only and audit identifies delegate.
2. **SC-001** Time Turn into data room through saved Draft with NDA and deadline separately on owned, shared and team folders. Each takes under two minutes. Race alias and nested creates against the same source, expect one winner. Give counsel independent access, assign admin, transfer, remove Marc and verify scheduled opening and unchanged instant.
3. **SC-003** Create A/B/C with one private branch each, common Download and nested View plus granted child beneath hidden parent. Compare Draft previews against a written visibility matrix. Invite distinct leads. Check neutral inbox response for unknown email and no mail. Verify once, reject replay and require acceptance. Compare home, search, direct links, embedded references, PDF and XLSX to matrix. Require identical shared citations and zero hidden names, people or counts. Reorder, move within and outside, replace version and repeat. Test five failures across reissues, 15-minute pause, ten-minute expiry, 12-hour session and NDA change with test clock.
4. **SC-004** Open two pages per lead, switch tabs and download PDF, Office, image and unsupported card where permitted. Inspect every converted page for correct diagonal identity and timestamp. Verify original image bytes, denied View downloads, print suppression and unavailable conversion failure. Compare visible intervals, actor and citations against filtered feed, report and CSV after reorder. Verify viewer cannot organize and editor cannot manage.
5. **SC-005** In My team invite two colleagues and an adviser, promote then demote one and check immediate role loss. Race admin and lead for final seat, counting pending invitations. Check inviter, last-lead guard, removal and group deletion with active sessions and unused codes. Expect zero successful revoked actions.
6. **SC-002** Use 40 isolated visitor profiles for 100 opens of a 300-page PDF, cycling profiles twice then first 20 again. Start cold and include repeats. Record all selection-to-decode samples and failures. Require 95th sorted sample under 2000 ms and no failures. Reconcile [metrics](contracts/events.md) with fixture counts.
7. **SC-006** Check approved private sample status/body and rejection of unapproved destination. Return 503 for all five event types during a fresh visit through manual closure. Restore before five minutes, run cron each minute and reconcile unique IDs and signatures without resend. Repeat persistent failure through 30 minutes and check four attempts. Verify active deadline closure without cron, fresh login on reopen, missing root denial and same-name replacement denial. Delete a separate intact room and verify dead link, unchanged files and independent shares.

Record observed results and timings on the live instance before submission. See [HTTP](contracts/http.md) and [state invariants](data-model.md) for expected denials.

## Implementation validation on 2026-12-25

Two disposable Nextcloud 36 installations used PHP 8.4.23 with SQLite and PostgreSQL 17. The app enabled on both. PHPUnit 11.5.58 ran against each installed server with its own database and real Files storage. Each run passed 18 tests and 132 assertions. The integration tests substituted request, account session and outgoing mail at the controller boundary. A separate two-process race against each database returned one 201 and one 409 for simultaneous parent and child room creation. The first PostgreSQL run had allowed both. After adding first-use initialization for schema-only installs, the reruns passed.

The production build and postbuild completed in an isolated checkout. Vitest passed nine tests in five files. ESLint reported warnings, primarily missing JSDoc. App metadata passed the repository XSD and the autoloader checker passed. An HTTP smoke test returned 200 for the neutral shell, 404 for unknown visitor content and 401 for anonymous room listing, metrics and settings.

| Criterion | Evidence and remaining checks |
| --- | --- |
| SC-001 | Owned folder creation, nested exclusion, role denial, failed transfer and source preservation passed. Shared aliases, team mounts, successful handoff and browser timings remain unverified. |
| SC-002 | No latency samples. This host denies network namespace creation and lacks Bubblewrap, LibreOffice, Imagick and the worker fonts. The 100-open workload has not run. |
| SC-003 | Grant overrides, hidden paths, preview, search, XLSX, refusal after revocation, code replay, revised NDA, closure and reopening passed in focused tests. Complete the three-group browser matrix including PDF and embedded contexts. |
| SC-004 | Original download, ranges, timing deduplication and elapsed limits passed. Verify personalized pages, multipage downloads, selection and print behavior on a renderer host. |
| SC-005 | Both invitation paths, pending capacity, normalized duplicate addresses, lead changes, removal and immediate denial passed. Independent processes raced admin and lead mutations for one final seat and for a case-folded address on each database. Each race admitted one invitation and retained exactly two participants including the original lead. Shared mount races remain unverified. |
| SC-006 | Signature bytes, bounded sample response, local history, queue creation and cancellation passed. The tests used a captured HTTP client. An approved private receiver, actual retry intervals and outage recovery remain unverified. |

For private delivery configure the exact permitted URLs in the system array `data_rooms_private_urls` and the operator-controlled HTTPS proxy in `data_rooms_egress_proxy`. The proxy must enforce destination approval at connection time. Use HTTPS for visitor verification. The worker requires Linux user and network namespaces, `/usr/bin/bwrap`, `timeout`, `prlimit`, PHP CLI with Imagick, a restricted PDF delegate, DejaVu Sans and headless LibreOffice. Missing isolation or conversion support returns 503. Do not submit before contributor verification of the seven scenarios above.
