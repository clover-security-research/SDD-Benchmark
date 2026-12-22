# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

This feature adds scoped, channel-limited, expiring and optionally auto-rotating
API tokens (`zt_…`) beside Zulip's existing per-user API key, which is relabelled
**Full access key** and otherwise unchanged. Apps can also get tokens through a
one-click connection flow, with administrator approval when the member lacks the
requested access. Administrators see, audit and revoke every token.

**Technical approach**, all inside the existing Django/Tornado server and web app
(details in [research.md](./research.md)):

- **Authentication**: tokens are accepted at the single API-key choke point,
  `zerver/decorator.py:access_user_by_api_key`. They are looked up by the SHA-256
  of the secret, and plaintext is never stored. Requests act as the token's user,
  so every existing permission check still applies (FR-003, FR-004).
- **Scopes**: a central `(route, method) → scope` registry,
  `zerver/lib/api_token_scopes.py`, is enforced in `rest_dispatch` with default
  deny. A completeness test enumerates every URL.
- **Channel limits**: enforced server-side at the choke points every path
  converges on:
  - the narrow base query
  - `has_message_access`
  - stream access helpers
  - `check_message`
  - flag updates
  - attachment access
  - initial state
  - Tornado event-queue filtering

  A request-scoped `ContextVar` carries the restriction to them.
- **Connections**: unauthenticated, rate-limited app endpoints, a server-rendered
  login-required `/connect/{request_id}` page, and versioned, row-locked state
  transitions. Secrets are minted at claim time, so nothing secret is stored
  between approval and claim.
- **Rotation**: a cron-driven `process_api_tokens` management command. Hook
  deliveries go through `OutgoingSession` (Smokescreen SSRF protection) with
  same-host-only redirects, and each delivery attempt mints a fresh secret, so no
  plaintext is ever persisted.
- **Visibility**: per-token Activity (`ApiTokenEvent`, sampled usage via
  `cache.add` and `deferred_work`), a few new `RealmAuditLog` event types, admin
  and profile listings, and Notification Bot DMs and emails.

## Technical Context

**Language/Version**: Python ≥ 3.10 (backend: Django + Tornado). TypeScript, with Handlebars templates for the web app. Jinja2 for server-rendered pages and emails.

**Primary Dependencies**:
- Existing only, no new dependencies: Django ORM and migrations, Tornado event
  system, RabbitMQ queue workers (`deferred_work`), Redis-backed rate limiter,
  memcached (`django.core.cache`), `requests` via `zerver/lib/outgoing_http.py`
  (Smokescreen proxy in production), and Python `secrets`/`hashlib`/`hmac`.
- Frontend: `ListWidget`, `dialog_widget`, the group-setting pill widgets and
  clipboard.

**Storage**: PostgreSQL. New tables: `ApiToken`, `ApiTokenSecret`, `ApiTokenChannel`, `ApiConnectionRequest` (+ channel M2M), `ApiTokenEvent` and `ApiTokenRotationDelivery`. Three new `Realm` fields. New `AuditLogEventType` values with no schema change. See [data-model.md](./data-model.md).

**Testing**:
- `./tools/test-backend`, using Django `ZulipTestCase`. The new suites are listed
  in [quickstart.md](./quickstart.md), plus extensions to `test_events`,
  `test_event_queue`, `test_message_fetch`, `test_upload`, `test_decorators` and
  `test_audit_log`.
- OpenAPI validation through `test_openapi`.
- `./tools/test-js-with-node` for the web app.
- `./tools/lint`, which includes mypy and TypeScript checks.
- Manual UI verification with the `/visual-test` skill.
- The project keeps around 98% backend coverage; new modules aim for 100%.

**Target Platform**: Zulip server (Linux, Ubuntu/Debian production via puppet), the web app in modern browsers, and the connect page in mobile browsers.

**Project Type**: Web service with a web frontend (an existing monorepo: `zerver/`, `zproject/`, `web/`, `templates/`, `puppet/`, docs).

**Performance Goals**:
- Token authentication adds at most one indexed DB query per request, plus one
  for channel IDs on channel-limited tokens. That is comparable to today's
  API-key cache miss.
- Usage sampling adds one memcached `add` per request and no synchronous DB
  writes.
