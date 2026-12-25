# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add scoped, expiring, optionally channel-limited API tokens for users and bots, a connection flow
through which an app obtains a token with a user's or an approver's consent, rotation with signed
delivery to a rotation hook, and organization-wide visibility and revocation, while the existing
API key keeps working unchanged as the "Full access key".

Technical approach, in one paragraph: tokens are recognised by their `zt_` prefix inside the one
function every credential check already goes through (`access_user_by_api_key`), looked up by
SHA-256 hash with no cache so that revocation is immediate. The credential check takes a
**required** scope argument, so every entry point (REST dispatch, webhook URLs, file routes,
resumable uploads, the events API) must state which scope it needs, and anything unstated is
refused for tokens. Scopes are declared as view flags beside each route. Channel limits are
enforced in the shared access helpers (message access, message fetch, channel access, attachment
access, send, move) through a request-scoped token context, with a second route-level flag as a
deny-by-default layer. The events API filters initial data and delivered events on the server from
the token's record. Connection requests are versioned, and the secret is generated only when the
app claims an approved request. Rotation hook deliveries go only through the server's outgoing
proxy. Details and rationale are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python ≥ 3.10 (server); TypeScript and Handlebars templates (web app); Jinja2 (server-rendered pages and emails)

**Primary Dependencies**: Django 5.2, Tornado (real-time events), `requests` through `zerver.lib.outgoing_http.OutgoingSession`, pydantic-based `typed_endpoint`, zod (web app data validation). No new dependency is added.

**Storage**: PostgreSQL through the Django ORM (4 new tables, 3 new `Realm` columns, 1 new `RealmAuditLog` column); Redis for rate limiting; memcached for the usage-sampling gate only (never for token lookup)

**Testing**: `./tools/test-backend` (Django test runner, `ZulipTestCase`), `./tools/test-js-with-node`, Puppeteer end-to-end tests in `web/e2e-tests/`, `./tools/lint` (ruff, mypy, eslint, tsc)

**Target Platform**: Linux server (self-hosted Zulip and Zulip Cloud); web app in current browsers

**Project Type**: Web application — Django backend with a Tornado event server and a TypeScript single-page web app, in one repository

**Performance Goals**: Token authentication adds one indexed query per request (two for a channel-limited token), no perceptible delay (SC-013); no added query for session or Full access key requests; a claim returns a working token within 10 seconds of approval (SC-002)

**Constraints**: Deny-by-default for scopes and for channel limits at every entry point; revocation and access changes effective on the next request, with no cache grace window; secrets never stored recoverably or logged; rotation hook requests only through the outgoing proxy; 0 regressions for existing API keys and clients; backend test coverage stays complete for new code

**Scale/Scope**: About 136 existing REST route declarations (plus webhook, file and event routes) each need a token decision; 14 new endpoints for signed-in users (8 for tokens, 6 for connection requests), 3 unauthenticated app endpoints, 2 token-self endpoints, 1 server-rendered page; 2 settings panels plus a user-profile section; 2 email templates; 2 management commands; limits of 50 tokens per user and 10 per bot; 90-day retention for Activity and revoked tokens

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles or
gates. The gates below are taken from the repository's binding contributor rules in `AGENTS.md`
(research R21). The constitution file was not edited; that belongs to `/speckit-constitution`.

