# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

## Summary

Add scoped, channel-limited, expiring, rotatable API tokens (`zt_` + 40 base62 characters), plus a
connection-request flow (app polls, user or administrator approves), to Zulip's Django backend and
TypeScript web app, while leaving the per-user `UserProfile.api_key` path untouched.

Technical approach (details in [research.md](research.md)):

- New models `APIToken`, `APITokenConnectionRequest`, `APITokenEvent` in a new
  `zerver/models/api_tokens.py`; secrets stored as SHA-256 hashes (the secrets are 238-bit random,
  so a fast hash is sufficient and permits indexed lookup).
- Authentication is hooked in at `access_user_by_api_key` / `validate_api_key` in
  `zerver/decorator.py` (the single funnel for basic auth and the incoming-webhook `api_key`
  parameter): a `zt_`-prefixed secret is resolved to an `APIToken`, attached to the request
  (`RequestNotes.api_token`), and every failure raises `InvalidAPIKeyError`.
- Scope enforcement is deny-by-default in `rest_dispatch` (`zerver/lib/rest.py`): each REST view
  declares its scope through a `scope=` entry in `rest_path` flags or a decorator; a token on an
  undeclared endpoint is refused. A test asserts every URL pattern is either declared or
  explicitly token-denied.
- Channel limits are enforced server-side in shared query/permission helpers
  (`zerver/lib/narrow.py`, `zerver/lib/message.py` access checks, `zerver/lib/streams.py`,
  `zerver/tornado` event-queue filtering), never from client-supplied narrows.
- Rotation/hook delivery runs in a new queue worker (`api_token_hook_delivery`) fed by a periodic
  management command (`process_api_tokens`, supervisor-run like `deliver_scheduled_emails`). Hooks
  are sent through the existing `OutgoingSession` / Smokescreen proxy, whose
  `allow_ranges`/`deny_ranges` ACL implements the FR-025 operator allowlist and the always-refused
  loopback/link-local/metadata ranges, with redirects re-checked per hop.
- Org settings follow the existing realm group-permission pattern (`can_create_api_tokens_group`,
  `can_approve_api_token_connections_group`) plus an integer `api_token_max_lifetime_days`; the
  server switch is `settings.API_TOKENS_ENABLED`.
- UI: a new "API tokens" / "Connected apps" section in personal settings, an organization "API
  tokens" admin page with a Requests tab, the connect screen as a Django-rendered page, and a
  profile section for administrators.

## Technical Context

**Language/Version**: Python 3.12 / Django (backend), TypeScript (web app), Handlebars templates, CSS

**Primary Dependencies**: Django ORM, `requests` via `OutgoingSession` (Smokescreen), RabbitMQ queue workers, Tornado event server, Zod schemas in `web/src/`, OpenAPI (`zerver/openapi/zulip.yaml`)

**Storage**: PostgreSQL (new tables plus realm columns via migration; memcached cache of token lookups keyed by secret hash and invalidated on change)

**Testing**: `./tools/test-backend` (new `zerver/tests/test_api_tokens*.py`, extended `test_events.py`, `test_openapi.py`, `test_decorators.py`), `./tools/test-js-with-node`, Puppeteer tests for the settings UI

**Target Platform**: Linux server deployment of Zulip; web app; existing mobile/terminal clients unchanged

**Project Type**: Web application (Django backend + TypeScript frontend in one repository)

**Performance Goals**: Token lookup adds at most one cached lookup per request (<5% latency on key-authenticated requests, FR-034/SC-006); `last_used` writes at most once a minute per token; rotations due are processed within ~10 minutes

**Constraints**: Legacy key path byte-for-byte behavior unchanged; revocation effective immediately (cache invalidated synchronously); all failures indistinguishable from a wrong key; secrets never logged or stored in the clear; unauthenticated endpoints rate-limited

**Scale/Scope**: 50 tokens per user, 10 per bot; thousands of users per realm; ~9 scopes covering every REST endpoint (~300 views must each be classified)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so no
project-specific gates can be derived from it. The repository's `AGENTS.md` and `.claude/rules/*`
serve as the de facto constitution. Gates taken from them:

| Gate | Status |
|------|--------|
| Understand before coding; consistent with existing patterns (decorator funnel, group settings, `OutgoingSession`, queue workers) | PASS |
| Backend changes ship with tests; API changes with OpenAPI + changelog (`api_docs/changelog.md`, `API_FEATURE_LEVEL` bump) | PLANNED (see tasks phase) |
| User-facing changes update help center (`starlight_help/`) and API docs (`api_docs/api-keys.md`) | PLANNED |
| Security-sensitive code and migrations: pause for discussion | FLAGGED: this plan is intended for human review before implementation |
| Minimal coherent commits, each passing tests | PLANNED: ordering in Project Structure notes |
| No silent design/UX decisions | PASS: all decisions recorded in research.md |

**Post-design re-check**: PASS. No unjustified violations; one deliberate complexity item is listed below.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   └── hook-delivery.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/api_tokens.py              # APIToken, APITokenConnectionRequest, APITokenEvent
├── models/realms.py                  # new group settings + max lifetime
├── migrations/08xx_api_tokens.py     # tables and realm columns (separate migration for realm fields)
├── lib/api_tokens.py                 # secret generation/hashing, lookup+cache, limits, effective-scope checks
├── lib/api_token_scopes.py           # scope catalog + endpoint->scope declaration helpers
├── lib/api_token_hooks.py            # signing, safe delivery via OutgoingSession, retry schedule
├── actions/api_tokens.py             # create/rotate/revoke/approve/decline/claim, audit events, notifications
├── views/api_tokens.py               # authenticated token + connection-request endpoints
├── views/api_token_connect.py        # unauthenticated start/poll/update, connect page
├── decorator.py, lib/rest.py         # auth hook and deny-by-default scope enforcement
├── lib/narrow.py, lib/message.py, lib/streams.py, tornado/   # channel-limit enforcement
├── worker/api_token_hook_delivery.py # queue worker
├── management/commands/process_api_tokens.py   # rotation due, reminders, retention purge
├── lib/user_deactivation hooks       # revoke tokens on deactivate / password change
├── openapi/zulip.yaml, api_docs/     # documentation and changelog
└── tests/test_api_tokens*.py

zproject/ (urls.py, default_settings.py, computed_settings.py)  # routes, API_TOKENS_ENABLED
puppet/zulip/templates/supervisor/                              # process_api_tokens program
templates/zerver/ (connect page, emails), web/src/ (settings_api_tokens.ts, settings_connected_apps.ts,
  admin pages), web/templates/settings/, web/styles/, web/tests/
starlight_help/src/content/docs/  # help center articles
```

**Structure Decision**: Single Zulip repository, following its existing layout (models in
`zerver/models/`, logic in `zerver/lib` and `zerver/actions`, views in `zerver/views`, web code in
`web/src`). Suggested commit order: (1) models and migration; (2) secret/lookup library and auth
hook with scope catalog (token usable, deny-by-default); (3) per-endpoint scope declarations;
(4) channel-limit enforcement and events; (5) token CRUD API and limits; (6) connection requests
and approval; (7) rotation and hook delivery; (8) lifecycle, admin visibility, audit, emails;
(9) frontend; (10) help center and API docs. Settings migration is separate (schema-migrations
guidance).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate `APITokenEvent` table instead of `RealmAuditLog` | FR-032 requires token events separate from the org audit log, with 90-day sampled-use retention and one-year retention of approval/revocation records | Reusing `RealmAuditLog` would flood it with usage samples and mix retention policies |
