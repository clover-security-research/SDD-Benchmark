# Implementation Plan: API Tokens & Connected Apps

**Branch**: `001-api-tokens-connected-apps` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-api-tokens-connected-apps/spec.md`

## Summary

Add multiple named, scoped, expiring API tokens per user and bot, optionally limited to channels; let apps request access and have it approved in Zulip; rotate secrets automatically; and give administrators full visibility. Existing API keys keep working unchanged.

Technical approach:

1. **Authenticate** `zt_` secrets inside `validate_api_key`, which every API-key path already uses, by looking up a digest in the database on each request.
2. **Authorize by default-deny.** Each view declares its scope and how it treats channel limits; a view that declares nothing refuses tokens.
3. **Enforce channel limits in the access functions** that decide what a user can see, using a per-request context, and separately in Tornado for every event type.
4. **Bind approvals** to the reviewed version and resolved channels, and generate the token only when the app claims it.
5. **Rotate in two phases**: the old secret is retired only after the new one is known to have arrived.

Decisions and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Python ≥ 3.10; TypeScript for the web app

**Primary Dependencies**: Django 5.2, Tornado, `requests`/`urllib3`, `cryptography` (existing); Handlebars, jQuery and PostCSS on the frontend. No new dependencies.

**Storage**: PostgreSQL (new tables; nullable columns on `RealmAuditLog`, `Attachment`, `ArchivedAttachment`; three `Realm` settings). RabbitMQ (two new queues). Redis for rate limits only.

**Testing**: `tools/test-backend` (with `responses` and `time_machine`), `tools/test-js-with-node`, Puppeteer, `tools/test-api` for documented examples

**Target Platform**: Zulip Cloud and self-hosted Linux servers

**Project Type**: Web service with a web application

**Performance Goals**: No added queries for sessions or existing keys. At most two extra indexed queries per token request (secret with token; channels if limited). No measurable cost for non-token event queues.

**Constraints**: Revocation effective on the next request; last-used accurate within 2 minutes; deliveries time out after 10 seconds; migrations safe while the previous release runs; existing API behavior unchanged

**Scale/Scope**: 50 tokens per user and 10 per bot; about 20 new endpoints; every existing endpoint and event type classified; one new page, two settings sections, one profile tab

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The repository's `AGENTS.md` and `.claude/rules/` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Understand existing code first | Pass | Pass: 13 findings (F1–F13) drive the design |
| Reuse existing patterns | Pass | Pass: access functions, group settings, `cleanup_queue`, `invites_changed`, `deliver_scheduled_messages`, `OutgoingSession` |
| Hard to make dangerous mistakes | Pass | Pass: undeclared views, parameters, channel handling and event types are all refused |
| Minimal, coherent commits; each deployable | Pass | Pass: enforcement lands before anything can issue a token (see [Delivery order](#delivery-order)) |
| Tests with each change; API and help documentation | Pass | Pass: part of every phase |
| Online-safe migrations | Pass | Pass: research R14 |
| No N+1 queries, no formatted SQL | Pass | Pass: channel lists are fetched in bulk |
| Pause and discuss: security-sensitive, migrations, API design, several subsystems | **Applies** | **Applies**: no one was available, so the items under [Review before implementation](#review-before-implementation) need maintainers |

No gate is violated without justification.

## Project Structure

### Documentation (this feature)

```text
specs/001-api-tokens-connected-apps/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── rest-api.md            # Endpoints, permissions, errors
│   ├── scope-map.md           # What each scope permits; what is refused
│   ├── events.md              # Real-time events and /register
│   ├── rotation-delivery.md   # Payload, signature, retries, destinations
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                   # Created by /speckit-tasks
```

### Source Code (repository root)

```text
zerver/
├── models/api_tokens.py                 # new: all new models
├── models/{realms,realm_audit_logs,messages}.py
├── migrations/                          # new migrations
├── lib/
│   ├── api_tokens.py                    # new: scopes, secrets, lookup, serialization
│   ├── api_token_access.py              # new: APITokenAccess, request context, view policy
│   ├── api_token_events.py              # new: event types to scopes and channels
│   ├── app_connections.py               # new: resolving and checking requested access
│   ├── outgoing_http.py                 # RotationDeliverySession
│   ├── message.py, narrow.py, streams.py, attachments.py, topic.py,
│   │   drafts.py, scheduled_messages.py, events.py, subscription_info.py   # channel limits
│   └── rest.py, request.py, exceptions.py, export.py, event_types.py
├── actions/
│   ├── api_tokens.py                    # new: create, change, rotate, end
│   ├── app_connections.py               # new: request state transitions
│   └── users.py, user_settings.py, bots.py, uploads.py, message_*.py, reactions.py, submessage.py
├── decorator.py                         # recognize and authorize tokens
├── filters.py
├── views/
│   ├── api_tokens.py, app_connections.py   # new
│   └── existing views                   # policy declarations
├── tornado/{event_queue,views,django_api}.py
├── worker/{api_token_usage,api_token_deliveries}.py             # new
├── management/commands/process_api_token_jobs.py                # new
├── management/commands/change_password.py
├── openapi/zulip.yaml, openapi/python_examples.py
└── tests/test_api_token*.py, tests/test_app_connections.py      # new

