# Research: API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout. Each decision names the code it depends on. Items marked **Confirm** are choices the maintainers or product lead should check; none blocks task generation.

## What the code does today

| Fact | Where | Consequence |
|---|---|---|
| All API-key authentication reaches `validate_api_key`, from five callers: `authenticated_rest_api_view`, `authenticated_uploads_api_view`, `webhook_view`, the basic-auth webhooks (Beanstalk, Freshdesk, Zendesk) and tusd's `authenticate_user` | `zerver/decorator.py`, `zerver/views/tusd.py` | One place can authenticate tokens and refuse by default. `rest_dispatch` alone would miss three callers. |
| tusd's `authenticate_user` swallows `JsonableError` and falls back to the session | `zerver/views/tusd.py` | A refused token must not fall through to a session cookie. |
| `/api` basic-auth failures become `UnauthorizedError`, whose code is `UNAUTHORIZED`; webhook URLs return `INVALID_API_KEY` | `authenticated_rest_api_view` | Conflicts with FR-007 as written; see R3. |
| Event queues are owned by user ID only | `access_client_descriptor` in `zerver/tornado/event_queue.py` | Any credential of a user can read any of that user's queues. |
| The event `narrow` is applied only to `message` events | `ClientDescriptor.accepts_event` | It cannot implement channel limits. |
| `reaction`, `submessage` and most `update_message_flags` events carry no channel ID | `zerver/lib/event_types.py` | Tornado cannot decide whether a limited token may see them without more data. |
| Any message-receiving queue makes `receiver_is_off_zulip` return false | `zerver/tornado/event_queue.py` | A connected app would silence its user's mobile and email notifications. |
| `realm_bot` data and `GET /bots` contain bot API keys | `bot_dict_fields`, `get_bots_backend` | Must never be available to tokens (FR-014). |
| `GET /streams/{id}/email_address` returns an address that can post to the channel | `get_stream_email_address` | It is a credential that would outlive the token. |
| The owner of a file can always read it, and posting a link to a file one can read shares it | `validate_attachment_request`, `do_claim_attachments` | A limited token could post a link to a private file in an allowed channel, then download it. |
| `do_update_message_flags` updates existing `UserMessage` rows without an access check | `zerver/actions/message_flags.py` | It needs an explicit channel filter. |
| nginx logs `$request` and `$http_referer`, including `?api_key=…`; Sentry runs with `send_default_pii=True` | `puppet/zulip/templates/nginx.conf.template.erb`, `zproject/sentry.py` | Both violate FR-008 unless redacted. |
| `RealmAuditLog` rows are created at many call sites | `zerver/actions/*` | Passing a token through each one is error-prone. |
| `retry_event` retries immediately, up to three times | `zerver/lib/queue.py` | Unsuitable for a two-hour retry schedule. |

## Decisions

### R1. Token storage

- **Decision**: `ApiToken` holds metadata. `ApiTokenSecret` holds one row per currently or previously valid secret, storing only its SHA-256 digest (unique), last four characters and `valid_until`. Secrets are `zt_` plus 40 characters chosen with `secrets.choice` from base62.
- **Rationale**: The secret has about 238 bits of entropy, so a fast unsalted digest is safe and can be looked up through a unique index. A separate table makes "at most two valid secrets" and rotation simple.
- **Alternatives**: A password hash (needless cost on every request, and not indexable). Current and previous columns on `ApiToken` (two unique indexes and an `OR` lookup).

### R2. No cache for token state

- **Decision**: Every token request reads the secret, token and channel list from PostgreSQL. The user profile still comes from the existing `get_user_profile_by_id` cache, which is flushed on every change.
- **Rationale**: FR-009 allows no delay. Indexed reads add about a millisecond, small next to typical request time (SC-010). Full access keys take the existing path; the `zt_` prefix decides which path runs, before any query.
- **Alternatives**: Memcached with invalidation. A fill racing with a revocation could restore a revoked token.

### R3. Authentication errors

- **Decision**: Any `zt_` credential that is unknown, malformed, expired, revoked, rotated out, used with the wrong email, or whose user is deactivated or a guest, gets one identical response on every route: HTTP 401, code `INVALID_API_KEY`, message "Invalid API key". Basic-auth routes keep the `WWW-Authenticate` header. The same applies when the feature is off. Behavior for other keys is unchanged.
- **Rationale**: A caller cannot tell a dead token from one that never existed. Changing the code returned for ordinary wrong keys on `/api` would violate FR-100.
- **Confirm**: An ordinary wrong key on `/api` still reports `UNAUTHORIZED`, so FR-007's comparison holds within `zt_` credentials, not across both key types.
- **Order**: Subdomain and realm-deactivated checks run after the token is found valid, as they do now.

### R4. Where scopes are enforced

