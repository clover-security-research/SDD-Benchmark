---
description: "Implementation tasks for Channel Feeds"
---

# Tasks: Channel Feeds

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [management contract](contracts/management-api.md), [reader and web contract](contracts/reader-and-web.md) and [validation guide](quickstart.md).

Paths are relative to the repository root. A [P] marks work that can run alongside the named peer after its prerequisites. Write the acceptance tests first, observe the missing behavior, and include passing tests with each implementation commit. Ship each API increment with its typed schema, examples and matched unmerged feature-level records via `tools/create-api-changelog`. Model citations use the record and field descriptions from the design tables, which do not prescribe Python attribute names.

## Phase 1: Setup

Prepare a disabled rollout path and installation secrets before any feed configuration is accepted.

- [ ] T001 [P] Generate a versioned installation key on setup/upgrade in `scripts/setup/generate_secrets.py`, preserve it on rerun, and provision development and test installations.

- [ ] T002 [P] Add an installation off switch in `zproject/default_settings.py` and a shared realm eligibility predicate in `zerver/lib/channel_feed_access.py` covering Standard (including sponsored), Plus, Limited and self-hosted defaults. Expose eligibility in register state for web discovery.

## Phase 2: Foundational prerequisites

Establish realm isolation, permission defaults and confidential handling before exposing either direction.

- [ ] T003 Add the group setting to `zerver/models/realms.py` and `zerver/actions/realm_settings.py`. Stage additive schema, Members backfill, required constraint and new-realm initialization in migrations starting with `zerver/migrations/0819_channel_feed_permission.py`. Verify upgrades and owner/admin changes. Implement the following definitions from [data-model.md](data-model.md): `Realm permission.Group foreign key for who can add feeds`.

- [ ] T004 [P] Add field-name-only feed audit event types to `zerver/models/realm_audit_logs.py` and a shared recording helper in `zerver/actions/channel_feed_audit.py` per the audit projection in data-model.md.

- [ ] T005 [P] Suppress source URLs, credentials, upstream bodies and signed reader paths in request, error, proxy and telemetry logging. Cover sentinel secrets through `puppet/zulip/files/nginx/zulip-include-frontend/app` and `zerver/tests/test_channel_feed_logging.py`, including errors and redirects.

## Phase 3: US1 — Deliver a publication to a topic (P1, MVP)

**Independent test.** Preview six items without side effects, save and see the newest three, publish a seventh and see it exactly once. A login page offers a safe diagnostic and credential replacement.

- [ ] T006 [P] [US1] Cover preview, create, list, group and destination permissions, secret-free projections and public diagnostics against the management contract in `zerver/tests/test_channel_feeds.py`.

- [ ] T007 [P] [US1] Cover format variants, empty and malformed sources, snapshot ordering, initial backlog, paused creation, overflow, expired claims and retry after commit in `zerver/tests/test_channel_feed_delivery.py` with controlled HTTP and clock fixtures.

- [ ] T008 [US1] Add subscription and unique seen-item models in `zerver/models/channel_feeds.py`, export them in `zerver/models/__init__.py` and generate additive migrations with the specified indexes, deletion policies and realm relationships. Implement the following definitions from [data-model.md](data-model.md): `Channel feed.ID`, `Channel feed.realm`, `Channel feed.destination stream`, `Channel feed.original creator`, `Channel feed.creation time`, `Channel feed.display name`, `Channel feed.topic template`, `Channel feed.interval in minutes`, `Channel feed.paused state`, `Channel feed.pause reason`. Implement the following definitions from [data-model.md](data-model.md): `Seen feed item.Feed foreign key`, `Seen feed item.fixed-size digest of opaque GUID/ID or fallback item link`, `Seen feed item.first-seen time`, `Seen feed item.optional delivered message ID`.

- [ ] T009 [US1] Add protected configuration and scheduler fields in `zerver/models/channel_feeds.py` and its migration. Implement realm/feed-bound authenticated storage and replacement-only secret handling in `zerver/lib/channel_feed_secrets.py`. Refuse secret configuration without a key. Keep private material out of realm exports and clean it up on realm deletion. Implement the following definitions from [data-model.md](data-model.md): `Source configuration on channel feed.Display host`, `Source configuration on channel feed.protected source URL`, `Source configuration on channel feed.authentication method`, `Source configuration on channel feed.encrypted Basic or named-header values`, `Source configuration on channel feed.company-network approval bound to the authorized destination`, `Source configuration on channel feed.nonsecret transfer designation`, `Source configuration on channel feed.optional encrypted pending source proposal and proposed host`. Implement the following definitions from [data-model.md](data-model.md): `Delivery state on channel feed.Initialized flag`, `Delivery state on channel feed.next due time`, `Delivery state on channel feed.claim identifier and expiry`, `Delivery state on channel feed.configuration revision`, `Delivery state on channel feed.response validators scoped to source`, `Delivery state on channel feed.last attempt and last success`, `Delivery state on channel feed.safe last status`, `Delivery state on channel feed.consecutive failures`, `Delivery state on channel feed.first failure time`, `Delivery state on channel feed.failure notice message ID`.

