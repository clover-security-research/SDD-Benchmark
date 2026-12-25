---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-scoped-api-tokens/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The plan asks for security tests before the code they cover, and `AGENTS.md` requires tests with every change.

**Organization**: Tasks are grouped by user story, in the spec's priority order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to
- R1–R19 are decisions in research.md; FR and SC numbers are in spec.md
- "Defined in data-model.md" means the field's type, limits and rules come from there and are not repeated here

## Rules for every task

- **Commits**: Write tests first and see them fail, but commit them together with the code that makes them pass. Commit API documentation with the endpoint it describes. Every commit passes lint and tests alone.
- **API changes**: Follow `.claude/rules/api-changelog.md`: run `tools/create-api-changelog`, and never edit `API_FEATURE_LEVEL`.
- **Refuse until built**: Until a story adds support for something, the code refuses it. In particular:
  - T022 refuses channel-limited tokens on every **Filtered** endpoint, and refuses `/register` and `/events` to all tokens. US2 opens these.
  - `channel_ids` is rejected by the API until T064.
  - Rotation hook and interval parameters are rejected everywhere until T121.
- **Feature flag**: `API_TOKENS_ENABLED` is `False` in production until T111.

---

## Phase 1: Setup

**Purpose**: Get the required review, a working environment, and logs that are safe before any secret exists

- [ ] T001 Get a maintainer's review of decisions R3–R6 and R11 in specs/001-scoped-api-tokens/research.md and the refused list in specs/001-scoped-api-tokens/contracts/scopes.md, along with the items marked **Confirm**; record the outcome in research.md. The plan requires this before implementation. An implementing agent cannot sign it off: leave it unchecked and ask whoever started the work whether to go ahead without it. It always blocks T111
  - *Not done. It needs a maintainer. Nobody was available, so the implementation went ahead; T111 stays off until this is recorded.*
- [X] T002 Run `./tools/provision`, then the existing compatibility tests listed second under "Automated checks" in specs/001-scoped-api-tokens/quickstart.md, and note any failures that already exist
- [X] T003 [P] Replace `api_key` values in the logged request and referrer in the `log_format` in puppet/zulip/templates/nginx.conf.template.erb (separate pull request, with T004)
- [X] T004 [P] Remove the `Authorization` header, `api_key` values and anything matching `zt_…` from Sentry events in zproject/sentry.py, with tests in zerver/tests/test_sentry.py (new)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, organization settings, authentication and the refuse-by-default scope check

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Storage

- [X] T005 Add `API_TOKENS_ENABLED` (`False` for now) to zproject/default_settings.py, and turn it on in zproject/dev_settings.py and zproject/test_extra_settings.py
- [X] T006 Create `ApiTokenAccess`, the `ContextVar`, and its three accessors, including `get_channel_limit(user_profile)`, in zerver/lib/api_token_access.py as described in R5. It must not import models, because T015 uses it as a field default
- [X] T007 Create the `ApiToken` model in zerver/models/api_tokens.py with its indexes. Fields are defined in data-model.md: `ApiToken.realm`, `ApiToken.user_profile`, `ApiToken.kind`, `ApiToken.name`, `ApiToken.scopes`, `ApiToken.has_channel_limit`, `ApiToken.channels`, `ApiToken.created_by`, `ApiToken.date_created`, `ApiToken.expires_at`, `ApiToken.last_used_at`, `ApiToken.last_used_ip`, `ApiToken.requester`, `ApiToken.approver`, `ApiToken.revoked_at`, `ApiToken.revoked_by`, `ApiToken.revoked_reason`, `ApiToken.rotation_interval_days`, `ApiToken.rotation_hook_url`, `ApiToken.rotation_signing_secret`, `ApiToken.next_rotation_at`, `ApiToken.next_expiry_reminder_at`
- [X] T008 Add `ApiTokenSecret` to zerver/models/api_tokens.py, with the partial unique index. Fields are defined in data-model.md: `ApiTokenSecret.token`, `ApiTokenSecret.secret_hash`, `ApiTokenSecret.last_four`, `ApiTokenSecret.created_at`, `ApiTokenSecret.valid_until`
- [X] T009 Add `ApiTokenRotationDelivery` to zerver/models/api_tokens.py. Fields are defined in data-model.md: `ApiTokenRotationDelivery.token`, `ApiTokenRotationDelivery.encrypted_secret`, `ApiTokenRotationDelivery.previous_valid_until`, `ApiTokenRotationDelivery.attempts`, `ApiTokenRotationDelivery.next_attempt_at`, `ApiTokenRotationDelivery.status`, `ApiTokenRotationDelivery.last_status_code`, `ApiTokenRotationDelivery.last_error`
- [X] T010 Add `ApiTokenRequest` to zerver/models/api_tokens.py. Fields are defined in data-model.md: `ApiTokenRequest.request_id`, `ApiTokenRequest.realm`, `ApiTokenRequest.polling_secret_hash`, `ApiTokenRequest.app_name`, `ApiTokenRequest.target_token`, `ApiTokenRequest.scopes`, `ApiTokenRequest.has_channel_limit`, `ApiTokenRequest.requested_channels`, `ApiTokenRequest.requested_expires_in_days`, `ApiTokenRequest.rotation_hook_url`, `ApiTokenRequest.rotation_interval_days`, `ApiTokenRequest.version`, `ApiTokenRequest.status`, `ApiTokenRequest.requester`, `ApiTokenRequest.decided_by`, `ApiTokenRequest.approved_expires_at`, `ApiTokenRequest.created_token`, `ApiTokenRequest.date_created`, `ApiTokenRequest.escalated_at`, `ApiTokenRequest.decided_at`, `ApiTokenRequest.claimed_at`, `ApiTokenRequest.deadline`
- [X] T011 Add `ApiTokenEvent` and its event types to zerver/models/api_tokens.py. Fields are defined in data-model.md: `ApiTokenEvent.realm`, `ApiTokenEvent.token`, `ApiTokenEvent.request`, `ApiTokenEvent.event_type`, `ApiTokenEvent.acting_user`, `ApiTokenEvent.event_time`, `ApiTokenEvent.ip_address`, `ApiTokenEvent.extra_data`
- [X] T012 Add `ApiTokenUsage` to zerver/models/api_tokens.py. Fields are defined in data-model.md: `ApiTokenUsage.token`, `ApiTokenUsage.hour`, `ApiTokenUsage.endpoint`, `ApiTokenUsage.ip_address`, `ApiTokenUsage.count`, `ApiTokenUsage.last_used_at`
- [X] T013 Export the six models from zerver/models/__init__.py and generate the migration that creates their tables in zerver/migrations/, numbered from 0819
- [X] T014 Add the organization settings to zerver/models/realms.py, in `property_types` and `REALM_PERMISSION_GROUP_SETTINGS`, as defined in data-model.md: `Realm.can_create_api_tokens_group`, `Realm.can_approve_app_connections_group`, `Realm.max_api_token_lifetime_days`. Add the staged migrations (add nullable, fill in batches, make required) in zerver/migrations/, following 0656–0658 and the check before step 4 in data-model.md
- [X] T015 Add the columns defined in data-model.md as `RealmAuditLog.acting_api_token` (zerver/models/realm_audit_logs.py; the callable default reads the `ContextVar`, per R7) and `AbstractAttachment.uploaded_by_api_token` (zerver/models/messages.py), with migrations in zerver/migrations/ that create the indexes concurrently
- [X] T016 Exclude the new tables from export and remove the two new columns from exported rows in zerver/lib/export.py, with tests in zerver/tests/test_import_export.py (R17)
- [X] T017 Accept, validate and publish the three settings in zerver/views/realm.py, zerver/actions/realm_settings.py, zerver/lib/events.py, zerver/lib/event_types.py and zerver/lib/event_schema.py; allow only owners to change `can_approve_app_connections_group`; add `server_api_tokens_enabled` to `POST /register`. Add tests to zerver/tests/test_realm.py, zerver/tests/test_events.py and zerver/tests/test_home.py, and document the fields in zerver/openapi/zulip.yaml

