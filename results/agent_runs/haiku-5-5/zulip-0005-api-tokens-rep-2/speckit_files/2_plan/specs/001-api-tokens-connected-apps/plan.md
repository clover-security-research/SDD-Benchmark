# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` (feature directory name; no git branch has been created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

**Note**: This plan was produced by `/speckit-plan` with no live clarification session. Every decision that would normally be a clarification question is recorded in [research.md](./research.md) under "Decisions taken without clarification" and is listed again in the Decisions section below.

## Summary

Add scoped, optionally channel-limited, optionally expiring API tokens to the Zulip server and web app, plus an approval-based "Connected apps" flow for third-party apps, admin visibility and revocation, and signed automatic rotation into an external secret store. The existing per-user and bot API keys keep working unchanged and are relabelled "Full access key" in the UI.

Technical approach, in one paragraph: tokens are a new table of hashed secrets (`zt_` prefix) checked in the same authentication entry points that validate API keys today (`validate_api_key` in `zerver/decorator.py`, the `api_key` path of webhook views, and the uploads `api_key` parameter). Each REST operation in `zproject/urls.py` declares the scopes it needs through the existing per-handler view-flag mechanism of `rest_path`, and an operation with no declared scope refuses token callers. Channel limits are enforced on the server for message fetch, message send, and real-time event queues. Connection requests use unauthenticated Django endpoints (rate-limited per organization) and a server-rendered consent page; approval and claim are two steps against a row that is only ever in one state. Rotation hook deliveries go through the existing `OutgoingSession` (Smokescreen-proxied) from a periodic sweep with a DB-tracked retry schedule.

## Technical Context

**Language/Version**: Python 3.10+ (`requires-python = ">=3.10"` in `pyproject.toml`) for the server; TypeScript for the web app (`web/src/`).

**Primary Dependencies**: Django (models, migrations, views), Tornado (real-time event queues, `zerver/tornado/`), `requests` via `zerver/lib/outgoing_http.py` (`OutgoingSession`), `cryptography` (already listed in `pyproject.toml`), Handlebars templates and the existing settings-panel modules in `web/src/`.

**Storage**: PostgreSQL (new tables and realm columns via Django migrations; see data-model.md). Redis/memcached cache is used only for the existing per-user API key lookup; token lookups are not cached (see research.md, D3). RabbitMQ is used for the existing queues; rotation retries are tracked in the database rather than through RabbitMQ.

**Testing**: `./tools/test-backend` (Django test runner, `zerver/tests/`), `./tools/test-js-with-node` for frontend unit tests, `./tools/lint` (ruff, mypy, eslint, stylelint, Handlebars, OpenAPI checks), the OpenAPI documentation tests in `zerver/openapi/`, and visual verification with the `visual-test` skill for the settings panels and consent page.

**Target Platform**: Linux servers (self-hosted and Zulip Cloud); web app in modern browsers. Mobile apps are unchanged in the beta (they hand off to the browser for connection approval, per spec Assumptions).

**Project Type**: Web service (Django/Tornado API) with a single-page web client.

**Performance Goals**: Token authentication adds at most one indexed primary lookup per request (unique index on the secret hash); no additional round trips for the existing per-user key path. Endpoint activity writes are upserts sampled to one row per endpoint per token per hour. No measured target beyond "no regression on the existing API test suite" (SC-008) is set in the spec; a load check is listed in quickstart.md.

**Constraints**: Revocation and expiry must take effect on the next request (SC-005), so token lookups cannot use the 7-day cache used for per-user keys. Secrets are never stored in retrievable form, except the per-token rotation signing secret, which must be retrievable to compute HMACs and is therefore encrypted at rest. Rotation hook destinations may be on private networks (spec Assumptions), which must be permitted by the Smokescreen egress policy for the hook role; that is a deployment change and is flagged as security-sensitive below. Existing API behavior must not change (SC-008).

**Scale/Scope**: Up to 50 active tokens per user and 10 per bot (FR-005); organizations with thousands of users; one endpoint-activity row per (token, endpoint, hour) for 90 days. Beta scope only: nine scopes, no third-party OAuth, no per-topic limits.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it has no ratified principles, so it provides no gates. The gates applied here are the repository's own rules from `AGENTS.md`, `CONTRIBUTING.md` and `.claude/rules/`:

