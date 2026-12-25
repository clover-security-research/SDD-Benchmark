# Phase 0 Research: API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every open point
below was decided from the specification and from reading the existing code;
the decisions that most need a maintainer's confirmation are collected in
"Decisions to confirm" at the end.

Each entry names the existing code it was checked against, by symbol.

---

## R1. Where a token is recognised

**Findings.** Every API-key entry point funnels into
`validate_api_key` → `access_user_by_api_key` in `zerver/decorator.py`:

- `authenticated_rest_api_view` (HTTP basic auth, used by `rest_dispatch` for
  `/api/...` and for `override_api_url_scheme` views),
- `webhook_view` (`api_key` URL parameter of incoming webhooks),
- `authenticated_uploads_api_view` (`?api_key=` on upload URLs),
- `authenticate_user` in `zerver/views/tusd.py` (resumable uploads).

`access_user_by_api_key` first rejects anything that is not 32 alphanumeric
characters (`has_api_key_format`, `InvalidAPIKeyFormatError`), then looks the
key up through `get_user_profile_by_api_key` (memcached, one week), compares
the email, and calls `validate_account_and_subdomain`.

**Decision.** Branch inside `access_user_by_api_key`: a credential that
matches `zt_[A-Za-z0-9]{40}` is resolved by a new
`access_api_token_by_secret` in `zerver/lib/api_tokens.py`; everything else
follows today's code unchanged. On success the resolved token is recorded on
`RequestNotes` as an `ApiTokenContext` (token id, scopes, channel limit) and
the token's user is returned, so all existing downstream code keeps working
as "that user".

Any failure for a `zt_`-shaped credential (unknown, expired, revoked, rotated
out, wrong email, wrong realm, deactivated user, feature switched off) raises
`InvalidAPIKeyError`, the error a well-formed wrong API key gets today
(FR-009). The deactivated-user case therefore deliberately differs from the
Full access key, which reports `UserDeactivatedError`; with a token it never
gets that far because deactivation revokes the token.

**Rationale.** One choke point means scope and channel limits cannot differ
between entry points (FR-007). The Full access key path is not touched
(FR-015, FR-067).

**Alternatives considered.** A separate `Authorization: Bearer` scheme:
rejected, FR-007 requires tokens to work wherever a key works, including
`email:key` basic auth and webhook URLs. A Django authentication backend:
rejected, API keys do not use backends today.

---

## R2. How the secret is stored and looked up

**Decision.**

- Secret: `zt_` + 40 characters from `[A-Za-z0-9]` drawn with `secrets`
  (about 238 bits).
- Stored: hex SHA-256 of the secret in a unique indexed column
  `secret_hash`, plus `secret_last_four` for display. During an overlap,
  `previous_secret_hash` and `previous_secret_valid_until`.
- Lookup: hash the presented secret, fetch by `secret_hash` or
  `previous_secret_hash` through a memcached entry keyed by the hash
  (`api_token_by_secret_hash:<hash>`), flushed on every change to the row.
  Expiry, revocation and the overlap deadline are compared against the clock
  on every request from the cached row, never encoded in the cache lifetime.
- The plaintext is returned by the function that generates it and passed
  straight to the HTTP response; it is never assigned to a model field, put
  on a queue, logged, or written to an audit or activity row.

**Rationale.** The secret is high-entropy random, so a fast unsalted hash is
sufficient and lets the lookup be a single indexed equality (SC-012). A
password hasher (salted, slow) would make lookup by secret impossible without
a second identifier and would add perceptible latency. The cache mirrors
`user_profile_by_api_key_cache_key` in `zerver/lib/cache.py`, and explicit
flushing on revoke/edit meets SC-004.

**Alternatives considered.** Storing the secret in plaintext like
`UserProfile.api_key`: rejected by FR-008 and SC-005. Encrypting it so the
receipt email or a later claim could show it: rejected for the same reason.

---

## R3. Secrets that must be delivered later (claim and rotation)

