# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` (directory name only; no branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add scoped, expiring, optionally channel-limited credentials ("API tokens") next to the
existing per-user API key, plus a one-click connection flow for apps, approval by
administrators, automatic rotation to a customer-side hook, and organization-wide
visibility and revocation. The existing per-user and per-bot API keys keep working
unchanged and become the **Full access key** with every scope.

Technical approach (from [research.md](research.md)):

- **Authentication**: token secrets (`zt_` + 40 alphanumeric characters) are accepted only
  on `/api` paths, through the existing HTTP Basic path in `validate_api_key`
  (`zerver/decorator.py`). Lookup is by SHA-256 hash of the secret. The full secret is never
  stored.
- **Authorization**: each REST handler declares the scope it needs. A token request for an
  undeclared handler, or for a scope it does not hold, is refused before the view runs. The
  effective access is computed per request as scopes ∩ the owner's current abilities.
- **Channel limits**: enforced in the shared access helpers (`access_message`,
  `access_stream_by_id` and related helpers), in message-fetch narrows, and in the event-queue
  filter (`ClientDescriptor`). Channel-limited tokens are refused on any handler not marked as
  channel-aware (fail closed). Direct messages are never visible to a channel-limited token.
- **Connections**: a new connection-request table served by unauthenticated `/api` endpoints
  (start, poll, update) and a signed-in web screen (connect, approve, decline).
- **Rotation and hooks**: a periodic scheduler and queue worker. Deliveries go through
  `OutgoingSession` (`zerver/lib/outgoing_http.py`) for enforced timeouts and redirect
  handling.
- **Activity and audit**: a token-activity table (not `RealmAuditLog`, per FR-055), with
  sampled endpoint records kept for 90 days.

## Technical Context

**Language/Version**: Python 3 (Django backend, the version pinned in the repository's
`pyproject.toml`/`uv.lock`); TypeScript for the web app; Handlebars templates for the web app.

**Primary Dependencies**: Django, Django REST-style `rest_path` routing in `zerver/lib/rest.py`,
`requests` through `OutgoingSession`, the existing queue workers in `zerver/worker/`, Tornado
for the event system (`zerver/tornado/`). No new third-party dependency is planned, except
possibly `cryptography` for encrypting rotation signing secrets (see research.md, decision R4);
if it is not already installed, it requires the dependency process in `docs/subsystems/dependencies.md`.

**Storage**: PostgreSQL (new tables, one migration per model group), memcached for the
token-lookup cache, RabbitMQ queues for hook delivery and notifications.

**Testing**: Django backend tests run with `./tools/test-backend`; the JavaScript suite runs with
`./tools/test-js-with-node`; API documentation is checked by the OpenAPI tests in
`zerver/openapi/`; UI changes are verified with the visual-test skill and the checklist in
`.claude/rules/ui-testing.md`.

**Target Platform**: Zulip server (Linux, Django/Tornado/RabbitMQ/PostgreSQL deployment) and the
Zulip web app in current browsers.

**Project Type**: Web application (server API, web app settings screens, and a public connect
page), with changes to the event system.

**Performance Goals**: Token authentication adds no database query on a cache hit. Last-used
timestamps are written at most once per token per minute. Rotation of one token completes in
under 1 minute for 99% of runs (SC-005). Hook delivery times out after 10 seconds (FR-039).

**Constraints**:
- No change to existing key authentication for existing users, bots and integrations (FR-061).
- A token never grants more than its owner can do in the web app (FR-003).
- Revocation, deactivation and password change take effect on the next request (FR-044 to FR-046).
- Token-lookup results are never cached beyond the next revocation (see research.md, decision R3).
- Token authentication is refused for web-session (`/json`) requests.
- Lifecycle events are kept out of `RealmAuditLog` (FR-055).

**Scale/Scope**: Per organization. Up to 50 active tokens per human user and 10 per bot (FR-009).
About 135 `rest_path` routes in `zproject/urls.py` must each declare a scope or be marked
session-only. Nine scopes (FR-002).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, with no ratified
principles or governance rules. There is therefore no constitution gate to evaluate. The checks
below use the repository's own rules in `AGENTS.md` ("When to Pause and Discuss") and
`.claude/rules/`.

| Check | Status | Notes |
|---|---|---|
| Security-sensitive code | REVIEW REQUIRED | Authentication, authorization and hook delivery. Security review before beta (spec Assumptions; see research.md decisions R5, R6). |
| Database migrations | REVIEW REQUIRED | New tables and realm columns. Follow `docs/subsystems/schema-migrations.md`. The migration plan is in data-model.md. |
| Several subsystems at once | REVIEW REQUIRED | Auth, access control, event system, settings, notifications, outbound HTTP, web app. Delivery is phased (see Phasing below) so each phase is reviewable. |
| Performance implications | RESOLVED | Cache-backed lookup and rate-limited last-used writes (research.md, R3, R7). |
| API compatibility | RESOLVED | Additive only. Existing keys and endpoints are unchanged (FR-061). API docs go in `zerver/openapi/zulip.yaml` with changelog entries (contracts/rest-api.md). |
| Unjustified complexity | PASS | The only extra mechanisms (scope declarations, channel-aware marking, activity table) follow from FR-004, FR-012 and FR-055. The alternatives are rejected in research.md. |

**Result**: PASS, with the REVIEW REQUIRED items recorded as blocking gates for beta, not for
planning. None of them is a constitution violation.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output: decisions R1 to R8 and the codebase facts behind them
├── data-model.md        # Phase 1 output: entities, fields, migration plan, state transitions
├── quickstart.md        # Phase 1 output: how to validate the feature end-to-end
├── contracts/           # Phase 1 output
│   ├── rest-api.md      # Token authentication, scopes, endpoints and error behavior
│   ├── connection-flow.md  # Connection request API and connect screen
│   └── rotation-hook.md # Rotation hook delivery format and signature
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/models/api_tokens.py          # NEW: ApiToken, ApiTokenChannel, ConnectionRequest, ApiTokenActivity
zerver/models/realms.py              # ADD: can_create_api_tokens_group, can_approve_app_connections_group,
                                     #      max_api_token_lifetime_days
zerver/migrations/XXXX_api_tokens.py # NEW: schema migration (see data-model.md)

zerver/lib/api_tokens.py             # NEW: secret generation, hashing, lookup, effective-access computation
zerver/lib/api_token_scopes.py       # NEW: scope catalog and the scope check used by rest dispatch
zerver/lib/api_token_rotation.py     # NEW: rotation, hook delivery, signing
zerver/lib/api_token_connections.py  # NEW: connection requests, approval, claim
zerver/lib/rest.py                   # CHANGE: scope declarations on handlers; token-aware dispatch
zerver/decorator.py                  # CHANGE: validate_api_key accepts zt_ secrets on /api only
zerver/lib/streams.py, zerver/lib/message.py
                                     # CHANGE: channel-limit checks in the shared access helpers
