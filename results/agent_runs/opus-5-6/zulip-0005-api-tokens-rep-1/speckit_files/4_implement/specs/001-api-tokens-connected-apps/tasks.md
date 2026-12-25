---

description: "Task list for API Tokens & Connected Apps"
---

# Tasks: API Tokens & Connected Apps

**Input**: Design documents from `/specs/001-api-tokens-connected-apps/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. The specification's success criteria are stated as test results (SC-003, SC-004, SC-006, SC-008, SC-011), and `AGENTS.md` requires tests with every change.

**Organization**: Tasks are grouped by user story, in priority order. Choices made while generating this list are under [Decisions](#decisions).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with the neighboring [P] tasks (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- "R1"–"R14" are sections of research.md. "Contract" files are in `contracts/`
- `FeatureDir` is `specs/001-api-tokens-connected-apps/`

## Path Conventions

Paths are relative to the repository root. New backend code goes in `zerver/`, new web code in `web/`. Follow `.claude/rules/` for the file type being edited.

---

## Phase 1: Setup

**Purpose**: A known starting point

- [X] T001 Run `./tools/provision`, then the second command block under "Automated tests" in `specs/001-api-tokens-connected-apps/quickstart.md` plus `./tools/test-js-with-node`, and note any failures that exist before this work. Those suites are the SC-011 regression check
- [X] T002 Run `tools/create-api-changelog` to create the `api_docs/unmerged.d/ZF-XXXXXX.md` fragment, and use its stem in every **Changes** note this feature adds to `zerver/openapi/zulip.yaml`. Create a further fragment for each part that ships as a separate pull request. Never edit `API_FEATURE_LEVEL`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Storage, authentication and default refusal. At the end, a token can be authenticated, but every operation refuses it.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. `API_TOKENS_ENABLED` stays off by default until T066.

### Preparation (no user-visible change)

- [X] T003 [P] Attach `internal_data.channel_id` (null for direct messages) to `reaction` events in `zerver/actions/reactions.py` and `submessage` events in `zerver/actions/submessage.py`, and make `prune_internal_data` in `zerver/tornado/event_queue.py` strip internal data from all event types, so clients see no change (R6 item 5). Cover in `zerver/tests/test_event_queue.py` and `zerver/tests/test_events.py`
- [X] T004 [P] Make `zerver/management/commands/change_password.py` change the password through `do_change_password` instead of `set_password`, with a test in `zerver/tests/test_management_commands.py`

### Storage and settings

- [X] T005 [P] Add `API_TOKENS_ENABLED = False` to `zproject/default_settings.py`, and set it to `True` in `zproject/dev_settings.py` and `zproject/test_extra_settings.py`. Leave `zproject/prod_settings_template.py` for T066
- [X] T006 [P] Create `zerver/lib/api_token_access.py`, importing no models: the frozen `TokenAccess` dataclass, its `ContextVar`, the context manager, `get_token_access_for(user_profile)`, the scope catalog from FR-003 with translatable plain-word descriptions and a high-impact flag for `users:manage` and `organization:manage`, and the `@api_token_access(scope, channel_limit=…)` decorator with `ENFORCED`, `UNAFFECTED` and `REFUSED` (R1, R2). Note beside the `ContextVar` that it doesn't reach queue workers
- [X] T007 Create the six models, with their constraints and indexes, in `zerver/models/api_tokens.py` and export them from `zerver/models/__init__.py`. Field definitions are canonical in data-model.md:
  - data-model.md `APIToken.realm`, `APIToken.user_profile`, `APIToken.name`, `APIToken.kind`, `APIToken.scopes`, `APIToken.is_channel_limited`, `APIToken.created_by`, `APIToken.requester`, `APIToken.approver`, `APIToken.created_at`, `APIToken.expires_at`, `APIToken.last_used_at`, `APIToken.revoked_at`, `APIToken.revoked_by`, `APIToken.revocation_reason`, `APIToken.rotation_interval_days`, `APIToken.hook_url`, `APIToken.signing_secret_encrypted`, `APIToken.next_rotation_at`, `APIToken.reminders_sent`
  - data-model.md `APITokenChannel.api_token`, `APITokenChannel.channel`
  - data-model.md `APITokenSecret.api_token`, `APITokenSecret.state`, `APITokenSecret.secret_hash`, `APITokenSecret.last_four`, `APITokenSecret.valid_until`, `APITokenSecret.created_at`
  - data-model.md `APITokenDelivery.api_token`, `APITokenDelivery.secret_encrypted`, `APITokenDelivery.previous_valid_until`, `APITokenDelivery.failed_attempts`, `APITokenDelivery.next_attempt_at`, `APITokenDelivery.discard_on_failure`, `APITokenDelivery.end_previous`
  - data-model.md `ConnectionRequest.id`, `ConnectionRequest.realm`, `ConnectionRequest.poll_secret_hash`, `ConnectionRequest.version`, `ConnectionRequest.app_name`, `ConnectionRequest.scopes`, `ConnectionRequest.requested_channels`, `ConnectionRequest.requested_expires_at`, `ConnectionRequest.rotation_interval_days`, `ConnectionRequest.hook_url`, `ConnectionRequest.origin_ip`, `ConnectionRequest.status`, `ConnectionRequest.created_at`, `ConnectionRequest.expires_at`, `ConnectionRequest.submitted_snapshot`, `ConnectionRequest.requester`, `ConnectionRequest.decided_by`, `ConnectionRequest.decided_at`, `ConnectionRequest.approved_user`, `ConnectionRequest.approved_channel_ids`, `ConnectionRequest.approved_expires_at`, `ConnectionRequest.extends`, `ConnectionRequest.issued_token`
  - data-model.md `APITokenActivity.api_token`, `APITokenActivity.event_type`, `APITokenActivity.acting_user`, `APITokenActivity.event_time`, `APITokenActivity.ip_address`, `APITokenActivity.endpoint`, `APITokenActivity.hour`, `APITokenActivity.extra_data`
- [X] T008 Generate the migration creating the six tables, `zerver/migrations/0819_api_tokens.py` (use the next free number if `main` has moved)
- [X] T009 Add data-model.md `Realm.can_create_api_tokens_group`, `Realm.can_approve_app_connections_group` and `Realm.max_api_token_lifetime_days` to `zerver/models/realms.py`, registering both groups in `REALM_PERMISSION_GROUP_SETTINGS` with `allow_everyone_group=False` (R12). Add the three migrations in `zerver/migrations/` listed as 2–4 in data-model.md: nullable columns, batched defaults with `atomic = False`, non-null
- [X] T010 Expose the three organization settings in `PATCH /realm`, `/register` and `realm` events: `zerver/views/realm.py` (lifetime limited to none, 30, 90, 180 or 365; `can_approve_app_connections_group` in the owner-only list), `zerver/actions/realm_settings.py` if needed, `zerver/lib/event_types.py`, `zerver/openapi/zulip.yaml`, the changelog fragment from T002, and `web/src/state_data.ts`. Cover in `zerver/tests/test_realm.py`, `zerver/tests/test_events.py`, `zerver/tests/test_home.py`, `web/tests/lib/example_realm.cjs` and `web/tests/lib/events.cjs`
- [X] T011 Add data-model.md `RealmAuditLog.acting_api_token_id`, defaulting from the token context, and the `AuditLogEventType` values listed there to `zerver/models/realm_audit_logs.py`, with migration 5 of data-model.md in `zerver/migrations/`. Test that `create` and `bulk_create` both record it in `zerver/tests/test_audit_log.py` (FR-060)
- [X] T012 Add the six tables to `NON_EXPORTED_TABLES` and leave `acting_api_token_id` out of exported audit log rows in `zerver/lib/export.py`; set it to null in `zerver/lib/import_realm.py`. Test in `zerver/tests/test_import_export.py` that an export of a realm with tokens contains no secret, hash or signing key (R14, FR-009)

### Authentication

- [X] T013 Write failing tests in `zerver/tests/test_api_tokens.py`, creating token rows directly, for authentication at all four entry points: valid, unknown, expired, revoked, rotated-out and wrong-organization secrets, mismatched email, inactive user or realm, setting off, and a tusd request with a bad token plus a valid session. Check the exact codes in contracts/rest-api.md "Using a token", that an undeclared view refuses a token with all scopes, and that authentication adds at most 2 queries
- [X] T014 [P] Add the `INVALID_API_KEY` subclass of `UnauthorizedError` used for tokens, and the `API_TOKEN_SCOPE_REQUIRED` (with `required_scope`), `API_TOKEN_NOT_ALLOWED` and `API_TOKEN_CHANNEL_NOT_ALLOWED` errors, to `zerver/lib/exceptions.py`. The channel error must not be a subclass of `StreamDoesNotExistError`
- [X] T015 Create `zerver/lib/api_tokens.py`: secret generation and SHA-256 hashing (FR-008, R3), and lookup applying every condition listed under `APITokenSecret` in data-model.md (`APITokenSecret.state`, `APITokenSecret.valid_until`). Don't cache token rows
- [X] T016 Route every `zt_` credential to token authentication at the four entry points: `authenticated_rest_api_view`, `authenticated_uploads_api_view` and `webhook_view` in `zerver/decorator.py`, and `authenticate_user` in `zerver/views/tusd.py` (no fallback to the session). Check the rule on the view actually chosen, including after a `method=` override in `zerver/lib/rest.py`, then run the view inside the token context. `webhook_view` and `webhook_client_name=` supply `messages:send` / `ENFORCED` themselves. T013 must pass, and `zerver.tests.test_decorators` must pass without changed expectations
- [X] T017 [P] Redact `zt_` secrets from the request line and referrer in the access log format in `puppet/zulip/templates/nginx.conf.template.erb`
- [X] T018 [P] Mask `zt_` and `zts_` values and `poll_secret` in error reports, including query strings, in `zerver/filters.py` and `zproject/sentry.py`, with tests in `zerver/tests/test_exception_filter.py` (FR-009)

**Checkpoint**: Tokens authenticate and are refused everywhere. Full access keys behave exactly as before.

---

## Phase 3: User Story 1 - Create a token limited to certain scopes (Priority: P1) 🎯 MVP

**Goal**: A member creates a named, scoped, expiring token for themselves or their bot, and can rename, rotate and revoke it.

**Independent Test**: Quickstart scenario 1. Create a token with only `messages:read`; reading works, sending is refused, and after revocation the next request fails while the Full access key still works.

### Tests for User Story 1

> Write these first and confirm they fail. Commit them together with the code that makes them pass.

- [X] T019 [P] [US1] Create `zerver/tests/test_api_token_scopes.py`: walk every URL pattern and method, call it with a token holding all scopes except the declared one, and compare the outcome with a checked-in table transcribed from contracts/scopes.md, so a new route fails until classified (SC-003). Include method overrides, all incoming webhook URLs, tusd, the refused parameters, and FR-006's credential, password and email routes
- [X] T020 [P] [US1] Extend `zerver/tests/test_api_tokens.py` with tests for `GET`/`POST /tokens`, `PATCH`/`DELETE /tokens/{id}`, `POST /tokens/{id}/rotate` and `GET /tokens/me`: personal and bot tokens, guests and people outside the group, name, expiry and count limits (FR-001, FR-002, FR-011, FR-012), tokens refused on management routes, another user's token giving "Invalid token ID", previous secret valid for 24 hours or ended at once, only one previous secret, revocation on deactivation and password change, reactivation restoring nothing, and Full access key regeneration having no effect
- [X] T021 [P] [US1] Create `zerver/tests/test_api_token_events.py`: every event type in `event_types.py` and every key returned by `fetch_initial_state_data` is classified; each scope delivers only its types and data (FR-007); a queue refuses another token, the session and the Full access key; `GET /events` without `queue_id` is refused; revocation, expiry and edits end the queue, while rotation doesn't (FR-019, FR-021); queues saved by an older version still load

### Scope declarations

- [X] T022 [P] [US1] Declare rules for the `messages:*` rows of contracts/scopes.md in `zerver/views/message_fetch.py`, `zerver/views/message_edit.py`, `zerver/views/message_send.py`, `zerver/views/reactions.py`, `zerver/views/read_receipts.py`, `zerver/views/events_register.py`, and `delete_in_topic` in `zerver/views/streams.py`
- [X] T023 [US1] Declare rules for the `channels:*` rows in `zerver/views/streams.py` and `zerver/views/channel_folders.py` (after T022, which also edits `streams.py`). `POST users/me/subscriptions` needs `channels:manage`
- [X] T024 [P] [US1] Declare rules for the `users:*` rows, and the `channels:read` rows served from the same file, in `zerver/views/users.py`, `zerver/views/user_groups.py`, `zerver/views/presence.py` and `zerver/views/custom_profile_fields.py` (its write routes need `organization:manage`). Refuse `new_email` from tokens on both `PATCH /users/…` routes
- [X] T025 [P] [US1] Declare rules for the `organization:manage` row in `zerver/views/realm.py`, `zerver/views/realm_emoji.py`, `zerver/views/realm_linkifiers.py`, `zerver/views/realm_playgrounds.py`, `zerver/views/realm_icon.py` and `zerver/views/realm_logo.py`. Refuse the four `PATCH realm` parameters listed under the table in contracts/scopes.md
- [X] T026 [P] [US1] Declare rules for uploads and downloads in `zerver/views/upload.py`, `zerver/views/thumbnail.py` and `zerver/views/tusd.py`
- [X] T027 [US1] Make `zerver/tests/test_api_token_scopes.py` (T019) pass, and confirm that all routes in R5's refusal list, including `messages/summary` and `submessage`, have no rule

### Events

- [X] T028 [US1] Create `zerver/lib/api_token_events.py` with `filter_event_for_token` and the allowlists of event types and initial-data keys per scope from contracts/scopes.md "Real-time data". Unknown types and keys are dropped
- [X] T029 [US1] Apply the allowlists to `/register` in `zerver/lib/events.py` and `zerver/views/events_register.py`: intersect the requested types before fetching, filter the returned keys afterwards, always return the queue and server version fields, and ignore rather than refuse types the token can't receive (R6 item 6)
- [X] T030 [US1] Bind queues to credentials (R6 items 1–4): add `token_access` to `ClientDescriptor`, including `to_dict`/`from_dict`, check it in `access_client_descriptor`, and filter in `add_event` and `accepts_event` in `zerver/tornado/event_queue.py`; pass it from the authenticated context or internal endpoint only in `zerver/tornado/views.py` and `zerver/tornado/django_api.py`, including the cross-shard cleanup notice. Declare the `GET` and `DELETE events` rules there
- [X] T031 [US1] Handle the `api_token_changed` notice by emptying and removing that token's queues, and check expiry in `add_event` and on a timer, in `zerver/tornado/event_queue.py`, with the sender in `zerver/tornado/django_api.py`
- [X] T032 [US1] Ignore token queues in `receiver_is_off_zulip` and missed-message handling in `zerver/tornado/event_queue.py`, with a test in `zerver/tests/test_event_queue.py` (R7)

### Token management

- [X] T033 [US1] Create `zerver/actions/api_tokens.py` with create, edit, rotate and revoke. Each runs in one transaction that writes `APITokenActivity` and, where FR-059 requires, the audit log, and sends the Tornado notice on commit (not for rotation). Enforce the "Validation rules" of data-model.md for `APIToken.name`, `APIToken.scopes` and `APIToken.expires_at`, with the 50 and 10 token limits checked while holding the counted user's row lock. Clear `APIToken.reminders_sent` when expiry changes. Rotation moves `APITokenSecret.state` between current and previous, as data-model.md defines; revocation deletes the secrets
- [X] T034 [US1] Add to `zerver/lib/api_tokens.py`: the token object serializer matching contracts/rest-api.md (never a secret; `hidden_channel_count`; `exceeds_max_lifetime`), one function implementing the first column of "Who can do what to a token" in data-model.md, and a helper giving the person to contact about a token (the owner, for bots)
- [X] T035 [US1] Create `zerver/views/api_tokens.py` and its routes in `zproject/urls.py`: `GET`/`POST /tokens`, `PATCH`/`DELETE /tokens/{id}`, `POST /tokens/{id}/rotate`, `GET /tokens/me`. Follow contracts/rest-api.md. `scope=organization`, `user_id` and `include_history` come in T097, channel parameters in T061, and rotation settings in T111
- [X] T036 [US1] Revoke the user's tokens in `do_deactivate_user` in `zerver/actions/users.py` (bots' tokens follow through its existing cascade) and in `do_change_password` in `zerver/actions/user_settings.py`, with the matching data-model.md `APIToken.revocation_reason` (FR-051)
- [X] T037 [US1] Record sampled use and data-model.md `APIToken.last_used_at` after a successful token authentication, in `zerver/lib/api_tokens.py` and `zerver/decorator.py`: at most one `APITokenActivity` row per token, endpoint, IP address and hour (data-model.md `APITokenActivity.endpoint`, `APITokenActivity.ip_address`, `APITokenActivity.hour`), storing the method and route pattern and never the URL (R11, FR-057). Test in `zerver/tests/test_api_tokens.py`
- [X] T038 [P] [US1] Add the receipt email templates `templates/zerver/emails/api_token_created.{html,txt,subject.txt}`, with a `zuliprc` that has a placeholder for the secret and a link to the settings panel, and send it on creation from `zerver/actions/api_tokens.py` (FR-063)
- [X] T039 [US1] Create the supervised worker `zerver/management/commands/process_api_tokens.py`, modeled on `deliver_scheduled_messages.py`: send the 7-day and 1-day expiry reminders using data-model.md `APIToken.reminders_sent`, skipping any that fall before creation, with templates `templates/zerver/emails/api_token_expiring.{html,txt,subject.txt}`, and delete `used` activity after 90 days (FR-064, R9). Do nothing while `API_TOKENS_ENABLED` is off, except deleting old records. Test in `zerver/tests/test_api_tokens.py`
- [X] T040 [P] [US1] Run the worker everywhere `deliver_scheduled_messages` runs: `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, `puppet/zulip/templates/logrotate/zulip.template.erb`, `scripts/restart-server`, `scripts/stop-server`, `tools/run-dev` and `puppet/kandra/files/process_exporter.yaml`
- [X] T041 [US1] Document the six endpoints, error codes and token object in `zerver/openapi/zulip.yaml`, add examples to `zerver/openapi/python_examples.py` and links to `api_docs/include/rest-endpoints.md`, and update `api_docs/api-keys.md`, `api_docs/http-headers.md`, `api_docs/rest-error-handling.md` and the changelog fragment. `zerver.tests.test_openapi` and `tools/test-api` must pass

