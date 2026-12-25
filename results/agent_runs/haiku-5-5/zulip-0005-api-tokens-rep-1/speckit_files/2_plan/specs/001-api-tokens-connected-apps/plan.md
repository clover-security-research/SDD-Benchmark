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

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The following added mechanisms are justified by spec requirements:

| Mechanism | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Per-handler scope declarations with a completeness test | FR-004 requires refusal before any change for every action; the codebase has no per-endpoint scope concept today | A single "token is allowed" flag would not meet FR-002 and FR-004 |
| Channel-aware marking with fail-closed default for channel-limited tokens | FR-012 to FR-016 and SC-002 require 100% refusal outside channel lists | Relying on each view to check channels would miss call sites silently |
| Separate token activity table | FR-055 forbids lifecycle events in `RealmAuditLog` | Reusing `RealmAuditLog` would violate FR-055 and bury other events |
| Encrypted rotation signing secret | Deliveries must be signed with a recoverable key | A hash cannot sign; asking admins to re-enter it on each rotation contradicts US5 |
