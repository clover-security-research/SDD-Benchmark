<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Validate Data Rooms after implementation

Use a disposable Nextcloud 36 development instance backed by this checkout with PHP, a supported database, the repository's PHP and Node dependencies, and an existing administrator. Provision a mail capture service, an isolated renderer with the capabilities in [research](research.md#rendering-and-export), and an instance-approved CRM test receiver that records request bodies and can return temporary failures. Run commands from the repository root as the development instance user.

```sh
npm ci
npm run build
php occ status
php occ app:enable data_rooms
php occ app:enable admin_audit
```

With the app installed, confirm that **Administration → Data rooms** starts disabled. Enable the feature, set the creator group, approve the test receiver and configure test mail. Use separate browser profiles for the instance admin, authorized delegate, deal coordinator, internal editor and viewer, and two external bidder leads. Seed personal, incoming-shared and team folders with PDF, Office, image and unsupported files. Include a 300-page memorandum and at least two nesting levels.

| Exercise | Expected outcome |
|---|---|
| Create from each eligible source type with suitable sharing authorization. Try the same source via another mount and try parent and child folders. Try as an ineligible creator and with a source that the creator cannot publish externally. | Eligible creations produce Draft rooms referencing the original files. Overlapping sources and unauthorized creation are rejected. |
| Set assignments and NDA, schedule opening and deadline in the room time zone, transfer ownership to another admin, and test scheduled and manual transitions. Remove the original creator after establishing independent source authority. Close, reopen and delete. | Access follows configured instants, manual close wins, and reopening requires fresh sign-in. The room survives ownership transfer, and deletion retires old invitations and preserves files. |
| Create groups A and B. Give A Download on a parent, View on a subfolder and another explicit grant under a hidden ancestor. Give B an exclusive branch. Compare A preview with A visitor browse, search, index exports and direct requests for seeded resources. | Preview and visitor projection agree. A sees the View override and detached visible branch without hidden path components. A receives no information about B. |
| Request a code as invited and uninvited addresses. Test wrong, expired and consumed codes, repeated requests, five incorrect attempts and the 15-minute pause. Accept the NDA, then publish a new version. Check the 12-hour session boundary using the controllable test clock. | Code requests show the same message. Verification and expiry follow the contract. The new NDA blocks content until accepted again. |
| As lead, invite and promote an adviser, then remove a member. Try team management as a member and across groups. Exercise concurrent invitations at capacity and concurrent demotions with two leads. | Inviter attribution is visible to admins. Only leads manage their own group. Removed sessions stop working. Limits and final-lead safety hold under concurrency. Exercise 50 groups with 25 participants each in the automated scale fixture. |
| Open the same page as two visitors. Download as View and Download users. Exercise conversion failure, a new source revision, a moved-out document and a source outage. | Each page and supported PDF download carries the current viewer's watermark. Unsupported formats follow the file-card and original-download contract. Failed conversion exposes no original PDF or Office bytes. Old requests honor current source and grant state. |
| Reorder and move entries, open the index and export both formats as internal and external accounts. Filter and export Activity after sign-in, NDA acceptance, two page views, an idle interval and a download. | Numbers match for shared visible entries, with gaps and filtered paths retained. Activity shows correct attribution, time spent and historical document index. Visitors cannot access Activity. |
| Configure the approved CRM receiver and a signing secret. Send a test, generate all live event types, simulate transient responses and test a destination outside the approval policy. Run an instance background-job tick as needed. | The receiver verifies the signature on the original body and can deduplicate event IDs. Diagnostics display bounded inert text. Retries observe the documented window. Unapproved receivers receive no traffic. |
| Change limits as a delegate and attempt changes as an ordinary user. Review audit records, metrics, and a pre-existing ordinary public link. Check the Files action in authenticated, public and embedded contexts. | Delegation is enforced, required changes are audited, metrics contain aggregate values, and ordinary public links retain their behavior. |

For a development instance using system cron, run a job tick from the repository root.

```sh
php -f cron.php
```

Measure browser time from document open to first personalized page display. Run cold and repeat opens with representative storage and converter resources, record the sample counts and report median and p95 for both and for the combined sample. The combined p95 must be under two seconds. During beta, run unassisted coordinator and bidder-lead trials against SC-001 and SC-005.

After the app and tests exist, run the PHP suite on SQLite and PostgreSQL and the Vue tests. Run the autoloader checker when adding PHP files.

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/data_rooms
NOCOVERAGE=0 ./autotest.sh pgsql apps/data_rooms
npm test -- apps/data_rooms apps/files/src/actions
bash build/autoloaderchecker.sh
```

## Implementation validation

The renderer runs LibreOffice, Poppler and ImageMagick inside a Bubblewrap sandbox with no network access. Provision the corresponding server binaries and `prlimit` under `/usr/bin`, plus PHP Imagick and the DejaVu Sans font. The renderer uses Poppler for indexed PDF rasterization and Imagick to compose per-request watermarks. Converted PDFs and first-page rasters live in private, versioned app data.

The local SQLite smoke test exercised activation, folder creation and overlap rejection, bidder preview and browse parity, invitation mail, email code sign-in and replay rejection, NDA gating, original-format download, XLSX export, My team, Activity, room closure and continued access through an ordinary public link. A local CRM receiver verified the exact-body HMAC for a sample and for `visitor.signed_in`, `nda.accepted`, `document.downloaded` and `room.closed`. All 26 PHP tests passed on SQLite and PostgreSQL, including the retry schedule and the 50-group-by-25-participant fixture. All 105 Vue and Files action tests passed. The production frontend build and PHP autoloader checker passed.

This environment denies Linux user namespaces. No cold or repeat 300-page timing samples were collected. On a renderer-enabled instance, exercise rendered pages, watermarked PDFs, the signed `document.viewed` event, and revoked page requests before running the SC-003 benchmark above. The unassisted coordinator and bidder-lead trials still require beta participants.