| Gate (from `AGENTS.md`) | Before research | After design |
|--------------------------|-----------------|--------------|
| Understand existing code and docs before designing | PASS — findings table in [research.md](./research.md) cites the code read | PASS |
| Be consistent with existing patterns; no duplicated access-control logic | PASS | PASS — one authorisation module (`zerver/lib/api_tokens.py`); enforcement in the existing shared helpers; view flags, group settings, audit log, rate-limit domains, `OutgoingSession`, Notification Bot and email templates reused |
| Make dangerous mistakes difficult | PASS | PASS — required scope argument checked by mypy; unannotated routes refused; channel-limited tokens refused on unflagged routes; explicit `is_channel_limited` flag |
| Every server change has tests; ~98% coverage kept | PASS (planned) | PASS (planned) — five new test modules plus additions to existing ones; see Project Structure |
| API changes documented with the double-entry changelog | PASS (planned) | PASS (planned) — `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/ZF-*.md` |
| User-facing changes update the help center | PASS (planned) | PASS (planned) — new and updated articles listed below |
| Minimal coherent commits; moves separate from changes | PASS (planned) | PASS (planned) — commit sequence below |
| No silent design or UX decisions | PASS with note | PASS with note — nobody was available, so each decision is written down in [research.md](./research.md) and the ones needing a maintainer are listed there under "Items a maintainer should confirm" |
| Pause for security-sensitive code, migrations, unspecified API design | **NOTED** | **NOTED** — all three apply. The instruction for this step was to decide and continue; the items are flagged for review rather than treated as approved. See Complexity Tracking. |

No gate fails. The last row is not a violation of a design principle but a process checkpoint that
could not be held; it is recorded so that it is held before implementation is merged.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── rest-api.md          # Token management endpoints, objects, errors
│   ├── connection-flow.md   # App-facing request, update, claim; connection screen
│   ├── scope-map.md         # Scope required by each existing operation
│   ├── events.md            # Real-time events behaviour for tokens
│   └── rotation-hook.md     # Rotation hook payload, signature, retries, destination rules
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

Existing directories only; no new top-level structure. `NEW` marks files this feature adds.