Two flows appear to need the plaintext some time after it is created. Both
are designed so that it is created at the moment of delivery instead.

**Connection claim.** Approval creates the token row with no usable secret
(`secret_hash` is null, state "unclaimed"). The secret, and the hook signing
secret if the request carried a hook, are generated inside the poll request
that claims it, under `select_for_update` on the request row, and returned in
that response only. A concurrent second poll sees `claimed`.

**Rotation hook delivery.** The worker generates a candidate secret when it
is about to make an attempt, stores only its hash in `pending_secret_hash`,
and posts it. Then:

- 2xx: the candidate is promoted (`secret_hash` → `previous_secret_hash`
  valid for 24 hours, candidate → `secret_hash`).
- Definite failure (refused destination, connection error before the body was
  sent, non-2xx): `pending_secret_hash` is cleared; the current secret is
  untouched; a retry later mints a new candidate.
- Ambiguous failure (timeout after the body was sent): the pending hash is
  kept until the next attempt replaces it. A request authenticating with a
  secret matching `pending_secret_hash` is accepted and promotes it, so a
  destination that did store the secret is not left with a dead one.

**Rationale.** No plaintext ever sits in the database or in RabbitMQ
(FR-008), a failed delivery never strands the integration on a secret it
does not have (FR-057, "the new secret is not lost"), and manual rotation
remains available throughout.

**Alternatives considered.** Putting the new secret in the queue event and
retrying the same payload: rejected, the queue is durable storage from which
the secret can be read back. Committing the rotation first and delivering
afterwards: rejected, five failed retries would leave the app with a secret
that expires in 24 hours and no replacement.

---

## R4. Scope enforcement: where, and how "not covered" is refused

**Findings.** `rest_dispatch` in `zerver/lib/rest.py` already reads per-route
view flags from the tuples in `zproject/urls.py`
(`allow_incoming_webhooks`, `allow_anonymous_user_web`, ...) before it wraps
the view in `authenticated_rest_api_view`. The three other entry points
(`webhook_view`, `authenticated_uploads_api_view`, tusd) are single-purpose.

**Decision.** Each route declares the scope it needs as a view flag in
`zproject/urls.py`, for example
`GET=(get_messages_backend, {"token_scope:messages:read", "token_channel_aware"})`.
`rest_dispatch` passes the flags to `authenticated_rest_api_view`, which,
after authenticating a token, calls `check_api_token_request` in
`zerver/lib/api_token_scopes.py`:

1. No `token_scope:*` flag on the route → refuse (`API_TOKEN_SCOPE_REQUIRED`
   class of error). This is the default for every existing and future route
   (FR-005).
2. The token does not hold the declared scope → refuse.
3. The token is channel-limited and the route is not flagged
   `token_channel_aware` → refuse (R5).

Two routes are flagged `token_self` and need no scope: reading the token's
own description and starting an upgrade request for itself (FR-006, FR-039).

`webhook_view` and the tusd hook require `messages:send`;
`authenticated_uploads_api_view` follows the flags of the route it wraps.

A backend test walks every pattern in `zproject/urls.py` and fails if a
`rest_path` method has neither a `token_scope:*`/`token_self` flag nor an
entry in an explicit, reviewed "never available to tokens" list in the test.
A new endpoint therefore cannot be merged without someone deciding.

Permission checks are unchanged: the request runs as the token's user, read
from the database for that request, so demotion, group removal and loss of a
private channel apply immediately (FR-004, FR-021).

**Rationale.** `urls.py` is the one file where every REST route is visible;
flags are an existing convention; the check runs before the view at the
single dispatch point.

**Alternatives considered.** A decorator on each view: equivalent, but the
catalog would be spread over ~40 view modules and plain `path()` views would
be easy to miss. A central dict keyed by view name: not checked by mypy and
breaks silently on rename. Deny-list of sensitive endpoints: rejected
outright by FR-005.

The scope → endpoint assignment is in
[contracts/scope-catalog.md](./contracts/scope-catalog.md).

