---
description: "Implementation tasks for the Compliance Export & eDiscovery API"
---

# Tasks: Compliance Export & eDiscovery API

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [bundle contract](contracts/bundle.md) and [validation scenarios](quickstart.md).

Paths are repository-relative. Each schema task includes its additive Django migration in `zerver/migrations/` and model registration in `zerver/models/__init__.py`. Model citations below use the record and field descriptions from the data-model table, which gives prose names for most fields. For each route task, include the matching schema, permission, error, example and Changes entry in `zerver/openapi/zulip.yaml` and the paired fragment from `tools/create-api-changelog` in the same change. Write the story tests first and demonstrate the expected failure before implementing the behavior.

## Phase 1 — Setup

- [ ] T001 Add default-off COMPLIANCE_EXPORT_ENABLED and configurable bundle lifetime (default 30 days) in `zproject/default_settings.py`. Identify the encrypted staging, storage, key and egress configuration needed for the enabled deployment using research.md.
- [ ] T002 [P] Build reusable two-realm fixtures with separate owner, admin, operator, custodians and a controlled clock in `zerver/tests/compliance_fixtures.py` for the scenarios in quickstart.md.

## Phase 2 — Foundational

- [ ] T003 Implement the independent append-only event model and ordered cursor index in `zerver/models/compliance.py` and transactional append action in `zerver/actions/compliance_audit.py`. Follow data-model.md: `Compliance event.timestamp`, `Compliance event.stable ID`, `Compliance event.realm`, `Compliance event.action`, `Compliance event.actor snapshot`, `Compliance event.initiating actor`, `Compliance event.credential/delivery/job/hold IDs`, `Compliance event.matter`, `Compliance event.normalized scope`, `Compliance event.destination summary`, `Compliance event.outcome`. Preserve attribution after account or job deletion.
- [ ] T004 Implement realm-first lookup, foreign/missing error parity, normalized custodian/channel/date validation and the shared responsive-record predicate in `zerver/lib/compliance_scope.py`. Cover authored channel messages, personal/self/group DM participants, explicit empty versus omitted channels and half-open UTC send dates. Keep selector logic independent of portability consent.

## Phase 3 — US1 Delegate discovery authority (P1, MVP)

**Independent test** — With an empty permission group, deny the owner, administrator and ordinary member. After owner assignment, allow Vera only discovery privileges. After removal deny her next authenticated request.

- [ ] T005 [P] [US1] Test owner-only assignment, named/subgroup and foreign-user rejection, existing realm initialization and unchanged ordinary privileges in `zerver/tests/test_compliance_permission.py`.
- [ ] T006 [P] [US1] Test feature disablement, implicit owner/admin denial, live access after removal/deactivation and cross-realm access using the token issue/revoke contract in `zerver/tests/test_compliance_auth.py`.
- [ ] T007 [US1] Add the group setting in `zerver/models/realms.py` and `zerver/lib/user_groups.py` per data-model.md `Realm permission.can_manage_compliance_group`. Initialize existing and new realms. Enforce direct local assignment and owner checks on every mutation path in `zerver/views/realm.py` and `zerver/actions/realm_settings.py`, with an atomic confidential role-change event.
- [ ] T008 [US1] Implement scoped token storage in `zerver/models/compliance.py` per data-model.md: `Scoped credential.opaque random secret`, `Scoped credential.indexed public identifier`, `Scoped credential.verifier digest`, `Scoped credential.owner`, `Scoped credential.realm`, `Scoped credential.scope`, `Scoped credential.creation and revocation times`.
- [ ] T009 [US1] Implement the compliance-only live authorization and bearer authenticator in `zerver/lib/compliance_auth.py`. Accept existing human authentication, restrict bearer use to compliance routes and bypass ordinary session, activity and audit-list bookkeeping for scoped credentials.
- [ ] T010 [US1] Register human-only token issue/revoke routes in `zproject/urls.py` and implement caller-owned token management in `zerver/views/compliance.py` with confidential audit events. Exercise both old and newly issued credentials after membership loss and reject bearer authentication on ordinary endpoints.

## Phase 4 — US2 Preserve evidence for a matter (P1)

**Independent test** — Place overlapping holds, mutate and purge evidence, remove a custodian, then release each hold. Inspect stored versions and attachment bytes after each release and verify ordinary clients see normal deletion with no hold notification.

