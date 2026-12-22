# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add **API tokens** — named, scoped, optionally channel-limited, expiring and rotating credentials that belong to one user — alongside the unchanged per-user API key (relabelled **Full access key**), plus a **connected apps** flow in which an app requests access, a signed-in user approves it (or asks an administrator), and the app claims its token once with a poll secret.

Technical approach (details in [research.md](./research.md)):

- **Authentication**: `zt_`-prefixed secrets are recognized in the existing single choke point `zerver/decorator.py::access_user_by_api_key()`, looked up by SHA-256 hash with no cache, and produce the existing `INVALID_API_KEY` error on any failure. Every API-key entry point (HTTP Basic, webhook `api_key`, uploads `?api_key=`) therefore accepts tokens unchanged.
- **Authorization, two layers**: (1) a deny-by-default endpoint policy registry (`zerver/lib/api_token_scopes.py`) enforced in `zerver/lib/rest.py::rest_dispatch`, with a CI test requiring every `rest_path` route/method to declare a policy and marking which endpoints are safe for channel-limited tokens; (2) data-level channel enforcement via an `ApiTokenLimits` object attached to the per-request `UserProfile`, consulted by the existing message/stream/attachment access helpers, `fetch_messages`, message sending, `fetch_initial_state_data` and Tornado event delivery.
- **Data**: new models `ApiToken`, `ApiTokenChannel`, `ApiTokenConnectionRequest` (+ channels), `ApiTokenActivity`, `ApiTokenRotationDelivery`; three new `Realm` settings; new `RealmAuditLog` event types for lifecycle history that outlives tokens.
- **Background work**: a `process_api_tokens` management command run every 5 minutes by cron handles rotations, delivery retries, request expiry, expiry reminders and cleanup. Deliveries use `OutgoingSession` (Smokescreen) with no redirects, plus an application-level destination check using the same operator allow-list.
- **UI**: new personal and organization settings sections "API tokens & apps", a user-profile tab, and a server-rendered `/connect/<request_id>` page; live updates through new `api_token` / `api_token_request` events.

## Technical Context

**Language/Version**: Python ≥ 3.10 (Django 5.2) backend; TypeScript/JavaScript + Handlebars web frontend; Tornado for real-time events — all as already used in this repository.

**Primary Dependencies**: Django ORM/views, Zulip's `typed_endpoint`/`rest_path` request framework, Tornado event queues, Django management commands run by `zulip::cron`, `requests` via `zerver/lib/outgoing_http.py::OutgoingSession` (Smokescreen proxy), `cryptography` (AES-GCM, already a dependency), memcached (usage-sampling throttle only). No new third-party dependencies.

