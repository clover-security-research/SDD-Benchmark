# Channel Feeds design decisions

The decisions below resolve the implementation choices for [the specification](spec.md). Paths refer to the repository root.

## Source parsing and delivery

**Decision.** Fetch bytes once through the bounded transport. Normalize RSS 0.9x (including RDF), RSS 2.0, Atom 1.0 and JSON Feed 1.0/1.1 into the same item structure. Use the existing defusedxml dependency for XML and Python JSON parsing for JSON Feed. Disable external resources. Select by publication time with source order as the stable tie-break and fallback. Post the selected window oldest first so the topic reads chronologically. Use one formatting function for preview and sending. Escape title, author and topic substitutions as data, allow safe link schemes, remove active markup, suppress unsolicited mentions, and use convert_html_to_markdown in zerver/lib/markdown/from_html.py. A GUID-only item without a safe link gets a bold plain title. Omit unavailable date or author portions without inventing metadata.

**Rationale.** Six formats have a small common delivery surface. Local parsing and fixtures for each dialect let us test ordering, namespace handling, malformed entries and rendering independently of network I/O.

**Alternatives considered.** An external RSS job depends on operator maintenance. A parser that opens URLs itself would introduce a second fetch path.

## Network and secret boundaries

**Decision.** Build one feed transport on zerver/lib/outgoing_http.py. Require a policy-enforcing egress endpoint in every deployment, including development fixtures. Validate scheme, effective host and port for every hop. The egress endpoint must enforce address policy on the actual connection, including DNS and IPv6. For company feeds require an operator-defined destination policy scoped to the installation and realm plus explicit owner/admin approval for the source. Use a separately restricted proxy policy. Reject loopback, link-local, metadata and unapproved destinations. Disable environment overrides, ambient credentials, cookies, automatic redirects and retries. Enforce a wall-clock deadline over DNS, redirects and body reads, plus a streaming limit on decompressed bytes. Cap at five hops. Drop validators across address changes. Only persist an authorized permanent hop after success and a matching configuration revision. A new origin requires credential replacement when authenticated and renewed internal approval when applicable. A proposed internal URL can remain pending without scheduling a fetch.

**Rationale.** OutgoingSession sets ordinary request timeouts and configures a proxy in production. Its role header alone does not create an ACL and a read timeout alone cannot bound an entire response.

**Alternatives considered.** A process-wide proxy exemption would give unrelated requests internal reachability. A hostname preflight alone cannot enforce the address actually contacted.

**Decision.** Use installation-generated versioned authenticated encryption from the existing cryptography dependency for the full source URL and credential bundle. Bind stored material to the realm and subscription. Integrate setup/upgrade with scripts/setup/generate_secrets.py, provision development/test keys, and require the key before accepting any secret. Render only the host. Treat arbitrary path segments, query strings and userinfo as potentially secret. For OPML, transfer an address only when known to be nonsecret (e.g., an explicitly designated public address with no embedded credential indicators). Default ambiguous addresses to replacement-required. Never auto-classify an arbitrary path as public. Edits by collaborators can retain a write-only configuration for the existing destination. Require fresh source authorization/secret input before moving an authenticated or private source to a different audience. Do not carry secret headers onto a new origin. Reject transport-controlled request headers and control characters.

**Rationale.** Private addresses can contain opaque tokens anywhere. Host-only presentations and conservative export preserve confidentiality across events, diagnostics and transfer.

**Alternatives considered.** Masking only query parameters misses path secrets. Keep examples, proxy/application access logs, exception reports, browser telemetry and analytics free of source URLs, authorization headers, signed reader URLs and upstream bodies. Return inert excerpts only for safely disclosable public responses; otherwise report a classified error.

## Scheduling and atomicity

**Decision.** Follow the supervised dispatcher pattern in zerver/management/commands/deliver_scheduled_messages.py. Index due active subscriptions. Dispatch feed IDs and a lease token via the existing queue system. Bound concurrency per installation and realm. Use expiring leases and configuration revisions. Fetch outside database transactions. Re-lock and verify ownership, lease, revision, current destination, entitlement and posting policy before committing. In one database transaction insert seen identities, send messages through Zulip's message actions, advance validators, health and due time; publish notifications on commit. Initial save uses a fresh bounded fetch and commits the subscription, bot membership, initial history and messages together. A paused creation defers initialization and the three-item delivery until activation. Do not use creator credentials for delivery.

**Rationale.** Queue delivery and HTTP can repeat. The subscription lock, revision and database uniqueness make the outcome independent of worker crashes, overlapping schedules and old responses. A bounded dispatcher can be sized against the 300-feed trial.

**Alternatives considered.** Sending before remembering identities duplicates messages on retry. Holding a database lock during I/O increases contention for ordinary Zulip requests.

## Reader identity, moves and caching

**Decision.** Preserve exact web narrow path bytes, sign a domain-separated realm/user/reset-generation/path tuple using Django signing, and verify through the library. Sign once for both suffixes. Bind personal paths to stable operands at issuance. Reuse zerver/lib/url_decoding.py and the authenticated and spectator fetch paths in zerver/views/message_fetch.py and zerver/lib/narrow.py. Resolve live permissions before either a cache hit or a conditional response. Persist the current logical target for personal topic links and maintain it transactionally through full topic moves/merges in zerver/actions/message_edit.py. For partial moves keep the source topic unless the link has a moved message anchor, following web narrow semantics. Reset discards prior bindings or namespaces them by generation. An inaccessible personal target yields an empty authorized feed.

**Rationale.** The existing with operator follows an accessible message and can fall back to old operands if it disappears. A binding also handles an empty topic or deleted anchor. The path remains immutable while the target changes.

**Alternatives considered.** A bearer API key grants broader access. Raw topic names or a cached permission decision alone cannot meet the move and revocation requirements.

**Decision.** Compute a current authorized projection for at most 50 messages in a consistent database snapshot. Fingerprint ordered identities and every output dependency, including rendered content version, sender display and avatar, permalink, feed metadata, and any viewer-specific rendering. Use one deterministic serializer per format; scope its cache key to realm, format, resolved view and principal (common spectator scope for public views), projection and serializer version. Use a shared cache with single-flight construction, at most 300 seconds of reuse and ETags over actual output. Sender/profile edits, deletion, visibility changes and flag-based narrows must affect the authorized projection immediately. Empty feeds need deterministic metadata. Suppress downstream shared caching and require revalidation.

**Rationale.** Concurrent public readers share preparation while request-time queries catch changes even if an event listener or an invalidation job is delayed. Measure projection query cost separately from serialization.

**Alternatives considered.** A time-only cache or checking If-None-Match before authorization violates next-request revocation. Hashing a fully serialized document on every hit would defeat the preparation target.

## Release and transfer

**Decision.** Use one server-side eligibility predicate for discovery, API mutations, readers, outstanding jobs and migration actions. Default on for self-hosted, Cloud Plus and Standard (including sponsored Standard with equivalent entitlements); default off for Cloud Limited. An installation override can disable all delivery and access without discarding configuration. Treat OPML as a separate GA capability. Parse bounded OPML 2.0 as inert XML, map channel names within the importing realm, and validate fallback, posting rights and administrator authority before applying. Never fetch an imported internal or incomplete source pending local approval and replacements.

**Rationale.** zerver/models/realms.py already represents plan types. zerver/lib/integrations.py registers RSS as a Python API integration, so Zulip can prefill discoverable bot/channel metadata but cannot recover an external script's configuration.

**Alternatives considered.** Importing foreign secrets or approval would change the disclosure boundary. An automatic cutover cannot ensure the operator has stopped the external job.
