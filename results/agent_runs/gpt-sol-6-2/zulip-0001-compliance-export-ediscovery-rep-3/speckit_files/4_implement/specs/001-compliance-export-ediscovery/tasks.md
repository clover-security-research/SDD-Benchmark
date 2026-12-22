---

description: "Implementation tasks for Compliance Export & eDiscovery"
---

# Tasks — Compliance Export & eDiscovery

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [bundle contract](contracts/bundle.md), and [quickstart](quickstart.md).

**Format** — Repository-relative paths identify implementation targets. [P] marks tasks that can run alongside the named peer tasks after their prerequisites. [USn] identifies the corresponding story.

**Planning decisions** — Put shared authorization and audit writes in the foundation, credential administration with automation in US4, and audit export in US5. Use the single planned backend suite `zerver/tests/test_compliance.py` and serialize edits to that file. The spec’s independent acceptance scenarios and the plan’s verification requirements drive the test tasks. Use the existing Zulip Django/PostgreSQL, queue, storage, TypeScript and Handlebars infrastructure.

## Phase 1 — Setup

- [X] T001 Define disabled-by-default deployment activation, hosted retention and worker limits in `zproject/default_settings.py`, using the operational defaults in `specs/001-compliance-export-ediscovery/research.md`.
- [X] T002 Document local test-realm enrollment, isolated review storage and approved test receiver prerequisites in `docs/production/compliance-export.md` using `specs/001-compliance-export-ediscovery/quickstart.md`.

## Phase 2 — Foundational

- [X] T003 Register realm enrollment in `zerver/models/compliance.py` and `zerver/models/__init__.py`, with additive migration `zerver/migrations/0819_compliance_foundation.py`. Implement the design in `data-model.md` for `Realm enrollment.Realm`, `Realm enrollment.enabled flag`, `Realm enrollment.protected compliance group ID` and `Realm enrollment.bundle retention setting`. Bootstrap existing and new realms with protected empty groups and disabled access in the migration and `zerver/lib/server_initialization.py`.
- [X] T004 Add fail-closed deployment, enrollment, active-account, direct-membership, owner delegation and realm-scoped object guards in `zerver/lib/compliance_auth.py` and `zerver/decorator.py`. Keep preservation checks independent of access activation.
- [X] T005 Add append-only audit model and transactional event writer in `zerver/models/compliance.py`, `zerver/actions/compliance_audit.py` and `zerver/migrations/0820_compliance_audit.py`. Implement the definitions in `data-model.md` for `Compliance audit entry.Realm`, `Compliance audit entry.ordered ID`, `Compliance audit entry.UTC timestamp`, `Compliance audit entry.actor type and immutable identity`, `Compliance audit entry.credential ID`, `Compliance audit entry.event kind`, `Compliance audit entry.matter`, `Compliance audit entry.canonical scope`, `Compliance audit entry.job ID`, `Compliance audit entry.destination ID` and `Compliance audit entry.outcome`. Enforce idempotent writes across retries and preserve attribution after account/resource deletion.

## Phase 3 — User Story 1 — Delegate discovery authority (P1, MVP)

**Goal** — Owners can delegate compliance access to ordinary members.

**Independent test** — Enroll a realm, add an ordinary member and verify access to the compliance panel while their existing administrative privileges remain the same. Revoke access and verify denial for that member and an administrator outside the group. Exercise job and credential revocation against the same roles when US3 and US4 land.

- [X] T006 [P] [US1] Write delegation contract and permission regression tests in `zerver/tests/test_compliance.py` for owner GET/PATCH, eligibility, protected group operations, owner/admin non-inheritance, realm isolation and disabled activation.
- [X] T007 [P] [US1] Write panel visibility and delegation interaction tests in `web/tests/settings_compliance.test.cjs`.
- [X] T008 [US1] Implement owner-only delegation inventory and atomic membership updates from `specs/001-compliance-export-ediscovery/contracts/api.md` in `zerver/actions/user_groups.py`, `zerver/views/compliance_operators.py` and `zproject/urls.py`. Protect the system group across generic mutation paths and expose a transactional removal hook for US4 credential revocation.
- [X] T009 [US1] Add authorized web settings navigation, minimal operator panel and owner delegation controls in `web/src/settings_org.ts`, `web/templates/settings_overlay.hbs`, `web/src/settings_compliance.ts` and `web/templates/settings_compliance.hbs`.