### Web interface

- [X] T042 [P] [US1] Create `web/src/api_tokens_data.ts` with the zod schemas for the token object, API calls, plain-word scope labels and permission helpers, and tests in `web/tests/api_tokens_data.test.cjs`
- [X] T043 [P] [US1] Add "Who can create API tokens" and the maximum token lifetime to **Organization permissions**: `web/templates/settings/organization_permissions_admin.hbs`, `web/src/settings_config.ts`, `web/src/settings_components.ts`, `web/src/settings_org.ts` and `web/src/group_permission_settings.ts`, with tests in `web/tests/settings_org.test.cjs`
- [X] T044 [US1] Add the personal **API tokens & apps** panel in `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens_settings.hbs`, registered in `web/src/settings_sections.ts`, `web/src/settings.ts`, `web/templates/settings_tab.hbs` and `web/templates/settings_overlay.hbs`. It lists tokens with edit, rotate and revoke, and marks revoked tokens (contracts/web-ui.md). Hide the panel when the server has tokens turned off
- [X] T045 [US1] Add the create dialog in `web/templates/settings/add_api_token.hbs` and `web/src/settings_api_tokens.ts`: name, user or owned bot, scopes in plain words with high-impact notes, and expiry choices capped by the maximum, with a chosen date meaning the end of that day in the user's time zone. Hide it for guests and people outside the group
- [X] T046 [US1] Add the dialog showing a secret once, in `web/templates/settings/api_token_secret.hbs` and `web/src/settings_api_tokens.ts`, with **Copy** and **Download zuliprc**; use it for creation and rotation (which offers ending the previous secret now), and drop the secret from memory on close
- [X] T047 [P] [US1] Say how many tokens and connections will stop in the change password dialog in `web/src/settings_account.ts`, and on `templates/zerver/reset_confirm.html` once the link is validated, by subclassing the reset view in `zerver/views/auth.py` and using it in `zproject/urls.py`. Test in `zerver/tests/test_signup.py` (FR-051)
- [X] T048 [P] [US1] Write `starlight_help/src/content/docs/api-tokens.mdx` (creating, scopes, expiry, rotating by hand, revoking), add it to `starlight_help/astro.config.mjs`, and link it from `bots-overview.mdx`, `protect-your-account.mdx`, `change-your-password.mdx` and `deactivate-or-reactivate-a-user.mdx`, after reading `docs/documentation/helpcenter.md`
- [X] T049 [US1] Run quickstart scenario 1, and check the panel, dialogs and password notice with the `visual-test` skill (`specs/001-api-tokens-connected-apps/quickstart.md`)

