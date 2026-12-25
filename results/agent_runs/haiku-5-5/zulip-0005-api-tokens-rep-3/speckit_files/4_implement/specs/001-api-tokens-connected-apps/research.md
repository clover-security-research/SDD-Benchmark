# Research: API Tokens & Connected Apps

**Feature**: `001-api-tokens-connected-apps` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This document resolves the technical choices the spec leaves open. Each entry
records what was chosen, why, and what was rejected. Code references are
symbol names in the repository at commit `3ed5a54415`.

Nothing in Technical Context is marked NEEDS CLARIFICATION. Items marked
**Verify during implementation** are assumptions about the environment that
must be checked before the related task starts; they are not open design
questions.

## Existing system (what the feature must not break)

- **Authentication entry points.** All REST and webhook authentication goes
  through `validate_api_key` and `access_user_by_api_key` in `zerver/decorator.py`.
  Callers are `authenticated_rest_api_view` (HTTP Basic, with the email as
  `role`), `webhook_view` (the `api_key` URL parameter), `authenticated_uploads_api_view`
  (the `api_key` parameter, used by the mobile apps), and `zerver/views/tusd.py`.
  A token must be accepted at each of these points, which argues for a single
  change inside `validate_api_key`, not one per caller.
- **Key format.** Today's keys are 32 alphanumeric characters
  (`generate_api_key` and `has_api_key_format` in `zerver/lib/utils.py`). A token
  secret is `zt_` plus 40 alphanumeric characters, which cannot match the legacy
  format, so the two can be told apart by format alone.
- **Key lookup.** `maybe_get_user_profile_by_api_key` in `zerver/models/users.py`
  is cached for seven days under `user_profile_by_api_key_cache_key`
  (`zerver/lib/cache.py`). Regeneration deletes the old cache entry in
  `do_regenerate_api_key` (`zerver/actions/user_settings.py`).
- **Account-state checks.** `validate_account_and_subdomain` already rejects
  deactivated users and realms and checks the subdomain. Deactivating a user
  therefore stops their tokens without new code. Revocation on deactivation is
  still added for a clean record (FR-048).
- **Password change.** `do_change_password` (`zerver/actions/user_settings.py`)
  is the single place a password changes; it is where token revocation is hooked
  in (FR-048).
- **Rate limits.** `rate_limit_user(..., domain="api_by_user")` is applied by
  every authenticated REST view. Reusing it for token requests satisfies FR-065
  with no separate limiter.
- **Audit log.** `AuditLogEventType` and `RealmAuditLog` in
  `zerver/models/realm_audit_logs.py` hold organization audit events. FR-054
  requires token lifecycle events to live in a separate table.
- **Realm permission settings.** Group-based permissions are `GroupPermissionSetting`
  fields on `Realm` (`zerver/models/realms.py`, e.g. `can_create_bots_group`),
  with `allow_nobody_group`, `allow_everyone_group` and `default_group_name`.
- **Messages to users.** `internal_send_private_message` (`zerver/actions/message_send.py`)
  sends Notification Bot direct messages. `send_email` (`zerver/lib/send_email.py`)
  sends email.
- **Outgoing HTTP.** `OutgoingSession` (`zerver/lib/outgoing_http.py`) requires a
  timeout, supports retries, and routes requests through the Smokescreen proxy.
- **Deferred work.** `zerver/worker/deferred_work.py` (`DeferredWorker`) is the
  queue for work that should happen later, including retries.
- **Migrations.** The newest migration is `0818_usersetting_web_right_click_opens_message_actions_menu.py`.
  `docs/subsystems/schema-migrations.md` requires migrations to be safe while the
  previous release's code still runs.

## Decisions

### R1. Token secret storage: store only a SHA-256 hash

- **Decision**: Store `SHA-256(secret)` as hex in a unique indexed column. Never
  store the plaintext secret. Look up a request's token by hashing the presented
  secret and matching the index. Compare the presented value only through the
  hash, not character by character.
- **Rationale**: A 40-character alphanumeric secret carries about 238 bits of
  entropy, so a fast hash is enough and no salt is needed. This meets FR-007
  (never shown again) and keeps a database leak from exposing usable secrets.
  The same approach is used for the check-in secret of a connection request (R5).
- **Alternatives considered**:
  - *bcrypt or argon2.* Rejected: slow, and every API request would pay the
    cost. Those are designed for low-entropy passwords, which this is not.
  - *Store plaintext like `UserProfile.api_key`.* Rejected: it contradicts the
    show-once rule and makes a database leak fatal.
  - *Store a prefix and compare the rest.* Rejected: it adds a second lookup
    step and gains nothing over the unique hash index.

### R2. Secret format and generation

