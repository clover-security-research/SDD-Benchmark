# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-scoped-api-tokens` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-scoped-api-tokens/spec.md`

## Summary

Add named credentials (`zt_…`) limited by scope and optionally by channel, with expiry, rotation and individual revocation. Apps can request one through a link that a person, or an administrator, approves. Administrators can see and revoke everything.

The design rests on five choices, explained in [research.md](./research.md):

1. **One entry point, refusing by default.** All API-key authentication already passes through `validate_api_key`. It will check each token against a registry of endpoints, and refuse any endpoint not listed.
2. **Channel limits in the existing access functions**, such as `has_message_access` and `check_basic_stream_access`, so every caller is covered.
3. **Real-time limits enforced in Tornado** at the only point where events enter a queue, and refreshed from the database on every request.
4. **No caching of token state**, so revocation applies to the next request.
5. **Rotation run from the database** by a new background command, sending through the existing outgoing proxy.

## Technical Context

**Language/Version**: Python 3.10+ (backend); TypeScript, Handlebars and CSS (web app)

**Primary Dependencies**: Django 5.2, Tornado, Pydantic through `typed_endpoint`, PyNaCl, `requests`. No new dependencies.

**Storage**: PostgreSQL for all token state; Redis for rate limits; RabbitMQ for events and usage; memcached for user profiles only, never tokens

**Testing**: `tools/test-backend`, `tools/test-js-with-node`, Puppeteer in `web/e2e-tests`, `tools/test-migrations`, `tools/lint` with mypy

**Target Platform**: Zulip Cloud and self-hosted Linux servers; current web and desktop apps

**Project Type**: Web application: Django and Tornado backend with a TypeScript frontend

**Performance Goals**: No noticeable difference from Full access keys (SC-010). At most three extra indexed queries per token request, and none for sessions or Full access keys.

**Constraints**:
- Revocation applies to the next request (FR-009); last use is accurate to one minute (FR-091)
- Each hook attempt ends within 10 seconds
- Migrations must work while the previous release is running
- Existing clients and keys must be unaffected

**Scale/Scope**: 50 active tokens per person and 10 per bot; about 170 existing API routes to classify; 13 operations from the spec plus 3 supporting ones; 3 new screens

No item remains NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. `AGENTS.md` is used instead.

| Rule | Before research | After design |
|---|---|---|
| Understand existing code first | Pass | Pass: findings are in research.md |
| Follow existing patterns | Pass | Pass, with the exceptions under Complexity Tracking |
| Small commits that each pass tests and are safe to deploy | Pass | Pass: see Delivery Order |
| Tests in the same commit, including failures | Pass | Pass: see Testing |
| API changes documented with the changelog system | Pass | Pass: each API commit includes them |
| No N+1 queries, unsafe SQL or unexplained `Any` | Pass | Pass |
| Online-safe migrations | Pass | Pass: staged in data-model.md |
| No silent design decisions | Pass | Pass: recorded here and in research.md |
| Pause to discuss security-sensitive work, migrations and API design | **Needs review** | **Needs review** |

The last rule applies to this whole feature, and nobody was available during planning. It does not block writing tasks. **Before implementation, a maintainer should review R3–R6, R11 and the refused list in [contracts/scopes.md](./contracts/scopes.md).**

## Project Structure

### Documentation (this feature)

