---

description: "Task list for implementing Channel Feeds"
---

# Tasks: Channel Feeds

**Input**: Design documents from `/specs/001-channel-feeds/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The specification does not ask for test-first development, but the plan's Constitution Check takes its gates from `AGENTS.md` ("Server changes come with tests; ~98% coverage kept"), the plan names the test modules, and the contracts list cases that "each need a test". Test tasks are listed before the implementation they cover and land in the **same commit** as that implementation (see Notes).

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Zulip's existing layout, as fixed in plan.md "Project Structure": Django
backend in `zerver/`, settings in `zproject/`, web app in `web/`, deployment
in `puppet/`, help center in `starlight_help/src/content/docs/`. All paths
are relative to the repository root.

References used in task descriptions: `R-n` is a section of research.md,
`D-n` a decision in spec.md, `P-n` a planning choice in research.md, `FR-n`
and `SC-n` are in spec.md, and "`Entity.field` (data-model.md)" is the
canonical definition of that field in data-model.md.

## Before starting

`AGENTS.md` ("When to Pause and Discuss") applies to this feature: it is
security-sensitive, adds migrations, touches several subsystems, and adds
API. Nobody was available to confirm the spec's D-1 to D-11 or the plan's
P-1 to P-9, so the tasks implement them as written. plan.md "Constitution
Check" lists the six points a maintainer should review; a maintainer should
see them before Phase 2 is merged. Tasks marked **Verify first** start from a
point that research.md records as **Unverified**.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Server settings, the credentials secret and the Feed Bot (plan.md delivery step 2)

- [X] T001 Confirm the development environment is provisioned (`./tools/provision` if a tool reports it outdated) and record a passing baseline of `./tools/test-backend zerver.tests.test_message_fetch zerver.tests.test_events zerver.tests.test_openapi zerver.tests.test_import_export zerver.tests.test_realm` and `./tools/test-js-with-node`; read `.claude/rules/`, `docs/subsystems/schema-migrations.md`, `docs/processes/api-design.md` and `docs/documentation/helpcenter.md` before changing code
- [X] T002 [P] Add `CHANNEL_FEEDS_ENABLED`, `CHANNEL_FEEDS_COMPANY_NETWORK_ENABLED`, `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES`, `MAX_CHANNEL_FEEDS_PER_REALM` and `FEED_BOT` with the defaults in data-model.md "Server settings and secrets" to `zproject/default_settings.py`, and document the operator-facing ones in `zproject/prod_settings_template.py` (FR-010, FR-034, FR-035, FR-062)
- [X] T003 Add the `channel_feed_credentials_key` secret (a Fernet key): generate it in `scripts/setup/generate_secrets.py`, read it in `zproject/computed_settings.py`, and cover generation in the existing tests for that script if any exist (FR-063, R-8)
- [X] T004 Add the Feed Bot as a system bot: `FEED_BOT` in `INTERNAL_BOTS` and `CROSS_REALM_BOT_EMAILS` in `zproject/computed_settings.py`, plus a data migration in `zerver/migrations/` (after `0818`) that creates it on existing servers. **Verify first** (R-1): how `zerver/lib/server_initialization.py` creates system bots and how earlier system bots were added on upgrade; that the bot appears in `cross_realm_bots` in `/register`; and that `access_stream_for_send_message` in `zerver/lib/streams.py` lets it post to a private channel without a subscription (FR-005, FR-021). Add tests for these three facts in `zerver/tests/test_channel_feeds.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Organization settings and the data model that every story reads or writes (plan.md delivery steps 3 and 4)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Add the group permission setting `Realm.can_add_channel_feeds_group` (data-model.md) in `zerver/models/realms.py`, declared like `can_create_bots_group`, with the two-step migration for a new group setting in `zerver/migrations/`, `PATCH /realm` support in `zerver/views/realm.py`, `realm_can_add_channel_feeds_group` in `zerver/lib/events.py`, the OpenAPI entries in `zerver/openapi/zulip.yaml`, an API changelog file from `tools/create-api-changelog` in `api_docs/unmerged.d/`, and tests in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` (default Members; cannot be set to a group that includes guests; owners and administrators only) (FR-061)
- [X] T006 Add `Realm.enable_signed_feed_links` (data-model.md) in `zerver/models/realms.py` and `Realm.property_types`, with its migration in `zerver/migrations/`, `PATCH /realm` support in `zerver/views/realm.py`, the OpenAPI and changelog entries in `zerver/openapi/zulip.yaml` and `api_docs/unmerged.d/`, and tests in `zerver/tests/test_realm.py` and `zerver/tests/test_events.py` (FR-055, D-10)
- [X] T007 Add the read-only `/register` fields `server_channel_feeds_enabled`, `realm_channel_feeds_company_network_available` (setting on **and** `realm.plan_type == Realm.PLAN_TYPE_SELF_HOSTED`, R-10) and `max_channel_feeds_per_realm` in `zerver/lib/events.py`, documented in `zerver/openapi/zulip.yaml`, with tests in `zerver/tests/test_events.py` and `zerver/tests/test_home.py` if it lists page parameters (contracts/rest-api.md "Organization settings")
- [X] T008 Add the new `realm_*`, `server_*` and `max_channel_feeds_per_realm` fields from T005–T007 to the schema in `web/src/state_data.ts` and to the fixtures used by `web/tests/` (for example `web/tests/lib/example_realm.cjs` if that is where realm fixtures live)
- [X] T009 Create `ChannelFeed` in `zerver/models/channel_feeds.py` and export it from `zerver/models/__init__.py`, with every field as defined in data-model.md: `ChannelFeed.realm`, `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.stream`, `ChannelFeed.topic_template`, `ChannelFeed.interval_minutes`, `ChannelFeed.auth_type`, `ChannelFeed.encrypted_credentials`, `ChannelFeed.needs_credentials`, `ChannelFeed.is_company_network`, `ChannelFeed.company_network_host`, `ChannelFeed.paused`, `ChannelFeed.pause_reason`, `ChannelFeed.creator`, `ChannelFeed.date_created`, `ChannelFeed.initialized`, `ChannelFeed.next_fetch_at`, `ChannelFeed.last_fetch_at`, `ChannelFeed.last_fetch_status`, `ChannelFeed.last_http_status`, `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_at`, `ChannelFeed.failure_notice_message_id`, `ChannelFeed.moved_to_host`, `ChannelFeed.etag`, `ChannelFeed.last_modified`; and the indexes and check constraints under data-model.md "Indexes and constraints"
- [X] T010 Create `ChannelFeedItem` in `zerver/models/channel_feeds.py` with `ChannelFeedItem.feed`, `ChannelFeedItem.item_key`, `ChannelFeedItem.message_id` and `ChannelFeedItem.first_seen` and the unique constraint, all as defined in data-model.md (SC-003)
- [X] T011 Create `UserFeedLinkSecret` in `zerver/models/channel_feeds.py` with `UserFeedLinkSecret.user_profile`, `UserFeedLinkSecret.secret`, `UserFeedLinkSecret.generation` and `UserFeedLinkSecret.date_updated` as defined in data-model.md; make sure it is not cached with or serialised from `UserProfile` (FR-042)
- [X] T012 Generate the schema migration for T009–T011 in `zerver/migrations/` (numbered after the migrations from T004–T006), check it against `docs/subsystems/schema-migrations.md`, and add model-level tests for the three check constraints and the `ChannelFeedItem` unique constraint in `zerver/tests/test_channel_feeds.py`
- [X] T013 Register the new tables for organization export and import: `ChannelFeed` and `ChannelFeedItem` in `zerver/lib/export.py` with `ChannelFeed.encrypted_credentials` (data-model.md) excluded, `UserFeedLinkSecret` in `NON_EXPORTED_TABLES`; in `zerver/lib/import_realm.py`, pause feeds that had authentication with `ChannelFeed.needs_credentials` and `ChannelFeed.pause_reason` `NEEDS_CREDENTIALS` (data-model.md) and clear `ChannelFeed.is_company_network` / `ChannelFeed.company_network_host`; tests in `zerver/tests/test_import_export.py` asserting no credential bytes and no link secret in the export (FR-029, FR-042, R-18)

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Add a feed to a channel topic (Priority: P1) 🎯 MVP

**Goal**: A permitted user previews a feed address, saves it for a channel topic, sees the three newest items posted by the Feed Bot, and from then on only new items on the chosen interval.

**Independent Test**: Point a feed at a test feed address, preview it, save it, publish a new item at the source, and confirm it appears once as a message in the chosen topic within one polling interval (quickstart.md scenario 1).

### Tests for User Story 1

> Outbound HTTP is mocked with `responses`; no test contacts a real host.

- [X] T014 [P] [US1] Tests for the destination policy in `zerver/tests/test_channel_feed_destination.py`: every always-refused class in R-2 (loopback, link-local, both metadata addresses, unspecified, multicast, IPv4-mapped forms, the server's own interface addresses, `EXTERNAL_HOST` and realm hosts) and "globally routable only" for public feeds on the direct transport (FR-022, FR-036, SC-010)
- [X] T015 [US1] Tests for `fetch_feed_url` in `zerver/tests/test_channel_feed_fetch.py`: proxy and direct transports; the direct transport connects to the checked address (IPv4, IPv6, several A records, a name whose answer changes between lookups); at most 5 redirects with the policy applied to each hop; non-`http(s)` redirect targets refused; credentials dropped when scheme, host or port changes; overall 10-second deadline; 2 MB decompressed cap; `If-None-Match` / `If-Modified-Since` sent and 304 handled; logs contain the host and cause only (FR-011, FR-012, FR-017, FR-031, FR-033)
- [X] T016 [US1] Tests for parsing in `zerver/tests/test_channel_feed_fetch.py`: RSS 0.9x/2.0, Atom 1.0, JSON Feed 1.0/1.1; item key from `guid`/`id`, else link, else title plus date; entity-expansion, external-entity, deeply nested and too-many-element documents rejected without any further fetch; non-feed input reported as "not a feed" (FR-002, FR-017, spec Edge Cases)
- [X] T017 [US1] Tests for rendering in `zerver/tests/test_channel_feed_fetch.py`: PRD Appendix B layout; summary truncated at 1,000 characters; titles, authors, summaries and feed titles containing `@**all**`, user and group mentions, `/poll`, fences, channel links and `javascript:` links render as plain text with no mention, wildcard or widget in the rendering result; the fallback to fully escaped text when the rendering-result check trips; topic template cleanup, truncation and fallback to the feed name (FR-014, FR-015, spec Edge Cases)
- [X] T018 [P] [US1] Tests for credentials in `zerver/tests/test_channel_feed_credentials.py`: encrypt/decrypt round trip; missing key refuses with an explanation; wrong key reports "credentials unavailable"; header-name deny list and CR/LF refusal in names and values (FR-009, FR-030)
- [X] T019 [US1] API and permission tests for `POST /channel_feeds/preview`, `POST /channel_feeds` and `GET /channels/{stream_id}/feeds` in `zerver/tests/test_channel_feeds.py`, covering the matrix in contracts/rest-api.md "Permission checks that tests must cover" (roles; channel types; another organization's channel; server switch off), the errors listed for create, the preview error shape (`http_status`, inert `body_excerpt` of at most 2,000 characters), the per-user preview rate limit, the feed limit, plan eligibility, `url` present only for creator, owners and administrators, and that no response contains any credential field (FR-001, FR-003, FR-004, FR-006, FR-007, FR-010, FR-029, FR-033, FR-064)
- [X] T020 [US1] Event tests for `channel_feed` `add` in `zerver/tests/test_events.py`: schema check, recipients limited to users with content access to the channel, and the two payload variants (FR-028, contracts/events.md)
- [X] T021 [US1] Worker and scheduler tests in `zerver/tests/test_channel_feed_worker.py`: first fetch posts exactly the three newest items and records the rest as seen; later fetches post only unseen items; a changed title is not reposted; 25 new items give 10 messages plus one "and 15 more" with all 25 recorded; record-then-send leaves an item recorded when sending fails; messages are sent by the Feed Bot into a private channel; the scheduler selects only due, unpaused feeds, advances `next_fetch_at` in the same transaction, and enqueues nothing when `CHANNEL_FEEDS_ENABLED` is false (FR-008, FR-011, FR-016, FR-021, FR-062, SC-003)
- [X] T022 [P] [US1] Node tests for feed data, API calls and `channel_feed` event handling in `web/tests/channel_feeds.test.cjs`, and the dispatch case in `web/tests/dispatch.test.cjs` with its fixture in `web/tests/lib/events.cjs`

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement the destination policy in `zerver/lib/channel_feeds/destination.py` (creating the `zerver/lib/channel_feeds/` package): the always-refused list and the public-feed rule from R-2, decided on resolved addresses (FR-022, FR-036)
- [X] T024 [P] [US1] Implement feed parsing in `zerver/lib/channel_feeds/parse.py` on `defusedxml.ElementTree` and `orjson`, with nesting-depth and element-count limits and the item key defined by `ChannelFeedItem.item_key` (data-model.md) (FR-002, FR-017, R-3)
- [X] T025 [P] [US1] Implement item rendering in `zerver/lib/channel_feeds/render.py`: message content with `ZulipMarkdownConverter` from `zerver/lib/markdown/from_html.py`, the single escaping function for all feed text, `http`/`https`-only links, the rendering-result check with plain-text fallback, and topic construction from `ChannelFeed.topic_template` (data-model.md) (FR-014, FR-015, R-4)
- [X] T026 [P] [US1] Implement credential handling in `zerver/lib/channel_feeds/credentials.py`: Fernet encryption of the JSON object stored in `ChannelFeed.encrypted_credentials` (data-model.md) with `channel_feed_credentials_key`, decryption that reports "credentials unavailable", and header-name and value validation (FR-009, FR-029, FR-030, R-8)
- [X] T027 [US1] Implement `fetch_feed_url` in `zerver/lib/channel_feeds/fetch.py` with both transports from R-2 (`OutgoingSession(role="channel_feed")` through the proxy; a `requests` adapter that connects to the checked address when there is no proxy), manual redirects, credential dropping across sites, the overall deadline, the size cap, and cache validators from `ChannelFeed.etag` and `ChannelFeed.last_modified` (data-model.md). **Verify first** (R-2): the urllib3 hook that connects to a pre-checked address while keeping the `Host` header and TLS server name. Depends on T023, T026
- [X] T028 [US1] Implement feed permissions and validation in `zerver/lib/channel_feeds/access.py`: "may add" (member of `Realm.can_add_channel_feeds_group` (data-model.md), `user_has_content_access`, `access_stream_for_send_message`), "may view", "sees full address", plan eligibility (R-9, P-1), `MAX_CHANNEL_FEEDS_PER_REALM`, the server switch, and the one validation function described under data-model.md "Validation rules" for `ChannelFeed.name`, `ChannelFeed.url`, `ChannelFeed.interval_minutes` and `ChannelFeed.auth_type` (data-model.md), to be reused by update and import (FR-001, FR-003, FR-004, FR-010, FR-023, FR-033, FR-064)
- [X] T029 [US1] Add the `channel_feed` event (`add`, `update`, `remove`) to `zerver/lib/event_types.py` and `zerver/lib/event_schema.py` and document it under `/get-events` in `zerver/openapi/zulip.yaml`; add the feed-object serialiser with its two variants (with and without `url`) and the recipient computation. **Verify first** (R-14): whether `zerver/lib/streams.py` already has a helper returning the user IDs with *content* access to a channel; write one next to `can_access_stream_metadata_user_ids` if not (FR-028, FR-033, contracts/events.md)
- [X] T030 [US1] Implement `do_create_channel_feed` in `zerver/actions/channel_feeds.py`: create the row with `ChannelFeed.creator`, `ChannelFeed.initialized` false and a spread `ChannelFeed.next_fetch_at` (data-model.md), write `AuditLogEventType.CHANNEL_FEED_CREATED` (new value in `zerver/models/realm_audit_logs.py`; `extra_data` per data-model.md "Changed: `AuditLogEventType`"), send the `add` event and queue the first fetch (FR-008, FR-068). Depends on T028, T029
- [X] T031 [US1] Add the `channel_feed_preview_by_user` rule to `RATE_LIMITING_RULES` in `zproject/default_settings.py` and apply it with `rate_limit_user` from `zerver/lib/rate_limiter.py` (FR-010, R-15)
- [X] T032 [US1] Implement `POST /channel_feeds/preview`, `POST /channel_feeds` and `GET /channels/{stream_id}/feeds` as `@typed_endpoint` views in `zerver/views/channel_feeds.py`, routed in `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml` with an API changelog file in `api_docs/unmerged.d/` (see `.claude/rules/api-changelog.md`); preview runs `fetch_feed_url` synchronously (P-7) and applies the body-excerpt rule of FR-007 (FR-006, FR-065, contracts/rest-api.md). Depends on T027, T030, T031
- [X] T033 [US1] Implement the queue worker in `zerver/worker/channel_feed_fetches.py` (queue `channel_feed_fetches`, shardable like `USER_ACTIVITY_SHARDS` in `zproject/computed_settings.py`): fetch, parse, first-fetch rule, insert `ChannelFeedItem` then send with `internal_send_stream_message` then store `ChannelFeedItem.message_id` (data-model.md), the 10-message cap with "and N more", and the success-side updates to `ChannelFeed.last_fetch_at`, `ChannelFeed.last_fetch_status` and `ChannelFeed.last_http_status` (data-model.md); discard events when the server switch is off (FR-008, FR-016, FR-062, R-5, R-6)
- [X] T034 [US1] Implement the scheduler command `zerver/management/commands/enqueue_channel_feed_fetches.py` (with `--once`), using `select_for_update(skip_locked=True)` on the `(paused, next_fetch_at)` index; run it in development from `tools/run-dev` and in production from `puppet/zulip/templates/supervisor/zulip-once.conf.template.erb`, with the matching entries in `scripts/restart-server`, `scripts/stop-server`, `puppet/zulip/templates/logrotate/zulip.template.erb` and the management-command logging block in `zproject/computed_settings.py` (FR-011, R-5)
- [X] T035 [US1] Add the `LoggingCountStat` for items posted per day in `analytics/lib/counts.py`, following `invites_sent::day`, incremented by the worker, with a test in `analytics/tests/test_counts.py` (FR-069, R-17)
- [X] T036 [P] [US1] Implement feed data, API calls and `channel_feed` event handling in `web/src/channel_feeds.ts`, and dispatch the event from `web/src/server_events_dispatch.js`
- [X] T037 [US1] Implement the add-feed form in `web/src/channel_feeds_ui.ts` with templates under `web/templates/` and styles under `web/styles/`, using `dialog_widget.ts`: address, name, channel picker limited to channels the user can access and post in, topic, interval, authentication, Preview (three items rendered as messages; error status and excerpt as inert text), and the note on who can see the address (FR-003, FR-004, FR-007, FR-033). Follow `.claude/rules/frontend.md` and `.claude/rules/css.md`
- [X] T038 [US1] Add the **Add feed** entry to the channel menu in `web/src/stream_popover.ts` and its template under `web/templates/popovers/`, shown only when `server_channel_feeds_enabled` is true and the user may add feeds (FR-001, FR-062)
- [X] T039 [P] [US1] Write the help center page `starlight_help/src/content/docs/channel-feeds.mdx` (adding a feed, preview, authentication, what gets posted) and register it wherever help pages are listed (for example `starlight_help/astro.config.mjs`), following `docs/documentation/helpcenter.md` (FR-067)
- [X] T040 [US1] Check the add-feed form and menu entry with the `visual-test` skill against `.claude/rules/ui-testing.md` (themes, narrow widths, long names and hosts, a translated language, empty/loading/error states) and run quickstart.md scenario 1

**Checkpoint**: At this point, User Story 1 should be fully functional and testable independently

---

## Phase 4: User Story 2 - Feeds keep running and report their own health (Priority: P1)

**Goal**: A feed keeps posting whatever happens to its creator; a failing feed posts one notice after three failures and pauses after seven days.

**Independent Test**: Create a feed, deactivate its creator, and confirm new items still arrive. Make the source return errors and confirm a single notice appears after the third consecutive failure and that the feed pauses after seven days of failure (quickstart.md scenario 2).

### Tests for User Story 2

- [X] T041 [US2] Health tests in `zerver/tests/test_channel_feed_worker.py`: each failure cause maps to its `ChannelFeed.last_fetch_status` value (data-model.md); exactly one notice on the third consecutive failure and none on later ones; the notice has status or error only, with a body excerpt of at most 500 characters in a code block only for feeds with no authentication that are not company-network feeds, and never more of the address than the host; pause and notice edit once failures have lasted 7 days; recovery resets counters and a later run posts a new notice; 304 counts as success; "Feed Bot cannot post" counts as a failure with no notice attempted; undecryptable credentials give `CREDENTIALS_UNAVAILABLE` (FR-018, FR-019, FR-033, SC-005)
- [X] T042 [US2] Redirect-adoption tests in `zerver/tests/test_channel_feed_worker.py`: a permanent redirect to the same scheme, host and port updates the stored address and reposts nothing; one to another site, or from `https` to `http`, leaves the address unchanged and sets `ChannelFeed.moved_to_host` (data-model.md) (FR-013, D-6)
- [X] T043 [US2] Tests in `zerver/tests/test_channel_feeds.py` that a feed keeps posting and still reports its creator after the creator is deactivated, changes role, or unsubscribes, and that archiving a channel pauses its feeds while unarchiving does not resume them (FR-020, SC-004, spec Edge Cases)

### Implementation for User Story 2

- [X] T044 [US2] Implement failure tracking in `zerver/worker/channel_feed_fetches.py` using `ChannelFeed.consecutive_failures`, `ChannelFeed.first_failure_at`, `ChannelFeed.last_fetch_status`, `ChannelFeed.last_http_status` and `ChannelFeed.failure_notice_message_id` (data-model.md) and the state transitions in data-model.md: post one notice on the third failure, edit it with `do_update_message` and pause with `ChannelFeed.pause_reason` `FAILING` after 7 days, reset on success (FR-018, R-7)
- [X] T045 [US2] Build the notice text in `zerver/lib/channel_feeds/render.py` with the FR-019 excerpt rule and host-only addresses (FR-019, FR-033, D-5)
- [X] T046 [US2] Handle permanent redirects in `zerver/lib/channel_feeds/fetch.py` and `zerver/worker/channel_feed_fetches.py`: return the final permanent target from the fetch; adopt it into `ChannelFeed.url` only for the same site without an encryption downgrade; otherwise set `ChannelFeed.moved_to_host` (data-model.md) (FR-013)
- [X] T047 [US2] Send a `channel_feed` `update` event from `zerver/worker/channel_feed_fetches.py` when `last_fetch_status`, `paused` or `moved_to_host` changes, and not on every successful fetch (contracts/events.md), with a case in `zerver/tests/test_events.py`
- [X] T048 [US2] Pause a channel's feeds with `ChannelFeed.pause_reason` `CHANNEL_ARCHIVED` (data-model.md) in `do_deactivate_stream` in `zerver/actions/streams.py` (R-7)
- [X] T049 [US2] Prune `ChannelFeedItem` rows older than a retention period only when the item is absent from the current feed document, in `zerver/worker/channel_feed_fetches.py`, as constrained under `ChannelFeedItem` in data-model.md, with a test in `zerver/tests/test_channel_feed_worker.py` that a still-listed item is never pruned (SC-003)
- [X] T050 [US2] Add the `LoggingCountStat` for fetch failures per day with the cause as subgroup in `analytics/lib/counts.py`, with a test in `analytics/tests/test_counts.py` that no address, content or credential is recorded (FR-069)
- [ ] T051 [US2] Run quickstart.md scenario 2 against the development server

**Checkpoint**: At this point, User Stories 1 AND 2 should both work independently

---

## Phase 5: User Story 3 - Follow a Zulip view in a feed reader (Priority: P1)

**Goal**: Any view a user can open has a feed link that returns its 50 newest messages as Atom or JSON Feed, showing exactly what that user can see at request time; web-public channels and topics also have a public link.

**Independent Test**: Copy the feed link for a topic, load it without being logged in, and confirm it returns the newest messages. Remove the user from the channel and confirm the same link still loads without an error but contains no messages from that channel (quickstart.md scenario 3).

### Tests for User Story 3

- [X] T052 [US3] Tests for view parsing, canonicalisation and signatures in `zerver/tests/test_feed_links.py`: every view kind in contracts/feed-links.md; the same signature for `.atom` and `.json` and for a renamed channel slug; a different signature for any change of user, view or secret (FR-041, FR-043)
- [X] T053 [US3] Tests for `POST /feed_links` and `POST /users/me/feed_links/reset` in `zerver/tests/test_feed_links.py`: links only for views the caller can open now; bots refused (P-9); `public_url` only for web-public channels and topics; no `url` when signed links are off; reset invalidates old links at once, writes an audit record, sends no event; the secret appears in no response, `/register` payload or `UserProfile` serialisation (FR-042, FR-047, FR-050, FR-055, FR-068)
- [X] T054 [US3] Access tests for `GET /feed/…` in `zerver/tests/test_feed_links.py`, one per item under "What must not happen" in contracts/feed-links.md: for every view kind the response equals what `GET /messages` gives that user for the same view; after unsubscribe from a private channel, guest removed, channel made private, channel archived, protected history, user deactivated, organization deactivated, secret reset and signed links off; identical status, headers and body for wrong signature, unknown user, deactivated user and only one of `u`/`sig`; valid empty 200 feed for views that no longer exist; public links only for content that is web-public now and only while logged-out access is on; no cookie set and no session accepted; server switch off gives the uniform 404 (FR-043 – FR-046, FR-050, FR-054, FR-062, SC-006, SC-008)
- [X] T055 [US3] Format and content tests in `zerver/tests/test_feed_links.py`: Atom 1.0 and JSON Feed 1.1 are well formed and carry the per-message elements in contracts/feed-links.md; 50 newest, newest first; no email addresses; uploaded-file links unchanged and not signed; relative URLs made absolute; a moved or renamed topic is followed through the `with` term (FR-046, FR-048, P-5)
- [X] T056 [US3] Stored-copy, header and rate-limit tests in `zerver/tests/test_feed_links.py`: two users' `is/mentioned`, `is/starred` and direct-message links requested back to back never share a copy; an edit or deletion changes the `ETag`; `If-None-Match` gives 304 only after the access-checked query; the response headers in contracts/feed-links.md; 429 with `Retry-After` per address and per link; the signature appears in no log record captured with `assertLogs` (FR-049, FR-051 – FR-053, FR-070, SC-007)
- [X] T057 [P] [US3] Node tests for building the request for the current view, the warning, and the public-link offer in `web/tests/feed_links.test.cjs`

### Implementation for User Story 3

- [X] T058 [US3] Prep commit with no behaviour change: extract the shared part of `get_messages_backend` in `zerver/views/message_fetch.py` into a function the feed view can call; `./tools/test-backend zerver.tests.test_message_fetch` must pass with the tests unchanged (R-12, plan.md delivery step 1)
- [X] T059 [US3] Implement view-path parsing (same logic as `parse_narrow_url` in `zerver/lib/url_decoding.py`), the canonical view, and the `v1` HMAC-SHA-256 signature in `zerver/lib/feed_links.py`, with get-or-create of the row whose `UserFeedLinkSecret.secret` and `UserFeedLinkSecret.generation` are defined in data-model.md (FR-041 – FR-043, R-11)
- [X] T060 [US3] Implement `do_reset_feed_links` in `zerver/actions/channel_feeds.py`: replace `UserFeedLinkSecret.secret`, increment `UserFeedLinkSecret.generation`, set `UserFeedLinkSecret.date_updated` (data-model.md), and write `AuditLogEventType.USER_FEED_LINKS_RESET` (new value in `zerver/models/realm_audit_logs.py`) (FR-047, FR-068)
- [X] T061 [US3] Implement `POST /feed_links` and `POST /users/me/feed_links/reset` in `zerver/views/feed_links.py`, routed in `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml` with an API changelog file in `api_docs/unmerged.d/` (FR-042, FR-047, FR-065, contracts/rest-api.md)
- [X] T062 [US3] Add the `feed_link_by_ip` and `feed_link_by_link` rules to `RATE_LIMITING_RULES` in `zproject/default_settings.py` and a `RateLimitedObject` subclass keyed on user and canonical view in `zerver/lib/rate_limiter.py` (FR-053, R-15)
- [X] T063 [US3] Implement Atom 1.0 output with an XML writer and JSON Feed 1.1 output with `orjson` in `zerver/lib/feed_links.py`, from the app's own message serialisation for that user (FR-048, R-12)
- [X] T064 [US3] Implement `GET /feed/<view path>.atom|.json` in `zerver/views/feed_links.py`, routed in `zproject/urls.py` outside `/api/v1` and `/json`, following "Order of processing" in contracts/feed-links.md step by step: the uniform 404 with an always-computed HMAC and `constant_time_compare`, `Realm.enable_signed_feed_links` (data-model.md), the access-checked fetch through the function from T058 as the link's user, the public variant as a spectator query, and a valid empty feed for any error after authentication (FR-043 – FR-045, FR-050, FR-054, FR-055, FR-062). Depends on T058, T059, T062, T063
- [X] T065 [US3] Add stored copies to `zerver/views/feed_links.py` and `zerver/lib/feed_links.py`: fingerprint of the ordered message IDs and last-edit times as `ETag` and cache key, memcached through `zerver/lib/cache.py` with 5-minute expiry, keys including user, `UserFeedLinkSecret.generation` (data-model.md), canonical view and format (realm, view and format for public links), `If-None-Match` handling, and the response headers in contracts/feed-links.md (FR-049, FR-051, FR-052, R-13, P-4)
- [X] T066 [US3] Add the `LoggingCountStat` for feed-link requests per day with `reused`/`rendered` as subgroup in `analytics/lib/counts.py`, with a test in `analytics/tests/test_counts.py` (FR-069)
- [X] T067 [US3] Keep signatures out of logs: add `location /feed/` with an access-log format built from `$uri` in `puppet/zulip/files/nginx/zulip-include-frontend/app`, scrub `sig` from error reports in `zproject/sentry.py`, and make sure the view never logs `request.get_full_path()`. **Verify first** (R-16): where Sentry request data is scrubbed and whether the development proxy in `tools/run-dev` logs query strings (FR-070)
- [X] T068 [P] [US3] Implement **Copy feed link** in `web/src/feed_links.ts`: call `POST /json/feed_links` for the current view, show the "anyone who has the link can read this view" warning for views that are not web-public, offer the public link when returned, and copy to the clipboard (FR-040, FR-050, FR-054)
- [X] T069 [US3] Add the **Copy feed link** entry to the view menus in `web/src/stream_popover.ts`, `web/src/topic_popover.ts`, `web/src/left_sidebar_navigation_area_popovers.ts` and `web/src/message_view_header.ts` with their templates under `web/templates/`, hidden when `server_channel_feeds_enabled` is false. **Verify first** (R-19): which menu the app treats as the view menu for direct-message conversations and searches; if none exists, use the placement plan.md names (`message_view_header.ts`) and record it as an open UX question in the pull request description instead of deciding silently (FR-040, FR-062)
- [X] T070 [US3] Add **Reset my feed links** with a confirmation to `web/src/settings_account.ts` and `web/templates/settings/account_settings.hbs` (FR-047)
- [X] T071 [P] [US3] Write the help center page `starlight_help/src/content/docs/feed-links.mdx` (copying a link, who can read it, public links, resetting) and register it with the other help pages (FR-067)
- [X] T072 [US3] Check the menu entries, warning and reset control with the `visual-test` skill against `.claude/rules/ui-testing.md` and run quickstart.md scenario 3, including the search of `var/log/` for `sig=`

**Checkpoint**: At this point, User Stories 1, 2 AND 3 should all work independently

---

## Phase 6: User Story 4 - Maintain a feed you live with (Priority: P2)

**Goal**: Anyone who may post in a feed's channel can see its feeds and pause, resume, rename, retarget or delete them without anything being reposted; administrators can manage every feed in the organization.

**Independent Test**: As a channel subscriber who did not create a feed, pause it, change its topic and address, resume it, and confirm no item is reposted (quickstart.md scenario 4).

### Tests for User Story 4

- [X] T073 [US4] API and permission tests for `PATCH /channel_feeds/{feed_id}`, `DELETE /channel_feeds/{feed_id}`, `GET /channel_feeds` and preview with `feed_id` in `zerver/tests/test_channel_feeds.py`: the matrix in contracts/rest-api.md; the per-field rules in the `PATCH` table; a request with any field the caller may not change refused as a whole; a creator who lost channel access refused; a move to a channel the caller cannot post in or access refused; a feed the caller cannot view indistinguishable from a missing one; a feed in another organization addressed by ID; changing `url` without credentials returns `auth_type: "none"` and `credentials_removed: true` and clears the validators; changing address or channel keeps `ChannelFeedItem` rows so nothing is reposted; preview with `feed_id` omits `body_excerpt` when saved credentials were used; audit rows name changed fields and the host only (FR-007, FR-024 – FR-027, FR-032, FR-068, SC-003)
- [X] T074 [US4] Event tests in `zerver/tests/test_events.py` for `update` and `remove`, and for a move between channels (`remove` to users with access only to the old channel, `add` to users with access only to the new one, `update` to users with both), each in both payload variants (FR-028, contracts/events.md)
- [X] T075 [P] [US4] Node tests for the feeds panel, edit form and organization list in `web/tests/channel_feeds_ui.test.cjs`, including that edit controls are absent for users who may not maintain the feed and that the full address is never rendered from a host-only payload

### Implementation for User Story 4

- [X] T076 [US4] Add "may maintain" (owner or administrator; or non-guest, subscribed and allowed to post) and "may change address, channel or authentication" to `zerver/lib/channel_feeds/access.py`, reusing the T028 checks for a destination channel (FR-024, FR-025, D-2, D-3)
- [X] T077 [US4] Implement `do_update_channel_feed` and `do_delete_channel_feed` in `zerver/actions/channel_feeds.py`: the T028 validation function; on a `ChannelFeed.url` change without new credentials clear `ChannelFeed.encrypted_credentials`, set `ChannelFeed.auth_type` to `NONE`, and clear `ChannelFeed.etag`, `ChannelFeed.last_modified` and `ChannelFeed.moved_to_host` (data-model.md "Validation rules"); pause with `ChannelFeed.pause_reason` `MANUAL`; resume only as allowed by the state transitions in data-model.md and clear the failure counters; clear `ChannelFeed.needs_credentials` when credentials are entered; write `CHANNEL_FEED_UPDATED` / `CHANNEL_FEED_DELETED` (new values in `zerver/models/realm_audit_logs.py`); send the events from T029 including the move case (FR-026, FR-027, FR-032, FR-068)
- [X] T078 [US4] Implement `PATCH /channel_feeds/{feed_id}`, `DELETE /channel_feeds/{feed_id}`, `GET /channel_feeds` and the `feed_id` parameter of preview in `zerver/views/channel_feeds.py`, routed in `zproject/urls.py`, documented in `zerver/openapi/zulip.yaml` with the API changelog file in `api_docs/unmerged.d/` (FR-026, FR-065, contracts/rest-api.md)
- [X] T079 [US4] Implement the channel feeds panel as a tab in channel settings in `web/src/stream_edit.ts`, `web/src/stream_edit_toggler.ts` and `web/src/channel_feeds_ui.ts` with templates under `web/templates/`: name, address host, topic, last fetch status, creator, `moved_to_host` notice; loaded with `GET /channels/{stream_id}/feeds` when opened and kept current from events (P-6); controls only for users who may maintain (FR-023, FR-028)
- [X] T080 [US4] Implement the edit form in `web/src/channel_feeds_ui.ts` on the add form from T037: pause/resume, rename, topic, interval, address, channel, authentication (credentials always blank, FR-029), delete with confirmation, and the "this feed now has no authentication" message when `credentials_removed` is returned (FR-026, FR-032)
- [X] T081 [US4] Implement **Organization settings → Channel feeds** in `web/src/settings_channel_feeds.ts` with a template under `web/templates/settings/`, registered in `web/src/settings_sections.ts` and `web/src/admin.ts`, following `web/src/settings_folders.ts`: every feed in the organization with pause, resume and delete for owners and administrators, and an **Add feed** button for users who may add feeds (FR-001, US4 scenario 8)
- [X] T082 [P] [US4] Add "Maintain a feed" content (who can change what, pausing, moving, what happens to credentials when the address changes) to `starlight_help/src/content/docs/channel-feeds.mdx` (FR-067)
- [X] T083 [US4] Check the panel, edit form and organization section with the `visual-test` skill against `.claude/rules/ui-testing.md` and run quickstart.md scenario 4, including the two-window check that a non-administrator never receives the full address

**Checkpoint**: User Stories 1–4 work independently

---

## Phase 7: User Story 5 - Feeds from the company network (Priority: P2)

**Goal**: On a self-hosted server whose operator allows it, owners and administrators can mark a feed as on the company network so it can be fetched from internal hosts, bound to the approved host.

**Independent Test**: On a server whose operator has allowed company-network feeds, mark a feed for an internal host as an administrator and confirm it fetches. Confirm a non-administrator cannot mark a feed, cannot repoint a marked feed, and that a marked feed cannot be led to another host (quickstart.md scenario 5).

### Tests for User Story 5

- [X] T084 [P] [US5] Destination tests in `zerver/tests/test_channel_feed_destination.py`: private addresses allowed only for marked feeds; `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES` narrows them; loopback, link-local, metadata and the server's own addresses and host names still refused for marked feeds (FR-035, FR-036, SC-010)
- [X] T085 [US5] Fetch tests in `zerver/tests/test_channel_feed_fetch.py`: a marked feed always uses the direct transport even when a proxy is configured; it refuses any host other than its `ChannelFeed.company_network_host` (data-model.md), including by redirect, counts that as a failed fetch and leaves the stored address unchanged (FR-037)
- [X] T086 [US5] API tests in `zerver/tests/test_channel_feeds.py`, item 4 of the contracts/rest-api.md test matrix: `is_company_network` on create, update and preview is refused with the setting off, on a non-self-hosted plan, and for anyone who is not an owner or administrator; `company_network_available` is true only for callers who could save the mark; a non-administrator can pause, resume, rename and change topic and interval of a marked feed but not its address; `http` with authentication accepted only for a marked feed; the mark change is audited; failure notices for marked feeds carry no body excerpt (FR-019, FR-031, FR-034, FR-037, FR-038, FR-068)

### Implementation for User Story 5

- [X] T087 [P] [US5] Add the company-network policy to `zerver/lib/channel_feeds/destination.py`: private addresses within `CHANNEL_FEEDS_COMPANY_NETWORK_ALLOWED_RANGES`, with the always-refused list unchanged (FR-035, FR-036, R-2)
- [X] T088 [US5] Make `fetch_feed_url` in `zerver/lib/channel_feeds/fetch.py` use the direct transport for marked feeds, check each hop against `ChannelFeed.company_network_host` (data-model.md), and not follow redirects to another host (FR-037)
- [X] T089 [US5] Add "company-network feeds are available to this realm" (setting on and self-hosted plan, R-10, P-2) and "may set the mark or change a marked feed's address" (owner or administrator) to `zerver/lib/channel_feeds/access.py`, and extend the T028 validation function for `ChannelFeed.is_company_network` and `ChannelFeed.company_network_host` (data-model.md) and the `http`-with-authentication exception (FR-031, FR-034, FR-037, FR-038, D-1)
- [X] T090 [US5] Accept `is_company_network` in create, update and preview in `zerver/views/channel_feeds.py` and `zerver/actions/channel_feeds.py`, return `company_network_available` from preview, write `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` (new value in `zerver/models/realm_audit_logs.py`), and update `zerver/openapi/zulip.yaml` (FR-034, FR-038, FR-068)
- [X] T091 [US5] In `web/src/channel_feeds_ui.ts` and its templates: offer **This feed is on our company network** in the preview only when `company_network_available` is returned, show the unencrypted-credentials warning for a marked `http` feed, disable the address field of a marked feed for non-administrators, and show the building icon next to marked feeds in the panel and in `web/src/settings_channel_feeds.ts` (FR-037 – FR-039)
- [X] T092 [P] [US5] Document the operator settings, the proxy note and the residual risk recorded in R-2 in `docs/production/settings.md` and `docs/production/deployment.md`, and write `starlight_help/src/content/docs/company-network-feeds.mdx` (FR-067)
- [ ] T093 [US5] Check the option, warning and icon with the `visual-test` skill against `.claude/rules/ui-testing.md` and run quickstart.md scenario 5

**Checkpoint**: User Stories 1–5 work independently

---

## Phase 8: User Story 6 - Organization and server controls (Priority: P2)

**Goal**: Owners choose who may add feeds and whether signed feed links are allowed; operators can turn the feature off, and a server without a credentials key refuses only feeds with authentication.

**Independent Test**: Change "Who can add feeds" to administrators only and confirm members can no longer add feeds. Turn Channel Feeds off server-wide and confirm no feed is fetched and no feed link is served (quickstart.md scenario 6).

### Tests for User Story 6

- [X] T094 [US6] Cross-endpoint tests in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_feed_links.py`: with `CHANNEL_FEEDS_ENABLED` false every endpoint in contracts/rest-api.md returns an error and makes no outbound request, the scheduler enqueues nothing, and feed links give the uniform 404; changing `can_add_channel_feeds_group` refuses users outside the group while existing feeds keep running; with no credentials key a feed with authentication is refused with an explanation and one without is saved; a realm on `PLAN_TYPE_LIMITED` cannot add feeds; turning `enable_signed_feed_links` off stops existing signed links and is audited through the existing realm-property entry (FR-030, FR-055, FR-061, FR-062, FR-064, FR-068)
- [X] T095 [P] [US6] Node tests for the two organization settings in `web/tests/settings_org.test.cjs`

