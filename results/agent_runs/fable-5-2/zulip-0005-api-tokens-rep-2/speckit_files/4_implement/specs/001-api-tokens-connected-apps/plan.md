# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add API tokens (`zt_…`) as additional credentials for a user or bot that
carry scopes, an optional channel list, an expiry and optional automatic
rotation, and add connected apps: an unauthenticated app proposes access, a
signed-in person approves it (or asks an approver), and the app collects its
token by polling. The existing per-user API key is untouched and is relabelled
"Full access key".

Technical approach, in one paragraph: tokens are recognised at the single
existing API-key choke point (`access_user_by_api_key` in
`zerver/decorator.py`), stored only as SHA-256 hashes, and resolve to the
token's user so that every existing permission check still applies. Scopes are
declared per route as view flags in `zproject/urls.py` and enforced in
`rest_dispatch`'s auth wrapper with refuse-by-default; channel limits are
enforced by a route allowlist plus an explicit `ChannelLimit` argument to the
shared message, channel and attachment access helpers, and inside Tornado on
every event queue a token opens. Secrets that must be delivered later
(connection claim, rotation hook) are generated at the moment of delivery so
no plaintext is ever stored or queued. Rotation hooks go out through the
existing Smokescreen-backed `OutgoingSession` with per-hop checks. Lifecycle
events are written to `RealmAuditLog`. The reasoning behind each choice is in
[research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.10+ (server, as pinned by `pyproject.toml`); TypeScript (web app); Handlebars and Jinja2 templates; Puppet for deployment configuration

**Primary Dependencies**: Django; Tornado (real-time events); `requests`/`urllib3` via `OutgoingSession`; pydantic-based `typed_endpoint`; RabbitMQ queue workers; memcached; Redis (rate limiting); Smokescreen outgoing proxy. No new third-party dependency.

**Storage**: PostgreSQL. Five new tables (`ApiToken`, `ApiTokenChannel`, `AppConnectionRequest`, `ApiTokenRotationDelivery`, `ApiTokenActivity`), three new `Realm` columns, new `RealmAuditLog` event types. See [data-model.md](./data-model.md).

**Testing**: `./tools/test-backend` (Django test classes in `zerver/tests/`), `./tools/test-js-with-node`, `./tools/test-js-with-puppeteer`, `./tools/test-api` and `zerver/tests/test_openapi.py` for API documentation, `./tools/test-migrations`, `./tools/lint` (includes mypy and the TypeScript checker). Backend coverage must remain complete for new files.

**Target Platform**: Zulip server on Linux (Zulip Cloud and self-hosted); web app in current browsers. Mobile and terminal clients are unaffected and do not show the connect screen.

**Project Type**: Web application (Django backend + Tornado event server + TypeScript web client) in the existing monorepo

**Performance Goals**: Token authentication adds at most one memcached lookup on the hot path and no database query on a cache hit (SC-012). Usage sampling and last-use updates cost one memcached `add` per request. Revocation, channel removal and deactivation take effect within 5 seconds for new requests and open event queues (SC-004).

**Constraints**: Full access key behaviour byte-for-byte unchanged (FR-067). No token secret persisted, queued, logged or emailed in readable form (FR-008). Refuse-by-default for unscoped endpoints and for unlisted event types (FR-005). Outbound hook requests never reach a destination the outgoing proxy rules and operator allow lists do not permit (FR-054). Limits: 50 active tokens per user, 10 per bot; names at most 60 characters; rotation interval 1–90 days.

**Scale/Scope**: Zulip Cloud scale (tens of thousands of organizations; `RealmAuditLog` and message tables are large, so no schema change to them). About 70 functional requirements; roughly 25 existing views become channel-limit aware; about 20 new endpoints; 2 new settings panels, 1 new portico page, 1 new queue worker, 1 new cron-driven management command.

**Unknowns**: None remain as NEEDS CLARIFICATION. Seven decisions made without a stakeholder are listed at the end of [research.md](./research.md) for maintainer confirmation.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it
defines no principles, so it imposes no gates. Rather than treat that as "no
rules", the gates below are taken from the repository's own contribution
rules (`AGENTS.md`, `.claude/rules/`), which the request for this plan says to
follow. Ratifying a constitution is a separate step (`/speckit-constitution`).

| Gate (source) | Initial check | Post-design check |
|---|---|---|
| Understand existing code before proposing (AGENTS.md "Understand before coding") | PASS: auth, REST dispatch, Tornado queues, access helpers, outgoing HTTP, audit log and group settings were read; findings cite symbols in research.md | PASS |
| Consistent with existing patterns; no new frameworks | PASS: view flags, `typed_endpoint`, `rest_path`, `OutgoingSession`, `QueueProcessingWorker`, `zulip::cron`, group-setting migrations, `LoggingCountStat` all reused | PASS: no new dependency |
| Hard to make dangerous mistakes; access control not duplicated | PASS: one auth choke point, refuse-by-default scope flags, one `ungrantable_items` function for screen/Connect/Approve | PASS: route-walking test and leak matrix are part of the design |
| Minimal, coherent commits; moves separate from changes; each commit passes tests | PASS (plan): commit sequence below | PASS |
| Tests with every server change; coverage maintained | PASS (plan): test modules named below | PASS |
| API changes documented with the double-entry changelog (`.claude/rules/api-changelog.md`) | PASS (plan): `tools/create-api-changelog`, OpenAPI entries with `New in Zulip 14.0 (feature level ZF-…)` | PASS |
| User-facing changes update the help center | PASS (plan): pages listed below | PASS |
| UI changes verified visually (`.claude/rules/ui-testing.md`) | PASS (plan): quickstart "Visual checks" | PASS |
| No silent design or UX decisions | PASS: every decision recorded in research.md; seven flagged for confirmation | PASS |
| Pause and discuss for security-sensitive code, migrations, multi-subsystem changes, unclear API design (AGENTS.md "When to Pause and Discuss") | **OPEN, justified**: all four apply. Nobody was available. Planning continues because a plan is the proposal such a discussion needs; see Complexity Tracking | **OPEN, justified**: unchanged; implementation must not be merged before maintainer review |

No unjustified violations. No unresolved clarifications.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md
│   ├── scope-catalog.md
│   ├── rotation-hook.md
│   └── events.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; the rest are existing files that change.

```text
zerver/
├── models/
│   ├── api_tokens.py                  + ApiToken, ApiTokenChannel, AppConnectionRequest,
│   │                                    ApiTokenRotationDelivery, ApiTokenActivity
│   ├── __init__.py                      export the new models
│   ├── realms.py                        two group settings, max_api_token_lifetime_days
│   └── realm_audit_logs.py              API_TOKEN_* event types; manager adds api_token_id
├── migrations/                        + new tables; group settings (add, backfill, non-null)
├── lib/
│   ├── api_tokens.py                  + secret generation/hashing, lookup + cache, ApiTokenContext,
│   │                                    ChannelLimit, acting_api_token(), serialisation, limits
│   ├── api_token_scopes.py            + scope catalog, plain-word descriptions, check_api_token_request,
│   │                                    event-type-to-scope map, ungrantable_items
│   ├── api_token_rotation.py          + RotationHookSession, PinnedAddressAdapter, signing, URL checks
│   ├── app_connections.py             + request state machine helpers, poll/claim
│   ├── rest.py                          pass view flags to the auth wrapper
│   ├── request.py                       RequestNotes.api_token
│   ├── cache.py                         api_token_by_secret_hash cache key and flushing
│   ├── exceptions.py                    ApiTokenScopeRequiredError, ApiTokenChannelNotAllowedError,
│   │                                    AppConnectionRequestChangedError
│   ├── message.py, narrow.py            optional channel_limit on access/fetch helpers
│   ├── streams.py, attachments.py       optional channel_limit on access helpers
│   ├── webhooks/common.py               channel limit in check_send_webhook_message
│   ├── events.py                        scope/channel filtering of initial state; new realm keys;
│   │                                    api_token and app_connection_request events
│   ├── event_schema.py, event_types.py  schemas for the new events
│   └── rate_limiter.py                  (rules only; see zproject/default_settings.py)
├── decorator.py                         token branch in access_user_by_api_key; scope check and
│                                        audit context in the three API-key wrappers
├── actions/
│   ├── api_tokens.py                  + do_create/update/rotate/revoke_api_token, bulk revocation,
│   │                                    do_shorten_api_tokens_for_max_lifetime
│   ├── app_connections.py             + do_create/update/connect/ask/approve/decline/claim/expire
│   ├── users.py                         do_deactivate_user revokes tokens and requested connections
│   ├── user_settings.py                 do_change_password revokes tokens
│   └── realm_settings.py                max lifetime change shortens tokens
├── views/
│   ├── api_tokens.py                  + management endpoints, self-description, activity, test delivery
│   ├── app_connections.py             + app-facing and people-facing request endpoints, connect page
│   ├── realm.py                         new realm settings; tokens may not change them
│   ├── events_register.py               pass token context into registration
│   ├── message_fetch.py, message_send.py, message_edit.py, message_flags.py,
│   │   reactions.py, read_receipts.py, submessage.py, typing.py, scheduled_messages.py,
│   │   streams.py, upload.py, thumbnail.py, tusd.py
│   │                                    obtain the channel limit and pass it down
├── tornado/
│   ├── event_queue.py                   ClientDescriptor token fields, api_token_permits_event on
│   │                                    every delivery path, queue ownership check, api_token_update notice
│   ├── django_api.py                    pass token fields in request_event_queue
│   └── views.py                         queue ownership check for GET/DELETE events
├── worker/
│   └── api_token_rotation.py          + ApiTokenRotationWorker
├── management/commands/
│   └── process_api_token_schedule.py  + rotations due, retries, expiries, reminders, pruning
├── openapi/zulip.yaml                   new endpoints, errors, events, realm settings
└── tests/
    ├── test_api_tokens.py             + creation, limits, auth, indistinguishable failures, revocation paths
    ├── test_api_token_scopes.py       + route-walking test, per-scope allow/deny, never-available list
    ├── test_api_token_channel_limits.py + leak matrix over every channel-aware route, events, register
    ├── test_app_connections.py        + request lifecycle, versions, elevation, upgrades, rate limits
    ├── test_api_token_rotation.py     + delivery, signing, retries, destination checks, redirects
    └── test_decorators.py, test_event_queue.py, test_events.py, test_audit_log.py,
        test_realm.py, test_users.py, test_outgoing_http.py   extended

zproject/
├── urls.py                              new routes; token_scope / token_channel_aware / token_self
│                                        flags on existing routes
├── default_settings.py                  API_TOKENS_ENABLED; new rate-limit domains
└── prod_settings_template.py            document API_TOKENS_ENABLED

analytics/lib/counts.py                  three LoggingCountStats (FR-066)

templates/zerver/
├── app_connection_request.html        + connect screen (portico)
└── emails/api_token_created.*, api_token_expiring.*   + (.html, .txt, .subject.txt)

web/
├── src/
│   ├── settings_api_tokens.ts         + personal "API tokens & apps" panel
│   ├── settings_api_tokens_admin.ts   + organization panel with Requests tab
│   ├── api_token_data.ts              + state, zod schemas, scope descriptions
│   ├── api_token_ui.ts                + new-token modal, one-time secret display, activity view
│   ├── portico/app_connection.ts      + connect screen behaviour
│   ├── settings_sections.ts, settings_panel_menu.ts, admin.ts, settings_org.ts,
│   │   settings_components.ts, server_events_dispatch.js, state_data.ts,
│   │   bot_helper.ts, settings_bots.ts, user_profile.ts
│   │                                    wiring, new realm settings, "Full access key" wording,
│   │                                    tokens on a user's profile for administrators
├── templates/settings/                + api_tokens_settings.hbs, api_token_row.hbs, new_api_token_modal.hbs,
│                                        api_token_secret_modal.hbs, api_tokens_admin.hbs,
│                                        app_connection_request_row.hbs, api_token_activity.hbs;
│                                        api_key_modal.hbs, bot_api_key_details.hbs,
│                                        organization_permissions_admin.hbs updated
├── styles/                              settings styles for the new panels
├── tests/                             + api_token_data.test.cjs, settings_api_tokens.test.cjs; dispatch tests
└── e2e-tests/api-tokens.test.ts       +

puppet/zulip/manifests/
├── app_frontend_once.pp                 zulip::cron for process_api_token_schedule
└── app_frontend_base.pp                 api_token_rotation queue worker

starlight_help/src/content/docs/       + api-tokens.mdx, connect-an-app.mdx,
                                         manage-api-tokens-in-your-organization.mdx;
                                         bot and API-key pages reworded to "Full access key"
api_docs/                                api-keys.md, real-time-events.md, rest-error-handling.md,
                                         new api-tokens.md and rotation-hooks.md, unmerged.d/ZF-*.md
docs/production/                         system-configuration.md and deployment.md: hook destinations
                                         and the [http_proxy] allow lists; settings.md: API_TOKENS_ENABLED
docs/subsystems/                       + api-tokens.md (how enforcement works, how to scope a new endpoint)
```

**Structure Decision**: The feature is built inside the existing Zulip
monorepo layout: models in `zerver/models/`, state changes in
`zerver/actions/`, shared logic in `zerver/lib/`, endpoints in
`zerver/views/` registered in `zproject/urls.py`, real-time delivery in
`zerver/tornado/`, background work in `zerver/worker/` and
`zerver/management/commands/`, web client in `web/src/` with templates in
`web/templates/`, and documentation in `starlight_help/`, `api_docs/` and
`docs/`. No new top-level directory or Django app is introduced; a separate
app was considered and rejected because the enforcement points are inside
`zerver` and splitting models from them would only add indirection.

## Design Overview

Details and alternatives are in [research.md](./research.md); section
references are in parentheses.

1. **Recognition (R1, R2).** `zt_`-shaped credentials are resolved by hash
   through memcached; any failure is `InvalidAPIKeyError`. The token's user
   is returned and an `ApiTokenContext` is placed on `RequestNotes`.
2. **Scopes (R4).** Routes declare `token_scope:<scope>`; undeclared routes
   are refused for tokens. The catalog is
   [contracts/scope-catalog.md](./contracts/scope-catalog.md). A test walks
   all routes.
3. **Channel limits, REST (R5).** Channel-limited tokens may only call
   `token_channel_aware` routes, whose views pass an explicit
   `channel_limit` into the shared access helpers.
4. **Channel limits and scopes, events (R6).** `ClientDescriptor` carries
   the token's id, scopes, channels and expiry; one allowlist method guards
   every delivery path; queues are usable only by the token that opened
   them; an internal `api_token_update` notice applies changes to open
   queues.
5. **No stored plaintext (R3).** Claim-time and attempt-time generation;
   pending-hash confirmation for hook deliveries.
6. **Outbound protection (R7).** `RotationHookSession`: `https` only, not
   the server itself, address checked at connect time by Smokescreen or by a
   pinned-address adapter when there is no proxy, redirects followed by hand
   with every hop checked, bounded and sanitised test-delivery excerpt.
7. **Scheduling (R8).** One cron-driven command plus one queue worker.
8. **Audit and activity (R9, R10).** `RealmAuditLog` rows with full
   snapshots survive deletion; rows written during a token request carry
   `api_token_id`; sampled usage in `ApiTokenActivity`.
9. **Connections (R11, [data-model.md](./data-model.md)).** Versioned
   requests; approvals bound to the version shown; elevation only through
   approvers who themselves hold the access; sessions-only decisions.
10. **Settings and switch (R12).** Two group settings, a maximum lifetime,
    and `API_TOKENS_ENABLED`.

## Requirement Coverage

| Requirements | Where addressed |
|---|---|
| FR-001 – FR-003 (who, what, limits) | `actions/api_tokens.py`, `models/api_tokens.py`; data-model validation rules |
| FR-004 – FR-006, FR-012, FR-015 (scopes) | R4; `lib/api_token_scopes.py`; `zproject/urls.py` flags; scope-catalog |
| FR-007 – FR-011 (secret format, entry points, errors, rate limits) | R1, R2; `decorator.py`; rest-api "Errors" |
| FR-013 (plain words) | `api_token_scopes.py` descriptions used by UI, emails and connect screen |
| FR-014, FR-016 – FR-022 (channel limits, events) | R5, R6; channel-aware views; `tornado/event_queue.py` |
| FR-023 – FR-039 (connection requests, upgrades) | R11; `actions/app_connections.py`; data-model state machine; rest-api |
| FR-040 – FR-049 (management, revocation, settings) | `views/api_tokens.py`; hooks in `actions/users.py`, `user_settings.py`, `realm_settings.py`; R12 |
| FR-050 – FR-058 (rotation) | R3, R7, R8; rotation-hook contract |
| FR-059 – FR-062 (activity, audit) | R9, R10 |
| FR-063 – FR-065 (emails, literal text) | events contract; R13 |
| FR-066 (measurement) | R14 |
| FR-067 – FR-069 (compatibility, wording, documentation) | untouched key path plus regression tests; template wording; documentation list above |

## Implementation Sequence

Ordered so that each commit is coherent, passes tests, and is safe to deploy
on its own; nothing reaches users until the settings panels land, and the
server switch can keep it off. `/speckit-tasks` turns this into tasks.

1. **Prep, no behaviour change.** Pass view flags from `rest_dispatch` into
   `authenticated_rest_api_view`; add `RequestNotes.api_token`; add optional
   `channel_limit` parameters to the access helpers (unused). Each a small
   commit verifiable as a no-op.
2. **Models and migrations.** New tables; realm settings with the
   three-step group migration; audit event types; `API_TOKENS_ENABLED`.
3. **Token core.** Generation, hashing, cache, lookup in
   `access_user_by_api_key`; indistinguishable failures; scope flags on
   routes with the route-walking test; management endpoints; revocation on
   deactivation and password change; audit and activity. (US1)
4. **Channel limits on REST.** Route by route, each with its leak tests;
   webhook and upload paths. (US2)
5. **Events.** Tornado descriptor fields, filtering, ownership, update
   notice; filtered initial state. (US2)
6. **Connections.** App-facing endpoints, connect page, Connect; then Ask,
   approver list, Approve/Decline, notifications. (US3, US4)
7. **Administrator views and settings.** Organization list, revoke, maximum
   lifetime, profile view. (US5)
8. **Rotation.** Manual rotation; hook session and test delivery; scheduler
   command, worker, retries, notifications; Puppet. (US6)
9. **Upgrades.** (US7)
10. **Web UI** for each of the above lands with its backend step where
    practical: personal panel with step 3–4, connect page with 6, org panel
    with 7, rotation controls with 8; "Full access key" wording with step 3.
11. **Emails, reminders, analytics, documentation** (help center, API docs
    with changelog entry, production docs, subsystem doc).

## Risks and Mitigations

| Risk | Mitigation |
|---|---|
| A route reaches message content without honouring the channel limit | Fail-closed route allowlist; explicit parameter; leak matrix test per channel-aware route; route-walking test for scopes |
| A Tornado delivery path bypasses filtering | Single `api_token_permits_event` called from `accepts_event` and each `process_*_event`; test that enumerates event types against a channel-limited queue |
| A new endpoint or event type added later is exposed to tokens | Refuse-by-default for both; route-walking test fails until a decision is recorded; `docs/subsystems/api-tokens.md` explains how |
| Regression for Full access keys | Token branch is taken only for `zt_`-shaped credentials; existing decorator tests kept unchanged |
| Server-side request forgery through hooks | R7 checks at save, at delivery and per redirect hop; address checked at connect time; tests with loopback, link-local, private, self and redirecting destinations |
| Event-queue restore after upgrade (`load_event_queues`) | Compatibility shim defaulting the new descriptor fields to `None`, as the class comment requires |
| Latency on every API request | One memcached read for tokens, none added for keys; sampling by `cache.add` |
| Connect-link phishing | Unverified-app labelling, full disclosure, rate limits; confirmation code deferred and flagged in the spec for security review before GA |
| Scale of the change for review | Sequence above yields small commits; steps 1–2 and the rotation hook session can be reviewed independently |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution file defines no gates. The entries below are the open items
against the repository rules used in its place.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Planning proceeded without the maintainer discussion AGENTS.md asks for (security-sensitive, migrations, several subsystems, new API) | Nobody was available, and the instruction for this step was to decide and record. The plan and research.md are the proposal that discussion needs | Stopping would leave nothing to discuss. The requirement is carried forward: implementation is not to be merged before maintainers review the seven decisions listed in research.md |
| Change spans auth, REST dispatch, Tornado, access helpers, outgoing HTTP, workers and the web app | Scope and channel limits must hold on every route by which content can be reached (FR-016); enforcing in fewer places leaves the gaps the spec was written to close | Enforcing only at the listed message endpoints (the PRD's design) was rejected in the spec |
| A `ContextVar` to attribute audit rows to a token (research R9) | About a hundred `RealmAuditLog` call sites; annotating each by hand is unreviewable and would miss new ones | A new column plus explicit arguments everywhere. The variable only annotates, never authorises, and is bounded by a `with` block around the view |
| Optional `channel_limit` parameter added to shared access helpers | Explicit, type-checked propagation of an access-control input (research R5) | Request-scoped hidden state in access-control code fails open when a helper is reached outside the request |
