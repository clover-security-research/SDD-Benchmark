# Channel Feeds design decisions

## Fetching and parsing

**Decision.** Share one fetcher across preview and polling. Use Requests via
`OutgoingSession` with explicit proxy enforcement even in development, no
automatic retries, cookies or redirects, and a cancellable total deadline.
Use the existing defusedxml parser for RSS (including RDF) and Atom, and
Python JSON for JSON Feed. Normalize HTML to text before Markdown escaping.
Bound nesting, item sizes and decompressed bytes. Disable DTDs, entities
and external resources in feed and OPML parsing.

**Rationale.** `zerver/lib/outgoing_http.py` supplies socket timeouts and
Smokescreen routing. Neither a socket timeout nor its currently unused role
header guarantees the required total time or tenant policy. Use a dedicated
operator-configured enforcing proxy route per approved realm, checking DNS
answers at connection time and denying infrastructure and metadata addresses.
Fail closed without that route. Test using controlled fake transports.

**Alternatives considered.** Direct internal requests would bypass policy.
An auto-discovering reader could make extra requests outside the budget.
Explicit version adapters keep the supported formats testable without a new dependency.

## Secret handling

**Decision.** Use authenticated encryption from the existing cryptography
dependency with random nonces, key IDs and realm/feed/field associated data.
Provision a dedicated key via installation secret generation, retain old keys
during rotation and re-encrypt before retirement. Treat userinfo, query,
fragment and opaque paths as protected. Default ambiguous addresses to
withheld. Permit keyless storage only for validated public addresses without
credentials. Require explicit public classification for exportable ordinary
paths. Keep the host separately for display.

**Rationale.** Maintenance rights include replacement but never retrieval.
Check source-derived titles, links, authors, summaries and diagnostics for
secret echoes before rendering. Suppress uncertain material, especially
authenticated response excerpts. Exclude raw request data, reader paths,
query strings and exception payloads from proxy, application and error logs.

**Alternatives considered.** Masked form round trips risk replacing secrets
with placeholders. Stripping only query parameters misses path tokens.

## Scheduling and ownership

**Decision.** Follow `zerver/management/commands/deliver_scheduled_messages.py`
for supervision and use a dedicated RabbitMQ queue. Claim due rows in indexed
batches with skip-locked row locks and expiring leases. Publish IDs and lease
versions via `queue_event_on_commit`. Fetch outside transactions. Serialize
final writes with edits and deletion. Use a realm-owned Feed Bot independent
of the creator, with private subscriptions managed by the server.

**Rationale.** Queue retries can repeat a check. A unique seen ledger plus
atomic message writes also covers summaries and first delivery. Expired claims
recover from publication or worker failure.

**Alternatives considered.** A latest-date cursor loses out-of-order items.
One sequential minute loop cannot cover a simultaneous burst of slow feeds.

## Reader identity and reuse

**Decision.** Use `web/src/hash_util.ts`, `zerver/lib/url_decoding.py` and
`zerver/lib/narrow.py` with the same semantics as `api_docs/construct-narrow.md`.
Sign the immutable issued path with Django signing and a dedicated salt.
Persist personal bindings so a full conversation move can change the resolved
target without changing the signed path. Use an issuance identifier in the
signature value to distinguish later reuse of an old topic name.

**Rationale.** A with-message anchor can disappear. Update bindings alongside
topic policy changes in `zerver/actions/message_edit.py`. Follow complete moves
and renames, retaining partial splits on the surviving source. Unsigned URLs
always resolve literally under current spectator rules.

**Alternatives considered.** A URL-only cache mixes personal matches. Query
current matching IDs and representation versions before reusing serialized
bytes. This costs one visibility evaluation per refresh but avoids depending
on asynchronous invalidation for privacy. Measure query cost under load.

## Permissions and migration

**Decision.** Mirror the realm group-setting machinery in
`zerver/models/realms.py` and the action/view separation of realm playgrounds.
Use the existing RSS integration registration in `zerver/lib/integrations.py`.
Offer setup for an active identifiable RSS bot, with explicit admin selection
of the active bot when external configuration cannot identify it reliably.

**Rationale.** The external scheduler may be the only holder of the URL and
destination. Require review of missing fields and show separate retirement
instructions. Apply the creation group even to administrators creating feeds,
including bulk activation. Permit administrators to inspect imports regardless.

**Alternatives considered.** Guessing from bot display names risks migrating
unrelated bots. Automatic external shutdown is outside Zulip's control.