---

## R5. Channel limits on the REST API

**Findings.** Message content is reached through a small set of helpers:
`access_message`, `access_message_and_usermessage`, `has_message_access`,
`bulk_access_messages`, `fetch_messages` and `NarrowBuilder`
(`zerver/lib/message.py`, `zerver/lib/narrow.py`); channels through
`access_stream_by_id`/`_by_name`, `access_stream_for_send_message` and
`get_streams_for_user` (`zerver/lib/streams.py`); files through
`validate_attachment_request` (`zerver/lib/attachments.py`); webhook sends
through `check_send_webhook_message` (`zerver/lib/webhooks/common.py`).

**Decision.** Two layers, both fail-closed.

1. *Route allowlist.* A channel-limited token may call only routes flagged
   `token_channel_aware` (R4). Routes are given that flag only when their
   view applies the limit and has a leak test.
2. *Explicit limit object.* `ApiTokenContext.channel_limit` is a small
   frozen `ChannelLimit` (set of channel ids, always re-intersected with
   what the token's user can access). Channel-aware views obtain it with
   `get_api_token_channel_limit(request)` and pass it as a keyword argument
   to the helpers above, which gain an optional `channel_limit` parameter:
   - `fetch_messages`: an extra `recipient_id IN (...)` condition ANDed onto
     the query after the narrow is applied, so no narrow operator, `anchor`
     or `message_ids` list can step outside it.
   - `access_message` and friends: a message that is a direct message or in
     an unlisted channel raises the same `Invalid message(s)` error as a
     message that does not exist (US2 scenario 2).
   - channel access helpers: an unlisted channel is `Invalid channel ID`,
     exactly as for a channel the user cannot see.
   - `validate_attachment_request`: authorised only if the file is attached
     to at least one message in a listed channel that the user can access;
     ownership alone is not enough for a channel-limited token.
   - sends, scheduled messages, reactions, flags, edits, moves: the target
     (and for moves, the destination) must be a listed channel; direct
     messages are refused.
   - `check_send_webhook_message`: reads the limit from the request it
     already receives, so all incoming webhook integrations are covered at
     one point.
   - channel creation is refused; channel listing and subscription changes
     are filtered to the listed channels (FR-019).

An empty list is represented as an empty set, never as `None`; `None` means
"token has no channel list" (FR-020).

**Rationale.** Explicit keyword arguments are type-checked, visible in
review, and are how the codebase already threads access-control inputs.
The route allowlist bounds the damage of a forgotten argument to routes that
somebody claimed were audited, and each of those has a leak test
(SC-003).

**Alternatives considered.**

- A request-scoped context variable read inside the helpers: fewer call-site
  changes, but hidden state in access-control code, and a helper reached
  outside a request (queue worker, Tornado) would silently see no limit.
- A transient attribute on the request's `UserProfile` object: same hidden
  state, and lost whenever code re-fetches the user.
- Enforcing only in views: rejected; the helpers are shared and the check
  belongs with the access decision.

---

## R6. Channel limits and scopes on real-time events

**Findings.** `events_register_backend` → `do_events_register`
(`zerver/lib/events.py`) calls `request_event_queue`
(`zerver/tornado/django_api.py`), which creates a `ClientDescriptor`
(`zerver/tornado/event_queue.py`) from a dict of queue options.
`ClientDescriptor.accepts_event` is consulted for ordinary events; message,
update, deletion and several other event types have their own
`process_*_event` functions that add events to queues directly.
`access_client_descriptor` checks only that the queue belongs to the user.
`ClientDescriptor` is serialised by `to_dict`/`from_dict` across restarts.
`process_notification` already handles an internal `cleanup_queue` notice.
`fetch_initial_state_data` builds only the keys named in
`fetch_event_types`.

**Decision.**

- `ClientDescriptor` gains `api_token_id`, `api_token_scopes`,
  `api_token_channel_ids` and `api_token_expires_at` (all `None` for
  sessions and the Full access key), included in `to_dict`/`from_dict` with
  the compatibility shim in `load_event_queues` that the class comment
  requires.
- A single method `ClientDescriptor.api_token_permits_event(event)` is called
  from `accepts_event` **and** from every `process_*_event` function that
  bypasses it. It applies an allowlist: an event type is delivered to a
  token queue only if it is mapped to a scope the token holds; for a
  channel-limited queue it must additionally be one of the event types from
  which a channel id can be read (channel `message`, `update_message`,
  `delete_message`, channel `typing`, and `stream`/`subscription` events for
  listed channels) and that id must be listed. Everything else, including
  every direct-message event and every event type added in future, is
  dropped. Token-management events (R11) are never delivered to token
  queues.
- The client's own `narrow`, `event_types` and `all_public_streams` are
  still honoured but can only narrow further.
- `fetch_initial_state_data` is called with `fetch_event_types` intersected
  with the same scope map; for channel-limited tokens the unread, recent
  conversation and direct-message keys are removed and channel/subscription
  lists are filtered to the listed channels (FR-014, FR-016).
- `access_client_descriptor` additionally requires the queue's
  `api_token_id` to equal the requesting credential's (both `None` for
  non-token requests), for `GET /events` and `DELETE /events` (FR-022).
