# Live Data Tables data model

All names below describe proposed changes. PostgreSQL is authoritative for grants, successful results and retention. Redis may be emptied without changing what a viewer can read. All timestamps are UTC.

## Versioned document block

Add a leaf block named `dataTable` to the shared editor schema. Use a versioned, discriminated configuration with the following fields.

| Field | Type and validation |
| --- | --- |
| version, id | Schema version 1 and a UUID unique within the document. Preserve IDs on revision restore. Allocate fresh IDs for new insertions and copies and repair absent or duplicate IDs with RepairPlugin. |
| source | Connection ID plus a relative path and query under its base, an absolute HTTP(S) quick link, or a spreadsheet ID, finite A1 range and owner user ID. Accept exactly one shape. Normalize spreadsheet links into identifiers. |
| arrayPath | Array of literal object keys locating a JSON array. Empty selects the root. Reject a missing or non-array selection. Empty arrays are successful. |
| columns | Ordered list of distinct field selectors and display labels. Use stable field keys for JSON and column ordinals for CSV and Sheets so duplicate headings can be disambiguated. Render cells and headings as text. |
| interval | One of 5, 15, 60, 360, 1440 minutes or manual. Default 60. |

Document content and revisions own the configuration. Credentials, grants, attempts, rows and view-local filters or sorting live outside the block. The tuple (team ID, document ID, block ID) identifies a placement. The current authorized document and matching node configuration must be verified before a binding is used. A client-provided owner or source ID is never evidence of approval.

## Workspace sources and authority

| Record | Fields and relationships | Invariants and indexes |
| --- | --- | --- |
| Connection | UUID, team, name, creator, base URL, auth kind, optional API key name/location, encrypted secret payload, sendReaderIdentity (default false), allCollections, source generation, timestamps, deletedAt. Join selected connections to collections by canonical UUID. | Validate all collections belong to the team. All-collections and selected-list modes are mutually exclusive. Never return stored credential values. Increment generation on security or request settings changes. |
| Team setting | Feature-specific internal reach preference and policy generation alongside workspace rollout flag. Operator sets the workspace's permitted internal network separately. | Use deployment default when unset. Admin updates and audit event commit together. A policy change invalidates cached authorization and outstanding fetch eligibility. |
| Member Sheets connection | Stable account identifier, team, user, provider subject, integration authentication ID, generation, state, disconnectedAt. Reuse IntegrationAuthentication for scopes, expiry and encrypted access/refresh tokens. | Scope limited to spreadsheets.readonly. Index active connection by team and user. Track generation across disconnect or account replacement. An account switch requires renewed approval. |
| Placement binding | Unique placement tuple, current validated configuration fingerprint, approved source and generation, source-specific request reference, interval, owner reference, state, timestamps. Persist grant provenance separately from versioned attrs. | Index by connection and by team/owner/state. New placements require current collection eligibility and an editor grant. A move within the team preserves a valid existing grant for the same source. Changing that source is a new selection. |
| Sheets range approval | Team, placement, consenting member, account ID/generation, spreadsheet ID, sheet identity, normalized inclusive rectangular bounds, approvedAt. | Resolve tab identity and requested bounds against provider metadata before reading cells. Allow reads only within the approved sheet and rectangle while the owner and account are active. Treat ambiguous, expanding or different-sheet ranges as requiring consent. Verify range access before recording initial approval, expansion or transfer. |
| Handover | Placement, former owner, departure timestamp, deadline, outcome, optional replacement owner. | Index by team/state/deadline. A bulk action authorizes per placement. Record each recipient's consent to the exact sheet/range and verify access before replacing a grant. Concurrent transfers compare the current owner and grant version. |

Reconcile placements on persisted edits, imports, restores, template instantiation and duplication. Confirm current content synchronously at action time even if the projection is behind. Preserve existing grants only where provenance and authority can be verified. A same-team copy may derive approval from an authorized original for the identical or narrower request only where the new placement is permitted and Sheets publication consent covers it. Otherwise require fresh approval. Cross-team imports create unresolved placements until an editor selects a permitted local source. Never automatically match connections by display name. Keep revocations effective against earlier revisions.

