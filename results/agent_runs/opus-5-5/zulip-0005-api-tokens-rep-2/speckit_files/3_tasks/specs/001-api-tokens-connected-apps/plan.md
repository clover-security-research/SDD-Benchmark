# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add scoped, optionally channel-limited, expiring and rotatable API tokens
(`zt_…`) alongside the existing per-user API key (the "Full access key"),
an app-connection flow (unauthenticated request → connect screen →
self-approval or administrator approval → one-time claim), automatic
rotation delivered to an HMAC-signed `https` hook through Zulip's
Smokescreen outgoing proxy, and administrator visibility/revocation with an
Activity log.

Technical approach (details in [research.md](./research.md)):
tokens are recognised by prefix inside the existing
`access_user_by_api_key`, so every place that accepts an API key accepts
tokens and the legacy path is untouched; the matched token rides on
`RequestNotes`; `rest_dispatch` enforces a per-view scope declaration with
deny-by-default plus a second deny-by-default for channel-limited tokens;
the channel limit is applied at the existing message-access chokepoints
(`fetch_messages`/narrow, `access_message`/`bulk_access_messages`,
`validate_attachment_request`, send paths) and in Tornado's
`ClientDescriptor.accepts_event`. Secrets are stored as SHA-256 hashes;
claim-time secret generation and commit-on-delivery rotation mean a
plaintext secret is never persisted.

## Technical Context

**Language/Version**: Python 3.10+ (Django 5.x) backend; TypeScript +
Handlebars web app; Jinja2 server-rendered templates; Puppet for
production cron.

**Primary Dependencies**: Django, Tornado (real-time events),
`requests` via `zerver/lib/outgoing_http.OutgoingSession` (Smokescreen
proxy), Zulip queue workers (`deferred_work`, `email_senders`), Redis
rate limiter (`zerver/lib/rate_limiter.py`), remote cache
(`zerver/lib/cache.py`), existing group-setting framework.

**Storage**: PostgreSQL — three new tables (`ApiToken`,
`ApiTokenConnectionRequest`, `ApiTokenEvent`) in a new
`zerver/models/api_tokens.py`; three new `Realm` fields; new
`AuditLogEventType` values. Memcached for token lookup cache and usage
sampling keys. See [data-model.md](./data-model.md).

**Testing**: `./tools/test-backend` (Django `ZulipTestCase`, `time_machine`,
`responses` for outgoing HTTP), `./tools/test-js-with-node` for web
modules, `zerver/tests/test_openapi.py` for API doc/code consistency,
`/visual-test` skill (Puppeteer) for UI.

**Target Platform**: Linux server (Zulip Cloud and self-hosted), modern
browsers for the web app.

**Project Type**: Web service with bundled web application (Django + Tornado + TypeScript SPA).

**Performance Goals**: Token-authenticated requests within 5% median
latency of Full access key requests (SC-008): one cached lookup by hash,
one cache read for usage sampling, at most one queue publish per
token/endpoint/hour. Approver notifications within 1 minute (SC-006).

**Constraints**: Zero changes to Full access key behaviour (FR-053,
SC-005); secrets never stored or logged in plaintext (FR-005/FR-006);
deny-by-default for scopes and channel limits (FR-009, SC-003); outgoing
hook traffic only through Smokescreen, no redirects, 10 s timeout
(FR-036); revocation effective on the very next request including
Tornado queues (FR-041).

**Scale/Scope**: ≤50 tokens per human, ≤10 per bot; ≤100 open
connection requests per realm; ~135 `rest_path` routes plus webhook
views to classify; usage events purged after 90 days.

No `NEEDS CLARIFICATION` items remain; all were resolved in
[research.md](./research.md) (R1–R17).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template
(no ratified principles). The project's binding principles are therefore
taken from `AGENTS.md` and `docs/contributing/*`, which the repository's
`CLAUDE.md` makes mandatory:

