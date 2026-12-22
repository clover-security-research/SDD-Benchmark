# Phase 0 Research: API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All findings below were verified against this checkout (base commit `3ed5a54415`, `ZULIP_VERSION = "14.0-dev+git"`, `API_FEATURE_LEVEL = 526`, latest migration `zerver/migrations/0818_…`). Nobody was available to answer questions, so every open choice was decided here and is recorded as *Decision / Rationale / Alternatives considered*.

---

## R1. Where token authentication plugs in

**Findings**

- Every API-key authentication path ends in `zerver/decorator.py::access_user_by_api_key()` via `validate_api_key()`:
  - `authenticated_rest_api_view()` (HTTP Basic, all `/api/v1/` REST calls dispatched by `zerver/lib/rest.py::rest_dispatch`);
  - `webhook_view()` (incoming-webhook `api_key` URL parameter, `/api/v1/external/...`);
  - `authenticated_uploads_api_view()` (`?api_key=` on `override_api_url_scheme` views: `/user_uploads`, `/thumbnail`, avatars).
- `access_user_by_api_key()` first calls `zerver/lib/utils.py::has_api_key_format()` (`[A-Za-z0-9]{32}`) and raises `InvalidAPIKeyFormatError` otherwise, then `get_user_profile_by_api_key()` (memcached for 7 days, `user_profile_by_api_key_cache_key`), checks the Basic-auth email, then `validate_account_and_subdomain()` (realm deactivated, user inactive, wrong subdomain).
- Session (`/json`) requests never touch API keys; tokens only need to work on `/api` and the `api_key` parameter paths (FR-007).

**Decision**: Branch inside `access_user_by_api_key()`: if the key starts with `zt_`, call a new `zerver/lib/api_tokens.py::access_user_by_api_token()` which (1) checks the `zt_` + 40 alphanumeric format, (2) looks up `ApiToken` by `secret_hash` **or** `previous_secret_hash` (with `previous_secret_valid_until > now`) using `select_related("user", "user__realm")` with no cache, (3) rejects revoked/expired tokens and disabled feature (`settings.API_TOKENS_ENABLED`) with the same `InvalidAPIKeyError`, (4) applies the same email check and `validate_account_and_subdomain()`, and (5) records the token on `RequestNotes.api_token` and on the returned (uncached, freshly loaded) user object as `user_profile.api_token_limits` (see R3). All callers therefore accept tokens with no other changes, and every failure mode is the existing 401 `INVALID_API_KEY` (FR-008).

**Rationale**: One choke point, already shared by every API-key entry point; the error surface is identical to a wrong key; the Full access key path is untouched (FR-012, SC-007).

**Alternatives considered**: A separate `Authorization: Bearer` scheme (rejected: FR-007 requires tokens to work everywhere API keys do, including the webhook `api_key` parameter and existing client libraries that only do Basic auth); extending `has_api_key_format()` to accept tokens (rejected: would make every API-key lookup consider token strings and blur the two credential types).

## R2. Secret format, hashing and lookup cost

**Decision**: Secret = `zt_` + 40 characters drawn uniformly from `[A-Za-z0-9]` via `secrets.choice` (40 × log2 62 ≈ 238.2 bits, meeting FR-006). Stored as `secret_hash = sha256(secret).hexdigest()` (unique index) plus `secret_last_four`. The previous secret during the 24-hour grace period is stored the same way in `previous_secret_hash` (unique, nullable). Poll secrets for connection requests use the same generator with prefix `ztp_` and are stored hashed the same way. Comparison is by indexed equality on the hash, so no timing-sensitive string comparison of secrets happens in Python.

**Rationale**: Secrets are high-entropy random values, so a fast unsalted hash is the standard construction (as used by GitHub/GitLab tokens); slow password hashes would add tens of milliseconds per request and break SC-008. A single indexed primary-key-like lookup with one join costs about the same as today's cache miss for API keys.