```text
zerver/
├── models/
│   ├── api_tokens.py                    # NEW: ApiToken, ApiTokenChannel, ApiTokenSecret,
│   │                                    #      ApiTokenConnectionRequest, ApiTokenActivity
│   ├── realms.py                        # two group settings, api_token_max_lifetime_days
│   └── realm_audit_logs.py              # new event types, acting_api_token_id
├── migrations/                          # NEW: 0819… (see data-model.md, "Migrations")
├── lib/
│   ├── api_tokens.py                    # NEW: ApiTokenScope, secret generation and lookup,
│   │                                    #      ApiTokenRequestContext, permission helpers
│   │                                    #      (who may view/edit/revoke, user_can_grant_scope)
│   ├── api_token_rotation.py            # NEW: hook URL validation, signing, delivery, retries
│   ├── rest.py                          # read scope flags; pass api_token_scope
│   ├── exceptions.py                    # ApiTokenInsufficientAccessError and other new codes
│   ├── message.py, narrow.py,           # channel-limit checks in has_message_access,
│   │   streams.py, attachments.py       #   fetch_messages, access_stream_common,
│   │                                    #   validate_attachment_request
│   ├── events.py                        # scope-filtered event types and initial data
│   ├── export.py                        # new tables in NON_EXPORTED_TABLES
│   └── webhooks/common.py               # no direct-message fallback for tokens
├── decorator.py                         # zt_ recognition; required api_token_scope argument
├── actions/
│   ├── api_tokens.py                    # NEW: create, edit, rotate, revoke, request, approve,
│   │                                    #      claim, expand; audit and activity records
│   ├── users.py, user_settings.py       # revoke on deactivation and password change
│   ├── realm_settings.py                # shorten tokens when the maximum is lowered
│   ├── message_send.py, message_edit.py # channel-limit checks on send and move
├── views/
│   ├── api_tokens.py                    # NEW: management endpoints, token-self endpoints
│   ├── api_token_connections.py         # NEW: unauthenticated app endpoints, /connect page,
│   │                                    #      connect / ask / approve / decline
│   ├── realm.py                         # three settings; refused for token requests
│   ├── events_register.py               # pass token restrictions to do_events_register
│   └── tusd.py                          # api_token_scope for resumable uploads
├── tornado/
│   ├── event_queue.py                   # ClientDescriptor token fields, accepts_event,
│   │                                    #   queue ownership, api_token_update handling
│   ├── views.py, django_api.py          # carry token fields into new queues
├── management/commands/
│   ├── deliver_api_token_rotations.py   # NEW: due rotations and retries, each minute
│   └── api_token_maintenance.py         # NEW: reminders, expiry, unclaimed, 90-day purge
├── openapi/zulip.yaml                   # new endpoints, errors, realm settings
├── filters.py                           # mask new secret parameters
└── tests/
    ├── test_api_tokens.py               # NEW
    ├── test_api_token_auth.py           # NEW: includes the scope-map fixture test
    ├── test_api_token_channels.py       # NEW: includes the all-routes channel sweep
    ├── test_api_token_connections.py    # NEW
    ├── test_api_token_rotation.py       # NEW
    └── test_decorators.py, test_event_system.py, test_events.py, test_realm.py,
        test_users.py, test_audit_log.py, test_openapi.py   # additions

zproject/
├── urls.py                              # scope flags on existing routes; new routes
├── tornado_urls.py                      # scope flags on events routes
├── default_settings.py                  # API_TOKENS_ENABLED; new rate-limit domains
└── computed_settings.py                 # only if the new setting needs wiring there

templates/zerver/
├── api_token_connect.html               # NEW: connection / review screen
└── emails/
    ├── api_token_receipt.{html,txt,subject.txt}          # NEW
    └── api_token_expiry_reminder.{html,txt,subject.txt}  # NEW

web/
├── src/
│   ├── settings_api_tokens.ts           # NEW: personal "API tokens & apps" panel
│   ├── settings_org_api_tokens.ts       # NEW: organization panel with Requests tab
│   ├── api_token_data.ts                # NEW: zod schemas, scope descriptions, fetch helpers
│   ├── api_token_connect.ts             # NEW: script for the /connect page
│   ├── settings_sections.ts, settings_panel_menu.ts, settings_org.ts,
│   │   settings_components.ts, group_permission_settings.ts, state_data.ts,
│   │   server_events_dispatch.js        # register panels and the three realm settings
│   ├── settings_bots.ts, settings_account.ts   # rename existing key UI to "Full access key"
│   └── user_profile.ts                  # tokens section for administrators
├── templates/settings/
│   ├── api_tokens_settings.hbs, api_token_row.hbs, api_token_form_modal.hbs,
│   │   api_token_secret_modal.hbs, api_token_activity_modal.hbs,
│   │   api_tokens_admin.hbs, api_token_request_row.hbs   # NEW
│   └── organization_permissions_admin.hbs       # three settings
├── styles/                              # panel and connect-page styles in existing files
├── tests/                               # node tests for api_token_data and panel logic
└── e2e-tests/                           # create-token and connect flows

starlight_help/src/content/docs/         # NEW: api-tokens.mdx, connected-apps.mdx,
                                         #      manage-api-tokens-in-your-organization.mdx;
                                         # updates to bot and integration articles
api_docs/                                # api-keys.md updated; NEW api-tokens.md,
                                         #   connecting-apps.md; unmerged.d/ZF-*.md
docs/production/                         # API_TOKENS_ENABLED and proxy note in settings docs
puppet/zulip/                            # supervisor entry and hourly zulip::cron entry
tools/run-dev                            # run deliver_api_token_rotations in development
```

**Structure Decision**: The feature is built inside Zulip's existing layout: models in
`zerver/models/`, state-changing logic in `zerver/actions/`, authorisation and helpers in
`zerver/lib/`, thin views in `zerver/views/`, routes in `zproject/urls.py`, web app code in
`web/src/` with Handlebars templates in `web/templates/settings/`, and documentation in
`starlight_help/` and `api_docs/`. Two new library modules carry the security-relevant logic so
that it exists once: `zerver/lib/api_tokens.py` (who may do what, scope and channel checks) and
`zerver/lib/api_token_rotation.py` (everything that makes an outbound request).

## Implementation Phases

Ordered so that each phase is independently testable and no phase leaves a token able to do more
than a later phase would allow. Each numbered item is intended as one commit or a short series of
them; `/speckit-tasks` breaks them down.

### Phase A — Foundations (no behaviour change)

1. Models and migrations; export classification; `API_TOKENS_ENABLED`; new error codes.
2. Realm settings (two group settings, maximum lifetime) with events, OpenAPI and changelog.
3. `RealmAuditLog.acting_api_token_id` and the new audit event types.

