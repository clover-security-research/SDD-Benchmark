# Phase 0 Research: API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each entry records a decision taken without stakeholder input (nobody was
available to answer questions), the reasoning, and the alternatives that
were rejected. References point at existing Zulip code by symbol name.

---

## R1. How a token is told apart from the Full access key

- **Decision**: Tokens use the prefix `zt_` + 40 base62 characters (43
  characters total). `access_user_by_api_key` (in `zerver/decorator.py`)
  branches on the prefix: values matching `has_api_key_format` (exactly 32
  alphanumerics) keep the existing `get_user_profile_by_api_key` path
  unchanged; values starting with `zt_` go to a new
  `access_user_by_api_token` in `zerver/lib/api_tokens.py`. Anything else
  still raises `InvalidAPIKeyFormatError`.
- **Rationale**: The legacy path is byte-for-byte untouched (FR-053,
  SC-005). The `_` character can never appear in a legacy key, so the
  formats cannot collide. Because the branch is inside
  `access_user_by_api_key`, every place that accepts an API key today —
  HTTP Basic (`authenticated_rest_api_view`), `api_key` query parameter on
  uploads (`authenticated_uploads_api_view`) and incoming webhooks
  (`webhook_view`) — accepts tokens without new code paths (FR-007).
- **Alternatives considered**: A separate `Authorization: Bearer` scheme —
  rejected because the spec requires tokens to work wherever API keys work,
  including the webhook `api_key` URL parameter and existing client
  libraries that only know Basic auth. A separate HTTP header — rejected for
  the same reason.

## R2. Secret storage and lookup

- **Decision**: Store `sha256(secret)` as a hex string in an indexed unique
  column (`secret_hash`), plus `secret_last_four`. During a rotation overlap
  a second column `previous_secret_hash` (also unique, nullable) and
  `previous_secret_valid_until` hold the old secret. Lookup is
  `ApiToken.objects.filter(Q(secret_hash=h) | Q(previous_secret_hash=h))`,
  cached in the remote cache under a key derived from the hash (never the
  secret), via `cache_with_key` like `maybe_get_user_profile_by_api_key`.
  Expiry, revocation and `previous_secret_valid_until` are checked against
  the current time on every request, *after* the cache read, so the cache
  never extends a token's life. Every write that changes validity
  (revoke, rotate, edit scopes/channels, deactivate) flushes both hash keys
  in `transaction.on_commit`.
- **Rationale**: Secrets have ~238 bits of entropy, so a fast unsalted hash
  is sufficient (no brute force is possible) and keeps lookup a single
  indexed equality match, which keeps SC-008 (≤5% latency overhead).
  Storing only the hash satisfies FR-005. Constant-time comparison is not
  needed because the lookup is by hash equality in the database.
- **Alternatives considered**: bcrypt/argon2 — rejected: needs a per-token
  salt and therefore a scan or a separate lookup id embedded in the token;
  CPU cost per request would violate SC-008 for no security gain at this
  entropy. A separate `ApiTokenSecret` table — rejected: two columns
  express "at most two valid secrets" (Edge Case) structurally.

## R3. Where the token travels during a request

- **Decision**: Authentication stores the matched token on
  `RequestNotes.api_token` (new field, `ApiToken | None`, `None` for Full
  access key and session auth). A small immutable dataclass
  `ApiTokenAccess` (scopes, `allowed_channel_ids: frozenset[int] | None`)
  is derived from it and passed explicitly into the access helpers that
  need it.
- **Rationale**: `RequestNotes` is the existing per-request carrier for
  auth context (`client`, `realm`, `remote_server`). Passing an explicit
  `ApiTokenAccess` argument into library helpers keeps the enforcement
  visible and greppable rather than relying on hidden global state.
- **Alternatives considered**: Annotating the `UserProfile` instance with a
  restriction attribute — rejected: user objects are cached and shared;
  a missed copy would silently drop the restriction. `contextvars` —
  rejected: not an existing Zulip pattern and invisible at call sites.

## R4. Declaring scopes per endpoint (deny by default)