## Phase 4 — User Story 2 — Preserve evidence for a matter (P1)

**Goal** — Confidential overlapping holds preserve custodian-authored evidence through destructive operations.

**Independent test** — Apply two holds, edit and delete evidence, run expiry and hard purge, and delete the custodian. Verify normal deletion and no custodian notices, inspect preserved evidence after the first release, and verify ordinary cleanup eligibility after the final release.

- [X] T010 [P] [US2] Write hold list/create/release contract tests for overlap, realm validation, confidentiality and idempotent release in `zerver/tests/test_compliance.py`.
- [X] T011 [P] [US2] Add destructive-path regression scenarios covering retention races, active holds during disablement, overlapping references, deleted identities and blob cleanup in `zerver/tests/test_retention.py`.
- [X] T012 [US2] Implement hold, evidence, participation schemas and indexes in `zerver/models/compliance.py` and `zerver/migrations/0821_compliance_preservation.py`. Implement the definitions in `data-model.md` for `Matter and hold.Matter reference scoped to realm`, `Matter and hold.hold ID`, `Matter and hold.created/released timestamps and actors`, `Matter and hold.hold-custodian join with stable identity`, `Preserved evidence.Source message ID`, `Preserved evidence.author identity`, `Preserved evidence.original send time`, `Preserved evidence.conversation identifiers`, `Preserved evidence.immutable retained record/dependency versions`, `Preserved evidence.per-hold references`, `Participation history.Realm`, `Participation history.user ID`, `Participation history.channel or DM recipient`, `Participation history.validity boundaries in message ordering` and `Participation history.provenance`.
- [X] T013 [US2] Implement lock ordering, prospective activation, overlapping holds, immutable evidence and blob references, account tombstones, final release and atomic auditing in `zerver/actions/compliance_holds.py` and `zerver/lib/compliance_preservation.py`.
- [X] T014 [US2] Enforce preservation before edits and destructive operations in `zerver/actions/message_edit.py`, `zerver/actions/message_delete.py`, `zerver/actions/users.py`, `zerver/lib/retention.py` and `zerver/management/commands/delete_old_unclaimed_attachments.py`. Cover hard purge and account scrubbing while preserving ordinary visibility and respecting independent capture pins.
- [X] T015 [US2] Record authoritative message-time participation and backfill provable history in `zerver/lib/compliance_participation.py`, `zerver/actions/message_send.py` and `zerver/actions/streams.py`. Resolve DMs from recipient data and carry unknown channel intervals forward for capture validation.
- [X] T016 [US2] Wire confidential hold routes and settings controls in `zerver/views/compliance_holds.py`, `zproject/urls.py`, `web/src/settings_compliance.ts` and `web/templates/settings_compliance.hbs`.

## Phase 5 — User Story 3 — Export and review responsive evidence (P1)

**Goal** — Produce a complete scoped bundle that restores into a compatible clean Zulip instance.

**Independent test** — Export known public, private, direct and held-deleted evidence with overlapping custodians, no consent and multiple chunks. Restore and compare expected IDs and dependencies. Check explicit filters and a successful empty bundle, then force a missing required file and verify job failure and unavailable download.

