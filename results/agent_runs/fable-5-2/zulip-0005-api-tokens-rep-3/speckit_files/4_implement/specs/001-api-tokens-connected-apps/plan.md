# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a second kind of API credential — a **token** with scopes, an
optional channel list and an expiry — that is accepted wherever the
existing API key is accepted, plus a flow by which an app can ask for a
token and a signed-in person (or an approver) grants it, optional
automatic rotation with signed delivery to a secret store, and views
for users and administrators.

Technical approach, in one paragraph: tokens are recognised by their
`zt_` prefix at the single point every API-key route already passes
through (`access_user_by_api_key`). What a token may do on a route
comes from one table mapping every `(method, route)` to a scope and a
channel-limit mode; a route that is not in the table is refused, and a
test proves the table covers every route. Channel limits are applied
inside the shared message, send and upload access helpers and inside
Tornado's event delivery, never by the client. Connection requests are
versioned rows that an app polls; approval is tied to the version the
person saw, and the token secret is created only when the app claims
it. Rotation hook deliveries go through the server's existing outgoing
proxy (or an equivalent in-process check where there is none) with
hand-followed, re-checked redirects. The decisions and their reasons
are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python ≥ 3.10 (server; 3.12 in this checkout),
TypeScript (web app), Handlebars and Jinja2 templates, Puppet (process
supervision)

**Primary Dependencies**: Django; Tornado (live event queues);
`requests` through `zerver/lib/outgoing_http.OutgoingSession`
(Smokescreen proxy); Redis (rate limiting, activity sampling);
RabbitMQ queue workers; no new third-party dependency

**Storage**: PostgreSQL — five new tables, three new `Realm` columns,
new `RealmAuditLog` event types (see [data-model.md](./data-model.md));
Redis keys for rate limits and "used" sampling

**Testing**: `./tools/test-backend` (Django test classes in
`zerver/tests/`), `./tools/test-js-with-node`, `./tools/lint`
(includes mypy and the TypeScript checker), OpenAPI validation in
`zerver/tests/test_openapi.py`, Puppeteer visual checks for UI

**Target Platform**: Linux server (self-hosted and Zulip Cloud); web
app in current browsers. Mobile and terminal clients are unchanged.

**Project Type**: Web application — one Django project with a
TypeScript web client in the same repository

**Performance Goals**: Token-authenticated requests within 5% of Full
access key requests at the 95th percentile (SC-010): one indexed query
per request, a second only for channel-limited tokens. No added work on
Tornado's per-event path for non-token queues beyond one `None` check.

**Constraints**: Existing API key behaviour and its tests unchanged
(SC-009). Scope, channel, expiry and revocation changes effective on
the next request and on open event queues, so token rows are not cached
(FR-016). Deny by default on every route (FR-013). No secret in logs,
audit data, notifications or email (FR-008). Hook deliveries never
reach a destination the operator has not allowed (SC-011). Every
migration safe to run on a live server.

**Scale/Scope**: Up to 50 active tokens per human and 10 per bot; about
250 `(method, route)` pairs to classify; four token entry routes; about
a dozen message-content helpers to adapt; two new personal/organization
settings sections, one server-rendered connect page, one profile tab;
help center and API documentation.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it
defines no principles and no gates. The repository's own binding
guidance, `AGENTS.md`, is used as the gate list instead.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Understand existing code before designing | PASS — entry routes, event queues, outgoing HTTP, rate limiting and group settings were read; findings are cited in research.md | PASS |
| Be consistent with existing patterns; avoid duplicated access-control code | PASS | PASS — one recognition point, one policy table, limits enforced in existing shared helpers, existing rate limiter, group settings, audit log and outgoing session reused |
| Each commit a minimal coherent idea, with its tests, no regressions | PASS (planned) | PASS — commit series below; every commit before the UI is inert until `POST /api_tokens` exists |
| Server changes covered by tests; "what isn't tested probably doesn't work" | PASS (planned) | PASS — completeness test for the table (SC-002), channel matrix test (SC-003), destination tests (SC-011), log-capture test (SC-006) |
| API changes documented with the double-entry changelog | PASS (planned) | PASS — `zerver/openapi/zulip.yaml`, `tools/create-api-changelog` |
| User-facing changes documented in the help center | PASS (planned) | PASS — articles listed under Project Structure |
| Don't make design decisions silently | PASS | PASS — every decision is in research.md; three are marked "⚠ confirm" |
| **Pause and discuss**: security-sensitive code, migrations, unclear performance, unspecified API/data model | **FLAGGED** | **FLAGGED** — see below |