**Storage**: PostgreSQL (new tables and `Realm` columns via Django migrations after `0818_…`); memcached for non-authoritative throttling keys only.

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`, `zerver/tests/test_*.py`), `zerver/tests/test_events.py` + `event_schema.py` for events, `zerver/tests/test_openapi.py` for API docs, `./tools/test-js-with-node` for frontend logic, Puppeteer visual checks (`.claude/skills/visual-test`), `./tools/lint` (includes mypy and TypeScript).

**Target Platform**: Linux server (self-hosted Zulip and Zulip Cloud); modern browsers for the web UI; mobile apps hand off to the browser for the connect screen.

**Project Type**: Web service with web client (monorepo: Django/Tornado backend + TypeScript web app + Puppet deployment config).

**Performance Goals**: Token authentication within 5% of Full access key median latency (SC-008): one indexed lookup joining user+realm, one query for the channel list when present, no per-request writes except ≤1 usage sample per token/endpoint/hour; Tornado filtering uses in-memory sets captured at registration.

**Constraints**: Immediate effect of revocation/expiry/changes (no caching window, FR-009); secrets shown exactly once and never stored in plaintext except the rotation signing secret (needed for HMAC) and transient encrypted claim/delivery payloads; zero change for existing Full access key clients (SC-007); outgoing deliveries must not enable SSRF (FR-034).

**Scale/Scope**: ≤50 active tokens per human, ≤10 per bot; organizations up to Zulip Cloud scale (100k+ users); ~400 REST routes require a token policy decision; 7 user stories, 48 functional requirements.

No `NEEDS CLARIFICATION` items remain; all were resolved in [research.md](./research.md) (R1–R13).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholder principles only), so it defines no enforceable gates. Per the user's instruction to decide rather than ask, the gates below are taken from the repository's binding contributor rules (`AGENTS.md`, `CONTRIBUTING.md`, `.claude/rules/*`, `docs/contributing/*`), which govern this codebase in place of a constitution.

| # | Gate (source) | Pre-design | Post-design | Notes |
|---|---|---|---|---|
| G1 | Follow existing patterns; no new frameworks (`AGENTS.md` "Understand the Code Style") | PASS | PASS | Reuses `rest_path`, `typed_endpoint`, `access_*` helpers, group-permission settings, `RealmAuditLog`, `OutgoingSession`, `zulip::cron`, Notification Bot, `send_future_email`. |
| G2 | ~98–100% backend test coverage; tests with each change (`AGENTS.md` "Testing Requirements", `.claude/rules/testing.md`) | PASS | PASS | New test modules listed in Project Structure; policy-registry completeness test; leak/escalation suites for SC-003/SC-004. |
| G3 | API changes documented with double-entry changelog, `ZF-` feature level, never bump `API_FEATURE_LEVEL` manually (`.claude/rules/api-changelog.md`) | PASS | PASS | All endpoints/events in `zerver/openapi/zulip.yaml` + `api_docs/unmerged.d/ZF-*.md`; "New in Zulip 14.0". |
| G4 | API compatibility (`docs/processes/api-design.md`) | PASS | PASS | Purely additive; Full access key semantics unchanged; existing errors reused for invalid credentials. |
| G5 | Minimal coherent commits; moves separate from changes (`docs/contributing/commit-discipline.md`) | PASS | PASS | Phased delivery below is split into independently deployable commits (models+auth behind flag, scopes registry, channel limits, requests, rotation, UI). |
| G6 | Help center + API docs updated for user-facing changes (`docs/documentation/helpcenter.md`) | PASS | PASS | New help articles and updates listed below. |
| G7 | UI verified visually in all themes/sizes (`.claude/rules/ui-testing.md`) | PASS | PASS | Planned in quickstart/tasks; no design decisions left silent (UI follows existing settings-panel patterns). |
| G8 | "When to pause and discuss": security-sensitive code, migrations, multi-subsystem changes (`AGENTS.md`) | FLAG | FLAG (justified) | Inherent to the feature: security-sensitive auth, new migrations, touches auth/events/messages/settings. Recorded in Complexity Tracking; spec's "Security-driven decisions" and research decisions must be confirmed by maintainers before merge. Not a blocker for planning. |

**Result**: No unjustified violations. Proceed.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api-tokens-rest.md
│   ├── connection-requests.md
│   ├── events.md
│   └── rotation-delivery.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── api_tokens.py                 # NEW: ApiToken, ApiTokenChannel, ApiTokenConnectionRequest(+Channel),
│   │                                 #      ApiTokenActivity, ApiTokenRotationDelivery
│   ├── __init__.py                   # re-export new models
│   ├── realms.py                     # + can_create_api_tokens_group, can_approve_api_token_connections_group,
│   │                                 #   max_api_token_lifetime_days; REALM_PERMISSION_GROUP_SETTINGS
│   ├── realm_audit_logs.py           # + AuditLogEventType.API_TOKEN_*
│   └── users.py                      # + UserProfile.api_token_limits class attribute (non-DB, default None)
├── migrations/0819_…, 0820_…         # NEW: tables; realm fields + group backfill
├── lib/
│   ├── api_tokens.py                 # NEW: secret generation/hashing, access_user_by_api_token, ApiTokenLimits,
│   │                                 #      channel-limit helpers, usage sampling, AES-GCM helpers
│   ├── api_token_scopes.py           # NEW: ApiTokenScope, ENDPOINT_TOKEN_POLICIES, TOKEN_FORBIDDEN_ENDPOINTS,
│   │                                 #      event-type allow-lists
│   ├── api_token_rotation.py         # NEW: destination validation, signing, delivery, retry scheduling
│   ├── rest.py                       # rest_dispatch: enforce endpoint policy for token requests
│   ├── request.py                    # RequestNotes.api_token
│   ├── exceptions.py                 # ApiTokenScopeError (MISSING_TOKEN_SCOPE), RequestChangedError
│   ├── message.py                    # access_message*/has_message_access honor channel limits
│   ├── narrow.py                     # fetch_messages: restrict to allowed channel recipients
│   ├── streams.py, subscription_info.py   # stream access/listing honor channel limits
│   ├── attachments.py                # validate_attachment_request honors scope + channel limits
│   ├── events.py                     # do_events_register / fetch_initial_state_data filtering
│   ├── event_types.py, event_schema.py    # api_token, api_token_request events
│   ├── webhooks/common.py            # incoming webhooks: send_messages scope via shared send checks
│   └── rate_limiter.py               # (domains configured in zproject/default_settings.py)
├── actions/
│   ├── api_tokens.py                 # NEW: do_create/update/rotate/revoke_api_token, events, audit logs
│   ├── api_token_requests.py         # NEW: create/update/connect/request_approval/approve/decline/claim
│   ├── users.py                      # do_deactivate_user → revoke tokens + requested connections
│   ├── user_settings.py              # do_change_password → revoke tokens
│   └── realm_settings.py             # lowering max lifetime shortens tokens
├── decorator.py                      # access_user_by_api_key branches to tokens; webhook_view scope check
├── views/
│   ├── api_tokens.py                 # NEW: /api_tokens endpoints
│   └── api_token_requests.py         # NEW: app-facing + user-facing request endpoints, /connect page
├── tornado/event_queue.py            # ClientDescriptor token filtering + queue invalidation notice
├── management/commands/process_api_tokens.py   # NEW: periodic jobs
├── openapi/zulip.yaml                # document endpoints, events, realm settings, scope errors
└── tests/
    ├── test_api_tokens.py            # NEW: CRUD, auth, limits, expiry, revocation, password/deactivation
    ├── test_api_token_scopes.py      # NEW: registry completeness, per-scope allow/deny, forbidden endpoints
    ├── test_api_token_channel_limits.py   # NEW: leak suite across channel-aware endpoints + events
    ├── test_api_token_requests.py    # NEW: connect/claim/version binding/approval/escalation/rate limits
    ├── test_api_token_rotation.py    # NEW: rotation, grace period, SSRF checks, retries, signing
    └── (updated) test_events.py, test_decorators.py, test_realm.py, test_audit_log.py, test_openapi.py