zerver/lib/narrow*.py, zerver/views/message_fetch.py
                                     # CHANGE: channel restriction in history and search
zerver/tornado/event_queue.py, zerver/tornado/views.py
                                     # CHANGE: channel filter on token-owned event queues
zerver/actions/api_tokens.py         # NEW: do_create_api_token, do_rotate, do_revoke, do_approve, ...
zerver/actions/user_settings.py      # CHANGE: revoke tokens on password change (do_change_password)
zerver/actions/users.py              # CHANGE: refuse tokens on user deactivation (or check owner state per request)
zerver/worker/api_token_hooks.py     # NEW: queue worker for rotation hook deliveries
zerver/lib/management or periodic job # NEW: scheduler for rotation, expiry reminders, cleanup
zerver/views/api_tokens.py           # NEW: settings, admin and connect views (web session)
zerver/views/api_token_connections.py# NEW: unauthenticated connection API (start, poll, update)
zproject/urls.py                     # ADD: routes for the views above
zproject/default_settings.py         # ADD: API_TOKENS_ENABLED server switch (default True)

web/src/settings_api_tokens.ts       # NEW: API tokens and Connected apps settings tab
web/src/settings_connected_apps_admin.ts  # NEW: organization Requests and all-tokens view
web/templates/settings/api_token*.hbs     # NEW: templates for the above
web/src/connect_app.ts (and page template) # NEW: connection screen for signed-in users

zerver/openapi/zulip.yaml            # CHANGE: new endpoints and schema, with changelog entries
api_docs/api-keys.md                 # CHANGE: token authentication and scopes
starlight_help/src/content/docs/     # NEW/CHANGE: help-center articles for tokens and connected apps