- A new internal notice type, `api_token_update`, is sent with
  `send_event_on_commit` to the token's user and handled in
  `process_notification` like `cleanup_queue`: on revoke, expiry or
  disabling it cleans up the token's queues; on a change of scopes,
  channels or expiry it updates the descriptors in place; on the end of a
  rotation overlap it finishes the current long-poll so the client must
  re-authenticate. `api_token_expires_at` is also checked on delivery, so
  expiry does not depend on a notice arriving (FR-021, SC-004).

Loss of access by the token's user needs nothing new: the existing code only
addresses events to users who may see them.

**Rationale.** The server holds the limit, so a client that omits a narrow
gets nothing extra (FR-018). An allowlist in one method, called from every
delivery path, is the only arrangement in which a new event type is safe by
default.

**Alternatives considered.** Having clients request a narrow (the PRD's
design): rejected in the spec. Filtering in Django before `send_event`:
impossible, Django addresses users, not queues.

**Known limitation.** Reaction, submessage and message-flag events carry a
message id but no channel id, so channel-limited queues do not receive them
in this release. They are still available through the REST API within the
listed channels. Adding a channel id to those events is a follow-up.

---

## R7. Rotation hook delivery and outbound-request protection

**Findings.** `OutgoingSession` (`zerver/lib/outgoing_http.py`) routes all
outgoing requests through the Smokescreen proxy configured in the
`[http_proxy]` section of `/etc/zulip/zulip.conf`, except when
`settings.DEVELOPMENT` is set or the operator has blanked the proxy host.
Smokescreen resolves the name itself and refuses non-public addresses at
connect time; operators open specific internal destinations with
`allow_addresses`/`allow_ranges` (`puppet/zulip/manifests/smokescreen.pp`,
documented in `docs/production/system-configuration.md`).

**Decision.** A `RotationHookSession(OutgoingSession)` in
`zerver/lib/api_token_rotation.py`, used for deliveries and test deliveries:

1. *Before every request and every redirect hop:* scheme must be `https`,
   no userinfo, port 443 unless the operator allowed otherwise, and the host
   must not be the server itself: `EXTERNAL_HOST`, any realm host
   (`REALM_HOSTS`, `*.EXTERNAL_HOST`), `localhost`, or an IP literal that is
   not a global address.
2. *Address check at contact time:*
   - with a proxy configured, Smokescreen performs it; a proxy refusal
     surfaces as `requests.exceptions.ProxyError` and is reported as
     "destination not allowed";
   - with no proxy (development, or an operator who disabled it), a
     `PinnedAddressAdapter` resolves the name once, rejects the request
     unless every candidate address is global or inside the operator's
     `[http_proxy] allow_addresses`/`allow_ranges`, and connects to the
     address it checked while still verifying the certificate against the
     hostname. The feature never sends without one of the two checks.