| Gate | Status | How the plan satisfies it |
|------|--------|---------------------------|
| Read docs and existing code before design | PASS | Read `zerver/decorator.py`, `zerver/lib/rest.py`, `zerver/lib/outgoing_http.py`, `zerver/lib/queue.py`, `zerver/models/users.py`, `zerver/models/realms.py`, `zerver/lib/cache.py`, `zproject/urls.py`; findings recorded in research.md. |
| Minimal, coherent commits; each commit passes tests | PASS (planned) | Commit sequence is outlined in the Implementation Sequence below. |
| Security-sensitive code: pause for discussion | FLAGGED, decided | The spec makes this security-sensitive (secret handling, private-network hooks, approval). The plan records the decisions (research.md D2, D10, D11, D12) and lists them for review in "Security review items". Per the session instructions, no one was available to approve, so these are recorded decisions, not approvals. |
| Database migrations: pause for discussion | FLAGGED, decided | New tables and realm settings require migrations (`docs/subsystems/schema-migrations.md`). Decision: additive schema only, no data migration, no backfill (research.md D16). Flagged for maintainer review. |
| Change spans several subsystems: pause for discussion | FLAGGED, decided | Touches auth, message send/fetch, event queues, settings, web app, OpenAPI, emails and notification bot. This is inherent to the feature in the spec; the plan splits it into commits by subsystem to keep each reviewable. |
| API changes: compatibility | PASS | Existing endpoints and keys are unchanged. New endpoints only. API changelog entries are required (`.claude/rules/api-changelog.md`). |
| Help center docs for user-facing change | PLANNED | New help center articles for tokens, connected apps and admin page under `starlight_help/src/content/docs/` (see Implementation Sequence). |
| Visual verification of UI changes | PLANNED | `visual-test` skill for settings panel, organization page, Requests tab and consent page. |

**Result**: No gate is violated. Three items are flagged for review and proceed on recorded decisions.

**Post-design re-check (after Phase 1)**: The data model, contracts and quickstart keep the same gates. Scope declarations (D4) and the single migration (D16) remain the only structural changes to shared code, and each is isolated in its own commit in the Implementation Sequence. No new gate failures.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions, rationale, alternatives
├── data-model.md        # Phase 1 output: entities, fields, state transitions
├── quickstart.md        # Phase 1 output: runnable validation scenarios
├── contracts/           # Phase 1 output: external interfaces
│   ├── api-tokens-management.md   # Authenticated endpoints for tokens and connections
│   ├── connection-requests.md     # Unauthenticated start/update/poll endpoints and consent page
│   └── rotation-hook.md           # Outgoing signed delivery payload and test delivery
├── checklists/
│   └── requirements.md
└── tasks.md             # Created later by /speckit-tasks (not created by /speckit-plan)
```

### Source Code (repository root)

Paths below are new unless marked "(extend)". Existing modules are extended, not replaced.

```text
zerver/
├── models/
│   ├── api_tokens.py            # ApiToken, ApiTokenConnectionRequest, ApiTokenActivity, ApiTokenEndpointUsage
│   ├── realms.py                # (extend) can_create_api_tokens_group, can_approve_app_connections_group, api_token_max_lifetime_days
│   └── users.py                 # (extend) hook point only; UserProfile.api_key unchanged
├── lib/
│   ├── api_tokens.py            # Secret generation/hashing/format, scope catalog, effective-access check, expiry and rotation arithmetic
│   ├── api_token_scopes.py      # Scope names and the mapping helpers used by rest_path flags (may be merged into api_tokens.py if small)
│   ├── api_token_channels.py    # Channel-limit checks for fetch, send and event queues
│   ├── api_token_rotation.py    # Rotation sweep, hook payload, signing, delivery, retry schedule
│   ├── api_token_reminders.py   # Expiry reminder sweep (7 and 1 day) and cleanup (30-day deletion, endpoint sample retention)
│   ├── rate_limiter.py          # (extend) per-organization rule for unauthenticated connection requests
│   ├── utils.py                 # (extend) has_api_key_format accepts the zt_ secret format as well
│   ├── cache.py                 # (extend) no change to per-user key cache; token path is not cached
│   └── exceptions.py            # (extend) ApiTokenScopeError, ApiTokenExpiredError, ApiTokenRevokedError, ApiTokenChannelError
├── actions/
│   ├── api_tokens.py            # do_create_api_token, do_change_api_token, do_revoke_api_token, do_rotate_api_token,
│   │                            # do_request_app_connection, do_update_app_connection_request, do_decide_app_connection_request,
│   │                            # do_claim_app_connection_request, do_disconnect_app_connection
│   ├── user_settings.py         # (extend) do_change_password revokes scoped tokens (FR-038)
│   ├── users.py                 # (extend) do_deactivate_user revokes scoped tokens (FR-038)
│   └── realm_settings.py        # (extend) group settings and max-lifetime setting
├── views/
│   ├── api_tokens.py            # Authenticated management endpoints (rest_path targets) and internal web endpoints
│   ├── app_connections.py       # Unauthenticated start/update/poll endpoints and the consent page view
│   └── tusd.py                  # (no change)
├── tornado/
│   └── event_queue.py           # (extend) channel-restricted queues for token callers; scope-based event type filtering
├── management/commands/
│   └── sweep_api_tokens.py      # Periodic entry point: rotation due, hook retries, reminders, cleanup, endpoint sample retention
├── tests/
│   ├── test_api_tokens.py       # Model/action/lifecycle tests
│   ├── test_api_token_scopes.py # Every rest_path operation declares scopes or is explicitly excluded; refusal tests
│   ├── test_api_token_channels.py
│   ├── test_app_connections.py  # Unauthenticated endpoints, rate limits, state machine, claim-once
│   ├── test_api_token_rotation.py
│   └── test_api_token_admin.py  # Admin page, Requests tab, deactivation, password change
└── openapi/
    └── zulip.yaml               # (extend) new endpoints and schemas; api changelog entries

