# Research

## Source formats and preview

- **Decision** — Factor normalized source records out of `zerver/data_import/slack.py`, `mattermost.py`, and `microsoft_teams.py`. Support ZIP/ZIP64 with validated HTTPS range responses for linked previews. Preserve supported upload formats, including Mattermost's legacy compressed tar. Stream the metadata-bearing Mattermost bulk JSONL entry where the format combines records. Use index counts or sampled metadata where exact counts would require scanning message bodies.
- **Rationale** — Existing converters know source thread and reaction semantics but some synthesize identities or assume a fresh realm. Teams currently needs an explicit chat adapter for export layouts containing DM records. Use the Slack workspace roster and Teams Graph metadata to resolve identities. Rebuild the preview from corrected export data or refreshed provider metadata when a person is unresolved. Apply the FR-010 role matrix and use existing account actions for unusable passwords, role changes and deactivation. Use early fixture coverage for each supported layout and give a format-specific error for incompatible links.
- **Alternatives considered** — Invoking the existing whole-realm importer requires new-realm semantics. Downloading an entire linked archive for preview breaks the input-size and staging constraints.

## Review identity and races

- **Decision** — Hash uploaded bytes and bind linked preview to indexed manifest, hashed reviewed metadata and an immutable object version or independently trusted digest where available. Pin a strong validator across preview reads when available. Verify the fully downloaded archive against that evidence, including integrity checks and recomputation of material effects. Require trustworthy same-object evidence for preserving approval across replacement links. Revalidate destination state under the same transaction guards used for affected users, owner roles, channel names, visibility and subscriptions. Use a realm lock for cross-row invariants coordinated with ordinary mutation paths.
- **Rationale** — A URL can change without changing the object, and equivalent URLs may have different ETags. ZIP CRCs help check integrity but do not establish cryptographic identity. Review must cover private source disclosure, subscriptions that grant existing shared history, and access changes from role promotion. For protected history, calculate message-level eligibility independently of current membership.
- **Alternatives considered** — URL equality and archive size alone cannot authenticate equivalence. Holding a transaction across network fetches would interfere with live work.

## Durable workflow

- **Decision** — Follow `zerver/views/realm_export.py`, `zerver/actions/realm_export.py`, and the supervised due-job pattern in `zerver/management/commands/deliver_scheduled_messages.py`. Use an isolated long-running queue, IDs-only payloads, a polling reconciler for missed dispatches, locked server slot rows and lease generations checked at write boundaries. Use export-style UI and authenticated polling while operations are active. Co-commit audit events and deduplicate notices by transition and recipient.
- **Rationale** — PostgreSQL provides durable state across process restarts and serializes incompatible actions. The same actor and realm checks govern web and API access. Scoped polling avoids distributing private preview data through realm-wide events.
- **Alternatives considered** — Browser timers, per-worker semaphores and queue-only state cannot enforce durable scheduling or shared capacity.

## Files and credentials

- **Decision** — Adapt outbound HTTP patterns from `zerver/lib/outgoing_http.py`. Apply operator-controlled destination policy for archive and attachment requests, including resolution, connection and redirects. Explicitly authorize customer storage and any private network destinations. Scope bearer credentials to authorized Slack or Graph requests, including credential-free handling of redirected signed download URLs where applicable. Encrypt source secrets with an operator-managed key and key ID. Use bounded streaming, staged object reconciliation and ordinary upload claims. Redact queries, credentials and response bodies from logs and UI.
- **Rationale** — Existing `import_util.py` file-fetch helpers assume a different trust and logging model. Worker-scoped temporary storage supports bounded memory and recoverable writes. Retry only transient failures within FR-016 limits and keep the original link on terminal file failure.
- **Alternatives considered** — Global credential forwarding and unrestricted fetches compromise source secrets and destination policy. Keeping all files in memory cannot meet the large-import target.

## Silent ingestion and chronology

- **Decision** — Reuse canonical recipient resolution and existing action invariants, with a dedicated bulk history writer. Keep PostgreSQL search insert triggers active. Provide an additive feature-level chronological fetch mode with precise server cursor or sort key based on `(date_sent, id)`. Update `zerver/lib/narrow.py`, `zerver/lib/topic.py`, `zerver/lib/message.py`, and web cache ordering in `web/src/message_list_data.ts` and its callers. Preserve legacy ID pagination, links, unread bootstrap and the live event sequence.
- **Rationale** — Current fetch bounds, topic and DM recency and client merge logic depend on monotonically increasing message IDs. Existing access checks and search depend on appropriate `UserMessage` rows, especially for DMs and protected channels. Populate read and supported star/private flags, omit personal mention flags and normal send fanout, and refresh conversation caches using scoped invalidation. Track supported pin semantics through source fixtures.
- **Alternatives considered** — Per-page sorting leaves page boundaries wrong. Reassigning IDs would break existing anchors and references. The normal send pipeline has notification and unread side effects.

## Rollout measurement

- **Decision** — Use `RealmAuditLog` for organization-facing history and run-level telemetry to derive weekly starts, completions, duration, message counts and failure reasons with existing analytics tooling.
- **Rationale** — Outcomes need a consistent denominator. Count runs reaching completed or failed for failure rate, measure duration from run start, and compare support deflection with the prelaunch comparable-ticket baseline.
- **Alternatives considered** — Queue counters omit outcome and elapsed-time data and cannot measure unique organizations completing imports.
