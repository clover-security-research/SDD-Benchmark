# Phase 0 research

All paths below start at plugins/discourse-data-explorer unless marked core. Decisions resolve the open design choices in [the specification](spec.md).

## Navigation and authority
- Decision — Keep group-reports-route-map.js under assets/javascripts/discourse and use the index for Dashboard with a static list sibling before the dynamic query route. Preserve the existing index JSON and use List as the disabled index.
- Rationale — routes/group/reports/index.js already loads manual reports. The group_show extension in plugin.rb checks availability. Require an actual destination QueryGroup even for admin publication, independently of Guardian's admin read shortcut. Other memberships supply discovery only.
- Alternative — Changing the reports response breaks manual consumers. Inferring publication from creator access leaks other groups' data.

## Execution and rendering
- Decision — Use lib/discourse_data_explorer/query_runner.rb in typed mode with current_user set to the current creator. Store columns, types and rows once. Apply Parameter validation and bind internal values on the server. Respect the existing result limit, mark truncation and export every retained row. Use first numeric cell for Number and first dimension plus numeric series for charts, with accessible table fallback for incompatible shapes.
- Rationale — Typed execution avoids QueryResultCache writes and preserves the read-only ten-second runner. Share row formatting with ResultFormatConverter since cached data lacks a live PG result. Resolve result-types cards in batches with viewer permissions, anonymous permissions for public channels and conservative public enrichment for messages.
- Alternative — ReportGenerator reruns SQL. Caching creator-rendered cards exposes restricted material. A query ID alone cannot distinguish tile values.

## Revocation and work queues
- Decision — Combine live checks with durable invalidation in mutation transactions. Bind publication to QueryGroup.id and distinguish role tenures. Cover query_updater.rb, query_destroyer.rb, default sync, relationship services including bulk removal, group membership, ownership and admin changes. Use core user_removed_from_group and group_destroyed events for cleanup, verifying synchronous coverage of bulk paths during implementation.
- Rationale — A removed and recreated grant has a new identity. Demotion can happen without departure. Event-only cleanup leaves a race before workers run.
- Alternative — Expiring caches or polling roles alone misses brief losses. Use database generations and unique claims with Jobs::Scheduled instead of one timer per recipient.

## Delivery and private links
- Decision — Use local calendar occurrences resolved with ActiveSupport and TZInfo. Use PostCreator as system with private PM-scoped uploads and Email::Sender with MIME attachments and EmailLog. Keep automation registration untouched. Use opaque random recipient secrets, indexed by digest and encrypted for reuse via site-scoped ActiveSupport::MessageEncryptor. Redact capability paths from logs and tracking.
- Rationale — Numeric IDs are public identifiers. A digest alone cannot reproduce a bookmarked link for the next message. Persist occurrence state across retries. SMTP acceptance and database commit cannot be atomic, so quarantine uncertain sends for reconciliation against delivery history.
- Alternative — Shared recipient lists leak addresses. Public CSV uploads bypass access controls. Time interval arithmetic drifts across DST.

## Framing
- Decision — Check core EmbeddableHost.record_for_url against the full referring URL and require iframe fetch metadata plus an exact origin frame-ancestors policy. Serve self-contained content. Document that embedding sites must send sufficient referrer information.
- Rationale — Cookies can be absent and a host may allow specific paths. Browser headers enforce browser context only and cannot prove caller identity to arbitrary HTTP clients. Treat embedding as deliberate external publication.
- Alternative — A share token in the snippet grants independent direct access. CSP alone permits direct navigation.

## Portability
- Decision — Store revocable destination admin approvals for canonical definitions scoped to one group. Admin reviews the definition locally before the manager imports. Match existing reports by exact name and SQL plus live grant and compatible declarations. Reject ambiguous matches.
- Rationale — Local approval binds exact SQL and audience without a cross-site trust service. File metadata has no authority.
- Alternative — Automatically trusting origin or changing a same-name report bypasses admin authorship.
