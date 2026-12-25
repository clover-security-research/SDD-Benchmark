# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

## Summary

Add scoped, optionally channel-limited, expiring, rotatable API tokens
as a second credential type accepted wherever the per-user API key is
accepted today, plus an unauthenticated "connection request" flow
(request → poll → approve → claim) with administrator approval, and
organization-wide administration.

Technical approach, in one paragraph: new models (`APIToken`,
`APITokenConnectionRequest`, `APITokenActivityEvent`) and three realm
settings; token authentication added inside `access_user_by_api_key`
(so basic auth and incoming-webhook `api_key=` both work) which
attaches the token to `RequestNotes`; a **fail-closed scope registry**
declared per route in `zerver/urls.py` and enforced in `rest_dispatch`;
channel limits enforced centrally in message fetch/send helpers and in
the Tornado event queue (server-side narrowing, independent of client
filters); management endpoints live under `/json/` and are refused for
token-authenticated requests; rotation and expiry reminders run from a
cron-driven management command; rotation deliveries go out through the
existing `OutgoingSession` (Smokescreen SSRF proxy). Web UI is a
"Connected apps" personal-settings panel, an organization "API tokens"
panel, a connect screen, and a section on the admin's user-profile modal.

## Technical Context

**Language/Version**: Python 3.12+ / Django (existing Zulip server); TypeScript (web app, handlebars templates); Puppet for cron entries.

**Primary Dependencies**: Existing only — Django ORM, `zerver.lib.cache`, `zerver.lib.rate_limiter`, `zerver.lib.outgoing_http.OutgoingSession` (Smokescreen), Tornado event queue, `send_email`, notification bot via `internal_send_private_message`, `cryptography` (already a transitive dependency; to be confirmed as a direct one in `pyproject.toml` during implementation). No new third-party packages.

**Storage**: PostgreSQL (three new tables, three new `Realm` columns, one migration series); memcached for token lookup cache and once-per-minute / once-per-hour sampling guards.

**Testing**: `./tools/test-backend` (new modules `zerver/tests/test_api_tokens.py`, `test_api_token_scopes.py`, `test_api_token_requests.py`, `test_api_token_rotation.py`, plus event/narrow tests in existing modules); `./tools/test-js-with-node` for new `web/src` modules; OpenAPI coverage via `zerver/tests/test_openapi.py`; `./tools/lint`.

**Target Platform**: Zulip server (Linux, production and development environments) and the Zulip web app.

**Project Type**: Web application — existing monorepo (Django backend + TypeScript frontend), no new top-level project.

**Performance Goals**: Token lookup adds negligible latency (SC-010, FR-041): a single cached lookup keyed by token hash, same cost class as `maybe_get_user_profile_by_api_key`. Scope check is an in-memory dict lookup on the route. Last-used writes at most once per minute per token (FR-042).

