# Phase 1 data model

Use UUIDs, timestamps and team-scoped foreign keys. Add reversible Sequelize CLI migrations, indexes and model registration. Keep new tables additive and initialize bindings lazily for restored documents.

| Record | Fields and invariants |
|---|---|
| Team preferences | reachInternal nullable with self-hosted true and cloud false fallback, policy generation, rollout membership. Only admins change reach. |
| DataConnection | team, creator, trimmed name, HTTP(S) base, auth mode and optional key name, Encrypted secret payload, sendReaderIdentity false, allCollections or nonempty scoped collection join, auth generation, deletedAt. Index team and collection lookup. Replace credentials atomically and clear obsolete modes. |
| liveDataTable node v1 | blockId unique within document, discriminated source (connectionId + relative path/query, public URL, or spreadsheetId + A1 range + authorId), format, array path segments, ordered unique field keys with labels, interval minutes 5/15/60/360/1440 or manual. Default 60. No values, tokens or consent. |
| Sheets grant and approval | IntegrationAuthentication scoped to member, team and provider with encrypted tokens, expiry, generation and revokedAt. Approval binds grant generation to document/block, spreadsheet, tab and normalized authorized rectangle. Store pending request and consenting candidate separately. |
| Binding | unique team/document/block, approved source fingerprint, generation, author approval, state, stoppedAt, retainUntil. Index connection and grant for invalidation and unresolved ownership listing. |
| Audience | binding + reader UUID for personalized sources or shared sentinel, lastViewedAt, nextDueAt, retrieval key, pinned success ID, last attempt ID. Unique per binding and audience. Index due time/activity and retrieval key. |
| Retrieval | unique team + keyed digest, lease owner/expiry, monotonic fence, latest automatic success ID. Immutable successes store selected field values by key, success time, row count and truncation reason. Index unreferenced expiry for cleanup. |
| Inspection | binding generation or short-lived preview ID, requesting editor, audience and attempt sequence, sanitized diagnostic fields per contract. Keep latest eligible attempt only, expire previews after 15 minutes. |

## Identity and transitions

Digest canonical effective URL including ordered query pairs, source kind and ID, policy and credential generations, format, array path, sorted selected keys, Sheets grant generation and approved target, and verified reader ID plus email digest when sent. Exclude labels, presentation order and cadence. Never use raw credentials as keys.

On insert authorize selection and load once. On content save reconcile current node against approved binding. Duplicate IDs keep the first occurrence and receive fresh IDs thereafter via RepairPlugin. A new or changed source needs editor authorization before activation. A move alone preserves the existing binding. Copies, templates, imports and revision restores revalidate local authority or remain disconnected. Ignore absent blocks immediately and retire their bindings. Label/order changes retain compatible values. Source, projection or authority changes detach incompatible snapshots.

Active → stale on failed attempt with compatible success, otherwise unavailable. Success clears errors. Deletion → removed, suspension/removal → needsOwner. Freeze existing permitted audience pointers for 30 days from the event, deny after deadline even before cleanup. Disconnect → reconnect with indefinite retained values until reconnect, removal or document deletion. Revoke reads and token renewal synchronously via authoritative status checks. Owner loss supersedes disconnect. Purge expired pointers and unreferenced payloads, keeping unresolved ownership records. Never keep serving a shared snapshot after personalization is enabled.

Lock target rows in short transactions with NO_KEY_UPDATE, replace JSON attributes and bump generations on changes. Verify consent and candidate access before atomic transfer. Coordinate author changes with the current document under lock via DocumentHelper.applyToState and withTrailingNode. Reject stale revisions. Schedule optional follow-up after commit. No transaction spans network I/O.