- [ ] T011 [P] [US2] Test hold placement, invalid scope, repeatable release, realm isolation and confidentiality in `zerver/tests/test_compliance_holds.py`.
- [ ] T012 [P] [US2] Exercise overlapping claims, concurrent activation versus mutation/vacuum on independent DB connections, both upload backends and final release with discovery disabled during retention in `zerver/tests/test_compliance_preservation.py`.
- [ ] T013 [US2] Implement revision fencing, durable scan state, identities and hold membership in `zerver/models/compliance.py` and `zerver/actions/compliance_preservation.py`. Follow data-model.md: `Custodian identity.Realm`, `Custodian identity.original user ID`, `Custodian identity.versioned review identity and configuration`, `Hold and hold custodians.Realm`, `Hold and hold custodians.matter`, `Hold and hold custodians.placer`, `Hold and hold custodians.placed revision/time`, `Hold and hold custodians.release actor/revision/time`, `Hold and hold custodians.custodians`, `Realm revision and scope pin.revision`, `Realm revision and scope pin.scope and revision interval`, `Realm revision and scope pin.baseline cursor and completion`.
- [ ] T014 [US2] Implement indexed immutable versions, claims and private object references in `zerver/models/compliance.py` per data-model.md: `Evidence version and claim.Realm`, `Evidence version and claim.source table/type and original ID`, `Evidence version and claim.revision validity interval`, `Evidence version and claim.allowlisted payload`, `Evidence version and claim.related source IDs`, `Evidence version and claim.event type and time`, `Evidence version and claim.claims`, `Attachment object.Realm`, `Attachment object.opaque private storage key`, `Attachment object.byte size`, `Attachment object.digest`, `Attachment object.verification state`, `Attachment object.original upload path and attachment relations`.
- [ ] T015 [US2] Implement bounded live/archived baseline scans in `zerver/actions/compliance_preservation.py`. Fence page reads, version selection and checkpoint commits with the same realm transaction lock as writers. Claim dependencies, edit-history uploads and original DM membership. Register pins synchronously and reconcile unfinished scans after restart.
- [ ] T016 [US2] Integrate fenced preimage capture across send, edit, move, bulk deletion, reactions and user deletion in `zerver/actions/message_send.py`, `zerver/actions/message_edit.py`, `zerver/actions/message_delete.py`, `zerver/actions/reactions.py` and `zerver/actions/users.py`. Trace and cover subscription, identity and review-configuration mutations before cascades or bulk SQL discard the prior state.
- [ ] T017 [US2] Coordinate archive vacuum and local/S3 upload removal in `zerver/lib/retention.py`, `zerver/lib/upload/local.py` and `zerver/lib/upload/s3.py`. Verify durable byte protection before unlink, check pending scans and every claim under the fence, and retry last-reference cleanup without delaying unrelated retention.
- [ ] T018 [US2] Wire confidential create/release endpoints in `zerver/views/compliance.py` and `zproject/urls.py`. Commit hold, pin and event together, enqueue backfill after commit and retain the original release result on replay.

## Phase 5 — US3 Collect a reviewable snapshot (P1)

**Independent test** — Submit a collection, change the source and restart the worker. Import the bundle into a clean compatible realm and compare source IDs, history and bytes against an independent inventory. Verify restricted, empty and missing-dependency cases, then download and delete a ready bundle.