zproject/
├── urls.py                      # (extend) rest_path routes for management; plain Django routes for unauthenticated endpoints
└── default_settings.py          # (extend) API_TOKENS_ENABLED server setting; RATE_LIMITING_RULES entry

migrations:
zerver/migrations/0819_api_tokens.py          # (new, one migration; see D16)

templates/zerver/
├── app_connections/consent.html               # Server-rendered consent page (signed-out sign-in redirect, then approval)
└── emails/
    ├── api_token_receipt.html / .txt / .subject.txt
    ├── api_token_expiry_reminder.html / .txt / .subject.txt

web/src/
├── settings_api_tokens.ts       # Personal "API tokens & apps" panel (Settings → Personal)
├── settings_org_api_tokens.ts   # Organization "API tokens & apps" page and Requests tab
├── settings_account.ts          # (extend) label existing key as "Full access key"
└── …                            # Handlebars templates under web/templates/settings/ for the above

web/tests/                       # Node tests for the new modules

starlight_help/src/content/docs/
├── api-tokens.md                # (new) how to create and use tokens
├── connected-apps.md            # (new) connection approval and administrator requests
└── …                            # (extend) API key article: "Full access key" wording

api_docs/                        # (extend) only if the existing API guide links to auth methods
```

**Structure Decision**: Follow the existing Zulip layout: models in `zerver/models/`, business logic in `zerver/lib/` and state-changing functions in `zerver/actions/`, HTTP handlers in `zerver/views/` wired in `zproject/urls.py`, web UI in `web/src/` with Handlebars templates, and help content in `starlight_help/`. A single new migration is used. Unauthenticated endpoints are plain Django views because `rest_dispatch` in `zerver/lib/rest.py` refuses `/api` requests without credentials, so they cannot be declared through `rest_path`.

## Decisions

Decisions taken without clarification (full reasoning and alternatives in research.md):

- **D1** Secret format `zt_` + 40 base-62 characters, generated with `secrets`; stored as SHA-256 hex digest plus the last four characters.
- **D2** The secret of a connection is generated at claim time, so the plaintext is never persisted; the claim is a single conditional update from `approved` to `claimed`.
- **D3** Token lookups are not cached; the 7-day cache used for per-user keys (`maybe_get_user_profile_by_api_key`) is unchanged and not used for `zt_` secrets.
- **D4** Scopes are declared as view flags on each `rest_path` handler, the existing mechanism for `allow_incoming_webhooks` and `override_api_url_scheme`; a token calling an operation with no scope flag is refused.
- **D5** Channel limits are enforced server-side for fetch, send and event queues, not only by client-supplied narrows.
- **D6** Effective access is computed in one function as scopes intersected with the token user's current access, and it is used by every token check.
- **D7** Approval by someone other than the requester issues the token as the approver, and the approver's own access is checked against each requested item.
- **D8** Unauthenticated connection endpoints are plain Django views with a per-organization rate limit; the poll secret travels in a request header, not the URL.
- **D9** The consent page is server-rendered with a CSRF-protected form; the Requests tab and settings panels are in the single-page web app.
- **D10** Rotation hook deliveries and test deliveries share one function and use `OutgoingSession` (Smokescreen-proxied), with redirects followed and a 10-second timeout.
- **D11** Retry schedule for failed hook deliveries is tracked in the database: attempts at 0, 2, 10, 25, 50 and 120 minutes after the first attempt (five retries over two hours).
- **D12** Rotation signing secret is encrypted at rest with a key derived from `settings.SECRET_KEY`, and each delivery body is signed with HMAC-SHA256 over the raw body bytes.
- **D13** Expiry reminders (7 and 1 days) are produced by a periodic sweep using per-token "reminder sent" flags, not by scheduled emails, so that changes and revocations take effect.
- **D14** Lifecycle deletion: disconnected connections are deleted immediately; other revoked or expired tokens are deleted by the sweep 30 days after their end.
- **D15** Endpoint activity is an upsert keyed by (token, endpoint, hour), keeping a count and the last IP; rows older than 90 days are removed by the sweep.
- **D16** Schema changes are additive in a single migration with no data migration or backfill; existing keys are untouched.
- **D17** Feature gates: server setting `API_TOKENS_ENABLED` (default on); guests are refused in the creation and connection actions, not only in the UI.
- **D18** Revocation hooks: `do_change_password` and `do_deactivate_user` revoke scoped tokens in the same transaction. Lowering a user's role needs no hook because effective access is computed per request.
- **D19** Rate limit for unauthenticated connection requests: 20 creations per organization per hour and 60 polls per request per hour, configured through `RATE_LIMITING_RULES`; values are tunable and chosen here, not taken from the spec.
- **D20** Token secrets are accepted only on the `/api` Authorization path, the webhook `api_key` path and the uploads `api_key` path, the same places API keys are accepted today; the web (`/json`) session path never accepts them.

## Security review items (decided here, to be confirmed)

1. **Private-network rotation hooks (SSRF).** The spec requires hook URLs that may point at private addresses. Delivery goes through `OutgoingSession`, so Smokescreen's ACL is the only control on destinations. The plan does not bypass Smokescreen. Enabling private destinations is a deployment-level change for the hook role and must be approved by the operator. The approval screen shows the destination (FR-027).
2. **Secret handling.** Plaintext secrets exist only in the creation, claim and rotation responses. Logs, activity records and the audit log must never contain them; tests assert this.
3. **Approval as the token user.** An approver's access is used when they approve on behalf of a requester (FR-022). The approver is shown this on the Requests tab (FR-021).
4. **Rate limiting** protects approvers from flooding (D19).

## Implementation Sequence

Each step is a separate commit with its own tests, following `AGENTS.md`:

1. Prep (no behavior change): extend `has_api_key_format` to a named secret-format helper and add the `rest_path` scope flag plumbing with a test that every operation is accounted for.
2. Schema: models and the single migration (data-model.md), plus realm group settings and server setting.
3. Token core: secret generation, hashing, effective access, the `validate_api_key` branch for `zt_` secrets, and refusal rules (FR-003, FR-007 to FR-010).
4. Scope declarations for the nine scopes on existing operations (declared, not yet used by tokens for all endpoints) and the webhook and uploads paths.
5. Channel limits for fetch, send, and real-time event queues (FR-011 to FR-015).
6. Token management API and actions (creation, listing, rename, expiry, revoke, rotation settings, limits) with OpenAPI docs and changelog entries (FR-001, FR-005, FR-006, FR-039, FR-040, FR-052).
7. Connection requests: start, update, poll and claim endpoints; state machine; rate limit; expiry (FR-016 to FR-018, FR-023).
8. Consent page and approval flow with Notification Bot messages and receipt emails (FR-019 to FR-022, FR-024, FR-053, FR-054).
9. Scope extension of an existing connection (FR-025).
10. Rotation: sweep, signing, delivery, test delivery, retries, and failure notification (FR-028 to FR-035).
11. Lifecycle: deactivation and password-change revocation, reminders, deletion and activity retention (FR-036 to FR-038, FR-041 to FR-044).
12. Web app: personal panel, organization page, Requests tab, Full access key label, with node tests and visual tests.
13. Help center articles and the API changelog.

Steps 1 to 5 must land before any step that exposes token creation, so that no commit makes an operation reachable by a token without its scope check.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution has no ratified principles, so there are no constitutional violations. The following added complexity is inherent to the spec and is justified here.

| Added complexity | Why needed | Simpler alternative rejected because |
|------------------|-----------|--------------------------------------|
| Four new tables (tokens, connection requests, activity, endpoint usage) | Spec separates token lifecycle from the organization audit log (FR-046), requires per-token activity (FR-043) and sampled endpoint history (FR-044) | Reusing `RealmAuditLog` would mix credential events with organization audit events, which FR-046 forbids. |
| Database-tracked retry schedule for hooks | Spec requires five retries over two hours (FR-032) | Existing `retry_event` in `zerver/lib/queue.py` retries immediately and is capped at three (`MAX_REQUEST_RETRIES`), which does not meet the schedule. |
| Server-rendered consent page alongside the SPA | Signed-out users must sign in and land on the connection screen (User Story 3, FR-055) | An SPA route would need the client bootstrapped before sign-in and would depend on hash routing surviving the sign-in redirect; not verified to be reliable. |
| Scope flags on every REST operation | FR-009 requires every operation to declare a scope and to refuse tokens otherwise | Per-view decorator arguments would touch 176 `typed_endpoint` views and the webhook and uploads wrappers, and would be easy to miss. The `rest_path` table is the single list of operations, and a test can enforce it. |
