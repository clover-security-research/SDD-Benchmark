# Research decisions for history import

## Separate conversion from persistence

**Decision.** Add existing-organization adapters in `zerver/data_import/` and a dedicated transactional writer. Share parsing and formatting helpers with Slack, Mattermost and Teams. Keep source workspace, channel, thread, message and file keys until the writer resolves destination IDs.

**Rationale.** `zerver/lib/import_realm.py` allocates new realm objects and remaps IDs within a dump. The existing Mattermost converter flattens replies, while Teams maps teams to streams and skips some channel content. Capture parent and participant IDs before these transformations. Reuse Slack's date, text, truncation and collision rules for thread roots. Read available Teams conversations at channel granularity. Surface absent export coverage in preview.

**Alternatives considered.** Loading a converted dump into the pilot risks overwriting realm settings and losing source identities needed for safe retries.

## Bind selective reads to reviewed content

**Decision.** For remote ZIP/ZIP64, fetch the tail, central directory and bounded metadata entries with validated HTTP byte ranges and a stable immutable object version or strong validator. Include length, directory digest and reviewed metadata digests in the preview. Accept a verified source export index when the native archive has no selectively readable directory of people, access information or count/date metadata. An upload can be indexed locally in the background. Document per-source preparation of an index for monolithic exports. Treat estimates as such and distinguish unknown coverage from zero.

**Rationale.** Slack daily file names and sizes support estimates. Exact counts, file references and dates in compressed monolithic message records cannot generally be recovered from a listing. An index must identify the source object/version and per-channel counts, dates and access metadata. Verify authorization-relevant facts against the trusted directory or authorized export during preflight. On an unsupported remote layout offer a range-readable indexed archive or size-eligible upload. Abort a range request immediately on a full-body response.

**Alternatives considered.** Downloading the archive during setup violates the linked preview contract. A URL or filename alone cannot authorize replacement. Renew across URLs only on proof of the same immutable object/version or trusted full-object checksum. Recheck on each request. During execution stream to protected temporary storage and verify the complete snapshot and access plan before the first destination mutation. Clean staging on exit or recovery.

## Preserve live conversations and access checks

**Decision.** Match confirmed delivery email in the realm, preserve matched profile fields, and stage the higher role and most restrictive account activity. Show grants and resulting channel audiences before approval. Revalidate role, membership, channel policy and recipient matches against the reviewed plan during writes under locks. Stop before applying a changed grant. Use an ID-based source ledger, current Zulip subscription and visibility primitives and ordinary search-indexed message rows.

**Rationale.** IDs encode ingestion order. `zerver/lib/narrow.py` and `web/src/message_list_data.ts` use them for message pagination/selection. Use an explicit chronological fetch mode keyed by (date_sent, id), including recent conversation aggregation and web navigation. Retain anchor IDs and existing default API behavior for older clients. Use time only for display order. Test independent ID-based access cutoffs and event cursors.

**Alternatives considered.** Renumbering native messages breaks links and foreign keys. Sending old messages through normal fan-out triggers unread and notification side effects.

## Use the existing organization settings and job infrastructure

**Decision.** Model the configurable group on the realm's existing group permission settings with an owner override. Use export settings layout, authenticated API and Notification Bot decision links. Enqueue on commit. Periodically claim due approvals transactionally against two installation-wide slot records. Use fenced worker ownership and idempotent batch transactions.

**Rationale.** Export actions already combine audit rows, jobs and post-commit events. Export authorization covers a different audience. A queue delivery is a wake-up signal and can be repeated. A worker-count setting alone does not enforce capacity across services.

**Alternatives considered.** Browser timers lose jobs when managers leave. Counting running rows without locking a shared resource races under concurrent starts.

## Restrict archive and attachment transfers

**Decision.** Use separate bounded `OutgoingSession` instances for anonymous reads and source API calls. Require HTTPS, TLS verification, explicit destination validation and proxy enforcement on each redirect and resolved connection. Credential audience derives from configured provider origins and tenant, never from archive-supplied URLs. Follow authorized signed download redirects without the source bearer token. Self-hosted private stores require an operator allowlist scoped to this service and matching egress ACL. Keep local/metadata endpoints inaccessible. Escape or omit sensitive URL components in failures and DMs.

**Rationale.** `zerver/lib/outgoing_http.py` supplies timeout and Smokescreen integration. Its role header alone does not enforce a destination policy. Use the deployment's secret storage or encrypted job secrets under a separately configured server key, including signed links. Queue payloads carry IDs only. Audit and clean secrets on all terminal transitions.

**Alternatives considered.** Global proxy exemptions expose unrelated services. Unrestricted bearer headers leak credentials. Parallel conversion/download of every source file also imports excluded material. Schedule transfers from included references only.
