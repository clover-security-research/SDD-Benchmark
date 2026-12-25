# Research: API Tokens & Connected Apps

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This document resolves the open technical questions for the plan. Each entry gives the decision, why it was chosen, and the alternatives that were considered. Facts about the existing codebase were checked by reading the files named in each entry.

## Findings about the existing code

These facts constrain the design. Each was checked in the repository at the time of planning.

- **F1. Per-user key authentication.** `validate_api_key` and `access_user_by_api_key` in `zerver/decorator.py` accept a key only if `has_api_key_format` passes. That check is `([A-Za-z0-9]){32}` in `zerver/lib/utils.py`. A `zt_` secret (43 characters including the prefix) fails it, so the format check must be extended.
- **F2. Per-user key lookup is cached for 7 days.** `maybe_get_user_profile_by_api_key` in `zerver/models/users.py` is decorated with `cache_with_key(user_profile_by_api_key_cache_key, timeout=3600 * 24 * 7)` and also caches failed lookups as `None`. Revoking a token served from that cache would not be immediate, which breaks SC-005.
- **F3. REST operations are declared in one list.** `zproject/urls.py` uses `rest_path(route, METHOD=handler_or_(handler, {flags}))`. `rest_dispatch` in `zerver/lib/rest.py` selects the authentication wrapper from the request path and the handler's view flags. Existing flags include `allow_incoming_webhooks`, `override_api_url_scheme`, `narrow_user_session_cache` and `allow_anonymous_user_web`.
- **F4. Unauthenticated `/api` requests are refused.** In `rest_dispatch`, a `/api` request without an `Authorization` header falls through to `raise MissingAuthenticationError`. Unauthenticated connection endpoints therefore cannot be declared through `rest_path`.
- **F5. Other credential entry points.** Webhook views use `webhook_view` (`zerver/decorator.py`) with an `api_key` path parameter that goes through `validate_api_key`. Uploads use `authenticated_uploads_api_view` with an `api_key` query parameter. Both must accept token secrets (FR-007).
- **F6. Outgoing HTTP.** `OutgoingSession` in `zerver/lib/outgoing_http.py` forces all requests through the Smokescreen proxy, requires a timeout and a role, and accepts retries. Smokescreen's ACL decides which destinations are reachable.
- **F7. Queue retry.** `retry_event` in `zerver/lib/queue.py` re-publishes immediately and gives up after `MAX_REQUEST_RETRIES = 3`. It has no backoff schedule.
- **F8. Realm group settings.** `zerver/models/realms.py` defines `GroupPermissionSetting` entries (for example `can_create_bots_group` with `allow_nobody_group=True`, `allow_everyone_group=False`, `default_group_name=SystemGroups.MEMBERS`). New settings follow this pattern.
- **F9. Notification Bot.** `zerver/actions/message_send.py` sends from `get_system_bot(settings.NOTIFICATION_BOT, realm_id)`, and `internal_send_private_message` sends direct messages from a system bot.
- **F10. Emails.** `send_email` in `zerver/lib/send_email.py` renders templates under `templates/zerver/emails/` as `<name>.html`, `<name>.txt` and `<name>.subject.txt`. `ScheduledEmail` exists in `zerver/models/scheduled_jobs.py` with `send_future_email`, and `zerver/management/commands/deliver_scheduled_emails.py` shows the periodic-job pattern.
- **F11. Audit log.** `RealmAuditLog` in `zerver/models/realm_audit_logs.py` is the organization audit log. FR-046 requires token lifecycle events to be kept separate from it.
- **F12. Event queues.** `EventQueue` in `zerver/tornado/event_queue.py` stores a `narrow` and builds a narrow predicate. Event registration reaches `get_events_backend` in `zerver/tornado/views.py`. The queue is the only place where the server can filter by channel for a token caller.
- **F13. Password change and deactivation.** `do_change_password` is in `zerver/actions/user_settings.py` and `do_deactivate_user` is in `zerver/actions/users.py`.
- **F14. Dependencies.** Python 3.10+ (`pyproject.toml`). `cryptography` is listed in `pyproject.toml`. `hmac` is already used in `zerver/lib/camo.py` and `zerver/lib/webhooks/common.py`.
- **F15. Migrations.** The latest migration in `zerver/migrations/` is `0818_usersetting_web_right_click_opens_message_actions_menu.py`.
- **F16. Constitution.** `.specify/memory/constitution.md` is an unfilled template, so there are no ratified principles.

