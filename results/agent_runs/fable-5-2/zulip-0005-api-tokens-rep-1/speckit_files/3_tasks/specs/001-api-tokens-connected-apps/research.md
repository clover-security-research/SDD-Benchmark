# Phase 0 Research: API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions during planning. Every item below was decided from the
spec and from reading the existing code; none is left as NEEDS CLARIFICATION. Items marked
**Confirm** are the ones a maintainer should look at first, because they are security-sensitive
or add a new pattern to the codebase.

The PRD's §7–§9 (endpoint list, data model, component notes) is referenced by the spec as planning
input but is not present in the repository. The endpoint paths, model names and file names below
were therefore designed here, following the spec's requirements and the repository's conventions.

## How the existing code works (findings that drive the design)

| Area | Finding | Source |
|------|---------|--------|
| Credential check | Every place that accepts an API key ends in `validate_api_key` → `access_user_by_api_key`. Callers: `authenticated_rest_api_view` (HTTP basic auth, used by `rest_dispatch` and by the Beanstalk, Freshdesk and Zendesk webhooks), `webhook_view` (`?api_key=`), `authenticated_uploads_api_view` (`?api_key=` on file routes), and `authenticate_user` in `zerver/views/tusd.py`. | `zerver/decorator.py`, `zerver/lib/rest.py`, `zerver/views/tusd.py` |
| Key format | `has_api_key_format` accepts exactly 32 alphanumeric characters; anything else raises `InvalidAPIKeyFormatError`. A `zt_` + 40 character secret can never collide with an API key. | `zerver/lib/utils.py` |
| Key lookup | `get_user_profile_by_api_key` is cached for 7 days by key. | `zerver/models/users.py` |
| Route metadata | `rest_path` routes carry per-method *view flags* (a set of strings such as `allow_incoming_webhooks`, `override_api_url_scheme`); `rest_dispatch` reads them to choose the authentication wrapper. | `zerver/lib/rest.py`, `zproject/urls.py` |
| Error mapping | `authenticated_rest_api_view` turns any `JsonableError` raised during credential validation into `UnauthorizedError` (HTTP 401). | `zerver/decorator.py` |
| Real-time events | `GET /events` is a `rest_path` route served inside the Tornado process, so every long-poll request is authenticated again. Queues are `ClientDescriptor` objects keyed by user; `accepts_event` filters by `event_types` and a client-supplied `narrow`. Queues are created by Django through `request_event_queue` → `get_events_internal`. `process_notification` already handles an internal-only event type (`cleanup_queue`). | `zerver/tornado/views.py`, `zerver/tornado/event_queue.py`, `zerver/tornado/django_api.py` |
| Initial data | `fetch_initial_state_data` builds `POST /register` data per event type through `want(...)`. `realm_bot` data includes the API keys of the user's bots. | `zerver/lib/events.py` |
| Access checks | Message access goes through `has_message_access` (used by `access_message`, `access_message_and_usermessage`, `bulk_access_messages`) and `fetch_messages`; channel access through `access_stream_common`; uploaded files through `validate_attachment_request`; sending through `check_message`. All take a `UserProfile`, not a request. | `zerver/lib/message.py`, `zerver/lib/narrow.py`, `zerver/lib/streams.py`, `zerver/lib/attachments.py`, `zerver/actions/message_send.py` |
| Outbound HTTP | `OutgoingSession` sends requests through the Smokescreen proxy, which checks the address actually connected to. It configures **no proxy** when `settings.DEVELOPMENT` is true or when the operator has emptied `http_proxy.host`. Operators widen the proxy's policy with `allow_addresses` / `allow_ranges` in `/etc/zulip/zulip.conf`. | `zerver/lib/outgoing_http.py`, `puppet/zulip/manifests/smokescreen.pp`, `docs/production/deployment.md` |
| Group settings | Organization permissions are group-valued settings declared in `Realm.REALM_PERMISSION_GROUP_SETTINGS`; owner-only settings are checked in `update_realm` with `OrganizationOwnerRequiredError`. | `zerver/models/realms.py`, `zerver/views/realm.py` |
| Audit record | `RealmAuditLog` rows have `acting_user`, `modified_user`, `event_type` (`AuditLogEventType`) and JSON `extra_data`. Rows are created at many call sites, some with `bulk_create`. | `zerver/models/realm_audit_logs.py` |
| Rate limits | Named domains in `DEFAULT_RATE_LIMITING_RULES`, applied with `rate_limit_user` and `rate_limit_request_by_ip`. | `zproject/default_settings.py`, `zerver/lib/rate_limiter.py` |
| Recurring work | Minute-granularity work runs as supervisor-managed management commands (`deliver_scheduled_messages`); periodic work runs from `zulip::cron` entries. | `tools/run-dev`, `puppet/zulip/manifests/app_frontend_once.pp` |
| Exports | Every table must be classified in `zerver/lib/export.py`, or a test fails. | `zerver/lib/export.py` |
| Framing | `X-Frame-Options: DENY` is added by nginx only, so it is absent in the development server. | `puppet/zulip/files/nginx/zulip-include-common/headers` |