**Alternatives considered**: Argon2/PBKDF2 (rejected: per-request cost, no security gain for 238-bit secrets); memcached lookup cache as in the PRD's 60-second window (rejected: FR-009 forbids any caching window; a cache with invalidation is possible later if SC-008 measurements require it, invalidated by the same `ApiToken` save/revoke helpers); storing the plaintext like `UserProfile.api_key` (rejected: FR-006).

## R3. How token limits reach permission checks

**Findings**: Message/channel access is decided in many helpers that receive only `user_profile`: `zerver/lib/message.py::access_message`, `access_message_and_usermessage`, `has_message_access`; `zerver/lib/streams.py::access_stream_by_id`, `get_streams_for_user`; `zerver/lib/subscription_info.py::gather_subscriptions_helper`; `zerver/lib/narrow.py::fetch_messages` / `get_base_query_for_search`; `zerver/lib/attachments.py::validate_attachment_request`; `zerver/lib/events.py::fetch_initial_state_data`; `zerver/actions/message_send.py::check_send_message`.

**Decision**: Two complementary layers.

1. **Endpoint gate (deny by default)** in `rest_dispatch` (R4): a token may only reach endpoints whose registry entry grants a scope the token has, and a *channel-limited* token may only reach endpoints whose registry entry is marked `channel_limit_aware=True`. This bounds the set of code paths that must enforce channel limits to an explicit, reviewed list (FR-018).
2. **Data-level enforcement** for those channel-aware endpoints via an immutable `ApiTokenLimits` dataclass (`token_id`, `scopes`, `channel_ids: frozenset[int] | None`) attached to the authenticated `UserProfile` instance as the non-database attribute `api_token_limits` (class default `None`). The choke-point helpers above consult it: DMs are inaccessible, and only streams in `channel_ids` that the user can also access are accessible. `channel_ids` is computed per request from `ApiTokenChannel` rows joined to non-deactivated streams, and access is then still checked against the user's live permissions, so FR-004/FR-019 hold.

**Rationale**: Every permission helper already receives the user object, so attaching limits there makes coverage fail closed — a helper that checks access with this user sees the limit without a signature change at dozens of call sites. The token path constructs the user object fresh from the database (R1), so the attribute cannot leak into the shared user cache. The endpoint gate means a forgotten helper can only matter on an endpoint someone explicitly marked channel-aware, which tests cover one by one (SC-003).

**Alternatives considered**: Threading an explicit `api_token_limits` parameter through every helper (rejected: hundreds of call sites, easy to forget one, and a missed one fails *open*); thread-local / contextvar "current token" (rejected: Zulip avoids implicit globals, and Tornado/queue workers would see stale values); query-level row-level security in PostgreSQL (rejected: far outside existing architecture).

## R4. Declaring a scope for every endpoint (FR-010)

**Findings**: `rest_path(route, GET=handler | (handler, {flags}))` in `zproject/urls.py`; flags are free-form strings read in `rest_dispatch` (`allow_anonymous_user_web`, `override_api_url_scheme`, `allow_incoming_webhooks`, `narrow_user_session_cache`, `intentionally_undocumented`). `request.resolver_match.route` gives the matched route pattern. Existing tests (`zerver/tests/test_openapi.py`) already iterate all URL patterns to enforce documentation.

**Decision**: A new registry module `zerver/lib/api_token_scopes.py` defines `ApiTokenScope` (IntFlag, the nine catalog scopes of FR-013 with stable string names), and `ENDPOINT_TOKEN_POLICIES: dict[tuple[str, str], EndpointTokenPolicy]` keyed by `(route without the "api/v1/" or "json/" prefix, HTTP method)`. `EndpointTokenPolicy` holds `scope: ApiTokenScope | AnyScope`, `channel_limit_aware: bool`. Endpoints absent from the registry, plus an explicit `TOKEN_FORBIDDEN_ENDPOINTS` set (token management, connection approval, API key fetch/regenerate, password/email/2FA/account deletion — FR-011), are refused for tokens with a new `JsonableError` subclass `ApiTokenScopeError` (HTTP 403, code `MISSING_TOKEN_SCOPE`, `data = {"scope": <name>}`) naming the missing scope (US1 AS2). The incoming-webhook views (`webhook_view`) are gated on `send_messages` in the decorator itself, since they do not go through `rest_dispatch`. A new test asserts that every `rest_path` route/method is either in the registry or in the forbidden set, so adding an endpoint without a decision fails CI.