### Implementation for User Story 6

- [X] T096 [US6] Add the **Who can add feeds** group picker to `web/src/settings_org.ts` and `web/templates/settings/organization_permissions_admin.hbs`, like the existing group permission settings there (FR-061)
- [X] T097 [US6] Add the **Allow feed links for non-public content** toggle (`enable_signed_feed_links`) to `web/src/settings_org.ts` and `web/templates/settings/organization_permissions_admin.hbs` (FR-055)
- [X] T098 [US6] Audit every web entry point added in T038, T069, T070, T079 and T081 so that none is shown when `server_channel_feeds_enabled` is false, **Add feed** is not offered on an ineligible plan or outside the group, and the missing-credentials-key error is shown in the form in `web/src/channel_feeds_ui.ts` (FR-030, FR-062, FR-064)
- [X] T099 [P] [US6] Document `CHANNEL_FEEDS_ENABLED`, `MAX_CHANNEL_FEEDS_PER_REALM` and the `channel_feed_credentials_key` secret (including what happens when it is lost or changed) in `docs/production/settings.md`, and the two organization settings in `starlight_help/src/content/docs/channel-feeds.mdx` and `starlight_help/src/content/docs/feed-links.mdx` (FR-063, FR-067)
- [X] T100 [US6] Check the two settings with the `visual-test` skill against `.claude/rules/ui-testing.md` and run quickstart.md scenario 6