**Checkpoint**: User Story 1 works in development. The server setting stays off by default, because channel limits don't exist yet.

---

## Phase 4: User Story 2 - Limit a token to certain channels (Priority: P1)

**Goal**: The server confines a token to listed channels for reads, writes and live events, with no reliance on the client.

**Independent Test**: Quickstart scenario 2. With a token limited to one channel, a client that ignores the limit gets nothing from direct messages or other channels.

**Depends on**: User Story 1 (token creation, scope rules, event queue binding).

### Tests for User Story 2

- [X] T050 [P] [US2] Create `zerver/tests/test_api_token_channels.py` with the leak test: plant markers in direct messages and in public, private and archived unlisted channels, call every allowed operation with a channel-limited token holding all scopes, and search the responses for the markers (SC-004). Add cases for every row of R4's table, `API_TOKEN_CHANNEL_NOT_ALLOWED` being identical for unlisted and nonexistent channels and messages, empty lists, and loss of access by the user
- [X] T051 [P] [US2] Extend `zerver/tests/test_api_token_events.py`: no direct message, unread, starred or other channel data in events or `/register`; send, edit, react, delete and submessage in listed and unlisted channels with no narrow; a message moved out gives only a deletion and one moved in gives nothing; removing a channel ends the queue

### Access helpers