- **Decision**: A decorator `@api_token_scope(TokenScope.X)` in
  `zerver/lib/api_tokens.py` sets an attribute on the view function
  (preserved by `functools.wraps`, so it survives `typed_endpoint` etc.).
  A companion `@api_token_channel_limit_enforced` marks views whose code
  applies the channel limit. `rest_dispatch` (in `zerver/lib/rest.py`),
  after authentication, if `RequestNotes.api_token` is set:
  1. refuses with `MISSING_SCOPE` (HTTP 403) if the view declares no scope
     or the token lacks it (FR-009);
  2. refuses if the token is channel-limited and the view is not marked as
     enforcing the channel limit;
  3. refuses token-management views and other "never with a token" views,
     which are simply left undeclared (FR-010).
  `GET /tokens/me` is declared with the special `TokenScope.ANY`.
  `/json/*` session routes never see a token, so web-session-only endpoints
  are refused by construction (they are not reachable by Basic auth).
  A backend test walks every `rest_path` in `zproject/urls.py` and every
  method handler and asserts that it is either declared or listed in an
  explicit `API_TOKEN_FORBIDDEN_VIEWS` set, so new endpoints must make a
  conscious choice. The required scope is also documented per endpoint in
  `zerver/openapi/zulip.yaml` via an `x-required-token-scope` extension,
  and `test_openapi` checks that the two agree.
- **Rationale**: The view is where permission logic lives today
  (`require_realm_admin`, `require_non_guest_user` are view decorators), so
  reviewers see scope next to the code it guards. Two independent
  deny-by-default checks (scope, channel-limit awareness) mean a
  forgotten annotation fails closed (SC-003).
- **Alternatives considered**: A `token_scopes=` keyword on every
  `rest_path` in `zproject/urls.py` — workable, but `rest_dispatch` passes
  unknown kwargs through to views and the 135 route lines would all need
  reformatting; scope would sit far from the permission code. A central
  table keyed by view function in one module — rejected due to circular
  imports with `zerver/views/*` and drift risk. String view flags
  (`{"token_scope:messages:read"}`) — rejected: untyped.

## R5. Scope catalog semantics (PRD §6 not available in-repo)

- **Decision**: The meanings are fixed in
  [contracts/scope-catalog.md](./contracts/scope-catalog.md). Summary:
  `messages:read` (fetch/search/history/receipts/own flags such as
  read/starred, message events), `messages:send` (send, edit own content,
  react, typing, upload files, drafts/scheduled messages),
  `messages:manage` (move/resolve topics, delete messages, edit others'
  messages where permitted), `channels:read`, `channels:manage`,
  `users:read` (users, groups, presence including own heartbeat),
  `users:manage`, `organization:manage`, `uploads:read`.
  Endpoints kept unavailable to tokens in the beta (FR-014): own account
  settings writes, password/email/API key operations, bot management,
  token management (except `GET /tokens/me`), data exports, realm
  deactivation, push device registration, remote-server/billing endpoints,
  `fetch_api_key`/`dev_*` endpoints.
- **Rationale**: Matches the spec's acceptance scenarios (e.g. flags and
  reactions listed under "message-related actions"), keeps the read-only
  token genuinely read-only with respect to other people's experience, and
  keeps dangerous account-takeover-adjacent operations out of reach.
- **Alternatives considered**: Putting reactions under `messages:read` —
  rejected: visible to others, so it is a write. Allowing exports under
  `organization:manage` — rejected for the beta: bulk exfiltration risk.

## R6. Channel-limit enforcement for message reads

