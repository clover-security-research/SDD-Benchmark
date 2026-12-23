# Channel Feeds Research

## Decisions

### Application structure and message delivery

**Decision**: Implement Channel Feeds inside the existing Zulip Django application. Keep model writes and authorization in `zerver/actions/`, API endpoints in `zerver/views/`, model definitions in `zerver/models/`, and polling/delivery work in a queue worker. Send channel messages using the existing message-send actions, with a dedicated realm Feed Bot sender.

**Rationale**: This follows Zulip's current application structure and preserves message rendering, permission checks, fanout, event delivery and message history behavior. The repository documents RabbitMQ queue processors in `docs/subsystems/queuing.md`; feed retrieval has network latency and belongs outside interactive requests. Zulip's internal bot setup is in `zerver/actions/create_realm.py` and `zerver/lib/server_initialization.py`.

**Alternatives considered**: A standalone feed service or one user-owned bot per feed would create a second persistence/runtime boundary or make delivery depend on an individual user's lifecycle. Neither matches the organization ownership and designated sender requirements.

### Retrieval scheduling and delivery idempotency

**Decision**: Store `next_fetch_at` and a short-lived worker lease on each feed. A periodic management command claims due rows in bounded batches and enqueues feed IDs; workers fetch outside database transactions, then use a short transaction and the unique `(feed, item_identity)` constraint to record observed items and post only new ones. Keep the item record and corresponding Zulip message association consistent through the message-send action. The first successful fetch records older items but posts only the three newest.

**Rationale**: Zulip already uses management commands for periodic work and RabbitMQ workers for deferred work. Database uniqueness and bounded leases let multiple workers process different feeds while making duplicate queue events, retries and worker restarts safe. Network requests must never hold database row locks open.

**Alternatives considered**: Polling every feed synchronously in a single request or long-running cron invocation risks timeouts and makes a slow source delay unrelated feeds. Enqueueing without a durable due timestamp or idempotency key makes late/repeated work and duplicate posting harder to control.

### Source parsing and resource limits

**Decision**: Use a maintained Python parser for RSS 0.9x/2.0 and Atom 1.0, with a small validated JSON Feed 1.0/1.1 adapter. Normalize supported item properties into one internal representation. Bound response bytes and parsing work; reject unsafe XML features; normalize stable item identities using GUID/ID, then link, then a digest of unchanged normalized item content.

**Rationale**: Zulip currently has no feed parser dependency or feed-specific parser. Reusing an established RSS/Atom parser reduces format edge cases; JSON Feed is JSON and can be validated against the explicitly supported fields without bending XML parser behavior. Response and parsing bounds protect workers from malformed or oversized third-party input.

**Alternatives considered**: A hand-written RSS/Atom parser would duplicate mature format handling. Treating any JSON document as JSON Feed would accept malformed or unrelated responses as valid feeds.

### Outbound network access and company-network feeds

**Decision**: Fetch public sources through `zerver.lib.outgoing_http.OutgoingSession`, which supplies timeouts and routes production HTTP(S) through the configured Smokescreen proxy. Allow only HTTP(S), disallow embedded URL credentials, cap response size/time, follow no more than five redirects, and validate every redirect target. Add a separate explicitly configured transport for feeds marked `on_company_network`; if that transport is not configured, reject preview/save with a clear explanation. Marking a feed never disables validation or turns arbitrary host access on in the normal transport.

**Rationale**: `zerver/lib/url_preview/preview.py` is the closest outbound-request pattern, and Zulip's existing proxy provides an egress boundary. No company-network connector exists in this checkout. Requiring instance-level network configuration separates internal-source access from normal public fetching and addresses the spec's rule that internal destinations are not fetched through the default path.

**Alternatives considered**: Fetching directly from Django workers bypasses Zulip's controlled outbound HTTP layer. Treating an organization flag as sufficient to access any private IP would conflate a product classification with a network security boundary. An allowlist of private hostnames alone is fragile against DNS rebinding and redirect changes.

### Feed credential storage

**Decision**: Encrypt source Basic credentials and header-token values before storing them in PostgreSQL, using authenticated encryption with a dedicated instance-level key held in operator-managed secrets configuration. Keep authentication type and non-secret configuration queryable; return only whether credentials are configured. If the key is unavailable, allow unauthenticated feeds but refuse authenticated create/update operations with an actionable error. Do not include usernames or secret values in API responses, logs, audit records, HTML, or OPML.

**Rationale**: The repository has no reusable encrypted arbitrary-field storage facility. The instance secret file is already the operator-managed location for deployment secrets, while `cryptography` is a project dependency. This meets FR-025's degraded behavior and FR-005's write-only contract without treating database access as access to plaintext feed credentials.