- [X] T017 [P] [US3] Write job and interactive download contract tests in `zerver/tests/test_compliance.py` for scope validation, pagination, cross-realm isolation, state transitions, worker recovery and immediate grant revocation.
- [X] T018 [P] [US3] Write bundle and clean-restore contract tests in `zerver/tests/test_import_export.py` for private/DM scope, held edits, reactions, attachments, identity closure, chunk boundaries, empty results, missing evidence and secret exclusion.
- [X] T019 [US3] Define job, capture, bundle and grant records in `zerver/models/compliance.py` and `zerver/migrations/0822_compliance_exports.py`. Implement the definitions in `data-model.md` for `Export job.Sequential DB-generated ID`, `Export job.realm`, `Export job.requester identity and optional credential or schedule ID`, `Export job.matter`, `Export job.canonical custodian/channel scope and bounds`, `Export job.capture time`, `Export job.state`, `Export job.sanitized failure code`, `Capture and bundle.Job`, `Capture and bundle.attempt generation`, `Capture and bundle.manifest digest`, `Capture and bundle.storage key`, `Capture and bundle.size`, `Capture and bundle.created/available/expiry timestamps`, `Capture and bundle.staged evidence rows and file pins`, `Download grant.Verifier`, `Download grant.job and bundle generation`, `Download grant.bound operator or recipient ID` and `Download grant.expires/revoked timestamps`.
- [X] T020 [US3] Implement canonical scope validation, transactional job creation and audit, browse and logical deletion in `zerver/actions/compliance_jobs.py`, `zerver/views/compliance_jobs.py` and `zproject/urls.py`. Enqueue capture after commit and synchronously invalidate hosted access on deletion.
- [X] T021 [US3] Freeze scope in a consistent database snapshot using bounded ID ranges, message-time participation and held evidence in `zerver/lib/compliance_capture.py`. Apply original UTC send bounds, enforce channel-only/DM behavior and materialize deduplicated reference closure and durable file pins. Fail visibly on ambiguous required history or missing required evidence.
- [X] T022 [US3] Package the frozen projection using logical export helpers in `zerver/lib/compliance_bundle.py` and `zerver/lib/export.py`. Implement `specs/001-compliance-export-ediscovery/contracts/bundle.md`, including allowlisted evidence, empty restore data, manifest version, scope, counts and digests, and path/schema/reference preflight.
- [X] T023 [US3] Implement compatible review import preflight and ID/upload remapping in `zerver/lib/import_realm.py` and `zerver/management/commands/import.py`. Preserve retained versions and source attribution, disable source authentication credentials, and verify a locally provisioned reviewer can access the restored scope.
- [X] T024 [US3] Add encrypted private storage and bounded, generation-fenced background capture and packaging in `zerver/lib/compliance_storage.py`, `zerver/lib/upload/local.py`, `zerver/lib/upload/s3.py` and `zerver/worker/deferred_work_high_latency.py`. Publish only after validation and durable upload, enforce realm backpressure, and expose sanitized failures and capture-load measurements.
- [X] T025 [US3] Serve short-lived operator-bound grants with live authorization, private no-store streaming and atomic retrieval auditing before bytes in `zerver/lib/compliance_download.py`, `zerver/views/compliance_jobs.py` and `zproject/urls.py`.
- [X] T026 [US3] Reconcile missed wakeups, expired claims and abandoned staging; expire hosted access and reclaim pending objects in `zerver/management/commands/reconcile_compliance.py` and `zproject/settings.py`. Preserve generation fencing and keep ordinary realm exports compatible.
- [X] T027 [US3] Add job scope entry, status, hosted expiry, download and deletion controls in `web/src/settings_compliance.ts` and `web/templates/settings_compliance.hbs`.

## Phase 6 — User Story 4 — Automate delivery (P2)

**Goal** — Deliver one-off and recurring jobs to approved destinations and support attributable scoped automation.

**Independent test** — Deliver a completion callback and authenticate its fetch. Run a weekly MinIO delivery through a transient outage and duplicate dispatch, then verify contiguous intervals and distinct generation/delivery status. Verify revoked credentials fail and routine credential polling leaves no audit entry.

