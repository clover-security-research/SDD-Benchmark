# Research: Channel Feeds

## Decisions

### Feed parsing and normalization

- **Decision**: Add the `feedparser` dependency for RSS 0.9x/1.0/2.0 and Atom 1.0, then normalize parser output into an internal item shape. Validate JSON Feed 1.0/1.1 and normalize it with Python's standard JSON parser. Use the fetched response body rather than allowing a parser to fetch a URL itself.
- **Rationale**: Zulip currently has no feed ingestion subsystem or parser dependency. `feedparser` normalizes the many RSS variants and Atom into common fields; JSON Feed is specified separately as JSON and is straightforward to validate and normalize against its version and item fields. Keeping HTTP fetching separate preserves Zulip's proxy, timeout, redirect, and response-size controls. [Universal Feed Parser normalization](https://feedparser.readthedocs.io/en/stable/content-normalization.html), [JSON Feed 1.1 specification](https://www.jsonfeed.org/version/1.1/).
- **Alternatives considered**: Write XML handling for all RSS/Atom formats with `defusedxml`; rejected because format variation and date/content conventions are easy to mishandle. Let `feedparser` download URLs itself; rejected because it would bypass `OutgoingSession` and the required fetch controls.

### Fetch scheduling and delivery

- **Decision**: Run a once-per-minute Django management command to claim bounded due feeds and enqueue their IDs to a dedicated channel-feeds worker queue. The worker fetches and records results; use database locking/leases and per-feed uniqueness to avoid overlapping polls and duplicate delivery. Send feed messages through the existing message action path with a stable integration sender.
- **Rationale**: Zulip uses Django management commands for cron work (registered in Puppet) and queue workers for asynchronous jobs. Due-time queries avoid a customer-managed script. A bounded command and separate queue keep slow endpoints from blocking scheduling and protect other worker queues. The existing message action path preserves message validation, persistence, and events without tying operation to a creator's active status.
- **Alternatives considered**: Fetch every due URL synchronously in one cron command; rejected because a few slow or numerous feeds can exceed the cron window. Use a feed creator as sender; rejected because creator deactivation or channel departure must not stop operation.

### URL access, redirects, and private-source policy

- **Decision**: Use `zerver.lib.outgoing_http.OutgoingSession` for preview and polling, with explicit response-size and timeout bounds and a maximum of five redirects. Rely on Smokescreen and operator-configured allow rules for private destination reachability. Treat the `company_network` field as admin intent/display metadata only; it does not bypass network ACLs.
- **Rationale**: `OutgoingSession` installs timeouts and routes production HTTP(S) through Smokescreen. Zulip's production network controls deny private destinations unless an operator allows them. Feed URLs and redirect targets are untrusted input and must retain those controls. The company-network acceptance scenario is met only when the instance operator has enabled the relevant destination range.
- **Alternatives considered**: Let an organization-level flag permit arbitrary RFC1918/loopback requests; rejected because a tenant setting must not bypass server-level SSRF protections. Fetch without proxying after validating only the first URL; rejected because redirect chains can target another host.

### Secret and source-address storage

- **Decision**: Introduce an optional dedicated `CHANNEL_FEED_CREDENTIALS_KEY` setting backed by the deployment's secret configuration. Encrypt Basic credentials, header tokens, and any source URL containing userinfo or a query string with AES-GCM; include a key version and feed ID as associated data. Keep authentication type, safe host, and credential-presence metadata separate. Return only type/presence, require replacement values for changes, and make authenticated or credential-bearing-URL actions unavailable without the key. Do not place values in logs, audit data, API responses, or OPML.
- **Rationale**: Repository searches found no general reversible field-encryption abstraction. Existing symmetric encryption uses are purpose-specific and do not establish a suitable feed credential lifecycle. A separate key avoids coupling encrypted database values to Django's signing key and gives operators a clear provisioning/rotation path. Treating query-bearing URLs conservatively protects embedded access tokens. AES-GCM is already provided by the repository's `cryptography` dependency.
- **Alternatives considered**: Store upstream secrets as plaintext; rejected because database reads and exports could disclose them. Reuse a user's Zulip API key or a push-notification key; rejected because those keys have different owners, purposes, and rotation lifecycles. Store only a redacted URL; rejected because the worker then could not fetch the original source.

### Item identity, retention, and failure notices

- **Decision**: Normalize item identity as the source identifier, falling back to link; discard or quarantine items with neither rather than re-posting them indefinitely. Store a unique `(feed, normalized_identity)` record for both initially skipped and delivered items. Persist ETag/Last-Modified, status, consecutive-failure start, and notice-message ID on the feed. Update redirect address only for permanent redirects after revalidating/redacting it.
- **Rationale**: Feed edits and fetch retries must not create duplicates. A database uniqueness constraint makes deduplication race-safe. Storing initially skipped items prevents old entries from appearing later. Validators reduce repeated downloads, while the notice ID supports one notice that can later be updated.
- **Alternatives considered**: Keep only the newest timestamp as a cursor; rejected because feeds can reorder entries, reuse timestamps, or omit dates. Deduplicate only in worker memory; rejected because workers restart and can overlap.