- **Decision**: `validate_api_key` takes the name of the target view. For a token it looks that view up in a registry, `zerver/lib/api_token_scopes.py`, and refuses if there is no entry. Each entry states the acceptable scopes, the channel handling (`enforced`, `organization_wide` or `refuse_when_limited`) and optionally which request parameters are allowed or refused. Webhook views and tusd pass fixed policies requiring `messages:send`. The full table is in [contracts/scopes.md](./contracts/scopes.md).
- **Rationale**: A new endpoint is refused until someone classifies it. A new authentication caller that passes no policy refuses tokens. Parameter rules handle endpoints that do several things: `PATCH /users/{id}` can change a role but also an email address, and `PATCH /realm` can change login methods.
- **Details**: Parameters are checked in both the query string and the body, because `typed_endpoint` reads both. The check runs after `rest_dispatch` resolves the `method` override. Refusals are HTTP 403 with new code `API_TOKEN_ACCESS_DENIED`.
- **Alternatives**: A flag on each `rest_path` (scatters the policy, and does not cover webhooks or tusd). A decorator on views (forgetting it fails open unless a second check exists).

### R5. How channel limits reach the access checks

- **Decision**: `validate_api_key` stores an immutable `ApiTokenAccess` (token ID, user ID, scopes, channel IDs or `None`) in `RequestNotes` and in a `ContextVar`. `get_channel_limit(user_profile)` returns the limit only when the ID matches the token's user. Middleware clears the variable at the start and end of every request.
- **Where it is applied**:

  | Function | Protects |
  |---|---|
  | `has_message_access`, `bulk_access_stream_messages_query` | Lookup by ID, history, reactions, edits, deletes, submessages, read receipts |
  | `fetch_messages` | Fetching, search, `matches_narrow`, flags by narrow |
  | `check_basic_stream_access`, `can_access_stream_history` | Channel access by ID or name, moves, topics, subscribers |
  | `get_streams_for_user`, `gather_subscriptions_helper` | Channel lists |
  | `list_to_streams`, `create_channel` | Refuse creating channels |
  | `check_message` | Sending; refuses direct messages |
  | `do_update_message_flags` | Flags on existing `UserMessage` rows |
  | `validate_attachment_request` | Downloads, thumbnails, and claiming files in new or edited messages |
  | `visible_edit_history_for_message` | Hides other channels' IDs in move history |

- **Rationale**: These are the existing shared security checks, so all callers are covered. Matching on user ID keeps the limit from affecting checks about other people in the same request. Views marked `refuse_when_limited` cover endpoints that do not pass through these functions.
- **Alternatives**: An attribute on the `UserProfile` object is lost when code refetches the user, and fails open. A parameter through every function touches hundreds of signatures.
- **Risk**: Ambient state is unusual in this codebase. It is confined to one module with three accessors, and tests check that it does not leak between requests.

### R6. Real-time events

- **Decision**: Tornado enforces everything. `ClientDescriptor` gains `api_token_id`, `api_token_scopes`, `api_token_channel_ids` and `api_token_expires_at`, all defaulting to `None` when older saved queues are loaded.
  1. `access_client_descriptor` also requires the token ID to match. Session and Full access key queues both have `None`. Rotation keeps the ID, so queues survive it.
  2. One function, `limit_event_for_api_token`, runs inside `ClientDescriptor.add_event`, the only way into a queue. It drops, trims or passes each event using an allowlist. Unknown event types are dropped. See [contracts/events.md](./contracts/events.md).
  3. Each `GET /events` passes in the token's access as just read from the database. The descriptor is updated and its buffered events are filtered again before anything is returned.
  4. For requests already waiting, revoking or narrowing publishes an `api_token_update` notice on commit. It uses the same per-shard RabbitMQ queue as other events, so anything published after the revocation is processed after it.
  5. A timer ends the connection at expiry, and `add_event` also checks the time.
- **Registration**: `do_events_register` intersects `event_types` and `fetch_event_types` with the allowed categories, turning "all" into an explicit list, then filters the initial data by channel.
- **Missing channel IDs**: Senders add an internal `stream_id` to `reaction` and `submessage` events, removed before delivery. `update_message_flags` and other events with no channel are withheld from channel-limited tokens.
- **Moves**: When a message leaves the allowed channels, the token receives a `delete_message` event for the old channel. When one arrives from a channel that is not allowed, the event is dropped, since it would name the source; the message is visible on the next fetch.
- **Notifications**: Token queues are excluded from `receiver_is_off_zulip` and `missedmessage_hook`.
- **Alternatives**: Forcing a `narrow` covers only `message` events and can be omitted by the client.

### R7. Recording which token acted

