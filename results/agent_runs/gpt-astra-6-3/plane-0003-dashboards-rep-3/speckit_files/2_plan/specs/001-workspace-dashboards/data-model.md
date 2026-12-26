# Dashboard data model

Use Django BaseModel UUIDs, timestamps and soft deletion in plane/db. Scope every lookup and related ID through the parent workspace. Use conditional uniqueness on live rows for editable records. Keep delivery deduplication keys through the retry window.

| Record | Fields and constraints |
|---|---|
| DashboardSettings | One per workspace, enabled, allow_public, sender_name without line breaks. Missing rows use defaults from research. Instance public and external overrides are independent. |
| InternalSource | Workspace, canonical hostname or CIDR, unique per workspace, approving admin. Self-managed only. |
| Dashboard | Workspace, owner user, required trimmed name, description, icon or emoji, mode private/people/workspace, validated defaults JSON, integer revision, indexed last_opened_at, suspended_at. Index workspace and owner. |
| DashboardMember | Unique dashboard/user, viewer or editor. Validate current active workspace membership and editor role on writes and reads. |
| Widget | Dashboard, title, kind, x/y/w/h, ordered position, versioned source JSON per contract. Integer x,y ≥ 0, w,h ≥ 1, x+w ≤ 12, no overlap. Unique position per dashboard at commit. |
| Connection | One per external widget. Protected URL, optional header name and encrypted value, path, unit, sparkline, interval minutes, indexed next_fetch_at, configuration revision, last success time/value, sanitized status/excerpt and failure time. |
| Reading | Connection, sample time, finite decimal value. Unique connection/scheduled slot. Keep latest 100 successes for sparkline. |
| Digest | Dashboard, subject, local time, IANA zone, recurrence and weekdays or month day, revision, indexed next_due_at UTC, last_sent_at. |
| Subscription | Digest, member user XOR external address, normalized address key, unsubscribe version and suppressed_at. Deduplicate resolved addresses per digest, retain suppression across list edits including duplicate member/external entries. |
| Occurrence | Digest, unique per-digest trigger key (local scheduled date/time or manual request UUID), saved scope fingerprint, immutable private snapshot reference, state and timestamps. |
| Delivery | Unique occurrence/normalized address, subscription reference, pending/claimed/sent/skipped/failed/uncertain, lease, attempts, provider reference. |
| Publication | One per dashboard, enabled, random page nonce, independent embed generation. Embed issuance and expiry are signed claims. |
| DashboardEvent | Workspace, dashboard UUID retained after deletion, actor, type, timestamp, optional digest UUID, trigger and actual count. Index workspace/time. Exclude payloads and recipient data. |

## Invariants and transitions

- Lock dashboard with select_for_update inside atomic mutations. Compare revision, validate complete proposed state including ≤24 widgets and ≤5 digests, then commit and increment revision. Use a new parent and remapped IDs for atomic copies. Re-encrypt credentials server-side, reset readings, grants, digests and publication. Bind retained credentials to the original origin. Never accept arbitrary connection IDs.
- Only current owner projects are newly selectable. Preserve previously valid selections after transfer or copying. Recompute visibility on every read. Owner departure latches suspension of owner jobs and publication until transfer. Remove obsolete grants on departure/demotion without removing independent access. Transfer changes principal and invalidates snapshots. Deletion tombstones children, revokes tokens and cancels pending work. Dispatch invalidations after commit.
- Disabled workspace or capability blocks corresponding reads, writes and jobs. Public disable at any level invalidates both generations, including across re-enable (include durable instance and workspace disable epochs in tokens). Rotation replaces page nonce alone.
- External success appends a reading and clears failure. Failure preserves last good data, marks stale or unavailable. Discard late results after reconfiguration or removal. Recheck policy before each fetch.
- Claim due rows with skip_locked, insert occurrence and advance schedule atomically. Skip absent dates, choose earliest UTC instant for ambiguous local time and advance minute by minute through gaps using UTC round trips. Manual sends leave cadence unchanged. Validate current owner scope before snapshot and each handoff. Cancel remaining deliveries if snapshot visibility becomes invalid. Recheck subscription and member status before sending. Retry definite transient failures within deadline with the same key. Reconcile uncertain handoffs. Purge private artifacts after terminal reconciliation.
