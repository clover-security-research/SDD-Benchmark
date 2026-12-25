# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

## Summary

Add scoped, optionally channel-limited, expiring, rotatable API tokens (`zt_…`) as a second credential type accepted
wherever the per-user API key is accepted today, plus an app "connection request" flow with approver workflow,
organization-wide administration, rotation hooks, receipts and reminders.

Technical approach (details in [research.md](./research.md)):

- **Auth**: extend `access_user_by_api_key` / `validate_api_key` in `zerver/decorator.py` so a `zt_` secret resolves
  (hash lookup, cached, explicitly invalidated) to an `APIToken`; the request still runs as `token.user`, so
  "intersection with the user's current permissions" (FR-004) is inherent. The token is recorded on `RequestNotes`.
- **Scope enforcement is default-deny and centralized** in `rest_dispatch` (`zerver/lib/rest.py`): each
  `rest_path` handler declares a `scope:<name>` view flag; a token request to a handler with no flag is refused
  (FR-006). A test enumerates every URL pattern so new endpoints cannot be added without a decision.
- **Channel limits** are enforced in shared lower layers (narrow/query building, message access helpers, upload
  access, reactions, webhook stream resolution, and the Tornado event-queue predicate), not per view, with one
  helper module `zerver/lib/api_token_access.py`.
- **Storage**: new Django models `APIToken`, `APITokenConnectionRequest`, `APITokenEvent`, plus three `Realm`
  fields (two group settings, one max-lifetime integer). Only SHA-256 hashes + last four characters are stored.
- **Rotation / reminders / cleanup** run from a frequent cron-driven management command that enqueues work for a new
  `api_token_hook_delivery` queue worker; hook delivery uses a dedicated hardened HTTP client (not
  `OutgoingSession`/Smokescreen) that enforces the FR-034 destination rules at connect time.
- **UI**: new "API tokens" and "Connected apps" settings panels, an organization "API tokens" admin panel, a profile
  section for admins, and a server-rendered `/connect/<request_id>` page; help-center and API docs updates.

## Technical Context

**Language/Version**: Python 3.12+ / Django (backend); TypeScript + Handlebars (web app); the repository's pinned versions

**Primary Dependencies**: Django ORM, `requests`/`urllib3` (hook delivery), RabbitMQ queue workers (`zerver/worker`), memcached (`zerver/lib/cache.py`), Redis rate limiter (`zerver/lib/rate_limiter.py`), Tornado event queue (`zerver/tornado`), existing `send_email`, `internal_send_private_message`

**Storage**: PostgreSQL (3 new tables, 3 new `Realm` columns, migration under `zerver/migrations`); memcached for token lookup cache

**Testing**: `./tools/test-backend` (Django test classes in `zerver/tests/`, incl. `test_openapi`, `test_decorators`, `test_event_queue`, `test_queue_worker`), `./tools/test-js-with-node`, `./tools/test-js-with-puppeteer` for the settings/connect flow, `./tools/lint`, `./tools/run-mypy`

**Target Platform**: Zulip server on Linux (production and the development environment); web app; no mobile/terminal client changes

**Project Type**: web-service (Zulip monolith: Django backend + TypeScript web app + docs)

**Performance Goals**: token lookup = one cache hit on the common path (FR-043); `last_used` written at most once/minute/token; usage-sample writes at most one per endpoint/token/hour; due rotations delivered within 20 minutes (SC-007)

**Constraints**: existing API-key flows unchanged (FR-010, SC-004); revocation effective on next request even with caching (FR-039); no secret in DB, logs, emails; hook delivery must not become an SSRF primitive (FR-034); 50/10 token limits; feature switch `API_TOKENS_ENABLED` (default on)

**Scale/Scope**: up to 50 tokens/user, 10/bot; organizations up to tens of thousands of users; ~12 new REST endpoints, ~25 existing endpoint families to classify by scope

No NEEDS CLARIFICATION remain; the decisions that the spec deferred to planning are recorded in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template (no ratified principles). The binding project
rules are therefore taken from `AGENTS.md` and `.claude/rules/*`, and used as the gates:

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Understand before coding; document design decisions (AGENTS.md) | Pass | research.md records code surveyed and decisions |
| Minimal coherent commits, tests in same commit (AGENTS.md) | Pass | commit sequence in "Suggested commit sequence" below |
| Backend tests, ~98% coverage, testing philosophy (`rules/testing.md`) | Pass | each module has a matching test module; quickstart lists commands |
| Double-entry API changelog + OpenAPI for every endpoint (`rules/api-changelog.md`) | Pass | `tools/create-api-changelog` entry; every endpoint in `zulip.yaml`; `test_openapi` enforces |
| User-facing change ⇒ review help center (AGENTS.md) | Pass | new help articles + updates to `api-keys`, bot articles |
| Security-sensitive change and DB migrations ⇒ pause and discuss (AGENTS.md "When to Pause") | **Flag** | plan marks auth, SSRF, and migration commits for maintainer review; not a violation, an explicit review checkpoint |
| UI testing rules (`rules/ui-testing.md`, visual-test skill) | Pass | UI tasks must run the checklist (themes, narrow widths, RTL/long text) |
| Don't make silent UX decisions (AGENTS.md) | Pass | defaults chosen are listed in research.md "Decisions to confirm" |