## Fetch, publication and diagnostics

| Record | Fields and relationships | Invariants and indexes |
| --- | --- | --- |
| Request result | Team, normalized request fingerprint, audience, successfulAt, rows, field keys, actual bytes/rows/pages, truncation, generation and monotonic attempt number. | Unique team/request/audience. A successful empty array writes zero rows. Store only bounded fields needed for the eligible projection. Retain success on transient failure. |
| Placement result reference and interest | Placement, exact configuration and source generation, audience, last eligible successful result reference, last signed-in view, dueAt. | Unique placement/configuration/audience. Index due time and last view for the seven-day scan. Reader-scoped keys use an individual member or guest ID and identity generation (including changed email). Keep durable references where retention applies. |
| Inspection | Team, placement/configuration or short-lived preview ID tied to editor/document, audience, attempt sequence/time, method, sanitized URL/query and headers, status, duration, first 64 KB sanitized sample, parse outcome and safe request template. | Keep the latest completed attempt for each authorized scope, including failures. A preview stays isolated. Personalized records require matching reader and editor privileges. Protect private samples at rest, expire previews and discard unsanitizable content. |
| Audit and metrics | Existing Event for source/network setting changes with actor/team. Structured lookup telemetry with table ID, source type, status, duration, bytes, rows, reuse outcome. | Disable raw URL/header/body/token logging. Aggregate by type/outcome for error rate, reuse and p95 without per-user labels. |

Fingerprint the validated effective request, including team, canonical target (retain meaningful query order and duplicates), source/account/generations, identity audience, network policy version, parser/array path and selected source fields. Include every input that changes retrieved or released rows. Keep labels, display order, interval and document ID out of the reuse identity. A block may only read fields allowed by its current configuration. Restrict reuse to exact eligible principals. Shares can resolve only non-personalized references on their shared document, with no freshness side effects.

Aggregate active scheduled interests by eligible request/audience and compute freshness from successfulAt plus the shortest interval. Ignore manual placements for scheduling. Dirty or expired results share one in-flight refresh per key using Redis.ephemeralClient. Use a unique PostgreSQL claim per request/audience with a sequence, holder and lease expiry. Atomically check the durable claim and freshness before starting work, including after Redis eviction. Renew the lease, release only as the current holder and compare the claim sequence at commit so stale workers cannot replace current results. Perform network IO outside the publication transaction. Revalidate features, identity, source, grant, request generation and current document before sending and again before publication. Atomically publish success and advance valid placement references. Failed attempts update diagnostics without advancing successfulAt.

## Lifecycle and retention

- Insertion creates a placement and triggers its first eligible fetch. An unavailable source or invalid imported grant creates an unresolved placement. Reads distinguish pending, fresh, stale, failed and successful-empty states using the persisted timestamps.
- Deletion tombstones the connection, discards secrets, cancels eligibility and preserves only each existing placement's last authorized result, scoped to its original audience. Access expires at deletedAt + 30 days even if cleanup is delayed.
- Google disconnect revokes tokens and eligibility immediately. Suspension/removal must also consult current membership at request time. Active disconnected owners can reconnect. A departed owner starts a 30-day handover, with only the last eligible snapshot available until expiry. A successful transfer binds a new account generation and verified range. Discard stale in-flight completions.
- Record expiry per placement/reference. Enforce the deadline in all read paths, including shares, exports and CSV. Garbage collect unreachable results and diagnostic samples asynchronously. A retained snapshot cannot supply a new placement or a new audience.
- Migrate additively using Sequelize CLI migrations. Existing documents and empty source tables require no content rewrite. Populate derived records as authorized live nodes are saved or resolved, and delete or retire references when blocks or documents disappear.