zerver/tests/test_api_tokens*.py     # NEW: backend tests (per phase, see tasks)
web/tests/                           # NEW: frontend tests, in the format of existing files there
```

**Structure Decision**: This is a single web application (Django server, TypeScript web app,
public API), so the feature follows the existing layout: models in `zerver/models/`,
business logic in `zerver/lib/` and `zerver/actions/`, views in `zerver/views/`, routes in
`zproject/urls.py`, settings UI in `web/src/` and `web/templates/settings/`. Token logic lives
in its own modules, not in the existing user or bot modules, because it is security-sensitive
and must be easy to review on its own. Files marked NEW are created by the implementation
phase; the exact names are fixed by tasks.md.

## Phasing

Implementation is split into phases that each leave the codebase working and can be reviewed
separately. Each phase maps to spec user stories. Commit granularity is set by tasks.md.

1. **Foundations**: models, migration, server switch, realm settings, token hashing and lookup,
   the scope declaration mechanism, and the fail-closed rule for undeclared handlers. Covers
   US1 authentication and FR-003 to FR-011. No UI yet.
2. **Channel limits**: channel restriction in access helpers, history, search and events, and
   the token-to-channel list API (FR-012 to FR-018). Covers US2.
3. **Settings UI for personal tokens**: create, list, revoke, rotate-secret-view rules (FR-005),
   zuliprc download. Covers US1 acceptance UI.
4. **Connection flow**: connection requests, poll and claim, the connect screen, approval and
   Requests tab, Notification Bot messages, connection receipts (FR-019 to FR-028, FR-029 to
   FR-032, FR-053). Covers US3, US4, US7.
5. **Rotation and hooks**: rotation scheduler, signed delivery, retries and failure messages,
   test delivery (FR-033 to FR-041). Covers US5.
6. **Visibility and lifecycle**: admin lists, Activity view, expiry reminders, deactivation and
   password-change revocation, maximum lifetime, retention cleanup (FR-042 to FR-052). Covers US6
   and US8.

Phases 1 and 2 are the MVP (US1 and US2). Each phase needs its own security review before merge,
because each touches authorization.

## Decisions taken without a reviewer

Nobody was available to answer questions during planning. The decisions below were made from
the codebase and the spec. Each is also recorded in research.md with its rationale and
alternatives.

- **R1 Secret storage**: store only a SHA-256 hash of each token secret plus its last four
  characters. Differs from the existing plaintext `UserProfile.api_key`, which is kept as is.
- **R2 Scope enforcement**: declared per handler in `rest_path`, with a test that fails for any
  undeclared handler. Token requests are accepted only on `/api` paths.
- **R3 Revocation and caching**: token rows are cached with explicit invalidation on rotation,
  revocation, expiry and owner changes. They are not cached under the 7-day TTL used for user
  profiles.
- **R4 Rotation signing secret**: stored encrypted at rest, because every delivery must be signed
  with it. The encryption key comes from server settings. Flagged for security review.
- **R5 Private-network hook delivery**: spec Assumptions say hooks reach private addresses. The
  decision is that this is allowed only when the operator sets a server switch
  (`API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS`, default off). Flagged for security review, because
  the outbound path is designed to restrict destinations.
- **R6 Connection receipt email**: includes the zuliprc secret as the PRD requires. Kept, and
  flagged as a blocking security review. The change to a link can be made without a data
  migration.
- **R7 Last-used and activity writes**: last-used is updated at most once per minute per token.
  Endpoint activity is sampled to one record per (token, endpoint, IP, hour), kept 90 days.
- **R8 Feature switch**: `API_TOKENS_ENABLED` in `zproject/default_settings.py`, default True,
  as the spec requires (FR-059).

- **T001 (cryptography)**: already a runtime dependency. It is listed in the `prod` group of `pyproject.toml` ("For encrypting a login token to the desktop app") and imported by `zerver/views/auth.py`, so no new dependency is added for R4.
- **T002 (owners-only group change)**: the existing check is the inline `if ... not user_profile.is_realm_owner: raise OrganizationOwnerRequiredError` block in `update_realm` in `zerver/views/realm.py`. Administrators-only is the view's admin decorator. No new helper is added; the change to `can_approve_app_connections_group` must join the owner block when the realm view is wired up (later phase).
- **T004 (scope storage)**: `ApiToken.scopes` and `ConnectionRequest.requested_scopes` are `ArrayField(CharField(32))`, not a bitmask, so the stored values stay greppable. `ApiTokenActivity.endpoint` is `varchar(200)`.
- **T004 to T007 (delete behavior)**: `ApiToken.owner`, `realm`, `created_by` and `ApiTokenChannel.api_token` cascade. `requester`, `approved_by`, `acting_user`, `ConnectionRequest.api_token` and `ConnectionRequest.existing_connection` set NULL, so request history survives token removal.
- **T008 and T009 (nullable realm group columns)**: `can_create_api_tokens_group` and `can_approve_app_connections_group` are `null=True`, following the first step of the `can_set_topics_policy_group` precedent (0714 to 0716). A separate data migration, `0820_set_default_values_for_api_token_group_settings`, backfills existing realms; it is the only place the new columns are written on existing rows. The NOT NULL step must be a later migration, after code that populates the columns is deployed. Needs migration review.
- **T009 (migration name)**: `0819_api_tokens.py`, one atomic schema migration with the three realm columns, the four tables, their indexes and the unique constraint. The backfill is `0820` with `atomic = False`, because Django defers realm FK and index DDL to the end of a transaction, and PostgreSQL rejects that DDL after an UPDATE on `zerver_realm` in the same transaction.
- **T010 (scope check)**: `api_token_has_scope` is plain membership. Scopes are independent, as the spec's Assumptions say.
- **T011 (secret generation)**: `zt_` followed by 40 characters drawn with `secrets.choice` over ASCII letters and digits, so every character is uniform. The existing `generate_api_key` trims `token_urlsafe` output instead.
- **T012 and T014 (token path)**: a token secret is handled by `access_user_by_api_token`, which is reached only when the key matches `has_api_token_secret_format`. It refuses any path that does not start with `/api`, as contracts/rest-api.md section 1 requires. `has_api_key_format` is left unchanged because `zerver/views/auth.py` uses it for the desktop login token.
- **T012 (owner state)**: the token row may come from cache, so the owner is read through `get_user_profile_by_id`, which the user-profile cache flushes on deactivation. Every refusal raises `UserProfile.DoesNotExist` and becomes `InvalidAPIKeyError`, as wrong keys do.
- **T013 (token cache)**: rows are cached for one hour under `api_token_by_secret_hash`, not the 7-day user-profile TTL. Rotation must call `delete_api_token_caches` both before and after the save, because the old current hash moves to `previous_secret_hash`. Revocation, expiry and channel changes rely on that same invalidation.
- **T015 (feature switch)**: checked in `access_user_by_api_token` before any lookup, so a disabled switch returns the same `Invalid API key` as a wrong key. Existing keys are not affected.
- **T016 (last-used write)**: `record_api_token_use` runs after the owner and email checks in `access_user_by_api_token`, and writes at most once per minute per token, then clears the cached row. It runs before the scope check that T018 adds, so a scope refusal can still update `last_used_at`. Revisit when T018 lands.
- **T017 (flags)**: scope names, `session_only`, `channel_aware` and `unauthenticated` are plain strings in the existing view-flag sets, as the other flags are. `rest_path` asserts that a handler declares at most one scope and is not both scoped and session-only. `unauthenticated` is declared but has no dispatch behavior yet; T060 adds it.
- **T018 (where the token check runs)**: `authorize_api_token_view` in `zerver/lib/rest.py` wraps the handler inside the authentication decorators, so it runs after authentication and before the view. `access_user_by_api_token` refuses tokens unless `rest_dispatch` set `RequestNotes.rest_dispatch_view_flags`. This also refuses tokens on webhook views, which contracts/rest-api.md §1 says should accept them; that gap needs a later decision.
- **T018 (error codes)**: a scope the token lacks returns `API_TOKEN_SCOPE_MISSING` (403, names the scope). A session-only or undeclared handler, or a channel-limited token on a handler not marked `channel_aware`, returns `API_TOKEN_ENDPOINT_NOT_ALLOWED` (403). The HTTP status is 403 because the contract leaves it open. The OpenAPI entries are not written yet.
- **T018 (last-used order)**: `record_api_token_use` moved out of `access_user_by_api_token` into the handler wrapper, after the scope check. A refused request no longer updates `last_used_at`. This resolves the T016 note.
- **T019 to T023 (scope mapping)**: each handler maps to one scope by its action. Reads (including mark-read, message flags, reports, render and read receipts) are `messages:read`. Sends, reactions, typing, uploads, calls, the stream email address and submessages are `messages:send`. Edits, moves, deletes, in-topic deletes and attachment removal are `messages:manage`. Mute and unmute are `users:manage`. Avatars are `users:read`. Analytics chart data is `organization:manage`, as admin statistics.
- **T019 to T023 (session-only)**: personal settings and profile data, alert words, navigation views, own status and presence, own avatar, push and device registration, fetching or regenerating the own API key, bot storage, billing under `corporate/urls.py`, and the legacy mobile routes are `session_only`. None fits the nine scopes, and the fail-closed rule applies.
- **T019 to T023 (route count)**: 188 method entries across 148 `rest_path` calls: 135 in `zproject/urls.py`, 6 in `analytics/urls.py`, 6 in `corporate/urls.py`, and 1 in `zproject/tornado_urls.py`. The T024 test walks all four, so the count is larger than the roughly 135 in the task text.
- **T019 to T023 (events)**: `/api/v1/events` is `messages:read`, as contracts/rest-api.md §2 says real-time events fall under it. The event stream also carries non-message event types, so this needs security review. Channel-limited tokens are refused on it until its channel filter lands.
- **T019 to T023 (member and role changes)**: writes to users, bots, invites, user groups and user statuses set by an administrator are `users:manage`. Reads of the same data are `users:read`. The owner's own abilities are still checked per view.
- **T023 (scope of the write)**: the declarations are in `zproject/urls.py` and the other three route modules, not in each handler module. That keeps every declaration next to its route, and the completeness test covers all four modules.
- **T008 fix (realm group settings)**: `can_create_api_tokens_group` and `can_approve_app_connections_group` were missing from `RealmUpdateDictData` in `zerver/lib/event_types.py` and from the parameters of `update_realm`. The existing realm update tests failed on that. The two parameters were added, and `can_approve_app_connections_group` joins the owner-only block, as FR-057 and the T002 note require. `can_create_api_tokens_group` is admin-only through the view's existing admin check, as FR-056 requires.
- **T024 and T025 (test design)**: the completeness test walks the main and Tornado urlconfs and checks each handler's flags. The authentication tests compare each refusal with the wrong-key response, so a client cannot tell the refusals apart.
- **T030 (expiry cap)**: when `Realm.max_api_token_lifetime_days` is set, a missing or later expiry is capped silently to the maximum, as US1 scenario 5 says. An expiry already in the past is refused. The API takes `expires_at` as a Unix timestamp in seconds, as scheduled messages do.
- **T030 and T032 (create permission)**: `user_can_create_api_tokens` in `zerver/actions/api_tokens.py` is the one check for the group and guest rules. The create action and the list response both use it, so the settings page hides the form exactly when creation is refused.
- **T032 (route placement)**: the token endpoints are in `web_only_json_patterns` in `zproject/urls.py`, served under `/json` only, not `/api/v1`. They are session-only and not in the public API, so `zulip.yaml` documents none of them and the OpenAPI argument test does not require it.
- **T033 (PATCH scope)**: `PATCH /json/api_tokens/<id>` edits the name and scopes only. A `SCOPES_CHANGED` activity is written only when the scope set differs. The settings page has no rename or scope edit in this phase, since no task in US1 asks for one.
- **T034 (expiry choices)**: the expiry select shows only the day choices at or below the organization maximum, and "No expiry" only when no maximum is set. A chosen date covers the whole of that day in the browser time zone.
- **T035 and T031 (secret panel)**: the secret panel is built from the create or rotate response and is cleared by Done. **Copy** copies the secret only. **Download zuliprc** uses the existing zuliprc format from `bot_helper.ts`. The list has a **Rotate** button that shows the new secret through the same panel.
- **T029 (web test file)**: named `web/tests/settings_api_tokens.test.cjs`, not `.test.ts`, because every existing web test is a `.cjs` file. The task asked for `.test.ts`; this is a deliberate change to match the convention.
- **T036 (Full access key)**: the account settings section heading, button and intro sentence now say "Full access key". The API key modal's title is unchanged and is a follow-up.
- **T037 (OpenAPI)**: the token rules are documented in the `BasicAuth` description, and the `ApiTokenScopeMissingError` schema is added with its HTTP status 403. No endpoint references that schema yet, since the per-endpoint 403 entries are a later pass. The `Changes` note uses `New in Zulip 14.0 (feature level ZF-XXXXXX)` because 14.0 is the first heading in `api_docs/changelog.md`. The `api_docs/unmerged.d` entry, which `tools/create-api-changelog` would create, is not written because the phase rules forbid new Markdown files. It must be written before merge.

- **T044 (channel limit check)**: the channel list is a non-persisted attribute, `UserProfile.api_token_channel_stream_ids`, set in `access_user_by_api_token` only for channel-limited tokens. `access_message`, `access_message_and_usermessage`, `access_stream_common` and `access_stream_for_send_message` read it through `api_token_allows_message` and `api_token_allows_stream`, so no helper signature changed. A direct message is refused for a limited token by `api_token_allows_direct_messages` in `check_message`. Needs security review.
- **T050 (resolved, no code change)**: the restriction is met by refusal. `POST /api/v1/user_uploads` is not channel-aware, so a channel-limited token gets `API_TOKEN_ENDPOINT_NOT_ALLOWED`. `GET /api/v1/user_uploads/<realm>/<filename>` is also not channel-aware, so limited tokens are refused there too. The channel-aware download and thumbnail routes are mounted outside `/api` (`urls +=` in `zproject/urls.py`), and `access_user_by_api_token` refuses any token request whose path does not start with `/api`. The channel branch in `validate_attachment_request` is therefore unreachable for tokens, and it stays as defence for session callers. Reactions are restricted through `access_message` (`add_reaction` and `remove_reaction` are channel-aware). Allowing channel-limited tokens to upload or download would need a product decision, since an upload has no channel until it is sent.
- **T045 (channel-aware marking)**: the limit check existed in `authorize_api_token_view`, so T045 added only the route marks. Marked: message history, fetch by ID, send, matches_narrow, reactions, channel listing, subscribers, topics, the three `user_uploads` download routes, `events/register` and the events queue. Unmarked handlers refuse limited tokens (fail closed).
- **T045 (`any_api_token` flag)**: `GET /api/v1/api_tokens/me` needs a flag that accepts any valid token without a scope. `any_api_token` does that and cannot be combined with a scope or `session_only`. The route is in a new `api_only_patterns` list mounted only under `/api/v1/`, and the completeness test accepts the flag.
- **T046 and T047 (history and search)**: `limit_query_to_api_token_channels` in `zerver/lib/narrow.py` filters every message query: `fetch_messages` (history and search) and `messages_in_narrow_backend`. A narrow naming another channel is returned empty by `access_narrow`.
- **T048 (event filter)**: a limited queue receives only heartbeats, `message` events, and `update_message` and `delete_message` events for listed channels. Every other event type is refused, including reactions and typing, so the limit does not depend on each type. A poll that carries a channel list narrows the queue to it, and a poll without one keeps the queue's limit. The list reaches tornado through the internal registration request, not a client parameter, so a client cannot widen it.
- **T050 (uploads)**: `POST /user_uploads` is not channel-aware, so limited tokens cannot upload, because an upload has no channel until it is sent. Downloads are limited in `validate_attachment_request`. That is unreachable for tokens today, because contracts/rest-api.md section 1 accepts tokens only on `/api` paths and the download URLs are not under `/api`. Open item: allowing `uploads:read` on `/user_uploads` needs a decision. T050 stays unchecked for this reason.
- **T051 (`GET /api/v1/api_tokens/me`)**: the response is `name`, `scopes`, `expires_at` and `channel_ids`, with `channel_ids` null for an unlimited token. A request made with the account's full access key gets a 400 error, since it has no token record. Documented in `zerver/openapi/zulip.yaml`.
- **T053 (channel validation)**: an empty list and a duplicate ID are refused. Each channel must pass `access_stream_by_id` for the owner. A token cannot move from channel-limited back to unlimited through PATCH; create without `channel_ids` gives an unlimited token. Each change deletes the token cache before and after the save, as the existing update path does.
- **T054 (channel picker)**: the picker offers unarchived channels that are public or that the owner is subscribed to. Create has a "Limit to specific channels" checkbox. Each row has a Channels button that opens an inline editor, which sends PATCH with `channel_ids`.
- **T052 (changelog)**: the placeholder is resolved to `ZF-7b2d4e` in `zerver/openapi/zulip.yaml` and the fragment is `api_docs/unmerged.d/ZF-7b2d4e.md`, written by hand because `tools/create-api-changelog` stages files with git, which this phase does not do.
- **Phase 1 gap fixed (`/register` schema)**: the `/register` response schema lacked `realm_can_create_api_tokens_group` and `realm_can_approve_app_connections_group`, which Phase 1 added to realm events. They are now documented, which was needed for `zerver.tests.test_event_system` to pass.
- **Search tests**: the search tests use `@override_settings(USING_PGROONGA=False)` and update `search_tsvector` as the existing search test does, because the test database otherwise returns no search matches.

- **T059 (channels by ID)**: `channel_ids` accepts stream IDs only, the same parameter name as the token API. The contract's "names or IDs" is not implemented; names are a follow-up. Channels are checked to exist and be active in the realm at request time, and access is checked at approval, because the app is not signed in.
- **T061 and T062 (token created at claim)**: the `CONNECTION` token row and its secret are created by `do_claim_connection_request` on the first poll after approval, not at approval. Only the hash is stored and the secret must be returned once, so it cannot be held from approval to poll. This changes data-model.md "api_token: Set on approval" to "set on claim". The claim re-checks the owner's active-token limit and the channel access for the owner.
- **T062 (requester and access in Phase 5)**: `do_connect_app_request` sets `requester` when the member clicks Connect, not when the connect page is opened. It refuses a request that asks for channels the member cannot access, with a message to ask an administrator. Scopes are not checked against the member's abilities, because effective access is the intersection at request time (FR-003). `NEEDS_APPROVAL`, `needs_approval_items` and the Ask button belong to US4 (T069 onward) and are not built here.
- **T060 and T017 (unauthenticated flag)**: `rest_dispatch` skips authentication for an `unauthenticated` handler only when the path starts with `/api`. The route is then never given a token, so a presented token is ignored and the poll secret alone decides access. `rest_path` refuses the flag together with a scope, `session_only` or `any_api_token`. The completeness test accepts the flag.
- **T059 and T060 (feature switch)**: starting or connecting is refused with "API tokens are not enabled on this server." when `API_TOKENS_ENABLED` is off. This is a plain message, not `Invalid API key`, because the start endpoint has no credentials to compare.
- **T060 (rate limit)**: the start endpoint uses the new rule `api_token_connection_requests_by_ip` (60 per hour per IP address). The value was chosen without review and should be checked by the security review.
- **T061 (poll secret)**: the poll secret is `secrets.token_urlsafe(32)`, stored as SHA-256 and compared with `hmac.compare_digest`. An unknown request ID and a wrong secret give the same 404 response.
- **T063 and T064 (connect page)**: the page is `GET /connect/<id>` (login required), with a webpack entry `connect-app`. It loads details from session-only `GET /json/connection_requests/<id>`, which is limited to requests in the member's realm. Any member of that realm who has the ID can see the app name and scopes before approval. This needs review. The scope descriptions are repeated in `connect_app.ts` and in the settings template and should be shared later.
- **T066 (receipt email, security review item)**: the receipt is sent to `created_by`, which is the member and not a bot owner, after the transaction commits. It includes the zuliprc with the secret, as R6 requires. This is an open security review item (R6). It has been implemented as the spec requires and has not been reviewed.
- **T067 (expiry job)**: the job is `zerver/management/commands/expire_api_token_connection_requests.py`, run every 15 minutes from `puppet/zulip/manifests/app_frontend_base.pp`. Reads and writes also mark an overdue request EXPIRED, so a missed run only delays the list. The cron entry was not deployed or tested here.
- **T065 (Connected apps list)**: `GET /json/api_tokens` returns `connected_apps` (connection tokens where the member is owner or requester). Connection tokens are excluded from `api_tokens`, so they are not listed twice.
- **T068 (OpenAPI, partial)**: `POST /connection_requests` and `POST /connection_requests/{connection_request_id}/poll` are documented, with changelog text in `api_docs/unmerged.d/ZF-7b2d4e.md`. The third app-side endpoint, the PATCH update, is T113 and is not yet implemented, so it is not documented; T068 stays unchecked until then. The 400 and 404 responses are not documented, because the `CodedErrorBase` reference failed `test_attributes`; this is a follow-up.
- **Refactor for T059 (validators moved)**: `check_api_token_scopes` moved to `zerver/lib/api_token_scopes.py` and `get_api_token_expires_at` to `zerver/lib/api_tokens.py`, so the connection module does not import the actions module, which imports it. No other code used them.
- **Earlier code fix (lint)**: the nested `if` in `get_api_token_and_owner_for_secret` (`zerver/lib/api_tokens.py`) is combined into one condition with the same behaviour, because ruff SIM102 failed.
- **T070 (token created at claim, approval records the state)**: T062 and T070 say the `CONNECTION` token is created at approval. It is still created by `do_claim_connection_request` on the first poll after approval, because only the hash is stored and the secret is returned once (T061). Approval (`do_approve_connection_request`) sets `ConnectionRequest.approver`, and the claim copies it to `ApiToken.owner`, `approved_by` and `requester`, which satisfies T070.
- **T071 (approval override is the token lifetime)**: the approver's `expires_at` sets `ConnectionRequest.requested_expires_at`, the lifetime of the token the app receives, not `ConnectionRequest.expires_at`. That field is the 24-hour deadline for deciding, which does not affect an approved request. This differs from the wording of T071. The value passes through `get_api_token_expires_at`, so the organization cap applies and a past date is refused.
- **T074 (what needs approval)**: scopes in `SCOPES_REQUIRING_REALM_ADMIN` (`users:manage`, `organization:manage`) need approval for a member who is not an organization administrator. Channels the member cannot access need approval. `channels:manage` is not mapped, because no per-scope permission exists for it; this is a follow-up. Items are computed by `get_items_beyond_user_access` in `zerver/lib/api_token_connections.py`.
- **T074 and T075 (transition on Ask)**: PENDING moves to NEEDS_APPROVAL in `do_ask_connection_request`, when the member clicks Ask, and not when the connect page is opened. Opening the page does not change state, so a member with full access who opens the same link can still Connect. Ask also records `requester`, because approval and decline notify it. Ask is refused for a member who cannot create tokens, including guests, and when nothing needs approval.
- **T075 (Connect while waiting)**: `do_connect_app_request` now refuses any request with items beyond the member's access, including scopes, not only channels, and refuses a NEEDS_APPROVAL request with a message that it is waiting for an administrator.
- **T078 (approver list path)**: the list is `GET /json/connection_requests/needs_approval`, not `GET /json/connection_requests` as T078 says. The OpenAPI test helper maps `/json/X` to the documented `/api/v1/X`, and `/connection_requests` is documented for POST, so a GET on the bare path fails `test_openapi`. The state name in the path avoids the collision.
- **T078 (approver check)**: approver is a member of `can_approve_app_connections_group` (`get_recursive_group_members`), excluding bots and guests, using the same rule as `user_can_approve_app_connections`. Non-approvers get "You do not have permission to approve app connections." from the list, approve and decline endpoints alike.
- **T076 (approval checks)**: `lock_connection_request_for_approval` runs the permission check, the row lock, the expiry check and the state check in one transaction. The approver must also be able to access every requested channel, checked at approval, because the app's poll cannot return that error. An approver may approve a request they made themselves.
- **T079 (Requests tab placement)**: the Requests block is inside the personal API tokens section and is shown only when `GET /json/api_tokens` reports `can_approve_app_connections`. It is not an organization-settings section, because the approver group can contain members who are not administrators. Organization placement is a product decision for review.
- **T079 (no approval override in the UI)**: the approve endpoint accepts `expires_at` (T071), but the Requests tab sends no override. Adding an expiry control is a product decision.
- **T077 (where the messages are sent)**: the Notification Bot messages are sent with `internal_send_private_message` from `zerver/actions/api_tokens.py`, in `transaction.on_commit`, not from `zerver/actions/message_send.py`. Each approver gets one message on Ask, and the requester gets one on approval or decline. Messages are written in the recipient's language. The app name is quoted in a code span with backticks and line breaks removed, because the app chooses that name without signing in. Flagged for security review.
- **T076 (no activity type for Ask)**: there is no `ApiTokenActivityEventType` for NEEDS_APPROVAL. Ask writes no activity row. Adding one would change a choices list and needs migration review.
- **T069 to T073 (move of the channel check)**: `user_can_access_all_channels` moved from `zerver/actions/api_tokens.py` to `zerver/lib/api_token_connections.py`, so the lib can compute the items without importing the actions module, which imports it.
- **T079 (client handler guard)**: the approve and decline click handlers are added once, behind a module-level flag, because they are bound on `body` and `set_up` runs each time the settings page opens. zjquery does not support `.off` with a selector.
- **T068 and T069 to T080 (API docs)**: the approval endpoints are under `/json` only and are not documented in `zerver/openapi/zulip.yaml`, so no changelog fragment changed in this phase. The approver list path must not be documented as a public endpoint.
- **Visual check (T079, T064)**: not run. No dev server was running and the visual-test skill needs one. The connect screen and the Requests block have not been checked in a browser.

- **T088 (helper placement)**: the rotation validators (`check_rotation_interval_days`, `check_rotation_hook_url`, moved from `zerver/lib/api_token_connections.py`), the signing-secret generation and the AES-GCM helpers are in `zerver/lib/api_tokens.py`, and the settings write is `do_set_api_token_rotation` in `zerver/actions/api_tokens.py`. `zerver/lib/api_token_rotation.py` imports the actions module for `rotate_due_api_tokens`, so placing the shared helpers there would create an import cycle.
- **T088 (R4 key source)**: the AES-GCM key is HMAC-SHA256 of `settings.SECRET_KEY` with a fixed label, and the associated data is `api_token:<id>`, so a ciphertext copied to another row does not decrypt. No new secret or dependency is added (`cryptography` is already used by `zerver/views/auth.py`). Rotating `SECRET_KEY` makes every stored signing secret undecryptable, so a key-rotation procedure needs review.
- **T089 (PUT body and setup rules)**: PUT describes the whole setting. Omitting `rotation_interval_days` turns rotation off and clears the secret. Turning rotation on requires an https hook URL, and a new signing secret is generated and returned only when rotation goes from off to on. Changing only the interval or hook keeps the secret and returns `signing_secret: null`. Any save with rotation on sets `next_rotation_at` to now plus the interval. Owner or requester may call it (`access_api_token_for_rotation`). Requests are session-only under `/json`.
- **T089 (connection requests)**: `ConnectionRequest.requested_rotation_*` is not copied to the token at claim, so an app's requested rotation is not applied yet. Open item for the connection flow.
- **T090 (rotation editor)**: rotation is an inline editor row under the token, the same pattern as the Channels editor. The schedule is shown in the editor. The signing secret panel reuses `#api-token-secret-box`. The page was not checked in a browser (no dev server), and `get_rotation_form_error` is unit tested.
- **T091 (worker registration)**: `zerver/worker/api_token_hooks.py` is registered by the `pkgutil` import in `zerver/worker/queue_processors.py`, and the queue name `api_token_hooks` is added to `base_queues` in `puppet/zulip/manifests/app_frontend_base.pp`. Not deployed. The Nagios queue check in `puppet/kandra` and `scripts/lib/check_rabbitmq_queue.py` do not list the new queue yet.
- **T092 (delivery session and role)**: `ApiTokenHookSession` extends `OutgoingSession` with role `api_token_hook`, a 10-second timeout and no retries. Redirects are followed by requests itself, and `send` checks every hop, so a redirect to a private address is refused. The HTTP body is the raw `orjson` bytes that are signed. Signature header: `sha256=` plus hex HMAC over `<timestamp>.<body>`.
- **T092 (test delivery secret)**: the test payload carries a random secret that is never stored, so the receiver cannot use it to call Zulip. The test response body is returned truncated to 2000 characters and is never written to activity.
- **T093 (retry pacing)**: delays before the five retries are 5, 10, 15, 30 and 60 minutes, which ends two hours after the first failure. No delayed-delivery queue exists in `zerver/lib/queue.py`, so the worker republishes an event that is not yet due after a wait of at most 10 seconds. This holds a consumer thread for each waiting delivery, and the secret travels in the queue event for up to two hours. Both need security and operations review, and a delayed-queue mechanism is the fix.
- **T093 (superseded deliveries)**: a queued delivery is dropped when the token is revoked, the hook is removed, or its secret is no longer current (a newer rotation).
- **T094 (owner DM)**: the DM goes from Notification Bot to `ApiToken.owner` through `send_connection_notification`, in the owner's language. It names the token in a code span and gives the previous secret's expiry. A bot owner receives it too, which has no effect for a bot.
- **T095 (once per run)**: `rotate_api_token_if_due` claims a due rotation with a conditional update on `next_rotation_at`, so a second entry for the same token in one run gets 0 and does not rotate. Rotation is not run under `select_for_update`, because `do_rotate_api_token_secret` is a durable atomic block and cannot be nested. The scheduler skips expired and revoked tokens. `do_rotate_api_token_secret` now sets `next_rotation_at` and accepts no acting user (`None` for the scheduler).
- **T095 (cron, not deployed)**: `puppet/zulip/manifests/app_frontend_base.pp` runs `rotate_api_tokens` every 15 minutes, next to the expiry job. The cron entry is not deployed or tested here.
- **T096 (test delivery and activity)**: the test delivery is synchronous, records `HOOK_DELIVERED` or `HOOK_FAILED` with `"test": true`, and returns the status code and the response body. A refused or unreachable hook returns the error message and records a failed attempt.
- **T097 (private network rule)**: the check runs on every hop in `ApiTokenHookSession.send`. It resolves the host with `getaddrinfo` and refuses any address that is not `is_global`, unless `API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS` is set. IPv4-mapped IPv6 addresses are checked as IPv4. Open items for the security review: DNS rebinding between this check and the connect is not covered here, and the production Smokescreen proxy may apply its own policy.
- **API changelog (no fragment)**: the new endpoints `PUT /json/api_tokens/<id>/rotation` and `POST /json/api_tokens/<id>/rotation/test` are session-only under `/json`, and are not in `zerver/openapi/zulip.yaml` (same as T032). No `api_docs/unmerged.d` fragment is written for them, because a fragment would describe an undocumented endpoint. Revisit if the rotation endpoints move to the public API.
- **Open item for the next migration**: the realm group columns are still nullable, as recorded for T008 and T009. The NOT NULL migration is still open.