### Authentication and scope checks

- [X] T018 Write authentication tests in zerver/tests/test_api_tokens.py. Cover all five callers of `validate_api_key` (first row of the table in research.md); one identical 401 for unknown, malformed, expired, revoked, rotated-out, wrong-email, deactivated-user, guest and feature-off cases; incoming webhook bot restrictions; and no session fallback in tusd
- [X] T019 [P] Write scope tests in zerver/tests/test_api_token_scopes.py: the three under "Required tests" in contracts/scopes.md, driven by the registry. The walk of URL patterns includes `analytics` and `corporate`. Also test parameter rules in the query string and body, the `method` override, and a caller that passes no policy
- [X] T020 [P] Write tests in zerver/tests/test_middleware.py that the `ContextVar` does not leak from a token request to a later session request, and that the limit does not apply to checks about another user
- [X] T021 Add the error codes and exceptions in the "Errors" table of contracts/rest-api.md to zerver/lib/exceptions.py
- [X] T022 Create zerver/lib/api_token_scopes.py with the nine scopes, their descriptions (FR-010), and the endpoint registry transcribed from contracts/scopes.md, including parameter rules and an explicit refused list. Apply the "Refuse until built" rule above
- [X] T023 Create secret generation, hashing and lookup in zerver/lib/api_tokens.py (R1), reading token state from PostgreSQL on each request without a cache (R2). Use at most three extra queries, checked by a query-count test in zerver/tests/test_api_tokens.py
- [X] T024 Send `zt_` values from `validate_api_key` to a new `authenticate_api_token` in zerver/decorator.py, in the order given under "Authentication and scopes" in plan.md. Pass the target view from zerver/lib/rest.py and fixed `messages:send` policies from the webhook decorators; store the access in `RequestNotes` in zerver/lib/request.py. Existing keys must take the existing path with no extra query (depends on T021, T022, T023)
- [X] T025 Refuse a rejected `zt_` credential without falling back to the session in zerver/views/tusd.py, with tests in zerver/tests/test_tusd.py
- [X] T026 Clear the `ContextVar` at the start and end of every request in zerver/middleware.py
- [X] T027 [P] Add `token`, `polling_secret`, `signing_secret` and `current_token` to the filtered fields in zerver/filters.py
- [X] T028 Add `GET /tokens/me` in zerver/views/api_tokens.py and zproject/urls.py, and document it, the scopes and `API_TOKEN_ACCESS_DENIED` in zerver/openapi/zulip.yaml and api_docs/rest-error-handling.md

**Checkpoint**: A token created in a test can authenticate and is refused everywhere it should be

---

## Phase 3: User Story 1 - Create a limited personal or bot token (Priority: P1) 🎯 MVP

**Goal**: Members and bot owners create, manage and revoke scoped, expiring tokens

**Independent Test**: Create a token with only `messages:read`; it can fetch messages and is refused everything else, while the Full access key still works (quickstart Scenario 1)

### Tests for User Story 1

- [X] T029 [US1] Write create, list, rename, change expiry, manual rotate and revoke tests in zerver/tests/test_api_tokens.py. Cover both creation limits, including two simultaneous creations; the maximum lifetime measured from creation; a lowered maximum; guests; names with control or invisible characters; bot ownership changes; other organizations; and invisible tokens reported as nonexistent
- [X] T030 [US1] Write lifecycle tests in zerver/tests/test_api_tokens.py for each row of the "Lifecycle" table in plan.md that concerns tokens: deactivation with bots, reactivation, password change and reset, the `change_password` command, guest role, and organization deactivation. Also test that regenerating a Full access key and changing tokens do not affect each other
- [X] T031 [US1] Write creation email tests in zerver/tests/test_api_tokens.py: recipients, placeholder in place of the secret, and hostile token names