**Rationale**: A single reviewable table is easier to audit than flags scattered over ~400 `rest_path` lines; the route+method key is exactly what the OpenAPI docs use, so the API docs can render a "Required token scope" line from the same source.

**Alternatives considered**: A new view flag per scope in `zproject/urls.py` (rejected: very large diff, and "absent flag" is the dangerous default); `x-token-scope` in `zerver/openapi/zulip.yaml` as the runtime source of truth (rejected: OpenAPI is not loaded in the request path and undocumented endpoints would have no policy); a decorator on each view (rejected: same coverage problem).

Representative mapping (full table is a `tasks.md` deliverable): `GET /messages`, `GET /messages/{id}`, `GET /messages/{id}/history`, `GET /messages/matches_narrow`, `POST /messages/flags`, `GET /users/me/{stream_id}/topics` → `read_messages`/`read_channels` (channel-aware); `POST /messages`, `POST/DELETE /messages/{id}/reactions`, `POST /user_uploads`, `POST /typing` → `send_messages` (channel-aware); `PATCH/DELETE /messages/{id}` → `manage_messages` (channel-aware); `GET /streams`, `GET /users/me/subscriptions`, `GET /streams/{id}/members` → `read_channels` (channel-aware); `POST /users/me/subscriptions`, `PATCH /streams/{id}` → `manage_channels` (not channel-aware); `GET /users`, `GET /users/{id}`, `GET /realm/presence` → `read_users` (not channel-aware); `PATCH /users/{id}`, `/user_groups/*` writes → `manage_users`; `PATCH /realm`, `/realm/emoji/*`, `/realm/filters*`, `/realm/playgrounds*` → `manage_organization`; `GET /user_uploads/...`, `/thumbnail` → `download_files` (channel-aware); `POST /register`, `GET/DELETE /events`, `GET /users/me`, `GET /server_settings` → any scope (initial state and events filtered, R5); `GET /api_tokens/current` → any scope (FR-011 exception).

## R5. Real-time events and `/register` (FR-014, FR-017)

**Findings**: `zerver/lib/events.py::do_events_register()` creates a queue through `request_event_queue` → Tornado `ClientDescriptor` (`zerver/tornado/event_queue.py`), which stores `narrow` and a `narrow_predicate`; `process_message_event()` filters message events per client; other events are delivered to all of the user's queues by `process_notification()`. `GET /events` is itself authenticated each poll through `rest_dispatch` in Tornado.

**Decision**:
- `do_events_register()` reads `user_profile.api_token_limits`. For token requests it (a) intersects requested `event_types` with the allow-list derived from the token's scopes (e.g. `read_messages` → `message`, `update_message`, `delete_message`, `reaction`, `typing`, `update_message_flags`; `read_channels` → `subscription`, `stream`; `read_users` → `realm_user`, `presence`, `user_status`; always `heartbeat`, `restart`, `api_token`), (b) passes the limits into `fetch_initial_state_data()` so channel, subscription, unread, recent-DM and draft state are filtered or omitted, and (c) stores `api_token_id`, `api_token_event_types`, and `api_token_channel_ids` on the `ClientDescriptor` (including in its dump/restore dictionary for Tornado restarts).
- `ClientDescriptor.accepts_event()` drops event types outside the token's allow-list; `process_message_event()` drops DMs and messages outside `api_token_channel_ids` before the client's own narrow is evaluated; per-stream events (`subscription`, `stream`, `update_message` with `stream_id`, `delete_message`, `typing` for streams) are filtered by stream ID. This is independent of the client-provided narrow (FR-017).
- When a token is revoked, expires, or its scopes/channels change, the action sends a Tornado notice (`{"type": "api_token_queues_invalidated", "token_id": …}`) that garbage-collects every queue whose `api_token_id` matches, so the next `GET /events` fails with `BAD_EVENT_QUEUE_ID` and the client re-registers with fresh limits (FR-009). Revocation additionally fails the next poll at authentication.