```text
specs/001-scoped-api-tokens/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md
│   ├── scopes.md
│   ├── events.md
│   ├── rotation-webhook.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/
│   ├── api_tokens.py              # NEW: six models
│   ├── realms.py                  # Three settings
│   ├── realm_audit_logs.py        # acting_api_token
│   └── messages.py                # uploaded_by_api_token
├── migrations/                    # From 0819
├── lib/
│   ├── api_token_access.py        # NEW: ApiTokenAccess, ContextVar, channel limit helpers
│   ├── api_token_scopes.py        # NEW: scopes and endpoint registry
│   ├── api_tokens.py              # NEW: secrets, lookup, visibility, serialization
│   ├── api_token_requests.py      # NEW: access comparison, versions
│   ├── api_token_rotation.py      # NEW: signing, encryption, safe delivery
│   ├── rest.py, request.py, exceptions.py, rate_limiter.py
│   ├── message.py, narrow.py, streams.py, subscription_info.py, attachments.py
│   ├── events.py, event_types.py, event_schema.py
│   └── export.py
├── actions/
│   ├── api_tokens.py              # NEW: create, change, rotate, revoke
│   ├── api_token_requests.py      # NEW: propose, escalate, decide, claim
│   ├── message_send.py, message_flags.py, reactions.py, submessage.py, uploads.py
│   └── users.py, user_settings.py, bots.py, realm_settings.py
├── views/
│   ├── api_tokens.py              # NEW
│   ├── api_token_requests.py      # NEW
│   └── tusd.py, realm.py, events_register.py
├── decorator.py, middleware.py, filters.py
├── tornado/{event_queue,views,django_api}.py
├── worker/user_activity.py
├── management/commands/
│   ├── process_api_tokens.py      # NEW
│   ├── api_token_stats.py         # NEW
│   └── change_password.py
├── openapi/zulip.yaml
└── tests/test_api_token*.py       # NEW
analytics/lib/counts.py
templates/zerver/emails/api_token_{created,expiring}.*   # NEW
web/
├── src/{settings_api_tokens,org_api_tokens,connect_app,api_token_ui}.ts   # NEW
├── src/                           # settings_sections, hashchange, server_events_dispatch,
│                                  # user_profile, settings_config, state_data
├── templates/settings/            # New panels and dialogs
├── styles/
└── tests/, e2e-tests/
zproject/{urls,default_settings,prod_settings_template,sentry}.py
puppet/zulip/templates/{nginx.conf,supervisor/zulip-once.conf}.template.erb
starlight_help/src/content/docs/   # Help center
api_docs/, docs/production/        # API and server administration
```

**Structure Decision**: Use the existing layout: models, `lib` for shared logic, `actions` for state changes and events, thin views. The scope registry is its own module so that reviewers can read the whole policy in one place.

## Design by Area

### Authentication and scopes

- `validate_api_key` sends `zt_` values to `authenticate_api_token` and everything else to the current code. It returns the token's user as today, so views need no changes.
- Order: feature on, secret valid, token active, email matches, user active and not a guest, subdomain, incoming-webhook bot restrictions, scope, channel handling, parameters. Everything up to the user check gives the same 401.
- tusd refuses a rejected `zt_` credential instead of falling back to a session.
- `/connect` and all `/json` endpoints authenticate by session only, so tokens cannot approve anything.

### Channel limits

R5 lists the functions that change. Endpoints that bypass them are marked **Refused** for limited tokens. Files record the token that uploaded them, and that token can download them. A user's ownership of a file does not count for a limited token.

### Real-time events

Follow [contracts/events.md](./contracts/events.md). Saved queues from the previous release load as ordinary queues, which is correct because no tokens existed then. During an upgrade, a new Django process may talk to an old Tornado process, so token registration fails unless Tornado confirms the token ID in its response.

### Lifecycle

| Trigger | Effect |
|---|---|
| `do_deactivate_user` | Revokes the user's tokens and elevated connections they requested; expires their open requests; notifies each connection's user. Bots are handled by its existing cascade. |
| `do_change_password` | Revokes the user's own tokens, not their bots' |
| `do_change_user_role` to guest | Ends open queues; tokens fail while the user is a guest |
| `do_change_bot_owner` | None needed: management rights follow the current owner |
| Reactivation | Nothing is restored |
| Organization deactivated | Tokens are refused, and work again if it is reactivated |

### Rotation

R9–R11 and [contracts/rotation-webhook.md](./contracts/rotation-webhook.md). Revocation is checked again just before each attempt.

### Notifications

- **Email**: token created or connected; reminders 7 days and 1 day before expiry, to the token's user and requester. A bot's owner receives its emails. These never contain the secret.
- **Notification Bot**: approval requested, approved, declined, access lost before claim, rotation failed, hook changed, connection ended by deactivation.
- App and token names go in a code span longer than any run of backticks inside them, so they cannot add links, mentions or formatting. Names containing control or invisible characters are cleaned when saved.

### Keeping secrets out of logs

| Place | Change |
|---|---|
| nginx access log | Replace `api_key` values in the request and referrer |
| Sentry | Remove the `Authorization` header, `api_key`, and anything matching `zt_…` |
| Django error reports | Add `token`, `polling_secret`, `signing_secret` and `current_token` to filtered fields |
| Exceptions during delivery | Log the exception type and token ID, not the request |

### Settings

- `API_TOKENS_ENABLED = True` and `API_TOKEN_ROTATION_REDIRECT_HOSTS = []`, documented in `prod_settings_template.py`.
- `can_approve_app_connections_group` joins the existing owner-only check in `update_realm`.

## Delivery Order

Each item is one or more commits that pass tests alone. `API_TOKENS_ENABLED` defaults to `False` until item 9 lands, so no partly protected token can be created in production.

