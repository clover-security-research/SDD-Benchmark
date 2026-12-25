# Phase 0 Research: API Tokens & Connected Apps

Code surveyed: `zerver/decorator.py` (`validate_api_key`, `access_user_by_api_key`, `authenticated_rest_api_view`),
`zerver/lib/rest.py` (`rest_dispatch`, view flags), `zerver/models/users.py` (`get_user_profile_by_api_key`, cached
via `user_profile_by_api_key_cache_key`), `zerver/lib/cache.py`, `zerver/lib/outgoing_http.py`
(`OutgoingSession`), `zerver/lib/rate_limiter.py` (`rate_limit_request_by_ip`), `zerver/worker/*`,
`puppet/zulip/manifests/app_frontend_once.pp` (`zulip::cron`), `zerver/tornado/event_queue.py`
(`ClientDescriptor`, narrow predicate), `zerver/models/realms.py` (group settings), `zerver/lib/send_email.py`.

No spec item was left as NEEDS CLARIFICATION; the entries below are design decisions.

## R1. Token authentication path
- **Decision**: In `access_user_by_api_key`, a secret beginning `zt_` (43 chars) is looked up by SHA-256 hash of the
  secret (column `secret_hash`, unique index; also `previous_secret_hash` for the grace period). The result is
  cached in memcached keyed by hash (`api_token_by_hash:<hash>`) and the cache entry is deleted on every
  revoke/edit/rotate/expiry-affecting change. The cached object carries `expires` so expiry is checked per request.
  Existing 32-char keys keep their exact current path. Errors reuse `InvalidAPIKeyError`.
- **Rationale**: a 40-char base62 secret has ~238 bits of entropy, so unsalted fast SHA-256 is sound and permits an
  indexed lookup (a slow KDF would be a latency cost with no security benefit). Explicit invalidation + per-request
  expiry/`revoked` checks satisfy FR-039. HTTP basic still requires the user's email to match, as for API keys.
- **Alternatives**: bcrypt/argon2 (rejected: latency, FR-043); signed stateless tokens/JWT (rejected: revocation and
  hash-only storage requirements); keeping tokens in `UserProfile` (rejected: many per user).

## R2. Scope declaration and default-deny enforcement
- **Decision**: Extend the existing per-method view-flag set in `rest_path` with `scope:<name>` flags (for example
  `GET=(get_messages_backend, {"scope:messages:read"})`). `rest_dispatch` already has `view_flags`; after
  authentication, if `request.api_token` is set it requires the matching flag, else raises
  `UnauthorizedError`-style 403 (`INSUFFICIENT_SCOPE`). Endpoints without a flag are refused for tokens; the full key
  is not a token and is unaffected. Webhook URLs (`api_key` parameter, `webhook_view`) and the uploads/avatar
  `override_api_url_scheme` paths get the same check explicitly (`messages:send`, `uploads:read`).
- **Test**: iterate `get_resolver()` patterns and assert every `rest_path` method either has a scope flag or is in an explicit
  `NO_TOKEN_ACCESS` list (modelled on how `test_openapi` iterates URLs), making omissions fail CI.
- **Alternatives**: decorator per view (rejected: easy to forget, duplicates); path-prefix table (rejected: method
  granularity needed, and drifts from the URL conf).

## R3. Channel-limit enforcement ("never expose DMs")
- **Decision**: A token's channel list is a set of `stream_id`s on the token. One module (`api_token_access.py`)
  provides: (a) `restrict_narrow_for_token` adding a mandatory `recipient type=stream AND stream_id IN (...)` term
  inside the shared narrow/query builder, so listing, search, anchor, `messages/matches_narrow`, and counts all
  inherit it; (b) `check_token_message_access(message)` used by single-message, raw-content, edit-history, flags,
  reactions, read-receipt, and report paths; (c) `check_token_stream_access(stream)` used by send (including the
  webhook stream resolution), topics, subscriptions-of-stream, and uploads (attachment readable only when attached to
  an allowed-channel message; unattached files owned by the user remain accessible for upload flows); (d) DM-send is always refused.
  Channels deleted, archived, or no longer accessible simply fail the normal access checks, so remaining channels
  continue to work (FR-015, edge cases). Reading the list on every request (cached with the token) gives FR-016.
- **Rationale**: enforcing at the lowest shared layer avoids per-view omissions; the exhaustiveness test (R2) forces
  each message-touching endpoint to be classified.