**Alternatives considered**: Re-checking token limits on every delivered event against the database (rejected: Tornado must not query per event); requiring clients to send a narrow (rejected by FR-017).

## R6. Channel-limited sending, webhooks and files

**Decision**: `check_send_message` / `check_message` already receive the sender `UserProfile` (which carries `api_token_limits`); a new helper `check_api_token_can_send_to(sender, addressee)` refuses DMs and streams outside the list (US2 AS2). `zerver/lib/webhooks/common.py::check_send_webhook_message` goes through the same path, so incoming webhooks respect limits (Edge case: webhook `api_key`). `validate_attachment_request()` additionally requires, for channel-limited tokens, that the attachment is referenced by at least one message in an allowed channel (US2 AS4), and `download_files` scope for any token.

## R7. Group-based permission settings (FR-001, FR-026, FR-041)

**Findings**: Realm permission settings are `UserGroup` foreign keys on `Realm` declared in `Realm.REALM_PERMISSION_GROUP_SETTINGS` with a `GroupPermissionSetting` (`allow_nobody_group`, `allow_everyone_group`, `default_group_name`, `allowed_system_groups`…); examples `can_create_bots_group`, `can_manage_billing_group`. `zerver/views/realm.py` already restricts some settings to owners (`if not user_profile.is_realm_owner`).

**Decision**: Add `Realm.can_create_api_tokens_group` (default `role:members`, `allow_everyone_group=False` so guests can never be included, matching FR-001 "never guests during the beta"; additionally enforce `not user.is_guest` in code) and `Realm.can_approve_api_token_connections_group` (default `role:administrators`, `allow_everyone_group=False`, guests excluded in code, changeable only by owners, mirroring the existing owner-only checks in `update_realm`). Add `Realm.max_api_token_lifetime_days: PositiveIntegerField(null=True)` constrained to {null, 30, 90, 180, 365}. Server setting `API_TOKENS_ENABLED = True` in `zproject/default_settings.py`, documented in `zproject/prod_settings_template.py`.

## R8. Rotation delivery and SSRF protection (FR-033–FR-036)

**Findings**: `zerver/lib/outgoing_http.py::OutgoingSession` routes requests through the Smokescreen proxy in production (`[http_proxy]` in `/etc/zulip/zulip.conf`), which denies private ranges unless the operator lists them in `[http_proxy] allow_addresses` / `allow_ranges` (`puppet/zulip/manifests/smokescreen.pp`, `docs/production/system-configuration.md`). In development no proxy is used. Outgoing webhooks (`zerver/lib/outgoing_webhook.py`) already use `OutgoingSession`.

**Decision**: Deliveries use `OutgoingSession(role="api_token_rotation", timeout=10)` with `allow_redirects=False`. In addition, an application-level `validate_rotation_destination(url)` runs at save time and immediately before every delivery: scheme must be `https`; host resolved with `socket.getaddrinfo`; every resolved address must be globally routable (rejecting private, loopback, link-local incl. `169.254.169.254`, unique-local, multicast, reserved, and `100.64.0.0/10`) unless it falls in the operator allow-list read from the **same** `zulip.conf` keys via `zproject.config.get_config("http_proxy", "allow_addresses"/"allow_ranges")`. One operator allow-list therefore governs both layers. Test deliveries use the identical path with a payload `{"test": true, …}` containing no secret, and return only `{status_code, result: "success"|"failure"|"not_allowed"|"redirect_not_followed"|"timeout"}` (FR-036). Payload is JSON; header `X-Zulip-Signature: sha256=<hex HMAC-SHA256(signing_secret, raw_body)>` plus `X-Zulip-Timestamp`.