3. *Redirects:* `allow_redirects=False`; at most 3 hops followed by hand,
   each passing steps 1 and 2 before the body (which contains the secret) is
   sent again; otherwise the delivery fails (FR-055).
4. *Operator allowance:* the existing `[http_proxy]` allow lists are the one
   place an operator permits internal destinations (FR-054); nothing new to
   configure, and no per-organization override.
5. *Test delivery:* same session, sample payload with a placeholder instead
   of a secret, signed with the real signing secret; returns the status code
   and the first 1024 bytes of the body decoded as text with control
   characters removed, rendered by the client as plain text. A refused
   destination returns only `destination_not_allowed`; the proxy's
   explanation and any resolved address are not included (FR-056).
6. Timeout 10 seconds, no automatic `urllib3` retries (retries are scheduled
   by R8), response body read capped.

**Rationale.** Reuses the control the project already operates and documents
(SC-009), keeps one operator-facing allow list, and still fails closed where
the proxy is absent.

**Alternatives considered.** Direct delivery bypassing the proxy (the PRD):
rejected in the spec. A new Django setting listing allowed hook hosts: a
second allow list that could disagree with Smokescreen's. Refusing all
deliveries when no proxy is configured: makes the feature untestable in the
development environment.

**Residual risk to review.** With a proxy, a public DNS name that resolves
to the Zulip server's own public address passes step 1 and Smokescreen. The
request then arrives like any outside request (not from loopback, so
`internal_api_view` endpoints stay closed), but operators who want it
blocked should add the address to `deny_addresses`; the documentation will
say so.

---

## R8. Scheduling: rotations, retries, expiry, reminders, pruning

**Findings.** Periodic work is done by management commands run from cron via
the `zulip::cron` Puppet define (`puppet/zulip/manifests/app_frontend_once.pp`),
slow or failure-prone work by `QueueProcessingWorker` subclasses in
`zerver/worker/`.

**Decision.**

- `manage.py process_api_token_schedule`, every minute from cron on the
  `app_frontend_once` host. Each run, in bounded batches:
  - enqueues tokens whose automatic rotation is due and deliveries whose
    `next_attempt_at` has passed onto a new `api_token_rotation` queue;
  - ends rotation overlaps that have passed (clears `previous_secret_hash`);
  - marks expired tokens as revoked with reason `expired`;
  - expires connection requests (24 hours untouched, 7 days awaiting
    approval) and cancels approved-but-unclaimed ones after 24 hours;
  - sends the 7-day and 1-day expiry reminder emails, recording each on the
    token so an expiry edit re-arms them correctly;
  - deletes usage activity older than 90 days and revoked tokens with their
    activity 30 days after revocation.
  Authentication never depends on this job: expiry and overlap deadlines are
  compared against the clock on every request.
- `ApiTokenRotationWorker` (`zerver/worker/api_token_rotation.py`) performs
  one delivery attempt per event (R3, R7). Events carry only ids.
- Retry schedule after the first failure: 2, 5, 15, 30 and 60 minutes
  (five retries, 112 minutes in total), then a Notification Bot direct
  message to the token's user (FR-057). The next automatic rotation is
  still scheduled normally; rotation is not switched off.

**Alternatives considered.** `send_future_email` for reminders: reminders
would need cancelling and re-creating on every expiry edit. A supervisor
daemon like `deliver_scheduled_messages`: more moving parts than a
one-minute cron job for work with minute-level tolerance.

---

## R9. Audit record and attribution of actions performed with a token

**Findings.** `RealmAuditLog` (`zerver/models/realm_audit_logs.py`) is the
durable audit record, with `acting_user`, `modified_user`, `event_type` from
`AuditLogEventType` and a JSON `extra_data`. About a hundred call sites in
`zerver/actions/` create rows.

**Decision.**