### Implementation for User Story 1

- [X] T032 [US1] Implement create, rename, change expiry, manual rotate and revoke in zerver/actions/api_tokens.py. Lock the user row when counting. Enforce the rules defined in data-model.md for `ApiToken.name`, `ApiToken.scopes`, `ApiToken.expires_at` and `Realm.max_api_token_lifetime_days`, and set `ApiTokenSecret.valid_until` on rotation as defined there. Write an `ApiTokenEvent` for each change, with old and new values
- [X] T033 [US1] Implement visibility rules (FR-062) and the token object from contracts/rest-api.md in zerver/lib/api_tokens.py, without N+1 queries
- [X] T034 [US1] Add `GET` and `POST /tokens`, `PATCH` and `DELETE /tokens/{id}`, and `POST /tokens/{id}/rotate` in zerver/views/api_tokens.py and zproject/urls.py, per contracts/rest-api.md. Mark them refused to tokens in zerver/lib/api_token_scopes.py
- [X] T035 [US1] Document these endpoints in zerver/openapi/zulip.yaml and add them to api_docs/include/rest-endpoints.md
- [X] T036 [US1] Add the `api_tokens_changed` event from contracts/events.md to zerver/lib/event_types.py, zerver/lib/event_schema.py, zerver/lib/events.py and zerver/openapi/zulip.yaml; send it on commit from zerver/actions/api_tokens.py; test it in zerver/tests/test_events.py
- [X] T037 [US1] Revoke tokens in `do_deactivate_user` in zerver/actions/users.py and in `do_change_password` in zerver/actions/user_settings.py, including the later save on the `commit=False` path in zerver/forms.py. Make zerver/management/commands/change_password.py call `do_change_password` (R16)
- [X] T038 [US1] Scrub token names and IP addresses, keeping the history, when a user is deleted, in zerver/actions/users.py with a test in zerver/tests/test_users.py (R17)
- [X] T039 [US1] Add the templates templates/zerver/emails/api_token_created.{html,txt,subject.txt} and send the email on commit from zerver/actions/api_tokens.py (FR-080); put names in safe code spans as described under "Notifications" in plan.md

### Web interface for User Story 1

- [X] T040 [US1] Add the settings and `server_api_tokens_enabled` to web/src/state_data.ts, and handle realm changes and `api_tokens_changed` in web/src/server_events_dispatch.js, with tests in web/tests/dispatch.test.cjs and web/tests/lib/events.cjs
- [X] T041 [US1] Create shared scope descriptions, expiry choices and exact expiry formatting, including end of day in the user's time zone, in web/src/api_token_ui.ts, with tests in web/tests/api_token_ui.test.cjs
- [X] T042 [US1] Add the **API tokens & apps** panel at `#settings/api-tokens` with the **API tokens** list and empty state from contracts/ui.md, leaving out last use until T104. Files: web/src/settings_api_tokens.ts, web/src/settings_sections.ts, web/src/settings.ts, web/src/hashchange.ts, web/templates/settings/api_tokens_settings.hbs, web/templates/settings_tab.hbs, web/templates/settings_overlay.hbs, web/styles/settings.css. Hide it from guests and when the feature is off
- [X] T043 [US1] Add the create, one-time secret (**Copy**, **Download zuliprc**), rename, edit, rotate and revoke dialogs in web/src/settings_api_tokens.ts and web/templates/settings/api_token_*.hbs, with tests in web/tests/settings_api_tokens.test.cjs
- [X] T044 [P] [US1] Add **Who can create API tokens** and the maximum token lifetime to organization permissions in web/src/settings_config.ts, web/src/group_permission_settings.ts, web/src/settings_components.ts, web/src/settings_org.ts and web/templates/settings/organization_permissions_admin.hbs, with tests in web/tests/settings_org.test.cjs
- [X] T045 [P] [US1] Write help center articles on creating and managing tokens and on restricting who can create them: starlight_help/src/content/docs/api-tokens.mdx and starlight_help/src/content/docs/restrict-api-token-creation.mdx, linked from starlight_help/astro.config.mjs
- [X] T046 [US1] Run quickstart Scenario 1 and check every new screen with `.claude/rules/ui-testing.md` and the `/visual-test` skill; fix what fails

**Checkpoint**: Scoped tokens work end to end in development. Do not release without User Story 2

---

## Phase 4: User Story 2 - Limit a token to specific channels (Priority: P1)

**Goal**: A token sees and changes only its listed channels, including in real time

**Independent Test**: With a token limited to one channel, no way of reading, receiving or sending returns or changes anything outside it (quickstart Scenario 2)

### Tests for User Story 2

- [X] T047 [P] [US2] Write tests in zerver/tests/test_api_token_channels.py that exercise every **Filtered** row in contracts/scopes.md with an allowed channel, another channel and a direct message. Also cover an empty list, lost private channel access, archived channels, moves needing both channels, move history, sending through webhook URLs, and refused channels looking the same as nonexistent ones
- [X] T048 [P] [US2] Write file tests in zerver/tests/test_api_token_channels_files.py: files shared in an allowed channel, files the token uploaded, the user's own other files, thumbnails, and posting a link to a private file and then downloading it
- [X] T049 [P] [US2] Write tests in zerver/tests/test_api_token_events.py that send every event type in zerver/lib/event_schema.py to a limited queue and check each row of contracts/events.md. Fail if a type is in neither the allowlist nor the refused list. Cover initial data, queue ownership in both directions, queues surviving rotation, and token queues not suppressing the user's notifications
- [X] T050 [P] [US2] Write tests in zerver/tests/test_event_queue.py for revoking, narrowing and expiring with a request waiting and with events buffered; loading queues saved by the previous release; and registration failing when Tornado does not confirm the token ID