**Flagged gate.** `AGENTS.md` recommends pausing for discussion when a
change is security-sensitive, needs migrations, or defines new API and
data model. This feature is all three. Nobody was available, and the
instruction for this step was to decide and continue, so planning
proceeded. This is recorded in Complexity Tracking rather than treated
as passed: a maintainer should review research.md (especially R1, R4,
R5 and R8) and the contracts before implementation is merged. The
migrations themselves are additive and follow
`docs/subsystems/schema-migrations.md`.

No other gate is violated.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md                          # This file
├── research.md                      # Phase 0: decisions and what the code does today
├── data-model.md                    # Phase 1: models, validation, state transitions
├── quickstart.md                    # Phase 1: how to validate the feature end to end
├── contracts/
│   ├── token-management-api.md      # Token endpoints, errors, organization settings
│   ├── connection-requests.md       # App-facing and people-facing request flow
│   ├── scope-catalog.md             # Scope → operations, channel-limit modes, live events
│   └── rotation-hook.md             # Delivery format, signature, address rules
├── checklists/requirements.md       # From /speckit-specify
└── tasks.md                         # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── api_tokens.py                    # NEW: ApiToken, ApiTokenChannel, AppConnectionRequest,
│   │                                    #      ApiTokenActivity, RotationHookDelivery
│   ├── realms.py                        # two group settings, api_token_max_lifetime_days
│   ├── realm_audit_logs.py              # new AuditLogEventType values; token label on save
│   └── __init__.py
├── migrations/0819_… onward             # Realm fields (3 steps), new tables
├── lib/
│   ├── api_tokens.py                    # NEW: secret generation/hashing, lookup, access_api_token,
│   │                                    #      user_can_grant_scope, TokenChannelLimit
│   ├── api_token_scopes.py              # NEW: Scope enum, TOKEN_POLICY_FOR_ENDPOINT,
│   │                                    #      REFUSED_FOR_TOKENS, event-type → scope map
│   ├── rotation_hooks.py                # NEW: address validation, guarded delivery, signing
│   ├── exceptions.py                    # two new error codes
│   ├── request.py                       # RequestNotes.api_token
│   ├── rest.py                          # look up the policy for the resolved route
│   ├── rate_limiter.py                  # limiter objects per realm / request / token
│   ├── message.py, narrow.py, topic.py  # token_channel_limit in access and fetch helpers
│   ├── attachments.py                   # token_channel_limit in validate_attachment_request
│   ├── webhooks/common.py               # pass the limit from check_send_webhook_message
│   ├── events.py                        # token-restricted initial state
│   └── export.py                        # exclude the new tables
├── decorator.py                         # token branch in access_user_by_api_key;
│                                        # required token_policy on validate_api_key
├── actions/
│   ├── api_tokens.py                    # NEW: create, edit, rotate, revoke, bulk revoke
│   ├── app_connections.py               # NEW: start, update, ask, approve, decline, claim, expire
│   ├── message_send.py                  # check_message honours the limit
│   ├── user_settings.py                 # do_change_password revokes the user's tokens
│   └── users.py                         # do_deactivate_user revokes tokens and requested connections
├── views/
│   ├── api_tokens.py                    # NEW: management endpoints, /api_tokens/self
│   ├── app_connections.py               # NEW: app-facing endpoints, people-facing endpoints,
│   │                                    #      /connect/<uuid> page
│   ├── events_register.py, tusd.py, upload.py, message_*.py, reactions.py, read_receipts.py,
│   │   streams.py (topics)              # pass the token's limit to the helpers
│   └── realm.py                         # three new settings
├── tornado/
│   ├── event_queue.py                   # token fields on ClientDescriptor, accepts_event,
│   │                                    # access_client_descriptor, token-update notice handler
│   └── views.py                         # pass the authenticated token to queue access
├── management/commands/
│   └── process_api_token_jobs.py        # NEW: rotations, deliveries, expiries, reminders, pruning
├── worker/user_activity.py              # credential-type counter (FR-070)
├── openapi/zulip.yaml                   # new endpoints, settings, error codes
└── tests/
    ├── test_api_tokens.py               # NEW
    ├── test_api_token_scopes.py         # NEW: completeness and per-scope refusal (SC-002)
    ├── test_api_token_channels.py       # NEW: channel-limit matrix (SC-003)
    ├── test_app_connections.py          # NEW
    ├── test_rotation_hooks.py           # NEW (SC-011)
    └── test_event_queue.py, test_events.py, test_decorators.py, test_openapi.py,
        test_audit_log.py, test_realm.py  # extended, existing assertions untouched