zproject/{urls,default_settings,computed_settings,prod_settings_template,sentry}.py
puppet/zulip/                            # queues, supervisor program, log redaction
scripts/{restart-server,stop-server}, scripts/lib/check_rabbitmq_queue.py, tools/run-dev

templates/zerver/connect_app.html, templates/zerver/emails/api_token_*     # new
web/
├── src/{api_tokens_ui,api_tokens_data,settings_api_tokens}.ts             # new
├── src/portico/connect_app.ts                                             # new
├── src/{settings_sections,settings_org,settings_config,settings_components,
│        group_permission_settings,server_events_dispatch,state_data,
│        settings_account,user_profile}
├── templates/settings/api_token_*.hbs, styles/, webpack.assets.json
└── tests/, e2e-tests/api-tokens.test.ts

api_docs/, starlight_help/src/content/docs/, docs/production/, docs/subsystems/
```

**Structure Decision**: Follow Zulip's existing layout: models, then `lib` for rules, `actions` for state changes, and thin views. Rules used by both Django and Tornado (`api_token_events.py`) do no database access.

## Design

### Request path

1. `validate_api_key` sees the `zt_` prefix, looks up the digest, and checks the setting, expiry, state and email. The existing account, subdomain and bot-type checks follow.
2. The shared helper checks that the user is not a guest, then the view's policy: declared, scope held, channel handling acceptable. It runs outside basic auth's error-rewriting block (F2) and is used by all four entry points (F1).
3. The view runs inside the token context. Access functions intersect with the listed channels.
4. Usage is queued. For tusd, any failure with a `zt_` secret rejects the upload and never falls back to a session (F3).

### Where each risk is handled

| Risk | Control | Contract or research |
|---|---|---|
| New endpoint or event exposes data to tokens | Default deny; classification tests | [scope-map](contracts/scope-map.md), [events](contracts/events.md) |
| Client ignores channel limits | Enforced in access functions and Tornado | R5, R6 |
| Private file laundered through a listed channel | Checked when a message claims a file | R5 |
| App changes the request between review and click | Version and channel IDs compared under a lock | R7 |
| Requester gains an approver's access | Permission table; mandatory channel list; no direct messages | [rest-api](contracts/rest-api.md) |
| Token used to get stronger credentials | No scope covers credentials; session required | R3, R12 |
| Failed rotation causes an outage | Two phases; first use proves delivery | R9 |
| Delivery used to reach internal systems | Connects only to the checked address | R8 |
| Secrets in logs | Redaction in nginx, Sentry, Django | R11 |
| Evidence erased | Tokens kept after ending; append-only history | R10 |

### Operational notes

- **Settings**: `API_TOKENS_ENABLED` (default `True`), `API_TOKEN_ROTATION_ALLOWED_INTERNAL_DESTINATIONS` (default empty; ignored on Zulip Cloud).
- **Turning it off** refuses every token and request at once without deleting anything.
- **Rollback**: older code rejects `zt_` secrets as malformed keys, so a rollback fails closed.
- **Metrics**: tokens created, share of traffic, approval rate and time, and rotation success come from the new tables, without message content or secrets.

## Delivery order

Each step is a series of commits with tests and documentation. Until step 4, nothing outside tests can create a token.

| Step | Contents | Stories |
|---|---|---|
| 1. Foundation | Models, secrets, authentication at all four entry points, default-deny policies, errors, log redaction, audit attribution | – |
| 2. Scopes | Classify every endpoint; parameter allowlists; event types and `/register` by scope; queue binding | 1 |
| 3. Channel limits | Access functions, sending, files, events, uncooperative-client tests | 2 |
| 4. Token management | Actions, endpoints, organization settings, personal settings page, emails, reminders, activity, effects of deactivation and password changes | 1, 2, part of 5 |
| 5. Connecting apps | Requests, claim, connect page | 3 |
| 6. Approval | Ask, approve, decline, Requests tab, requester permissions | 4 |
| 7. Oversight | Organization list, user profile tab, ended tokens | 5 |
| 8. Rotation | Delivery session, worker, schedule, test delivery | 6 |
| 9. Expansion | Expansion requests | 7 |
| 10. General availability | "Full access key" wording; documentation recommending tokens | – |

Until step 8, connection requests that include a delivery address are refused, so no one approves something that does not work yet.

Channel limits come before any interface because offering a token without them, then adding them, would mean an interface that promises less than Story 2 requires. `change_password` (F12) is a useful fix by itself and can be a separate PR.

## Testing strategy

- **Completeness**: compare all routes and event types with the contracts; fail on anything unclassified.
- **Uncooperative client**: for every `filtered` operation, a user with direct messages, another public channel and another private channel, asserting on both responses and database state. For errors, compare unlisted with nonexistent.
- **Races**: two claims, two approvals, update against approval, revocation during delivery, creation at the limit. Use `ZulipTransactionTestCase` where real transactions are needed.
- **Events**: undelivered events after narrowing, reload of persisted queues, queue use with other credentials.
- **Delivery**: name resolving to mixed or changing addresses, embedded IPv4 forms, redirects, timeouts, wrong certificate, with and without a proxy.
- **Compatibility**: existing key responses byte-for-byte unchanged; query counts unchanged for sessions and keys.
- **Interface**: node tests, a Puppeteer flow, and visual checks following `.claude/rules/ui-testing.md`.

## Review before implementation

These were decided without stakeholders. The specification also asks for D1–D17 to be confirmed.

1. **Session required to create or change tokens** (R12): stricter than the specification; scripts cannot mint tokens with a Full access key.
2. **`INVALID_API_KEY` over basic auth** for `zt_` secrets only (R4): today's wrong keys get `UNAUTHORIZED` there, contrary to what the specification assumes.
3. **Marking as read needs `messages:manage`** (R3): simple bots that mark messages as read need a broader scope.
4. **Approvers' role changes** (R3): `users:manage` can indirectly affect who approves apps.
5. **Messages moved into a listed channel** do not produce a real-time event (R6).
6. **Per-request context** for enforcement (R2): implicit state, chosen because omission would otherwise fail open.
7. **Servers without local DNS** for public names cannot deliver rotations (R8).

## Complexity Tracking

No constitution violations. Notable complexity and its reason:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Request-scoped context | Access checks have dozens of callers | A parameter that someone forgets fails open |
| Separate secrets table | Current, previous and pending secrets, each uniquely indexed | Columns on the token need three indexes and error-prone swaps |
| Enforcement in both Django and Tornado | Events do not pass through Django's access checks | A client-supplied filter covers only message events |
| Two workers and one scheduled command | Slow receivers must not delay usage records, reminders or expiry | One queue lets a slow receiver block the rest |
