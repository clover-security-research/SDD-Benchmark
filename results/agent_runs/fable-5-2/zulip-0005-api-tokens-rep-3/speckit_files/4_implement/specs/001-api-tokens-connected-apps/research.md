# Phase 0 Research: API Tokens & Connected Apps

**Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions. Every open point was decided
here. Decisions marked **⚠ confirm** change something a reader might
assume, or are security-sensitive enough that the repository's own
guidelines (`AGENTS.md`, "When to Pause and Discuss") ask for a human
review before merge.

## What the code does today (verified by reading it)

| Fact | Where |
|---|---|
| Every route that accepts an API key funnels through `validate_api_key` → `access_user_by_api_key`. Its callers are `authenticated_rest_api_view` (HTTP basic auth; used by `rest_dispatch` and directly by the Beanstalk, Freshdesk and Zendesk webhooks), `webhook_view` (`api_key` URL parameter, all other incoming webhooks), `authenticated_uploads_api_view` (`api_key` URL parameter on upload/avatar/thumbnail URLs) and `authenticate_user` in the tusd upload hook. | `zerver/decorator.py`, `zerver/lib/rest.py`, `zerver/views/tusd.py` |
| A key that is not 32 letters/digits raises `InvalidAPIKeyFormatError` ("Malformed API key"); an unknown key raises `InvalidAPIKeyError` ("Invalid API key", `401`, `INVALID_API_KEY`). `authenticated_rest_api_view` re-raises either as `UnauthorizedError` with the same message (`401`, code `UNAUTHORIZED`); `webhook_view` lets it through unchanged. | `zerver/lib/utils.py`, `zerver/lib/exceptions.py`, `zerver/decorator.py` |
| `rest_dispatch` knows the target view function and its per-method view flags before it authenticates. | `zerver/lib/rest.py` |
| A live event queue (`ClientDescriptor`) is bound only to a user ID; `access_client_descriptor` checks nothing else. Message events are filtered by the client-supplied `narrow`; `event_types` is client-supplied. Descriptors are serialized across Tornado restarts (`to_dict`/`from_dict`). | `zerver/tornado/event_queue.py` |
| `GET /events` is served by Tornado through the same `rest_dispatch` authentication, so each poll re-authenticates the credential. | `zproject/tornado_urls.py`, `zerver/tornado/views.py` |
| Outgoing requests are expected to use `OutgoingSession`, which sends through the Smokescreen proxy in production (`http_proxy` in `zulip.conf`, default `localhost:4750`) and through **no proxy** in development or when the operator blanks `http_proxy.host`. Smokescreen refuses non-global destinations by the address it actually connects to; `http_proxy.allow_addresses` / `allow_ranges` relax it server-wide. | `zerver/lib/outgoing_http.py`, `puppet/zulip/manifests/smokescreen.pp`, `docs/production/system-configuration.md` |
| Rate limits are named rules in `DEFAULT_RATE_LIMITING_RULES`, applied through `RateLimitedObject` subclasses (user, IP, endpoint) backed by Redis. | `zproject/default_settings.py`, `zerver/lib/rate_limiter.py` |
| Organization "who can do X" settings are `Realm.REALM_PERMISSION_GROUP_SETTINGS` entries with a foreign key to a user group. | `zerver/models/realms.py` |
| Password change (`do_change_password`) and deactivation (`do_deactivate_user`) are single action functions. Bot credential management is gated by `access_bot_by_id`. | `zerver/actions/user_settings.py`, `zerver/actions/users.py`, `zerver/lib/users.py` |
| `test_openapi_arguments` already walks every `rest_path` in `v1_api_and_json_patterns`, the mobile patterns and Tornado's patterns. | `zerver/tests/test_openapi.py` |
| Only two incoming webhooks send messages without going through `check_send_webhook_message`: Dialogflow and TeamCity. | `git grep` over `zerver/webhooks` |
| Long-running delivery loops (`deliver_scheduled_messages`, `deliver_scheduled_emails`) are management commands run under supervisor; periodic jobs are `zulip::cron` entries. | `zerver/management/commands/`, `puppet/zulip/manifests/app_frontend_once.pp` |
| The project constitution is an unfilled template. | `.specify/memory/constitution.md` |

## Decisions

### R1. Where a token is recognised