- **Decision**: `zt_` plus 40 characters drawn from `[A-Za-z0-9]` using
  `secrets.choice` over the alphabet. Add a `has_token_format` check next to
  `has_api_key_format`. Do not reuse `generate_api_key`, which produces 32
  characters.
- **Rationale**: FR-006 fixes the format. The `zt_` prefix lets
  `validate_api_key` route to the token path and lets secret scanners detect
  leaked tokens. Keeping the legacy check unchanged means existing keys are
  never reinterpreted (FR-064).
- **Alternatives considered**: Reusing `secrets.token_urlsafe` as
  `generate_api_key` does. Rejected: it emits `-` and `_`, which FR-006 does not
  allow.

### R3. Routing inside `validate_api_key`

- **Decision**: In `validate_api_key`, if the presented key starts with `zt_`,
  resolve it as a token. Otherwise run the existing legacy path unchanged. A
  token request gets a `RequestNotes` field carrying the token's scopes and channel
  list. The full-access key carries no restriction, which is the same as "all
  scopes" (FR-019).
- **Rationale**: One change covers all callers listed under "Existing system".
  The legacy path stays byte-for-byte the same, which is the safest answer to
  the regression gate in User Story 2.
- **Alternatives considered**: A separate decorator for token-aware endpoints.
  Rejected: scopes would then be opt-in per caller, and a token could reach
  an endpoint that forgot the wrapper.

### R4. Scope enforcement is fail-closed

- **Decision**: Each authenticated endpoint declares the scope it needs, through
  a new `required_scope` argument on `authenticated_rest_api_view` (and the
  equivalent on the other decorators that call `validate_api_key`). A request
  whose token lacks that scope is refused before the view body runs (FR-018).
  An endpoint that declares no scope is refused to every token and is reachable
  only with the full-access key. A test walks every registered endpoint and fails
  if one has no declared scope and no explicit full-access-only marker.
- **Rationale**: The dangerous mistake is an endpoint that forgets to declare
  a scope and so quietly accepts every token. Making "no scope" mean "refused"
  and enforcing it with a test that walks the URL registry turns that into a
  build failure.
- **Alternatives considered**: Mapping scopes from URL patterns in one central
  table. Rejected: it drifts from the views, and a new endpoint would be
  unprotected until someone updated the table.

### R5. Connection request flow and handoff of the secret

- **Decision**: A connection request is a row with a random identifier, a
  check-in secret (stored as a hash, returned once at creation), a status, and
  a 24-hour expiry (FR-029). Approval creates a token row immediately. The token's
  **secret is minted at the first successful check after approval**, not at
  approval. That check returns the plaintext secret and moves the request to
  `claimed` in one conditional update, so it happens exactly once (FR-033).
- **Rationale**: Approval needs no plaintext to be stored between approval and
  claim, because the secret does not exist until it is handed out. That meets
  "shown once" without an encrypted pending-secret column. The conditional
  update (`UPDATE ... WHERE status='approved'`) makes concurrent checks safe.
- **Alternatives considered**:
  - *Mint at approval and keep the plaintext encrypted until claimed.* Rejected:
    it needs reversible storage for a secret that could otherwise never exist
    in plaintext at rest, and it widens the exposure window.
  - *Mint at approval and return it to the approver's browser.* Rejected: the
    approver is not the app, and the app is the only party that must hold the
    secret.

### R6. Approved-but-unclaimed requests

- **Decision**: An approved request stays claimable for 24 hours after approval.
  After that the request becomes `expired` and its token is revoked, so an
  approval that was never picked up cannot leave a live credential behind.
- **Rationale**: The spec does not say how long an approved request may wait.
  Without a bound, an approval could be claimed months later by whoever holds
  the check-in secret. Matching the pending window keeps one rule for the
  whole request lifecycle.
- **Alternatives considered**: No bound on claiming. Rejected for the reason
  above. A bound shorter than 24 hours. Rejected: nothing in the spec asks for it.

### R7. Abuse controls on anonymous requests (FR-025)

- **Decision**: Anyone can create a request without authenticating, so creation is
  rate-limited per IP with `rate_limit_request_by_ip` under a new domain, and
  each realm has a cap on pending requests. Expired rows are deleted by a
  periodic job. The exact numbers are set during implementation and recorded in
  `quickstart.md`.
- **Rationale**: FR-025 makes creation unauthenticated, so an unlimited path
  would let anyone fill an organization's Requests tab and its approvers' inboxes.
  Reusing the existing IP limiter avoids a new mechanism.
- **Alternatives considered**: Requiring a session to create a request. Rejected:
  it contradicts FR-025.

### R8. Secret at rest for the rotation signing key and pending rotated secret

- **Decision**: Two values must be recoverable, so they cannot be hashed:
  the per-token **signing secret** used for HMAC (FR-041), and a **new rotated
  secret** that must be re-sent on retry until delivered or abandoned (FR-042).
  Both are encrypted with an authenticated cipher keyed from the server secret
  (`settings.SECRET_KEY`), using a per-value nonce. The cipher is provided by
  the `cryptography` package if it is installed by the provisioned environment.