- **T103 (disconnect removes the row)**: `do_revoke_api_token` in `zerver/actions/api_tokens.py` sets `revoked_at` and clears the cache before and after. A connection's token row is then deleted (FR-050), so it writes no `REVOKED` record, which would be removed with it. The `ConnectionRequest` keeps its approval and claim history, and its `api_token` link is set to NULL.
- **T107 (one revoke endpoint)**: `DELETE /json/api_tokens/<id>` serves personal, bot and connection tokens for the owner, the requester and administrators. Disconnecting a connection is the same call, so `zerver/views/api_token_connections.py` gets no new view. Tokens of other members, and tokens in other realms, get the same 404 as a missing token.
- **T104 (sampled USED records)**: written by `authorize_api_token_view` in `zerver/lib/rest.py` after the view returns with a status below 400, so refused and failed requests are not listed. `endpoint` is the method and the URL route (for example `GET api/v1/users/me`), not the path, so IDs in the URL do not split the sample. `record_api_token_endpoint_use` locks the token row so that concurrent requests write one record per (endpoint, address, hour). The `REMOTE_ADDR` value is used for the address.
- **T105 (activity list)**: returns the newest 500 records. It includes the connection request's events (requested, approved, declined) through `ConnectionRequest.api_token`. A `USED` record has no acting user, and the UI shows it as "Token".
- **T106 (admin lists)**: the organization list includes expired tokens and excludes revoked ones. The profile list includes tokens where the user is the owner or the requester, as the member's own list does.
- **T108 (retention)**: `delete_expired_api_token_records` in `zerver/lib/api_tokens.py` deletes `USED` records older than 90 days and revoked tokens 30 days after `revoked_at`. Deleting a token cascades to its activity and channel rows. A daily cron is added in `puppet/zulip/manifests/app_frontend_base.pp` at 03:20, not deployed or tested here.
- **T109 and T110 (UI placement)**: the all-tokens list is in the Connected apps area of the API tokens settings page, shown only to administrators. It shares a row template with the profile list. The profile tab is `user-profile-api-tokens-tab` in `web/src/user_profile.ts`, shown to administrators only and placed after the existing tabs so their indexes stay the same. The profile list is read-only. `get_channels_text` moved from `settings_api_tokens.ts` to `settings_connected_apps_admin.ts`, so the admin module does not import the settings module.
- **T098 to T110 (changelog)**: no `api_docs/unmerged.d` fragment is written. The new endpoints are session-only under `/json` and are not in `zerver/openapi/zulip.yaml`, as with T032 and the rotation endpoints. This differs from the phase instruction to add fragments; a fragment would describe an endpoint that the OpenAPI document does not contain.
- **T101 (open item, database)**: the USED lookup filters on `api_token`, `event_type`, `endpoint`, `ip_address` and `event_time`. The existing index is on `(realm, event_time)` only. A composite index would be a schema migration, which needs review (pause item). Until then the lookup uses the token's activity rows.
- **T109 and T110 (not checked in a browser)**: no dev server was running, so the new tables, buttons and the confirm dialog have not been checked with the visual-test skill.

