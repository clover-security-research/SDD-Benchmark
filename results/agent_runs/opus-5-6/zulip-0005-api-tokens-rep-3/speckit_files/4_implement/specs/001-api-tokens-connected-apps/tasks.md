---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The specification requires them (SC-003, SC-004, SC-005, SC-006), as do the plan's testing strategy and `AGENTS.md`.

**Organization**: Tasks are grouped by user story, so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US7)
- `F1`–`F13` and `R1`–`R14` refer to research.md; `FR-…`, `SC-…` and `D…` refer to spec.md
- "Constraints: data-model.md" is followed by the exact `Entity.field` names whose rules in that file the task implements

## Path Conventions

Paths are relative to the repository root. The backend is in `zerver/` and `zproject/`, the web app in `web/`. Migrations take the next free number in `zerver/migrations/` (0818 is the latest at the time of writing).

## Decisions made while generating these tasks

No one was available to answer questions. These should be confirmed along with the plan's "Review before implementation" list.

| # | Decision | Why |
|---|---|---|
| T-A | `API_TOKENS_ENABLED` starts as `False` and becomes `True`, the documented default, in T069, after channel limits are enforced. Development and test settings turn it on from the start. | The plan's delivery order puts channel limits before anything that can issue a token, but Spec Kit phases follow stories. The switch preserves the plan's guarantee: no server offers tokens by default until Stories 1 and 2 are both done. |
| T-B | In Story 1, operations marked "filtered" in contracts/scope-map.md keep the default `REFUSED` for channel-limited tokens, and creation refuses `channel_ids`. Story 2 changes both. | An unfinished limit fails closed. |
| T-C | Models needed by only one story are created in that story. `APITokenActivity.connection_request` is therefore added in Story 3. | Follows the story organization; every migration remains additive. |
| T-D | Ending tokens on deactivation and password change, and the organization settings, are in Story 1. | The plan's step 4 includes them, and tokens should not be offered without them. |
| T-E | Lifecycle activity for a connection request is first written when a user connects or asks, starting with a "requested" entry that has the original creation time and any earlier updates. | data-model.md deletes requests no user acted on, but also says activity rows are never changed or deleted. Untouched requests must therefore have none. |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the starting point and add the switch that everything else checks