## Decisions

### D1. Secret format and storage

**Decision**: Secrets are `zt_` followed by 40 characters drawn uniformly from base-62 with `secrets.choice`. Store the SHA-256 hex digest of the full secret in a unique indexed column, and store the last four characters for display.

**Rationale**: A 40-character base-62 secret carries about 238 bits of entropy, so a fast, unsalted hash is sufficient and a per-request password hash would be unnecessary cost. The unique index supports the one-lookup authentication path in F1. Only the digest and last four characters are stored, which satisfies FR-006.

**Alternatives considered**:
- Store the secret encrypted: rejected because the spec forbids retrievable storage (FR-006).
- HMAC-SHA256 keyed with `SECRET_KEY`: stronger if the database leaks without the server secret, but ties every lookup to key availability. Kept as a possible hardening change, not used in the beta.
- bcrypt or argon2: unnecessary for high-entropy random secrets and slow on every request.

### D2. Connection secret generated at claim time

**Decision**: When a connection request is approved, a token row is created with no secret hash. The secret is generated, hashed and returned in the same transaction that changes the request status from `approved` to `claimed`. The status change is a conditional update, so two concurrent claims cannot both receive a secret.

**Rationale**: The plaintext secret is never stored, not even briefly, which avoids a second encryption path for pending secrets. It also gives the "delivered exactly once" rule (FR-023, User Story 3 scenario 4) a single atomic point.

**Alternatives considered**: Generate at approval and store the plaintext encrypted until claim. Rejected because it creates a window where a usable secret exists in the database and adds an encryption path that the spec does not need.

### D3. Token lookups are not cached

**Decision**: The `zt_` path performs a direct indexed query on every request. The existing per-user key cache (F2) is left unchanged and is not used for `zt_` secrets.

**Rationale**: Revocation, expiry, deactivation and password change must take effect on the next request (SC-005, FR-038). The per-user key cache has a 7-day lifetime, so caching token lookups would violate those rules unless every revoke path flushed the cache. Direct lookups keep the rules simple, and the cost is one indexed query.

**Alternatives considered**: Cache with explicit invalidation on each revoke path. Rejected for now because the invalidation set is large (deactivation, password change, expiry, role change, channel removal, realm deactivation) and an omission would fail open. It can be revisited after measuring.

### D4. Scope declarations as `rest_path` view flags

**Decision**: Each handler in `zproject/urls.py` declares its scopes through the existing view-flag set, for example `PATCH=(update_realm, {"organization:manage"})`. `rest_dispatch` refuses a `zt_` caller whose target has no scope flag, and it refuses a caller whose token scopes do not include the flag. Full-access keys bypass scope checks entirely.

**Rationale**: F3 shows that `zproject/urls.py` is the single list of REST operations and that view flags are already the mechanism for per-operation behavior. A test can enumerate every `rest_path` handler and fail if an operation has neither a scope nor an explicit exclusion, which enforces FR-009 mechanically.

**Alternatives considered**:
- A decorator argument on each view. Rejected: about 176 `typed_endpoint` views in `zerver/views/` would change, and the webhook and uploads wrappers would need the same argument. Easy to miss.
- A central map from view name to scope. Rejected: it duplicates the URL table and drifts.

### D5. Channel limits enforced on the server

**Decision**: A token with a channel list is checked in three places: message fetch and search (the query is restricted to those channel IDs and excludes direct messages), message send (the target channel must be in the list), and event queue registration (the queue stores the channel-ID restriction and the event filter drops messages from other channels). The narrow a client supplies is never trusted as the restriction.

**Rationale**: FR-011 and FR-015 require that real-time events are restricted by the server. A client can register an event queue with an empty narrow (F12) and would otherwise receive every event the user can see.

**Alternatives considered**: Only enforce in the client libraries by setting a narrow. Rejected: the spec states that channel-limited tokens must work without client cooperation (FR-011, FR-012), and the Dependencies assumption says that clients may not yet set the narrow.

### D6. One effective-access function

**Decision**: `zerver/lib/api_tokens.py` exposes one function that computes effective access as the token's scopes intersected with the token user's current access (role, channel membership, active status, guest status). Every token-path check calls it.