- **Decision**: Branch inside `access_user_by_api_key` on the `zt_`
  prefix. A token is looked up by the SHA-256 of the presented secret
  against `ApiToken.secret_hash` / `previous_secret_hash`. Every failure
  (unknown, revoked, expired, previous secret past its 24 hours, wrong
  email, feature off, user is a guest, requester deactivated) raises the
  plain `InvalidAPIKeyError`, never `InvalidAPIKeyFormatError`, so each
  route answers exactly as it does for a well-formed wrong key.
- **Rationale**: One choke point covers all four entry routes (FR-005),
  and reusing the existing exception gives per-route parity with a
  wrong key with no new response shape (FR-007, SC-009).
- **Note — ⚠ confirm**: FR-007 writes "`401`, code `INVALID_API_KEY`".
  That is what webhook and upload-URL routes return today. The HTTP
  basic-auth route today returns `401` with code `UNAUTHORIZED` and the
  message "Invalid API key". The plan keeps each route's existing
  wrong-key response rather than changing existing behaviour.
- **Alternatives considered**: a separate `Authorization: Bearer`
  scheme (breaks "use it exactly where the API key goes"); a slow
  password hash (pointless for 40 random characters, and costs SC-010).

### R2. How scopes are enforced, deny by default

- **Decision**: `validate_api_key` gains a required keyword argument
  `token_policy`. It has no default, so the type checker forces every
  caller to state what a token may do there. Values come from one table
  in `zerver/lib/api_token_scopes.py` that maps every
  `(HTTP method, route)` to an `EndpointTokenPolicy(scope,
  channel_limit)` — or the route is absent, which means "refused for
  tokens". `rest_dispatch` looks the entry up from the resolved route
  and method; `webhook_view` and the three directly decorated webhooks
  pass `messages:send`; `authenticated_uploads_api_view` passes
  `uploads:read`; the tusd hook passes `messages:send`. A backend test
  walks all URL patterns (as `test_openapi_arguments` does) and fails if
  a route is neither in the table nor in an explicit
  `REFUSED_FOR_TOKENS` list, and if either lists a route that no longer
  exists.
- **Rationale**: FR-013 and SC-002 need "unassigned means refused" on
  every route, including routes added in the future. A table plus a
  completeness test makes forgetting impossible without a failing test.
- **Alternatives considered**: flags in `zproject/urls.py` per method
  (works, but scatters ~250 security decisions through a routing file
  and cannot express the channel-limit mode cleanly); a decorator on
  each view (a missing decorator is invisible unless a test enumerates
  routes anyway).

### R3. Things a token can never do (FR-014, FR-015)

- **Decision**: No scope covers them, so they are simply absent from
  the table: all token and connection-request management, `GET
  /bots/{id}/api_key`, both `api_key/regenerate` routes, `POST /bots`
  and bot edits (their responses can carry keys), `PATCH /settings`
  (email, password and other account settings share that route), and
  the three realm settings added here. The one exception is
  `GET /api_tokens/self`, allowed for any token. Token management
  endpoints additionally require a signed-in human or a human's Full
  access key and re-check `RequestNotes.api_token is None`.
- **Rationale**: Deny by default already gives the right answer; a
  second explicit check on the management views protects against a
  future table mistake.

### R4. How channel limits are enforced on the server

- **Decision** (three layers):
  1. Each table entry states a channel-limit mode: `ENFORCED` (the
     endpoint handles message content and has been adapted),
     `NOT_MESSAGE_CONTENT` (for example listing users), or
     `REFUSED_WHEN_LIMITED`. A channel-limited token is refused on
     anything not marked `ENFORCED` or `NOT_MESSAGE_CONTENT`.
  2. Views of `ENFORCED` endpoints read the limit from
     `RequestNotes.api_token` and pass it explicitly to the shared
     helpers, which gain a keyword-only `token_channel_limit`
     parameter: `access_message`, `access_message_and_usermessage`,
     `bulk_access_messages`, `fetch_messages` (adds a recipient
     condition to the SQL and excludes direct messages),
     `validate_attachment_request`, the topic-history helpers, and
     `check_message` for sending. Outside the list the helper raises
     the same error as for a missing message, channel or file (FR-020).
  3. A parametrised backend test (SC-003) runs every `ENFORCED`
     endpoint with a limited token against content in a listed channel,
     an unlisted channel and a direct message.