**Residual risk recorded**: On installs where the operator disabled the proxy, only the application-level check applies and a DNS rebinding between check and connect is theoretically possible; this matches outgoing-webhook behavior today and is documented in the production docs change.

**Alternatives considered**: A separate Django allow-list setting (rejected: two allow-lists would drift); following redirects with re-validation (rejected: spec forbids following).

## R9. Scheduling: rotations, retries, expiry, reminders, cleanup

**Findings**: Periodic jobs run via `zulip::cron` entries in `puppet/zulip/manifests/app_frontend_once.pp` invoking management commands (e.g. `archive-messages`, `delete-old-unclaimed-attachments`). Emails are scheduled with `ScheduledEmail` / `send_future_email` (`zerver/lib/send_email.py`) and delivered by `deliver_scheduled_emails`.

**Decision**: New management command `zerver/management/commands/process_api_tokens.py` run every 5 minutes by a new `zulip::cron { 'process-api-tokens': … }` in `app_frontend_once.pp`. Each run, in separate transactions with `SELECT … FOR UPDATE SKIP LOCKED`: (1) rotate tokens with `next_rotation_at <= now` and not expired, creating `ApiTokenRotationDelivery` rows; (2) attempt due deliveries (`next_attempt_at <= now`), backoff 5, 10, 20, 40, 45 minutes after the first attempt (5 retries ≈ 2 h), DM the token's user via `internal_send_private_message` from Notification Bot after the last failure (FR-035); (3) expire pending requests (24 h after creation) and approved-unclaimed requests (24 h after approval, revoking the token); (4) send 7-day and 1-day expiry reminders (idempotent via `expiry_reminder_sent_days`); (5) delete usage samples older than 90 days and remove revoked/disconnected tokens older than 30 days from live tables (activity rows cascade; lifecycle history lives in `RealmAuditLog`, R10). Rotation also checks `next_rotation_at` lazily nowhere else — authentication never rotates.