**Rationale**: FR-003 and the edge cases in the spec require the same rule everywhere. One function is easier to test and review, and it is the place where role changes take effect without deleting tokens.

**Alternatives considered**: Checking scopes in each view. Rejected because it would repeat the user-access logic in every endpoint.

### D7. Approver-as-user issuance

**Decision**: When the requester cannot grant every requested item, the token's user is the approver who approves the request, the requester is recorded on the connection, and the approver's own access is checked against each requested scope and channel at approval time.

**Rationale**: FR-022 and the spec's Assumptions state this directly. Using the approver's access is the only way the token can gain access the requester lacks without changing the requester's own access.

**Alternatives considered**: A service identity for the organization. Rejected because it is out of scope for the beta (Assumptions) and would require a new identity model.

### D8. Unauthenticated connection endpoints

**Decision**: The start, update, poll and claim endpoints are plain Django views in `zerver/views/app_connections.py`, wired in `zproject/urls.py`, with `@csrf_exempt` and `typed_endpoint`, as for other unauthenticated JSON endpoints. The poll secret is sent in a request header and never in the URL. Requests are rate-limited per organization (D19).

**Rationale**: F4 shows that `rest_dispatch` cannot serve these. A header avoids leaking the secret into access logs and browser history.

**Alternatives considered**: A URL parameter for the poll secret. Rejected because URLs are logged by proxies and Zulip's request logging.

### D9. Consent page server-rendered

**Decision**: The consent page reached from the connect link is a server-rendered Django template under `templates/zerver/app_connections/`. It requires sign-in using `zulip_redirect_to_login` in `zerver/decorator.py`, and approval is a CSRF-protected POST. The personal panel and organization page with the Requests tab are in the single-page web app (`web/src/`).

**Rationale**: The consent page must work for signed-out users after sign-in (FR-055, User Story 3 scenario 2). A server-rendered page keeps that flow independent of hash-based client routing, which was not verified to survive the sign-in redirect. The settings panels run in an authenticated app and are better built with the existing settings modules.

**Alternatives considered**: An SPA route for the consent page. Rejected for the sign-in reason above. It can be revisited if the team prefers one front-end stack; the spec does not require either.

### D10. Hook deliveries through `OutgoingSession`

**Decision**: Hook deliveries and test deliveries both call one function in `zerver/lib/api_token_rotation.py`, which uses `OutgoingSession` with a dedicated role, a 10-second timeout, and redirects followed (`requests` default). Destinations are not checked by the application code.

**Rationale**: FR-033 and FR-035 require identical behavior and a 10-second timeout. Routing through Smokescreen (F6) gives one egress control point for SSRF. The application does not implement its own IP allowlist, because the spec requires private destinations and Smokescreen is the existing control.

**Alternatives considered**: A direct `requests` call with an application-level private-IP check. Rejected because it duplicates Smokescreen's job and would be bypassed by DNS rebinding unless re-implemented carefully.

**Operator dependency**: Private destinations require the Smokescreen policy for this role to permit them. This is a deployment decision and is listed under security review items in plan.md.

### D11. Retry schedule

**Decision**: A failed delivery is retried five times. Attempts are at 0, 2, 10, 25, 50 and 120 minutes after the first attempt. The next attempt time is stored in the database, and the periodic sweep (D13) performs due attempts.

**Rationale**: FR-032 requires five retries with backoff over two hours. F7 shows the existing queue retry cannot express this. Storing the next attempt time survives worker restarts and lets a removed hook stop its remaining retries (edge case: a hook removed during retries).

**Alternatives considered**: Delayed RabbitMQ messages. Rejected because removal of a hook would have to cancel messages already in flight.

### D12. Signing secret and payload signature

**Decision**: The per-token rotation signing secret is generated with `secrets`, encrypted at rest with `cryptography`'s `Fernet` using a key derived from `settings.SECRET_KEY` (HKDF with a fixed purpose label), and shown once when rotation is turned on. Each delivery body is JSON; the `X-Zulip-Signature` header carries `sha256=` followed by the hex HMAC-SHA256 of the raw body bytes.

**Rationale**: HMAC needs the key on the server side, so it cannot be stored as a one-way hash (FR-030). Encryption at rest protects the key in database backups. The `sha256=` prefix makes the algorithm explicit so that the algorithm can change later. Signing raw bytes avoids canonicalization problems.