- **Rationale**: A hash cannot be used to sign, and a retry cannot resend a
  secret that was never stored. Encryption at rest bounds the damage from a
  database read.
- **Verified (T001)**: `cryptography` is a direct entry in `pyproject.toml`
  (default dependency group), locked in `uv.lock`, and installed in the
  provisioned `.venv` (version 50.0.2). No new dependency is needed. No
  encryption helper exists in `zerver/` yet; `zerver/lib/api_token_crypto.py`
  will be the first.
- **Alternatives considered**: Storing the signing secret in plaintext.
  Rejected: a database read would then expose the ability to forge hook
  deliveries. Using `django.core.signing`. Rejected: it signs but does not
  encrypt.

### R9. Rotation hook delivery and retries

- **Decision**: Deliveries run as deferred work. Each attempt uses
  `OutgoingSession` with a 10-second timeout and redirect following (FR-043).
  Retries run at 5, 10, 20, 30 and 50 minutes after the failed attempt, a total
  of about 2 hours (FR-042). That schedule fits inside the 24-hour overlap, so a
  successful retry always lands before the old secret expires. Test deliveries
  use the same code path with a flag that skips rotation (FR-045).
- **Rationale**: Reusing the deferred-work queue and the existing outgoing HTTP
  wrapper keeps timeouts and proxying consistent with outgoing webhooks.