## R4. Live updates (event queues)
- **Decision**: `ClientDescriptor` stores `api_token_id` and `allowed_stream_ids`. Registration with a channel-limited
  token forces the narrow/event-types to channel-only types (message, update_message, delete_message, reaction,
  update_message_flags for allowed messages, heartbeat; stream/subscription events only for allowed channels) and
  `all_public_streams` is refused. The event dispatcher filters on `stream_id`, and DMs are never delivered. On
  token revoke/edit-channels/expiry change, the server asks Tornado (via the existing `send_event` internal queue
  to `notify_tornado`-style endpoint) to drop that token's queues; the client receives `BAD_EVENT_QUEUE_ID`, re-registers, and
  gets the new list, giving the "next request" semantic for FR-016 and FR-039 on long-polling connections.
- **Alternatives**: update allowed set in place (more state to keep in sync); validate token only at poll time
  (cannot stop delivery for a revoked token holding an open poll). `GET /api_tokens/current` (FR-018) returns channel
  ids/names so clients can build `event_types`/narrow automatically (US2-6).

## R5. Group settings and org settings
- **Decision**: Two `Realm` `UserGroup` foreign keys, `can_create_api_tokens_group` (default: "everyone" system group
  excluding guests — guests are refused in code regardless, FR-011; stored default `role:members`) and
  `can_approve_app_connections_group` (default `role:administrators`), registered in
  `Realm.REALM_PERMISSION_GROUP_SETTINGS` with `GroupPermissionSetting`, and `api_token_max_lifetime_days`
  (nullable, choices 30/90/180/365). Follow `docs/subsystems/` group-setting guidance and the migration pattern used
  by existing group settings (backfill system-group ids in a data migration), and surface through
  `realm` event/`/register` and `PATCH /realm`.
- **Server switch**: `API_TOKENS_ENABLED = True` in `zproject/default_settings.py`; when false, endpoints return 404,
  settings are omitted from `/register`, `zt_` secrets are not recognized, jobs no-op; per-user keys unaffected.

## R6. Connection requests
- **Decision**: Anonymous endpoints are plain Django views (like `fetch_api_key`) rather than `rest_path`. The
  request id is a random URL-safe string; the poll secret is stored hashed. `POST` is rate limited by IP using a new
  `RATE_LIMITING_RULES` domain `api_token_connection_request` (default 10/hour/IP, 100/day) via
  `rate_limit_request_by_ip`; polling is limited per request id. Claim is a single `UPDATE … WHERE status='approved' AND
  claimed_at IS NULL` guarded by `select_for_update`. For a fresh connection the secret is **generated at claim time**, so no secret
  exists before delivery and the once-only property is a single compare-and-set. Extending an existing connection (FR-027) never returns a secret.
- Approval does a `select_for_update` on the request and re-checks expiry (the approval-vs-expiry race) and the
  50/10 limit (edge case: limit during approval returns an error to the approver and leaves the request approvable).
- Who owns the token: requester if their own access covers everything, else approver (FR-025). The covered-ness test
  reuses the same permission predicates the REST layer uses (channel access via `access_stream_by_id`, role checks
  for `*:manage` scopes), evaluated as the prospective owner, producing the "Needs approval" markers.
- **Alternatives**: store the secret encrypted until claim (rejected: reversible secret at rest conflicts with SC-006).

## R7. Hook delivery and SSRF controls
- **Decision**: New `api_token_hooks.py` with its own `requests.Session`: `https` only (FR-031), 10 s total timeout,
  manual redirect loop (≤5, each hop re-validated, `https` only), response read capped (test delivery shows ≤ 2 KiB).
  Destination validation happens in a custom urllib3 connection class **at connect time on the resolved address**
  (defeats DNS rebinding). Always refused: loopback, link-local (169.254/16 incl. metadata, fe80::/10), unspecified,
  multicast, and IPv4-mapped forms of these. Private ranges (RFC 1918, ULA) are permitted only if they fall within the new
  operator setting `API_TOKEN_HOOK_ALLOWED_PRIVATE_NETWORKS` (list of CIDRs, default empty). Public addresses
  connect directly, bypassing Smokescreen, as FR-033 requires. Test delivery and real deliveries call the same function.