- [X] T028 [P] [US4] Write destination, schedule and credential API contract tests in `zerver/tests/test_compliance.py` covering issuer inventory, owner removal, re-addition, scoped Bearer authentication, polling and pause/resume.
- [X] T029 [P] [US4] Write callback and S3 delivery contract/worker tests in `zerver/tests/test_compliance_delivery.py` for recipient proof, immutable delivery IDs/keys, approved egress, duplicate dispatch, retry, expiry, deletion and interval recovery.
- [X] T030 [US4] Add automation and delivery schemas in `zerver/models/compliance.py` and `zerver/migrations/0823_compliance_delivery.py`. Implement the definitions in `data-model.md` for `Automation credential.Public credential ID`, `Automation credential.realm`, `Automation credential.issuing operator`, `Automation credential.label`, `Automation credential.digest`, `Automation credential.created/revoked timestamps`, `Destination revision.Realm`, `Destination revision.approved recipient/principal`, `Destination revision.delivery kind`, `Destination revision.exact endpoint and bucket/prefix/region as applicable`, `Destination revision.approval/revocation status`, `Destination revision.encrypted secret refs`, `Schedule.Realm`, `Schedule.configuring operator attribution`, `Schedule.destination revision`, `Schedule.scope`, `Schedule.weekly boundary`, `Schedule.next interval start`, `Schedule.state`, `Delivery attempt.Job`, `Delivery attempt.destination revision`, `Delivery attempt.delivery ID`, `Delivery attempt.attempt number`, `Delivery attempt.lease`, `Delivery attempt.retry deadline`, `Delivery attempt.next attempt time` and `Delivery attempt.sanitized result`.
- [X] T031 [US4] Implement one-time secrets, scoped Bearer job authentication, credential inventory and revoke routes in `zerver/lib/compliance_auth.py`, `zerver/actions/user_groups.py`, `zerver/views/compliance_credentials.py`, `zerver/views/compliance_jobs.py` and `zproject/urls.py`. Revoke on removal, audit lifecycle and job creation, and keep credentials out of sessions.
- [X] T032 [US4] Load deployment-approved immutable realm destinations, encrypted secret references and safe inventory in `zerver/lib/compliance_destinations.py`, `zerver/views/compliance_delivery.py`, `zproject/default_settings.py` and `zproject/urls.py`. Apply connection-time approval, verified TLS, redirect blocking and isolated egress including approved self-hosted stores.
- [X] T033 [US4] Implement HTTPS notice and recipient-bound redemption, and S3 upload with stable keys and digest verification in `zerver/lib/compliance_delivery.py` and `zerver/lib/compliance_download.py`. Follow the payload and acknowledgement rules in `specs/001-compliance-export-ediscovery/contracts/api.md` and keep secrets out of payloads and diagnostics.
- [X] T034 [US4] Implement durable delivery claims, restart recovery, transient retry/backoff, terminal outcomes, cancellation/fencing and atomic outcome audit in `zerver/actions/compliance_delivery.py`, `zerver/worker/deferred_work.py`, `zerver/actions/compliance_jobs.py` and `zerver/management/commands/reconcile_compliance.py`. Keep generation and delivery statuses independent and honor opt-in early hosted cleanup after the promised fetch window.
- [X] T035 [US4] Implement UTC weekly interval scheduling, pause/resume routes, attributed principals, one outstanding interval and compare-and-swap advancement after confirmed delivery in `zerver/actions/compliance_schedules.py`, `zerver/views/compliance_delivery.py`, `zerver/management/commands/reconcile_compliance.py` and `zproject/urls.py`. Recheck authority on each run and retain the failed interval for retry or regeneration.
- [X] T036 [US4] Add approved-destination selection, schedule controls, credential inventory and separate generation/delivery status in `web/src/settings_compliance.ts` and `web/templates/settings_compliance.hbs`.

## Phase 7 — User Story 5 — Reconstruct a matter lifecycle (P2)

**Goal** — Export a stable custody record after underlying resources are gone.

**Independent test** — Create and release a hold, issue and use automation credentials, deliver and retrieve evidence, delete the bundle, and reconstruct actor, matter, scope, destination and time from the filtered ledger. Verify the other realm cannot inspect the job, redeem its grant or read the ledger.