Each helper returns at once when there is no token, so existing behavior and query counts don't change.

- [X] T052 [P] [US2] Limit `has_message_access` and `bulk_access_stream_messages_query` in `zerver/lib/message.py`, and drop edit history entries naming an unlisted channel, there and in `zerver/lib/message_cache.py` and `zerver/views/message_edit.py` (R4)
- [X] T053 [P] [US2] Add the listed-channels filter to both branches of `get_base_query_for_search` in `zerver/lib/narrow.py`, and refuse narrows naming an unlisted or nonexistent channel with the same error
- [X] T054 [P] [US2] Limit `check_basic_stream_access`, `get_streams_for_user`, `get_metadata_access_streams`, `get_content_access_streams` and `list_to_streams` in `zerver/lib/streams.py`, refusing channel creation, and `gather_subscriptions_helper` in `zerver/lib/subscription_info.py`
- [X] T055 [P] [US2] In `check_message` in `zerver/actions/message_send.py`, require a listed channel, judged on `forwarder_user_profile or sender`, and refuse all direct messages. Confirm in `zerver/lib/webhooks/common.py` that the refusal isn't swallowed as success
- [X] T056 [P] [US2] In `validate_attachment_request` in `zerver/lib/attachments.py`, require a message the token can read and skip the owner shortcut. Check that `do_claim_attachments` in `zerver/actions/uploads.py` therefore can't expose a private file through a listed channel
- [X] T057 [P] [US2] Resolve channel and topic links only for listed channels in `get_stream_name_map` and `get_topic_info_map` in `zerver/lib/mention.py`
- [X] T058 [US2] Require both source and destination to be listed when moving messages in `zerver/actions/message_edit.py`, and check topic deletion in `zerver/views/streams.py` (after T052 and T054)
- [X] T059 [US2] Compute `max_message_id` from listed channels only for channel-limited tokens in `get_profile_backend` in `zerver/views/users.py` and in `fetch_initial_state_data` in `zerver/lib/events.py`
- [X] T060 [US2] Add the "When channel-limited" column of contracts/scopes.md to `zerver/lib/api_token_events.py`, using `internal_data.channel_id` from T003, reducing `stream` and `subscription` events and data to listed channels, and turning a move out of the listed channels into `delete_message` for the old location (R6). Apply it in `zerver/lib/events.py` and `zerver/tornado/event_queue.py`

### Setting the limit

