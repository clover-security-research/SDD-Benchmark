# Research decisions for history import

## Merging into a live realm

**Decision.** Share source parsing, Markdown, reaction and topic conversion from `zerver/data_import/{slack,mattermost,microsoft_teams}.py`. Add a streaming reader per source with stable source keys and a realm-scoped writer. Extend Teams chat ingestion and membership/role extraction. Treat local source IDs as namespaced by workspace and entity type.

**Rationale.** The converters target intermediate realm dumps. `zerver/lib/import_realm.py` allocates destination IDs while importing a new realm. Its realm-wide settings, user creation and recipient assumptions do not describe a live merge. Mattermost's existing JSONL reader materializes the export. Incremental staging bounds memory and gives retries durable identities.

**Alternatives considered.** Running the management commands against a populated realm risks overwriting unrelated state. Replaying historical messages through normal sends would trigger delivery side effects.

## Previewing large archives and renewing access

**Decision.** For HTTPS ZIP/ZIP64, range-read the directory, selected metadata members and per-channel summaries. Require valid partial responses with consistent length and representation identity. For Slack, fetch directory metadata with the workspace-bound token where email or role data is missing. Use source dates and per-conversation uncompressed message bytes for estimates. Where native layouts mix posts and required metadata in one compressed member (notably Mattermost import.jsonl), provide a local streaming packaging utility to add a versioned summary/index inside the same ZIP. Offer direct upload of native exports for full local inspection within the cap. Explain repack/upload during preflight if a linked format cannot meet the bounded-read contract.

**Rationale.** ZIP timestamps describe files, not conversations. Entry sizes alone cannot reveal people, file references or message dates inside an opaque member. A complete index contains stable conversation/person keys, memberships, date extrema, file reference IDs and byte totals per conversation, including DMs. Deduplicate shared references when aggregating scope. Cross-check the index against streamed records before applying the merge.

**Alternatives considered.** Downloading an entire linked export during setup violates FR-05. ZIP CRCs and a new URL with the same filename do not establish content identity. Bind a strong HTTP validator to its stable resource identity or use a provider's immutable object/version. For cross-resource renewal require a trusted full-object digest known at approval and verify it before writing. Reject unverifiable renewal. Keep signed URLs out of durable identifiers.

## Scheduling, storage and egress

**Decision.** Use PostgreSQL for state, two durable capacity slots per installation, an always-on due-job dispatcher, and queue wakeups. Acquire slot and run together under row locks. Permit one writer per realm. Renew leases and fence stale workers with a generation checked in every write transaction. Deduplicate bot delivery through a transactional outbox with unique transition/recipient keys. Use a restricted object prefix for staging and a secret reference backed by deployment-key authenticated encryption, independent of the database.

**Rationale.** The scheduled-message delivery command already separates due-time eligibility from browser sessions. Export actions demonstrate bot DMs and post-commit events. Existing tusd intake has `MAX_WEB_DATA_IMPORT_SIZE_MB`; a merge upload needs a realm/starter-bound claim. `zerver/lib/outgoing_http.py` provides a proxied session; private egress requires an explicit deployment-authorized route. Validate scheme, destination, actual connection and redirects through that policy. Attach authorization only for the configured source tenant/origin, reminting scoped access where necessary.

**Alternatives considered.** A per-process semaphore cannot cap multiple hosts. An archive-provided hostname cannot authorize private egress. A generic export job lacks decision and restart semantics.

## Chronology

**Decision.** Preserve native IDs. Use a chronological read mode ordered by original UTC timestamp at database precision, then message ID. Return a lossless ordering key and resolve ID anchors into that tuple after checking access. Apply the same comparison on both sides of the anchor, in first-unread/date lookup, recent conversations, topic summaries and browser lists. Keep existing API pagination as the legacy default. Enable chronological mode in the web client for affected realms and advertise support to other clients.

**Rationale.** `zerver/lib/narrow.py`, `zerver/lib/topic.py` and `web/src/message_list_data.ts` currently rely on ID ordering or maximum ID. Backdating date_sent alone leaves old posts at the end. Separate the display key from stable identifiers, authorization boundaries, event cursors and retention semantics.

**Alternatives considered.** Renumbering messages breaks permalinks and foreign keys. Sorting a fetched page in the browser leaves page boundaries and latest-topic selection incorrect.
