# Phase 0 Research: API Tokens & Connected Apps

No `NEEDS CLARIFICATION` items remained in the spec; the items below are design decisions resolved
by reading the codebase.

## R1. Where to authenticate tokens
- **Decision**: Extend `access_user_by_api_key` in `zerver/decorator.py`. `has_api_key_format`
  currently rejects non-32-character keys, so a `zt_` branch runs before that check. Look up by
  SHA-256 hash (cached in memcached via `zerver/lib/cache.py`, key = hash), verify not
  revoked/expired (current or previous secret within grace), then run the existing
  `validate_account_and_subdomain`. Store the token on `RequestNotes`.
- **Rationale**: This function is the funnel for basic auth (`authenticated_rest_api_view`) and
  incoming-webhook `api_key` (`api_key_only_webhook_view`), satisfying FR-007 without touching the
  legacy path.
- **Alternatives**: New auth backend or middleware (duplicates the subdomain/deactivation checks;
  higher risk of divergence).

## R2. Hashing
- **Decision**: SHA-256 of the full secret; store `secret_hash`, `previous_secret_hash`,
  `previous_secret_valid_until`, `last_four`.
- **Rationale**: Secrets carry ~238 bits of entropy, so slow KDFs add latency (FR-034) without
  security benefit; indexed equality lookup is needed.
- **Alternatives**: bcrypt/PBKDF2 (too slow per request); HMAC with server key (unneeded complexity,
  breaks on key rotation).

## R3. Scope enforcement, deny by default
- **Decision**: Add a `scope` entry to `rest_path` flags (and for `authenticated_json_view`-style
  endpoints reachable by key, the same table). `rest_dispatch` refuses a token when the matched
  view declares no scope. A test walks `zproject/urls.py` to ensure every pattern is classified,
  so new endpoints are denied until declared (FR-009). Scope declarations also feed OpenAPI via a
  `x-token-scope` extension, validated in `test_openapi.py`.
- **Alternatives**: Per-view decorator only (harder to audit completeness); inferring from HTTP
  method (wrong for `POST /messages/flags` etc.).

## R4. Effective permission = scopes ∩ user abilities
- **Decision**: Views continue to use the token's `UserProfile`, so user abilities apply
  automatically; the scope check is an additional gate. Guest role reduction works for free because
  the user's current role is consulted on each request. Guests and creation are blocked at
  creation and at use for guest users where actions are guest-forbidden (FR-005, edge case).
- **Alternatives**: Snapshot permissions at creation (violates "current abilities").

## R5. Channel limits (FR-013/014/016)
- **Decision**: Centralise in a helper `api_token_channel_filter(request) -> set[int] | None`
  consumed by: narrow construction (`zerver/lib/narrow.py` forces `recipient_id IN allowed
  stream recipients` and excludes DMs, regardless of client narrow), single-message access
  (`access_message*` in `zerver/lib/message.py`), send path (`check_send_message` entry in the
  message views), history, flags, reactions, edits, deletions, read receipts, uploads (only
  attachments tied to allowed-channel messages), and event queues. For events, the queue records
  the token's channel set in `client_descriptor` and `Tornado`'s event filtering drops other
  events; the `GET /users/me` ("who am I") response gains token info. Removal of a channel is
  effective on next request because the allowed set is read from the cached token row, which is
  invalidated on edit.
- **Alternatives**: Rewriting client narrows (client-controlled, rejected by FR-013); filtering
  results post-query (risks leaks through counts, anchors, `found_*` fields).

## R6. Hook delivery and SSRF safeguards (FR-025/026, SC-010)
- **Decision**: Deliver from a queue worker using `OutgoingSession` (Smokescreen proxy). Smokescreen
  already denies private/loopback/link-local/metadata ranges by default and supports operator
  `allow_ranges`, matching "default public only, operator allowlist"; it applies per connection, so
  redirects are re-checked. In addition the app validates `https` scheme at save time, disables
  automatic redirect following (treat 3xx as failure after re-validating at most 3 hops via the
  same session), sets a 10-second timeout, streams and truncates response bodies to 2 KiB, and
  shows test-delivery bodies only to users who can edit the hook. Documentation notes that
  loopback, link-local and metadata remain denied even if an operator allows wider ranges (a
  Smokescreen `deny_ranges` default is added in puppet).
- **Development environment** (no proxy): `settings.DEVELOPMENT` skips the proxy, so an in-app
  resolver check refuses those address classes there as well.
- **Alternatives**: In-process DNS+IP validation only (TOCTOU/DNS rebinding); a new service.

## R7. Rotation and periodic work
- **Decision**: New supervisor-run management command `process_api_tokens` (pattern:
  `deliver_scheduled_emails`) loops every minute: enqueue due rotations (new secret generated in a
  transaction with `select_for_update(skip_locked=True)`, hook job published through
  `queue_json_publish_rollback_unsafe` after commit), send 7-day/1-day reminders (idempotent via
  `reminder_7d_sent`/`reminder_1d_sent` flags), purge revoked tokens after 30 days, events after
  retention. Retries use the queue worker's scheduled re-enqueue with backoff 1, 5, 15, 30, 60
  minutes (≈ 2 hours, 5 retries). After exhaustion the notification bot DMs the token's user.
- **Alternatives**: Cron (repo has little cron infra); doing it in the web request (not reliable).

## R8. Connection requests
- **Decision**: `APITokenConnectionRequest` holds a public ID (random 22-char), SHA-256 of the
  polling secret, a monotonically increasing `version`, `expires_at` (24h). Approval POST carries
  the `version` seen; mismatch → `409`-style `JsonableError`. State changes use
  `select_for_update` so one decision wins (FR-020, edge case). Claim sets `claimed_at` under lock
  and returns the plaintext secret once; the plaintext is held only in a short-lived,
  encrypted-at-rest field cleared at claim/expiry (needed because the app polls after the user
  approves). Unauthenticated endpoints use `rate_limit_ip`/new `RateLimitedIPAddr`-style limits;
  outstanding requests per realm are capped (500) and approver DMs are sent once per ask.
- **Alternatives**: Returning the secret in the approval response (the app is not the approver).

## R9. Realm settings
- **Decision**: Add `can_create_api_tokens_group`, `can_approve_api_token_connections_group`
  (nullable-FK group settings via `GroupPermissionSetting` in `zerver/models/realms.py`, defaults
  "everyone except guests" / administrators) and `api_token_max_lifetime_days` (nullable int,
  choices 30/90/180/365). Realm update events and `realm_*` fields in `zerver/lib/events.py`.
  Guests are excluded in code regardless of group.
- **Alternatives**: Role-based enum (the repo is migrating to groups).

## R10. Lifecycle hooks
- **Decision**: Revoke tokens in `do_deactivate_user` and in the password-change paths
  (`do_change_password` and password reset); both call one `revoke_all_user_tokens` function that
  also invalidates caches. Regenerating the legacy key does not touch tokens.

## R11. Notifications/emails
- **Decision**: DMs via `internal_send_private_message` from the notification bot
  (as `bot_lib` / `message_report.py` do); emails through the existing `send_email` templates in
  `templates/zerver/emails/` (receipt without secret, reminders).

## R12. Activity sampling
- **Decision**: `APITokenEvent` rows of type `used`, written at most once per
  (token, endpoint, hour) using a memcached `add()` guard; `last_used_at` updated at most once
  per minute with the same guard.