- [X] T001 Confirm the baseline: run `./tools/provision` if needed, then `zerver.tests.test_decorators`, `zerver.tests.test_event_queue`, `zerver.tests.test_events` and `zerver.tests.test_tusd` with `./tools/test-backend`, and record any existing failures before changing code
- [X] T002 Add `API_TOKENS_ENABLED` (initially `False`, see T-A) to `zproject/default_settings.py`, set it to `True` in `zproject/dev_settings.py` and `zproject/test_extra_settings.py`, and document it, commented out, in `zproject/prod_settings_template.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Recognize `zt_` secrets everywhere API keys are accepted, and refuse them everywhere until a view declares a policy (plan step 1)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Models

- [X] T003 Create `APIToken` with its indexes and check constraint in `zerver/models/api_tokens.py`, and export it from `zerver/models/__init__.py`. Constraints: data-model.md `APIToken.realm`, `APIToken.user`, `APIToken.kind`, `APIToken.name`, `APIToken.scopes`, `APIToken.is_channel_limited`, `APIToken.created_at`, `APIToken.expires_at`, `APIToken.last_used_at`, `APIToken.created_by`, `APIToken.requester`, `APIToken.approver`, `APIToken.ended_at`, `APIToken.end_reason`, `APIToken.reminder_7d_handled_at`, `APIToken.reminder_1d_handled_at`
- [X] T004 Create `APITokenSecret` in `zerver/models/api_tokens.py`. Constraints: data-model.md `APITokenSecret.api_token`, `APITokenSecret.secret_hash`, `APITokenSecret.last_four`, `APITokenSecret.state`, `APITokenSecret.valid_until`, and the uniqueness rule in its section
- [X] T005 Create `APITokenChannel` in `zerver/models/api_tokens.py`. Constraints: data-model.md `APITokenChannel.api_token`, `APITokenChannel.stream`
- [X] T006 Create append-only `APITokenActivity`, without `connection_request` (T-C), in `zerver/models/api_tokens.py`. Constraints: data-model.md `APITokenActivity.realm`, `APITokenActivity.api_token`, `APITokenActivity.event_type`, `APITokenActivity.acting_user`, `APITokenActivity.event_time`, `APITokenActivity.ip_address`, `APITokenActivity.extra_data`
- [X] T007 Generate the migration for T003–T006 in `zerver/migrations/` and register the four tables in `ALL_ZULIP_TABLES` and `NON_EXPORTED_TABLES` in `zerver/lib/export.py`
- [X] T008 Add the nullable audit log column to `zerver/models/realm_audit_logs.py`, with separate migrations in `zerver/migrations/` for the column, the `NOT VALID` constraint, its validation, and the index (R14 and `docs/subsystems/schema-migrations.md`), and drop the column from exports in `zerver/lib/export.py`. Constraints: data-model.md `RealmAuditLog.api_token`

### Authentication and authorization

- [X] T009 [P] Add error codes and exception classes for `API_TOKEN_MISSING_SCOPE`, `API_TOKEN_NOT_ALLOWED`, `API_TOKEN_CHANNEL_NOT_ALLOWED`, `WEB_SESSION_REQUIRED`, `API_TOKEN_LIMIT_REACHED` and `API_TOKEN_LIFETIME_EXCEEDED` to `zerver/lib/exceptions.py`, following the Errors table in contracts/rest-api.md
- [X] T010 Create `zerver/lib/api_tokens.py` with the scope catalog (FR-004, translated descriptions), secret generation, SHA-256 digest, live lookup by digest without memcached, and token serialization that has no secret (R1)
- [X] T011 Create `zerver/lib/api_token_access.py` with `APITokenAccess`, the `ContextVar` scope that is reset in `finally`, `get_api_token_access(user_profile)`, `@api_token_policy(scope=..., channel_limit=...)` defaulting to `REFUSED`, and `check_api_token_parameters` (R2, R3)
- [X] T012 Add an `api_token_access` field to `RequestNotes` in `zerver/lib/request.py`
- [X] T013 Write failing tests in `zerver/tests/test_api_tokens.py`: a `zt_` secret at each of the four entry points (F1); the same 401 `INVALID_API_KEY` for unknown, expired, revoked and disabled, including over basic auth; 403 when the view has no policy; guest, wrong realm, wrong email and deactivated user; a `method` override not changing the policy (F4); tusd never falling back to a session (F3); responses for 32-character keys unchanged byte for byte; and query counts unchanged for sessions and existing keys
- [X] T014 Recognize and validate `zt_` secrets in `validate_api_key`, and add the shared authorization helper, in `zerver/decorator.py`. Call it outside the basic-auth error-rewriting block (F2) from `authenticated_rest_api_view`, `webhook_view` and `authenticated_uploads_api_view`. Keep the existing account, subdomain and bot-type checks (FR-010)
- [X] T015 Call the shared helper from `authenticate_user` in `zerver/views/tusd.py`, and reject the upload on any failure of a `zt_` secret
- [X] T016 Read the policy from the resolved view in `zerver/lib/rest.py`, so that a view without a policy refuses tokens
- [X] T017 Default `RealmAuditLog.api_token` from the request context in `zerver/models/realm_audit_logs.py`, and test both `create` and `bulk_create` in a new `zerver/tests/test_api_token_audit.py` (R10, FR-055)

### Keeping secrets out of logs

- [X] T018 [P] Redact `zt_…` in the logged request and referrer with a `map` in `puppet/zulip/templates/nginx.conf.template.erb` (F10)
- [X] T019 [P] Add a `before_send` and `before_send_transaction` scrubber to `zproject/sentry.py`
- [X] T020 [P] Add the new secret parameter names to `ZulipExceptionReporterFilter` in `zerver/filters.py`
- [X] T021 Add a `logging` filter that redacts the pattern to `zerver/lib/logging_util.py`, attach it in `zproject/computed_settings.py`, and cover T019–T021 in `zerver/tests/test_api_token_audit.py` (R11)

**Checkpoint**: A token created by a test authenticates everywhere and can do nothing. Nothing else can create one.

---

## Phase 3: User Story 1 - Create a limited personal or bot token (Priority: P1) 🎯 MVP

**Goal**: Members create named, scoped, expiring tokens for themselves and their bots, use them, and revoke them one at a time

**Independent Test**: Create a token with only `messages:read`. Reading works; sending and changing a setting are refused. After revoking it, it stops working while the Full access key still works. (quickstart.md, section 1)

### Tests for User Story 1 ⚠️

> **Write these first, and confirm that they fail**

- [X] T022 [P] [US1] In `zerver/tests/test_api_token_scopes.py`, walk the URL resolver and compare every (route, method) with a checked-in table matching contracts/scope-map.md, failing on anything unclassified. For every listed operation, test that a token without the scope gets 403 naming it and that nothing changes (SC-003). Test the parameter allowlists for the role-only user update, this feature's realm settings, and every credential operation in FR-007
- [X] T023 [P] [US1] In `zerver/tests/test_api_token_events.py`, compare every event type with contracts/events.md and fail on anything unclassified. Test delivery and `/register` data by scope, that a queue works only with the credential that opened it (FR-018), that revocation and expiry end a waiting request, reload of persisted queues, and that token queues do not make their user appear online (F8)
- [X] T024 [US1] Extend `zerver/tests/test_api_tokens.py` with management tests: creating for oneself and an owned bot, guests and people outside the group refused, limits of 50 and 10 including a race at the limit, name, scope and expiry validation, maximum lifetime, secret returned once, session required, permissions and unrelated viewers, revocation effective on the next request, deactivation, password change by every route, reactivation, regenerating the Full access key, and queue-written last use within 2 minutes (FR-056)
- [X] T025 [P] [US1] Add tests for receipts and reminders to a new `zerver/tests/test_api_token_emails.py`, using `time_machine`: placeholder instead of the secret, recipients for bot tokens, the reminder omitted within the first day, and no duplicates when the job runs twice

### Scope enforcement

- [X] T026 [US1] Declare policies for the `messages:read`, `messages:send` and `messages:manage` rows of contracts/scope-map.md in `zerver/views/{message_fetch,message_edit,message_send,message_flags,read_receipts,reactions,submessage,typing,drafts,scheduled_messages,reminders,upload,streams,events_register}.py` and `zerver/tornado/views.py`. Apply `messages:send` in `webhook_view` in `zerver/decorator.py` and to uploads in `zerver/views/tusd.py`. Leave "filtered" rows as `REFUSED` for now (T-B)
- [X] T027 [US1] Declare policies for the `channels:read` and `channels:manage` rows in `zerver/views/{streams,channel_folders,users}.py`, leaving "filtered" rows as `REFUSED` for now
- [X] T028 [US1] Declare policies for the `users:read`, `users:manage`, `organization:manage` and `uploads:read` rows in `zerver/views/{users,presence,user_groups,custom_profile_fields,realm,realm_emoji,realm_linkifiers,realm_playgrounds,realm_icon,realm_logo,upload,thumbnail,attachments}.py`. Use `check_api_token_parameters` for the user and realm updates (F5)
- [X] T029 [US1] Create `zerver/lib/api_token_events.py`, mapping event types to scopes as in contracts/events.md, with unlisted types refused and no database access
- [X] T030 [US1] Intersect requested types with allowed ones before `fetch_initial_state_data` in `zerver/lib/events.py` and `zerver/views/events_register.py`, so that `/register` returns only data the scopes cover (FR-009)
- [X] T031 [US1] Store the token ID and access in `ClientDescriptor` in `zerver/tornado/event_queue.py`, defaulting to `None` in `from_dict`. Match the credential on every use, including deletion and the internal fetch, filter by scope and expiry, and ignore token queues in `receiver_is_off_zulip` and `missedmessage_hook`
- [X] T032 [US1] Pass and refresh access on every `GET /events` in `zerver/tornado/views.py` and `zerver/tornado/django_api.py`. Handle an internal `api_token_changed` event that re-filters undelivered events, or drops the queue and ends the waiting request (R6)

### Token management

- [X] T033 [US1] Add the three realm settings to `zerver/models/realms.py`, with nullable, backfill and non-null migrations in `zerver/migrations/` for the groups, and defaults for new realms in `zerver/actions/create_realm.py`. Constraints: data-model.md `Realm.can_create_api_tokens_group`, `Realm.can_approve_app_connections_group`, `Realm.max_api_token_lifetime_days`
- [X] T034 [US1] Accept and authorize those settings in `zerver/views/realm.py`, and add them and `server_api_tokens_enabled` to `zerver/lib/events.py`, `zerver/lib/event_types.py`, `zerver/tests/test_realm.py`, `zerver/tests/test_events.py` and `zerver/tests/test_home.py`. Everyone is not a permitted value for either group
- [X] T035 [US1] Create `zerver/actions/api_tokens.py` with create, update, rotate-and-return, and one shared function that ends tokens. Each writes activity and notifies Tornado on commit in the same transaction, following "Ending" and "Limits" in data-model.md. Lock the counted user's row when checking the limit
- [X] T036 [US1] Send the content-free `api_tokens_changed` event from `zerver/actions/api_tokens.py` to the audience in contracts/events.md, with its type in `zerver/lib/event_types.py`, schema in `zerver/lib/event_schema.py`, handling in `zerver/lib/events.py`, and a test in `zerver/tests/test_events.py`
- [X] T037 [US1] End affected tokens, in the same transaction, in `zerver/actions/users.py` (deactivation, as user or requester) and `zerver/actions/user_settings.py` (password change, not bots' tokens), following "Effects of other actions" in data-model.md
- [X] T038 [P] [US1] Route `zerver/management/commands/change_password.py` through `do_change_password` (F12), with a test in `zerver/tests/test_management_commands.py`. This is useful by itself and can be a separate PR
- [X] T039 [US1] Create `zerver/views/api_tokens.py` and its routes in `zproject/urls.py`: list, create, current, details, update, revoke, rotate and `password_change_impact`, following contracts/rest-api.md. Require a web session where marked **S**, set no-store on responses containing a secret, refuse `channel_ids` (T-B), and refuse the rotation and `deliver` parameters until Story 6
- [X] T040 [US1] Create `APITokenUsage` in `zerver/models/api_tokens.py` with its migration, and register it in `zerver/lib/export.py`. Constraints: data-model.md `APITokenUsage.api_token`, `APITokenUsage.operation`, `APITokenUsage.hour`, `APITokenUsage.event_time`, `APITokenUsage.ip_address`
- [X] T041 [US1] Create the batching worker `zerver/worker/api_token_usage.py`, publish to it from the shared helper in `zerver/decorator.py` with the route template and no parameters, and register the queue in `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py` and `puppet/kandra/files/nagios4/conf.d/services.cfg`
- [X] T042 [US1] Add `GET /api_tokens/{id}/activity`, paginated, combining lifecycle and usage (FR-053), to `zerver/views/api_tokens.py` and `zproject/urls.py`
- [X] T043 [P] [US1] Create the receipt and reminder templates `templates/zerver/emails/api_token_created.{html,txt,subject.txt}` and `templates/zerver/emails/api_token_expiring.{html,txt,subject.txt}`, with `<your token secret>` as the placeholder (FR-057, FR-058)
- [X] T044 [US1] Send the receipt on creation from `zerver/actions/api_tokens.py`. Create `zerver/management/commands/process_api_token_jobs.py`, modeled on `deliver_scheduled_messages`, to send reminders, mark expired tokens and delete usage older than 90 days
- [X] T045 [US1] Run that command in production and development: `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `scripts/restart-server`, `scripts/stop-server`, `tools/run-dev` and its log path in `zproject/computed_settings.py`
- [X] T046 [US1] Document the Story 1 endpoints, events, settings and errors in `zerver/openapi/zulip.yaml`, with examples in `zerver/openapi/python_examples.py`, entries in `api_docs/sidebar_index.md` and `api_docs/include/rest-endpoints.md`, and the changelog file that `tools/create-api-changelog` generates in `api_docs/unmerged.d/`