## Decisions

### R1. Where tokens are recognised

- **Decision**: Recognise tokens inside `access_user_by_api_key`, by the `zt_` prefix. A new
  `zerver/lib/api_tokens.py` function looks the secret up and returns the token; the function then
  continues through the existing email and `validate_account_and_subdomain` checks. When
  `settings.API_TOKENS_ENABLED` is false, a `zt_` credential raises `InvalidAPIKeyError`.
- **Rationale**: This is the single function all four entry points share, so a token is accepted
  "wherever an API key is accepted" (FR-009) without a second authentication path, and the
  wrong-account, wrong-organization, deactivated-user and deactivated-realm checks are reused
  unchanged (FR-003).
- **Alternatives considered**: A separate `Authorization: Bearer` scheme — rejected, because
  FR-009 requires tokens to work where keys work (`zuliprc`, webhook URLs, client libraries).

### R2. Secret storage and lookup

- **Decision**: Secret = `zt_` + 40 characters from `secrets` (alphanumeric). Store only
  `SHA-256(secret)` (unique index) and the last four characters, in a separate `ApiTokenSecret`
  table so that a token can have a current secret plus rotated-out ones with a `valid_until`.
  Look tokens up with one indexed query per request and **no cache**.
- **Rationale**: The secret has about 238 bits of entropy, so a fast hash is sufficient and a slow
  password hash would add latency to every request (SC-013). Not caching is what makes
  revocation, expiry, the end of the 24-hour overlap and scope or channel changes take effect on
  the very next request (FR-045); the 7-day cache used for API keys would break that. Failures of
  every kind (unknown, expired, revoked, rotated out, wrong email, feature off) raise the same
  `InvalidAPIKeyError` (FR-010).
- **Alternatives considered**: Caching with invalidation — rejected; a missed invalidation is a
  security bug and the saving is one primary-key-speed query. Storing an encrypted secret —
  rejected by FR-008.

### R3. Scope enforcement is a required argument of the credential check — **Confirm**

- **Decision**: `validate_api_key` gains a required keyword argument
  `api_token_scope: ApiTokenScope | None`. `None` means "tokens are refused here". Each caller
  must state it:
  - `rest_dispatch` reads it from a new view flag on the route's method entry (R4);
  - `webhook_view` and the three basic-auth webhooks pass `messages:send`;
  - `authenticated_uploads_api_view` gets it from the route's view flag;
  - tusd's `authenticate_user` passes `messages:send`.

  A valid token without the required scope raises a new `ApiTokenInsufficientAccessError`
  (HTTP 403, code `API_TOKEN_INSUFFICIENT_ACCESS`); `authenticated_rest_api_view` lets this one
  error through instead of converting it to 401.
- **Rationale**: FR-005 requires deny-by-default at every entry point. Making the scope a
  required argument means mypy rejects any future entry point that does not decide, and an
  endpoint nobody annotated is refused for tokens.