- **Decision**: Add nullable `RealmAuditLog.acting_api_token`, with a callable default reading the `ContextVar` from R5.
- **Rationale**: A field default applies to `create()`, `save()` and `bulk_create()`, so every current and future call site is covered. It is `None` outside token requests.
- **Limit**: Audit rows written later by a queue worker are not attributed. No action open to tokens does this today; a test guards the known cases.
- **Showing it**: The web app has no audit log viewer, so the token's **Activity** view lists audit log actions made with that token.

### R8. Usage records

- **Decision**: `update_user_activity` adds the token ID, IP address and endpoint to its existing event. `UserActivityWorker` upserts hourly `ApiTokenUsage` rows and moves `ApiToken.last_used_at` forward.
- **Rationale**: Reuses the batching queue built for this traffic, with no new queue to deploy. The worker normally runs seconds behind, within the one-minute requirement. Endpoint is the view name or path, never the query string.

### R9. Rotation and expiry processing

- **Decision**: A new supervisor-run command, `process_api_tokens`, modeled on `deliver_scheduled_messages`, runs on one host. It rotates due tokens, makes delivery attempts, sends expiry reminders, and daily deletes usage rows older than 90 days. State lives in PostgreSQL. Work is claimed with `select_for_update(skip_locked=True)` and a short lease; no transaction is open during HTTP requests. A pool of eight threads prevents slow hooks from delaying others.
- **Retry schedule**: The first attempt, then five retries after 2, 5, 15, 35 and 60 minutes, about two hours in total (FR-073).
- **Rationale**: RabbitMQ workers here have no delayed retry, and secrets should not be placed in RabbitMQ.
- **Sequence**: The new secret becomes valid and the old one gets its 24-hour limit in one transaction, before the first attempt. The receiver can therefore use the new secret immediately.

### R10. Encrypting values that must be recoverable

- **Decision**: The signing secret and the undelivered new secret are encrypted with `nacl.secret.SecretBox`, using a key derived from Django's `SECRET_KEY` with a fixed purpose label. The pending secret is erased on success, final failure or revocation.
- **Rationale**: Both must be recovered to make deliveries. PyNaCl is already used in `zerver/lib/push_notifications.py`. A database dump alone reveals neither.
- **Consequence**: Changing `SECRET_KEY` makes them unreadable. Rotation then fails with a notification, and the user turns rotation on again.

### R11. Safe outgoing requests

- **Decision**: A new `OutgoingSession` subclass sends deliveries and tests. It accepts only `https`, always verifies certificates, disables automatic redirects and follows at most three itself. A redirect to another host needs that host listed in the new server setting `API_TOKEN_ROTATION_REDIRECT_HOSTS` (default empty).
- **Address checks**: Smokescreen checks the address it actually connects to, on every connection, so DNS changes cannot bypass it. Operators permit internal destinations through the existing `allow_addresses` and `allow_ranges`.
- **No proxy**: If the operator has disabled the proxy, production deliveries are refused with a clear reason. Development servers, which have no proxy, are exempt.
- **Time limit**: Each attempt, including redirects, has a 10-second total deadline. A `requests` timeout covers only individual reads, so the call is wrapped in the existing `unsafe_timeout` and the body read is capped at 10 KB.
- **Confirm**: `allow_addresses` applies to all of Zulip's outgoing requests, not only rotation. An operator who configures another vendor's proxy is responsible for its address rules. Both must be documented.
- **Alternatives**: Resolving and checking addresses in Python duplicates Smokescreen and is easy to get wrong.

### R12. Connection requests

- **Decision**: `POST`, `PATCH` and claim are plain unauthenticated views, like `api_fetch_api_key`, since `rest_dispatch` always requires authentication on `/api`. Request IDs are random 32-character strings. The polling secret is stored as a digest.
- **Versions**: Each app update increments `version`. Approval sends the version shown, and the server compares it under a row lock. Channel names are resolved to IDs when submitted, so a later rename cannot change what is approved.
- **Hidden channels**: Unknown channels are stored the same way as inaccessible ones. App responses never mention them, and viewers see "A channel you can't access".
- **Claim**: One transaction locks the request, rechecks eligibility and access, creates the token and its secret, and marks the request claimed. If the token's user no longer has the access, the request lapses and the requester is notified.
- **Additions**: The app proves possession by authenticating with its current token. Approval updates the token at once; there is no new secret.
- **Limits**: Approved but unclaimed requests count toward the token limit, so a claim cannot exceed it. Counting is done with the user row locked.

### R13. Who "has" a scope

- **Decision**: For approval, `users:manage` and `organization:manage` require an organization administrator. The other scopes require a non-guest. A channel requires current content access.
- **Rationale**: Matches the spec's example of a member needing approval for `users:manage`. It only decides who may approve; every action is still checked against the user's own permissions.
- **Consequence**: Members who can manage a user group still need approval to connect an app with `users:manage`. They can create a personal token with that scope, limited by their own permissions.

### R14. Scope assignments that needed judgment