zproject/
├── urls.py                              # new rest_path routes, app-facing paths, /connect/<uuid>
├── default_settings.py                  # API_TOKENS_ENABLED, ROTATION_HOOK_ALLOWED_INTERNAL_HOSTS,
│                                        # new DEFAULT_RATE_LIMITING_RULES entries
└── prod_settings_template.py            # documented operator settings

analytics/lib/counts.py                  # four LoggingCountStats (FR-070)

templates/zerver/
├── app_connection.html                  # NEW: connect / review page
└── emails/api_token_created.*, api_token_expiring.*   # NEW

web/
├── src/
│   ├── settings_api_tokens.ts           # NEW: personal "API tokens & apps"
│   ├── settings_api_tokens_admin.ts     # NEW: organization list, Requests tab, max lifetime
│   ├── api_token_ui.ts                  # NEW: create/edit form, shown-once dialog, activity
│   ├── portico/app_connection.ts        # NEW: connect page behaviour
│   ├── settings_sections.ts, settings_org.ts, settings_config.ts, user_profile.ts,
│   │   state_data.ts, settings_account.ts, settings_bots.ts   # wiring, group settings,
│   │                                    # profile tab for administrators, "Full access key" label
├── templates/settings/api_token_*.hbs   # NEW
├── styles/                              # panel and dialog styles
└── tests/                               # node tests for the new modules

puppet/zulip/templates/supervisor/zulip.conf.template.erb   # run process_api_token_jobs
tools/run-dev                                               # run it in development