| Gate (from AGENTS.md) | Pre-design | Post-design | Notes |
|---|---|---|---|
| Consistent with existing patterns/frameworks | PASS | PASS | Reuses `RequestNotes`, view decorators, `REALM_PERMISSION_GROUP_SETTINGS`, `OutgoingSession`/Smokescreen, `RateLimitedObject`, `zulip::cron`, `RealmAuditLog`, Notification Bot, email templates |
| Hard to make dangerous mistakes | PASS | PASS | Two deny-by-default checks; URL-walking test forces every new endpoint to declare or forbid; channel limit at shared chokepoints |
| ~98% backend coverage; tests in same commit | PASS | PASS | Five new test modules plus extensions (quickstart) |
| API docs with feature level via `api_docs/unmerged.d` | PASS | PASS | All endpoints in `zulip.yaml`, new `MISSING_SCOPE` error, `x-required-token-scope` |
| Help center for user-facing changes | PASS | PASS | New articles + updates to `api-keys.md` (see Project Structure) |
| Minimal coherent commits; moves separate | PASS | PASS | Commit series outlined in research R17 |
| No silent UX/design decisions | PASS (recorded) | PASS (recorded) | Nobody available; each decision recorded in research.md with alternatives |
| "When to pause": security-sensitive, migrations, multiple subsystems | FLAG | FLAG | Unavoidable for this feature; mitigated by separable commit series and explicit maintainer review of auth (R1–R4) and migrations. Not a violation, recorded in Complexity Tracking |

Result: **PASS** with the flagged review items above.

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
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── api_tokens.py                 # NEW: ApiToken, ApiTokenConnectionRequest, ApiTokenEvent
│   ├── __init__.py                   # re-export new models
│   ├── realms.py                     # 3 new Realm fields + group-setting registration
│   └── realm_audit_logs.py           # new AuditLogEventType values
├── migrations/
│   ├── 0819_api_tokens.py            # NEW (number fixed at merge)
│   └── 0820_realm_api_token_settings.py  # NEW
├── lib/
│   ├── api_tokens.py                 # NEW: TokenScope, ApiTokenAccess, hashing/generation,
│   │                                 #      access_user_by_api_token, @api_token_scope,
│   │                                 #      @api_token_channel_limit_enforced,
│   │                                 #      EVENT_TYPE_REQUIRED_SCOPE, cache keys
│   ├── api_token_hooks.py            # NEW: signed delivery via OutgoingSession
│   ├── request.py                    # RequestNotes.api_token
│   ├── rest.py                       # scope + channel-limit enforcement in rest_dispatch
│   ├── message.py                    # api_token_access in access_message & friends
│   ├── narrow.py                     # channel-limit condition in fetch_messages
│   ├── attachments.py                # channel-limit in validate_attachment_request
│   ├── events.py                     # restrict fetch_initial_state_data for tokens
│   ├── webhooks/common.py            # channel-limit in check_send_webhook_message
│   ├── rate_limiter.py               # per-IP / per-realm request domains
│   ├── export.py                     # NON_EXPORTED_TABLES
│   └── exceptions.py                 # MissingScopeError (MISSING_SCOPE), RequestChangedError
├── decorator.py                      # zt_ branch in access_user_by_api_key
├── actions/
│   ├── api_tokens.py                 # NEW: create/edit/rotate/revoke/claim/approve/... + audit/events
│   ├── users.py                      # do_deactivate_user → revoke owned tokens
│   ├── user_settings.py              # do_change_password → revoke owned tokens
│   ├── streams.py                    # channel deactivation → prune token lists
│   └── realm_settings.py             # max-lifetime lowering side effects
├── views/
│   ├── api_tokens.py                 # NEW: /tokens*, /api_token_requests*, /connect-app page
│   └── *.py                          # @api_token_scope declarations on existing views
├── tornado/event_queue.py            # ClientDescriptor token fields, accepts_event, notice
├── worker/deferred_work.py           # "api_token_used" handler
├── management/commands/process_api_token_schedule.py  # NEW periodic job
├── openapi/zulip.yaml                # new endpoints, x-required-token-scope, MISSING_SCOPE
└── tests/
    ├── test_api_tokens.py            # NEW: CRUD, limits, expiry, auth, revocation, caching
    ├── test_api_token_scopes.py      # NEW: URL-walking declaration test, per-scope behaviour
    ├── test_api_token_channel_limits.py  # NEW: every message-content path + events
    ├── test_api_token_connections.py # NEW: request/claim/approve/upgrade/rate limits
    └── test_api_token_rotation.py    # NEW: hook signing, retries, overlap, SSRF policy