### Phase B — Tokens that authenticate (User Story 1, backend)

4. Prep commit: add the required `api_token_scope` argument to `validate_api_key` and its callers,
   passing `None` everywhere. No behaviour change; mypy proves every entry point was visited.
5. `zt_` recognition, lookup, identical-failure behaviour, request context, usage sampling.
6. Scope flags on routes per [contracts/scope-map.md](./contracts/scope-map.md), with the fixture
   test; webhook, file-route and resumable-upload entry points; governance settings refused.
7. Management endpoints: create, list, get, edit, revoke, manual rotate, activity, self.
8. Revocation on deactivation and password change; maximum-lifetime shortening; limits.

After step 5 a token authenticates but no route accepts it; routes open one scope at a time in
step 6, each with tests.

### Phase C — Channel limits (User Story 2)

9. Channel-limit checks in the shared helpers, behind the request context.
10. `api_token_channel_limited` route flags with the all-routes sweep test. Until this commit,
    channel-limited tokens are refused everywhere.
11. Events API: scope-filtered registration, `ClientDescriptor` token fields, queue ownership,
    `api_token_update` handling.

Tokens with any scope are refused on `register` and `events` until step 11.

### Phase D — Web app for tokens (User Stories 1, 2, 5, 8)

12. Personal panel, organization panel, user-profile section, the three settings in organization
    permissions, "Full access key" wording; receipt and reminder emails; maintenance command.

### Phase E — Connections (User Stories 3, 4, 7)

13. Request, update and claim endpoints with rate limits.
14. Connection screen, **Connect**, version check.
15. **Ask an administrator**, notifications, Requests tab, approve and decline, approver-backed
    rules.
16. Expansion requests.

### Phase F — Rotation (User Story 6)

17. Hook validation, signing, test delivery.
18. Automatic rotation, retries, failure notification, supervisor and development wiring.

### Phase G — Documentation and verification

19. Help center and API documentation; production settings documentation.
20. [quickstart.md](./quickstart.md) scenarios, visual checks of the new UI in light and dark
    themes and narrow widths, self-review checklist.

## Risks and how the design addresses them

| Risk | Mitigation |
|------|------------|
| A route or entry point is missed and a token does more than its scopes | Required argument (mypy), deny by default, fixture test over every URL pattern |
| A channel-limited token reaches other content through an unusual route | Enforcement in shared helpers, route flag as a second layer, sweep test over every flagged route, direct messages excluded at the query level |
| The request-scoped context leaks between requests | Set and reset in `try`/`finally` around the view call only; test that it is unset after success, error and exception |
| Existing API keys or clients regress | `zt_` prefix cannot match the 32-character key format; key code path untouched; existing auth tests run unchanged |
| Approval applies to a changed request | `version` compared under row lock in every decision |
| Secret disclosed after first display | Only hashes stored; secret created at claim; candidate secrets never persisted; log and email assertions |
| Rotation hook used to reach internal services | Proxy-only delivery, refused without a proxy, `https`-only redirects each checked by the proxy, short capped excerpt |
| Tornado restart with queues saved before the upgrade | `from_dict` defaults for the new fields |
| Migration cost on large installs | All additive; the `RealmAuditLog` column is nullable with no database default |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution principle is violated (the constitution is unfilled). Two items are recorded here
because they depart from what `AGENTS.md` would otherwise expect:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Planning continued through `AGENTS.md`'s "pause and discuss" triggers (security-sensitive code, migrations, API design not fully specified) | Nobody was available, and the instruction for this step was to decide, record and continue | Stopping would have produced no plan; instead every such decision is written down in [research.md](./research.md) and listed for maintainer review before merge |
| Request-scoped implicit state (`ApiTokenRequestContext` in a `ContextVar`), which the codebase otherwise avoids | FR-014 and FR-051 must hold at every existing and future call site of the access helpers and of audit-log creation | Passing a restriction argument through every view and helper fails open when one call site forgets it |