- [ ] T010 [P] [US1] Implement bounded public fetches in `zerver/lib/channel_feed_transport.py` over OutgoingSession and connection-enforced proxy policy. Apply research.md limits to decoded bytes, total time and redirects, reject unsafe headers, disable ambient credentials and retries, and scope credentials and validators to their authorized source.

- [ ] T011 [P] [US1] Normalize each FR-001 dialect in `zerver/lib/channel_feed_items.py` with inert XML/JSON parsing, GUID/link fallback, stable chronological selection and per-snapshot deduplication. Share FR-007 safe Markdown and topic expansion between preview and delivery, including absent author, link or date.

- [ ] T012 [US1] Implement preview and atomic creation in `zerver/actions/channel_feeds.py`. Authorize before fetch and recheck at commit, provision the realm Feed Bot idempotently, subscribe it on private save, send via normal message actions and mark the entire fresh snapshot seen. Defer paused initialization. Audit creation.

- [ ] T013 [US1] Claim due feeds with bounded realm/installation concurrency in `zerver/management/commands/deliver_channel_feeds.py` and supervise dispatch and workers via `puppet/zulip/templates/supervisor/zulip.conf.template.erb`. Enqueue only feed ID, revision and expiring claim.

- [ ] T014 [US1] Implement `zerver/worker/channel_feeds.py` using fetch outside the transaction, then lock and recheck lease, revision, destination, posting rights and entitlement. Commit newest ten unseen posts, overflow, seen rows, authorized permanent redirects, validators, health and next due time atomically. Treat authorized 304 as success and publish notifications after commit.

- [ ] T015 [US1] Expose typed preview, create and visibility-filtered list routes in `zerver/views/channel_feeds.py` and `zproject/urls.py`. Supply initial register state and on-commit add events in `zerver/lib/events.py` using the same safe projection and current audience. Include availability, setting and event contracts in `zerver/openapi/zulip.yaml`.

- [ ] T016 [US1] Wire channel menu and organization settings to the shared translated form in `web/src/channel_feeds.ts` and `web/templates/channel_feed_form.hbs`. Include all creation inputs, visible destination picker, group setting, host-only listings, immediate preview, stale-result suppression and credential replacement. Exercise both entry points in `web/tests/channel_feeds.test.cjs`.

- [ ] T017 [US1] Link eligible active RSS bot organizations from RSS integration help via `zerver/lib/integrations.py` to the prefilled form in `web/src/channel_feeds.ts`. Request missing configuration, document old-job retirement and verify single delivery at cutover in `starlight_help/src/content/docs/channel-feeds.md`.

## Phase 4: US2 — Follow a Zulip view outside Zulip (P1)

**Independent test.** Compare both formats with two users’ distinct mentions without cookies. Move a private topic, revoke access and reset one user. Recheck an unsigned topic after removing spectator access.

- [ ] T018 [P] [US2] Cover issuance, reset, both HTTP formats, unauthorized/duplicate parameters, guests, all contracted narrows, current permissions before 304 and stable entry identity in `zerver/tests/test_feed_links.py` using the reader contract.

- [ ] T019 [P] [US2] Cover encoded narrow paths, menu choices, clipboard feedback and reset interaction in `web/tests/feed_links.test.cjs` using the same Unicode, escaped slash and compound-search cases as the server.

- [ ] T020 [US2] Persist reset and issued-view state in `zerver/models/feed_links.py` with an additive migration, private-data export/deletion handling and stable local operands. Implement the following definitions from [data-model.md](data-model.md): `Personal link reset state.One reset generation per account in its realm`. Implement the following definitions from [data-model.md](data-model.md): `Issued personal view.Realm`, `Issued personal view.user`, `Issued personal view.exact original encoded narrow path`, `Issued personal view.issuance/reset generation`, `Issued personal view.normalized narrow operands`.

- [ ] T021 [US2] Implement gated HTTPS issuance and atomic audited reset in `zerver/actions/feed_links.py` and `zerver/views/feed_links.py`. Use Django signing over realm, user, generation and exact raw encoded narrow, independent of suffix. Route both operations and cookie-independent reader GETs in `zproject/urls.py` and test raw paths through the reverse proxy.

- [ ] T022 [US2] Maintain issued topic bindings transactionally on renames, merges and full or partial moves in `zerver/actions/message_edit.py`. Exercise moved, missing and deleted anchors, remaining or emptied source topics, archive cycles and unchanged search terms in `zerver/tests/test_feed_link_moves.py`.