- New `AuditLogEventType` values `API_TOKEN_CREATED`, `API_TOKEN_APPROVED`,
  `API_TOKEN_ACCESS_CHANGED`, `API_TOKEN_ROTATED` (manual only) and
  `API_TOKEN_REVOKED`. `extra_data` carries a self-contained snapshot (token
  id, kind, name, scopes, channel ids, expiry, hook host, requester and
  approver ids, old/new values, revocation reason) and never a secret or
  hash, so the row answers SC-006 after the token row is gone (FR-060).
- For FR-061, the auth wrapper runs the view inside
  `with acting_api_token(token_id):`, a context manager around a
  `ContextVar` in `zerver/lib/api_tokens.py`. `RealmAuditLog`'s manager adds
  `extra_data["api_token_id"]` in `create` and `bulk_create` when it is set.
  `acting_user` stays the token's user.

**Rationale.** Annotating a hundred call sites by hand is not reviewable and
would miss new ones. The context variable is used only to annotate, never to
decide access; its failure mode is a missing annotation, and the `with`
block bounds it to exactly the view call. `ContextVar` is already used in
`zerver/lib/export.py` and `zerver/lib/import_realm.py`.

**Alternatives considered.** A new nullable column on `RealmAuditLog`:
cleaner to query, but a schema change on one of the largest tables for a
value `extra_data` can hold; can be revisited. Not attributing at all (the
PRD): rejected in the spec.

---

## R10. Activity view and usage sampling

**Decision.** A `ApiTokenActivity` table holds lifecycle entries (also
mirrored to `RealmAuditLog` where FR-060 requires) and sampled usage. Usage
sampling happens in the auth wrapper after a successful scope check:
`cache.add` on a key of (token id, view name, hour); only when the key was
newly added is an event put on the existing deferred-work queue to insert
one row with the view name and client address. `last_used` is updated the
same way at most once a minute. The request path therefore pays one
memcached call (SC-012).

**Alternatives considered.** Writing a row per request: too costly.
Reusing `UserActivity`: it is keyed by user and client, not token, and has
no address.

---

## R11. API shape, sessions-only actions, and live updates

**Findings.** `v1_api_and_json_patterns` in `zproject/urls.py` is mounted at
both `/api/v1/` and `/json/`. Routes added outside that list under `json/`
(for example `json/fetch_api_key`) are reachable only with a session,
because `rest_dispatch` refuses `/json` requests that carry no authenticated
session. Unauthenticated endpoints such as `api_fetch_api_key` are plain
`path()` views with their own rate limiting.

**Decision.**

- Token management: `rest_path` routes in `v1_api_and_json_patterns`, no
  `token_scope` flag (so never callable with a token), restricted to human
  users. Usable from the web app and with the Full access key.
- Connect, Ask an administrator, Approve, Decline and the approver's request
  list: `json/`-only routes, so they require a signed-in session and CSRF
  token (FR-032).
- App-facing request endpoints (create, poll, update): unauthenticated
  `path()` views under `api/v1/app_connections/`, organization taken from
  the subdomain, rate limited by IP with new rate-limit domains. Poll and
  update send the poll secret in the request body, never in the URL.
  Unknown id and wrong secret return the same error (FR-024).
- Upgrade requests use the same create endpoint with HTTP basic auth using
  the connection's own token, on a route flagged `token_self` (FR-039).
- Connection screen: a server-rendered page at `/connect/<request_id>`
  behind `zulip_login_required` (which already returns the person to the
  page after sign-in), Jinja2 with autoescaping, with a small portico
  TypeScript module posting to the `json/` routes.
- New events `api_token` (add/update/remove) and `app_connection_request`
  (add/update/remove) keep the settings panels live; recipients are the
  token's user, requester, bot owner, administrators, and approvers
  respectively. They never contain a secret.

Details are in [contracts/rest-api.md](./contracts/rest-api.md) and
[contracts/events.md](./contracts/events.md).

---

## R12. Organization and server settings