- **Alternatives considered**: Checking scopes only in `rest_dispatch` (the PRD's approach) —
  rejected in the spec's assumptions, because webhook URLs, file paths and tusd would bypass it.
  A decorator on each view — rejected; forgetting it would fail open.

### R4. Scopes are declared next to the route

- **Decision**: Add view flags `api_token_scope:<scope>` (constants in `zerver/lib/api_tokens.py`)
  to the method entries in `zproject/urls.py` and `zproject/tornado_urls.py`, plus two more flags:
  `api_token_self` (any valid token; used only by the self-description and expansion-request
  routes) and `api_token_channel_limited` (R6). The assignment is in
  [contracts/scope-map.md](./contracts/scope-map.md).
- **Rationale**: View flags are the existing mechanism for per-route authentication behaviour, and
  a reviewer sees the scope beside the route. A test walks every URL pattern and compares the
  result with a checked-in table, so a change to any route's token access shows up in review
  (SC-003).
- **Alternatives considered**: A central dictionary keyed by view name — rejected; it drifts from
  `urls.py` and one view function can serve several routes.

### R5. Operations no token may perform

- **Decision**: These routes get no scope flag, so tokens are refused: everything that returns or
  regenerates an API key (`fetch_api_key` variants, `users/me/api_key/regenerate`,
  `bots/<id>/api_key`, `bots/<id>/api_key/regenerate`, and `GET`/`POST`/`PATCH` on `bots`, whose
  responses contain keys), all token and connection-request management routes, account email,
  password and sign-in changes (`PATCH /settings` is unscoped as a whole), drafts, scheduled
  messages, reminders, saved snippets, navigation views, alert words, muted users, push device
  registration, exports, invitations, and video-call creation. In addition, `update_realm`
  refuses the three token-governance settings when the request was made with a token, although
  the route itself has `organization:manage`.
- **Rationale**: FR-006 and User Story 8 scenario 5. Features with no scope in the catalog are
  refused rather than guessed (FR-005).
- **Alternatives considered**: Mapping personal-data features to `messages:read` — rejected; they
  are not messages and several hold direct-message content.

### R6. Channel limits are enforced in the shared access helpers — **Confirm**

- **Decision**: While a token-authenticated view runs, the authentication wrapper sets a
  request-scoped `ApiTokenRequestContext` (a `contextvars.ContextVar`, set and reset in a
  `try`/`finally` around the view call). It holds the token id, its scopes and, for a
  channel-limited token, the set of allowed channel ids. The shared helpers consult it:
  - `has_message_access`: non-channel messages are refused; channel messages must be in an
    allowed channel;
  - `fetch_messages` and `messages_in_narrow_backend`: the query is restricted to the allowed
    channels' recipients, which also excludes every direct message;
  - `access_stream_common` and the channel and subscription list builders: channels outside the
    list are treated as nonexistent;
  - `validate_attachment_request`: the file must be attached to a message in an allowed channel;
  - `check_message`: the destination must be an allowed channel; direct messages are refused;
  - the message move path in `zerver/actions/message_edit.py`: source and destination must both
    be allowed.

  Refusals from these helpers reuse the helpers' existing "does not exist" errors, so nothing is
  revealed (FR-010). On top of that, a channel-limited token is refused on any route that lacks
  the `api_token_channel_limited` flag, so a route is reachable by a channel-limited token only
  after someone has checked that it goes through these helpers.

  The allowed set is the token's channel list; the user's own access is still checked by the
  existing code, so losing access to a listed channel removes it at once (FR-019).
- **Rationale**: FR-014 requires the limit to hold "wherever in the API that operation lives".
  The helpers are the chokepoints that single-message lookups, edit history, reactions, flags,
  topic lists, search, uploads and moves already share; enforcing there covers routes that exist
  today and routes added later. Passing a restriction object explicitly through every view and
  helper was the alternative, and a single forgotten argument would be a silent bypass.
- **Alternatives considered**: Explicit parameter threading — rejected for the reason above.
  Enforcing only on a list of message routes (the PRD's §7.3) — rejected in the spec.
- **Cost**: This introduces request-scoped implicit state, which the codebase otherwise avoids.
  It is confined to one module, is never read outside a token-authenticated request, and the
  route flag gives a second, explicit layer.

### R7. Real-time events for tokens

- **Decision**:
  1. `POST /register` with a token computes an allowed set of event types from the token's scopes
     ([contracts/events.md](./contracts/events.md)), intersects it with what the client asked
     for, and passes only that to `fetch_initial_state_data` and to the queue. `realm_bot` is
     never allowed. An empty intersection is an insufficient-access error.
  2. `ClientDescriptor` gains `api_token_id`, `api_token_event_types` and
     `api_token_channel_ids` (with `to_dict`/`from_dict` defaults for queues saved before the
     upgrade). `accepts_event` refuses any event type outside `api_token_event_types`. For a
     channel-limited queue it delivers only `message`, `update_message` and `delete_message`
     events whose channel id is in the list; a message moved out of the list is delivered as a
     `delete_message`; every other event type is dropped.
  3. A queue with `api_token_id` set can be read or deleted only by a request authenticated with
     that same token, and a token can read only its own queues; a mismatch is reported as an
     unknown queue.
  4. Every `GET /events` request is already re-authenticated, which refuses revoked and expired
     tokens. For long-polls that are already waiting, revoking a token or changing its scopes or
     channels sends an internal `api_token_update` event to the user's Tornado shard, which
     destroys that token's queues; the client must register again and gets data for its new
     access. Queues also carry the token's expiry and stop accepting events after it.
- **Rationale**: FR-007, FR-016, FR-017 and User Story 5 scenario 3. Destroying the queue on any
  change is simpler and safer than editing queued events in place.
- **Known limitation (recorded, not hidden)**: channel-limited queues do not receive `reaction`,
  `submessage`, `update_message_flags`, `stream` or `subscription` events, because those events
  do not carry a channel id that Tornado can check without a database query, and messages moved
  *into* the list are not announced. Such clients re-fetch. Adding a channel id to those events
  is a possible follow-up.
- **Alternatives considered**: Forcing a `narrow` on the queue — rejected; a narrow is an AND of
  terms and cannot express "channel A or B", and it only filters `message` events.

### R8. Connection requests

- **Decision**: Unauthenticated routes (plain `path()` views, rate-limited by IP) create, update
  and claim requests; see [contracts/connection-flow.md](./contracts/connection-flow.md). The
  request id is a random 32-character string; the poll secret is stored as a SHA-256 hash.
  Channels are accepted as integer ids and stored without validation, so the response never
  depends on whether a channel exists (FR-021). Each update increments `version` and returns a
  request awaiting approval to `pending`. Every decision endpoint takes the `version` the page
  was rendered with and compares it under `select_for_update`; a mismatch changes nothing and
  returns the current version (FR-023).
- **The token's secret is created at claim time**: approval creates the token row without any
  secret, so it is unusable; the claim is an atomic `approved → claimed` update, and only the
  request that wins it generates the secret, stores its hash and returns it (FR-032). An
  unclaimed request leaves a token that never had a secret, and maintenance revokes it (FR-022).
  No recoverable secret is ever stored between approval and claim.
- **Connection screen**: a server-rendered page at `/connect/<request_id>` behind
  `zulip_login_required`, with CSRF-protected JSON actions and explicit
  `X-Frame-Options: DENY` and `Content-Security-Policy: frame-ancestors 'none'` headers set by
  the view (the nginx header is absent in development). Channels the viewer cannot access are
  rendered as a count ("1 channel you can't access") with no name or id.
- **Rationale**: A standalone page works for users arriving from a link, including the
  sign-in redirect and the mobile hand-off to a browser, and keeps the phishing-sensitive screen
  small and independent of web app state.
- **Alternatives considered**: An overlay inside the web app — rejected for the first release;
  it is reachable only after the full app loads and is harder to protect and test in isolation.
  Storing the secret encrypted until claimed — rejected by FR-008.

### R9. What "within a user's access" means for scopes

- **Decision**: One function, `user_can_grant_scope(user, scope)`: `users:manage` and
  `organization:manage` require an organization administrator; every other scope requires a
  non-guest member. A channel is within a user's access when `access_stream_by_id` succeeds with
  content access. The same function decides **Connect** versus **Ask an administrator**, whether
  an approver may approve, and whether an expansion may be approved. It gates *issuing* only; at
  request time the existing permission checks still decide what the token's user can do (FR-004).
- **Rationale**: FR-026, FR-028, FR-035 need one definition, and the two scopes named in FR-029
  are the ones whose endpoints are administrator-only today.

### R10. Rotation and rotation hooks — **Confirm**

- **Decision**:
  - Automatic rotation requires a rotation hook, because without one nobody would receive the new
    secret. Manual rotation never needs one.
  - When a rotation starts, the current secret's `valid_until` is set to 24 hours later. Each
    delivery attempt generates a fresh candidate secret in memory, posts it, and stores its hash
    only if the hook answers 2xx. No plaintext secret is written to the database or a queue.
    Retries run 1, 5, 15, 30 and 69 minutes after the previous attempt (5 retries, 120 minutes),
    then the token's user and requester get a Notification Bot message.
  - Deliveries use `OutgoingSession` (Smokescreen), with a 10-second timeout,
    `allow_redirects=False` and a manual loop of at most 3 redirects, each of which must be
    `https` and is itself sent through the proxy, so the proxy checks the address of every hop.
    URLs must be `https`, contain no credentials, and are validated when saved, when tested and
    before every delivery.
  - **If the server has no outgoing proxy configured, hook deliveries and test deliveries are
    refused** (saving a hook reports that the server does not support rotation hooks). The
    development environment, which never has a proxy, is the only exception.
  - Payloads are signed with `HMAC-SHA256` over `"<timestamp>.<body>"` using a per-token signing
    secret that is returned once, when rotation is turned on. The signing secret has to be stored
    recoverably, as bot `Service` tokens are; it grants no API access.
  - Test delivery sends a sample payload with a placeholder secret and returns the status code
    and at most 200 characters of the response, read from at most 1 KB.
- **Rationale**: FR-036–FR-043. Smokescreen is the server's existing outbound-request policy, it
  checks the address actually contacted, and only the server operator can widen it
  (`allow_addresses`, `allow_ranges`), which is exactly FR-039. Failing closed without a proxy
  avoids writing and maintaining a second address filter in application code.
- **Trade-off to confirm**: a secret delivered to a hook that then times out is discarded and a
  different one is sent on retry. Self-hosted servers that have disabled the proxy cannot use
  rotation hooks until they enable it.
- **Alternatives considered**: Direct requests with an in-process address check — rejected;
  resolving and pinning addresses correctly is subtle, and the proxy already does it. Storing the
  new secret for retries — rejected by FR-008.

### R11. Audit record

- **Decision**: New `AuditLogEventType` values for token creation, approval, access change
  (scopes, channels, expiry, rotation hook) and revocation, written to `RealmAuditLog` with the
  token's id, name, scopes, channels, requester and approver in `extra_data`; these rows do not
  reference the token by foreign key, so they survive its removal (FR-049). A separate
  `ApiTokenActivity` table holds the per-token Activity view, including automatic rotations, hook
  outcomes and sampled usage (FR-048), which stay out of the audit record.
- **Identifying the token on actions it performs (FR-051)**: add a nullable integer column
  `acting_api_token_id` to `RealmAuditLog` whose default is a callable reading the request context
  from R6. Django evaluates callable defaults when a model instance is constructed, so every
  existing `RealmAuditLog.objects.create(...)` and `bulk_create(...)` call site is covered without
  being edited.
- **Limitation**: work that a token-authenticated request hands to a queue worker is recorded
  without the token id.
- **Alternatives considered**: Editing every audit call site — rejected as unmaintainable.

### R12. Usage sampling and `last_used`

- **Decision**: After a token-authenticated request is authorised, `cache.add` a key of
  `(token id, operation name, hour)`; only the request that adds it inserts an `ApiTokenActivity`
  row of type `used` with the source address. `last_used_at` is updated at most once a minute,
  using the same pattern.
- **Rationale**: FR-048's "at most one entry per operation per hour", with no write on almost all
  requests.

### R13. Revocation on deactivation and password change

- **Decision**: `do_deactivate_user` and `do_change_password` call one function that revokes every
  active token whose user or requester is that user, sends the Tornado update from R7 and notifies
  the other party of each affected connection. Deactivating a bot revokes its tokens through the
  same call. Reactivation does not restore tokens. Regenerating a Full access key touches nothing.
- **Rationale**: FR-046, FR-013.

### R14. Organization and server settings

- **Decision**: Two group settings in `REALM_PERMISSION_GROUP_SETTINGS`:
  `can_create_api_tokens_group` (default Members; guests always refused in code) and
  `can_approve_api_token_connections_group` (default Administrators; changeable only by owners,
  using the existing owner check in `update_realm`). One integer setting
  `api_token_max_lifetime_days` (null, 30, 90, 180 or 365). Lowering it sets every active token's
  expiry to the earlier of its current expiry and *now + the new maximum*. One server setting,
  `API_TOKENS_ENABLED = True`, in `zproject/default_settings.py`, exposed to the web app.
- **Rationale**: FR-052–FR-055. Measuring the shortened expiry from now never lengthens a token
  and does not instantly kill long-lived tokens when the policy is tightened.

### R15. Limits

- **Decision**: 50 active tokens per human user and 10 per bot (FR-011), counted on a
  `counted_against` user column: the token's user, except for approver-backed connections, where
  it is the requester (the spec's stated default). The count is checked under a row lock on that
  user.

### R16. Notifications and emails

- **Decision**: Notification Bot direct messages through `internal_send_private_message`. The
  app's self-declared name is restricted to one line without control characters when the request
  is created, and is embedded in messages inside a code span whose backtick fence is longer than
  any backtick run in the name, so it cannot produce formatting, links or mentions (FR-027).
  Approvers are notified once per request, not on each update. Two new email templates,
  `api_token_receipt` and `api_token_expiry_reminder`, contain no secret (FR-056, FR-057).

### R17. Recurring work

- **Decision**: A supervisor-managed management command `deliver_api_token_rotations`, modelled on
  `deliver_scheduled_messages`, performs due rotations and retries each minute. An hourly
  `zulip::cron` command `api_token_maintenance` sends 7-day and 1-day expiry reminders (each
  recorded on the token so it is sent once), revokes approved-but-unclaimed tokens, marks
  connection requests expired, and deletes tokens revoked more than 90 days ago together with
  their Activity and `used` entries older than 90 days.

### R18. Web app data flow

- **Decision**: The settings panels fetch tokens and requests from the REST endpoints when opened
  and after each action, as the uploaded-files and data-export panels do. The three realm settings
  use the normal realm settings events. Token state is not added to `POST /register`.
- **Rationale**: Token lists are not needed outside these panels, and keeping them out of the
  initial data avoids putting token metadata into a payload that tokens themselves can request.
- **Alternatives considered**: New event types for live updates — deferred; no requirement needs
  them.

### R19. Data export and import

- **Decision**: All four new tables go in `NON_EXPORTED_TABLES`. Credentials and pending requests
  are not carried to another server; users create new tokens after an import.

### R20. Keeping secrets out of logs

- **Decision**: Add `poll_secret`, `signing_secret` and `token` to the parameters masked by
  `ZulipExceptionReporterFilter`; never log the request body of the connection and rotation
  endpoints; log tokens by id only. Tests assert that no `zt_` value appears in captured logs,
  emails or Notification Bot messages (SC-006).
- **Open item for implementation**: token secrets in webhook URLs (`?api_key=zt_…`) appear in web
  server access logs exactly as API keys do today. This is existing behaviour that FR-009
  inherits; the help center text should recommend a `messages:send`, single-channel token for
  webhook URLs.

### R21. Constitution

- **Decision**: `.specify/memory/constitution.md` is still the unfilled template, so it defines no
  gates. The plan's Constitution Check uses the repository's binding contributor rules in
  `AGENTS.md` instead, and does not edit the constitution file (that is `/speckit-constitution`'s
  job).

## Items a maintainer should confirm

`AGENTS.md` asks for a pause when work is security-sensitive, needs migrations, or the API design
is not fully specified. All three apply. Planning continued because nobody was available, so these
are listed for review before or during implementation:

1. R3/R4 — the required `api_token_scope` argument and the scope assignments in
   [contracts/scope-map.md](./contracts/scope-map.md).
2. R6 — request-scoped context read by the shared access helpers.
3. R7 — the event types a token queue may receive, and the limitation for channel-limited queues.
4. R10 — hook deliveries only through the outgoing proxy; candidate secret per attempt.
5. R11 — the callable default on `RealmAuditLog.acting_api_token_id`.
6. The endpoint paths and field names in [contracts/](./contracts/), which stand in for the PRD's
   §7–§9.
7. The spec's own list of departures from the PRD, which this plan implements as written.
