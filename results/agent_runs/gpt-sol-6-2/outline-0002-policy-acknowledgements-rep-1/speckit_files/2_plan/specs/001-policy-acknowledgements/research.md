# Research and decisions

## Audience, access and lifecycle

- **Decision** — Validate a fixed descendant manifest at creation and resolve the distinct union of explicit users, selected groups and Everyone against active workspace users. At launch and for explicit audience edits, verify the actor can grant every missing read share, then apply ordinary document user memberships and assignment changes transactionally. For automatic additions, use the stored owner’s current permissions. Keep additions that fail sharing or exceed the cap pending, with reasons visible to owners. Reconcile after committed changes and periodically for recovery. Recheck membership and read access at use time so a delayed reconciliation cannot authorize stale access.
- **Rationale** — Ordinary memberships make grants visible in the sharing panel and existing policy checks preserve guest and collection restrictions. Preserve normal sharing administration when audience eligibility ends.
- **Alternatives considered** — Hidden access grants would bypass normal sharing. Freezing group membership would miss eligible joiners. Recomputing the historical roster from current groups would lose evidence.

## Confirmation, versions and retention

- **Decision** — Bind rendered content to a server-issued version reference scoped to the assignment and covered document. Read canonical persisted content with its title and modification time in a consistent snapshot. Capture immutable normalized editor content and the inputs required to reproduce displayed text. Deduplicate snapshots within each covered document. A policy edit refreshes future views while a valid previously displayed version remains confirmable. Store retained policy and identity context independently from live foreign keys.
- **Rationale** — Using the latest revision at POST can attach the wrong text to an attestation. Live document and user deletion must leave reportable evidence.
- **Alternatives considered** — Existing Revision history alone cannot guarantee exact rendered-state capture and independent retention. Copying content per response would inflate storage.

## Email and reminder scheduling

- **Decision** — Use a high-entropy opaque invitation scoped to a single assignment and eligibility generation, storing only a digest. Set a maximum lifetime of 30 days from issue, clamped by the active round and live eligibility. Reissue a fresh capability for restored assignments and issue a fresh one on an eligible reminder when needed. Revoke generations on feature disablement and resume outstanding invitations on re-enable without replaying reminder slots. Serve an isolated responsive reader and require a same-origin explicit POST with a form nonce. Redact capability URLs from logs, suppress referrers and disable shared caching. Store due dates as local calendar dates using the workspace IANA timezone when available, with UTC as the default when unset.
- **Rationale** — A link preview can render a page without confirming. A durable database send claim coordinates manual and scheduled reminders across workers and Redis restarts.
- **Alternatives considered** — Self-contained tokens would still need revocation state. Redis-only daily deduplication can lose claims on restart. Sending historical slots after an outage could produce unexpected reminders.

## Reporting, exports and operations

- **Decision** — Use paginated owner and manager projections, reader-safe progress through the existing socket infrastructure, and shared authorization commands behind RPC and assistant tools. Preserve export inputs in a consistent snapshot at job start. Use the existing worker, private file storage and email patterns for ZIP delivery. Add a worker-side adapter to render PDFs from local sanitized policy content using headless Chromium, with bundled fonts and no network access. Preflight browser availability in deployment and keep job concurrency bounded.
- **Rationale** — The existing PDF converter extracts text from PDFs. It does not render them. Browser rendering can reuse Outline’s document HTML export and preserve Unicode, tables and pagination without sending retained policy content to a third party.
- **Alternatives considered** — Client print requires a browser session and cannot produce background ZIPs. Building a complete editor-to-PDF layout engine would duplicate document rendering. A remote renderer would disclose private contents.
