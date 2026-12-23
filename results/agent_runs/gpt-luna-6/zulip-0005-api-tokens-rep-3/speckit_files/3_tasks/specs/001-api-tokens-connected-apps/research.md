# Research: API Tokens & Connected Apps

## Current Zulip Patterns

- REST API credentials are resolved in `zerver/decorator.py` through `validate_api_key` and `access_user_by_api_key`; the existing personal key lives on `UserProfile` and is looked up through a cache in `zerver/models/users.py`. Keep this legacy path and its regeneration behavior intact while adding token resolution.
- `RequestNotes` in `zerver/lib/request.py` carries per-request metadata. It is the natural place to carry the authenticated token and its effective authorization context across decorators and views.
- REST endpoints are registered in `zproject/urls.py`; views/actions/models are separated by responsibility. Public API documentation is maintained in `zerver/openapi/zulip.yaml`, with API changelog requirements documented in `.claude/rules/api-changelog.md`.
- Realm permission settings use `UserGroup` references and `Realm.REALM_PERMISSION_GROUP_SETTINGS`; the default role groups include Members and Administrators. Use that group-policy machinery for token creation and connection approval rather than introducing a second group system.
- `zerver/tornado/views.py` handles `/events`, so message visibility must be filtered when registering/fetching live events as well as in Django REST endpoints.
- `zerver/models/realm_audit_logs.py` provides organization audit-log patterns. `queue_event_on_commit` and the deferred-work queues support asynchronous work and retryable delivery; scheduled expiration and cleanup should use the repository's existing periodic-job convention.
- API key help is documented in `api_docs/api-keys.md`; the general API authentication format is described in `api_docs/rest.md` and `api_docs/http-headers.md`.
- User-facing material most likely to need coordinated updates is `api_docs/api-keys.md` plus the help-center articles `starlight_help/src/content/docs/manage-a-bot.mdx`, `protect-your-account.mdx`, and `integrations-overview.mdx`. Follow `docs/documentation/helpcenter.md` when making those implementation-stage changes.

## Decisions

### Credential format, storage, and lookup

**Decision**: Use a distinct versioned credential format, `zpt_<public-id>.<secret>`, where the public ID identifies a token row and the secret is 256 bits of random data. Store only a SHA-256 digest of the secret, indexed with the public ID; compare digests in constant time. Keep one digest for the current credential and, during rotation only, one previous digest with its expiry. Generate a new secret only at creation, rotation, or one-time app claim response. Do not emit secrets in logs, analytics, emails, audit rows, or later detail responses.

**Rationale**: The random secret has enough entropy for a fast cryptographic digest rather than a password hash. The public ID makes lookup indexed without scanning all token digests. Separate format detection preserves the legacy 32-character key path and provides an unambiguous resolver.

**Alternatives considered**: Store a plaintext key on a new model (rejected because a database read would expose live credentials); use a slow password hash (rejected because secrets are uniformly random and every authenticated API call would pay unnecessary cost); replace `UserProfile.api_key` (rejected because it would break established clients and full-access key behavior).

### Authentication and enforcement

**Decision**: Extend the shared API credential resolver to return the effective `UserProfile` plus optional token context on the request. Attach token ID, scopes, allowed channel IDs, and token kind through `RequestNotes`. Enforce a declared scope at endpoint entry and at lower-level operations where a request may touch multiple resources. Maintain an explicit endpoint-to-scope registry; unknown authenticated endpoints deny scoped credentials until classified. A legacy personal API key has no token context and retains current behavior.

**Rationale**: Authentication must be consistent for Basic auth, query-key webhook entry points, REST endpoints, and `/events`. A central context avoids reimplementing secret checks in every view, while checks near data access protect indirect paths and multi-object operations.

**Alternatives considered**: Add ad hoc checks only to token-management views (rejected because existing API calls would bypass scopes); make the token itself a Django session (rejected because API clients and webhook entry points use API-key authentication); infer scopes from URL strings (rejected because aliases and shared views make route naming an unsafe authorization boundary).

**Scope taxonomy**: Implement stable named scopes grouped as message read/history/search/live updates; message/reaction/file sending; message edit/move/delete; channel/subscriber/topic listing; channel and subscription management; profile and presence access; user/role/group management; organization settings/emoji/linkifier/playground management; and uploaded-file download. All existing operations, including sensitive admin-only operations, continue to apply the owner's current Zulip permissions after token-scope checks.