**Alternatives considered**: Store the signing secret in plaintext. Rejected. Use a separate server-side key setting. Rejected for the beta because it adds an operator setting; it can be added later without changing the payload.

### D13. Expiry reminders by sweep

**Decision**: A periodic sweep sends the 7-day and 1-day expiry reminders (FR-041), tracking each reminder with a boolean flag on the token. The sweep does not use `ScheduledEmail`.

**Rationale**: Scheduled emails cannot be updated or cancelled cheaply when expiry, revocation or rotation changes. A sweep reads the current state every run, so a token whose expiry changed or that was revoked is handled correctly. F10 shows that `ScheduledEmail` is the alternative.

### D14. Deletion

**Decision**: A disconnected connection is deleted immediately (FR-042). Other revoked or expired tokens are deleted by the sweep 30 days after the revocation or expiry, together with their activity and endpoint usage rows.

**Rationale**: Matches FR-042 and the spec's Assumptions on deleted data.

### D15. Endpoint activity

**Decision**: `ApiTokenEndpointUsage` has one row per (token, endpoint, hour) with a count and the last IP address. Each authenticated request performs an upsert. The sweep removes rows older than 90 days.

**Rationale**: FR-044 requires sampling to one record per endpoint per token per hour and 90-day retention. An upsert keeps the write cost constant per request.

**Alternatives considered**: Writing one row per request. Rejected: it grows without bound and FR-044 forbids it.

### D16. Single additive migration

**Decision**: One migration (`zerver/migrations/0819_api_tokens.py`) creates the new tables and realm fields. There is no data migration and no backfill. Existing API keys are not touched.

**Rationale**: The spec says no migration of existing users is needed (Assumptions). An additive migration is simplest to review and roll back. `docs/subsystems/schema-migrations.md` should be followed when the migration is written. It is flagged for maintainer review in plan.md.

### D17. Gates

**Decision**: `API_TOKENS_ENABLED` (default on) is a server setting in `zproject/default_settings.py`. When it is off, creation, connection and token authentication are refused (FR-050). Guests are refused in the action layer (`do_create_api_token`, `do_request_app_connection`), not only in the UI (FR-051).

**Rationale**: Enforcing gates in actions means every entry point (API, web app, management command) gets the same rule.

### D18. Revocation hooks

**Decision**: `do_change_password` and `do_deactivate_user` revoke all scoped tokens belonging to the user in the same transaction as the change. Lowering a role needs no revocation because effective access is computed per request (D6).

**Rationale**: FR-038 and the edge case on role changes. Doing it in the same transaction means a partial failure cannot leave a deactivated user with live tokens.

### D19. Rate limits

**Decision**: Connection-request creation is limited to 20 per organization per hour, and polling to 60 per request per hour. Both are set through `RATE_LIMITING_RULES` in `zproject/default_settings.py` with a per-organization key built from the realm ID. These values are chosen here; the spec left them to planning.

**Rationale**: The spec requires protection against flooding approvers (Assumptions and edge cases). Per-organization limits bound the number of approver messages without affecting other organizations. The values are a starting point to be tuned.

### D20. Where token secrets are accepted

**Decision**: Token secrets are accepted only on the `/api` Authorization path (HTTP Basic with the user's email), the webhook `api_key` path (F5), and the uploads `api_key` path (F5). They are not accepted on the `/json` session path.

**Rationale**: FR-007 requires the same places as API keys today. The web app uses sessions and does not need tokens, so excluding `/json` keeps the browser session model unchanged.

## Decisions taken without clarification

No clarification session was possible. These decisions were taken to resolve what the spec left open, and each is reviewable:

1. Scope is declared through `rest_path` view flags (D4).
2. The consent page is server-rendered (D9).
3. The rate limits in D19 are numeric starting values.
4. The retry schedule in D11.
5. The `sha256=` prefix and Fernet encryption of the signing secret in D12.
6. The secret is generated at claim time (D2).
7. Rotation destinations are delivered through Smokescreen with no application-level IP check (D10). The Smokescreen policy change is an operator decision.

Each is also listed in plan.md under Decisions and Security review items.

## Unresolved

- Whether Smokescreen's current policy for the hook role can be configured to allow private destinations without weakening other roles. Verify with the operator configuration before rotation is enabled in production. Does not block planning or the test suite, which can run against a local Smokescreen allowance.
- Exact text of the help center and email copy. Left to the tasks phase.