- [ ] T019 [P] [US3] Test acceptance, pagination/status, non-disclosing foreign IDs, grants, interrupted downloads, deletion and expiry in `zerver/tests/test_compliance_export.py` against contracts/api.md.
- [ ] T020 [P] [US3] Build the independent inventory and real clean-instance import checks in `zerver/tests/test_compliance_import.py` against contracts/bundle.md, including nonconsent, scope exclusions, preserved history, zero matches, byte digests and inert imported credentials.
- [ ] T021 [US3] Implement operational job, bundle and grant models in `zerver/models/compliance.py` per data-model.md: `Export job.Realm`, `Export job.ID`, `Export job.matter`, `Export job.requesting operator`, `Export job.optional credential ID and schedule`, `Export job.normalized scope`, `Export job.accepted timestamp/revision`, `Export job.incremental lower boundary`, `Export job.destination revision`, `Export job.checkpoints`, `Export job.counts`, `Export job.history gaps`, `Export job.failure phase/code and sanitized record identifier`, `Bundle and retrieval grant.archive per job`, `Bundle and retrieval grant.private key`, `Bundle and retrieval grant.digest`, `Bundle and retrieval grant.length`, `Bundle and retrieval grant.published time`, `Bundle and retrieval grant.expiry`, `Bundle and retrieval grant.removal state`, `Bundle and retrieval grant.token digest`, `Bundle and retrieval grant.audience/recipient`, `Bundle and retrieval grant.issuing operator`. Track collection, delivery and availability separately.
- [ ] T022 [US3] Accept, list and inspect jobs in `zerver/views/compliance.py` and `zproject/urls.py`. Atomically persist validated scope, boundary, pin, waiting state and audit before dispatch on commit to the high-latency queue. Return the ID immediately and keep polling read-only.
- [ ] T023 [US3] Implement resumable leased pages in `zerver/worker/deferred_work_high_latency.py` and `zerver/lib/compliance_export.py`. Scan at the acceptance revision, merge live, archived and preserved rows, and use disk-backed indexed deduplication for message and support-table scans. Exercise duplicate events, expired leases and mid-page restart.
- [ ] T024 [US3] Produce contiguous native shards, required empty inventories, ID-remappable dependency closure, review-visible deletions and historical assets in `zerver/lib/compliance_export.py` using `zerver/lib/export.py` and the input format of `zerver/lib/import_realm.py`. Allowlist review fields, mark synthetic support and neutralize authentication material.
- [ ] T025 [US3] Write the source-ID manifest per contracts/bundle.md and verify references, counts, sizes and digests before atomic publication in `zerver/lib/compliance_export.py`. Distinguish known and unknown unavailable history from required missing inputs. Stream via encrypted private staging/storage on both backends and expose only sanitized collection errors.
- [ ] T026 [US3] Wire download-link, streaming fetch and logical deletion in `zerver/views/compliance.py` and `zproject/urls.py`. Check audience, current authority and expiry on use, disable caching and audit grant issuance, stream start, completion/interruption and deletion separately.
- [ ] T027 [US3] Reconcile stranded jobs, expiry, pin release and retryable physical removal in `zerver/management/commands/reconcile_compliance_exports.py`. Register periodic invocation in the deployment scheduler. Persist intent before storage I/O, record outcomes and preserve the history and independent delivery outcome.

## Phase 6 — US5 Account for evidence months later (P1)

**Independent test** — From a matter's JSON Lines export alone, reconstruct actor, scope, outcome and chronology after user and bundle deletion. Seed automated handoff events for this checkpoint and repeat with real deliveries after US4.

- [ ] T028 [P] [US5] Test list/export filters, frozen traversal during inserts, same-time ordering, secret exclusion and realm isolation in `zerver/tests/test_compliance_audit_api.py`.
- [ ] T029 [P] [US5] Exercise complete matter reconstruction from independent expected events in `zerver/tests/test_compliance_history.py`, covering overlapping holds, human/token/automated actions, retrieval, expiry and disposal.
- [ ] T030 [US5] Implement realm-scoped cursor queries and streamed JSON Lines with a frozen upper event ID in `zerver/actions/compliance_audit.py`. Apply identical matter and time filters to both response forms.
- [ ] T031 [US5] Register GET /audit and enforce current discovery authority in `zerver/views/compliance.py` and `zproject/urls.py`. Verify exported actor snapshots survive deletion and job operations cannot alter history.

## Phase 7 — US4 Deliver collections automatically (P2)

**Independent test** — A receiver acknowledges a callback and retrieves the bundle. Interrupt a weekly MinIO upload, edit an older message, then retry and run the next interval. Verify identical retry bytes, continuous coverage and attributable actions with silent token polling.