**Constraints**: Revocation must be effective on the next request (cache entries deleted in the same transaction's `on_commit`; expiry evaluated against the clock on every request, never baked into a cache TTL); unauthenticated endpoints rate-limited; rotation delivery timeout 10 s; no behaviour change for the existing API key (FR-043, SC-005).

**Scale/Scope**: ≤ 50 active tokens per user (10 per bot); organizations up to tens of thousands of users, so the admin list must be paginated/lazy-loaded; activity retained 90 days, sampled ≤ 1 row per (token, operation, hour).

No `NEEDS CLARIFICATION` items remain; the two items the spec delegated to planning (SSRF allowlist mechanism, approver-as-token-user risk) are resolved in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (all placeholders), so it imposes no gates. The binding project standards are in `AGENTS.md` and `.claude/rules/`; they are used as the gates below.

| Gate (source) | Status | Notes |
|---|---|---|
| Understand before coding; docs read (AGENTS.md) | PASS | Auth path, rest dispatch, outgoing HTTP, event queue, realm group settings reviewed; see research.md |
| Minimal coherent commits, each passing tests (AGENTS.md) | PASS | Commit series proposed below |
| Tests with every server change, ~98% coverage (AGENTS.md, testing.md) | PASS (plan) | Test modules listed; scope-registry completeness test guards regressions |
| API changes documented via double-entry changelog (api-changelog.md) | PASS (plan) | `api_docs/unmerged.d/ZF-*.md` + OpenAPI `**Changes**` notes for each public endpoint |
| Help center updated for user-facing changes (AGENTS.md) | PASS (plan) | New articles under `starlight_help/src/content/docs/` |
| Security-sensitive / migrations / new API ⇒ "pause and discuss" (AGENTS.md) | **FLAGGED** | No reviewer is available in this run; decisions are recorded in research.md and must get human maintainer review before merge. Not a blocker for planning |
| No silent design/UX decisions (AGENTS.md) | PASS | All choices and rejected alternatives recorded in research.md |
| Fail-closed security posture (spec FR-008, FR-009, FR-012) | PASS (design) | Undeclared route ⇒ refused; channel-limited tokens refused on routes not marked channel-safe |

**Post-design re-check** (after Phase 1): unchanged — all PASS, one FLAGGED item (human review), no Complexity Tracking entries needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── public-api.md          # documented /api/v1 endpoints (OpenAPI to be written)
│   ├── management-api.md      # session-only /json endpoints
│   └── rotation-delivery.md   # outbound signed delivery payload
└── tasks.md                   # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/models/api_tokens.py              # APIToken, APITokenConnectionRequest, APITokenActivityEvent
zerver/models/realms.py                  # can_create_api_tokens_group, can_approve_api_token_connections_group, api_token_max_lifetime_days
zerver/migrations/08xx_*.py              # tables + realm columns (+ system-group backfill for the new group settings)
zerver/lib/api_token_scopes.py           # scope enum, scope→plain-words, route-scope helpers
zerver/lib/api_tokens.py                 # secret generation/hash, lookup+cache, limits, expiry capping, effective-ability checks
zerver/lib/api_token_channels.py         # channel-limit helpers shared by fetch/send/events
zerver/lib/api_token_delivery.py         # signing, OutgoingSession delivery, retry schedule
zerver/actions/api_tokens.py             # create/edit/rotate/revoke/approve/decline/claim, activity + notifications
zerver/views/api_tokens.py               # /json management + admin views + self-description
zerver/views/api_token_requests.py       # unauthenticated request/poll/amend + connect page
zerver/decorator.py                      # token branch in access_user_by_api_key; scope enforcement; session-only guard
zerver/lib/rest.py                       # pop `api_token_scope` / `api_token_channel_safe` route kwargs, enforce
zerver/urls.py                           # scope declaration on every rest_path route
zerver/lib/message.py, zerver/views/message_fetch.py, message_send.py  # channel-limit enforcement
zerver/tornado/event_queue.py, zerver/tornado/views.py, zerver/views/events_register.py  # server-side event restriction
zerver/actions/users.py, zerver/actions/user_settings.py  # revoke tokens on deactivation / password change
zerver/management/commands/process_api_tokens.py          # rotation, delivery retries, reminders, cleanup (cron)
puppet/zulip/manifests/app_frontend_base.pp               # cron entry for the command
zproject/default_settings.py             # API_TOKENS_ENABLED, rate-limit rules
zerver/openapi/zulip.yaml, api_docs/     # public endpoints + unmerged changelog entry
zerver/tests/test_api_token*.py          # backend tests

web/src/settings_api_tokens.ts, web/templates/settings/api_tokens_*.hbs   # "Connected apps" panel
web/src/admin_api_tokens.ts, web/templates/settings/admin_api_tokens_*.hbs # org panel, requests view, activity
web/src/user_profile.ts (+ template)     # admin view of a user's tokens
web/src/connect_app.ts, zerver/templates/zerver/connect_app.html          # connect screen
web/tests/*.test.cjs                     # node tests
starlight_help/src/content/docs/*.mdx    # help center articles
docs/subsystems/api-tokens.md, docs/production/*  # developer + operator docs
```

**Structure Decision**: Follow existing Zulip layout (models in `zerver/models/`, business logic in `zerver/actions/` and `zerver/lib/`, thin views, web code in `web/src`). No new packages or services.

### Proposed commit series (each independently passing lint/tests)

1. Models, migration, realm settings and server setting (no behaviour).
2. Token secret/lookup library + authentication branch in `access_user_by_api_key` (tokens authenticate with full user ability; no creation path yet, tests create rows directly). Revocation hooks on deactivation/password change.
3. Scope registry, route declarations, fail-closed enforcement, session-only guard for management/regeneration (incl. the registry-completeness test).
4. Channel-limit enforcement: message fetch/lookup/search/narrow, send, uploads, and the server-side event-queue restriction.
5. Token management actions + `/json` endpoints + self-description endpoint + activity log + limits/lifetime cap + OpenAPI/changelog.
6. Connection requests: public endpoints, polling state machine, approval/ask-admin, extend-existing, notifications, rate limits.
7. Rotation: manual/automatic, signed delivery, retries, test delivery, cron command, expiry reminders, cleanup, emails.
8. Web UI: personal "Connected apps", org admin panel/requests/activity, connect screen, profile-modal section; node tests.
9. Help center, developer and operator docs.

Commit 6's approval-by-someone-else semantics and commit 2's authentication branch are the security-critical commits and should be reviewed first.

## Complexity Tracking

No constitution violations to justify. The size of the feature is inherent in the spec; it is split into the commit series above rather than into separate services.