Post-design re-check: no new violations; no Complexity Tracking entries needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md          # endpoints, auth, errors
│   ├── scope-catalog.md     # scopes and endpoint-family mapping
│   ├── rotation-hook.md     # outbound webhook payload and signature
│   └── events-and-emails.md # DMs, emails, event-queue behavior
├── checklists/
└── tasks.md                 # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/api_tokens.py                 # APIToken, APITokenConnectionRequest, APITokenEvent (+ export in models/__init__.py)
├── models/realms.py                     # can_create_api_tokens_group, can_approve_app_connections_group, api_token_max_lifetime_days
├── migrations/08xx_api_tokens.py        # schema; 08xx_realm_api_token_settings.py (group backfill, per schema-migrations.md)
├── lib/api_token_scopes.py              # scope catalog, scope→plain-words, flag helpers
├── lib/api_token_access.py              # channel-limit helpers (narrow restriction, stream/message/upload checks)
├── lib/api_token_hooks.py               # hardened hook HTTP client, signing, destination validation
├── lib/rest.py, zerver/decorator.py     # auth + default-deny scope enforcement
├── lib/cache.py                         # token cache key + invalidation
├── lib/narrow.py, lib/message.py, lib/streams.py, lib/upload/, lib/webhooks/common.py   # channel-limit enforcement points
├── actions/api_tokens.py                # create/edit/rotate/revoke/approve/decline/claim, receipts, DMs
├── actions/user_settings.py, actions/users.py   # revoke on password change / deactivation
├── views/api_tokens.py                  # token CRUD, rotate, test-hook, events, admin list
├── views/connection_requests.py         # anonymous create/poll/update + signed-in connect/approve/decline
├── worker/api_token_hooks.py            # queue worker: hook delivery
├── management/commands/process_api_tokens.py  # cron: due rotations, hook retries, reminders, purge
├── templates/zerver/emails/api_token_receipt.*, api_token_expiry_reminder.*
├── templates/zerver/connect_app.html    # connect/approve screen
├── openapi/zulip.yaml                   # new endpoints + Changes notes
├── tornado/event_queue.py               # allowed-stream predicate, queue drop on token change
└── tests/test_api_tokens*.py            # auth, scopes, channel limits, requests, rotation, hooks, events, emails
zproject/default_settings.py, urls.py, computed_settings.py (rate limits), queue/worker registration
puppet/zulip/manifests/app_frontend_once.pp   # cron entry for process_api_tokens
web/src/settings_api_tokens.ts, settings_connected_apps.ts, admin_api_tokens.ts, settings_config / panel menus
web/templates/settings/api_tokens_*.hbs, connected_apps_*.hbs, admin_api_tokens*.hbs
web/styles/                              # panel styling per rules/css.md
web/tests/                               # node tests for new modules
starlight_help/src/content/docs/         # new + updated articles
api_docs/                                # api-keys.md update, unmerged.d changelog, new "API tokens" guide
docs/subsystems/api-tokens.md            # developer documentation
```

**Structure Decision**: Follow Zulip's existing monolith layout (models/actions/views/lib/worker/templates/web); no
new top-level projects. Enforcement logic lives in `lib/`, state changes in `actions/`, thin views, per the
repository's conventions in `docs/subsystems/directory-structure.md`.

### Suggested commit sequence (each passes tests/lint alone)

1. Models + migrations + realm settings + `API_TOKENS_ENABLED` (no behavior).
2. Token authentication in `validate_api_key`, cache, revocation, `last_used`; no scope declared yet ⇒ tokens refused everywhere (safe default).
3. Scope catalog + default-deny enforcement + scope flags on all URL patterns + exhaustiveness test.
4. Channel-limit enforcement (narrow, single message, history, search, reactions, uploads, webhooks, send).
5. Event-queue channel limits and queue drop on change.
6. Token CRUD/rotate/revoke endpoints, limits, lifetime cap, self-introspection, OpenAPI + changelog.
7. Connection requests + approval flow + DMs + notifications.
8. Rotation, hook delivery worker, hardened client, cron command, reminders, receipts, purge.
9. Activity events, admin endpoints, profile integration, lifecycle hooks (password change, deactivation).
10. Web UI (settings, admin, connect page) with node/puppeteer tests, then help center and developer docs.

## Complexity Tracking

No constitution violations. The one deliberately non-obvious addition is the dedicated hook HTTP client, justified in
research.md (R7): `OutgoingSession` routes through Smokescreen, which blocks private networks, contradicting FR-033.