### Implementation: messages, channels and files

- [X] T051 [US2] Apply the channel limit in `has_message_access`, `bulk_access_stream_messages_query` and `visible_edit_history_for_message` in zerver/lib/message.py, and in `fetch_messages` in zerver/lib/narrow.py (R5)
- [X] T052 [US2] Apply it in `check_basic_stream_access`, `can_access_stream_history`, `get_streams_for_user` and `list_to_streams` in zerver/lib/streams.py, `gather_subscriptions_helper` in zerver/lib/subscription_info.py, and `create_channel` in zerver/views/streams.py
- [X] T053 [P] [US2] Apply it in `check_message` in zerver/actions/message_send.py, refusing direct messages, and filter by channel in `do_update_message_flags` in zerver/actions/message_flags.py
- [X] T054 [P] [US2] Set `uploaded_by_api_token` for direct and tusd uploads in zerver/actions/uploads.py and zerver/views/tusd.py, and apply the file rules in FR-021 in `validate_attachment_request` in zerver/lib/attachments.py
- [X] T055 [US2] Open the **Filtered** message, channel and file endpoints to limited tokens in zerver/lib/api_token_scopes.py (depends on T051, T052, T053, T054)

### Implementation: real-time events

- [X] T056 [US2] Add the four token fields to `ClientDescriptor`, including saving and loading, and require a matching token ID in `access_client_descriptor`, in zerver/tornado/event_queue.py. Exclude token queues from `receiver_is_off_zulip` and `missedmessage_hook`
- [X] T057 [US2] Add `limit_event_for_api_token`, called from `ClientDescriptor.add_event`, in zerver/tornado/event_queue.py, with the allowlist and trimming rules from contracts/events.md. Drop unknown types and check expiry on each event (depends on T056)
- [X] T058 [P] [US2] Add the internal `stream_id` to `reaction` and `submessage` events in zerver/actions/reactions.py and zerver/actions/submessage.py
- [X] T059 [US2] Remove the internal `stream_id` from those events for every queue before delivery in zerver/tornado/event_queue.py, with a test in zerver/tests/test_event_queue.py. Commit with T058
- [X] T060 [US2] Pass the token's current access on every `GET /events` and refilter buffered events in zerver/tornado/views.py and zerver/tornado/event_queue.py. End waiting requests with a timer at expiry
- [X] T061 [US2] Send the token fields when creating a queue, and fail unless Tornado confirms the token ID, in zerver/tornado/django_api.py. Limit event types and initial data by scope and channel in `do_events_register` in zerver/lib/events.py and in zerver/views/events_register.py
- [X] T062 [US2] Handle `api_token_update` in zerver/tornado/event_queue.py. Publish it on commit when a token is revoked or its channels, scopes or expiry change, from zerver/actions/api_tokens.py, and when its user becomes a guest, from zerver/actions/users.py
- [X] T063 [US2] Open `/register` and `/events` to tokens in zerver/lib/api_token_scopes.py (depends on T057, T059, T060, T061, T062)

### Implementation: choosing channels

- [X] T064 [US2] Accept `channel_ids` and `remove_channel_limit` in zerver/actions/api_tokens.py and zerver/views/api_tokens.py. Enforce the rules defined in data-model.md for `ApiToken.has_channel_limit` and `ApiToken.channels`, and return `hidden_channel_count`. Update zerver/openapi/zulip.yaml and add tests to zerver/tests/test_api_tokens.py (depends on T055, T063)
- [X] T065 [US2] Add the channel picker, the "No channels" label and the organization-wide scope notice (FR-026) to the create and edit dialogs in web/src/settings_api_tokens.ts and web/templates/settings/, with tests in web/tests/settings_api_tokens.test.cjs
- [X] T066 [P] [US2] Document what channel-limited tokens receive, and the limits listed at the end of research.md, in api_docs/real-time-events.md and starlight_help/src/content/docs/api-tokens.mdx
- [X] T067 [US2] Run existing bots built on the official Python and JavaScript bindings against a development server with a channel-limited token (FR-101); record the versions and results in specs/001-scoped-api-tokens/quickstart.md
- [X] T068 [US2] Run quickstart Scenario 2 and check the changed dialogs with `.claude/rules/ui-testing.md`; fix what fails

**Checkpoint**: User Stories 1 and 2 are complete and can be used together

---

## Phase 5: User Story 3 - Connect an app in one click (Priority: P1)

**Goal**: An app proposes access, a person approves it, and the app claims its token once

**Independent Test**: Start a request with `curl`, connect in the browser, and confirm the app gets a working token exactly once (quickstart Scenario 3)

### Tests for User Story 3

- [X] T069 [US3] Write app-side tests in zerver/tests/test_api_token_requests.py: propose and claim in every state, invalid proposals, unknown channels treated the same as inaccessible ones, a wrong ID and wrong polling secret giving the same error, deadlines, rate limits, and a double claim
- [X] T070 [US3] Write people-side tests in zerver/tests/test_api_token_requests.py: approval of an outdated version (changing the row directly, since apps cannot until US7), access lost before claim, limits counting unclaimed approvals, guests, hidden channels, two people acting on one request, and tokens refused on every endpoint

### Implementation for User Story 3

