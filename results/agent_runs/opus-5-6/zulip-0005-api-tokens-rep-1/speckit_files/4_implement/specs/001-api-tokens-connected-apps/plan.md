# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

## Summary

Add named credentials limited by scope, channel and expiry, with automatic rotation, and a flow in which an app asks for access and a user or administrator approves it.

The approach:

- **Tokens refuse by default.** Each API view declares the scope it needs; a view that declares nothing refuses tokens. The check runs at all four places that accept an API key.
- **Channel limits live in the shared access helpers**, such as `has_message_access`, `check_basic_stream_access` and `get_base_query_for_search`. They read the current token from a `ContextVar`, so views can't forget them.
- **Tornado filters events per token.** Each event queue is bound to the credential that opened it, and a change to the token ends its queues.
- **App tokens are created at the moment of the claim**, so no secret is ever stored for pickup.
- **A supervised worker** handles rotation, retries, reminders and cleanup, with its state in the database.

Full access keys keep their current code path and responses.

## Technical Context

**Language/Version**: Python 3 and TypeScript, at the versions this checkout supports (`14.0-dev`)

**Primary Dependencies**: Django, Tornado, Pydantic (`typed_endpoint`), `requests` through `OutgoingSession`, `cryptography`; Handlebars and webpack for the web app. No new dependencies

**Storage**: PostgreSQL (6 new tables, 4 new columns); memcached to sample use; RabbitMQ for Tornado notices and traffic counts

**Testing**: `tools/test-backend`, `tools/test-js-with-node`, `tools/lint` (includes mypy and TypeScript), Puppeteer through the `visual-test` skill

**Target Platform**: Zulip Cloud and self-hosted Linux servers; the web app; the connect page also in mobile browsers

**Project Type**: Web application (Django and Tornado backend, TypeScript frontend)

**Performance Goals**: No additional queries for Full access key requests; at most 2 additional queries to authenticate a token

**Constraints**: Revocation effective on the next request; hook attempts end within 10 seconds; no secret in logs, emails or exports; migrations don't lock large tables

**Scale/Scope**: 50 tokens per human, 10 per bot; about 200 existing API operations to classify; 13 specified endpoints, plus one for activity