**Checkpoint**: Beta scope (User Stories 1–6) complete

---

## Phase 9: User Story 7 - Move feeds between organizations (Priority: P3, GA)

**Goal**: Owners and administrators export the organization's feeds as OPML without credentials and import an OPML file into another organization.

**Independent Test**: Export feeds from one organization, import the file into another that has channels with the same names, and confirm the feeds are created with the same names, addresses, topics and intervals (quickstart.md scenario 7).

### Tests for User Story 7

- [X] T101 [US7] Tests in `zerver/tests/test_channel_feeds_opml.py`: export has the attributes in contracts/opml.md and none of the "never present" ones (search the bytes for the saved username, password, header name and value); owners and administrators only; import of Zulip OPML and of plain nested reader OPML; channel matched by name, else `default_stream_id`; every row of the import rules table in contracts/opml.md; entries with authentication created paused and needing credentials; company-network attributes ignored; DTD, entity and external-reference files refused; oversize and over-count files refused with nothing created; feed limit applied; no backlog posted; both actions audited (FR-056 – FR-060, FR-068, SC-013)

### Implementation for User Story 7

- [X] T102 [US7] Add OPML parsing to `zerver/lib/channel_feeds/parse.py` with the same safe parser and limits, accepting nested outlines (FR-060, R-3)
- [X] T103 [US7] Implement export and import in `zerver/lib/channel_feeds/opml.py`: export with an XML writer; import in one transaction, validating each entry with the T028 function as the importing user, setting `ChannelFeed.needs_credentials`, `ChannelFeed.paused` and `ChannelFeed.pause_reason` `NEEDS_CREDENTIALS` (data-model.md) for entries with authentication, never setting `ChannelFeed.is_company_network`, and returning `{created, skipped}`; write `CHANNEL_FEEDS_EXPORTED` / `CHANNEL_FEEDS_IMPORTED` (new values in `zerver/models/realm_audit_logs.py`) (FR-056 – FR-059, FR-068, R-18)
- [X] T104 [US7] Implement `GET /channel_feeds/opml` and `POST /channel_feeds/opml` in `zerver/views/channel_feeds.py`, routed in `zproject/urls.py`, with file-size and entry-count caps, documented in `zerver/openapi/zulip.yaml` with an API changelog file in `api_docs/unmerged.d/` (FR-060, FR-065)
- [X] T105 [US7] Add **Export OPML** and **Import OPML** (file, channel for unmatched entries, result summary with skipped entries and reasons) to `web/src/settings_channel_feeds.ts` and its template, and a "needs credentials" state to the panel and edit form in `web/src/channel_feeds_ui.ts` (FR-057 – FR-059)
- [X] T106 [P] [US7] Write `starlight_help/src/content/docs/export-and-import-feeds.mdx` and register it with the other help pages (FR-067)
- [X] T107 [US7] Check the export/import controls with the `visual-test` skill against `.claude/rules/ui-testing.md` and run quickstart.md scenario 7