- [ ] T032 [P] [US4] Test destination and schedule CRUD, token polling/creation, revocation and confidential events against contracts/api.md in `zerver/tests/test_compliance_automation_api.py`.
- [ ] T033 [P] [US4] Test callback notice, recipient grant, verified S3 handoff, authorized private MinIO, denied egress/redirects and crash after remote success in `zerver/tests/test_compliance_delivery.py`.
- [ ] T034 [P] [US4] Test two weekly intervals, transient and final failure, disabled/resumed work, changed scope, old edits, deletions and channel moves in `zerver/tests/test_compliance_schedule.py`.
- [ ] T035 [US4] Implement destination versions, attempts and schedule records in `zerver/models/compliance.py` per data-model.md: `Destination and delivery attempt.Realm`, `Destination and delivery attempt.version`, `Destination and delivery attempt.method`, `Destination and delivery attempt.authorized endpoint`, `Destination and delivery attempt.region/bucket/prefix or callback recipient`, `Destination and delivery attempt.restricted encrypted secret reference`, `Destination and delivery attempt.sequence`, `Destination and delivery attempt.stable delivery ID`, `Destination and delivery attempt.next retry`, `Destination and delivery attempt.lease`, `Destination and delivery attempt.sanitized result`, `Destination and delivery attempt.acknowledgement time`, `Schedule.Realm`, `Schedule.matter`, `Schedule.operator`, `Schedule.scope`, `Schedule.destination`, `Schedule.enabled state`, `Schedule.weekly UTC anchor`, `Schedule.next due`, `Schedule.last acknowledged upper revision`, `Schedule.one pending job`, `Schedule.interval`.
- [ ] T036 [US4] Wire destination and schedule management in `zerver/views/compliance.py` and `zproject/urls.py`. Accept write-only secrets, bind immutable destination versions at export acceptance for configured and one-time receivers, cancel revoked authority, and reset baseline on scope change. Audit changes with redacted metadata.
- [ ] T037 [US4] Enforce authorized scheme, origin, port and resolved network at connection time in `zerver/lib/compliance_delivery.py` for HTTPS and boto3. Verify TLS, disable redirects/direct fallback and restrict private routes to explicitly authorized destinations.
- [ ] T038 [US4] Implement callback notices with recipient-bound grants and stable-key S3 uploads with completion, length and checksum verification in `zerver/lib/compliance_delivery.py`. Recheck feature, current operator, destination and availability before handoff. Preserve callback fetchability after acknowledgement and attribute actual fetch to receiver and initiator.
- [ ] T039 [US4] Implement schedule pins and bounded incremental selection in `zerver/lib/compliance_export.py`: full first baseline, then changed responsive records over the acknowledged interval. Include deletion and scope-exit dispositions without disclosing out-of-scope content.
- [ ] T040 [US4] Dispatch due intervals, leased attempts and crash recovery through `zerver/management/commands/reconcile_compliance_exports.py` and `zerver/worker/deferred_work_high_latency.py`. Deduplicate intervals, retry transient errors with bounded exponential backoff and jitter on identical published bytes, record final failure, and atomically acknowledge handoff, audit and advance the cursor. Suspend disabled work and reconcile on re-enable.

## Phase 8 — Polish and cross-cutting verification

- [ ] T041 [P] Document assignment, operator workflows and ordinary export consent in `starlight_help/src/content/docs/export-your-organization.mdx` following `docs/documentation/helpcenter.md`.
- [ ] T042 [P] Document Cloud pilot and Server 15.0 configuration, egress, encryption keys, availability, receiver deduplication, worker reconciliation and hold-safe rollback in `docs/production/compliance-export.md`. Define first-month reporting of distinct scheduled partner realms (3), incomplete-export escalations (0), and successful handoffs per accepted logical delivery job (≥99%), with pending jobs visible at cutoff.
- [ ] T043 Run the scenarios and commands in `specs/001-compliance-export-ediscovery/quickstart.md` including real import, MinIO, audit reconstruction and existing portability/retention regressions. Measure bounded query/page and memory use, writer lock waits and queue lag during concurrent sends, edits and bulk retention. Record results for rollout review and run API documentation checks and lint.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3. US3 supplies bundles and grants to US4. US5 needs the foundation event schema and US1 authorization for its API; its human-action reconstruction checkpoint uses US2 and US3. Complete US5 before US4 in priority order. US4 records delivery and schedule events through the same writer. Run final verification after both. Sequence edits to shared model, URL, view and OpenAPI files and generate each migration against the current migration head.

## Parallel execution examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T005 assignment tests and T006 authentication tests |
| US2 | T011 hold API tests and T012 preservation/concurrency tests |
| US3 | T019 job API tests and T020 native import tests |
| US5 | T028 audit API tests and T029 reconstruction fixture |
| US4 | T032 management API, T033 receiver and T034 schedule tests |

## Implementation strategy

Validate US1 as the delegation MVP with the token-management routes as its protected operations. Then validate preservation before collection, and native import before delivery. Use the US5 checkpoint to establish that history survives disposal. Finish by reconstructing the same matter with actual US4 delivery events and checking the rollout gates.