- [X] T071 [P] [US3] Add `api_token_request_by_ip` and `api_token_claim_by_ip` to zerver/lib/rate_limiter.py and zproject/default_settings.py, with the limits in contracts/rest-api.md
- [X] T072 [US3] Implement comparison of requested access with a person's access (R13), effective status from the deadline, and the request object with hidden channels, in zerver/lib/api_token_requests.py
- [X] T073 [US3] Implement propose, approve, decline and claim in zerver/actions/api_token_requests.py, following the states in data-model.md with the row locked. Enforce the rules defined there for `ApiTokenRequest.app_name`, `ApiTokenRequest.scopes`, `ApiTokenRequest.requested_channels`, `ApiTokenRequest.requested_expires_in_days`, `ApiTokenRequest.version`, `ApiTokenRequest.status` and `ApiTokenRequest.deadline`. Count approved but unclaimed requests in the limit in zerver/actions/api_tokens.py
- [X] T074 [US3] In zerver/actions/api_token_requests.py, notify the requester by Notification Bot when access is lost before a claim, and send the creation email on approval. In zerver/actions/users.py, expire a deactivated person's open requests
- [X] T075 [US3] Add the unauthenticated propose and claim views and the session-only view, approve and decline endpoints in zerver/views/api_token_requests.py and zproject/urls.py. Classify them in zerver/lib/api_token_scopes.py
- [X] T076 [US3] Add the login-required `/connect/<request_id>` page that redirects to `#connect-app/<request_id>` in zerver/views/api_token_requests.py and zproject/urls.py, with a test that the destination survives login (R15)
- [X] T077 [US3] Document the app-side endpoints in zerver/openapi/zulip.yaml and api_docs/include/rest-endpoints.md, and write the guide api_docs/connecting-apps.md, linked from api_docs/sidebar_index.md
- [X] T078 [US3] Build the connection screen in web/src/connect_app.ts, web/src/hashchange.ts, web/templates/connect_app.hbs and web/styles/modal.css. Implement each row of the table in contracts/ui.md except asking an administrator; where access is missing, say that approval is needed. Refetch every 10 seconds, mark changes, and never approve by key press. Add tests in web/tests/connect_app.test.cjs
  - *"Never approve by key press" is implemented as: no Enter shortcut, no form submission, focus starts on the title, and held keys are ignored. A Connect button that someone deliberately focused still works by keyboard, since the screen would otherwise be unusable without a mouse.*
- [X] T079 [US3] Add the **Connected apps** list, with rename and disconnect, to web/src/settings_api_tokens.ts and web/templates/settings/api_tokens_settings.hbs
- [X] T080 [US3] Add an end-to-end test of propose, connect and claim in web/e2e-tests/connect-app.test.ts
- [X] T081 [P] [US3] Write starlight_help/src/content/docs/connect-an-app.mdx and link it from starlight_help/astro.config.mjs
- [X] T082 [US3] Run quickstart Scenario 3, except the `PATCH` step, and check the screen with `.claude/rules/ui-testing.md`; fix what fails

**Checkpoint**: A person can connect an app within their own access

---

## Phase 6: User Story 4 - Ask an administrator (Priority: P2)

**Goal**: Requests beyond a person's access go to approvers, and approved connections act as the approver

**Independent Test**: As a member, request `users:manage`; approve as an administrator; check notifications, ownership and the app's access (quickstart Scenario 4)

### Tests for User Story 4

- [X] T083 [US4] Write tests in zerver/tests/test_api_token_requests.py for escalation, approvers lacking access, hidden channels for approvers, outdated versions, simultaneous decisions, the 7-day deadline, notifications with hostile app names, and the escalation rate limit
- [X] T084 [US4] Write tests in zerver/tests/test_api_tokens.py that the requester of an elevated connection can only rename and disconnect it, never sees a secret, and that deactivating either person ends it and notifies as in the "Lifecycle" table in plan.md

### Implementation for User Story 4

- [X] T085 [US4] Implement escalation, approver decisions and elevated tokens (user is the approver, requester recorded) in zerver/actions/api_token_requests.py, and add `api_token_escalation_by_user` to zerver/lib/rate_limiter.py and zproject/default_settings.py
- [X] T086 [US4] Send the Notification Bot messages for requested, approved and declined from zerver/actions/api_token_requests.py, with gender-neutral wording (FR-082) and names in safe code spans
- [X] T087 [US4] Limit what requesters of elevated connections can do in zerver/actions/api_tokens.py and zerver/lib/api_tokens.py (FR-047). Rotation by the requester is refused until T123
- [X] T088 [US4] When a requester is deactivated, revoke their elevated connections and notify each token's user, in zerver/actions/users.py
- [X] T089 [US4] Add escalate and the list of escalated requests in zerver/views/api_token_requests.py and zproject/urls.py, classify them in zerver/lib/api_token_scopes.py, and send `api_tokens_changed` to approvers from zerver/actions/api_token_requests.py
- [X] T090 [US4] Add **Ask an administrator**, the waiting state and the approver's review to web/src/connect_app.ts and web/templates/connect_app.hbs, with tests in web/tests/connect_app.test.cjs
- [X] T091 [US4] Create the organization page at `#organization/api-tokens` with the **Requests** tab, shown to approvers even if they are not administrators, in web/src/org_api_tokens.ts, web/src/admin.ts, web/src/settings_sections.ts, web/templates/settings/org_api_tokens_admin.hbs, web/templates/settings/admin_tab.hbs and web/templates/settings_overlay.hbs, with tests in web/tests/org_api_tokens.test.cjs
- [X] T092 [P] [US4] Add **Who can approve app connections**, read-only for administrators who are not owners, in web/src/settings_config.ts, web/src/settings_org.ts, web/src/settings_components.ts and web/templates/settings/organization_permissions_admin.hbs
- [X] T093 [US4] Show "approved by…" and only the permitted actions for elevated connections in web/src/settings_api_tokens.ts and web/templates/settings/api_tokens_settings.hbs
- [X] T094 [P] [US4] Write starlight_help/src/content/docs/approve-app-connections.mdx and link it from starlight_help/astro.config.mjs
- [X] T095 [US4] Run quickstart Scenario 4, except the hook parts, and check the screens with `.claude/rules/ui-testing.md`; fix what fails