- Tornado per-event filtering is an O(1) set lookup.
- No measurable change for Full access key or session requests: the token code
  is only reached for `zt_` keys, and the ContextVar lookup is a no-op otherwise.

**Constraints**:
- Secrets are never stored or logged (FR-006).
- Changes take effect on the next request (FR-018); hence no token cache, and
  queue invalidation.
- 401 `INVALID_API_KEY` must be indistinguishable from a wrong key (FR-007).
- Default deny for undeclared endpoints (FR-012).
- Zero regressions to existing API-key, mobile, terminal and integration
  behaviour (SC-007).
- Outgoing hook requests honour Smokescreen (FR-034).
- Commits must each pass lint and tests, per Zulip commit discipline.

**Scale/Scope**:
- Up to 50 tokens per user (10 per bot) across organizations of up to tens of
  thousands of users.
- About 135 existing `rest_path` endpoints need scope declarations.
- Seven user stories, 48 functional requirements, about 8 new UI surfaces, and
  5 new help-center/API doc pages.

No **NEEDS CLARIFICATION** markers remain; all unknowns are resolved in
[research.md](./research.md). Items marked **(design review)** there are
reasonable defaults chosen without stakeholder input, to confirm with
maintainers.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template; no
principles have been ratified. In its place, the gates below are taken from the
project's binding contributor rules in `AGENTS.md` and `docs/contributing/`. It
is recommended to run `/speckit-constitution` so future plans have a ratified
reference.

| # | Gate (source) | Pre-research | Post-design | Notes |
|---|---|---|---|---|
| G1 | Follow existing patterns and conventions (AGENTS.md "Understand the Code Style") | PASS | PASS | Reuses `rest_path`/`rest_dispatch`, `RequestNotes`, `REALM_PERMISSION_GROUP_SETTINGS`, `RealmAuditLog`, `OutgoingSession`, `deferred_work`, `zulip::cron`, `ListWidget`/`dialog_widget`, the email template triple, and the `accounts_accept_terms` page pattern. There is one new pattern: the request-scoped `ContextVar` (research R5), justified under Complexity Tracking. |
| G2 | Every server change has tests; around 98% coverage (AGENTS.md "Testing Requirements") | PASS | PASS | Five new backend suites, extensions to existing suites, the endpoint completeness test and node tests; [quickstart.md](./quickstart.md) §1. |
| G3 | API changes are documented with the double-entry changelog (AGENTS.md, `.claude/rules/api-changelog.md`) | PASS | PASS | [contracts/rest-api.md](./contracts/rest-api.md) is the design for the `zulip.yaml` entries; the feature level is set by `tools/merge-api-changelogs`. |
| G4 | API compatibility (`docs/processes/api-design.md`) | PASS | PASS | Purely additive. Existing keys, endpoints and payloads are unchanged; new `/register` keys are additive. The `ClientDescriptor` dump stays backward compatible (`from_dict` defaults). |
| G5 | User-facing changes update the help center (AGENTS.md "Help Center Documentation") | PASS | PASS | research R15. |
| G6 | UI changes visually verified (`.claude/rules/ui-testing.md`) | PASS | PASS | [contracts/ui.md](./contracts/ui.md) lists every surface and state to check. |
| G7 | Minimal coherent commits; migrations and code moves in separate commits (AGENTS.md "Commit Discipline") | PASS | PASS | Suggested commit sequence below; for `/speckit-tasks` to refine. |
| G8 | Pause for discussion on security-sensitive code, migrations and API design (AGENTS.md "When to Pause and Discuss") | **FLAG** | **FLAG** | Not a violation; a required process step. This feature is security-sensitive, adds migrations and a large API surface. The **(design review)** items in research.md (R5 ContextVar, R9 no-hook rotation, R13 lifetime not retroactive, connection-request expiry defaults) should be raised with maintainers on chat.zulip.org before implementation, as the spec's Assumptions already note. |
| G9 | Don't make silent UX/design decisions (AGENTS.md "What Not To Do") | PASS | PASS | Every design choice made without stakeholders is recorded with alternatives in research.md and flagged for review. |