### Outbound private and public links

- **Decision**: Persist one link record per copied view, with a canonical view descriptor and a random high-entropy private token stored only as a digest. A private token is a bearer credential until link reset or account deactivation. A reset deletes that user's private link records. Public channel/topic links have no private token and are served only after the existing web-public narrow guard succeeds. Use stable channel IDs and canonicalized search operands; update topic descriptors in the existing topic rename/move actions. Return current message state on each request and cache for at most one minute.
- **Rationale**: The ordinary API key is too powerful and doesn't represent one selected view. A digest supports validation without retaining bearer secrets. The link table allows multiple copied links to remain independently usable until reset and keeps a durable mapping when names change. Reusing Zulip's narrow and message-rendering pipeline avoids a second interpretation of access rules and content rendering. Short caching stays below the five-minute edit/delete freshness budget.
- **Alternatives considered**: Put arbitrary narrow syntax in the URL; rejected because it is mutable, ambiguous after renames, and risks exposing private search terms. Use the account API key; rejected because it grants much broader API access and has different revocation semantics. Re-check current channel subscriptions as the only authorization source; rejected because the spec explicitly preserves links through subscription changes.

### Organization policy, audit, and OPML

- **Decision**: Store the allowed group on the organization using the existing realm permission-group setting pattern, with members as the default. Enforce policy at preview, creation, and all mutations. Add feed-specific audit event types and write audit rows from actions, excluding credentials and sensitive URLs. Implement OPML import/export in the GA rollout only; parse with hardened XML utilities, match channel names, and require a fallback channel for unmatched imports.
- **Rationale**: `Realm` settings and `do_change_realm_permission_group_setting` provide the established place for organization policy and update events. `RealmAuditLog` is the established audit mechanism. Zulip already depends on `defusedxml`; OPML is XML from an untrusted source, so use a hardened parser and validate the entire import before applying it.
- **Alternatives considered**: Use a client-only permission check; rejected because endpoints must reject direct requests too. Include authentication values in OPML to ease migration; rejected by FR-005/FR-025 and the spec's secret-redaction assumption. Deliver OPML in beta; rejected because the specification explicitly schedules it for GA.

### API and UI integration

- **Decision**: Put management/preview/link-creation operations behind typed Django endpoints used by the Zulip web app and document the reader-facing Atom/JSON formats as external contracts. Follow Zulip's API design approval and double-entry documentation process before shipping endpoint changes. Add controls to the existing channel, organization-settings, personal-settings, and view-menu surfaces.
- **Rationale**: Zulip's API compatibility rules apply to endpoints and response shapes; the feature needs consistent server-side validation and authorization. Existing channel/topic menu actions and clipboard helpers provide natural integration points.
- **Alternatives considered**: Implement access control only in JavaScript or add a separate feed-management service; rejected because they duplicate permissions and depart from the repository's architecture.

## Repository Patterns Reviewed

- `docs/subsystems/directory-structure.md`: models, actions, views, workers, templates, and tests placement.
- `zerver/lib/outgoing_http.py` and `zerver/lib/url_preview/preview.py`: outbound requests and proxy policy.
- `zerver/management/commands/` and `puppet/zulip/manifests/app_frontend_once.pp`: cron command conventions.
- `zerver/worker/` and `zerver/worker/base.py`: queued background work.
- `zerver/actions/message_send.py`: normal message delivery.
- `zerver/views/message_fetch.py`, `zerver/lib/narrow.py`, `zerver/lib/message.py`, and `zerver/lib/url_encoding.py`: view filtering, rendered message dictionaries, and permalinks.
- `zerver/models/realms.py`, `zerver/actions/realm_settings.py`, and `zerver/models/realm_audit_logs.py`: organization settings and audit patterns.
- `web/src/stream_popover.ts`, `web/src/topic_popover.ts`, and `web/src/clipboard_handler.ts`: channel/topic menu actions and link copying.

## Open Risks to Validate During Implementation

- The company-network flow depends on operator-managed Smokescreen ACLs; product copy must make this dependency clear and redirect targets must remain constrained.
- The dedicated credential-key setting needs Cloud secret provisioning, self-hosted documentation, and a tested key-rotation procedure before authenticated feeds are enabled.
- Durable private links intentionally survive subscription changes. Their retained access is a bearer-link capability and must be described clearly, protected from referrer/log leakage, and revoked on reset/deactivation.
- The spec's exact semantics for dynamic group membership changes are not separately defined. Implementations must ensure feed readers never disclose deleted messages and must not broaden a link beyond its canonical view descriptor.
- Expected maximum feeds per organization is not specified. Poll throughput, queue depth, and cache hit rates need monitoring and load validation against the stated service goals.
