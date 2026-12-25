# Research: API Tokens & Connected Apps

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

This document resolves every open technical question raised by the spec and the plan. Each
decision records the existing code it depends on, so a reviewer can check the claim against the
repository. Paths are repository-relative and symbol names are used instead of line numbers.

No `NEEDS CLARIFICATION` markers were in the Technical Context. The planning run was
non-interactive, so the choices below were made by the planner and are marked for review where
the spec requires security review.

## Codebase facts that constrain the design

- **Authentication funnel**: every `/api` request with HTTP Basic credentials passes through
  `authenticated_rest_api_view` → `validate_api_key` → `access_user_by_api_key` in
  `zerver/decorator.py`. `access_user_by_api_key` checks `has_api_key_format` (32 alphanumeric
  characters, `zerver/lib/utils.py`) and then `get_user_profile_by_api_key`
  (`zerver/models/users.py`). Token secrets are 43 characters with the `zt_` prefix, so the format
  check must accept them as a separate case.
- **Dispatch**: `rest_dispatch` in `zerver/lib/rest.py` chooses the wrapper based on the path
  (`/api` versus `/json`) and on the `Authorization` header. Routes are registered with
  `rest_path(route, METHOD=handler_or_(handler, flags))` in `zproject/urls.py`. The second element
  of the tuple is a set of view flags, so the existing mechanism can carry scope declarations.
  There are about 135 `rest_path` routes.
- **Key caching**: `maybe_get_user_profile_by_api_key` is cached under `user_profile_by_api_key_cache_key`
  (`zerver/lib/cache.py`) for 7 days. `do_regenerate_api_key` (`zerver/actions/user_settings.py`)
  deletes the old key from that cache explicitly. Revocation of tokens cannot rely on a 7-day TTL.
- **Password change**: `do_change_password` (`zerver/actions/user_settings.py`) is the single place
  to hook revocation of tokens (FR-046).
- **Access helpers**: `access_message` and `access_message_and_usermessage` (`zerver/lib/message.py`),
  and `access_stream_by_id` (`zerver/lib/streams.py`), are the shared checks for channel and message
  access. Message history is served by `get_messages_backend` (`zerver/views/message_fetch.py`) and
  narrows are built in `zerver/lib/narrow*.py`.
- **Events**: `ClientDescriptor` (`zerver/tornado/event_queue.py`) filters events by `event_types`
  and by a compiled `narrow_predicate`. A channel filter fits there.
- **Realm group settings**: `can_create_bots_group` and similar fields are `GroupPermissionSetting`
  entries in `zerver/models/realms.py`, with `allow_nobody_group`, `allow_everyone_group` and
  `default_group_name`. The new permission settings follow that pattern.
- **Audit log**: `AuditLogEventType` in `zerver/models/realm_audit_logs.py` (for example
  `USER_API_KEY_CHANGED`) is the existing audit trail. FR-055 says token lifecycle events must not
  be written there.
- **Outbound HTTP**: `OutgoingSession` in `zerver/lib/outgoing_http.py` enforces timeouts and adds
  retries. Its docstring says it forces requests through the Smokescreen proxy, which restricts
  outbound destinations. Outgoing webhooks are delivered by `zerver/worker/outgoing_webhooks.py`.
- **Server switches**: feature switches live in `zproject/default_settings.py`
  (for example `EMBEDDED_BOTS_ENABLED`, `TWO_FACTOR_AUTHENTICATION_ENABLED`).
- **Web settings**: settings tabs are TypeScript modules in `web/src/` (for example
  `settings_bots.ts`, `settings_account.ts`) with Handlebars templates in `web/templates/settings/`.
  The existing `api_key_modal.hbs` and `bot_api_key_details.hbs` show the current key UI.
- **Documentation**: `api_docs/api-keys.md` documents API keys and `zuliprc` files. The OpenAPI
  source is `zerver/openapi/zulip.yaml`, and `.claude/rules/api-changelog.md` governs its changelog.