- [X] T061 [US2] Accept `channel_ids` on create, and `channel_ids` and `remove_channel_limit` on edit, in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`: each added channel must be accessible to the token's user (FR-018); store data-model.md `APIToken.is_channel_limited` separately from the rows so an emptied list never means "no limit" (FR-020). Test in `zerver/tests/test_api_tokens.py`, and document in `zerver/openapi/zulip.yaml` and the changelog fragment
- [X] T062 [US2] Add the channel picker to the create and edit dialogs in `web/src/settings_api_tokens.ts`, `web/templates/settings/add_api_token.hbs` and `web/templates/settings/edit_api_token.hbs`, with the note about organization-wide scopes, the warning when removing the last channel, and a separate confirmed button for removing the limit. Cover the logic in `web/tests/api_tokens_data.test.cjs`
- [X] T063 [P] [US2] Document channel limits in `starlight_help/src/content/docs/api-tokens.mdx`, and what a limited token receives in `api_docs/real-time-events.md`
- [X] T064 [US2] Review every view that has a rule for access decisions deferred to a queue worker, where the token context is gone (plan.md "Risks"). Fix any found, and extend `zerver/tests/test_api_token_channels.py` to cover it
- [X] T065 [US2] Run quickstart scenario 2 (`specs/001-api-tokens-connected-apps/quickstart.md`), and check the channel controls with the `visual-test` skill
- [X] T066 [US2] Once all tasks above pass, set `API_TOKENS_ENABLED = True` in `zproject/default_settings.py` and document it in `zproject/prod_settings_template.py`, as its own commit. Don't merge it before the security review listed in plan.md

**Checkpoint**: Both token stories are complete and safe to deploy.

---

## Phase 5: User Story 3 - Connect an app without copying a key (Priority: P1)

**Goal**: An app requests access, a signed-in user reviews it and clicks **Connect**, and the app receives its token once.

**Independent Test**: Quickstart scenario 3. The app receives a working token exactly once, and appears under **Connected apps**.

**Depends on**: User Stories 1 and 2.

### Tests for User Story 3

- [X] T067 [P] [US3] Create `zerver/tests/test_token_requests.py` for contracts/rest-api.md "app side" and "reviewer side": create, update, connect, decline, claim; every status transition in data-model.md; identical `404` for a wrong poll secret and an unknown request; no information about channels in app responses; expiry times (FR-029); a stale `version` refused with `TOKEN_REQUEST_CHANGED`; per-IP and per-organization caps; approvals counting toward the token limit; approvals voided by password change or deactivation; the setting turned off
- [X] T068 [P] [US3] Add a concurrent claim test to `zerver/transaction_tests/test_token_requests.py`, using the `ZulipTransactionTestCase` pattern, proving that exactly one of several simultaneous claims receives the secret (FR-030)
- [X] T069 [P] [US3] Create `zerver/tests/test_connect_app.py`: sign-in then return, opening changes nothing, escaped app names, unresolvable channels shown as supplied, framing headers, closed requests, and viewers who can't connect apps

### Implementation for User Story 3

- [X] T070 [US3] Create `zerver/lib/token_requests.py`: resolve requested channels for a viewer, list which requested items the viewer lacks using "Holding a scope" in data-model.md, reduce the expiry to the organization maximum, and treat requests past `expires_at` as expired on every read
- [X] T071 [US3] Create `zerver/actions/token_requests.py`: submit, update, connect, decline, claim and void, each locking the row and checking the current status. Enforce data-model.md `ConnectionRequest.app_name`, `ConnectionRequest.scopes`, `ConnectionRequest.requested_channels` and `ConnectionRequest.requested_expires_at`; increment `ConnectionRequest.version` on each update; fix `ConnectionRequest.approved_user`, `ConnectionRequest.approved_channel_ids` and `ConnectionRequest.approved_expires_at` at approval; create the token only at claim, writing the earlier events as its activity (R8)
- [X] T072 [P] [US3] Add the creation, update and claim rules from contracts/rest-api.md "Limits" to `DEFAULT_RATE_LIMITING_RULES` in `zproject/default_settings.py` and their per-IP limiters in `zerver/lib/rate_limiter.py`
- [X] T073 [US3] Add the three app-facing views to `zerver/views/token_requests.py`, and their plain Django paths under `api/v1/token_requests` in `zproject/urls.py`, with the open-request caps (FR-022, FR-023, FR-027)
- [X] T074 [US3] Add session-only `POST /json/token_requests/{id}/approve` with `action=connect` and `POST /json/token_requests/{id}/decline` to `zerver/views/token_requests.py` and `zproject/urls.py`, with the errors listed in contracts/rest-api.md. Connecting needs the same permission as creating a token, and guests are refused (FR-033). If the viewer lacks any access, answer `TOKEN_REQUEST_ACCESS_REQUIRED`
- [X] T075 [US3] Add the `/connect/{request_id}/` page: view in `zerver/views/token_requests.py` behind `zulip_login_required`, `templates/zerver/connect_app.html`, and framing headers set in Django (contracts/web-ui.md "Connect page"). Until T090, a viewer who lacks some access sees the marked items and **Decline** only
- [X] T076 [US3] Add `web/src/portico/connect-app.ts` and `web/styles/portico/connect_app.css`, registered in `web/webpack.assets.json`: submit the displayed version, reload with a notice on `TOKEN_REQUEST_CHANGED`, and show the result
- [X] T077 [US3] Void approvals not yet claimed when the token's user is deactivated or changes their password, in `zerver/actions/users.py` and `zerver/actions/user_settings.py`
- [X] T078 [US3] Extend `zerver/management/commands/process_api_tokens.py` to mark requests expired and delete requests no signed-in user acted on 30 days after they expire (R11)
- [X] T079 [US3] Send the T038 receipt email on approval, from `zerver/actions/token_requests.py`, worded for a connected app
- [X] T080 [US3] Add the **Connected apps** list with **Disconnect** to `web/src/settings_api_tokens.ts` and `web/templates/settings/api_tokens_settings.hbs`, for both the requester and the token's user. Disconnected apps leave the list at once (FR-032, FR-054)
- [X] T081 [P] [US3] Document the app-facing endpoints in `zerver/openapi/zulip.yaml` and the changelog fragment, write the developer guide `api_docs/connecting-apps.md` and link it from `api_docs/sidebar_index.md`, and write `starlight_help/src/content/docs/connect-an-app.mdx` and link it from `starlight_help/astro.config.mjs`
- [X] T082 [US3] Run quickstart scenario 3 (`specs/001-api-tokens-connected-apps/quickstart.md`), and check the connect page with the `visual-test` skill, including mobile width, dark theme, and names containing Markdown or HTML

**Checkpoint**: Apps can connect within a user's own access.

---

## Phase 6: User Story 4 - Ask an administrator to approve an app (Priority: P2)

**Goal**: A request beyond the user's access goes to an approver, and the requester never gains that access.

**Independent Test**: Quickstart scenario 4. An approver grants a private channel; the app reads only that channel, and the requester can't obtain the secret or widen its access.

**Depends on**: User Story 3.

### Tests for User Story 4

- [X] T083 [P] [US4] Extend `zerver/tests/test_token_requests.py`: ask, approve and decline by an approver; approver lacking access; required channel choice; narrowing and shortening; stale version; the second approver told who decided; one Notification Bot message per approver per request; 7-day expiry; the approver losing access or being deactivated before the claim; a submitted request can't be taken over with **Connect**
- [X] T084 [P] [US4] Create `zerver/tests/test_api_token_requester.py` trying every requester action in "Who can do what to a token" in data-model.md, asserting that none yields a secret or wider access (SC-006), that the requester's limit is the one counted (FR-011), and what happens when the requester or approver is deactivated

### Implementation for User Story 4

- [X] T085 [US4] Add asking an administrator, and approving as one, to `zerver/actions/token_requests.py` and `zerver/lib/token_requests.py`: record data-model.md `ConnectionRequest.requester` and `ConnectionRequest.submitted_snapshot` when asked, reset the expiry to 7 days, require the approver to hold all the access now (FR-035), require a channel limit for message, channel and upload scopes (FR-037), and set data-model.md `APIToken.approver` and `APIToken.requester` at claim
- [X] T086 [US4] Accept `ask_administrator` and `approve_as_administrator`, with `channel_ids` and `expires_at`, and add `GET /json/token_requests` for approvers, in `zerver/views/token_requests.py` and `zproject/urls.py`
- [X] T087 [US4] Send the Notification Bot messages for asked, approved, declined, and ended because the approver left or changed password, from `zerver/actions/token_requests.py` and `zerver/actions/api_tokens.py`. Put app names in a code span whose fence is longer than any run of backticks in them, and use gender-neutral wording (R13, FR-065)
- [X] T088 [US4] Apply the requester and administrator columns of "Who can do what to a token" in data-model.md to `zerver/lib/api_tokens.py`, `zerver/actions/api_tokens.py` and `zerver/views/api_tokens.py`: never remove the limit of an approver-backed token, and refuse a requester's rotation because no hook exists yet (T112 adds delivery). Edits by the requester appear in the activity (FR-039)
- [X] T089 [US4] When a requester is deactivated, revoke their approver-backed connections and void their unclaimed approvals, in `zerver/actions/users.py` (FR-052 default)
- [X] T090 [US4] Add the "Lacks some" and "Approver" rows of contracts/web-ui.md to `templates/zerver/connect_app.html` and `web/src/portico/connect-app.ts`, including the statement that the app acts as the approver, the channel picker, and **Approve** unavailable with its reason
- [X] T091 [US4] Add the organization **API tokens & apps** panel with the **Requests** tab in `web/src/settings_org_api_tokens.ts` and `web/templates/settings/org_api_tokens_settings.hbs`, registered in `web/src/settings_sections.ts`, `web/templates/settings_tab.hbs` and `web/templates/settings_overlay.hbs`, visible to approvers who aren't administrators
- [X] T092 [US4] Show "approved by" and hide actions the viewer lacks in `web/src/settings_api_tokens.ts` and `web/src/api_tokens_data.ts`, with tests in `web/tests/api_tokens_data.test.cjs`
- [X] T093 [P] [US4] Add "Who can approve app connections", editable by owners only, to `web/templates/settings/organization_permissions_admin.hbs`, `web/src/settings_config.ts`, `web/src/settings_org.ts` and `web/src/group_permission_settings.ts`
- [X] T094 [P] [US4] Write `starlight_help/src/content/docs/approve-app-connections.mdx`, link it from `starlight_help/astro.config.mjs`, and describe the approval states in `api_docs/connecting-apps.md`
- [X] T095 [US4] Run quickstart scenario 4 (`specs/001-api-tokens-connected-apps/quickstart.md`), and check the page and tab with the `visual-test` skill

**Checkpoint**: Requests beyond a user's access can be approved without giving the requester that access.

---

## Phase 7: User Story 5 - See and revoke everything as an administrator (Priority: P2)

**Goal**: Administrators see every token and connection, what it does, and what a departure affects.

**Independent Test**: Quickstart scenario 5. The lists, activity, audit log and retained history are correct after use, revocation and deactivation.

**Depends on**: User Story 1. Scenarios about connections also need User Stories 3 and 4.

### Tests for User Story 5

- [X] T096 [P] [US5] Create `zerver/tests/test_api_token_administration.py`: the organization list, `user_id` and `include_history`; activity pagination and who may see it; no secret or request parameter in any response; revocation by an administrator; `keep_connection_ids` honored and defaulting to revocation; the token's user told about kept connections; history kept after disconnecting (FR-058); and an action by token identified in the audit log

### Implementation for User Story 5

- [X] T097 [US5] Add `scope=organization`, `user_id` and `include_history` to `GET /tokens`, and add `GET /tokens/{id}/activity`, in `zerver/views/api_tokens.py`, `zerver/lib/api_tokens.py` and `zproject/urls.py`, for the viewers named in FR-056. Document both in `zerver/openapi/zulip.yaml` and the changelog fragment
- [X] T098 [US5] Add `keep_connection_ids` to `DELETE /users/{id}` in `zerver/views/users.py` and `do_deactivate_user` in `zerver/actions/users.py`, and notify the token's user of kept connections (FR-052). Document it in `zerver/openapi/zulip.yaml` and the changelog fragment
- [X] T099 [US5] Add the **Activity** view, with lifecycle events and sampled use, in `web/src/api_token_activity.ts` and `web/templates/settings/api_token_activity.hbs`, opened from `web/src/settings_api_tokens.ts`
- [X] T100 [US5] Add the **Tokens and apps** tab to `web/src/settings_org_api_tokens.ts` and `web/templates/settings/org_api_tokens_settings.hbs`: all columns of FR-055, filters by user, app and expiry beyond the maximum, history option, activity and revoke. If User Story 4 isn't done yet, create the panel as described in T091
- [X] T101 [P] [US5] Show administrators the user's tokens and connections, including those just stopped, in `web/src/user_profile.ts` and `web/templates/user_profile_modal.hbs` (FR-053)
- [X] T102 [P] [US5] List approver-backed connections, all preselected for revocation, in the deactivation dialog in `web/src/user_deactivation_ui.ts` and `web/templates/confirm_dialog/confirm_deactivate_user.hbs`
- [X] T103 [P] [US5] Write `starlight_help/src/content/docs/manage-api-tokens-and-apps.mdx`, link it from `starlight_help/astro.config.mjs`, and update `deactivate-or-reactivate-a-user.mdx`
- [X] T104 [US5] Run quickstart scenario 5 (`specs/001-api-tokens-connected-apps/quickstart.md`), and check the tab, activity, profile and deactivation dialog with the `visual-test` skill

**Checkpoint**: Administrators can account for every credential.

---

## Phase 8: User Story 6 - Rotate credentials automatically (Priority: P2)

**Goal**: Zulip rotates secrets on schedule and delivers them, signed, to the owner's secret store, without breaking the integration if delivery fails.

**Independent Test**: Quickstart scenario 6, against working and failing receivers.

**Depends on**: User Story 1. The connection parts of T114 and T112 need User Stories 3 and 4.

### Tests for User Story 6

- [X] T105 [P] [US6] Create `zerver/tests/test_api_token_rotation.py` using `responses` and `time_machine`: payload and signature per contracts/rotation-hook.md; the 24-hour overlap capped at expiry; retries at 2, 8, 20, 50 and 120 minutes with identical bodies; the pending secret working through retries and discarded on final failure while the old one continues; notification and a new attempt a day later; revocation canceling delivery; pause while the setting is off; manual rotation by the owner and by a requester; test deliveries containing no secret, rate limits, and the response body shown only to administrators
- [X] T106 [P] [US6] Create `zerver/tests/test_api_token_hooks.py`: address validation, redirect rules, the 10-second total limit, response truncation, TLS errors, and Smokescreen's refusal reported without a connection to the target (SC-008)

### Implementation for User Story 6

- [X] T107 [P] [US6] Add `API_TOKEN_HOOK_REDIRECT_HOSTS` (default empty) to `zproject/default_settings.py` and `zproject/prod_settings_template.py`, and the test delivery limits from contracts/rest-api.md to `DEFAULT_RATE_LIMITING_RULES`
- [X] T108 [US6] Create `zerver/lib/api_token_hooks.py`: address validation for data-model.md `APIToken.hook_url` and `ConnectionRequest.hook_url` plus the rules in contracts/rotation-hook.md, `zts_` signing secret generation, Fernet encryption with a key derived by HKDF, signing, and `APITokenHookSession` with manual redirects under one 10-second limit (R9, R10)
- [X] T109 [US6] Add automatic rotation to `zerver/actions/api_tokens.py`: start (create the pending secret and the `APITokenDelivery` row), succeed and fail, per R9 and data-model.md `APITokenSecret.state`, `APITokenDelivery.secret_encrypted`, `APITokenDelivery.previous_valid_until`, `APITokenDelivery.failed_attempts`, `APITokenDelivery.discard_on_failure` and `APITokenDelivery.end_previous`. Record results as activity only, erase the encrypted copy at the end, and notify the token's user on final failure (FR-044, FR-045)
- [X] T110 [US6] Extend `zerver/management/commands/process_api_tokens.py` to run due rotations and retries, claiming rows with `select_for_update(skip_locked=True)` and using data-model.md `APITokenDelivery.next_attempt_at` as a lease, with the HTTP request outside the transaction
- [X] T111 [US6] Accept `rotation_interval_days` and `hook_url` on create and edit in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`, enforcing data-model.md `APIToken.rotation_interval_days` and the constraint that rotation needs a hook. Set `APIToken.next_rotation_at`, replace `APIToken.signing_secret_encrypted` whenever the address changes, return `signing_secret` once, and fill in `rotation` in the token object
- [X] T112 [US6] Extend `POST /tokens/{id}/rotate` in `zerver/views/api_tokens.py` and `zerver/actions/api_tokens.py`: also deliver the owner's new secret to the hook, keeping it valid if that fails; a requester's rotation follows the automatic path and returns `delivery: "pending"` (R9)
- [X] T113 [US6] Add `POST /tokens/{id}/test_delivery` to `zerver/views/api_tokens.py` and `zproject/urls.py`, through the same code as real deliveries (FR-049)
- [X] T114 [US6] Accept rotation settings in connection requests in `zerver/views/token_requests.py` and `zerver/actions/token_requests.py`, enforcing data-model.md `ConnectionRequest.rotation_interval_days` and `ConnectionRequest.hook_url`; show the hook address on `templates/zerver/connect_app.html`; and return `signing_secret` with the claimed token. Cover in `zerver/tests/test_token_requests.py`
- [X] T115 [US6] Add rotation settings, **Send test delivery** with its result as plain text, the signing secret shown once, and rotation status to `web/src/settings_api_tokens.ts`, `web/templates/settings/add_api_token.hbs`, `web/templates/settings/edit_api_token.hbs` and `web/src/settings_org_api_tokens.ts`
- [X] T116 [P] [US6] Document the endpoints and parameters in `zerver/openapi/zulip.yaml` and the changelog fragment; write `api_docs/token-rotation.md`, with signature checking and when to answer with success, and link it from `api_docs/sidebar_index.md`; cover allowed internal addresses, redirect hosts and the no-proxy caveat in `docs/production/deployment.md`; and add rotation to `starlight_help/src/content/docs/api-tokens.mdx`
- [ ] T117 [US6] Run quickstart scenario 6 (`specs/001-api-tokens-connected-apps/quickstart.md`), check address filtering on a production-style install with Smokescreen, and check the interface with the `visual-test` skill
  - Remaining: address filtering with a real Smokescreen, which isn't available in the implementation environment. The scenario, the refusal handling (with a mocked proxy) and the interface checks are done.