### Channel restrictions and current permissions

**Decision**: Treat allowed channels as an additional intersection with the token owner's live channel access. Validate channel IDs on token create/update. On every use, filter message history, search, event queues, and file downloads using the current active allowed-channel set; exclude direct-message rows and events for any channel-limited token. Check send/edit/move/delete destinations before mutation. Reuse existing querysets and access helpers rather than materializing messages and filtering in Python.

**Rationale**: Stored token channel IDs must not preserve access after the owner is unsubscribed, loses access, or the channel is removed from the token. Direct messages are a distinct recipient type and must never pass a channel allowlist.

**Alternatives considered**: Snapshot user permissions at token creation (rejected because that preserves stale grants); rely on the owner's normal permission checks alone (rejected because that does not narrow access); filter only returned JSON (rejected because it can leak through counts, search results, event queues, file URLs, and error behavior).

### Data model and lifecycle

**Decision**: Add token-specific Django models in `zerver/models/api_tokens.py` for credentials, connected apps, connection requests, and activity. Keep personal tokens and connected-app credentials in the same credential model with a kind and optional one-to-one connection relation. Store requested and granted scopes/channels as validated structured values. Store requester and approver separately from the token owner. Use transactional actions for state transitions and audit each transition.

**Rationale**: One credential verifier and one scope enforcement path reduce the risk of connected apps bypassing personal-token controls. Separate request and connection records are needed to represent pending, declined, expired, claimed, connected, and disconnected states without treating an unapproved request as a credential.

**Alternatives considered**: Make each app request a user row or bot (rejected because it changes Zulip identity and role semantics); place all lifecycle data in a JSON field on `UserProfile` (rejected because of relational ownership, indexing, retention, and concurrent-update requirements); store only a single state flag (rejected because request, approval, claim, and disconnection have different actors and transitions).

### App approval and claiming

**Decision**: An app creates a request without a user's API key and receives a public request identifier plus a separate high-entropy capability for updating the request and claiming the approved credential. Store only the capability digest. The browser approval link identifies the request but requires a signed-in eligible user; approval uses normal CSRF-protected web/API flows. Record the user who first submits the request for approval separately from the approver and token owner. Re-read the current request at approval time. Make approval and claim idempotency/state checks transactional; claim returns a newly issued credential once, and later claim attempts fail. Give approved but unclaimed credentials a 24-hour claim window.

**Rationale**: The spec does not require a registered app directory or app client secret. A per-request bearer capability is the smallest protocol that lets an app update and claim its own request without a personal Zulip credential. Logged-in approval and actor checks prevent possession of the app link alone from authorizing access.

**Alternatives considered**: Require OAuth client registration (rejected because no registration or client-identity service is specified); put a claim secret in the approval URL (rejected because URL logs and referrers can disclose bearer secrets); issue the credential directly in the browser response (rejected because the app, not the human browser, must receive it).

### Group policy and organization administration

**Decision**: Add Realm-backed group policies for who can create tokens and who can approve connected-app requests, defaulting to Members and Administrators respectively, using Zulip's existing permission-group machinery. Add an optional maximum token lifetime with the specified choices. Cap requested expiry to the stricter of the selected lifetime and organization maximum, and return the effective expiry with a clear explanation when it is shortened. A server feature switch, enabled by default, prevents creation, approval, claim, and use of scoped credentials when disabled while leaving legacy full-access keys unchanged.

**Rationale**: This matches existing organization-level permission configuration and the default roles in the requirements. Central policy evaluation makes UI visibility advisory only; every write operation still checks policy server-side.

**Alternatives considered**: Hard-code members/admins (rejected because the spec requires configurable groups); store policy on each user's profile (rejected because policy is organization-wide); disable all API-key auth when the feature is disabled (rejected because it breaks existing clients).

### Rotation, callbacks, and asynchronous work

**Decision**: Store the current and optional previous digest; on rotation atomically promote the previous digest with a `previous_valid_until` exactly 24 hours later. Do not begin another rotation while a previous secret remains in its overlap period. Scheduled work triggers rotation and expiry reminders; deferred jobs deliver callback payloads with retry state. Require HTTPS, reject credentials in callback URLs, validate DNS/IP destinations against loopback, private, link-local, and reserved ranges on each send, disallow redirects, and apply request/response time limits. Store the callback signing secret encrypted with a server-managed encryption key and display it only on setup/rotation.