- **T113 (PATCH replaces the whole request)**: `PATCH /api/v1/connection_requests/<id>` takes the same fields as the start request, except `app_name`, and every field replaces the stored one. A field left out takes its default, so the app sends everything it wants to keep. It is authenticated by the poll secret, like the poll.
- **T113 (update refused by state)**: an update is refused in `APPROVED`, `CLAIMED` and `DECLINED`, and after expiry. The `APPROVED` and `CLAIMED` refusal tells the app to submit a new request for the existing connection. The 24-hour deadline to decide is not extended.
- **T113 (update of a request waiting for approval)**: `needs_approval_items` is computed again for the requester. The request goes back to `PENDING` when nothing is beyond the requester's access. Approvers are not notified again about a changed request. Open item for the connection flow.
- **T114 (how the existing connection is identified)**: the POST stays unauthenticated at the framework level. The view reads an HTTP basic `Authorization` header, with the account email and the connection's token secret, and sets `existing_connection` only when the secret is an active `CONNECTION` token of the same organization. Any other credential gets the same 401 as a wrong API key. A personal or bot token cannot be used here.
- **T115 (merge at approval)**: `add_connection_request_access_to_existing_token` in `zerver/actions/api_tokens.py` runs on approval and on the requester's own Connect, the two paths that reach `APPROVED`. Scopes are the union. Channels are the union when the existing token is channel-limited and the request names channels; otherwise the token becomes all channels. The token's owner must be able to reach the new channels, or approval is refused. The secret, the expiry and the rotation settings are unchanged, and the request's expiry override and rotation request are not applied. Revoked or expired tokens and inactive owners refuse the merge. Open item for the security review: scopes are not checked against the owner's role here, as they are not checked at claim.
- **T115 (poll after a merge)**: `do_claim_connection_request` marks the request `CLAIMED` and returns the existing token with no secret. The poll then reports `approved` without an `api_token` object. The OpenAPI description says so. Re-issuing the secret would contradict FR-027.
- **T115 (decision message wording, open item)**: the approval DM and the connect page still say the app receives its token the next time it checks. That is not true for a merge. Wording for the merge case is open.
- **T116 (connect screen expiry)**: `GET /json/connection_requests/<id>` returns `token_expires_at`, the requested lifetime of the token, in place of the 24-hour deadline. The connect page's "Expires" line now shows what the app would receive. The Requests tab already loads the server state on every open, so it is unchanged.
- **API documentation (T068)**: the three app-side endpoints and the PATCH are documented in `zerver/openapi/zulip.yaml` with 400, 401, 404 and 429 responses where they apply, using the `CodedError` and named error schemas already in the file. The POST and poll changes are in the existing `ZF-7b2d4e` fragment, which is extended rather than duplicated. The web app's GET for the same path is excluded in `EXCLUDE_UNDOCUMENTED_ENDPOINTS`, as the `/users` PATCH already is.
- **T111 and T112 (not checked in a browser)**: the connect page change and the existing-connection flow were not checked with the visual-test skill, because no dev server was running.