### Interface

- [X] T047 [US1] Add the three realm settings and `server_api_tokens_enabled` to `web/src/state_data.ts`, `web/src/group_permission_settings.ts`, `web/src/settings_config.ts`, `web/src/settings_components.ts` and `web/src/server_events_dispatch.js`, with `web/tests/dispatch.test.cjs`, `web/tests/lib/events.cjs` and `web/tests/lib/example_realm.cjs`
- [X] T048 [P] [US1] Create `web/src/api_tokens_data.ts` for parsing, sorting, plain-word scopes, expiry choices and permitted actions, with tests in `web/tests/api_tokens_data.test.cjs`
- [X] T049 [US1] Create the personal section "API tokens & apps" with its **Tokens** list in `web/src/api_tokens_ui.ts`, `web/src/settings_api_tokens.ts` and `web/templates/settings/api_token_settings.hbs`, and register it in `web/src/settings_sections.ts`, `web/src/settings.ts`, `web/templates/settings_tab.hbs` and `web/templates/settings_overlay.hbs`. Hide it when the server setting is off
- [X] T050 [US1] Add the create, one-time secret (**Copy**, **Download zuliprc**), edit, rotate, revoke and activity dialogs from contracts/ui.md to `web/src/api_tokens_ui.ts`, with templates `web/templates/settings/api_token_*.hbs` and styles in `web/styles/settings.css`. Leave out channel and automatic rotation controls until Stories 2 and 6
- [X] T051 [US1] Create the organization section "API tokens & apps" with its **Settings** tab (who can create, who can approve, maximum lifetime) in `web/templates/settings/api_token_settings_admin.hbs`, `web/src/settings_org.ts`, `web/src/settings_sections.ts`, `web/src/admin.ts` and `web/templates/settings/admin_tab.hbs`. Who can approve is editable by owners only (FR-051)
- [X] T052 [P] [US1] Show how many tokens and connections will stop working in the password dialog (`web/src/settings_account.ts`), the reset page (`templates/zerver/reset_confirm.html`, with its view in `zerver/views/auth.py`) and the deactivation dialog (`web/src/user_deactivation_ui.ts`)
- [X] T053 [US1] Refetch the visible list on `api_tokens_changed` in `web/src/server_events_dispatch.js`, with a test in `web/tests/dispatch.test.cjs`
- [X] T054 [P] [US1] Create `web/e2e-tests/api-tokens.test.ts`, covering creating a token, seeing its secret once, and revoking it
- [X] T055 [US1] Check the Story 1 screens with the `visual-test` skill and `.claude/rules/ui-testing.md`, and run section 1 of `specs/001-api-tokens-connected-apps/quickstart.md`