api_docs/                                # api-keys.md updated; new api-tokens.md,
│                                        # connecting-apps.md, rotation-hooks.md; unmerged.d entry
starlight_help/src/content/docs/         # api-tokens, connected-apps, rotation, administrator views,
│                                        # permission settings
docs/production/                         # server switch, allowed internal hook hosts
```

**Structure Decision**: The feature is built inside the existing Django
project and web client, following the layout described in
`docs/subsystems/directory-structure.md`: models in `zerver/models/`,
state changes in `zerver/actions/`, request handling in
`zerver/views/`, shared logic in `zerver/lib/`, routes in
`zproject/urls.py`, web client code in `web/src/` with templates in
`web/templates/settings/`. No new Django app, service or dependency is
introduced.

## Design notes that tasks must respect

These carry the spec's "decisions planning must not quietly undo" into
concrete rules. Each is detailed in research.md.

1. **One recognition point, required policy argument.**
   `validate_api_key(..., token_policy=…)` has no default. Callers:
   `rest_dispatch` (from the table), `webhook_view` and the three
   directly decorated webhooks (`messages:send`),
   `authenticated_uploads_api_view` (`uploads:read`), tusd
   (`messages:send`). (R1, R2)
2. **Absent means refused.** Never add a fallback scope. New routes
   added by anyone later are refused for tokens until classified, and
   the completeness test fails until they are. (R2)
3. **Channel limits are server-side, in shared helpers**, and a
   channel-limited token cannot reach an endpoint that is not marked as
   handling them. Content outside the list answers like content that
   does not exist. (R4)
4. **Event queues are bound to the token that opened them**, filtered
   by scope and channel on delivery, and cut off by a notice when the
   token changes — with re-authentication on each poll as the backstop.
   (R5)
5. **Secrets exist once.** Hash only; connection secrets are created at
   claim; the receipt email never contains a secret; the only
   recoverable copy is a pending hook payload, erased on delivery or
   final failure. (R6)
6. **Tokens manage nothing about credentials** — not tokens, requests,
   API keys, email, password or this feature's settings. (R3)
7. **Hook deliveries are guarded on every hop**, including test
   deliveries and redirects, and the response shown to the user is
   capped and plain text. Manual rotation shows the new secret to the
   person and does not also send it to the hook. (R8)
8. **Approvals name a version**, approvers must hold the access
   themselves, administrator-approved message access must name
   channels, and the requester of such a connection can only narrow it.
   (R11, R12)
9. **History outlives the token.** Token rows are never deleted;
   lifecycle Activity is kept; revoking or disconnecting erases
   nothing. (R10)
10. **Deactivation and password change revoke; becoming a guest
    refuses.** Requested connections stop when the requester is
    deactivated. (data-model.md, state transitions)

## Delivery order

Ordered so that each commit is coherent, tested and leaves the server
no worse; nothing is reachable by users until step 4.

| # | Commit(s) | Delivers |
|---|---|---|
| 1 | Prep: `validate_api_key` takes a required policy argument that existing keys ignore; `RequestNotes.api_token` | No behaviour change |
| 2 | Models and migrations; server settings; realm settings with API docs | Data model, FR-010, FR-056, FR-068 |
| 3 | Scope table with `REFUSED_FOR_TOKENS` and the completeness test; token recognition; error codes | FR-005–FR-007, FR-011–FR-014, SC-002 |
| 4 | Token management endpoints and actions; limits; lifecycle hooks in password change and deactivation; Activity and audit entries | User Story 1 (backend), FR-051–FR-055, FR-061–FR-064 |
| 5 | Channel limits: helper parameters, views, webhooks, uploads, matrix test | User Story 2, SC-003 |
| 6 | Live events: descriptor binding, filtering, restricted register, update notice | FR-015, FR-022 |
| 7 | Personal settings UI, shown-once dialog, receipt and reminder emails, help and API docs for tokens | User Story 1 (UI), FR-059, FR-065, FR-066 |
| 8 | Administrator list, revoke, maximum lifetime, profile tab, Activity view | User Story 4 |
| 9 | Bot tokens | User Story 8 |
| 10 | Connection requests: app-facing endpoints, rate limits, connect page, Connect, Connected apps list | User Story 3 |
| 11 | Ask an administrator, Requests tab, approval rules, notifications | User Story 5 |
| 12 | Request updates after asking; expansion | User Story 7 |
| 13 | Rotation: manual rotate, guarded hook delivery, test delivery, background command, retries, failure notice, docs | User Story 6, SC-011 |
| 14 | Measurement counters | FR-070 |
| 15 | Relabel the existing key "Full access key" | FR-009 (held until GA) |

## Risks

| Risk | Mitigation |
|---|---|
| A route or helper is missed and a token reaches more than intended | Deny by default plus the completeness test (SC-002); limited tokens refused on unadapted endpoints; matrix test (SC-003) |
| Initial state from `POST /register` leaks data outside scopes | Allowed event types are a fixed allow-list; a test asserts the exact set of keys in the response for each scope |
| A Tornado notice is lost and a queue keeps delivering | Each poll re-authenticates and refreshes the queue's token snapshot; `token_valid_until` is checked on delivery |
| Hook delivery reaches an internal address through DNS or redirects | Connect-time check by Smokescreen or pinned in-process connection; redirects followed by hand; tests with literal addresses, changing lookups and redirect chains (SC-011) |
| Existing integrations regress | Step 1 is a no-op refactor verified by the unmodified existing tests (SC-009); 32-character keys never enter the token branch |
| Per-request cost | One indexed lookup; measured against SC-010 before step 7; memcached layer held in reserve (R7) |
| Large review surface in security-sensitive code | Steps 1–6 are small backend-only commits reviewable before any UI exists; flagged for maintainer review |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| "Pause and discuss" gate not honoured for security-sensitive code, migrations and new API/data model | Nobody was available during planning and the step was to be completed without questions | Stopping would leave no plan to review; instead every decision is written down in research.md with the three riskiest marked "⚠ confirm" for a maintainer before merge |
| Request-scoped "current token ID" value used to label `RealmAuditLog` rows (FR-063) | Audit rows are written in roughly a hundred action functions that do not receive the request | Passing a token through every action function touches most of `zerver/actions/` for a label; the value is never used for an access decision |
| Two delivery paths for rotation hooks (proxy, and pinned in-process connection) | Installations without the outgoing proxy, and development, would otherwise have no destination check or no feature | Proxy-only fails open or closed depending on configuration the feature cannot see; in-process-only bypasses the egress route operators rely on |
