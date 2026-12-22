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