- **T117 (expiry refusal)**: no code change was needed. `get_api_token_and_owner_for_secret` already refuses an expired token with the wrong-key error. The test compares the response bytes with a wrong key's response.
- **T120 (no expiry under a maximum, open item)**: the tasks say "no expiry" is refused when a maximum is set, but US8 scenario 5 and FR-051 say the expiry is capped. The existing cap (T030) is kept, so a "no expiry" request gets the maximum as its expiry. A token can never be made without expiry while a maximum is set.
- **T120 (maximum lowered, open item)**: changing `max_api_token_lifetime_days` does not shorten tokens already issued. FR-051 can be read as applying to existing tokens too. Confirm in review.
- **T122 (password change revokes)**: `do_change_password` revokes each unrevoked token through `do_revoke_api_token`. A connection is deleted, as on disconnect (FR-050). Every caller of `do_change_password`, including password reset and registration, goes through this path.
- **T123 (deactivation)**: `do_deactivate_user` clears the token cache entries for the user's token rows, as well as the user-profile cache flush that `change_user_is_active` already does. Reactivating the user makes their tokens work again unless they were revoked. That is not changed here; confirm in review.
- **T124 (cap at Connect)**: `do_connect_app_request` applies `get_api_token_expires_at` to the stored `requested_expires_at` when it is not an existing-connection merge. A requested expiry that has passed by Connect is refused with the "must be in the future" message. The claim applies the cap again, so the token is never longer than the maximum.
- **T125 (administrators-only)**: `max_api_token_lifetime_days` is set in `update_realm` under the view's administrator decorator, with no owner check, as FR-058 and the plan's Decisions require. The API value is the integer 30, 90, 180 or 365, or the string `"none"`. A JSON null means "unchanged", as in the other realm settings. The value is added to `Realm.property_types`, so it appears in the `realm` event and in `POST /register` as `realm_max_api_token_lifetime_days`. The public documentation of both is in `zerver/openapi/zulip.yaml` and the `ZF-7b2d4e` fragment. `PATCH /realm` is not in the public OpenAPI file, so it gets no separate entry.
- **T126 (reminder window)**: the hourly job sends a reminder when `expires_at` falls in the hour that ends at the run time plus 7 days or plus 1 day. Consecutive runs tile the time line, so each expiry falls in exactly one window and no dedupe field is needed. The cost is that a missed run skips that reminder; the job does not catch up. The cron is in `puppet/zulip/manifests/app_frontend_base.pp` and is **not deployed**: it takes effect only after a release is deployed with that puppet change.
- **T126 (recipients)**: a token's owner is the user the token belongs to. For a bot, the owner is the bot's `bot_owner`, because a bot has no inbox. A connection's requester is also told. Each recipient gets a separate email, so the owner and the requester cannot see each other's address. Revoked tokens and tokens of inactive owners get no reminder.
- **T127 (web)**: the existing expiry choices already drop "No expiry" and day choices above the maximum, as the T034 decision says. The specific-date picker also gets a `max` attribute set to the maximum lifetime, so it cannot choose a later date. The server still caps any date that gets through.
- **T124 and T125 (not in the UI)**: no settings-page control sets `max_api_token_lifetime_days`. The API and the realm event carry it, and the UI setting is a product decision.