| # | Work | Stories |
|---|---|---|
| 1 | Redact `api_key` values in nginx logs and Sentry. Useful alone: **separate pull request** | — |
| 2 | Models, organization settings, export rules | 1 |
| 3 | Token authentication, scope registry, `GET /tokens/me`, and the test that every route is classified | 1 |
| 4 | Channel limits in messages, channels and files | 2 |
| 5 | Real-time limits, queue ownership, ending connections | 2 |
| 6 | Create, list, change, revoke and manually rotate; deactivation and password changes; creation email | 1, 2 |
| 7 | Usage records, audit log attribution, activity | 5 |
| 8 | Personal settings page, creation and one-time secret dialogs | 1, 2 |
| 9 | Organization page, user profile, deactivation and password warnings. **Turn the feature on** | 5 |
| 10 | Connection requests, connection screen, claim | 3 |
| 11 | Escalation, **Requests** tab, elevated connections | 4 |
| 12 | `process_api_tokens`: reminders, rotation, deliveries, tests, cleanup | 6 |
| 13 | Changing pending requests, adding access | 7 |
| 14 | Metrics command and count | — |
| 15 | At GA: rename to "Full access key" and recommend tokens in the documentation | — |

- Stories 1 and 2 ship together, because the channel limit must be complete before anyone can create a limited token.
- API and help center documentation is part of each item.
- Version comparison is part of item 10, even though apps cannot change requests until item 13.

## Testing

Write the security tests before the code they cover.

| Risk | Test |
|---|---|
| An unclassified endpoint accepts tokens | Walk every URL pattern, including `analytics` and `corporate` |
| Wrong scope accepted | Call each allowed endpoint with every scope except the required ones (SC-003) |
| Channel leak | Each **Filtered** endpoint with an allowed channel, another channel and a direct message; every event type in `event_schema.py` with a limited queue (SC-004) |
| An event type added later leaks | Fail if a type is not in the events allowlist or its refused list |
| Late revocation | Revoke, narrow and expire with a request waiting and with events buffered (SC-005) |
| Limits leaking to other people or requests | Same process, token request then session request; checks about another user during a token request |
| Races | Double claim, double decision, change during approval, limit reached at the same moment |
| Reaching internal addresses | Non-`https`, redirects to another host, a fourth redirect, proxy refusal, proxy disabled, slow response |
| Secret exposure | Scan logs, email, messages, events and tables after a full run (SC-008) |
| Existing behavior | Existing authentication, event and upload tests pass unmodified, with the feature on and off (SC-009) |

Also measure request time against a Full access key, and manually check every screen using `.claude/rules/ui-testing.md`. SC-001 and SC-002 need sessions with real users; SC-011 and SC-012 are measured after release.

## Requirements Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-009 | research R1–R3; data-model; Authentication and scopes |
| FR-010 to FR-014 | contracts/scopes.md; R4, R14 |
| FR-020 to FR-026 | R5, R6; contracts/events.md |
| FR-030 to FR-047 | R12, R13; data-model states; contracts/rest-api.md, ui.md |
| FR-050 to FR-052 | R12; contracts/rest-api.md |
| FR-060 to FR-068 | contracts/rest-api.md, ui.md; Lifecycle |
| FR-070 to FR-077 | R9–R11; contracts/rotation-webhook.md |
| FR-080 to FR-082 | Notifications |
| FR-090 to FR-094 | R7, R8; data-model |
| FR-100 to FR-103 | R3, R14, R18; Delivery Order; Testing |

## Main Risks

| Risk | Mitigation |
|---|---|
| A way of reading messages that bypasses the shared checks | Refuse by default, plus tests for each endpoint. A security review before item 9 |
| Withheld events confuse clients of limited tokens | Document them; test the official Python and JavaScript bindings |
| Permitting internal addresses for hooks also permits them for other integrations | State this in the administration guide |
| Changes to message and event code slow ordinary use | The limit is a single `None` check outside token requests; measure event delivery |
| Elevated connections act as an administrator | Clear review screen, approver must hold all access, and either person's deactivation ends it |

## Complexity Tracking

| Exception | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| A `ContextVar` for the current token | Channel checks and audit records are deep in shared code | Parameters would change hundreds of signatures, and one omission would expose data |
| Six new tables | Tokens, secrets, deliveries, requests, history and usage have different lifetimes | Combining them would mix permanent history with 90-day data and short-lived secrets |
| A new background process | Two-hour retries and timed rotation | Existing queues retry immediately and would hold secrets |
| Three endpoints beyond the PRD's list | The connection screen, **Ask an administrator** and **Activity** need them | No listed operation provides them; all three are session-only |