No item needs clarification; see [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The gates below come from `AGENTS.md`, the repository's binding rules.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code before proposing | Pass | Pass: findings and their consequences are in research.md |
| Follow existing patterns; avoid duplicated access control | Pass | Pass: limits are added to existing helpers; workers, settings, exports and outgoing requests follow named precedents |
| Minimal, coherent commits, each safe to deploy | Pass | Pass: tokens stay off by default until enforcement is complete (see [Order of work](#order-of-work)) |
| Tests with every change | Pass | Pass: tests ship in the same commit, including an exhaustive check of every route |
| API and help center documentation | Pass | Pass: included per phase |
| No silent design decisions | Pass | Pass with follow-up: decisions are recorded and marked for review |
| Pause to discuss security-sensitive code, migrations and API design | **Follow-up** | **Follow-up**: nobody was available. Review is required before merge, see below |

No gate is violated without justification.

**Review needed before merging**: the items listed at the end of [research.md](research.md#items-for-review), including the spec's unconfirmed PRD differences D1–D14.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions and alternatives
├── data-model.md        # Tables, states, permissions
├── quickstart.md        # End-to-end validation
├── contracts/
│   ├── scopes.md        # Scope for every operation and event type
│   ├── rest-api.md      # Endpoints and errors
│   ├── rotation-hook.md # Delivery format and rules
│   └── web-ui.md        # Screens and messages
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── api_tokens.py                  # NEW: the six models
│   ├── realms.py, realm_audit_logs.py # Settings; acting_api_token_id
├── migrations/                        # NEW: five, see data-model.md
├── lib/
│   ├── api_token_access.py            # NEW: TokenAccess, ContextVar, scope catalog, @api_token_access
│   ├── api_tokens.py                  # NEW: generate, hash, authenticate, serialize, permission checks
│   ├── api_token_events.py            # NEW: event and initial-state filtering
│   ├── api_token_hooks.py             # NEW: sign, send, follow redirects, encrypt
│   ├── token_requests.py              # NEW: resolve and compare requested access
│   ├── rest.py, exceptions.py, rate_limiter.py
│   ├── message.py, narrow.py, streams.py, attachments.py, mention.py, subscription_info.py
│   └── events.py, export.py, import_realm.py
├── actions/
│   ├── api_tokens.py                  # NEW: create, edit, rotate, revoke
│   ├── token_requests.py              # NEW: submit, approve, decline, claim
│   ├── message_send.py, reactions.py, submessage.py
│   └── users.py, user_settings.py     # Revoke on deactivation and password change
├── decorator.py                       # Token authentication and scope check
├── views/
│   ├── api_tokens.py, token_requests.py  # NEW
│   └── tusd.py, users.py, realm.py, and @api_token_access on allowed views
├── tornado/event_queue.py, views.py, django_api.py
├── worker/user_activity.py
├── management/commands/
│   ├── process_api_tokens.py, api_token_stats.py  # NEW
│   └── change_password.py             # Use do_change_password
├── openapi/zulip.yaml
└── tests/                             # NEW: six test modules, see quickstart.md
analytics/lib/counts.py
zproject/                              # urls.py, default_settings.py, prod_settings_template.py
templates/zerver/
├── connect_app.html                   # NEW
└── emails/                            # NEW: receipt, expiry reminder
web/
├── src/settings_api_tokens.ts, settings_org_api_tokens.ts, api_tokens_data.ts  # NEW
├── src/portico/connect-app.ts         # NEW
├── src/user_deactivation_ui.ts, user_profile.ts, settings_account.ts, settings_org.ts
├── templates/settings/                # NEW: panels, dialogs, rows
└── webpack.assets.json
puppet/zulip/templates/                # Supervisor entry, nginx log redaction
scripts/restart-server, scripts/stop-server, tools/run-dev
api_docs/, starlight_help/, docs/production/deployment.md
```

**Structure Decision**: The feature uses Zulip's existing layout (`models`, `lib`, `actions`, `views`), with no new Django app. `api_token_access.py` imports no models, so the model, decorator and Tornado layers can all use it without import cycles.

## Design Overview

### A request made with a token

1. An entry point sees a `zt_` credential and looks up its hash. Failure gives `401` `INVALID_API_KEY`.
2. It checks that the user and realm are active and that the realm and email match, and applies the existing restriction on incoming webhook bots. A token used on another organization's host gets the same `401`.
3. It reads the rule on the chosen view. No rule, a missing scope, or a channel-limited token on a `REFUSED` view gives `403`.
4. It runs the view with the token context set. Access helpers narrow what the user could reach; audit log rows record the token.
5. It records sampled use.

### Keeping limits complete

A missed route or event type is the main risk of this feature. Four defenses:

- Views and event types without a declaration are refused.
- A test calls every route with a token and compares the outcome with a checked-in table, so a new route forces a decision.
- A test classifies every event type in `event_types.py` and every key returned by `fetch_initial_state_data`.
- A test gives a channel-limited token to a user with varied data, calls every allowed operation, and searches the responses for markers planted in direct messages and unlisted channels (SC-003, SC-004).

### Lifecycle

Every change goes through `zerver/actions/api_tokens.py`, which in one transaction updates the token, writes activity and the audit log, and schedules the Tornado notice for after commit.

## Order of work

`API_TOKENS_ENABLED` is off by default until step 5 is complete, so an unfinished limit never reaches a deployed server.

| Step | Contents | Stories |
|---|---|---|
| 1. Preparation | `channel_id` on message-related events; general pruning of internal data; `change_password` uses the action. No user-visible change | — |
| 2. Foundation | Models, migrations, settings, token authentication, scope declarations, route test, audit log column, nginx redaction, export exclusions | 1, 5 |
| 3. Channel limits | Access helpers, attachments, history redaction, leak test | 2 |
| 4. Events | Queue binding, filtering, initial data, ending queues | 1, 2 |
| 5. Token management | Actions, endpoints, revocation on deactivation and password change, activity, receipts and reminders, worker; then turn the setting on | 1, 5 |
| 6. Personal settings interface | Create, edit, revoke; password change notice | 1, 2 |
| 7. Connecting apps | Requests, claim, connect page, connected apps list | 3 |
| 8. Administrator approval | Approver flow, Requests tab, requester restrictions, deactivation choice | 4 |
| 9. Administration | Organization list, activity tab, profile, history | 5 |
| 10. Rotation | Delivery, retries, test delivery, interface | 6 |
| 11. Changing access | Highlighting changes, extending connections | 7 |
| 12. Measures and wording | Traffic share, statistics command, "Full access key" naming at GA | — |

Steps 3 and 4 are both P1 and must land before tokens are turned on, because a token that streams everything would break the promise of User Story 2. Each step includes its own API documentation, changelog entry and help center changes. Step 1 is worth proposing upstream as a separate pull request.

## Risks

| Risk | Mitigation |
|---|---|
| An access path misses the channel limit | The four defenses above; security review before beta |
| Code running for a token hands an access decision to a queue worker, where the context is gone | Reviewed for every allowed view; noted beside the `ContextVar` |
| Narrowing a shared helper changes behavior for ordinary users | The helpers return at once when there is no token; existing tests and query counts must not change |
| A hook accepts a secret but the final failure discards it | The pending secret works through all retries; receivers are told to answer with success only once it is stored |
| Tornado is upgraded or rolled back with token queues saved to disk | New versions treat a missing field as "no token"; older versions reject token credentials, so an app can't read its restored queue |
| The three organization settings are changed through group membership | Accepted in the spec's assumptions; shown as high impact on the review screen |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Ambient state (`ContextVar`) in access checks | Helpers and audit log rows need the token, and most callers have only a `UserProfile` | Passing it explicitly changes hundreds of signatures, and one omission silently removes the limit |
| A new supervised process | Retries over 2 hours and scheduled rotation must survive restarts | Queue workers would block while waiting; cron adds a second mechanism beside the existing `deliver_scheduled_*` pattern |
| Separate table for secrets | Current, previous and pending secrets share one unique index and are erased by deleting a row | Three sets of columns need three lookups per request, and can't enforce uniqueness across them |