## R1. Token secret storage

- **Decision**: Store `SHA-256(secret)` in the token row, along with the last four characters in
  plain text for display. Do not store the full secret.
- **Rationale**: Token secrets are 40 random characters from a 62-symbol alphabet, about 238 bits
  of entropy. A fast hash is safe against guessing, and no salt or key is needed. Lookup by hash
  is a single indexed query, with no need to scan. FR-005 requires that only the last four
  characters be visible after creation.
- **Alternatives considered**:
  - Store plaintext, as `UserProfile.api_key` does today. Rejected: a database read would expose
    every usable secret.
  - Use a slow password hash (PBKDF2, Argon2). Rejected: it would add latency to every API request
    and gains nothing for high-entropy random secrets.
  - Store an HMAC with a server key. Rejected for now: it adds a key-management dependency that
    buys little over SHA-256 for random secrets.

## R2. Scope enforcement at dispatch

- **Decision**: Each REST handler declares the scope it needs through the existing view-flag set
  in `rest_path`. Rest dispatch checks the token's scopes against that declaration before the view
  runs. Handlers without a declaration refuse token requests (fail closed). A test iterates over
  every `rest_path` route and fails for undeclared handlers that are not marked session-only.
- **Rationale**: FR-004 requires refusal before any change is made, and FR-002 defines nine scopes.
  The codebase has no per-endpoint scope concept, so the declaration must be explicit. Putting it
  in the existing route-declaration mechanism keeps it next to each handler, which makes review
  easier. A completeness test prevents a future endpoint from silently allowing token access.
- **Alternatives considered**:
  - Infer scopes from HTTP method (GET means read, POST means write). Rejected: many POST endpoints
    read data, and the mapping would be wrong in a way that is hard to see.
  - Declare scopes in a central table keyed by URL. Rejected: it separates the declaration from
    the handler and drifts over time.
  - Allow token requests everywhere and rely on the owner's permissions. Rejected: it does not
    meet the scope promise (FR-004).

## R3. Revocation, expiry and token-lookup caching

- **Decision**: Cache token rows (keyed by secret hash) in the existing cache, with explicit
  invalidation on creation, rotation, revocation, expiry change, channel-list change and owner
  change. Do not use the 7-day TTL of the user-profile cache. At request time, always check
  `expires_at`, `revoked_at` and the owner's `is_active`. Owner state comes from the existing
  user-profile cache, which is already flushed on deactivation.
- **Rationale**: FR-044 requires that the next request after revocation is refused, and FR-045
  requires the same for deactivation. A stale cache entry would break both. Checking expiry at
  request time means expiry needs no scheduled job to take effect.
- **Alternatives considered**:
  - No cache, one query per request. Rejected as the default: it adds a query to every API call.
    It can be reconsidered after measurement, and the cache design keeps that option open.
  - Short TTL (for example 60 seconds). Rejected: it leaves a window after revocation, which
    conflicts with FR-044.

## R4. Storage of the rotation signing secret

- **Decision**: The per-token signing secret (FR-036, FR-037) is generated when rotation is turned
  on and stored encrypted at rest. The encryption key is derived from a server secret. Flagged for
  security review: the encryption primitive and key source must be reviewed before beta.
- **Rationale**: Each delivery must be signed with the secret, so the secret must be recoverable.
  A one-way hash cannot sign. FR-037 says it is shown once, so the admin is given it at setup and
  the server keeps it encrypted for signing.
- **Alternatives considered**:
  - Store in plaintext. Rejected: it exposes the signing key to anyone who reads the database.
  - Ask the admin to supply the signing key. Rejected: it moves key handling onto the admin and
    contradicts US5.
- **Open dependency**: confirm whether a symmetric-encryption library is already a project
  dependency. If not, adding one follows `docs/subsystems/dependencies.md` and needs review.

## R5. Hook delivery to private-network addresses