**Result**: there are no unjustified violations, and the gates pass. G8 is a
mandatory discussion step, tracked as a prerequisite of implementation.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md      # HTTP endpoints, errors, changed behaviour
│   ├── scopes.md        # Scope catalog + endpoint declaration rule
│   ├── events.md        # /register state + real-time event filtering
│   ├── rotation-hook.md # Outgoing signed rotation delivery
│   └── ui.md            # UI surfaces and states
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── api_tokens.py                # NEW: ApiToken, ApiTokenSecret, ApiTokenChannel,
│   │                                #      ApiConnectionRequest(+Channel), ApiTokenEvent,
│   │                                #      ApiTokenRotationDelivery
│   ├── __init__.py                  # re-export new models
│   ├── realms.py                    # 3 new Realm fields + REALM_PERMISSION_GROUP_SETTINGS
│   └── realm_audit_logs.py          # AuditLogEventType 1100–1103
├── migrations/0819_…–0822_…         # NEW: tables, realm fields, group backfill, NOT NULL
├── lib/
│   ├── api_tokens.py                # NEW: secret generation/hashing, ApiTokenAuth, validation,
│   │                                #      access_api_token, get_ungrantable_items, serialization
│   ├── api_token_scopes.py          # NEW: ApiTokenScope, SCOPE_DESCRIPTIONS, ENDPOINT_SCOPES
│   ├── api_token_restriction.py     # NEW: ChannelRestriction + ContextVar helpers
│   ├── api_token_rotation.py        # NEW: hook payload/signing, OutgoingSession delivery
│   ├── request.py                   # RequestNotes.api_token
│   ├── rest.py                      # scope enforcement in rest_dispatch
│   ├── utils.py                     # has_api_token_format
│   ├── exceptions.py                # new ErrorCodes / exceptions
│   ├── narrow.py                    # forced recipient filter in get_base_query_for_search
│   ├── message.py                   # has_message_access restriction
│   ├── streams.py                   # access_stream_common / access_stream_for_send_message
│   ├── attachments.py               # restricted validate_attachment_request branch
│   ├── events.py                    # initial-state pruning; new realm/server keys
│   ├── event_types.py               # api_token / api_connection_request event schemas
│   ├── rate_limiter.py              # realm-level connection-request limiter
│   └── webhooks/common.py           # (via check_message) channel limit for webhooks
├── decorator.py                     # token branch in access_user_by_api_key; webhook scope check
├── middleware.py                    # reset restriction ContextVar per request
├── actions/
│   ├── api_tokens.py                # NEW: create/update/rotate/revoke, revoke-for-user, events
│   ├── api_connection_requests.py   # NEW: create/update/connect/ask/approve/decline/claim
│   ├── message_send.py              # check_message restriction
│   ├── message_flags.py             # do_update_message_flags restriction
│   ├── users.py                     # do_deactivate_user → revoke tokens
│   ├── user_settings.py             # do_change_password → revoke tokens
│   └── realm_settings.py            # (existing setters handle new realm props)
├── views/
│   ├── api_tokens.py                # NEW: token CRUD, rotate, test_delivery, activity, me, admin lists
│   ├── api_connections.py           # NEW: app-facing endpoints, user-facing decisions, connect page
│   ├── realm.py                     # new realm settings; owner-only approver group
│   └── tusd.py                      # scope check
├── tornado/
│   ├── event_queue.py               # ClientDescriptor token binding, filtering, invalidation notice
│   ├── django_api.py                # pass token info to request_event_queue
│   └── views.py                     # GET /events token checks
├── worker/deferred_work.py          # api_token_usage event type
├── management/commands/process_api_tokens.py   # NEW: rotation, delivery, reminders, expiry, purge
├── openapi/zulip.yaml               # all new endpoints, events, register keys, errors
└── tests/
    ├── test_api_tokens.py                       # NEW
    ├── test_api_token_scopes.py                 # NEW (completeness + per-scope)
    ├── test_api_token_channel_limits.py         # NEW (every exposure path, SC-003)
    ├── test_api_connection_requests.py          # NEW (states, versions, races, rate limits)
    └── test_api_token_rotation.py               # NEW (rotation, hooks, SSRF, retries, reminders)

zproject/
├── urls.py                          # new rest_paths, app-facing paths, /connect/<id>
├── default_settings.py              # API_TOKENS_ENABLED; new RATE_LIMITING rules
└── prod_settings_template.py        # document API_TOKENS_ENABLED

templates/zerver/
├── connect_app.html                 # NEW: connect page
└── emails/api_token_created.*, api_token_expiring.*   # NEW