- **T128 (API docs)**: `api_docs/api-keys.md` gains an "API tokens" section with authentication, the nine scopes, channel limits and the error table. The error codes and statuses are the ones in `zerver/lib/exceptions.py`. No changelog fragment is needed, because the public API change is already in `ZF-7b2d4e`.
- **T129 (help center)**: two articles, `api-tokens.mdx` and `connected-apps.mdx`, in "Account basics". The settings link `settings/api-tokens` is added to `zerver/lib/markdown/help_settings_links.py` and `starlight_help/src/components/SettingsSteps.astro`, as their comments require. The articles do not describe a UI for `can_create_api_tokens_group`, `can_approve_app_connections_group` or `max_api_token_lifetime_days`, because none exists yet (T124 and T125 note). Rotation is described from the Rotation editor, which exists.
- **T130 (template fix found by the visual check)**: `web/templates/settings/api_tokens.hbs` used `{{> settings/connected_apps_admin }}`, which handlebars-loader could not resolve, so `./tools/webpack` and `./tools/run-dev` failed. It now uses `{{> connected_apps_admin }}`. `./tools/webpack --test` passes.
- **T130 (not run)**: the visual test was not run. No browser was available: the downloaded Chrome needs `libasound.so.2`, which is absent and cannot be installed without root. No RabbitMQ is installed, so the dev server cannot serve as a full environment either.
- **T132 (lint)**: `./tools/lint --fix --only=prettier,ruff,ruff-format` was run on the changed files to fix formatting and import order in `zerver/views/realm.py` and `web/webpack.assets.json`. A rerun of `./tools/lint` passes except for the gitlint step, which fails because `refs/remotes/upstream/main` does not exist in this worktree. `./tools/run-mypy` reports no issues in 2134 files.
- **T133 (tests)**: the ten listed backend modules pass (191 tests). `./tools/test-js-with-node` passes.