zproject/
├── urls.py                           # new rest_path routes + /connect-app/<id>
├── default_settings.py               # API_TOKENS_ENABLED, rate-limit domains
└── prod_settings_template.py         # document API_TOKENS_ENABLED

templates/zerver/
├── connect_app.html                  # NEW connection screen
└── emails/api_token_receipt.*, api_token_expiry_reminder.*, api_token_lifetime_shortened.*  # NEW

web/
├── src/settings_api_tokens.ts        # NEW personal section (tokens, Connected apps, Requests)
├── src/settings_org_api_tokens.ts    # NEW organization section + Activity
├── src/api_token_scopes.ts           # NEW plain-word scope descriptions
├── src/settings_sections.ts, settings.ts, admin.ts, settings_org.ts  # wiring + realm settings
├── templates/settings/api_tokens_*.hbs  # NEW templates/modals
├── styles/settings.css               # minimal additions
└── tests/settings_api_tokens.test.cjs   # NEW node tests

puppet/zulip/manifests/app_frontend_once.pp   # zulip::cron process-api-token-schedule

api_docs/
├── api-keys.md                       # explain Full access key vs tokens
├── api-tokens.md                     # NEW: tokens, scopes, connecting apps, rotation hooks
├── rest-error-handling.md            # MISSING_SCOPE
└── unmerged.d/ZF-XXXXXX.md           # NEW changelog entry

starlight_help/src/content/docs/
├── manage-api-tokens.mdx             # NEW
├── connect-an-app.mdx                # NEW
├── approve-app-connections.mdx       # NEW
├── restrict-api-token-creation.mdx   # NEW (org settings)
└── view-all-bots-in-your-organization.mdx, manage-a-bot.mdx  # cross-links

docs/production/system-configuration.md, deployment.md  # API_TOKENS_ENABLED, hook allowlisting
```

**Structure Decision**: Zulip's existing monorepo layout is used as is:
backend models/actions/lib/views under `zerver/`, routes in
`zproject/urls.py`, the web app under `web/`, server-rendered pages under
`templates/zerver/`, and docs in `api_docs/`, `starlight_help/` and
`docs/`. New code goes in new `api_tokens` modules mirroring how other
features are split (`models/X.py`, `actions/X.py`, `views/X.py`,
`lib/X.py`); changes to existing modules are limited to the enforcement
chokepoints listed.

## Implementation phasing (input to `/speckit-tasks`)

1. **Foundation (US1)**: models + migrations, `zerver/lib/api_tokens.py`,
   auth branch, `RequestNotes.api_token`, scope enforcement in
   `rest_dispatch`, scope declarations on all views + URL-walking test,
   `/tokens` CRUD + `GET /tokens/me`, revocation hooks in user/password/
   realm actions, realm settings, server setting, audit log, usage sampling.
2. **Channel limits (US2)**: `ApiTokenAccess` through message/narrow/
   attachment/send/webhook chokepoints; Tornado descriptor filtering and
   `api_token_update` notices; initial-state filtering.
3. **Connections (US3, US4, US7)**: request model/endpoints, rate limits,
   connect page, approval/decline/claim, Notification Bot DMs, upgrades.
4. **Admin visibility (US5)**: organization lists, profile view, Activity.
5. **Rotation (US6)**: hook delivery, periodic job + cron, retries, DM.
6. **Web UI** for 1–5, **emails**, **docs** (API, help center, production).

Each phase is a separately reviewable commit series; earlier phases must
not depend on later ones.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Security-sensitive auth change + migrations + multi-subsystem feature without prior maintainer discussion (AGENTS.md "When to Pause") | The spec requires tokens to work everywhere API keys work, with enforcement in messages, events, uploads and webhooks | No smaller design satisfies FR-007/FR-016/FR-017; mitigated by keeping the legacy key path untouched (R1) and splitting into reviewable phases |
| Second deny-by-default layer for channel-limited tokens | A scope alone cannot guarantee every content path honours channel lists (SC-003) | Enforcing only at helpers would silently leak through any path not enumerated |
| Commit-on-delivery rotation instead of rotate-then-deliver | Retrying deliveries would otherwise require storing the plaintext secret | Storing a pending secret contradicts FR-005 |