- [ ] T023 [US2] Resolve authorized projections in `zerver/lib/feed_link_views.py` via the existing narrow and history rules. Bind signed requests to the current account and unsigned reads to current spectator access. Preserve negation, flags and cursor semantics and select the newest 50 visible matches in a consistent snapshot. Implement the following definitions from [data-model.md](data-model.md): `Public reader view.Realm and web-public channel ID`, `Public reader view.optional topic operand`, `Public reader view.selected format`.

- [ ] T024 [US2] Serve deterministic Atom and JSON Feed in `zerver/lib/feed_link_rendering.py` and `zerver/views/feed_links.py` per the reader contract, including empty metadata, absolute links, stable IDs and visible sender/avatar. Coalesce shared preparations, fingerprint all output dependencies after authorization, enforce revalidation and use output ETags. Implement the following definitions from [data-model.md](data-model.md): `Prepared representation.Cache key over realm, authorized audience or user, resolved view, format and fingerprint of the current authorized output inputs`, `Prepared representation.body and ETag`.

- [ ] T025 [US2] Expose translated Copy feed link and personal reset controls in `web/src/feed_links.ts`, integrating the current narrow menu and personal settings. Distinguish public and personal audiences, explain bearer access and reset, and provide accessible clipboard feedback. Document usage in `starlight_help/src/content/docs/feed-links.md` and endpoints in `zerver/openapi/zulip.yaml`.

## Phase 5: US3 — Keep a channel feed running (P1)

**Independent test.** Deactivate the creator. As a current subscriber, pause, change the address and resume. Check attribution and deduplication, then advance failures through notice and automatic pause.

- [ ] T026 [P] [US3] Exercise PATCH/DELETE, omitted fields, explicit credential clearing, move audience changes, stale claims and management rights after creator departure in `zerver/tests/test_channel_feed_management.py`.

- [ ] T027 [P] [US3] Exercise failures, success and 304 recovery, deleted notices, auto-pause and resume against a controlled clock in `zerver/tests/test_channel_feed_health.py`.

- [ ] T028 [US3] Implement locked edit, move, pause, resume and delete actions in `zerver/actions/channel_feeds.py` and expose routes via `zerver/views/channel_feeds.py` and `zproject/urls.py`. Check old/new rights, require fresh protected-source authorization on audience changes, clear obsolete validators and fence workers. Preserve identity/history and audit changed fields or deletion.

- [ ] T029 [US3] Track accepted failures once per claim in `zerver/worker/channel_feeds.py`. Send one safe bounded notice on the third failure, update or replace a deleted notice at seven continuous days, reset on success or manual resume, and never carry a private notice into a moved destination.

- [ ] T030 [US3] Reconcile register state and on-commit channel_feed add/update/remove events in `zerver/lib/events.py`. Partition move audiences and handle role, subscription and visibility transitions during registration and afterward. Verify private data disappears promptly and spectators receive no state in `zerver/tests/test_events.py`.

- [ ] T031 [US3] Integrate Channel settings → Feeds and the menu with listing, masked edit, pause/resume and delete in `web/src/channel_feeds.ts` and `web/templates/channel_feed_form.hbs`. Apply event transitions in open clients, display creator and health, and update `zerver/openapi/zulip.yaml` and `starlight_help/src/content/docs/channel-feeds.md` for management.

## Phase 6: US4 — Connect an internal publication (P1)

**Independent test.** A denied member preview makes zero internal connections. An administrator approves a reachable internal source and sees preview, delivery and the labeled building icon. A subscriber’s replacement proposal waits for approval.

- [ ] T032 [P] [US4] Cover owner/admin-only approval in preview, create and patch, pending proposals, per-hop denial, changed origins, protected previews and fresh authorization on channel moves in `zerver/tests/test_channel_feed_network.py`. Assert actual fixture connections and secret-free diagnostics.

- [ ] T033 [P] [US4] Cover ordinary-failure disclosure of the approval control, non-admin proposal and translated accessible icon in `web/tests/channel_feed_network.test.cjs`.

- [ ] T034 [US4] Implement separately restricted realm/installation egress policy for company feeds in `zerver/lib/channel_feed_transport.py` and `puppet/zulip/manifests/smokescreen.pp`. Enforce operator-authorized destinations at connection time, including DNS/IPv6 and every redirect, while excluding loopback, link-local and metadata endpoints.

- [ ] T035 [US4] Bind administrator approval to the destination for preview, create, edit and poll in `zerver/actions/channel_feeds.py` and `zerver/worker/channel_feeds.py`. Store subscriber proposals without fetching them, reauthorize target changes, audit approval and redact private excerpts and retained-secret previews.