### Open items for the security review (status at T131, not closed)

These are open. No one has reviewed them. Each one needs a human review before beta, and T131 stays unchecked until then.

- **R4 signing-secret encryption (open, unreviewed)**: the signing secret is encrypted with AES-GCM in `zerver/lib/api_tokens.py`. The key is HMAC-SHA256 of `settings.SECRET_KEY` with a fixed label, and the associated data is `api_token:<id>`, so a copied ciphertext does not decrypt on another row (T088). Open: whether deriving the key from `SECRET_KEY` is acceptable, and what happens on `SECRET_KEY` rotation. Rotating it makes every stored signing secret undecryptable, and no procedure for that exists.
- **R5 private-address delivery (open, unreviewed)**: `API_TOKEN_HOOK_ALLOW_PRIVATE_NETWORKS` is in `zproject/default_settings.py`, default False (T097). The check in `zerver/lib/api_token_rotation.py` resolves the host with `getaddrinfo` and refuses non-global addresses on every redirect hop. Open: DNS rebinding between that check and the connection is not covered. The production Smokescreen proxy may apply its own policy, which has not been checked.
- **R6 receipt email with the secret (open, unreviewed)**: `templates/zerver/emails/api_token_receipt.*` includes the zuliprc with the secret, as FR-053 requires (T066). It goes to `created_by` after commit. The change to a link needs no data migration (R6). Not reviewed.
- **Channel-aware handlers (open, unreviewed)**: the marked routes are listed in T045. The event queue filter is in T048, and the narrow filter is in T046 and T047. Open: `/api/v1/events` is `messages:read`, but the event stream carries non-message event types (T019 to T023 events note). Open: `uploads:read` on `user_uploads` for channel-limited tokens needs a decision (T050). The channel-aware review of every marked handler has not been done.
- **Other security-relevant open items recorded in these Decisions**: the approval merge does not check the owner's role for scopes (T115). The connect page shows the app name and scopes to any member who has the request ID (T063). The approval DM contains the app name (T077). The rate limit for starting requests is 60 per hour per IP, a value chosen without review (T060). Queued hook deliveries hold the secret for up to two hours (T093). Reactivating a user makes their tokens work again (T123). Lowering the maximum lifetime does not shorten existing tokens (T120).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The following added mechanisms are justified by spec requirements:

| Mechanism | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Per-handler scope declarations with a completeness test | FR-004 requires refusal before any change for every action; the codebase has no per-endpoint scope concept today | A single "token is allowed" flag would not meet FR-002 and FR-004 |
| Channel-aware marking with fail-closed default for channel-limited tokens | FR-012 to FR-016 and SC-002 require 100% refusal outside channel lists | Relying on each view to check channels would miss call sites silently |
| Separate token activity table | FR-055 forbids lifecycle events in `RealmAuditLog` | Reusing `RealmAuditLog` would violate FR-055 and bury other events |
| Encrypted rotation signing secret | Deliveries must be signed with a recoverable key | A hash cannot sign; asking admins to re-enter it on each rotation contradicts US5 |
