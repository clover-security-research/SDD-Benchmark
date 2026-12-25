# Phase 0 Research: API Tokens & Connected Apps

Findings come from reading the current code (`zerver/decorator.py`, `zerver/lib/rest.py`, `zerver/lib/outgoing_http.py`, `zerver/tornado/event_queue.py`, `zerver/models/realms.py`, `zerver/lib/utils.py`, `zproject/default_settings.py`, `docs/production/deployment.md`). No unknowns were left as NEEDS CLARIFICATION; each decision below was made without a human available and is open to maintainer review.

## R1. Where token authentication hooks in

- **Decision**: Add a branch to `access_user_by_api_key` (`zerver/decorator.py`): a key beginning with the token prefix (`zat_` + 40 alphanumerics) is looked up as a token; anything else follows the existing 32-character path untouched. On success the token is stored on `RequestNotes` and the owning `UserProfile` is returned, so every downstream view sees an ordinary authenticated user.
- **Rationale**: Both HTTP basic auth (`authenticated_rest_api_view`) and the `api_key=` parameter of webhook URLs (`webhook_view`) go through `validate_api_key` → `access_user_by_api_key`, so FR-005 is met in one place. Acting as the owner automatically gives FR-003 (records attribute to the user) and FR-004 (a token can never exceed its owner's current abilities). The distinct prefix avoids ambiguity with `has_api_key_format`'s 32-character rule and keeps the legacy path byte-for-byte unchanged (FR-043).
- **Alternatives**: A separate `Authorization: Bearer` scheme — rejected, FR-005 requires accepting tokens where the key is accepted. A new `AUTHENTICATION_BACKEND` — rejected, API-key auth is not an auth backend in Zulip.
- **Failure behaviour**: Expired / revoked / rotated-out / unknown tokens raise `InvalidAPIKeyError`, the same error as a wrong key (FR-006). The email check (`role`) must also match the token owner.

## R2. Secret storage and lookup

- **Decision**: Store `SHA-256(secret)` hex in an indexed unique column plus the last four characters. Cache the token row (not the plaintext) in memcached keyed by hash; delete the cache entry on every state change (edit, rotate, revoke, owner deactivation, password change). Expiry and rotation-grace deadlines are compared to `timezone_now()` on every request.
- **Rationale**: Secrets are 40 random alphanumerics (~238 bits), so an unsalted fast hash is appropriate and is what makes an indexed lookup possible; slow password hashes would add latency to every request (FR-041). Not baking time into cache TTLs makes expiry exact.
- **Alternatives**: bcrypt/PBKDF2 — rejected (latency, cannot index). Plaintext — rejected by FR-005.

## R3. Scope enforcement must fail closed

- **Decision**: Declare the access type per route in `zerver/urls.py` using the existing per-method kwargs mechanism of `rest_path` (e.g. `{"GET": ("get_messages_backend", {"api_token_scope": "read_messages", "api_token_channel_safe": True})}`). `rest_dispatch` pops these kwargs; for a token-authenticated request it refuses (403-style `JsonableError`, error code `API_TOKEN_SCOPE`) if the route has no declared scope (FR-008), the scope is not in the token, or the token is channel-limited and the route is not marked channel-safe. A unit test iterates every URL pattern and fails if a route lacks a declaration or an explicit `api_token_scope=None` ("not available to tokens").
- **Rationale**: Declaration next to the route is greppable and reviewable; the completeness test makes adding a new endpoint without a scope decision a test failure, which satisfies "move quickly without breaking things". Marking routes channel-safe by opt-in is the same fail-closed logic for FR-012 and the edge case about events, unread counts, read receipts and uploads.
- **Scope map** (FR-007): `read_messages`, `send_messages` (messages send, reactions, uploads, incoming webhooks), `manage_messages` (edit/delete/flags/typing-adjacent writes), `read_channels`, `manage_channels`, `read_users`, `manage_users`, `manage_organization`, `read_uploads`. Initial channel-safe routes: message fetch, single message, history, narrow match, search, send, events register/get-events, upload read/write for channel-owned files.
- **Alternatives**: A central path-regex table — rejected, drifts from `urls.py`. Per-view decorators — rejected, 200+ views and easy to forget.
- **Management endpoints** (create, edit, rotate, revoke, approve, regenerate key; FR-009): live under `/json/` with `authenticated_json_view` (session only). Token-authenticated requests cannot reach them because `/api/v1` routes for them are not declared; the API-key regeneration endpoints get `api_token_scope=None`. The only token-readable management route is the self-description endpoint.

## R4. Channel limits across every read path

- **Decision**: One helper module (`zerver/lib/api_token_channels.py`) gives: (a) `validate_narrow_for_token` — a channel-limited token's narrow is rewritten/validated so it is intersected with the allowed channel IDs and may not contain DM, `is:dm`, `channels:` operators outside the list, etc.; (b) a base-query filter used by fetch/search/history; (c) a `check_message_in_allowed_channels` for single-message lookup and read receipts; (d) a recipient check on send. Allowed channel IDs are re-read from the token row (cache) each request, so removal applies on the next request (FR-013, spec Story 2.6). Channels the owner can no longer access are dropped from the effective set automatically because access checks still run as the owner.
- **Rationale**: Centralization keeps access-control logic non-duplicated, which `AGENTS.md` explicitly asks for.
- **Test strategy**: A parametrized "leak test" that, for a DM and an unlisted channel, tries every message-reading route with a channel-limited token and asserts nothing is returned (SC-003).

## R5. Server-enforced live events

- **Decision**: When `/register` (or the legacy event-queue allocation) is called with a channel-limited token, pass `allowed_channel_ids` to the Tornado `ClientDescriptor`; `accepts_event`/`process_notice` drops any message or channel-related event not in the set, DMs always, and filters presence/typing/read-state events that could reveal other channels or DMs. The client's own narrow is ANDed with this and cannot widen it. Event types that cannot be filtered safely are removed from the registration (`event_types` intersection) and `/register` response fields that leak other channels (unread counts, `subscriptions`, `never_subscribed`, `recent_private_conversations`) are filtered.
- **Rationale**: FR-014 requires enforcement independent of the client. `ClientDescriptor` already holds a `narrow` and `narrow_predicate`; a separate immutable restriction keeps the logic obviously safe.
- **Alternatives**: Forcing a narrow on the queue — rejected, narrow semantics don't cover non-message events.
- **Self-description** (FR-015): `GET /api/v1/api_tokens/current` returns name, scopes, channel IDs/names, expiry; the Python bindings then default the event narrow (client-library release is out of scope).

## R6. Rotation destination SSRF protection (spec Assumption: "planning should confirm the allowlist mechanism")

- **Decision**: Reuse the existing mechanism. All deliveries use `OutgoingSession(role="api_token_rotation", timeout=10)`, which forces traffic through **Smokescreen** in production. Smokescreen already denies non-public addresses by default and operators allow internal destinations through its ACL (`docs/production/deployment.md#customizing-the-outgoing-http-proxy`). No new allowlist setting is invented; the settings UI and docs point operators at the Smokescreen ACL. Redirects are followed manually up to 3 hops, each hop re-validated for `https` and sent through the same proxy, so redirect-based bypass is impossible. Responses are read with a size cap (stored/shown truncated to 1 KiB). If production has the proxy disabled (`http_proxy` host empty), destination delivery is refused with a clear error unless the operator sets an explicit setting `API_TOKEN_ROTATION_ALLOW_UNPROXIED_DELIVERY = True` (default False). At save time, destinations must be `https://`, have a hostname, no userinfo, and a literal-IP host is rejected if private/loopback/link-local (fast feedback; Smokescreen remains the authority). Development uses no proxy, so tests mock the HTTP layer.
- **Rationale**: Honors the spec's decision (public by default, internal only if the operator allows) with zero new infrastructure, consistent with `camo.py`, outgoing webhooks and the other outbound features.
- **Alternatives**: In-process IP resolution check — rejected, vulnerable to DNS rebinding. Open egress — rejected as an SSRF primitive for any member who can edit a token.

## R7. Delivering the token to an app after approval ("shown exactly once")

- **Decision**: At approval time the new secret is generated and its hash stored on the `APIToken`; the plaintext is stored encrypted (Fernet key derived from `SECRET_KEY` with a feature-specific context) in `APITokenConnectionRequest.encrypted_secret`. The first successful poll with the correct polling secret decrypts it, atomically clears the column (`UPDATE ... WHERE status='approved'` returning rows affected = 1 wins) and flips status to `claimed`. A cleanup step clears the column for unclaimed approved requests after 24 hours from approval and marks them expired.
- **Rationale**: The server must hold the plaintext between the human clicking Connect and the app polling; the polling secret is stored non-reversibly (FR-017), so it cannot be the encryption key. Bounding exposure to ≤ 24 h and clearing on claim is the smallest viable window. Atomic conditional update gives exactly-once under concurrent polls (edge case).
- **Alternatives**: App supplies a public key at request time and the server encrypts to it — stronger but breaks simple clients; recorded as a possible future hardening. Hold plaintext unencrypted — rejected.

## R8. Approver-as-token-user (spec Assumption: security-sensitive)

- **Decision**: Keep the PRD semantics with these enforced mitigations: (1) approval is by a user in `can_approve_api_token_connections_group` and the approve call carries the request `version` it reviewed (optimistic concurrency; mismatch ⇒ 409 and re-review; FR-019); (2) token scopes/channels are exactly the request's items and are validated against the approver's abilities at approval (channels the approver cannot access are rejected); (3) `requester` and `approver` are stored and displayed; both requester and owner may rename/rotate/disconnect; (4) activity log records approval; (5) a token whose owner is deactivated stops immediately (edge case); (6) `manage_organization` / `manage_users` scopes on a connection need the approver to hold those roles, as the owner-intersection rule already enforces at request time.
- **Rationale**: The ability intersection (R1) means the approver delegates, never exceeds, their own powers; the main residual risk is social (approver approving something broad), which the plain-words UI and the "needs approval" markers address.

## R9. Extending an existing connection

- **Decision**: A new request may carry `existing_token_id` (public id of a connection). The request is unauthenticated, so it grants nothing by itself; at approval the approver must be the token's owner, its requester, or an administrator, and the connect screen shows "extends <app>" with the current and added access. On approval the token's scopes/channels are merged in place and the secret is unchanged (FR-024).
- **Alternatives**: Authenticate the submission with the existing token — rejected because FR-009 forbids scoped tokens from touching management endpoints.

## R10. Rate limiting and flood protection

- **Decision**: Add `api_token_request_by_ip` (submission) and `api_token_poll_by_ip_and_request` (polling) rules to `RATE_LIMITING_RULES` in `zproject/default_settings.py` using the existing `RateLimitedIPAddr` machinery. Notifications are only sent when an authenticated user chooses "Ask an administrator", never on anonymous submission, so anonymous floods cannot notify approvers; repeated asks for the same pending request by the same user are collapsed into one notification. Pending requests per realm are capped (e.g. 500) and unauthenticated errors never reveal whether a request id exists in another realm (same error for wrong secret, wrong realm, unknown id).

## R11. Background work: rotation, retries, reminders, cleanup

- **Decision**: A single idempotent management command `process_api_tokens`, run every minute from cron (Puppet, with `zulip::cron`), is driven by DB columns (`next_rotation_at`, `delivery_next_attempt_at`, `delivery_attempts`, reminder-sent timestamps) rather than an in-memory queue. Retry schedule: attempt 1 immediately, then +5 min, +15 min, +30 min, +60 min (5 attempts over ≈ 1 h 50 min, "about 2 hours", FR-029). After the last failure a DM goes to the token's user. The same command sends 7-day/1-day reminders, expires pending requests, and deletes revoked tokens after 30 days / disconnected connections immediately plus activity older than 90 days. Test deliveries run synchronously in the request using the same delivery function.
- **Rationale**: DB-driven schedules survive restarts and need no new queue worker; mirrors how other periodic jobs are done in Zulip. Manual rotation during grace: the older secret's grace is cleared so only newest + immediate predecessor are valid (edge case) — implemented by storing a single `previous_secret_hash` + `previous_secret_valid_until`.
- **Alternatives**: RabbitMQ delayed queue — rejected, no delayed-message primitive; more moving parts.

## R12. Activity history and sampling

- **Decision**: Lifecycle events are inserted directly. Usage events use a memcached `add` guard keyed by `(token_id, operation, hour_bucket)` with a one-hour TTL; only the winner inserts a row (address from the existing remote-IP helper, operation = route name). Last-used uses the same pattern with a 60 s key (FR-042). Activity rows cascade-delete with the token (FR-039) and a cleanup deletes rows older than 90 days.
- **Audit log**: Because tokens act as their user, `RealmAuditLog` rows are already attributed to the user (FR-038); the token activity table is intentionally separate.

## R13. Settings model

- **Decision**: `can_create_api_tokens_group` (default: members system group) and `can_approve_api_token_connections_group` (default: administrators) as `GroupPermissionSetting`s in `zerver/models/realms.py`, following `can_create_bots_group`; `api_token_max_lifetime_days` as a nullable positive integer restricted to {30, 90, 180, 365}. Guests are excluded in code regardless of the group (FR-011). Server-level `API_TOKENS_ENABLED` (default True in dev; operator can disable) hides the UI and refuses creation. These are wired through the standard realm-property machinery (event schema, `/register`, `PATCH /realm`, OpenAPI, settings_org).

## R14. Notifications and email

- **Decision**: DMs from the notification bot via `internal_send_private_message`; new email templates for the connection receipt (without the secret) and expiry reminders via `send_email`, following existing templates under `zerver/templates/zerver/emails/`. Weekly digests untouched.

## R15. API versioning and docs

- **Decision**: Public endpoints (`POST/GET/PATCH` connection requests, token self-description) get OpenAPI entries and an `api_docs/unmerged.d/ZF-*.md` entry created with `tools/create-api-changelog`; new realm properties are added to `/register` and `PATCH /realm` docs. `API_FEATURE_LEVEL` is never edited by hand. Version in **Changes** notes follows the next major release read from `api_docs/changelog.md` at implementation time (the spec mentions 12.0; the tree is at `14.0-dev`, so the implementer must use the current value, not the spec's).

## R16. Things deliberately not changed

`UserProfile.api_key`, `/users/me/api_key/regenerate`, bot key regeneration, mobile and terminal login, and incoming-webhook URL semantics for legacy keys (FR-043).