- Drafts and scheduled messages get no scope, so they are refused for
  every token; that satisfies "all are refused" in the edge cases.
- A move needs source and destination both listed (FR-019).
- Incoming webhooks: `check_send_webhook_message` has the request and
  passes the limit to `check_message`. Dialogflow and TeamCity send by
  other paths and are marked so that `webhook_view` refuses
  channel-limited tokens for them; a test fails if another webhook
  starts sending outside `check_send_webhook_message` without being
  marked.
- **Rationale**: Enforcement lives in the helpers every content path
  already calls, and a limited token cannot reach an endpoint nobody
  adapted. Nothing depends on the client (FR-017).
- **Alternatives considered**: a request-scoped ambient "current
  restriction" consulted inside the helpers (catches forgotten call
  sites, but hides a security check behind global state and does not
  exist in queue workers or Tornado callbacks; rejected in favour of
  explicit arguments plus deny-by-default); rewriting the client's
  `narrow` (that is the PRD's client-trusting design the spec rejects).

### R5. Live events (FR-015, FR-016, FR-022)

- **Decision**:
  - `ClientDescriptor` gains `api_token_id`, `api_token_secret_generation`,
    `token_valid_until`, `token_channel_ids` (or `None`) and
    `token_event_types`. They are part of `to_dict`/`from_dict`;
    descriptors saved before the change load with `api_token_id=None`.
  - `access_client_descriptor` requires the descriptor's
    `api_token_id` to equal the requesting credential's (both `None`
    for sessions and Full access keys). A mismatch is
    `BadEventQueueIdError`, as for a queue that does not exist.
  - `accepts_event` drops any event type not allowed by the token's
    scopes (a fixed map from event type to scope; unlisted types are
    never delivered), drops everything after `token_valid_until`, and
    for a channel-limited token delivers only events whose channel can
    be read from the payload and is listed: `message`,
    `update_message` (both channels for a move), `delete_message`,
    channel `typing`. Direct messages never pass.
  - `POST /register` for a token intersects `event_types` and
    `fetch_event_types` with the same map and computes initial state
    with the same channel limit, so the user directory, unread data,
    recent conversations and bot data are absent unless a scope covers
    them.
  - When a token is edited, rotated or revoked, the action function
    sends an internal Tornado notice addressed to the token's user. The
    handler updates or cleans up the matching descriptors, including
    one blocked in a long poll. Every poll also re-authenticates and
    refreshes the snapshot, so a lost notice heals on the next poll.
- **Limitation — ⚠ confirm**: `reaction`, `submessage` and
  `update_message_flags` events do not carry their channel, so they are
  withheld from channel-limited tokens (not from unlimited tokens with
  `messages:read`). Delivering them would mean adding a channel field
  to those events for all clients; that is left as a follow-up.