- **Decision**: Hook deliveries go through `OutgoingSession`. Delivery to private-network
  addresses is allowed only when the operator sets `API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS`, which
  defaults to off. The spec's Assumption says hooks reach private addresses; this decision keeps
  that possible but makes it an explicit operator choice. Flagged for security review.
- **Rationale**: Zulip's outbound path is built to restrict destinations (the Smokescreen proxy
  noted in `zerver/lib/outgoing_http.py`). A user-supplied URL that reaches internal services is
  a server-side request forgery risk. The spec's need for private delivery is real (PRD §7.4), so
  an operator switch is the narrowest way to meet it. The exact behavior of the proxy's private
  address policy in each deployment must be checked by the security reviewer.
- **Alternatives considered**:
  - Allow private addresses always, as the spec's Assumption literally says. Rejected as the
    default: it makes every realm admin able to reach internal hosts.
  - Block private addresses entirely. Rejected: it fails the PRD's stated use case and needs a
    product decision. The operator switch leaves that decision open.

## R6. Connection receipt email containing a secret

- **Decision**: Keep the receipt email with a ready-to-paste zuliprc, as FR-053 and PRD §11
  require. Flag it as a blocking security review before beta. The spec's own Assumption names a
  later change to a link to the owner's settings.
- **Rationale**: The spec and PRD both require it, and changing it is a product decision. The
  planner records the conflict and does not silently resolve it.
- **Alternatives considered**:
  - Send a link instead. Rejected here: it departs from FR-053 without product approval. It remains
    the recommended follow-up.

## R7. Write volume for last-used and activity

- **Decision**: Update `last_used_at` at most once per minute per token. Store endpoint activity
  as sampled records, at most one per (token, endpoint, IP address, hour), kept for 90 days
  (FR-048). Activity records are written after the request succeeds, not in the request path
  before authorization.
- **Rationale**: Writing on every request would add a database write to every API call. Sampling
  meets FR-048's "sampled list" wording. Writing after authorization means a refused request is
  not logged as use.
- **Alternatives considered**: Log every request. Rejected: unbounded growth, and it conflicts
  with the spec's "sampled" wording.

## R8. Server switch and realm settings

- **Decision**: `API_TOKENS_ENABLED` in `zproject/default_settings.py`, default True (FR-059). When
  False, token creation, connection and token authentication are refused, and existing keys keep
  working. Realm settings `can_create_api_tokens_group` (default Members),
  `can_approve_app_connections_group` (default Administrators) and `max_api_token_lifetime_days`
  (default none) follow the existing `GroupPermissionSetting` pattern in `zerver/models/realms.py`.
- **Rationale**: These match FR-056 to FR-059 and reuse the existing permission-setting machinery.
- **Note**: The rule that only owners may change `can_approve_app_connections_group` (FR-057) must
  use the existing group-setting administration check. Confirm the existing helper during
  implementation rather than adding a new one.

## Other points checked

- **Guests (FR-010)**: refused in both the create and connect paths, regardless of the members
  setting. The check is in the action layer, so both web and API callers are covered.
- **Bots (FR-009)**: a bot has at most 10 active tokens, and a human at most 50. The limit is
  checked in the action that creates a token.
- **Notification Bot messages**: sent through the existing internal private-message helpers in
  `zerver/actions/message_send.py` (`internal_send_private_message`).
- **Attribution (FR-054)**: actions performed with a token run as the owner (`request.user` is the
  owner's `UserProfile`), so the existing audit behavior applies without change.
- **Backward compatibility (FR-061)**: the only change to the existing key path is that
  `validate_api_key` also accepts `zt_` secrets. A `zt_` string never matches the existing
  32-character format, so existing keys are unaffected.

## Open items for the security review (blocking before beta)

1. R4: encryption of the rotation signing secret, key source, and rotation of that key.
2. R5: private-address delivery switch and how the outbound proxy's policy applies.
3. R6: receipt email containing a token secret (PRD §11 versus goal G4).
4. Channel-aware marking: every endpoint marked channel-aware must be reviewed for leaks of
   channel data (SC-002).