**Checkpoint**: User Stories 1–7 work independently

---

## Phase 10: User Story 8 - Replace an existing RSS bot (Priority: P3)

**Goal**: An organization with an active RSS bot is led from the RSS integration page to the add-feed form, prefilled with the bot's channel and topic, and offered to deactivate the bot afterwards.

**Independent Test**: In an organization with an RSS bot, follow the link and confirm the add-feed form opens for the bot's channel and that the bot can be deactivated once the feed is saved.

### Tests for User Story 8

- [X] T108 [US8] Tests in `zerver/tests/test_channel_feeds.py` and `zerver/tests/test_integrations.py`: the link appears on the RSS integration page only when Channel Feeds is enabled; the RSS-bot lookup returns the most recent channel and topic only to users who may add feeds and can access that channel, and never the bot's API key (FR-066)

### Implementation for User Story 8

- [X] T109 [US8] **Verify first** (R-20): how an active RSS bot can be recognised (client name recorded on its messages is the likely signal) and where the RSS page rendering in `zerver/lib/integrations.py` can add a link without editing the external `doc.md`. If neither is practical, stop and report the fallback in R-20 (a separate pull request in the Python API repository) instead of improvising
- [X] T110 [US8] Add the "Replace this bot with a channel feed" link to the RSS integration page through `zerver/lib/integrations.py`, shown only when `CHANNEL_FEEDS_ENABLED` is true (FR-066)
- [X] T111 [US8] Provide the RSS-bot lookup to the web app from `zerver/views/channel_feeds.py` (most recent channel and topic of the organization's active RSS bots, subject to the caller's channel access), documented in `zerver/openapi/zulip.yaml`; this endpoint is not in contracts/rest-api.md, so add it there in the same change (FR-065, FR-066)
- [X] T112 [US8] In `web/src/channel_feeds_ui.ts`, open the add-feed form from the link with channel and topic filled in, and after saving offer the bot's owner or an administrator to deactivate the bot through the existing bot deactivation endpoint (FR-066)
- [ ] T113 [US8] Check the flow with the `visual-test` skill against `.claude/rules/ui-testing.md` and by following the link in an organization with an RSS bot

