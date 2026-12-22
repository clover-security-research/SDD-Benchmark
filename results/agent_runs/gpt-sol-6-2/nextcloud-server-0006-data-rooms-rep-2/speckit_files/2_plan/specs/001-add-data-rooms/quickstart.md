<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms Validation

Run after the implementation is present. Use an isolated Nextcloud instance with a disposable database, PHP dependencies, a test SMTP inbox, cron, Activity and admin audit. Configure a real Office conversion provider and Imagick PDF support. Use an approved HTTP/HTTPS test receiver that records raw JSON and signature headers. Prepare local owned, received-share and team folders with nested folders, a PDF, an Office document, an image, an unsupported format and a representative 300-page fixture.

```bash
git submodule update --init 3rdparty
npm ci
npm run build
php occ app:enable data_rooms
```

Install the instance before enabling the app and enable the feature under **Administration → Data rooms**. Use separate browser profiles for the instance admin, room admin, editor, viewer and two bidder groups. Configure test mail and approve the receiver in instance settings.

1. **Create and manage** · Start with the feature disabled and check that Files has no room action. Enable it and create rooms from each source type. Attempt duplicate, alias and nested roots. Transfer ownership and remove the creator while another authorized admin remains. Delete a room, verify the join link stops working and inspect the source folder in Files. Confirm ordinary share behavior.
2. **Lifecycle and admission** · Schedule opening, sign in, accept the NDA and replace it. Verify renewal and two acceptance records. Disable cron across the deadline and verify an existing visitor loses access. Reopen with a future deadline and verify fresh sign-in. Compare unknown and invited code confirmations and mail delivery. Cover redeemed and expired codes, fifth failure lockout and 12-hour expiry using the controllable test clock in automated tests.
3. **Isolation** · Give one group Download on a parent and View on a child. Give the second group a different child grant reached through a traversal-only ancestor. Compare admin preview with each guest home, navigation, search, direct document requests and both exports. Change grants and remove a participant during active sessions. Verify the next request follows current state. Repeat boundary checks with fixtures at 50 groups and 25 participants each.
4. **Documents** · View the same PDF with two visitors and verify watermark attribution on every requested page and repeat open. Download PDF and Office output and inspect every page. Verify original bytes for an allowed other format. Force conversion failure and verify the UI error. Reorder and revise documents and compare PDF/XLSX indexes and room references. Record cold and warm first-page p95 for the 300-page fixture with hardware, provider, network and cache conditions.
5. **Bidder teams** · As lead, invite, promote and remove colleagues. Verify inviter display and standard invitation format. Test concurrent requests for the final slot and concurrent lead changes. Check another group and regular member cannot manage the roster.
6. **Activity and CRM** · Produce all event types and compare filtered Activity, CSV, the activity feed and administrative audit. Pause and resume page visibility and verify duration. Test delivery and recompute HMAC against captured bytes. Make the endpoint fail and observe local success, background retries and cutoff. Revoke approval before a retry and verify delivery stops. Verify room editors and guests cannot test the webhook.
7. **Design partners** · Time draft creation with the name, NDA and deadline ready, across the three source types. Observe invite, promotion and removal by bidder leads. Check both 90% targets and record the sample and conditions.

Run the repository checks from the root after adding the app and its tests.

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms/tests
npx vitest run apps/data_rooms/src
bash build/autoloaderchecker.sh
```

Use the [interface contracts](contracts/interfaces.md) for response assertions and the [data model](data-model.md) for lifecycle and concurrency fixtures.