**Alternatives considered**: A new supervisor-managed daemon like `deliver_scheduled_messages` (rejected: more operational surface for a 5-minute cadence); queue workers with delayed retries (rejected: Zulip's queue `retry_event` has no delay support).

## R10. Audit and activity (FR-045–FR-047)

**Decision**: New `AuditLogEventType` values in an unused range (current max 905): `API_TOKEN_CREATED = 1001`, `API_TOKEN_APPROVED = 1002`, `API_TOKEN_SCOPES_WIDENED = 1003`, `API_TOKEN_CHANNELS_CHANGED = 1004`, `API_TOKEN_ROTATION_DESTINATION_CHANGED = 1005`, `API_TOKEN_REVOKED = 1006`, `API_TOKEN_CONNECTION_DECLINED = 1007`. `RealmAuditLog.modified_user` = token's user, `acting_user` = actor, `extra_data` = `{token_id, name, kind, scopes, channel_ids, requested_by_id, reason}` — never secrets. Separate `ApiTokenActivity` rows (per-token Activity tab) include routine rotations, deliveries and usage samples. Usage sampling: in `access_user_by_api_token()` the `last_used_at` update and sample insert happen at most once per (token, endpoint, hour), throttled with a memcached `add()` key to avoid a write per request (SC-008).

## R11. Notifications and emails

**Decision**: Notification Bot DMs (`get_system_bot(settings.NOTIFICATION_BOT, realm_id)` + `internal_send_private_message`) for: approval needed (to each approver, FR-025), approved/declined (to requester, US4 AS5), delivery failed (FR-035). App names are inserted as plain text by escaping Markdown with the existing helper used for user-provided names in system messages and wrapping in a quote (Edge case "Zulip Security"). Emails use new templates under `templates/zerver/emails/` (`api_token_receipt`, `api_token_expiry_reminder`) with `send_email`/`send_future_email`; receipt contains a `zuliprc` with `key=<paste your token here>` (FR-043).

## R12. Web UI placement

**Findings**: Personal settings sections are registered in `web/src/settings_sections.ts` and `web/src/settings_panel_menu.ts`; the existing API key UI is in `web/templates/settings/account_settings.hbs` (`#api_key_button`, `api_key_modal.hbs`) and `web/src/settings_account.ts`; organization panels live in `web/src/settings_org.ts`/`admin.ts` with templates in `web/templates/settings/*_admin.hbs`; user profile modal in `web/src/user_profile.ts`. Logged-out pages use Django templates in `templates/zerver/` with `@zulip_login_required`.

**Decision**:
- Personal: new section **API tokens & apps** (`web/src/settings_api_tokens.ts`, `web/templates/settings/api_tokens_settings.hbs`) with tabs *Tokens*, *Connected apps*; the existing "API key" subsection is relabelled **Full access key** (FR-012).
- Organization: new admin section **API tokens & apps** with tabs *Tokens*, *Connected apps*, *Requests*, and the three settings (R7) in `organization_permissions_admin.hbs`.
- User profile: a new tab listing the user's tokens/connections, visible to administrators.
- Connect screen: Django-rendered page `/connect/<request_id>` (`zerver/views/api_token_requests.py::connect_app_page`, template `templates/zerver/connect_app.html`, TypeScript entry `web/src/portico/connect-app.ts`) behind `@zulip_login_required`, so logged-out users sign in and return (Edge case). Actions POST to `/json/api_token_requests/<id>/…` with CSRF.
- Live updates via a new `api_token` server event (`op: add|update|remove`) sent to the token's user, the requester and realm administrators.

## R13. Decisions on remaining unspecified details

| Topic | Decision |
|---|---|
| Token limits counted | Active (not revoked, not expired) tokens owned by the user: 50 humans, 10 bots (FR-005); checked inside the creating transaction with `select_for_update` on the user row. |
| Bot tokens | `POST /api_tokens` with `user_id` of a bot the caller owns. Only bot owners create bot tokens (FR-001); administrators can view and revoke, but not create or edit, other users' tokens (spec "Other assumptions"). |
| Expiry choices | API accepts `expires_at` (ISO date) or `expires_in_days`; UI offers 7/30/90/365/custom; validated against `max_api_token_lifetime_days`. |
| Lowering max lifetime | `do_set_realm_property` hook shortens `expires_at` of live tokens to `now + max` in one `UPDATE` and invalidates their event queues. |
| Password change | `do_change_password()` revokes all tokens whose user is the user (reason `password_changed`), not connections they merely requested. |
| Deactivation | `do_deactivate_user()` revokes tokens whose user is them and connections they requested (FR-039); role demotion needs no action because permissions are evaluated live. |
| Request ID | `secrets.token_urlsafe(24)` stored as a unique `CharField`, never the DB primary key in URLs. |
| Request version binding | Integer `version` incremented on each app update; approve/decline/ask require `version` and fail with `REQUEST_CHANGED` (HTTP 409) on mismatch (FR-023). |
| Rate limits | New `DEFAULT_RATE_LIMITING_RULES` domains: `api_token_requests_by_ip` (10/hour), `api_token_requests_by_realm` (100/hour), `api_token_claims_by_ip` (60/minute). |
| Feature flag off | `API_TOKENS_ENABLED=False`: `zt_` secrets → `InvalidAPIKeyError`; token/request endpoints → `400` "API tokens are disabled on this server."; UI sections hidden via `page_params`/`realm` state flag `server_api_tokens_enabled`. |
| Metrics (FR-048) | New `analytics` `CountStat`s: `api_tokens:is_active` (realm), `api_token_requests:is_approved`, plus request counts by credential type logged via `RequestNotes.api_token` in the existing `log_data` (`token` vs `api_key` client tag). Approval latency derivable from `ApiTokenConnectionRequest` timestamps. |
| Client libraries | python-zulip-api 0.10 / zulip-js 0.6 updates are out of this repo; not a security dependency. |