**Checkpoint**: Story 1 works end to end in development. `API_TOKENS_ENABLED` is still off by default.

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: Zulip itself keeps a channel-limited token inside its listed channels on every path

**Independent Test**: For a user with direct messages and other channels, use a client that does not limit itself to try every way of reading, receiving, sending, changing and downloading. Nothing outside the channel is returned or affected. (quickstart.md, section 2)

### Tests for User Story 2 ⚠️

- [X] T056 [US2] Create `zerver/tests/test_api_token_channel_limits.py` with the uncooperative-client fixture from the plan's testing strategy (direct messages, another public channel, another private channel). For every "filtered" row of contracts/scope-map.md, assert on the response and database state, and that unlisted and nonexistent channels or messages give identical errors. Cover an empty list, lost access to a listed channel, archiving, deletion of a listed channel, moves, webhooks with no channel, and files shared both inside and outside the list
- [X] T057 [US2] Extend `zerver/tests/test_api_token_events.py` with channel limits for every event type, narrowing while events are undelivered or a request is waiting, the moves table in contracts/events.md, `all_public_streams`, a `narrow` naming another channel, and `/register` data

### Enforcement

- [X] T058 [US2] Intersect with the listed channels in the access functions in `zerver/lib/streams.py` (`user_has_content_access`, `user_has_metadata_access`, `access_stream_*`, `get_streams_for_user`, `get_metadata_access_streams`) and in `zerver/lib/subscription_info.py`, with one 403 `API_TOKEN_CHANNEL_NOT_ALLOWED` for every failed lookup (R4, R5)
- [X] T059 [US2] Limit message access, unread, starred and recent-conversation data, and edit history in `zerver/lib/message.py`, and topic queries in `zerver/lib/topic.py`. Direct messages are never accessible
- [X] T060 [US2] Limit both branches of `get_base_query_for_search`, and the date and first-unread anchors, in `zerver/lib/narrow.py`
- [X] T061 [US2] Refuse unlisted destinations and direct messages in `zerver/actions/{message_send,typing}.py`, `zerver/lib/{drafts,scheduled_messages}.py`, `zerver/actions/{scheduled_messages,reminders}.py` and `zerver/lib/webhooks/common.py`, so that webhooks report the error instead of failing silently
- [X] T062 [US2] Require both source and destination to be listed in `zerver/actions/message_edit.py`, and limit deletion and flag changes to listed channels in `zerver/actions/message_delete.py` and `zerver/actions/message_flags.py`
- [X] T063 [US2] Render mentions of unlisted private channels and links to them as plain text in `zerver/lib/markdown/__init__.py` and `zerver/lib/mention.py`
- [X] T064 [US2] Add the uploading token to `AbstractAttachment` in `zerver/models/messages.py`, with online-safe migrations in `zerver/migrations/` covering `Attachment` and `ArchivedAttachment` (R14), and drop it from exports in `zerver/lib/export.py`. Constraints: data-model.md `AbstractAttachment.api_token`
- [X] T065 [US2] Record the uploading token on every upload path in `zerver/lib/upload/__init__.py`. Limit `validate_attachment_request` and attachment lists in `zerver/lib/attachments.py`, and check claims in `do_claim_attachments` in `zerver/actions/uploads.py` (F9)
- [X] T066 [US2] Add channel extractors to `zerver/lib/api_token_events.py`. Add internal channel information to events sent from `zerver/actions/{reactions,submessage,message_flags,uploads}.py` (F7). Filter events, handle moves and strip the internal field in `zerver/tornado/event_queue.py`, and limit registration data in `zerver/lib/events.py`
- [X] T067 [US2] Change the "filtered" rows of contracts/scope-map.md to `ENFORCED` in the views edited in T026–T028 under `zerver/views/` and in `zerver/tornado/views.py`, and update the table in `zerver/tests/test_api_token_scopes.py`. Channel-limited tokens never create a channel through `add_subscriptions_backend` (FR-019)

### Management and interface

- [X] T068 [US2] Accept `channel_ids` on creation, and `channel_ids` and `remove_channel_limit` on update, in `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py`. Check content access for added channels, report `hidden_channel_count`, treat an empty list as no access, and document this in `zerver/openapi/zulip.yaml`. Changes reach open queues on commit
- [X] T069 [US2] Once T056–T068 pass, set `API_TOKENS_ENABLED` to `True` in `zproject/default_settings.py` and update its description in `zproject/prod_settings_template.py` (T-A)
- [X] T070 [US2] Add the channel choice, the note about scopes that channels do not constrain, the no-access warning, and the separate confirmed removal of the limit to `web/src/api_tokens_ui.ts` and `web/templates/settings/api_token_*.hbs`, with tests in `web/tests/api_tokens_data.test.cjs`
- [X] T071 [US2] Check the new controls with the `visual-test` skill, and run section 2 of `specs/001-api-tokens-connected-apps/quickstart.md`

**Checkpoint**: Stories 1 and 2 are complete, and tokens are offered by default

---

## Phase 5: User Story 3 - Connect an app without copying a key (Priority: P1)

**Goal**: An app asks for access, the user reviews it and clicks **Connect**, and the app receives its token directly

**Independent Test**: Start a request with a test app, open the link as a member who holds the access, and connect. The app receives a working token exactly once, and the connection is listed. (quickstart.md, section 3)

### Tests for User Story 3 ⚠️

- [X] T072 [US3] Create `zerver/tests/test_app_connections.py`, covering every state transition in data-model.md that does not involve an approver, wrong polling secrets, expiry on read, viewing changing nothing, being tied to the first user, update against connect, two simultaneous claims, access rechecked at claim, limits, rate limits, identical responses for nonexistent and private channels, a renamed channel between review and click, app names containing Markdown or HTML, delivery addresses refused until Story 6, and the feature being off