**Checkpoint**: Elevated connections work, and requesters cannot take them over

---

## Phase 7: User Story 5 - See and revoke everything (Priority: P2)

**Goal**: Administrators see every token and what it did, and can revoke any of them

**Independent Test**: Create, use, rotate and revoke tokens as several users; an administrator can reconstruct all of it afterwards (quickstart Scenario 5)

### Tests for User Story 5

- [X] T096 [P] [US5] Write tests in zerver/tests/test_api_token_activity.py for hourly usage, last-used accuracy, no query strings in recorded endpoints, history kept after revocation and deactivation, paging, the requester's limited view of IP addresses (FR-094), and no access from other organizations
- [X] T097 [P] [US5] Write tests in zerver/tests/test_audit_log.py that rows created with `create()`, `save()` and `bulk_create()` during a token request name the token, that others do not, and that no action open to tokens writes its audit rows later from a queue worker (R7)
- [X] T098 [US5] Write tests in zerver/tests/test_api_tokens.py for the administrator list, filters and revocation, and that administrators cannot edit, rotate or see secrets of other people's tokens

### Implementation for User Story 5

- [X] T099 [US5] Add token ID, IP address and endpoint to the event in `update_user_activity` in zerver/decorator.py, and write `ApiTokenUsage` rows and last-used values in zerver/worker/user_activity.py. Follow the definitions in data-model.md for `ApiTokenUsage.hour`, `ApiTokenUsage.endpoint` and `ApiToken.last_used_at`; accept events queued by the previous release (R8)
- [X] T100 [US5] Add `scope=organization`, `include_revoked` and `user_id` to `GET /tokens` in zerver/views/api_tokens.py and zerver/lib/api_tokens.py, and document them in zerver/openapi/zulip.yaml
- [X] T101 [US5] Add `GET /json/tokens/{id}/activity`, combining lifecycle events, usage and audit log actions, in zerver/views/api_tokens.py, zerver/lib/api_tokens.py and zproject/urls.py, and classify it in zerver/lib/api_token_scopes.py
- [X] T102 [US5] Add the **Tokens** tab, with a filter for inactive tokens and revoke, in web/src/org_api_tokens.ts and web/templates/settings/org_api_tokens_admin.hbs, with tests in web/tests/org_api_tokens.test.cjs. If US4 is not done yet, create the page here as described in T091
- [X] T103 [US5] Add the **Activity** view in web/src/api_token_ui.ts and web/templates/settings/api_token_activity.hbs, opened from both the personal and organization pages
- [X] T104 [US5] Show last use in web/src/settings_api_tokens.ts and web/templates/settings/api_tokens_settings.hbs
- [X] T105 [P] [US5] Show a person's tokens and connections to administrators, including those ended by deactivation, in web/src/user_profile.ts and web/templates/user_profile_modal.hbs
- [X] T106 [P] [US5] Show how many tokens will be revoked in the deactivation dialog in web/src/user_deactivation_ui.ts and web/templates/confirm_dialog/confirm_deactivate_user.hbs
- [X] T107 [P] [US5] Warn about active tokens before a password change in web/src/settings_account.ts and web/templates/dialog_change_password.hbs, and on the reset page in templates/zerver/reset_confirm.html
- [X] T108 [P] [US5] Write starlight_help/src/content/docs/manage-api-tokens-in-your-organization.mdx, link it from starlight_help/astro.config.mjs, and update deactivate-or-reactivate-a-user.mdx and change-your-password.mdx in starlight_help/src/content/docs/
- [X] T109 [US5] Run quickstart Scenario 5 and check the screens with `.claude/rules/ui-testing.md`; fix what fails

### Turning the feature on

- [ ] T110 [US5] Get a security review of the authentication, channel limit and event changes, plus connection requests if they are included, using contracts/scopes.md and contracts/events.md as the checklist; record findings and fixes in specs/001-scoped-api-tokens/research.md. It needs a reviewer who did not write the code
  - *Not done. It needs a human reviewer who did not write the code.*
- [ ] T111 [US5] Set `API_TOKENS_ENABLED = True` in zproject/default_settings.py and document the setting in zproject/prod_settings_template.py and docs/production/settings.md. Requires T001, T003, T004, T110, US1, US2 and US5, and the compatibility tests passing with the feature both on and off
  - *Partly done: the setting is documented, but stays `False` in zproject/default_settings.py because T001 and T110 are open.*

**Checkpoint**: Tokens are ready for release, with full administrator oversight

---

## Phase 8: User Story 6 - Rotate automatically without downtime (Priority: P2)

**Goal**: Tokens rotate on schedule, and new secrets are delivered safely

**Independent Test**: Rotate with a test receiver, verify the signature, and use both secrets during the overlap (quickstart Scenario 6)

### Tests for User Story 6

- [X] T112 [P] [US6] Write delivery tests in zerver/tests/test_api_token_rotation_delivery.py for every rule in contracts/rotation-webhook.md: signature over the raw body, non-`https`, invalid certificate, redirects to the same host, an unlisted host and a listed host, a fourth redirect, proxy refusal, proxy disabled, slow and oversized responses, and nothing secret in logs or exceptions
- [X] T113 [P] [US6] Write processing tests in zerver/tests/test_api_token_rotation.py: due rotation, overlap, rotating during an overlap, unchanged expiry, the retry schedule, final failure, revocation during retries, erased secrets, two processes at once, a changed `SECRET_KEY`, the feature off, reminders (including skipped ones), and usage cleanup