**Checkpoint**: All user stories should now be independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span several user stories

- [X] T114 Add a leak sweep in `zerver/tests/test_channel_feeds.py`: create a feed with Basic and Header token credentials and a signed link, drive create, update, a failing fetch, events, the audit log, OPML export and organization export, and assert that the password, token, header name, header value, link secret and `sig` value appear in none of the responses, events, audit rows, exports, notices or captured log records (FR-029, FR-070, SC-009)
- [X] T115 [P] Run `./tools/test-backend --coverage` on the new test modules and close any gap in `zerver/lib/channel_feeds/`, `zerver/lib/feed_links.py`, `zerver/actions/channel_feeds.py`, `zerver/views/channel_feeds.py`, `zerver/views/feed_links.py` and `zerver/worker/channel_feed_fetches.py` with the `fix-backend-coverage` skill
- [ ] T116 [P] Measure SC-011 on the development server: 500 feeds in one organization and one feed link polled by 500 readers a minute; record query counts for the scheduler pass and for a feed-link request (200 and 304) with `assert_database_query_count` cases in `zerver/tests/test_channel_feed_worker.py` and `zerver/tests/test_feed_links.py`
- [X] T117 [P] Review the four help pages under `starlight_help/src/content/docs/` together for consistency and cross-links, and link them from related existing pages (for example the web-public channels and bots overview pages) (FR-067)
- [ ] T118 Run every command under quickstart.md "Automated checks" (`./tools/lint`, the backend modules, `./tools/test-js-with-node`, `./tools/test-migrations`, `./tools/test-api`) and all seven manual scenarios
- [ ] T119 Shape the branch into the commit sequence in plan.md "Delivery sequence" (prep refactor alone; each commit with its tests, passing lint and tests on its own; migrations renumbered in order) using the `git-rebase` and `commit-message` skills, then run the `self-review` skill's checklist, listing D-1 to D-11, P-1 to P-9 and the open UX question from T069 for maintainers

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 11)**: Depends on all desired user stories being complete

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P1)**: After US1. It extends the worker and fetch function that US1 creates.
- **US3 (P1)**: After Foundational. Independent of US1 and US2 (feeds out shares no code with feeds in), so it can be built in parallel with them.
- **US4 (P2)**: After US1 (models, access module, events, add form). T079 shows statuses that US2 produces but works without it.
- **US5 (P2)**: After US1; T086 and T091 also need US4's update endpoint and panel.
- **US6 (P2)**: Backend comes from Foundational; T094 and T098 check behaviour built in US1, US3 and US4, so finish it after those.
- **US7 (P3, GA)**: After US1 and US4 (validation function, organization settings section).
- **US8 (P3)**: After US1. Independent of US7; do it before US7 if it is to ship in the beta.