**Checkpoint**: Rotation runs unattended and survives receiver outages.

---

## Phase 9: User Story 7 - Let an app's access change safely (Priority: P3)

**Goal**: Reviewers see what an app changed, and a connected app can ask for more access without getting a new secret.

**Independent Test**: Quickstart scenario 7. The token gains scopes only after its user approves, with the same secret.

**Depends on**: User Story 3; highlighting for approvers needs User Story 4.

### Tests for User Story 7

- [X] T118 [P] [US7] Create `zerver/tests/test_token_request_extension.py`: extending with the current secret; the same `401` for a wrong, missing, previous or other token and an unknown connection; additions beyond the user's access refused; the secret, expiry and user unchanged and the limit kept (FR-034); the open queue ended; updates refused once closed; and `changes_since_submitted`

### Implementation for User Story 7

- [X] T119 [US7] Compute `changes_since_submitted` from data-model.md `ConnectionRequest.submitted_snapshot` in `zerver/lib/token_requests.py`, return it from `GET /json/token_requests`, and highlight it in `web/src/settings_org_api_tokens.ts` and `templates/zerver/connect_app.html`
- [X] T120 [US7] Accept `connection_id` with HTTP Basic proof in `POST /token_requests` in `zerver/views/token_requests.py`, comparing only the current secret and accepting only `scopes` and `channels`; set data-model.md `ConnectionRequest.extends`
- [X] T121 [US7] Approve an extension in `zerver/actions/token_requests.py`: only the token's user, only within their access; add the scopes and channels to the existing token, move straight to `claimed`, write activity and the audit log, and send the Tornado notice
- [X] T122 [US7] Add the "Token's user, extension" row of contracts/web-ui.md to `templates/zerver/connect_app.html` and `web/src/portico/connect-app.ts`: existing and added access side by side, **Allow**, and the explanation when a new connection is needed
- [X] T123 [P] [US7] Document `connection_id` in `zerver/openapi/zulip.yaml` and the changelog fragment, and extending access in `api_docs/connecting-apps.md` and `starlight_help/src/content/docs/connect-an-app.mdx`
- [X] T124 [US7] Run quickstart scenario 7 (`specs/001-api-tokens-connected-apps/quickstart.md`), and check the extension and highlighting screens with the `visual-test` skill

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T125 [P] Add a `credential` field to the `user_activity` event in `zerver/decorator.py`, and count requests by credential type with a new `LoggingCountStat` in `analytics/lib/counts.py`, incremented in batches by `zerver/worker/user_activity.py`. Accept events without the field. Test in `analytics/tests/test_counts.py` and `zerver/tests/test_queue_worker.py` (FR-061, R11)
- [X] T126 [P] Create `zerver/management/commands/api_token_stats.py`, reporting tokens created per organization, approval rate, time to approve and rotation success rate, with a test in `zerver/tests/test_management_commands.py` (FR-061)
- [X] T127 [P] Add developer documentation in `docs/subsystems/api-tokens.md`, linked from `docs/subsystems/index.md`: how to choose a scope rule for a new view or event type, the queue worker limitation, and the secret states
- [X] T128 Confirm that Full access key requests make no additional queries and token authentication adds at most 2, with query-count assertions in `zerver/tests/test_api_tokens.py`
- [ ] T129 Search `/var/log/zulip/`, the nginx access log, `/emails` and a realm export for `zt_`, `zts_` and poll secrets after running all scenarios in `specs/001-api-tokens-connected-apps/quickstart.md`, including a webhook call with the token in its URL and a forced error
  - Remaining: the nginx access log, since nginx isn't available in the implementation environment. The server logs, emails and realm export are done, and a webhook URL with a token is covered by `zerver/tests/test_exception_filter.py`.