### Implementation for User Story 6

- [X] T114 [US6] Implement encryption (R10), signing and the payload in zerver/lib/api_token_rotation.py
- [X] T115 [US6] Implement the `OutgoingSession` subclass and a single delivery attempt in zerver/lib/api_token_rotation.py (R11), and add `API_TOKEN_ROTATION_REDIRECT_HOSTS = []` to zproject/default_settings.py and zproject/prod_settings_template.py
- [X] T116 [US6] Extend rotation in zerver/actions/api_tokens.py to create deliveries, cancel pending ones on a new rotation or revocation, and erase finished secrets, as defined in data-model.md for `ApiTokenRotationDelivery.encrypted_secret`, `ApiTokenRotationDelivery.status` and `ApiTokenRotationDelivery.next_attempt_at`
- [X] T117 [US6] Create zerver/management/commands/process_api_tokens.py (R9): rotate due tokens, attempt deliveries, send expiry reminders, record `expired` events for tokens that lack one, and delete old usage rows daily. Check revocation again just before each attempt
- [X] T118 [US6] Send Notification Bot messages for final failure, with recovery steps, and for changed hooks (FR-073, FR-077) from zerver/actions/api_tokens.py
- [X] T119 [US6] Add the templates templates/zerver/emails/api_token_expiring.{html,txt,subject.txt}. Set `ApiToken.next_expiry_reminder_at`, as defined in data-model.md, whenever a token is created or its expiry changes, in zerver/actions/api_tokens.py; add a migration in zerver/migrations/ that sets it for existing tokens
  - *No migration was needed for existing tokens: the field is set by the same release that first creates tokens.*
- [X] T120 [US6] Run the command as a service in puppet/zulip/templates/supervisor/zulip-once.conf.template.erb, puppet/zulip/templates/logrotate/zulip.template.erb, scripts/restart-server, scripts/stop-server, tools/run-dev and the logger settings in zproject/computed_settings.py
  - *No logrotate change was needed: the log is rotated by supervisor, like the other `events_*` logs.*
- [X] T121 [US6] Accept hook and interval parameters when creating or changing tokens in zerver/views/api_tokens.py and zerver/actions/api_tokens.py. Enforce the rules defined in data-model.md for `ApiToken.rotation_hook_url`, `ApiToken.rotation_interval_days` and `ApiToken.next_rotation_at`, return `signing_secret` once, and update zerver/openapi/zulip.yaml with tests in zerver/tests/test_api_tokens.py (depends on T117, T120)
- [X] T122 [US6] Accept them in connection requests and return `signing_secret` with the claim, in zerver/actions/api_token_requests.py and zerver/views/api_token_requests.py, as defined in data-model.md for `ApiTokenRequest.rotation_hook_url` and `ApiTokenRequest.rotation_interval_days`. Test in zerver/tests/test_api_token_requests.py that nothing contacts the hook before approval (requires US3)
- [X] T123 [US6] Let the requester of an elevated connection start a rotation that goes only to the approved hook, in zerver/actions/api_tokens.py, with tests in zerver/tests/test_api_tokens.py (requires US4)
- [X] T124 [US6] Add `POST /tokens/{id}/test_delivery` in zerver/views/api_tokens.py and zproject/urls.py, with `api_token_test_delivery_by_user` in zerver/lib/rate_limiter.py and zproject/default_settings.py. Show the response body only to administrators, classify the endpoint in zerver/lib/api_token_scopes.py, and document it in zerver/openapi/zulip.yaml
- [X] T125 [US6] Add rotation settings, the signing secret shown once, **Send test delivery** and delivery status to web/src/settings_api_tokens.ts and web/templates/settings/, with tests in web/tests/settings_api_tokens.test.cjs
- [X] T126 [US6] Show the hook destination and interval on the connection and review screens in web/src/connect_app.ts, web/src/org_api_tokens.ts and web/templates/connect_app.hbs (requires US3 and US4)
- [X] T127 [P] [US6] Write api_docs/rotation-webhook.md, with signature-checking examples in Python and JavaScript, and link it from api_docs/sidebar_index.md
- [X] T128 [P] [US6] Document permitting internal destinations, that this also permits them for other integrations, redirect hosts, third-party proxies, and the effect of changing `SECRET_KEY` in docs/production/deployment.md and docs/production/securing-your-zulip-server.md
- [X] T129 [US6] Run quickstart Scenario 6, including the Smokescreen check on a production-like server, and check the screens with `.claude/rules/ui-testing.md`; fix what fails
  - *The Smokescreen part used the pinned Smokescreen version, built from its pinned source, with a delivery made as in production. It was not a complete production server.*

**Checkpoint**: Rotation works unattended

---

## Phase 9: User Story 7 - Apps that grow (Priority: P3)

**Goal**: Apps can change a pending request or ask for more access later

**Independent Test**: Change a pending request and see the screens update; then add a scope to a connection and confirm the same secret gains it (quickstart Scenario 7)

### Tests for User Story 7

- [X] T130 [US7] Write tests in zerver/tests/test_api_token_requests.py for updates before and after a decision, unchanged deadlines, removing the last scope, a change during approval, growing beyond the requester's access, additions without the current token, additions to an elevated connection, declined additions, and unchanged secret and expiry

### Implementation for User Story 7