- [ ] T036 [US4] Add approval and proposal controls and the labeled building icon to `web/src/channel_feeds.ts` and `web/templates/channel_feed_form.hbs`. Document authorized setup and API behavior in `starlight_help/src/content/docs/channel-feeds.md` and `zerver/openapi/zulip.yaml`.

## Phase 7: US5 — Transfer a feed list (P2, GA)

**Independent test.** Export a designated public feed and protected entries. Import with one channel-name match and a fallback. Verify public delivery, paused incomplete entries, local approval and absence of secret material.

- [ ] T037 [P] [US5] Test the GA export/import contract, inaccessible channels, recursive ordinary outlines, bounded XML, per-outline results, private-address omission and placeholder activation in `zerver/tests/test_channel_feed_opml.py`.

- [ ] T038 [P] [US5] Test fallback selection, outcomes and replacement-required form state in `web/tests/channel_feed_opml.test.cjs`.

- [ ] T039 [US5] Implement explicit transferable_url designation and clearing on address changes in `zerver/actions/channel_feeds.py`. Serialize OPML 2.0 in `zerver/lib/channel_feed_opml.py` with namespaced nonsecret settings and replacement markers. Omit uncertain addresses in full per data-model.md, OPML and audit projections.

- [ ] T040 [US5] Parse bounded inert OPML recursively in `zerver/lib/channel_feed_opml.py`. Resolve same-realm channel names or the validated fallback, apply creation defaults and permissions, and persist incomplete or internal entries paused until replacement and local approval. Return per-entry safe outcomes.

- [ ] T041 [US5] Expose GA-gated owner/admin-only import and visibility-filtered download in `zerver/views/channel_feeds.py` and `zproject/urls.py`. Wire organization settings, designation and replacement workflow in `web/src/channel_feeds.ts`; document the GA API feature level and transfer instructions in `zerver/openapi/zulip.yaml` and `starlight_help/src/content/docs/channel-feeds.md`.

## Phase 8: Polish and release verification

Apply the beta checks to US1–US4 before releasing them. Repeat affected checks with US5 for GA.

- [ ] T042 Instrument aggregate active feeds per eligible realm, daily items, fixed-cause failures, reader requests and prepared-result reuse in `analytics/lib/counts.py` and the delivery and reader paths. Verify dimensions exclude secret or identifying URL data.

- [ ] T043 Document proxy setup, credential-key backup and rotation, upgrade ordering, disable/re-enable and rollback in `docs/production/channel-feeds.md`. Exercise off-switch fencing of running jobs, UI, APIs and readers and retained deduplication after recovery using `specs/001-channel-feeds/quickstart.md`.

- [ ] T044 Run affected Django, event, OpenAPI, node and lint suites and exercise web flows in `web/e2e-tests/channel-feeds.test.ts`. Follow `specs/001-channel-feeds/quickstart.md` for keyboard, screen-reader, translated, RTL, theme and viewport checks and record partner completion of news delivery, takeover and Outlook mentions.

- [ ] T045 Run the matched baseline and combined 300-feed/300-reader trials in `specs/001-channel-feeds/quickstart.md`; record due-to-post delay, preparations per five minutes and channel-open p95 against SC-003/005. At GA + 90 days report adoption, reader reuse and normalized RSS ticket reduction against SC-001–003.

## Dependencies and execution order

```text
Setup → Foundation ┬→ US1 → US3 → US4 → US5 (GA)
                   └→ US2
US1 + US2 + US3 + US4 → beta verification
Beta + US5 → GA verification → GA + 90 day measurements
```

US2 uses the shared availability, audit and logging infrastructure. It can proceed alongside US1. Sequence shared URL registration, OpenAPI edits and migration numbering when integrating branches. US3 extends the US1 worker and form. US4 uses US3’s source replacement, move checks and permission transitions. US5 reuses those actions for imported entries. Each independent test can start with its own fixtures once its prerequisites land.

## Parallel execution examples

| Story | Work that can start together |
| --- | --- |
| US1 | T006 management tests and T007 delivery tests. After the schema, T010 transport and T011 parsing use separate modules. |
| US2 | T018 server contract tests and T019 web interaction tests. |
| US3 | T026 management and event scenarios and T027 worker health scenarios. |
| US4 | T032 connection-policy tests and T033 web approval tests. |
| US5 | T037 OPML server tests and T038 import form tests. |

## Implementation strategy

Demonstrate US1 after Phase 3 using a public fixture and a private destination. This is the smallest end-to-end MVP. Complete reader subscriptions, subscriber takeover and approved internal delivery for the March 29 beta, using the January 26 partner check-in for early feedback. Release transfer separately at the June 7 GA milestone. Collect operational measurements on the schedule in the validation guide.