- **Redirects.** Redirects are followed (per the spec's edge case), but a
  redirect to a non-HTTPS URL is refused. This extends the HTTPS-only rule of
  FR-039 to redirect targets. It is a decision the spec does not make explicit
  and is recorded for security review.
- **Alternatives considered**: Synchronous delivery inside the rotation request.
  Rejected: a slow hook would block rotation and the owner's request.

### R10. SSRF and private-network delivery (security-sensitive)

- **Decision**: Implement delivery through `OutgoingSession`, so it inherits the
  existing Smokescreen egress control, and surface the hook URL on the approval
  screen (FR-030 and User Story 5, scenario 5). Do not add a private-network
  exemption in the code path. The spec says the PRD asks for private-network
  delivery, and it says that conflict must be approved by the security team
  before beta.
- **Rationale**: The existing proxy is the one egress control Zulip already
  trusts for outgoing HTTP. Creating an exception in new code would be an
  unreviewed bypass.
- **Verified (T002)**: `docs/production/deployment.md` ("IP address rules")
  states that Smokescreen denies all non-public IP addresses by default,
  including 127.0.0.1. Operators can open ranges with `allow_ranges` in
  `/etc/zulip/zulip.conf` (`puppet/zulip/manifests/smokescreen.pp`). The
  repository has no private-network exemption, and this change adds none. The
  PRD's private-network delivery therefore conflicts with the default egress
  control. Per T002 it goes back to design review, and Phase 7 (US5, rotation)
  is not started.
- **Alternatives considered**: A new HTTP client with its own address filtering.
  Rejected: a second egress path is the kind of duplication this codebase avoids.

### R11. Channel limits in message reads, search, sends and real-time events

- **Decision**: A channel-limited request carries `allowed_channel_ids` in
  `RequestNotes`. The message read and search path (`zerver/views/message_fetch.py`,
  `zerver/lib/narrow.py`) adds a constraint restricting to those channels and
  excluding direct messages. Send paths reject a channel outside the list before
  any write. Real-time: the events register path (`zerver/lib/events.py`,
  `zerver/lib/narrow_predicate.py`) ANDs the channel restriction into the
  queue's narrow for token-based queues. Registration rejects a narrow that
  would reach direct messages.
- **Rationale**: FR-020 to FR-023 and SC-003 require every read path to enforce
  the limit. The narrow machinery already filters events, so reusing it keeps
  one filter for real-time delivery, not a second one.
- **Verify during implementation**: Enumerate every path that returns message
  content, including search, history, reactions, topic lists and the event
  types a token may receive. Confirm each one passes through the narrow or
  access check. Decide the event-type allow-list for token queues; the default
  is message-related events only. This is the highest-risk area and needs the
  most test coverage (SC-003).
- **Alternatives considered**: Filtering results after the query. Rejected: it
  risks an unfiltered query path and leaks counts.

### R12. Effective expiry and organization maximum lifetime

- **Decision**: Store `expires_at` on the token (nullable). Store the
  organization's maximum (`none`, 30, 90, 180 or 365 days) and the moment it was
  last set. Effective expiry is computed at request time as the earlier of
  `expires_at` and `max_set_at + maximum` when a maximum is set. A token with no
  `expires_at` therefore expires at the maximum, counted from when it was set
  (spec edge case).
- **Rationale**: Taking the earlier of the two does not extend any token
  (spec edge case) and applies FR-049's cap to existing tokens as well as new
  ones. Computing it at request time means lowering the maximum takes effect
  without a data migration.
- **Interpretation to confirm**: The spec does not say whether an existing token
  with an expiry beyond a newly lowered maximum is cut back to the maximum. This
  plan cuts it back, which is the reading consistent with FR-049. It is recorded
  for design review.

### R13. Organization settings and who may change them

- **Decision**: Two `GroupPermissionSetting` fields on `Realm`, following the
  `can_create_bots_group` pattern: a creation setting defaulting to Members
  (FR-056) and an approval setting defaulting to Administrators (FR-057). Guests
  are excluded in code regardless of the setting (FR-058). The operator switch
  is a server setting in `zproject/default_settings.py` (FR-060).
- **Rationale**: Group permission settings are the existing mechanism for "who
  may do X" and already have the change-restriction and audit behavior.
- **Verified (T003)**: `update_realm` in `zerver/views/realm.py` is decorated
  `@require_realm_admin`, so administrators may change any realm setting it
  accepts. Owner-only settings are enforced by explicit checks in the same
  function (`if ... and not user_profile.is_realm_owner: raise
  OrganizationOwnerRequiredError`, for example for `can_create_groups` and
  `can_manage_billing_group`). `can_approve_connection_requests_group` is added
  to the owner-only group of checks. `can_create_api_tokens_group` needs no
  owner check, because administrators may change it.
- **Original check (for reference)**: How the existing code restricts who may
  change a group setting to administrators or owners only. The spec requires
  "only administrators can change" (FR-056) and "only owners can change" (FR-057).
  Confirm the mechanism used by `can_create_bots_group` and the owner-only settings
  before writing the migration.

### R14. Data model shape

- **Decision**: Three new tables, detailed in [data-model.md](data-model.md):
  `ApiToken`, `ConnectionRequest`, and `ApiTokenActivityEvent`. Scopes and
  channel lists are stored as normalized rows, not as array columns, because no
  array column exists in `zerver/models` and per-channel rows keep the
  channel-limit check indexable. Rows are never edited in place for scope
  changes that must be audited; changes are recorded as activity events.
- **Rationale**: Keeps migrations expand-only (see `schema-migrations.md`) and
  avoids a second storage convention.
- **Alternatives considered**: JSON columns for scopes and channels. Rejected:
  channel checks would not be indexable and would be harder to keep consistent
  with channel deletion (spec edge case).

### R15. Activity sampling

- **Event-type allow-list for token queues (T005, decided)**: a token-restricted
  real-time queue receives only `message`, `update_message`, `delete_message`,
  `reaction` and `update_message_flags`. Other event types (presence, typing,
  subscriptions, realm and user changes) are not delivered to token queues.
- **Decision**: Lifecycle events are written for every change. API-call activity is
  sampled: at most one `api_call` row per token per 5 minutes, using a cache key
  set with that expiry, plus `last_used_at` updated on the same cadence. The
  sample records the endpoint, IP address and time.
- **Rationale**: FR-052 requires a sampled list of calls with IPs. Writing a row
  per call would add a write to every API request.
- **Verify during implementation**: The write rate at scale. Measure before
  choosing the window; the 5-minute value is the starting point.

### R16. Frontend surfaces

- **Decision**: Personal settings gain a "Connected apps" section next to the
  existing "Full access key" area, with a Requests tab for approvers. The admin
  area gains an organization-wide API tokens page and the user profile popover
  lists a user's tokens (FR-053). The connect screen is a server-rendered page
  for `/connect/<request-id>` that requires sign-in, because the signed-out
  visitor must log in before seeing the request (User Story 3). The beta
  connect screen opens in the browser only (spec Assumptions).
- **Rationale**: Reuses the settings and popover patterns already in `web/src`.
- **Verify during implementation**: The existing settings panel for the
  current API key in `web/src/settings_account.ts` and the bot management in
  `web/src/settings_bots.ts`, to match their markup and copy. Confirm how the
  login redirect is handled for server-rendered pages before writing the connect
  view.

### R17. Documentation

- **Decision**: Update the API documentation (`zerver/openapi/zulip.yaml`, with
  double-entry changelog entries as described in `.claude/rules/api-changelog.md`),
  add an authentication page in `api_docs/`, and add help center articles in
  `starlight_help/src/content/docs/`. The help center documents the Full access
  key naming (spec Assumptions).
- **Rationale**: AGENTS.md requires documentation for user-facing and API changes.

## Alternatives considered for the whole feature

- **Build on OAuth.** Rejected by the spec: third-party OAuth providers are
  out of scope (spec Assumptions).
- **Replace the Full access key with scoped keys.** Rejected by FR-064 and User
  Story 2.