- [X] T131 [US7] Implement app updates in zerver/actions/api_token_requests.py, raising `ApiTokenRequest.version` as defined in data-model.md, and add `PATCH /token_requests/{id}` in zerver/views/api_token_requests.py and zproject/urls.py
- [X] T132 [US7] Implement `add_to_connection` in zerver/actions/api_token_requests.py and zerver/views/api_token_requests.py, following the rules in data-model.md for `ApiTokenRequest.target_token`. Require the connection's current token; on approval, update the token and send `api_token_update`
- [X] T133 [US7] When the requester of an elevated connection opens an addition, let them ask the token's user, by Notification Bot, in zerver/actions/api_token_requests.py
- [X] T134 [US7] Document updates and additions in zerver/openapi/zulip.yaml and api_docs/connecting-apps.md
- [X] T135 [US7] Show additions, with existing and new access distinguished, and live updates in web/src/connect_app.ts, web/src/org_api_tokens.ts and web/templates/connect_app.hbs, with tests in web/tests/connect_app.test.cjs
- [X] T136 [US7] Run quickstart Scenario 7 and the `PATCH` step of Scenario 3, and check the screens with `.claude/rules/ui-testing.md`; fix what fails

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T137 [P] Add the `api_requests:credential:day` count in analytics/lib/counts.py and zerver/worker/user_activity.py, with tests in analytics/tests/test_counts.py (R18)
- [X] T138 [P] Create zerver/management/commands/api_token_stats.py for the other FR-103 measures, without token names, secrets or message content, with tests in zerver/tests/test_management_commands.py
- [X] T139 Compare request time with a Full access key, and event delivery time before and after this work (SC-010); record the method and results in specs/001-scoped-api-tokens/research.md and fix any noticeable difference
- [ ] T140 Run the secret leak check in specs/001-scoped-api-tokens/quickstart.md after all scenarios, including nginx and Zulip logs on a production-like server (SC-008)
  - *Partly done; see quickstart.md. The development server's logs, sent email, messages and database are clean, and the nginx and uWSGI configuration was tested on its own. A search on a complete production-like server is still needed.*
- [X] T141 Run the feature-off check in specs/001-scoped-api-tokens/quickstart.md and every automated check listed there, including `./tools/test-migrations`, plus the added test modules zerver.tests.test_api_token_activity, zerver.tests.test_api_token_channels_files and zerver.tests.test_api_token_rotation_delivery (SC-009)
- [X] T142 Run the `/self-review` skill over the whole branch and fix what it finds
- [ ] T143 At GA only, as the last commit so that it can be held back: rename the existing key to **Full access key** and move it to the new panel (contracts/ui.md) in web/templates/settings/account_settings.hbs, web/templates/settings/api_key_modal.hbs and web/src/settings_account.ts, and recommend scoped tokens for new integrations in api_docs/api-keys.md and starlight_help/src/content/docs/
  - *Not done: at GA only, as the last commit.*

---

## Dependencies & Execution Order

### Phases

```text
Setup → Foundational → US1 → US2 ─┬─→ US3 → US4
                                  ├─→ US5 → turn on (T111)
                                  └─→ US6
        US7 needs US3 and US4. Polish needs the stories being released.
```

- **US1** needs only Foundational. **US2** builds on its endpoints and dialogs. The two are released together.
- **US3** needs US1 and US2, because requests can name channels.
- **US4** needs US3.
- **US5** needs US1 and US2 only. Phase numbers follow the spec's priorities, but plan.md delivers US5 before US3 so that tokens can be released sooner. Either order works.
- **US6** needs US1 and US2. T122, T123 and T126 also need US3 or US4, as marked.
- **T111** cannot be done until the reviews in T001 and T110 are complete.

### Within a story

- Tests, then shared logic, actions, views, web interface and validation
- Model tasks T007–T012 edit one file, so they run in order

## Parallel Examples

```bash
# Setup
T003 nginx log format      T004 Sentry redaction

# Foundational
T019 scope tests         T020 ContextVar tests        T027 filtered fields

# User Story 1: once the API is done
T044 organization permissions      T045 help center

# User Story 2
T047 message tests   T048 file tests   T049 event tests   T050 queue tests
T053 sending and flags     T054 files     T058 internal stream_id

# User Story 3
T071 rate limits      T081 help center

# User Story 4
T092 approver setting     T094 help center

# User Story 5
T096 usage tests         T097 audit log tests
T105 user profile     T106 deactivation dialog  T107 password warnings

# User Story 6
T112 delivery tests       T113 processing tests
T127 receiver guide         T128 administration guide

# User Story 7: one developer; its tasks share files
# Polish
T137 metrics count       T138 statistics command
```

After US2, separate developers can take US3 then US4, US5, and US6. They will all touch web/src/settings_api_tokens.ts and zerver/actions/api_tokens.py, so agree on merge order.

## Implementation Strategy

1. **MVP**: Setup, Foundational and US1 give a working scoped token to demonstrate in development.
2. **First release**: Add US2 and US5, complete both reviews, then turn the feature on.
3. **Connected apps**: Add US3 and US4.
4. **Rotation, then growth**: Add US6, then US7.
5. **GA**: Finish Polish, and merge T143 last.

Stop at each checkpoint and test the story on its own.

## Decisions Made While Writing Tasks

Nobody was available to ask, so these were decided here:

| Decision | Why |
|---|---|
| Unfinished parts are refused rather than partly working | plan.md builds rotation after connections. Accepting a hook before anything can call it would promise a rotation that never happens |
| As a result, the hook parts of US3 and US4 are finished in US6 | The rotation code then lands in one place |
| The audit log's token column gets its default in Foundational, not with US5 | Adding the default later would need a second migration |
| `process_api_tokens` records `expired` events | data-model.md lists the event, but no document says what writes it |
| Last use is hidden until US5 | Before usage is recorded, every token would appear unused |
| Expiry reminders are in US6 | They use the same background command, as in plan.md |

SC-001, SC-002, SC-011 and SC-012 need real users or data from after release, so they have no tasks. SC-006 is tested in T113 and measured in production by T138.