zproject/
├── urls.py                           # rest_path entries + app-facing path() entries + /connect/<id>
├── default_settings.py               # API_TOKENS_ENABLED = True; rate limit domains
└── prod_settings_template.py         # document API_TOKENS_ENABLED

templates/zerver/
├── connect_app.html                  # NEW: connect screen
└── emails/api_token_receipt.*, api_token_expiry_reminder.*   # NEW email templates (no secrets)

web/
├── src/settings_api_tokens.ts        # NEW: personal + admin lists, create/edit modals, activity
├── src/api_token_data.ts             # NEW: client-side state updated by events
├── src/portico/connect-app.ts        # NEW: connect page script
├── src/settings_account.ts, settings_sections.ts, settings_panel_menu.ts, settings_org.ts,
│   admin.ts, user_profile.ts, server_events_dispatch.js   # wiring
├── templates/settings/api_tokens_settings.hbs, api_tokens_admin.hbs, api_token_*_modal.hbs  # NEW
├── templates/settings/account_settings.hbs   # "API key" → "Full access key"
├── styles/settings.css               # minimal additions following existing patterns
└── tests/settings_api_tokens.test.cjs, api_token_data.test.cjs   # NEW node tests

puppet/zulip/manifests/app_frontend_once.pp   # zulip::cron 'process-api-tokens' (every 5 minutes)

