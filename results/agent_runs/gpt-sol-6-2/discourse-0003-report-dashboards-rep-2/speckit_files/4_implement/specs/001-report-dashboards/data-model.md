# Data Model: Report Dashboards

All records are site-local. Rails associations use plugin namespacing. Existing group, membership, user, query and query-group records stay authoritative.

| Entity | Fields and relationships | Constraints and indexes |
| --- | --- | --- |
| Dashboard | Group, layout version, timestamps | Unique group. Create on first configured write. The group can open an empty dashboard before persistence. |
| Manager designation | Group membership, granting user, timestamps | Unique membership. Remove with membership so rejoining requires a new designation. |
| External report approval | Boolean or timestamp on the existing query-group join, approving admin | Defaults off. Removing the join removes approval. Only admins mutate approval. |
| Tile | Dashboard, query, original creator, last saver, title, normalized parameter map, visualization, size, position, execution configuration version, next refresh due, manual-request timestamp, refresh lease and latest attempt status | Index dashboard/order and due work. Require active shared report, valid parameters, supported visualization/size and unique positions. Enforce limit under dashboard lock. |
| Tile snapshot | Tile, configuration version, query revision, captured time, column/type descriptors, bounded rows and truncation flag | Unique tile. Upsert only for the still-current and authorized claim. Keep a prior same-version snapshot on refresh failure. |
| Embed grant | Tile, enabling manager, enabled/revoked timestamps | One active grant per tile. Consult embedding host policy live. |
| Share grant | Tile, creator, token digest, expires/revoked timestamps, successful view count | Unique digest. Null expiry means Never. Count only authorized page views. |
| Subscription | Dashboard, optional tile, creator, self/manager kind, frequency, weekday, IANA timezone, base local time, default format, skip-empty, retired timestamp | Require exactly one dashboard scope or tile within that dashboard. Monthly schedules run on day 1. |
| Recipient | Subscription, user or normalized external email, inviter recipient, state, optional format/time overrides, UTC next due, token digest and encrypted reusable token | Exactly one destination. Unique account or normalized external address within a subscription. Enforce external cap under subscription lock, including additions. Index active due recipients. |
| Delivery occurrence | Recipient, scheduled UTC instant, dispatch status and lease, channel, message reference, attempt timestamps, included tile references/revisions for protected PM CSV | Unique recipient and scheduled instant. Record sent, skipped, retryable or indeterminate outcome. Retain protected PM artifact data only as needed for the associated message and access checks. |
| Dashboard export | File-only schema version, provenance, tile references, order and query match descriptors | No persisted import session required. Contract defines preview and confirmation. |

## Lifecycle and consistency

- Tiles start pending. Successful refresh publishes the current snapshot and age. A failed refresh keeps an eligible same-version snapshot with failure/freshness indication. Configuration inputs or query revision changes suppress old results immediately. Title, arrangement and size changes preserve share identifiers. Change the execution version when the report or its saved execution inputs change.
- Rendering requires a live destination share, visible query and live management authority for both original creator and last saver. External use additionally requires current admin approval and a live channel grant. Losing creator or enabling-manager authority, destination share or external approval retires affected external grants at the authority-changing write boundary. A disabled feature hides and suspends dashboard operations until re-enabled. Recipient and tile retirement invalidates their credentials.
- Calculate next occurrence in the subscription timezone after schedule changes, using each recipient's local time override. Spring-forward gaps use the first valid instant, overlaps the first occurrence. Pause stops dispatch until resume, unsubscribe retires the credential, and an invited colleague becomes ineligible when their inviter loses eligibility or unsubscribes. Check inviter lineage at dispatch and management time.
- Confirm replacement under a dashboard row lock and a version check. Remove old tiles and retire their grants and subscriptions, assign fresh tile IDs, preserve dashboard subscriptions, and enqueue refresh after commit. External permission on existing query-group pairs is site-local and never imported.