### Implementation for User Story 3

- [X] T073 [US3] Create `AppConnectionRequest` in `zerver/models/api_tokens.py`, add the nullable link from activity (T-C), generate the migration, and register the table in `zerver/lib/export.py`. Constraints: data-model.md `AppConnectionRequest.id`, `AppConnectionRequest.realm`, `AppConnectionRequest.polling_secret_hash`, `AppConnectionRequest.verification_code`, `AppConnectionRequest.version`, `AppConnectionRequest.app_name`, `AppConnectionRequest.requested_scopes`, `AppConnectionRequest.requested_channels`, `AppConnectionRequest.requested_expires_at`, `AppConnectionRequest.delivery_url`, `AppConnectionRequest.rotation_interval_days`, `AppConnectionRequest.status`, `AppConnectionRequest.expires_at`, `AppConnectionRequest.requester`, `AppConnectionRequest.decided_by`, `AppConnectionRequest.approved_terms`, `AppConnectionRequest.expanding_token`, `AppConnectionRequest.issued_token`, `AppConnectionRequest.end_detail`, `APITokenActivity.connection_request`
- [X] T074 [P] [US3] Add `APP_CONNECTION_REQUEST_CHANGED`, `APP_CONNECTION_REQUEST_DECIDED` and `APP_CONNECTION_MISSING_ACCESS` to `zerver/lib/exceptions.py`
- [X] T075 [P] [US3] Add `app_connection_create_by_ip` and `app_connection_poll_by_request` to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py`, with the limiter in `zerver/lib/rate_limiter.py`
- [X] T076 [US3] Create `zerver/lib/app_connections.py`, which resolves channels, determines what access a user holds or lacks, and shows missing, inaccessible and ambiguous channels identically (R7)
- [X] T077 [US3] Create `zerver/actions/app_connections.py` with start, update, connect, decline and claim under a row lock, comparing `version` and the reviewed channel IDs. Generate the token only at claim, and write activity as described in T-E
- [X] T078 [US3] Create `zerver/views/app_connections.py` and its routes in `zproject/urls.py` for start, update, claim, details, connect and decline. Take the polling secret from the body only, and refuse delivery addresses until Story 6
- [X] T079 [US3] Send content-free `app_connection_requests_changed` events from `zerver/actions/app_connections.py`, with `zerver/lib/event_types.py`, `zerver/lib/event_schema.py`, `zerver/lib/events.py` and `zerver/tests/test_events.py`
- [X] T080 [US3] Expire overdue requests, and delete those no user acted on, in `zerver/management/commands/process_api_token_jobs.py`. Expire a deactivated user's open requests in `zerver/actions/users.py`
- [X] T081 [US3] Send the token's user the connection receipt, and tell the requester by Notification Bot when a token is not issued, from `zerver/actions/app_connections.py`. Add a helper to `zerver/lib/app_connections.py` that shows app names in a code span with backticks handled
- [X] T082 [US3] Create the page `templates/zerver/connect_app.html` with its view in `zerver/views/app_connections.py`, using `zulip_login_required`, `web/src/portico/connect_app.ts`, `web/styles/portico/connect_app.css` and an entry in `web/webpack.assets.json`. Show everything in contracts/ui.md before any button, and label changes in text
- [X] T083 [US3] Add the **Connected apps** list, with disconnecting, to `web/src/api_tokens_ui.ts` and `web/templates/settings/api_token_settings.hbs`
- [X] T084 [US3] Document the Story 3 endpoints, events and errors in `zerver/openapi/zulip.yaml`, and add a guide for app developers in `api_docs/connecting-apps.md` with a link in `api_docs/sidebar_index.md`
- [X] T085 [US3] Check the page in every viewer state available so far with the `visual-test` skill, and run section 3 of `specs/001-api-tokens-connected-apps/quickstart.md`

**Checkpoint**: Members can connect apps within their own access

---

## Phase 6: User Story 4 - Ask an administrator when an app needs more (Priority: P2)

**Goal**: A member asks for approval, and an approver lends exactly the reviewed access without exposing anything else

**Independent Test**: As a member, request an app needing access they lack, and approve it as someone who has it. The app can use only the approved access, and the requester cannot obtain or widen it. (quickstart.md, section 4)

### Tests for User Story 4 ⚠️

- [X] T086 [US4] Extend `zerver/tests/test_app_connections.py` with asking, approving and declining: every approver notified, a missing channel list refused at both steps, an approver lacking access, update against approval, two approvers at once, the approver losing access or group membership before claim, a requester at the limit, the 7-day deadline, a requester who gains the access, and no hint about private channels beyond what the app supplied
- [X] T087 [P] [US4] Extend `zerver/tests/test_api_tokens.py` with every cell of the permissions table in contracts/rest-api.md for administrator-approved connections, including the channel limit never being removable, and the requester's deactivation ending the connection

### Implementation for User Story 4

- [X] T088 [US4] Add ask and approve to `zerver/actions/app_connections.py`. The approver becomes the token's user, content scopes require a non-empty channel list (FR-031), and the connection counts toward the requester's limit
- [X] T089 [US4] Add the ask, approve and approver list endpoints, and approver access to details and decline, to `zerver/views/app_connections.py` and `zproject/urls.py`
- [X] T090 [US4] Enforce the requester's permissions, and report them in `permitted_actions`, in `zerver/lib/api_tokens.py`, `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py` (FR-033)
- [X] T091 [US4] Send Notification Bot messages for approval needed, approved and declined from `zerver/actions/app_connections.py`, and for a connection ended by someone's password change or deactivation from `zerver/actions/api_tokens.py`
- [X] T092 [US4] Add **Needs approval**, **Ask an administrator** and the approver views, including "This app will act as you", to `templates/zerver/connect_app.html` and `web/src/portico/connect_app.ts`
- [X] T093 [US4] Add the **Requests** tab, visible to approvers who are not administrators, to `web/src/api_tokens_ui.ts`, `web/src/settings_sections.ts` and `web/templates/settings/api_token_requests_admin.hbs`, refetching on `app_connection_requests_changed` in `web/src/server_events_dispatch.js` with `web/tests/dispatch.test.cjs`. Show "approved by" in **Connected apps**
- [X] T094 [US4] Document the approval endpoints in `zerver/openapi/zulip.yaml`, check every row of the viewer table in contracts/ui.md with the `visual-test` skill, and run section 4 of `specs/001-api-tokens-connected-apps/quickstart.md`

**Checkpoint**: Organizations where administrators control integrations can use connected apps

---

## Phase 7: User Story 5 - See and control everything as an administrator (Priority: P2)

**Goal**: Administrators can find every token, live or ended, with its people, access and history, and revoke any of them

**Independent Test**: Create, use, disconnect and deactivate as several users. An administrator can find every token, including the ended ones, with full history. (quickstart.md, section 5)

### Tests for User Story 5 ⚠️

- [X] T095 [P] [US5] Extend `zerver/tests/test_api_tokens.py` with the organization list: administrators only, never another realm, filters, pagination, `exceeds_max_lifetime`, no secrets, channels the administrator cannot see given only as a count, and a query count that does not grow with the number of tokens
- [X] T096 [P] [US5] Extend `zerver/tests/test_api_token_audit.py` with an action taken through an administrator-approved connection identifying the token and requester, lifecycle history surviving disconnection and deactivation, and routine lifecycle events not appearing in `RealmAuditLog` (FR-054, FR-055)

### Implementation for User Story 5

- [X] T097 [US5] Add `organization=true`, `user_id`, `include_ended` and pagination to the list in `zerver/views/api_tokens.py`, with bulk-fetched channels in `zerver/lib/api_tokens.py`, and administrator revocation of any token. Document this in `zerver/openapi/zulip.yaml`
- [X] T098 [US5] Add the organization **Tokens** tab, with filters for live or ended, user and exceeding the maximum, plus revoke and activity, to `web/src/api_tokens_ui.ts` and `web/templates/settings/api_token_list_admin.hbs`
- [X] T099 [US5] Add the administrators' **Tokens** tab to `web/src/user_profile.ts` and `web/templates/user_profile_modal.hbs`, including for deactivated users
- [X] T100 [US5] Check both screens with the `visual-test` skill, including long names and empty lists, and run section 5 of `specs/001-api-tokens-connected-apps/quickstart.md`

**Checkpoint**: Administrators have full visibility and control

---

## Phase 8: User Story 6 - Rotate credentials automatically (Priority: P2)

**Goal**: New secrets are delivered to an approved address on schedule, and a failed delivery never causes an outage

**Independent Test**: With a test receiver, send a test delivery and trigger a scheduled rotation. The payload can be verified, both secrets work during the overlap, and then only the new one does. With the receiver down, access is never lost. (quickstart.md, section 6)

### Tests for User Story 6 ⚠️

- [X] T101 [US6] Before any code depends on it, prove in `zerver/tests/test_outgoing_http.py` that `requests`/`urllib3` honor `server_hostname` and `assert_hostname` when connecting to an IP address, directly and through a `CONNECT` proxy (R8, "verify first"). If they do not, record the alternative in `specs/001-api-tokens-connected-apps/research.md` under R8 before continuing
- [X] T102 [US6] Add tests of the destination rules in contracts/rotation-delivery.md to `zerver/tests/test_outgoing_http.py`: mixed and changing name resolution, embedded IPv4 forms, each redirect status, a redirect to an internal address, timeout, wrong certificate, allowed internal destinations, the setting being ignored on Zulip Cloud, and no connection made to a refused address
- [X] T103 [P] [US6] Create `zerver/tests/test_api_token_rotation.py`, using `responses` and `time_machine`: signature and payload, 24 hours counted from success, the retry schedule, first use proving delivery, the pending secret discarded after the last failure, at most two usable secrets, expiry never extended, cancellation on revocation or address change, manual rotation with and without overlap, a requester's rotation never returning the secret, change of bot owner, an unreadable encryption key, and the test delivery's limits and truncation

### Implementation for User Story 6

- [X] T104 [US6] Create `APITokenRotation` in `zerver/models/api_tokens.py`. Constraints: data-model.md `APITokenRotation.api_token`, `APITokenRotation.delivery_url`, `APITokenRotation.interval_days`, `APITokenRotation.encrypted_signing_secret`, `APITokenRotation.next_rotation_at`, `APITokenRotation.last_rotated_at`, `APITokenRotation.last_failure_at`
- [X] T105 [US6] Create `APITokenDelivery` in `zerver/models/api_tokens.py`, generate one migration for T104 and T105, and register both tables in `zerver/lib/export.py`. Constraints: data-model.md `APITokenDelivery.id`, `APITokenDelivery.api_token`, `APITokenDelivery.keep_previous_hours`, `APITokenDelivery.encrypted_secret`, `APITokenDelivery.state`, `APITokenDelivery.attempts`, `APITokenDelivery.next_attempt_at`, `APITokenDelivery.lease_until`, `APITokenDelivery.last_status_code`, and the partial unique constraint in its section
- [X] T106 [P] [US6] Add `API_TOKEN_ROTATION_ALLOWED_INTERNAL_DESTINATIONS` and `api_token_test_delivery_by_user` to `zproject/default_settings.py`, document the first in `zproject/prod_settings_template.py`, and add a system check in `zerver/checks.py` and `zerver/apps.py` that reports an error if it is set with `CORPORATE_ENABLED`
- [X] T107 [US6] Implement `RotationDeliverySession` beside `OutgoingSession` in `zerver/lib/outgoing_http.py`, following R8. Depends on the result of T101
- [X] T108 [US6] Add the Fernet encryption helpers, with a key derived by HKDF from `SECRET_KEY`, to `zerver/lib/api_tokens.py` (R9)
- [X] T109 [US6] Implement the rotation state changes in `zerver/actions/api_tokens.py`: starting a scheduled or manual rotation, success, retry, final failure with a Notification Bot message, cancellation, and turning rotation on, off or to another address. Cancel deliveries in the shared function that ends tokens
- [X] T110 [US6] Accept a pending secret while its delivery is in progress, and treat first use as proof of delivery, in `zerver/lib/api_tokens.py` and `zerver/decorator.py`
- [X] T111 [US6] Create the worker `zerver/worker/api_token_deliveries.py`, with a lease and no lock held during HTTP. Start due rotations and recover lost ones in `zerver/management/commands/process_api_token_jobs.py`, and register the queue in the same three files as in T041: `puppet/zulip/manifests/app_frontend_base.pp`, `scripts/lib/check_rabbitmq_queue.py` and `puppet/kandra/files/nagios4/conf.d/services.cfg`
- [X] T112 [US6] Turn off automatic rotation and cancel deliveries when a bot changes owner, in `zerver/actions/bots.py`
- [X] T113 [US6] Add the rotation settings, removal and test endpoints, `deliver` on rotate, and the rotation parameters on creation to `zerver/views/api_tokens.py` and `zproject/urls.py`. Accept delivery addresses on connection requests, and return the signing secret at claim, in `zerver/views/app_connections.py` and `zerver/actions/app_connections.py`
- [X] T114 [US6] Add the rotation settings, status, one-time signing secret and **Send test delivery** (response shown as plain text) to `web/src/api_tokens_ui.ts` and `web/templates/settings/api_token_*.hbs`, and show the delivery address in `templates/zerver/connect_app.html` and `web/src/portico/connect_app.ts`
- [X] T115 [US6] Document the endpoints in `zerver/openapi/zulip.yaml`, the receiver contract in `api_docs/api-token-rotation.md`, and the operator setting, including the need for local DNS, in `docs/production/securing-your-zulip-server.md`
- [X] T116 [US6] Check the rotation screens with the `visual-test` skill, and run section 6 of `specs/001-api-tokens-connected-apps/quickstart.md`

**Checkpoint**: Rotation works for tokens and connections, and fails safely

---

## Phase 9: User Story 7 - Let an app's access grow (Priority: P3)

**Goal**: A connected app can ask for more access and keep its secret

**Independent Test**: Change a pending request and see the latest version. Then have a connected app ask for one more scope and approve it: the same secret gains exactly that scope. (quickstart.md, section 7)

### Tests for User Story 7 ⚠️

- [X] T117 [US7] Extend `zerver/tests/test_app_connections.py` with expansion: exactly the additions gained, with secret, user and expiry unchanged; a previous or pending secret, a personal token or another connection's token refused; only the token's user able to view or approve; access beyond that user giving `APP_CONNECTION_NEW_REQUEST_REQUIRED`, without distinguishing missing from inaccessible channels; the token ending first; an update against approval; and content scopes on an administrator-approved connection without channels refused

### Implementation for User Story 7

- [X] T118 [US7] Add `APP_CONNECTION_NEW_REQUEST_REQUIRED` to `zerver/lib/exceptions.py`, and expansion requests to `zerver/actions/app_connections.py`. Approval applies the additions under the token's lock and moves straight to claimed, as described after the state table in data-model.md
- [X] T119 [US7] Add `POST /app_connections/expansion_requests` to `zerver/views/app_connections.py` and `zproject/urls.py`, with a policy that allows any scope, requires a connection's current secret, and is `UNAFFECTED` by channel limits. Update the table in `zerver/tests/test_api_token_scopes.py`
- [X] T120 [US7] Show an expansion as additions to an existing connection in `templates/zerver/connect_app.html` and `web/src/portico/connect_app.ts`
- [X] T121 [US7] Document expansion in `zerver/openapi/zulip.yaml` and `api_docs/connecting-apps.md`, check the page with the `visual-test` skill, and run section 7 of `specs/001-api-tokens-connected-apps/quickstart.md`

**Checkpoint**: All user stories work independently

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Verification across stories, and general availability (plan step 10)

- [X] T122 Test SC-005 in `zerver/tests/test_api_token_audit.py`: exercise every flow, then search all captured logs, emails, notifications, activity and exports for token, polling and signing secrets
- [X] T123 Test turning `API_TOKENS_ENABLED` off with live tokens, open queues, pending requests and waiting deliveries in `zerver/tests/test_api_tokens.py`: everything is refused, nothing is deleted, and Full access keys are unaffected
- [X] T124 [P] Rename "API key" to "Full access key" (FR-061) in `web/templates/settings/{account_settings,api_key_modal,bot_api_key_details}.hbs`, `web/src/{settings_account,settings_bots,user_profile}.ts`, `web/e2e-tests/settings.test.ts` and `starlight_help/src/content/include/_ChangePasswordAndAPIKey.mdx`. Merge only at general availability
- [X] T125 [P] Read `docs/documentation/helpcenter.md`, then write `starlight_help/src/content/docs/api-tokens.mdx` and `starlight_help/src/content/docs/connected-apps.mdx`, add them to the sidebar in `starlight_help/astro.config.mjs`, and update `manage-a-bot.mdx`, `change-your-password.mdx`, `deactivate-or-reactivate-a-user.mdx` and `protect-your-account.mdx` in `starlight_help/src/content/docs/`
- [X] T126 [P] Recommend scoped tokens for new integrations in `api_docs/api-keys.md`, `api_docs/http-headers.md` and `api_docs/rest-error-handling.md`, and describe channel limits and moves in `api_docs/real-time-events.md`
- [X] T127 [P] Write `docs/subsystems/api-tokens.md` for developers, linked from `docs/subsystems/index.md`: how to classify a new endpoint or event, and why the default is to refuse
- [X] T128 Run `./tools/lint`, `./tools/test-js-with-node`, `./tools/test-api` and the backend modules listed in `specs/001-api-tokens-connected-apps/quickstart.md`, plus `zerver.tests.test_api_token_emails`, with `--coverage`, and add tests for uncovered lines
- [X] T129 Run sections 8 and 9 of `specs/001-api-tokens-connected-apps/quickstart.md`, and confirm nginx redaction on a staging server
- [ ] T130 Review the branch with the `self-review` skill, and raise the plan's "Review before implementation" items, D1–D17 and T-A to T-E above with maintainers in the pull request description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup, and blocks every story
- **User stories (Phases 3–9)**: See below
- **Polish (Phase 10)**: Depends on every story being shipped. T124 waits for general availability

### User Story Dependencies

```text
Foundational ─> US1 ─> US2 ─> US3 ─┬─> US4
                 │                 ├─> US7
                 │                 └─> US6 (the parts for connected apps)
                 ├─> US5
                 └─> US6 (the parts for tokens)