starlight_help/src/content/docs/
├── api-tokens.mdx, connected-apps.mdx, manage-api-tokens-in-your-organization.mdx   # NEW
└── (updated) bots-overview.mdx, manage-a-bot.mdx, restrict-bot-creation.mdx (cross-links), API key articles
api_docs/
├── api-tokens.md                     # NEW: scopes, channel limits, connecting apps, rotation verification
└── unmerged.d/ZF-XXXXXX.md           # changelog entries
docs/production/system-configuration.md  # API_TOKENS_ENABLED, rotation destinations & [http_proxy] allow-list
```

**Structure Decision**: Zulip's existing monorepo layout is used as-is: models in `zerver/models/`, domain logic in `zerver/lib/`, state-changing operations in `zerver/actions/`, HTTP handlers in `zerver/views/`, routes in `zproject/urls.py`, web client in `web/`, deployment in `puppet/`. New code goes into new, feature-named modules (`api_tokens*`) to keep reviewable boundaries; existing modules receive only narrow hook-ins at the choke points identified in research R1, R3–R6.

## Delivery phases (for `/speckit-tasks`)

Each phase is a set of minimal, independently deployable commits; tokens are unusable until Phase B lands (the format branch only accepts tokens once policies exist), so no intermediate commit widens access.

| Phase | Content | Stories / FRs |
|---|---|---|
| A | Models + migrations, realm settings, `API_TOKENS_ENABLED`, audit event types | FR-002, FR-040, FR-041 |
| B | Endpoint policy registry + completeness test; token auth branch; `rest_dispatch`/webhook enforcement; forbidden endpoints; create/list/revoke/`current` endpoints; password/deactivation revocation | US1; FR-001–FR-013, FR-038, FR-039 |
| C | Channel limits in data helpers, sending, files, `/register` + Tornado filtering, queue invalidation | US2; FR-014, FR-016–FR-019; SC-003 |
| D | Personal & admin web UI, Full access key relabel, user-profile tab, `api_token` event, help center | US1, US2, US6 UI; FR-015, FR-044 |
| E | Connection requests (app-facing + connect page + approvals + notifications + update requests), `api_token_request` event | US3, US4, US7; FR-020–FR-030 |
| F | Rotation (manual/auto), delivery + SSRF checks, retries, test delivery, cron | US5; FR-031–FR-037 |
| G | Activity tab, usage sampling, expiry reminders, receipt email, cleanup, metrics | US6; FR-042–FR-048 |

## Key risks and mitigations (pre-mortem)

| Risk | Mitigation |
|---|---|
| A new endpoint added later silently lets tokens through | Deny by default + `test_every_endpoint_has_token_policy`. |
| A channel-aware endpoint forgets to apply limits (leak) | Only explicitly marked endpoints reachable by channel-limited tokens; leak suite iterates the marked set; `api_token_limits` on the user object makes access helpers fail closed. |
| `api_token_limits` user object leaks into the shared user cache | Token path loads the user fresh (never `get_user_profile_by_api_key`'s cache); test asserts cached objects never carry limits. |
| Long-lived event queues outlive permission changes | Queue invalidation notice on every token change; polling re-authenticates. |
| SSRF via rotation destinations | https only, no redirects, Smokescreen + app-level IP check at save and each delivery, status-only test results. |
| Secret exposure in logs and error reports | Secrets travel in the Authorization header or the already-filtered `api_key` parameter; add any new secret-bearing parameter names to `zerver/filters.py::ZulipExceptionReporterFilter` and test that error reports don't contain `zt_`/`ztp_` values. |
| Performance regression | Query-count test; no cache needed initially; indexed hash lookup. |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Security-sensitive auth change touching several subsystems (auth, messages, events, settings) — AGENTS.md "pause and discuss" | Channel limits are only meaningful if enforced on every data path (FR-016–FR-018, SC-003) | Endpoint-only gating leaks via events/initial state; client-side narrowing is bypassable (spec security decisions). |
| New database tables and migrations | Tokens, requests, activity and deliveries are new persistent concepts | Reusing `UserProfile.api_key` or bot users can't express scopes, multiple credentials, or expiry. |
| Non-DB attribute `api_token_limits` on `UserProfile` instances | Propagates limits to all existing access helpers without hundreds of signature changes; fails closed | Explicit parameter threading fails open when one call site is missed; contextvars are implicit globals unsuitable for Tornado. |
| Rotation signing secret stored retrievably; encrypted transient claim/delivery payloads | HMAC signing and one-time async delivery require the values later | Hash-only storage makes signing/claiming impossible; precedent `Service.token`. |