- **Decision**: An `ApiTokenAccess` with `allowed_channel_ids` is honoured
  at these chokepoints (all in existing modules):
  - `fetch_messages` / `add_narrow_conditions` in `zerver/lib/narrow.py`:
    a server-added condition `recipient_id IN (<recipients of allowed
    channels>)` AND not a DM, applied regardless of client narrow (covers
    message lists, search and narrow matching, `GET /messages/matches_narrow`).
  - `access_message`, `access_message_and_usermessage`,
    `bulk_access_messages` and `has_message_access` in
    `zerver/lib/message.py`: an optional `api_token_access` argument; a
    message outside the list raises the same "Invalid message(s)" error as
    a nonexistent message (US2-AS2). Covers single fetch, edit history,
    read receipts, reactions, flags, edits, moves, deletes.
  - `validate_attachment_request` in `zerver/lib/attachments.py`: for
    channel-limited tokens, access is granted only via a message in an
    allowed channel the user can access (never via "owner of the
    upload" or DMs) (US2-AS5).
  - Sending: `send_message_backend` and `check_send_webhook_message`
    refuse DMs and channels outside the list before calling
    `check_send_message` (US2-AS4, Edge Case on webhooks).
  The intersection with the user's current access (FR-004, US2-AS8)
  comes for free: the existing checks still run.
  An empty list matches nothing (FR-019); `None` means not channel-limited.
- **Rationale**: These are the functions every message-content path
  already funnels through; adding a parameter at the chokepoint plus the
  dispatcher's "channel-limit aware view" deny-by-default (R4) closes paths
  we did not enumerate.
- **Alternatives considered**: Rewriting the client narrow to add a
  `channel` term — rejected: narrow is OR-incapable for multiple
  channels, and other paths (single message fetch) would be missed.

## R7. Real-time events for tokens

- **Decision**:
  - `POST /register` and `GET /events` require `TokenScope.ANY` (any token)
    but the set of event types a queue receives (and the initial state
    `fetch_initial_state_data` returns) is restricted to the types allowed
    by the token's scopes via an `EVENT_TYPE_REQUIRED_SCOPE` map in
    `zerver/lib/api_tokens.py`. Unmapped types are dropped (deny by
    default); a test asserts every event type in the events schema
    (`zerver/lib/event_types.py`) has an entry.
  - `ClientDescriptor` (in `zerver/tornado/event_queue.py`) gains
    `api_token_id: int | None` and
    `api_token_allowed_channel_ids: list[int] | None`, serialized in
    `to_dict`/`from_dict` (with the `load_event_queues` compatibility shim
    the code comment requires). `accepts_event` drops for channel-limited
    queues: message events whose message is not a stream message in the
    list; `update_message`, `delete_message`, `typing`, `submessage`,
    `reaction`, `update_message_flags` events unless they carry a
    `stream_id` in the list (events without a stream id are dropped); and
    any event type not in a small allowlist of non-content types.
  - Initial state for channel-limited queues: `unread_msgs`,
    `recent_private_conversations`, `subscriptions`, `drafts`,
    `scheduled_messages` and similar are filtered to the allowed channels
    or emptied for DMs.
  - Channel-list changes and revocations send an internal Tornado notice
    (`{"type": "api_token_update", ...}` processed by `process_notification`)
    that replaces the stored list on matching descriptors, or deletes the
    queues for a revoked token. Every `GET /events` also re-authenticates,
    so a revoked token is refused at the next poll regardless.
- **Rationale**: Server-side enforcement is required because old clients
  never add a narrow (US2-AS3, assumption "Channel limits are enforced by
  the server for event queues"). Tornado cannot query the database per
  event, so the list is stored on the descriptor and pushed on change
  (FR-018, US2-AS6).
- **Alternatives considered**: Forcing a narrow at register time — rejected:
  existing narrow predicate supports a single channel and does not filter
  non-message events. Re-reading the token in Tornado per event — rejected:
  database access in the event loop.

## R8. Connection request flow and connect screen

- **Decision**:
  - Unauthenticated `POST /api/v1/api_token_requests` (realm from subdomain)
    returns `request_id` (32 random URL-safe chars, the public id),
    `poll_secret` (`zp_` + 40 base62, stored hashed) and `connect_url`
    (`/connect-app/<request_id>`).
  - `/connect-app/<request_id>` is a server-rendered Django page
    (`templates/zerver/connect_app.html`) behind `zulip_login_required`, so
    "logs in if needed" reuses the standard login redirect. The first
    signed-in user to open it is stored as `requester`; others see "being
    reviewed by someone else". The form posts the `version` it displayed to
    `/json/api_token_requests/<id>/connect`, `/ask_admin` or `/decline`
    with CSRF protection.
  - Claims: `POST /api/v1/api_token_requests/<id>/claim` with the poll
    secret. Status is read under `select_for_update()`; on the first claim
    of an `approved` request the token's secret is **generated at claim
    time**, its hash stored, the request set to `claimed`, all in one
    transaction; the secret is returned once (FR-029, "Concurrent claims").
  - Approval creates the `ApiToken` in an `unclaimed` state (no secret, not
    usable); a periodic job revokes it if unclaimed after 1 hour.
  - Rate limits: two new `RateLimitedObject` domains,
    `api_token_requests_by_ip` and `api_token_requests_by_realm`, plus a cap
    of 100 open (`pending`/`needs_approval`) requests per realm checked at
    creation.
  - App names are stored as given (after length/emptiness validation and
    stripping control characters) and always rendered escaped: Jinja2/
    Handlebars autoescape on screens, and for Notification Bot DMs inside
    an inline code span built with the existing markdown-escaping used for
    user-supplied names, so no formatting or links render (FR-051).
- **Rationale**: Generating the secret at claim time means no plaintext
  secret is ever stored, even briefly (FR-005/FR-006), and makes "exactly
  one claim receives it" a row-lock property. A server-rendered page avoids
  making the single-page app handle an unauthenticated landing flow.
- **Alternatives considered**: Generating at approval and holding the
  plaintext until claimed — rejected: plaintext at rest. Making the connect
  screen a web-app hash route (`#connect/...`) — rejected: requires
  loading the full app and a new deep-link-through-login flow.

## R9. Rotation and hook delivery

- **Decision**:
  - Automatic rotation **requires** a rotation hook URL: without one the
    new secret would reach nobody and the integration would break after
    24 hours. The UI only enables the interval control once a hook is
    entered; the API refuses `rotation_interval_days` without
    `rotation_hook_url`.
  - Rotation for a hook is **commit-on-delivery**: the job generates a new
    secret, POSTs it, and only on a 2xx response commits the rotation
    (current hash → previous hash with `previous_secret_valid_until =
    now + 24h`, new hash → current). On failure nothing changes (the old
    secret stays valid) and the attempt is retried with a fresh secret at
    +5, +15, +30, +30, +40 minutes (5 retries, ~2 hours, FR-035); after the
    last failure the token's user gets a Notification Bot DM and a
    `hook_failed` event is recorded. This means the plaintext secret is
    never persisted for retries.
  - Deliveries use `OutgoingSession(role="api_token_rotation_hook",
    timeout=10)` from `zerver/lib/outgoing_http.py` (Smokescreen-proxied in
    production) with `allow_redirects=False`; any 3xx is a failure
    reported with its status (US6-AS6). Smokescreen's "destination denied"
    response is mapped to a "destination not allowed" result naming the
    `[http_proxy] allow_addresses` / `allow_ranges` settings in
    `/etc/zulip/zulip.conf` (US6-AS4). Only the status code and success
    flag are returned to the user (FR-037).
  - Signature header `X-Zulip-Signature: sha256=<hex HMAC-SHA256 of the
    raw body>` with the token's signing secret. The signing secret must be
    stored retrievably (it is the HMAC key); it is a separate 32-byte
    random value shown once and never returned again.
  - A second rotation during an overlap overwrites `previous_secret_hash`
    (oldest secret dies), keeping at most two secrets (Edge Case).
  - Manual `POST /tokens/<id>/rotate` returns the new secret directly
    (and also delivers to the hook if one is set, best effort, without
    gating the rotation on it); `revoke_previous_immediately=true` skips
    the overlap (US6-AS7).
  - Rotation never extends `expires_at` (Edge Case).
- **Rationale**: Commit-on-delivery preserves the user-visible contract
  (new secret delivered, old valid 24 h after the switch) while honouring
  "secrets stored only as a hash". Smokescreen is Zulip's existing SSRF
  defence (`docs/production/deployment.md`, "Customizing the outgoing HTTP
  proxy") and already supports operator allowlists.
- **Alternatives considered**: Storing the pending secret for retries —
  rejected (plaintext at rest). Building a separate IP-filtering HTTP
  client — rejected: duplicates Smokescreen and would be bypassable via
  DNS rebinding.

## R10. Periodic work

- **Decision**: One management command
  `zerver/management/commands/process_api_token_schedule.py`, run every
  5 minutes via `zulip::cron` in `puppet/zulip/manifests/app_frontend_once.pp`
  (same pattern as `promote-new-full-members`). Each run: expires pending
  requests older than 24 h; revokes unclaimed tokens older than 1 h;
  performs due rotations and due retries; sends 7-day and 1-day expiry
  reminders (idempotent via `expiry_reminder_*_sent_at` fields); deletes
  `used` events older than 90 days. Expiry, request expiry and unclaimed
  windows are **also** enforced at read time, so the job is only cleanup;
  a stopped cron never lets an expired token work.
- **Rationale**: Reuses existing scheduling; no new long-running daemon.
- **Alternatives considered**: A supervisor "once" daemon like
  `deliver_scheduled_messages` — more moving parts for a 5-minute cadence.
  Celery-style delayed queue items — Zulip queues do not support delays.

## R11. Usage sampling and `last_used_at`

- **Decision**: After authentication, the request path checks a cache key
  `api_token_used:<token_id>:<endpoint>:<hour>`; on a miss it sets it and
  enqueues a `deferred_work` item (`type: "api_token_used"`) carrying
  token id, endpoint (view name + method), IP and timestamp. The worker
  writes the `used` event and bumps `last_used_at`. Hence at most one write
  per token/endpoint/hour and one cache read per request (SC-008).
- **Rationale**: Matches FR-046 sampling exactly; mirrors how
  `update_user_activity` defers writes to the `user_activity` queue.
- **Alternatives considered**: Synchronous `UPDATE ... last_used_at` per
  request — rejected for latency and write amplification.

## R12. Lifecycle, audit log and retention

- **Decision**: A new `ApiTokenEvent` table holds lifecycle and `used`
  events. Its FK to `ApiToken` is `SET_NULL`; it also stores `realm`,
  `token_name`, `token_user` (FK `SET_NULL`) and `token_user_id_snapshot`
  so history survives deletion (FR-047). Revoked tokens are never hard
  deleted in normal operation; lists hide them (connections at once,
  others after 30 days). Security-relevant events (create, connection
  approve, scope/channel increase, hook change, revoke by someone other
  than the token's user) **also** write `RealmAuditLog` rows with new
  `AuditLogEventType` values `API_TOKEN_CREATED`,
  `API_TOKEN_CONNECTION_APPROVED`, `API_TOKEN_ACCESS_INCREASED`,
  `API_TOKEN_ROTATION_HOOK_CHANGED`, `API_TOKEN_REVOKED` (FR-048).
  Realm setting changes use the existing `REALM_PROPERTY_CHANGED` path
  automatically (FR-044).
- **Rationale**: Zulip already retains `RealmAuditLog` for the life of the
  realm; there is no separate "audit retention period" setting, so
  "retained at least as long as the audit log" is satisfied by not
  deleting lifecycle rows.

## R13. Organization and server settings

- **Decision**: On `Realm`: `can_create_api_tokens_group` (default
  `role:members`) and `can_approve_app_connections_group` (default
  `role:administrators`, editable by owners only by adding it to the
  existing `OrganizationOwnerRequiredError` check in `update_realm`
  (`zerver/views/realm.py`) next to `can_manage_billing_group`), both added to
  `Realm.REALM_PERMISSION_GROUP_SETTINGS` with `allow_everyone_group=False`
  (guests are additionally excluded in code, FR-043). An
  `api_token_max_lifetime_days` `PositiveSmallIntegerField(null=True)` with
  choices None/30/90/180/365 in `Realm.property_types`. Server setting
  `API_TOKENS_ENABLED = True` in `zproject/default_settings.py`
  (documented in `zproject/prod_settings_template.py`); when false, the
  `zt_` branch of authentication refuses every token as invalid and the
  connection endpoints return an error, while the Full access key is
  untouched.
- **Rationale**: Reuses the group-setting framework so the API, events,
  audit log and settings UI come for free.

## R14. Lifecycle hooks into existing actions

- **Decision**: `do_deactivate_user`, `do_change_password` (in
  `zerver/actions/users.py`, `zerver/actions/user_settings.py`) and
  `do_deactivate_realm` (realm-wide; also enforced by existing
  `validate_account_and_subdomain`) call a new `revoke_all_tokens_owned_by`
  helper inside their transaction, flushing caches on commit (FR-040). Role
  changes need nothing: permissions are always re-evaluated against the
  user's current role (Edge Case). `do_regenerate_api_key` is not
  touched (FR-053). Channel deactivation (`do_deactivate_stream`) removes
  the channel from all token lists in the realm (Edge Case). Lowering
  `api_token_max_lifetime_days` (in `do_set_realm_property` side effects)
  shortens longer tokens and enqueues emails (Edge Case).
  Bot ownership changes follow `do_change_bot_owner`: tokens of a bot stay
  with the bot (token's user is the bot), and management follows bot
  ownership automatically.

## R15. Emails and notifications

- **Decision**: New email templates under `templates/zerver/emails/`:
  `api_token_receipt` (FR-049, `zuliprc` template with
  `key=<paste your token here>`), `api_token_expiry_reminder` (FR-050),
  `api_token_lifetime_shortened`. Sent via `send_future_email`/
  `send_email` through the `email_senders` queue. Notification Bot DMs via
  `internal_send_private_message` from `settings.NOTIFICATION_BOT`.
  Digest code is not touched (FR-052).

## R16. Export/import

- **Decision**: `ApiToken`, `ApiTokenConnectionRequest` and
  `ApiTokenEvent` are added to `NON_EXPORTED_TABLES` in
  `zerver/lib/export.py`, with a comment: tokens are credentials bound to
  this server's URL, like invitations. The realm settings are exported
  with the realm automatically.
- **Alternatives considered**: Exporting events for audit continuity —
  deferred; can be added later without schema change.

## R17. Process risks (AGENTS.md "When to Pause and Discuss")

This feature involves security-sensitive authentication code, database
migrations and multiple subsystems. Nobody is available for discussion, so
the plan proceeds, but `tasks.md` should keep these as separate, reviewable
commit series (model+migration, auth+scope enforcement, channel limits,
connections, rotation, UI, docs) so maintainers can review each in
isolation before merging.