```text
Setup ─▶ Foundational ─┬─▶ US1 ─┬─▶ US2
                       │        ├─▶ US4 ─┬─▶ US5
                       │        │        └─▶ US7
                       │        └─▶ US8
                       └─▶ US3
        US1 + US3 + US4 ─▶ US6 ─▶ Polish
```

### Within Each User Story

- Tests are written with, and committed with, the code they cover
- Library modules before actions; actions before views; backend and API before the web app that calls them
- Migrations are created one at a time, in task order, so their numbers do not collide
- Story complete before moving to next priority

### Parallel Opportunities

- T002 can run alongside T003–T004
- In US1, the four library modules T023–T026 touch different files; so do T014, T018 and T022 on the test side, and T036 and T039
- US3 can run alongside US1 and US2 with a second developer; the only shared files are `zproject/urls.py`, `zproject/default_settings.py`, `zerver/openapi/zulip.yaml`, `analytics/lib/counts.py` and `zerver/models/realm_audit_logs.py`, where both add separate entries
- Within a story, help center pages and node tests are independent of backend work
- Tasks that share `zerver/tests/test_channel_feed_fetch.py`, `zerver/tests/test_channel_feeds.py`, `zerver/tests/test_feed_links.py`, `zerver/lib/channel_feeds/access.py` or `web/src/channel_feeds_ui.ts` are deliberately not marked [P]