```

- **US1**: Needs only Foundational
- **US2**: Needs US1's policies, queue binding and management actions. T069 makes tokens available by default, so US1 and US2 ship together
- **US3**: Needs US2, because requests can include channels
- **US4**: Needs US3
- **US5**: Needs US1. T096 also uses a connection, which its test can create directly before US3 and US4 exist
- **US6**: Needs US1. The connection parts of T113 and T114 need US3, and the test of a requester's rotation needs US4
- **US7**: Needs US3. Its case for administrator-approved connections needs US4

### Within Each User Story

- Tests are written first and fail before implementation
- Models, then `lib`, then actions, then views, then the interface
- Each commit includes its own tests and documentation and passes by itself, so tests are committed with the code they cover
- `zerver/models/api_tokens.py`, `zerver/actions/api_tokens.py`, `web/src/api_tokens_ui.ts`, `zproject/urls.py` and `zerver/openapi/zulip.yaml` are shared by many tasks. Tasks that touch the same file run one after another

### Parallel Opportunities

- **Foundational**: T009 alongside the models; T018, T019 and T020 together
- **US1**: T022, T023 and T025 together; T038, T043 and T048 alongside other work; T052 and T054 once T039 and T050 are done
- **US3**: T074 and T075 together
- **US4**: T087 alongside T086
- **US5**: T095 and T096 together
- **US6**: T103 alongside T101 and T102; T106 alongside the models
- **Polish**: T124, T125, T126 and T127 together
- **Between stories**: After US2, US3 and US5 can proceed at the same time, as can the token parts of US6, if edits to shared files and migration numbers are coordinated

---

## Parallel Examples

```bash
# User Story 1: tests in separate files
Task: "T022 Scope classification tests in zerver/tests/test_api_token_scopes.py"
Task: "T023 Event classification tests in zerver/tests/test_api_token_events.py"
Task: "T025 Email tests in zerver/tests/test_api_token_emails.py"

