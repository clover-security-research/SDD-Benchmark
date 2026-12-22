<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Validate Data Rooms on Nextcloud 36

Run these steps after implementation on a disposable instance served over HTTPS. Use PHP 8.3 or newer supported by the checkout, Node 24, npm, installed checkout dependencies and a configured SQLite or PostgreSQL database. Configure outgoing mail to a test inbox, a PDF-capable Imagick setup and the configured LibreOffice executable. Use system cron at intervals of five minutes or less, and a CRM test receiver that can capture headers and bodies and return controlled statuses. Use test identities and sample files.

From the repository root and using the web-server account for PHP instance commands:

```sh
npm ci
npm run build
php occ status
php occ app:list
php occ app:enable data_rooms
php occ background:cron
php -f cron.php
```

Check that Data Rooms initially appears disabled. Enable the optional Activity integration where available and Admin Audit for audit-log validation. Configure the instance setting delegation and approved CRM destinations in Administration. Add two internal admins, an editor and a viewer, plus two bidder groups with separate browser profiles and test mailboxes.

## Live scenarios

| Scenario | Procedure and expected outcome |
|---|---|
| Source and lifecycle | Create from owned, shared and team folders with external sharing authority. Try overlapping roots and duplicate aliases; creation fails. Transfer ownership, temporarily remove source authority and verify visitor access is suspended. Schedule opening and verify the deadline closes access even with cron delayed. Reopen with a new future deadline and sign in again. Delete the room and verify Files and ordinary public links still work. |
| Visitor scope | Grant Download on one parent, View on its child and separately grant a nested folder in the other group. Compare admin preview, tree, search and both index formats in each profile. Path-only ancestors reveal only navigation information. Try known out-of-scope entry references through room interfaces and check for generic responses. Remove grants and move files out of the room, then repeat requests for previously opened documents. |
| Identity and NDA | Request codes for an invited and unknown address. Compare acknowledgments and check mail is sent only for the invited address. Cover reuse, ten-minute expiry and the pause after five incorrect attempts. Publish new terms during an active session and verify content waits for acceptance. Verify expiry at 12 hours using the automated controlled-clock tests. |
| Viewer, downloads and index | Open the same PDF from two identities and compare attribution on sampled pages. Inspect every page of sampled PDF and Office downloads. Check original downloads for supported permission on other types and test conversion failure without original fallback. Reorder siblings and check cross-group citation agreement and gaps across PDF/XLSX exports. |
| Team and capacity | As a lead invite, promote, demote and remove within the group. Verify inviter attribution and revocation at the next request. Exercise simultaneous invitations at the cap, attempted removal of the last lead, and cross-group denial. Seed 50 groups with 25 participants each and verify overflow rejection. |
| Activity, audit and CRM | Sign in, accept, view pages, download and close. Reconcile event fields in room Activity and CSV, validate the Nextcloud Activity link and confirm revoked roles lose access to event details. Verify audit settings and mutation records. Test an approved public receiver and approved policy-permitted on-premises receiver, check HMAC and test the bounded response. Return a failure and verify retry timing, stable event ID and local Activity availability. Revoke approval and verify future attempts cease. |

Measure first-page load from file open to first attributed image visible using a 300-page PDF on a representative instance. Capture p95 for cold opens and separately for 40 repeat opens. Compare both with the two-second target. With representative users, measure draft creation within two minutes (90% target with inputs ready) and lead invite/promote/remove completion on the first attempt (90% target).

## Automated checks

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms/tests
npm run test -- apps/data_rooms
bash build/autoloaderchecker.sh
```

Cover access decisions through normal request entry points, including revocation, direct lookups, scope consistency, concurrent capacity and lifecycle updates, render attribution, export fidelity and delivery retry behavior. Use the [room interfaces](contracts/room-interfaces.md), [webhook contract](contracts/activity-webhook.md) and [data model](data-model.md) for expected behavior.

## Implementation validation

A disposable Nextcloud 36.0.0.3 instance served HTTPS with a test certificate. The validation used PHP 8.5, SQLite and PostgreSQL 17, Node 24, Chromium, Imagick with Ghostscript, and a configured headless LibreOffice. The SMTP capture and CRM receiver stayed inside the test environment.

| Criterion | Observed result |
|---|---|
| SC-001 | A synthetic authenticated request sequence checked folder eligibility, created a draft, and rejected an overlapping root in 0.36 seconds. The representative-coordinator completion rate remains unmeasured. |
| SC-002 | Two HTTPS visitor sessions saw their expected group projection. Admin preview, tree and search agreed. Direct cross-group metadata and a view-only download were denied. Grant removal, NDA revision and closure took effect on the next protected request. |
| SC-003 | Chromium measured from the document action through image decoding and painting on 300-page fixtures. The idle validation measured 1.143 seconds cold p95 across 10 files and 0.498 seconds repeat p95 across 40 opens. The earlier run alongside database installation measured 3.331 seconds cold and 0.465 seconds repeat. |
| SC-004 | Two recipients received different attributed bytes for the same JPEG page, two-page PDF and one-page Office download. The HTTPS run also checked PDF and XLSX index responses and an allowed original download. |
| SC-005 | A synthetic lead completed invite, promote, demote and remove on the first API attempt. Removing the last lead returned a conflict. The representative-lead completion rate remains unmeasured. |
| SC-006 | An approved private HTTP CRM returned 202 for the synthetic test delivery and received all five live event types through the background job. HMAC verification passed on the captured request bodies. Activity, presence, CSV and the settings change in Admin Audit were also verified. |
| SC-007 | One room accepted 50 groups with 25 participants each. Both overflow operations were rejected and all 1,250 participant records remained present. |

Owned-folder creation and overlap rejection passed on HTTPS. The integration suite resolved a shared alias to the same root and preserved the ordinary public link on room deletion. A Team Folders 24 development instance opened a room from a group-backed folder and preserved its source file on deletion.

The SQLite and PostgreSQL `autotest.sh` runs each passed 23 tests with 84 assertions. Vitest passed 8 tests and the Vite production build succeeded on Node 24. The PHP autoloader checker passed in a scratch checkout.

T044 remains open for representative coordinator and bidder-lead completion rates. The synthetic HTTPS timings and browser measurements describe this lab instance.