**Rationale**: Persisting only digests protects database backups; the callback is an intentional secret-delivery channel, so its destination must be constrained against SSRF and transport downgrade. A single previous digest models the exact overlap and avoids ambiguous chains.

**Alternatives considered**: Keep old secrets indefinitely or revoke immediately (both violate the specified overlap); make callbacks synchronous in the request (rejected because delivery latency and transient failures must not block token operations); accept arbitrary HTTPS destinations or redirects (rejected due to SSRF and downgrade risk); store the signing secret as plaintext (rejected due to database exposure).

**Retry interpretation**: Interpret “retry five times over two hours” as an initial attempt followed by up to five retries distributed over the two-hour window. Record each result and notify the owner after the final failure.

### Activity and retention

**Decision**: Use a dedicated activity model for token/app lifecycle and sampled usage, with nullable actor/credential references as needed for deletion. Keep audit metadata separate from secret storage. Retain sampled usage for 90 days. Retain revoked credential lifecycle records for 30 days; delete/pseudonymize their user-visible lifecycle trail at that point. The 30-day cleanup applies to the revoked credential and lifecycle events, while sampled usage follows its explicit 90-day retention window and is detached from the credential after credential cleanup. Keep disconnected app records out of active views immediately and delete the connection record after disconnection as required.

**Rationale**: The specification sets both a 90-day sampled-usage period and a 30-day revoked-token/activity cleanup period. Separating operational usage samples from credential lifecycle records gives each explicit retention rule an implementable meaning and bounds personally identifying data retention.

**Alternatives considered**: Retain every event for 90 days (rejected because it would ignore the 30-day revoked-item cleanup); delete all usage on day 30 (rejected because it would ignore the explicit 90-day usage requirement); store full IP and endpoint data indefinitely (rejected because it exceeds both retention periods).

### Limits, expiry, and concurrency

**Decision**: Enforce active-token limits in a transaction that serializes creation for the owner (lock the owner row before count-and-create). Resolve user-selected calendar dates in the organization's configured timezone and persist a UTC expiry instant at the end of the selected date. Expired tokens are rejected on use without waiting for cleanup jobs; cleanup and reminders are asynchronous.

**Rationale**: Application-level counting without serialization races under concurrent requests. Immediate expiry checks preserve security even when workers are delayed. Realm-local date interpretation matches what administrators and users see.

**Alternatives considered**: Use a periodic task as the only expiry enforcement (rejected because worker delays would extend credentials); enforce limits only in the UI (rejected because concurrent and direct API calls bypass it); interpret a date in server-local time (rejected because self-hosted servers can serve multiple timezones).

### API and UI integration

**Decision**: Add REST APIs for token CRUD/rotation, request lifecycle, connected-app management, and organization policy. Present owner and administrator workflows in the existing web settings and organization settings interfaces. Document API behavior in the existing OpenAPI YAML and API changelog; update the API-key help article for scoped keys and one-time secrets.

**Rationale**: This uses existing Zulip API, settings, and documentation conventions and keeps the feature operable by both people and integrations.

**Alternatives considered**: Implement a parallel standalone service or a separate OAuth subsystem (rejected because authentication, membership, and organization policy are already owned by this server).

## Risks Requiring Implementation Attention

- Scope coverage across the large API surface is the primary security risk. Build an inventory of authenticated endpoints and require an explicit scope or an explicit “not available to scoped credentials” decision for each one before enabling scoped-token use.
- File download URLs may be served through paths that do not look like message APIs; authorization must resolve the associated message/channel before returning protected content.
- Password changes and account deactivation have existing key invalidation behavior. Add token invalidation to the same actions and verify cache invalidation and transaction ordering.
- The current API key lookup caches positive and negative results for a long time. Scoped-token revocation must not reuse that cache without reliable invalidation; the database status check remains authoritative.
- The simultaneous 30-day and 90-day retention language is interpreted above and should be validated against product/privacy policy before implementation.
- Callback encryption needs a server-managed key configured for cloud and self-hosted deployments, with a documented failure mode when it is unavailable.