**Findings.** Group-valued realm permissions are foreign keys on `Realm`
registered in `Realm.REALM_PERMISSION_GROUP_SETTINGS`, added with the
three-migration pattern used for `can_create_bots_group` (add nullable,
backfill, make non-null). Server switches live in
`zproject/default_settings.py`.

**Decision.**

- `Realm.can_create_api_tokens_group`: default `role:members`; guests are
  refused in code whatever the group contains (FR-001).
- `Realm.can_approve_app_connections_group`: default `role:administrators`;
  editable by owners only (FR-047).
- `Realm.max_api_token_lifetime_days`: nullable; allowed values none, 30,
  90, 180, 365. Lowering it shortens existing tokens in the same
  transaction, writes one audit row per shortened token, and the
  `PATCH /realm` response reports the count (FR-046, US5 scenario 8).
- `settings.API_TOKENS_ENABLED = True`. When false: token authentication
  fails as an invalid key, management and connection endpoints and the
  settings panels are absent, scheduled work is skipped; nothing is deleted
  (FR-048).
- Rate-limit domains added to `DEFAULT_RATE_LIMITING_RULES`:
  `app_connection_request_create_by_ip`, `app_connection_request_poll_by_ip`,
  `app_connection_ask_admin_by_user`, `rotation_hook_test_by_user`.
  Token API requests use the existing `api_by_user` bucket of the token's
  user (FR-011).

---

## R13. Text supplied by apps and users

**Decision.** Names are validated on input (1–60 characters after trimming,
no control characters or newlines). They are rendered:

- in web templates through Handlebars/Jinja2 escaping, never `{{{ }}}` or
  `|safe`;
- in Notification Bot messages inside a Markdown code span whose backtick
  fence is longer than any backtick run in the name, which prevents
  mentions, links and formatting from being interpreted;
- in emails through the autoescaped HTML template and as-is in the text
  part.

A shared helper `markdown_literal()` is added next to the notification code
and covered by tests using names that contain mentions, links, backticks and
HTML (FR-065).

---

## R14. Measurement (FR-066)

**Decision.** `LoggingCountStat`s in `analytics/lib/counts.py`:
`api_tokens_created::day` (`RealmCount`), `api_requests_by_credential::day`
(`RealmCount`, subgroups `scoped_token` and `full_access_key`, incremented
in batches by the existing user-activity worker rather than per request),
and `rotation_hook_deliveries::day` (`RealmCount`, subgroups `success` and
`failure`). Approval rate and time to approval are computed from the
`API_TOKEN_APPROVED` audit rows and request timestamps.

---

## R15. Version references

The specification's input mentions "Zulip Server 12.0-beta1". This
repository is at `14.0-dev` (`version.py`), and the first heading in
`api_docs/changelog.md` is "Changes in Zulip 14.0". API documentation
therefore uses `New in Zulip 14.0 (feature level ZF-XXXXXX)` with a file
from `tools/create-api-changelog`, as `.claude/rules/api-changelog.md`
requires. The release naming in the PRD should be corrected by its owner.

---

## Decisions to confirm with maintainers

These were made without anyone to ask and have the widest consequences:

1. Explicit `channel_limit` arguments plus a route allowlist (R5), instead of
   request-scoped state.
2. Channel-limited event queues do not receive reaction, submessage or flag
   events in this release (R6).
3. Rotation commits only after the hook accepted the new secret, with a
   pending-hash state (R3).
4. Smokescreen's existing allow lists are the operator's allowance for
   internal hook destinations, with an in-process pinned-address check when
   no proxy is configured (R7), and the residual risk noted there.
5. Token attribution in `RealmAuditLog.extra_data` through a `ContextVar`
   (R9).
6. Message flags (read, starred) are placed under `messages:read`; drafts,
   saved snippets, user settings, presence updates and bot management are
   not available to tokens at all (scope catalog).
7. The repository's own guidance asks for maintainer discussion before
   security-sensitive work, migrations and API additions; this plan is the
   proposal for that discussion and implementation should not be merged
   without it.