- [X] T130 Run every command in `specs/001-api-tokens-connected-apps/quickstart.md` "Automated tests", the other test modules created above, `./tools/test-backend --coverage` for the new files, `./tools/test-api` and `./tools/lint`
- [X] T131 Run the `/self-review` skill, and prepare the security review of R1–R6 and R9–R10 and the other "Items for review" in `specs/001-api-tokens-connected-apps/research.md` for a person to decide
- [X] T132 As the last, separately droppable commit, for GA only: name the existing key "Full access key" in `web/templates/settings/api_key_modal.hbs`, `web/src/settings_account.ts`, `web/templates/settings/account_settings.hbs`, `api_docs/api-keys.md` and the related `starlight_help/src/content/docs/` articles (FR-066)

---

## Requirement Coverage

| Requirements | Tasks |
|---|---|
| FR-001–FR-006 (tokens, scopes, every entry point) | T006, T016, T019, T022–T027, T033, T035 |
| FR-007, FR-019, FR-021 (events) | T021, T028–T031, T060 |
| FR-008–FR-010 (secrets, errors) | T012, T014–T018, T046, T129 |
| FR-011–FR-014 (limits, expiry, own details, editing) | T033, T034, T035, T045 |
| FR-015–FR-018, FR-020 (channel limits) | T050–T064 |
| FR-022–FR-034 (connection requests) | T067–T080, T085, T091, T118–T122 |
| FR-035–FR-039 (approver-backed) | T083–T092 |
| FR-040–FR-049 (rotation; FR-042 also by hand in US1) | T033, T046, T105–T115 |
| FR-050–FR-054 (revocation) | T035, T036, T047, T080, T089, T098, T101, T102 |
| FR-055–FR-061 (visibility, audit, measures) | T011, T033, T037, T039, T097, T099, T100, T125, T126 |
| FR-062 (settings) | T005, T009, T010, T043, T066, T093 |
| FR-063–FR-065 (email and Notification Bot) | T038, T039, T079, T087, T109 |
| FR-066 (existing keys unchanged) | T001, T016, T020, T128, T132 |
| FR-067 (documentation) | T041, T048, T063, T081, T094, T103, T116, T123 |