**Alternatives considered**: Storing credentials in plaintext or relying on database permissions does not provide at-rest secrecy. Reusing a user's API key or Zulip API authentication would grant unrelated privileges and couple feed health to a user. Disabling all feeds when no encryption key exists conflicts with FR-025.

### Personal and public feed links

**Decision**: Create a saved `FeedViewLink` record for each shared view. Personal links use an independent high-entropy bearer token; persist only a cryptographic digest and invalidate all a user's links in the reset action and on account deactivation. Do not reuse `UserProfile.api_key`. Resolve a saved, server-validated view descriptor using stable resource IDs and the owner's identity, then fetch at most 50 newest messages through the existing message/narrow access machinery. Provide separate Atom and JSON Feed 1.1 serializers. Public channel/topic links use an explicit web-public view descriptor and continue to enforce Zulip's spectator/web-public rules.

For topic views, persist the channel identity and topic identity in a way that existing topic rename/move operations can update. Treat personal link possession as the authorization specified in the feature spec, including persistence across subscription changes; the user can revoke this access by resetting links.

**Rationale**: `zerver/views/message_fetch.py` and `zerver/lib/narrow.py` already implement message selection and web-public restrictions. `UserProfile.api_key` authorizes broader API operations and has a separate regenerate flow, so it is inappropriate for read-only feeds. Zulip has no existing feed serialization or revocable saved-view token implementation. The spec requires links to survive renames, topic moves and subscription changes, which mutable URL fragments and a fresh subscription check cannot provide.

**Alternatives considered**: Reusing an API key is overbroad. Storing a raw arbitrary narrow in the URL can leak mutable or unsupported query syntax and does not give stable resource identity. Resolving channel/topic names on every request breaks after renames. Allowing anonymous requests to use the ordinary message endpoint would risk weakening its web-public-only behavior.

### Audit, permissions, and analytics

**Decision**: Add an organization group setting for feed creation using existing `Realm` group-permission conventions, defaulting to organization members. Keep feed maintenance checks explicit: creator, organization administrator, or current destination-channel subscriber. Record create/update/delete/company-network changes and link resets through `RealmAuditLog`, recording changed field names but never credentials. Add aggregate feed counts, posted-item totals, fetch-failure causes and feed-link request counts to the existing analytics framework in `analytics/`.

**Rationale**: Zulip already represents organization group permissions on `Realm`, records realm changes with `RealmAuditLog`, and documents low-cost aggregate reporting in `docs/subsystems/analytics.md`. This keeps policy, auditing and operational reporting aligned with existing admin behavior.

**Alternatives considered**: A separate ad hoc permission table would duplicate group-setting behavior. Putting secrets in audit data would violate FR-005. Recomputing all operational measures from the large message tables on each request conflicts with the analytics subsystem's performance goals.

### Beta and general-availability scope

**Decision**: Build feed creation, preview, polling, management, feed links, admin settings, audit and analytics as the beta capability. Add OPML 2.0 organization export/import with channel-name mapping and credential re-entry in the GA portion of the feature. The import contract includes a validation/mapping preview before creating feeds.

**Rationale**: The feature assumptions explicitly place OPML transfer in GA, while the beta is feed-in plus feed links. Keeping this boundary avoids making transfer work a prerequisite for validating the core use cases while retaining the stated FR-023 and FR-024 behavior in the overall design.

**Alternatives considered**: Omitting OPML entirely would leave specified requirements unplanned. Requiring OPML before the beta would contradict the documented scope split.

## Repository Evidence

- `docs/subsystems/queuing.md`: queue processor placement, publication and deployment registration.
- `zerver/lib/outgoing_http.py` and `zerver/lib/url_preview/preview.py`: outbound HTTP defaults and proxy use.
- `zerver/views/message_fetch.py`, `zerver/lib/narrow.py` and `zerver/tests/test_message_fetch.py`: message retrieval and existing anonymous web-public restrictions.
- `zerver/actions/message_send.py`, `zerver/actions/create_realm.py` and `zerver/lib/server_initialization.py`: shared message posting and internal bot setup.
- `zerver/models/realm_audit_logs.py` and `zerver/actions/realm_settings.py`: audit event and group permission patterns.
- `docs/subsystems/analytics.md`, `analytics/lib/counts.py` and `analytics/models.py`: organization-level aggregate statistics.
- `web/src/navigation_views.ts`, `web/src/stream_popover.ts` and `web/src/topic_popover.ts`: view metadata and channel/topic menu actions. The existing “channel feed” help article describes Zulip's message timeline and is not an external-feed implementation.