---

## Parallel Example: User Story 1

```bash
# Library modules in different files:
Task: "Implement the destination policy in zerver/lib/channel_feeds/destination.py"
Task: "Implement feed parsing in zerver/lib/channel_feeds/parse.py"
Task: "Implement item rendering in zerver/lib/channel_feeds/render.py"
Task: "Implement credential handling in zerver/lib/channel_feeds/credentials.py"

# Tests in their own files:
Task: "Tests for the destination policy in zerver/tests/test_channel_feed_destination.py"
Task: "Tests for credentials in zerver/tests/test_channel_feed_credentials.py"
Task: "Node tests in web/tests/channel_feeds.test.cjs"
```

## Parallel Example: User Story 3

```bash
# Once T058–T061 exist, in different files:
Task: "Implement Copy feed link in web/src/feed_links.ts"
Task: "Node tests in web/tests/feed_links.test.cjs"
Task: "Write starlight_help/src/content/docs/feed-links.mdx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: quickstart.md scenario 1
5. Not ready for users on its own: without US2 a broken feed fails silently, which is the problem the feature exists to solve

### Incremental Delivery

1. Setup + Foundational → foundation ready
2. US1 → US2: feeds in, usable and self-reporting
3. US3: feeds out (in parallel with step 2 if staffed)
4. US4 → US5 → US6: maintenance, company network, controls → **beta scope (2027-03-29)**
5. US8 (beta or GA) and US7 → **GA scope (2027-06-07)**
6. Polish before each release

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. Developer A: US1 → US2 → US5. Developer B: US3 → US6. Developer C (web app): T036–T038, then US4's panel and forms
3. US7 and US8 after the beta scope is stable

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- A task is not a commit. Commits follow plan.md "Delivery sequence" and `AGENTS.md` "Commit Discipline": test tasks are squashed with the code they cover, each commit passes `./tools/lint` and its tests, and the T058 extraction is a commit of its own
- New `AuditLogEventType` values are added in the task that first writes them, not ahead of use
- Run `./tools/lint` and the relevant test module before each commit; do not use `--skip-provision-check`
- Decisions made while generating these tasks, because nobody was available to ask:
  1. **Tests are included** although the spec does not request test-first development, because the plan's gates and the contracts require them.
  2. **The message-fetch extraction (plan step 1) is in US3**, not Foundational: only feed links use it, and the MVP should not wait on it.
  3. **`UserFeedLinkSecret` is created in Foundational** with the other models so that there is one schema migration, as in plan step 4, although only US3 uses it.
  4. **The server switch, plan eligibility and missing-key refusal are implemented where each endpoint is built** (US1, US3, US4); US6 holds the settings UI and the cross-endpoint checks.
  5. **The organization settings section is built in US4**; its **Add feed** button completes FR-001's second entry point, so US1 alone offers **Add feed** from the channel menu only.
  6. **Test modules are split further than plan.md lists** (`test_channel_feed_destination.py`, `test_channel_feed_credentials.py`, `test_channel_feed_worker.py`, `test_channel_feeds_opml.py`) so that independent work does not collide in one file.
  7. **US7 precedes US8 in this file** to follow the spec's numbering; plan.md delivers US8 first and the two are independent.
  8. **US8 needs an endpoint that contracts/rest-api.md does not define** (T111); the task adds it to the contract when it is designed.

## Implementation notes

Recorded by `/speckit-implement`. Tasks left unchecked above are not complete; this is what was and was not done for them.

- **T051, T093, T113** (manual scenarios and visual checks): not performed. The behaviour is covered by automated tests (`zerver/tests/test_channel_feed_worker.py`, `CompanyNetworkFeedTest` and `ReplaceRssBotTest` in `zerver/tests/test_channel_feeds.py`), but the company-network option, its warning and icon, and the RSS-bot replacement flow were never looked at in a browser, and quickstart.md scenarios 2 and 5 were not run against a development server.
- **T116**: the query-count cases exist (scheduler pass: 2 queries; feed-link request: 14 queries; RSS-bot lookup: 10 queries). The measurement on a development server with 500 feeds and 500 readers a minute was not made, so SC-011 is unverified.
- **T118**: `./tools/lint`, the full backend suite, `./tools/test-js-with-node --coverage`, `./tools/test-migrations` and `./tools/test-api` pass. The seven manual quickstart scenarios were not run as written.
- **T119**: not done. The instructions for this run were to leave the changes uncommitted, so the branch has not been shaped into the commit sequence of plan.md, and the `self-review` checklist has not been run.

Checked tasks whose verification differs from what the task text says:

- **T040, T072, T083, T100, T107**: the visual checks were made with one Puppeteer script (since deleted) covering the Feeds tab, add and edit forms, preview error, delete confirmation, organization section, OPML import dialog, permission settings, reset control, channel menu entry and feed-link dialog, in light and dark themes, at 1400px and 420px, and in German. Hover and focus states, right-to-left languages, widths between those two, the topic and starred-messages menu entries, and the navbar button were not looked at. The quickstart scenarios that these tasks name were not run by hand; the log search for `sig=` and the check that non-administrators never receive a full address are automated tests instead.
- **T013**: public exports contain no feeds at all, because a feed address can contain a personal token.
- **T069**: direct-message conversations and searches have no view menu, so their **Copy feed link** control is a button in the navbar (`web/src/message_view_header.ts`). This is an open UX question for maintainers.
- **T111**: `GET /channel_feeds/rss_bots` was added to contracts/rest-api.md.
- **T114**: the organization export is checked for credentials and link secrets in `test_export_and_import_channel_feeds` (`zerver/tests/test_import_export.py`) rather than inside the sweep test.

Decisions made without anyone to ask:

- The Feed Bot is created after the sample users in the development and test databases (`DEFERRED_INTERNAL_BOT_VAR_NAMES` in `zilencer/management/commands/populate_db.py`). Creating it with the other system bots shifted every sample user ID by one, which broke recorded Stripe fixtures, the shared Markdown fixture and the user IDs written into the API documentation examples. Production servers are unaffected.
- `GET /channel_feeds/opml` is marked `intentionally_undocumented` because it answers with an OPML document, which the API documentation tooling cannot describe; it is mentioned in the documentation of the `POST` endpoint.
- The Feed Bot avatar is a placeholder image.
- RSS bots are recognised by the client name `ZulipRSS` of their latest message.
- The analytics subgroup for fetch failures is the numeric fetch status, because subgroups are limited to 16 characters.
- OPML files are limited to 1 MiB and 500 entries.
- The generated curl examples for creating, previewing, updating and deleting a feed and for OPML import are excluded from `tools/test-api`, since they need network access or an existing feed.

