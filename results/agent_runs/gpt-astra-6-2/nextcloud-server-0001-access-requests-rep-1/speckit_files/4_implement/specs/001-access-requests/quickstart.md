<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Validate access requests on a development instance

Run these scenarios after implementing the [interface contracts](contracts/access-requests.md). Use a disposable Nextcloud 36 installation with a working cron runner and SMTP capture inboxes. Set up an owner, a local requester and two recipients who may reshare. Configure a trusted partner instance, its verified test mailbox, and a private test destination approved specifically for that partner. Install the optional group/team provider for team-routing trials.

From the repository root, with development dependencies installed, configure the test instance and build the client:

```sh
php occ status
php occ app:enable files_sharing sharebymail federation federatedfilesharing admin_audit
php occ user:add owner
php occ user:add requester
npm run build
```

Assign reachable addresses in Personal settings. As owner upload a document in a personal folder, grant two colleagues Edit & share and copy its internal link. Keep a second unrelated account and a separate signed-out browser profile.

| Trial | Steps and observable outcome |
| --- | --- |
| Numeric link | Open as owner, unrelated user and guest. Owner reaches the file. The other two can ask without learning restricted metadata. Compare with an unused ID and a trashed item. Check authorized restricted-storage hints, preview fallback and unchanged ordinary public links. |
| Local manual decision | Submit Edit with a message. Verify one notice and one email per distinct eligible decider and a requester confirmation. Preview both action links without submitting. Use two browsers to submit conflicting decisions together, including a phone email challenge. Only the first valid decision changes rights. Verify the other decider sees the actor, notifications clear, original link works at approved level and owner can revoke. |
| Request tracking | Replace a pending request, try the older actions, open the new confirmation signed out and withdraw. Check both histories. Repeat with a configured one-day expiry using an advanced test clock; submit a decision after the deadline before running cron, then run `php -f cron.php`. Verify expiry, dismissal and one outcome notice. |
| Upgrades and provider failure | Start with View on a personal share, then with only group View. Approve Edit from the requester's own sidebar entry via a decider account. Verify same personal share ID or exactly one new personal share, other group members unchanged. Repeat with decline, a removed item, lost grant authority and a forced provider failure/retry. A failed grant leaves pending and retries cannot duplicate the grant. |
| External requests | Submit once by email and once by trusted Cloud ID. Verify name/avatar or fallback, confirmation at established address, status and approval/decline delivery. Test missing partner contact, unapproved private destination and redirected avatar. Check provider-generated password/expiry enforcement and owner revocation. A forwarded decision URL alone cannot authorize a decision. |
| Folder rules | Add a group rule and exact-domain rule, request View on a descendant, then request Edit, use an unrelated domain or a federated identity. Only eligible View requests match. Compare previously verified mailbox same-tab opening with mailbox-only delivery. Repeat after removing the rule, removing creator group membership, moving the child or revoking creator authority. |
| Administration and routing | Change each toggle before submission and again before decision. Disable auto approval and confirm manual routing. Reject expiry 0 and 91. Submit 21 blind forms in an hour from one IP and expect the last to be limited. Test overlapping direct/group/team deciders, absent owner and missing version author. |
| Reporting and usability | Reconstruct lifecycle events in owner/eligible decider Activity and admin audit, including resulting share and actual actor. Compare opted-out and opted-in counters using known opens, misses, decisions, channels and intervals. During beta time unaided submissions per identity group and ask participants to locate outcomes. Compare to SC-001–005 in the specification. |

Use automated coverage for stale authority, deadline boundaries, visibility projections, race ordering, notification dismissal and rule precedence described in the [data model](data-model.md). Run test databases only against disposable data:

```sh
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/files_sharing/tests
npm test -- apps/files_sharing core/src/tests/components/Login
bash build/autoloaderchecker.sh
bash build/openapi-checker.sh
```

For the trusted-partner Behat scenario, set `TEST_ACCESS_REQUEST_CLOUD_ID` to an existing account on the approved HTTPS partner, for example `visitor@partner.example`. Both instances must be able to complete an ordinary signed OCM share. An approved private test origin can be pinned to its fixture IP through the system setting `access_requests.partner_addresses`, keyed by the exact HTTPS origin. Run the sharing and federation suites with their respective `access-request-*.feature` files.

Record the tested database, provider combinations and browser/mail outcomes for contributor review. Human live-instance validation is required before submission.

### Pre-feature baseline

Nextcloud 36.0.0.3, PHP 8.5.14, SQLite, personal storage. Count each GET of a numeric internal link once, at the link handler's final routing decision. For an existing file and an unused ID, the owner reached the file once and Files fallback once. An unrelated account reached Files fallback twice. A signed-out open of the existing file reached login. The fallback fraction was 3/5 in this deliberately mixed fixture. Use the same counting rule for the beta population.

### Implementation trials on 24 December 2026

| Environment | Observation |
| --- | --- |
| Nextcloud 36, PHP 8.5, Apache, SQLite | The authenticated submit endpoint returned 202. After routing, two simultaneous HTTP decisions returned 200 and 409. Both identified the same owner and View grant. |
| SQLite, Share by Mail, Mailpit | A guest obtained a request token and submitted an email request using the public form. The owner approved View. Mailpit captured the provider invitation and two tracking messages for the requester. |
| Chromium, 390 × 844 mobile viewport | The signed-out login option opened the external request form. A keyboard submission of an Edit request returned the neutral receipt. The document and viewport widths both measured 390 pixels. |
| SQLite, mobile answer form over HTTP | The decider opened an emailed invitation, requested a proof, submitted the proof and selected View using the same cookie jar. The page confirmed the decision and the request row recorded approval. Physical device and screen reader trials remain outstanding. |
| PostgreSQL 17, separate PHP processes | A withdrawal and decline competed for one pending request on independent connections. Exactly one transition won and both processes observed the same terminal state. Local decision, group-only upgrade, rule, expiry and history integration tests also ran on PostgreSQL. |
| Admin sharing settings | An ordinary user received HTTP 403. The admin received HTTP 400 for 91 days, set one day successfully, then restored the 30-day default. |
| SMTP failure and retry | With password and expiry enforcement enabled and Mailpit stopped, the approval returned 503 and the request remained pending. Restarting Mailpit and retrying returned 200. The share table held one matching grant with a password hash and expiry. |
| Verified domain rule | An unverified visitor received the neutral receipt without a share link. Verification from the tracking email approved that request. A new request on another matching file from the same browser returned an immediate approved share link. |
| Sharing and federation Behat suites | The email scenario returned a neutral receipt for an undisclosed item. The federation scenarios rejected an unapproved origin and verified approval, stale-action handling and owner revocation against a second trusted instance. The email scenarios included a failed delivery followed by successful retry with one expiring grant. On a separate TLS-connected PostgreSQL partner, a pinned profile lookup returned the partner's asserted owner name. A rejected grant remained pending. After correcting the two-instance configuration, the same correlated grant reached approval and the owner revoked it through the share API. |

The final full sharing PHPUnit runs on both databases reported two failures in `CacheTest`. One expected `welcome.txt` among the recent files after a share rename. The other expected a removed shared storage root to disappear. Both assertions also failed in the PostgreSQL fixture with the original sharing provider and mount-cache implementations restored. OpenAPI and autoloader regeneration checks passed in the disposable checkout. Design-partner timing, comprehension and production link-open rates require the beta cohort scheduled for 14 January 2027.