- **Signature**: `X-Zulip-Signature: t=<unix>,v1=<hex HMAC-SHA256 of "<t>.<body>">` with the per-token signing secret
  The server must be able to recompute the HMAC, so the signing secret is the one value stored in recoverable form
  (a random string in `hook_signing_secret`, never returned by any API after the one-time display, never logged).
- **Retries**: delivery rows (`APITokenEvent`-linked pending record on the token: `hook_next_attempt_at`,
  `hook_attempts`) retried at +5, +15, +30, +60, +120 minutes by the cron command (the first attempt is queued
  immediately); after the fifth failure a notification-bot DM goes to the token's user. Revoking drops pending retries.
- **Alternatives**: reuse `OutgoingSession` (rejected: Smokescreen blocks private networks, no redirect validation control);
  allow all private ranges by default (rejected: lets any member probe internal services).

## R8. Rotation and grace period
- **Decision**: `rotate_token(token)` sets `previous_secret_hash = secret_hash` and `previous_secret_expires = now + 24h`,
  then a new `secret_hash`; a second rotation overwrites the previous (only one previous valid). Lookup checks both
  columns (cache keyed on both hashes). Due rotations: `next_rotation_at <= now`, processed by cron
  `process_api_tokens` (run every 5 minutes via `zulip::cron`), which also retries hooks, sends reminders, and purges.
  For manual rotation the secret is returned in the response. For automatic rotation the new secret goes only to the hook;
  with no hook the secret is dropped and the owner is told to rotate manually — hence the UI requires a hook for automatic rotation
  or warns (decision to confirm below).
- Hook payload needs the new secret only transiently: it is generated in the worker, written into the hook request, and not persisted.

## R9. Activity history, usage sampling, last-used
- **Decision**: `APITokenEvent` rows for lifecycle events; a `used` sample is written only if `cache_add(f"api_token_used:{id}:{endpoint}", 1, 3600)`
  succeeds (once per endpoint/token/hour), `last_used` updated only if `cache_add(f"api_token_last_used:{id}", 1, 60)` succeeds.
  Purge: events older than 90 days, revoked tokens after 30 days, disconnected connections' record kept as events for 90 days
  (token row deleted immediately per FR-038, events keep `token_name`/`app_name` denormalized so the history survives).
  Actions with a token write `RealmAuditLog` as the user unchanged (FR-041) — events are separate.

## R10. Notifications
- **Decision**: Approver and failure DMs through `internal_send_private_message` from `NOTIFICATION_BOT`; receipts and reminders via
  `send_email` with new templates; the zuliprc in emails uses `key=<YOUR_TOKEN_SECRET>`. Reminder state tracked by
  `reminder_7d_sent_at` / `reminder_1d_sent_at` to guarantee one per threshold. Emails are sent from the cron command via the existing
  email queue (`queue_scheduled_email`/`send_email`).

## R11. Lifecycle hooks
- **Decision**: `do_change_password` revokes all tokens of the user; `do_deactivate_user` revokes tokens (they are
  already rejected by `validate_account_and_subdomain`, revoking makes state explicit and preserves visibility). Bot deactivation
  and bot-owner deactivation: token acceptance additionally checks `user.is_active` and, for bots, that the owner is active.
  Regenerating the full API key does not touch tokens (no code change; test asserts).

## R12. Frontend
- **Decision**: Settings panels follow existing `settings_bots.ts` / `settings_account.ts` patterns and the
  `settings_panel_menu` registry; the admin list follows existing admin list widgets (`ListWidget`). The connect page is a
  server-rendered Django template with minimal TS for the Connect/Ask/Decline buttons posting to the JSON endpoints, so it also works for an
  unauthenticated visitor after redirect to login (`login_required` with `next`). Sensitive states (secret display) use the
  existing `api_key_modal` pattern including Copy and Download.

## Decisions to confirm with maintainers (recorded, not blocking)
1. Default `API_TOKEN_HOOK_ALLOWED_PRIVATE_NETWORKS` is empty (private networks denied until the operator opts in).
2. Automatic rotation without a hook is disallowed (secret would be undeliverable); API returns an error.
3. Lifecycle history of disconnected connections kept 90 days (spec assumption).
4. Anonymous request creation default limits: 10/hour and 100/day per IP.
5. Security-sensitive pieces (auth path, SSRF controls, migrations) warrant explicit maintainer review per AGENTS.md.