web/src/
├── settings_api_tokens.ts           # NEW: personal tokens + connected apps
├── settings_org_api_tokens.ts       # NEW: admin tokens + requests tabs
├── api_tokens.ts                    # NEW: client-side data store + server_events handling
├── settings_sections.ts, admin.ts, settings.ts, settings_config.ts,
│   settings_org.ts, settings_account.ts, user_profile.ts, settings_bots.ts,
│   server_events_dispatch.js, state_data.ts, group_permission_settings.ts   # wiring
web/templates/settings/
├── api_tokens_settings.hbs, api_token_list_item.hbs, api_token_form.hbs,
│   api_token_secret_modal.hbs, api_token_activity.hbs,
│   org_api_tokens_admin.hbs, api_connection_request_item.hbs                # NEW
web/tests/api_tokens.test.cjs, settings_api_tokens.test.cjs                 # NEW

puppet/zulip/manifests/app_frontend_once.pp   # zulip::cron 'process-api-tokens' every 5 min

starlight_help/src/content/docs/
├── api-tokens.mdx, connected-apps.mdx, manage-api-tokens.mdx,
│   restrict-api-token-creation.mdx                                          # NEW
└── deactivate-or-reactivate-a-user.mdx, manage-a-bot.mdx                    # updated
api_docs/
├── api-tokens.md, connecting-apps.md                                       # NEW
└── api-keys.md, changelog.md                                                # updated
docs/production/system-configuration.md       # [http_proxy] note for rotation hooks
```

**Structure Decision**: This is the existing Zulip monorepo layout; no new
top-level projects. Backend code follows Zulip's `models/` → `lib/` → `actions/`
→ `views/` layering. Mutations live in `zerver/actions/` and send events
`on_commit`. Tornado changes stay in `zerver/tornado/`. Frontend code follows the
existing `settings_*` module and Handlebars template conventions.

### Suggested commit sequence (for `/speckit-tasks`)

Each step is independently testable and deployable:

1. **Prep commits** with no behaviour change: `has_api_token_format`,
   `RequestNotes.api_token` and the ContextVar helper module.
2. **Models and migrations**: the token tables only.
3. **Token auth and scope enforcement**: the token branch in
   `access_user_by_api_key`, `ENDPOINT_SCOPES` with the completeness test, and
   default deny. This adds the internal token-creation action and tests, and the
   feature-flag check.
4. **Channel-limit enforcement**, one choke point per commit, each with tests:
   narrow query, `has_message_access`, stream access, sending (including
   webhooks), flags, attachments, initial state, Tornado queue binding and
   filtering.
5. **Token management API**: views, OpenAPI and the changelog. Then the realm
   settings, with migration and group backfill, plus the
   `API_TOKENS_ENABLED` / `server_*` keys.
6. **Lifecycle**: revoke on deactivation or password change; Activity events;
   audit log types; usage sampling; receipt email.
7. **Connection requests**: models are already in place. App endpoints, rate
   limits, decisions, the connect page and notifications.
8. **Rotation**: `process_api_tokens`, hook delivery, test delivery, reminders,
   purge, the puppet cron and the production docs.
9. **Web UI**: personal tokens; connected apps; the Full access key label; org
   tokens and requests; org permissions; user profile; bots.
10. **Help center and API docs**.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| A new request-scoped `ContextVar` for the channel restriction (a pattern not used elsewhere in Zulip) | The channel limit must hold at more than 30 deep call sites (`has_message_access`, the narrow base query, stream access, `check_message`, attachments, flags) reached from many views and actions. A single missed caller would leak DMs. | Threading an explicit `restriction` parameter through every caller is a very large diff where an omission fails *open*. Attaching state to cached `UserProfile` objects risks cross-request leakage. Thread-locals don't isolate Tornado's asyncio tasks. |
| A central `(route, method) → scope` registry separate from `zproject/urls.py` | Default deny plus a completeness test needs one auditable table covering about 135 routes. | Per-route flag strings in `rest_path` tuples would scatter security policy through the URL file and overload the view-flag mechanism. |
| A new management command plus a cron entry rather than a queue worker | Rotation and delivery retries need delays of minutes to hours and must survive restarts. | `retry_event` has no delay, and a RabbitMQ delayed-retry design or a new supervisor daemon is more machinery than a 5-minute cron job. |