- [X] T037 [P] [US5] Write audit API and post-deletion custody tests in `zerver/tests/test_compliance.py` covering all required events, idempotency, polling exclusion, attribution, no secrets, cross-realm access and pagination while writes continue.
- [X] T038 [P] [US5] Write audit export control and pagination tests in `web/tests/settings_compliance.test.cjs`.
- [X] T039 [US5] Implement interactive realm-scoped audit export with matter/time filters and ordered cursor bounded by the first page’s upper ID in `zerver/views/compliance_audit.py` and `zproject/urls.py`. Return copied attribution after bundle, job, or account deletion.
- [X] T040 [US5] Expose ledger export and filters in `web/src/settings_compliance.ts` and `web/templates/settings_compliance.hbs`.

## Phase 8 — Polish and cross-cutting verification

- [X] T041 [P] Publish API and browser authorization semantics, envelopes and feature-level changes in `zerver/openapi/zulip.yaml`, and the generated `api_docs/unmerged.d/ZF-XXXXXX.md` entry using `tools/create-api-changelog` per `.claude/rules/api-changelog.md`.
- [X] T042 [P] Document owner delegation, holds, scope, clean review import, automation and custody in `starlight_help/src/content/docs/compliance-export.mdx` and `docs/production/export-and-import.md`.
- [X] T043 Run lint, targeted backend and Node suites and the browser, restore and controlled delivery scenarios in `specs/001-compliance-export-ediscovery/quickstart.md`. Verify UI states with `.claude/rules/ui-testing.md` and confirm ordinary session and portability workflows.
- [X] T044 Add rollout instructions to `docs/production/compliance-export.md` for additive migrations with access off, Cloud enrollment for three design partners, continued active hold enforcement on disablement, and measurement of SC-001 through SC-004 before general self-hosted availability targeted for 15.0.

## Dependencies and execution order

- Phase 1 → Phase 2 → US1 → US2 → US3 → US4 → US5 → Phase 8 is the delivery order. US2 uses shared authorization and audit plus US1 delegation for its end-to-end check. US3 consumes the US2 preservation and participation interfaces. US4 needs US3 job lifecycle, storage and grants. US5 can start against seeded audit events after Phase 2, with full custody validation after US4.
- Write each story’s tests before its implementation, verify the relevant failures and run the independent scenario after integration. Within a story, follow task ID order outside the explicit parallel groups. Serialize schema migrations and edits to the shared model, test, routes and settings files.
- T041 and T042 can run concurrently once the interfaces are stable. Complete T043 before pilot rollout.

## Parallel examples by story

| Story | Concurrent tasks |
| --- | --- |
| US1 | T006 backend delegation and T007 Node settings tests |
| US2 | T010 hold API and T011 retention regression tests |
| US3 | T017 job API and T018 bundle/restore tests |
| US4 | T028 automation API and T029 transport/worker tests |
| US5 | T037 ledger API and T038 Node export tests |

## Implementation strategy

1. Deliver setup, foundation and US1 as the first independently demonstrable increment. Verify delegation and current-role enforcement with the feature gated to an enrolled test realm.
2. Deliver confidential preservation and then scoped restore to complete the P1 workflow. Use the held-evidence fixture to prove review fidelity.
3. Add scheduled delivery and scoped credentials, then validate external custody reconstruction from the ledger. Complete cross-cutting verification before enabling the Cloud pilot.


## Implementation decisions and verification

- The operator group uses private direct membership rows. Generic group listings,
  activity events, and portability exports exclude those rows.
- Capture uses send-time participation records and existing subscription audit
  boundaries to establish older channel membership. Capture fails closed when
  required history cannot be established.
- Hosted archives use authenticated encryption in private storage. The review
  bundle preserves source attribution and retained versions as a versioned
  extension alongside the logical import data.
- Verified an independent worker capture and duplicate wakeup, clean-review
  import with channel and DM evidence and remapped attachments, desktop and
  mobile settings, a controlled TLS callback and retry, and checksum-verified
  duplicate delivery to MinIO through an isolated test proxy. Deployment
  enrollment and pilot metrics remain rollout activities.