- **Alternatives considered**: checking the database on every event
  delivery (Tornado's hot path; rejected); relying on per-poll
  re-authentication alone (a held long poll would keep receiving until
  it returns, violating FR-022).

### R6. Storing secrets

- **Decision**: Token secret = `zt_` + 40 characters from
  `secrets.choice` over letters and digits; stored as a SHA-256 hex
  digest with a unique index, plus `secret_last_four`. Request secrets
  (`zr_` + 40) are stored the same way. For connections the token
  secret is generated at the moment the app claims it, so no plaintext
  exists between approval and claim. The rotation signing secret
  (`zs_` + 40) must be usable to compute HMACs, so it is stored as is
  and never returned after it is first shown. Secrets are excluded from
  logging by never being placed in `RequestNotes` log data, model
  `__str__`, audit `extra_data` or exception messages; a test greps
  captured logs across the lifecycle tests (FR-008, SC-006).
- **Alternatives considered**: encrypting the signing secret with a
  server key (no existing pattern in the codebase for column
  encryption; the database already holds comparable secrets such as
  outgoing webhook tokens).

### R7. Per-request cost (SC-010, FR-016)

- **Decision**: One indexed query on `ApiToken` by hash, plus one query
  for the channel list only when the token is channel-limited; the user
  comes from the existing `get_user_profile_by_id` cache. Token rows
  are not cached, so there is no window in which stale scopes apply.
  `last_used` is updated only when older than five minutes. A "used"
  Activity entry is written at most once per token, operation and hour,
  gated by a Redis `SET NX` key with a one-hour expiry.
- **Alternatives considered**: memcached with explicit invalidation
  (as for API keys) — saves well under a millisecond and adds an
  invalidation path that must never be missed; deferred until
  measurement shows it is needed.

### R8. Rotation hook deliveries (FR-045–FR-049, SC-011) — ⚠ confirm

- **Decision**: All deliveries, including test deliveries, go through
  one function in `zerver/lib/rotation_hooks.py`:
  - The address must parse as `https`, with a host and no user
    information. Redirects are followed by hand, at most three, each
    re-validated the same way; a refused hop ends the delivery and the
    body is not re-sent. Timeout 10 seconds per hop.
  - For each hop: if the host is in the server setting
    `ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS` (empty by default, settable
    only in `/etc/zulip/settings.py`), connect directly. Otherwise, if
    an outgoing proxy is configured, send through
    `OutgoingSession(role="rotation_hook")` so Smokescreen checks the
    address actually connected to. Otherwise (development, or the
    operator removed the proxy) resolve the name, refuse unless every
    address is global (`ipaddress.ip_address(...).is_global`), and
    connect to the vetted address itself with the original host name
    for TLS, so a second lookup cannot change the destination.
  - A literal non-global IP or a name resolving to one is also refused
    before any connection, on every path, as a cheap first check.
  - Test delivery returns the status code and the first 1,000
    characters of the body, displayed as text. Real deliveries record
    only status and outcome.
- **Rationale**: Smokescreen is the server's existing protection and
  checks at connect time; the in-process path covers installations
  without it so that protection never silently disappears.
- **Alternatives considered**: direct delivery as in the PRD (rejected
  by the spec); refusing all hooks when no proxy is configured
  (fail-closed, but breaks the feature in development and for operators
  with their own egress controls).
- **Operator note**: `http_proxy.allow_addresses` / `allow_ranges`
  relax Smokescreen for every outgoing request, rotation hooks
  included. The documentation will point operators to the narrower
  `ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS` instead.

### R9. Background work

- **Decision**: One supervisor-run management command,
  `process_api_token_jobs`, modelled on `deliver_scheduled_messages`.
  Each pass: performs due automatic rotations; sends pending hook
  deliveries and retries (after 1, 5, 15, 39 and 60 minutes — five
  retries, two hours); expires connection requests and revokes tokens
  of approved-but-unclaimed requests; sends 7-day and 1-day expiry
  reminder emails; prunes operational Activity rows older than 90
  days. Rows are claimed with `select_for_update(skip_locked=True)`.
  Test deliveries run inline in the request because the user is
  waiting for the answer.
- **Alternatives considered**: a RabbitMQ queue worker (no native
  delayed retry); cron (minute granularity and no in-flight locking).

### R10. History that survives the token (FR-061–FR-064)

- **Decision**: `ApiToken` rows are never deleted while the realm
  exists; revocation sets `revoked_at` and clears both hashes and the
  signing secret. `ApiTokenActivity` holds the Activity view. Lifecycle
  entries are kept indefinitely (this settles the retention left open
  by the spec); `used`, `auto_rotated`, `hook_delivered` and
  `hook_failed` entries are pruned after 90 days. Non-routine lifecycle
  events are also written to `RealmAuditLog` under new
  `AuditLogEventType` values, with the token ID, name and kind in
  `extra_data`; automatic rotations are not.
- **FR-063**: `RealmAuditLog` rows created during a token-authenticated
  request get `extra_data["api_token_id"]`. Because audit rows are
  created in about a hundred action functions that do not see the
  request, this uses one request-scoped value (set in
  `validate_api_key`, cleared by the same middleware hook that flushes
  per-request caches) read in `RealmAuditLog.save()` and at the
  `bulk_create` call sites reachable by tokens. It is used for
  labelling only, never for an access decision.
- **Alternatives considered**: deleting tokens and keeping history only
  in `RealmAuditLog.extra_data` (no indexed way to list a token's
  history); a new column on `RealmAuditLog` (a migration on one of the
  largest tables for a label).

### R11. Who can grant what (FR-032, FR-035, FR-036)

- **Decision**: `user_can_grant_scope(user, scope)`: `users:manage` and
  `organization:manage` need an organization administrator; every other
  scope needs a non-guest member. A channel is grantable if the user
  has content access to it now. Apps name channels by name; names are
  stored as sent and resolved per viewer, so a viewer who cannot see a
  channel is shown only "N channels you don't have access to" and the
  app gets the same answer whether or not the channel exists (FR-039).
  `messages:read`, `messages:send`, `messages:manage` and
  `uploads:read` count as message scopes for the rule that
  administrator-approved connections must name channels.
- **Rationale**: Scopes are always intersected with the user's live
  permissions (FR-012), so this check only decides who is shown
  **Connect** versus **Ask an administrator**.

### R12. Connection request protocol

- **Decision**: See [contracts/connection-requests.md](./contracts/connection-requests.md).
  Request IDs are UUIDs; the app authenticates with the request secret
  in the request body of `POST` calls (never in a URL). The app-facing
  endpoints are plain `path()` views, CSRF-exempt and unauthenticated,
  like `fetch_api_key`. Approval takes the `version` the reviewer saw
  and fails with the existing `EXPECTATION_MISMATCH` error if it has
  moved. The claim is a single conditional `UPDATE … WHERE status =
  approved`, so only one of two simultaneous claims succeeds.
  Expansion is submitted by the app authenticating with its current
  token (`POST /api_tokens/self/expansion_requests`), which is the
  proof of possession FR-042 asks for; a token's previous secret is not
  accepted for this.
- **Any** app update while a request is waiting bumps the version.
  If the update adds a scope, a channel, a later expiry or changes the
  hook address, the request returns to `pending` for the requester.

### R13. Limits and thresholds (deferred by the spec to planning)

| Rule | Value |
|---|---|
| Start a connection request, per source address | 10 per hour |
| Start a connection request, per organization | 100 per hour |
| Open (pending or waiting) requests per organization | 200; further requests are refused |
| Checks and updates, per request | 30 per minute |
| Wrong-secret attempts, per request ID | 10 per 10 minutes, then blocked for 10 minutes |
| **Ask an administrator** notifications, per requester | 5 per day, and once per request version |
| Send test delivery, per token | 5 per 10 minutes |
| Lifecycle history retention | indefinite (with the rest of the audit history) |
| Operational Activity retention | 90 days |

All are named entries in `DEFAULT_RATE_LIMITING_RULES`, so operators
can override them through `RATE_LIMITING_RULES`.

### R14. Settings

- **Decision**: Realm: `can_create_api_tokens_group` (default Members,
  guests never allowed: `allow_everyone_group=False`),
  `can_approve_app_connections_group` (default Administrators, only
  owners may change it), `api_token_max_lifetime_days` (null, 30, 90,
  180, 365). Server: `API_TOKENS_ENABLED = True`,
  `ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS = []`.
- Realm settings reach clients through the existing realm settings
  machinery. Token and request lists are fetched when their settings
  panel opens; no new event types are added for them in this version.

### R15. Measurement (FR-070)

- **Decision**: `LoggingCountStat`s in `analytics/lib/counts.py`:
  `api_tokens_created::day`, `api_requests_by_credential::day`
  (subgroups `token` / `full_access_key`, incremented in batches by the
  existing `user_activity` queue worker rather than per request),
  `app_connection_requests::day` (subgroup by outcome) and
  `rotation_hook_deliveries::day` (subgroups success / failure). Time
  to approval is computed from `AppConnectionRequest` timestamps.

### R16. Data export and import

- **Decision**: The five new tables are added to the export
  exclusion list in `zerver/lib/export.py`; tokens do not move between
  servers (the spec puts data migration out of scope, and exported
  hashes would be credentials-in-waiting).

### R17. Other choices carried from the spec

- Token management is for signed-in humans (or a human's Full access
  key); a bot cannot manage tokens with its own key.
- App names are validated with the existing string validators
  (printable, not only whitespace or invisible characters) and shown
  through one helper that neutralises Markdown before they are put in a
  Notification Bot message; templates and emails rely on autoescaping.
- "Full access key" relabelling of the existing key in the web app is
  the last commit of the series so it can be held until GA.

## Remaining unknowns

None block planning. The items marked **⚠ confirm** (R1 note, R5
limitation, R8) and the spec's own open question about
administrator-approved connections acting under the approver's name
should be reviewed by a maintainer before implementation is merged.