- **Decision**:
  - `GET /users/me` and `/bot_storage` accept `messages:read` or `messages:send`, and `/users/me` also `users:read`. The official bot framework relies on them (FR-101).
  - Real-time registration needs `messages:read`, the only scope whose description includes real-time events.
  - Marking messages read or starred needs `messages:manage`, so that a read-only token changes nothing.
  - Scheduled messages, reminders and drafts are refused. A scheduled message would be sent after its token was revoked.
  - Creating or inviting users, exports, deactivating the organization, personal settings and all bot management are refused. None matches a scope description.
- **Confirm**: Product should review the refused list in [contracts/scopes.md](./contracts/scopes.md).

### R15. Web interface

- **Decision**: Settings panels in the web app, plus a `/connect/<request_id>` page that requires login and then opens the web app at `#connect-app/<request_id>`.
- **Rationale**: URL fragments are not sent to the server, so a normal path preserves the destination through every login method. The web app already has the components needed.
- **Updates**: An `api_tokens_changed` event tells open pages to refetch, like the existing `invites_changed`. It carries no token data. The connect screen also refetches every 10 seconds, because an unclaimed request has no known viewer to notify.

### R16. Password changes

- **Decision**: Revoke tokens in `do_change_password`, and make the `change_password` management command call it, since it currently calls `set_password` directly. The form path with `commit=False` revokes only when the password is saved.

### R17. Export, import and user deletion

- **Decision**: The new tables are not exported. `acting_api_token` and `uploaded_by_api_token` are removed from exported rows. `do_delete_user` keeps the user row, so token history survives; its IP addresses and names are scrubbed.

### R18. Product metrics

- **Decision**: A daily `LoggingCountStat`, `api_requests:credential:day`, counts requests by Full access key or scoped token, incremented in `UserActivityWorker` batches. The other FR-103 measures are computed from token events by a management command, `api_token_stats`.

### R19. Versions

- **Decision**: Document the API as new in Zulip 14.0, using `tools/create-api-changelog`.
- **Rationale**: `version.py` is `14.0-dev` at feature level 526, although the spec mentions Server 12.0-beta1. **Confirm** the release with the product lead.

## Remaining limits to document

- File links issued as temporary URLs stay usable for `SIGNED_ACCESS_TOKEN_VALIDITY_IN_SECONDS` (60 seconds) after revocation.
- Notification Bot's "topic was moved to…" message is ordinary content in the original channel, so it can name the new channel to a token that reads the original one.
- An administrator's token with `users:manage` can edit groups, including one used as the value of a token setting. It cannot change the setting itself.
- nginx's error log includes the whole request line, so an API key or token in a webhook URL can appear there when an upstream request fails. This is not new, and nginx cannot be configured to change it.

## Performance results (SC-010)

Measured on a development server, with 100 requests of each kind, interleaved, sent directly to Django. Values are medians in milliseconds.

| Request | Full access key | Token | Channel-limited token |
|---|---|---|---|
| `GET /users/me` | 8.3 | 10.0 | 11.2 |
| `GET /messages` (50) | 20.0 | 21.4 | 20.7 |
| `GET /users/me/subscriptions` | 17.2 | 18.6 | 18.2 |
| `GET /streams` | 14.9 | 17.0 | 15.6 |
| Message sent until event received | 35.6 | 36.8 | 36.9 |

To compare with the code before this work, `process_event` was timed while delivering a reaction event to 5,000 queues, in three alternating runs of 40 events: 2.15, 2.44 and 2.18 ms before; 2.21, 2.23 and 2.21 ms after. There is no noticeable difference.

## Automated security review

An AI agent that had not written the code reviewed it after implementation. This is not the human security review that T110 requires. It found no way to get around scopes, channel limits or token ownership. What it did find, and what was done:

| Finding | Result |
|---|---|
| The web app rejected tokens of kind `bot`, so one such token stopped every token list containing it from loading. | Fixed, with tests, and checked in a browser. |
| An app could learn that a private channel exists, and its ID, because a name and an ID for the same channel were counted once. | Fixed. Only what the app sent is compared, so a channel must be removed by the name or ID it was added with. |
| A request for events that was already waiting could receive one more response after its secret stopped working. | Fixed for rotations that end a secret at once. When the 24-hour overlap simply runs out, a waiting request can still last until its next event or heartbeat, about a minute at most. |
| Sentry events could contain `polling_secret` and `signing_secret`. | Fixed. |
| The requester of an elevated connection could rotate twice, ending the only secret the app had. | Fixed. They cannot rotate again until the previous secret has stopped working. |
| A request for events that is being authenticated while the token's access is narrowed could briefly restore the wider access to its queue. | Not fixed. It needs the two to happen within milliseconds of each other, and the token's next request for events corrects it. A version number for each token's access would prevent it. The human reviewer should decide whether that is needed. |