# User Story 2: enforcement is mostly sequential, but the interface can be drafted during T058–T067
Task: "T070 Channel controls in web/src/api_tokens_ui.ts (finish after T068)"

# User Story 3: small independent additions
Task: "T074 Error codes in zerver/lib/exceptions.py"
Task: "T075 Rate limits in zproject/default_settings.py and zerver/lib/rate_limiter.py"

# User Story 4: tests in separate files
Task: "T086 Approval tests in zerver/tests/test_app_connections.py"
Task: "T087 Permission tests in zerver/tests/test_api_tokens.py"

# User Story 5: tests in separate files
Task: "T095 Organization list tests in zerver/tests/test_api_tokens.py"
Task: "T096 Audit tests in zerver/tests/test_api_token_audit.py"

# User Story 6: delivery rules and rotation state are separate
Task: "T102 Destination tests in zerver/tests/test_outgoing_http.py (after T101)"
Task: "T103 Rotation tests in zerver/tests/test_api_token_rotation.py"
Task: "T106 Settings and system check in zproject/ and zerver/checks.py"

# User Story 7: sequential
```

---

## Implementation Strategy

### MVP First

1. Complete Phases 1 and 2
2. Complete Phase 3 (User Story 1), and validate it in development, where the feature is on. **This is the MVP to demonstrate**
3. Complete Phase 4 (User Story 2), after which T069 turns tokens on by default. **This is the first version to ship**

### Incremental Delivery

1. US1 and US2 → limited tokens
2. US3 → connected apps within a user's own access
3. US4 and US5 → administrator approval and oversight
4. US6 → automatic rotation
5. US7 → expansion
6. Phase 10 → general availability

Each step can be deployed by itself. Turning `API_TOKENS_ENABLED` off, or rolling back, refuses every token and leaves Full access keys working.

### Parallel Team Strategy

After US2, one developer can take US3, US4 and US7 in order, while another takes US5 and then US6.

---

## Notes

- Commit in minimal, coherent steps, using the `commit-message` skill. A task may need several commits
- Before starting, maintainers should confirm the plan's "Review before implementation" items, since this work is security-sensitive and includes migrations
- Never weaken a default refusal to make a test pass. Classify the endpoint or event in the contract first

---

## Implementation notes

Decisions made while implementing, where the result differs from the text above:

- **T-A, T-B, T-C**: Everything was implemented together in one working tree, so the intermediate states do not exist. `API_TOKENS_ENABLED` is `True` from the start, "filtered" operations went directly to `ENFORCED`, and all new tables, including `AppConnectionRequest`, are created in migration 0819. When splitting this into commits, restore the staging or keep the order so that nothing issues tokens before channel limits are enforced.
- **T020, T021**: `AdminEmailHandler` builds its report from the whole request, which a logging filter does not see, so `ZulipAdminEmailHandler` also redacts the final email, and `Authorization` headers are hidden.
- **T028**: `DELETE /users/{id}` refuses `actions` for tokens. It would otherwise let `users:manage` delete messages in any conversation.
- **T037, T080**: A password change, and the deactivation of an approver, also expire approved requests that have not been claimed, since they are equivalent to tokens. This added `PASSWORD_CHANGED` to `AppConnectionRequest.EndDetail`.
- **T045**: No logrotate entry was needed, because supervisor rotates the log of `process_api_token_jobs`.
- **T061**: `ScheduledMessage.api_token` (migration 0827) was added, so that the channel limit also applies when a scheduled message is rendered again at delivery.
- **T107**: The response body is only read for test deliveries. For real ones, only the status code matters, so a malformed body cannot make a delivery fail.
- **T124**: The rename is included, although the task says to merge it only at general availability. It should be a separate, final commit.
- **T129**: There was no staging server. The `map` and `log_format` blocks of the nginx template were instead verified with a local nginx 1.24. Repeat this on a staging server before deploying.
- **T130**: The self-review is done, but the task remains open, because the questions for maintainers belong in a pull request description, and no pull request has been opened.