SC-001, SC-010 and SC-012 are measured after release, as quickstart.md says.

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─► US2 ─► T066 (tokens on by default)
                          │      │
                          │      └─► US3 ─► US4 ─► (approver-backed parts of US5, US6, US7)
                          │           └─► US7 (extension)
                          ├─► US5 (tokens only)
                          └─► US6 (tokens only)

All stories ─► Polish
```

- **US1 → US2**: the plan requires both before tokens are turned on, because a token that streams everything would break US2's promise.
- **US2 → US3**: connections carry channel lists, so limits must be enforced first.
- **US3 → US4 → US5 → US6 → US7** is the simplest order for one person. US5 and US6 can start after US1 for personal and bot tokens.

### Within Each Phase

- Tests come first and must fail; commit them with the code that makes them pass, so every commit passes.
- Migrations are strictly sequential: T008 → T009 → T011.
- In US1: declarations, then T028 → T029, T030 → T031 → T033 → T034 → T035; the panel (T044) needs T035 and T042.
- In US2: helpers before T061, and T066 last.

### Parallel Opportunities

- Foundational: T003, T004, T005 and T006 together; later T017 and T018.
- US1: the three test files; then T022, T024, T025 and T026; then T042, T043, T047 and T048.
- US2: six helper tasks, T052 to T057, each in different files.
- US5 and US6 can be built alongside US3 by different people, coordinating on `zerver/actions/api_tokens.py`, `zerver/views/api_tokens.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`.

---

## Parallel Examples

```bash
# User Story 1: scope declarations
Task: "T022 message views"
Task: "T024 users, groups, presence and profile field views"
Task: "T025 organization views"
Task: "T026 upload and thumbnail views"

# User Story 2: access helpers
Task: "T052 zerver/lib/message.py"
Task: "T053 zerver/lib/narrow.py"
Task: "T054 zerver/lib/streams.py, subscription_info.py"
Task: "T055 zerver/actions/message_send.py"
Task: "T056 zerver/lib/attachments.py"
Task: "T057 zerver/lib/mention.py"

# User Story 3: tests, then rate limits beside the library
Task: "T067 test_token_requests.py"
Task: "T068 transaction_tests/test_token_requests.py"
Task: "T069 test_connect_app.py"

# User Story 4: tests
Task: "T083 test_token_requests.py"
Task: "T084 test_api_token_requester.py"

# User Story 5: interface and help, once T097 and T098 are done
Task: "T101 user profile"
Task: "T102 deactivation dialog"
Task: "T103 help center"

# User Story 6: tests and settings
Task: "T105 test_api_token_rotation.py"
Task: "T106 test_api_token_hooks.py"
Task: "T107 server settings"

# User Story 7: documentation beside the page
Task: "T122 extension page"
Task: "T123 documentation"
```

---

## Implementation Strategy

### MVP First

1. Complete Setup, Foundational and User Story 1. **Stop and validate** with quickstart scenario 1. This is the MVP for development and review.
2. Complete User Story 2 and T066. This is the first version that may be **deployed** with tokens on.

### Incremental Delivery

Each later story can be merged and deployed separately: connecting apps (US3), administrator approval (US4), administration (US5), rotation (US6), changing access (US7). T003 and T004 are useful alone, and worth proposing upstream as separate pull requests.

### Before merging

`AGENTS.md` asks for discussion of security-sensitive code, migrations and API design. Nobody was available during specification, planning or this step, so the review items in plan.md and the spec's PRD differences D1–D14 are still open.

---

## Decisions

Made while generating this list, because nobody was available to ask:

1. **Tests are included**, for the reasons given at the top.
2. **Organized by story rather than by plan.md's 12 steps.** The order is compatible. The plan's event work (step 4) is split: queue binding and scope filtering in US1, channel filtering in US2.
3. **Tokens are turned on at the end of US2**, not US1, following the plan's rule. Development and test environments have them on from the start.
4. **Parameters arrive with the story that enforces them.** Until then a parameter isn't accepted: `channel_ids` in US2, rotation settings (including on connection requests) in US6. No setting is ever stored without taking effect.
5. **Updating a pending request is in US3**, because US3's scenario 4 depends on it. US7 keeps change highlighting and extensions.
6. **Revocation on deactivation and password change, use sampling and the worker are in US1**, since they must exist before tokens are turned on. Their administrator views are in US5.
7. **Deactivating a requester revokes by default in US4**; the choice to keep connections is in US5.
8. **Extra test files** beyond the six in quickstart.md keep parallel work out of shared files. T130 runs them all, including `zerver/transaction_tests/`.
9. **The settings panel is hidden when the server has tokens turned off.** The design documents don't cover this.

## Notes

- A field citation such as "data-model.md `APIToken.name`" means the constraint is defined there and must not be restated differently in code or docs.
- Write commit messages with the `/commit-message` skill; one task is often one commit, but tests and code go together.
- Stop at any checkpoint to validate the story by itself.
