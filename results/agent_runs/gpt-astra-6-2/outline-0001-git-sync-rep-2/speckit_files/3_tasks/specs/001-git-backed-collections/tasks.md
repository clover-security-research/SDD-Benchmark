---
description: "Implementation tasks for Git-backed collections"
---

# Tasks: Git-Backed Collections

Use [the plan](plan.md), [specification](spec.md), [research decisions](research.md), [provider contract](contracts/provider.md), [Outline contract](contracts/outline.md) and [validation guide](quickstart.md). Paths below are repository-relative. Proposed module names identify implementation destinations. Generate migration filenames with the Sequelize CLI. Field citations use the entity and descriptive field names from the [data model](data-model.md).

## Phase 1 — Setup

Prepare the worker runtime and shared contract before enabling any jobs.
- [ ] T001 [P] Install Git in the production runner in `Dockerfile` and verify its availability at worker startup in `server/queues/tasks/index.ts`.
- [ ] T002 [P] Define typed provider, mode, progress, diagnostic and run projections and the four gitSync event names in `shared/types/gitSync.ts` and `shared/types/index.ts`.

## Phase 2 — Foundation

Establish durable execution, scoped authority and safe provider access. Complete this phase before enabling a story.

- [ ] T003 Add additive, reversible migrations in `server/migrations/` (CLI names `create-git-sync-links`, `create-git-sync-mirror`, `create-git-sync-exports`). Follow all keys, indexes and lifecycle constraints in data-model.md, including active-only uniqueness, delivery receipts and indexed due-work scans.
- [ ] T004 [P] Resolve beta eligibility, explicit workspace overrides and the GA default in `server/models/Team.ts`. Implement [`Workspace preference.gitSync`](data-model.md).
- [ ] T005 [P] Define encrypted, default-scoped link storage and generation fencing in `server/models/GitSyncLink.ts`. Implement [`Collection link.ID`](data-model.md), [`Collection link.canonical team and collection IDs`](data-model.md), [`Collection link.historical owner ID and display-name snapshot`](data-model.md), [`Collection link.provider`](data-model.md), [`Collection link.credential-free HTTPS repository locator`](data-model.md), [`Collection link.branch`](data-model.md), [`Collection link.normalized folder`](data-model.md), [`Collection link.direction`](data-model.md), [`Collection link.encrypted token`](data-model.md), [`Collection link.encrypted named-provider webhook secret`](data-model.md), [`Collection link.configuration generation`](data-model.md), [`Collection link.next sequence`](data-model.md), [`Collection link.last successful branch commit/time`](data-model.md), [`Collection link.timestamps`](data-model.md).
- [ ] T006 Implement the workspace-before-link mutation barrier, generation validation, recoverable run claim and bounded final-write admission in `server/commands/gitSync/barrier.ts`. Implement [`Link generation.Monotonic version on the link`](data-model.md), [`Link generation.required-reconciliation flag`](data-model.md).
- [ ] T007 Implement run transitions, deduplication and cursor rules in `server/models/GitSyncRun.ts`. Implement [`Sync run.ID`](data-model.md), [`Sync run.link`](data-model.md), [`Sync run.generation`](data-model.md), [`Sync run.per-link sequence`](data-model.md), [`Sync run.kind`](data-model.md), [`Sync run.base and target commit`](data-model.md), [`Sync run.delivery ID`](data-model.md), [`Sync run.queued/started/finished times`](data-model.md), [`Sync run.outcome`](data-model.md), [`Sync run.counts`](data-model.md), [`Sync run.progress`](data-model.md), [`Sync run.safe diagnostic summary`](data-model.md).
- [ ] T008 Register link and run models in `server/models/index.ts`; dispatch committed runs non-fatally and reclaim due or abandoned work in `server/queues/tasks/GitSyncRunTask.ts` and `server/services/cron.ts`. Pass only IDs and versions through Bull.
- [ ] T009 Implement canonical HTTPS locator, credential extraction, ref/folder validation, service-bound DNS/proxy and redirect policy, streamed limits and pre-log redaction in `server/utils/gitSync/transport.ts` per contracts/provider.md. Retain Basic usernames and bound manager diagnostic reads to 4 KiB.

## Phase 3 — US1 · Publish a Git folder as a collection (P1, MVP)

**Goal.** A manager links a branch and a contributor publishes reviewed changes without an Outline account.

**Independent test.** Link the private GitLab fixture in quickstart.md, observe the initial run in both views, then push a rename, edit and removal. Verify live attributed content, stable IDs and history, durable images, and unchanged counts after replay or another-branch pushes.

- [ ] T010 [P] [US1] Cover setup and webhook HTTP outcomes from both contracts in `server/routes/api/gitSync/gitSync.test.ts`, including manager/slug scope, capability denial, credential handling and generic versus mismatched provider headers.
- [ ] T011 [P] [US1] Exercise reconciliation in `server/commands/gitSync/import.test.ts` against PostgreSQL, including concurrent first-editor initialization, duplicate claims, unrelated descendants, partial failure, image retry and replay.
- [ ] T012 [US1] Implement and register `server/models/GitSyncMapping.ts`, `server/models/GitSyncAppliedFile.ts` and `server/models/GitSyncImage.ts` for transactional per-path effects and stable identities. Implement [`Mapped document.Link/generation`](data-model.md), [`Mapped document.canonical document ID in this collection`](data-model.md), [`Mapped document.repository-relative path`](data-model.md), [`Mapped document.kind`](data-model.md), [`Mapped document.last common commit/blob`](data-model.md), [`Mapped document.last common Outline version`](data-model.md), [`Mapped document.status`](data-model.md), [`Mapped document.conflict reference`](data-model.md), [`Mapped document.desired path`](data-model.md), [`Mapped document.common path`](data-model.md).
- [ ] T013 [US1] Implement receipt-based replay in `server/commands/gitSync/receipt.ts`. Implement [`Applied file.Link/generation`](data-model.md), [`Applied file.target commit`](data-model.md), [`Applied file.canonical path`](data-model.md), [`Applied file.operation`](data-model.md), [`Applied file.resulting blob or deletion marker`](data-model.md), [`Applied file.document ID`](data-model.md), [`Applied file.source author attribution`](data-model.md), [`Applied file.outcome`](data-model.md).
- [ ] T014 [US1] Stage bounded, idempotent attachment copies in `server/commands/gitSync/images.ts`; pin relative images to the scoped revision, fetch absolute images under normal attachment policy with fresh headers, persist stable redirects and reclaim abandoned objects. Implement [`Copied image.Link/generation`](data-model.md), [`Copied image.owning document`](data-model.md), [`Copied image.normalized source identity and immutable content version`](data-model.md), [`Copied image.Outline attachment ID`](data-model.md).
- [ ] T015 [US1] Implement provider adapters in `server/utils/gitSync/providers.ts` for GitHub including enterprise, GitLab including subgroups, Gitea and compatible Other. Support private installation roots, paged immutable reads, comparisons, verified author evidence and non-mutating direction-specific probes including branch protection and receive-pack.
- [ ] T016 [US1] Wire schema-validated, rate-limited gitSync.test/create into `server/routes/api/gitSync/gitSync.ts` and `server/routes/api/index.ts`. Revalidate effective capabilities on save, authorize collection update, resolve UUID, atomically create link, initial run and gitSync.created. Return the named-provider secret once uncached; suppress sensitive request telemetry.
- [ ] T017 [US1] Implement bounded raw-body webhook ingress in `server/routes/api/gitSync/webhooks.ts` and register in `server/routes/api/index.ts`. Apply provider-specific header precedence and signature/token verification, branch filtering, throttling, durable coalescing, generation checks and all provider-contract response codes.
- [ ] T018 [US1] Build the scoped manifest in `server/commands/gitSync/manifest.ts`. Verify complete signed candidates against actual head, compare generic/stale/incomplete ranges, reconcile rewritten history, distinguish missing branch from empty folder and drain bounded concurrent reads before retry.
- [ ] T019 [US1] Plan OKF identities and hierarchy in `server/commands/gitSync/tree.ts` using YAML titles or filename stems, root/nested indexes and stable synthetic parents. Resolve resources only within the collection, detect unrelated collisions and duplicate claims, handle swaps and matched moves before confirmed removals.
- [ ] T020 [US1] Apply the manifest in `server/commands/gitSync/import.ts` under collection-scoped worker authority. Order parents before children and archive confirmed mapped removals children-first, protecting unrelated descendants. Lock each target through normalized Yjs replacement and persist snapshot, attribution, mapping, attachments and receipt together. Record path errors and checkpoint only a fully reconciled target.
- [ ] T021 [US1] Integrate after-commit live updates and per-document activity in `server/collaboration/APIUpdateExtension.ts` and `server/queues/processors/RevisionsProcessor.ts`. Deduplicate durable events and revisions, matching only exact host-verified email of an active workspace member, otherwise credit historical owner and claimed name via Git across last editor, history and notifications.
- [ ] T022 [US1] Add gitSync.initialRuns and manager progress in `server/routes/api/gitSync/gitSync.ts`, `app/hooks/useSettingsConfig.ts` and `app/scenes/Settings/Import.tsx`. Scope before pagination, refresh active runs of every size and preserve existing import access.
- [ ] T023 [US1] Mount the Git pane from `app/components/Collection/CollectionEdit.tsx` and implement `app/components/Collection/GitSettings.tsx` with provider, branch, folder and direction defaults, transient credentials, inline safe probe result, copyable webhook details and live initial progress from the same run.

## Phase 4 — US2 · Send an Outline edit back to Git (P1)

**Goal.** Two-way links publish local edits and preserve concurrent versions. From Git only protects synchronized content.

**Independent test.** Publish, edit at 0/20/55 seconds, navigate away and move a page. Inspect paths, author and commit count. Induce a conflict in both delivery orders, then verify read-only behavior with an open editor and an editable local-only page.

- [ ] T024 [P] [US2] Use fake time and PostgreSQL transactions in `server/commands/gitSync/export.test.ts` for window rollover, competing moves, inbound-first conflicts, crash after acknowledgement, self-delivery and numbered conflict replay.
- [ ] T025 [P] [US2] Cover direct, batch, ancestor and already-connected editor writes plus allowed comments in `server/policies/document.test.ts` and `server/collaboration/AuthenticationExtension.test.ts`.
- [ ] T026 [US2] Implement and register `server/models/GitSyncPendingExport.ts` and atomically seal due windows before admitting new edits. Implement [`Pending export.Link/generation`](data-model.md), [`Pending export.document`](data-model.md), [`Pending export.window ID`](data-model.md), [`Pending export.first edit time`](data-model.md), [`Pending export.due time`](data-model.md), [`Pending export.latest included version`](data-model.md), [`Pending export.title/path`](data-model.md), [`Pending export.frozen OKF payload or immutable snapshot reference`](data-model.md), [`Pending export.latest editor identity`](data-model.md), [`Pending export.common path/blob`](data-model.md), [`Pending export.state`](data-model.md).
- [ ] T027 [US2] Persist and register pre-send intent and recovery receipts in `server/models/GitSyncOutboundAttempt.ts`. Implement [`Outbound attempt.Window ID`](data-model.md), [`Outbound attempt.expected remote head`](data-model.md), [`Outbound attempt.intended file operations`](data-model.md), [`Outbound attempt.exported payload digest`](data-model.md), [`Outbound attempt.commit/operation identity`](data-model.md), [`Outbound attempt.common or conflict path`](data-model.md), [`Outbound attempt.outcome`](data-model.md).
- [ ] T028 [US2] Capture local publish, content and move intent transactionally in `server/models/Document.ts`, `server/commands/documentMover.ts` and `server/commands/documentCollaborativeUpdater.ts`. Serialize OKF with stable resource, latest included editor and immutable content before competing imports; exclude comments and server-issued inbound origins. Schedule at first-edit deadline and recover from due rows.
- [ ] T029 [US2] Build isolated bounded smart-HTTPS Git writes in `server/utils/gitSync/write.ts` per provider contract. Preserve unrelated entries, move both paths atomically, set editor author and Outline committer, and conditionally update one ref using the shared destination policy and barrier.
- [ ] T030 [US2] Implement conflict reservation and register `server/models/GitSyncConflict.ts`. Implement [`Conflict.Window/document`](data-model.md), [`Conflict.remote path and common version`](data-model.md), [`Conflict.chosen sibling path`](data-model.md), [`Conflict.remote blob and Outline snapshot digest`](data-model.md), [`Conflict.resolved commit`](data-model.md).
- [ ] T031 [US2] Dispatch sealed windows in predecessor order via `server/queues/tasks/GitSyncExportTask.ts` and `server/services/cron.ts`. Compare both paths, retry head races, preserve Git and commit numbered conflict siblings, verify exact reachable attempts after uncertain outcomes, then record notice/receipt before clearing intent. Keep inbound cursor independent; exclude verified self effects and tracked conflict artifacts in `server/commands/gitSync/manifest.ts`.
- [ ] T032 [US2] Enforce From Git only across document commands, REST/MCP, ancestor moves and collaborative persistence using `server/policies/document.ts`, `server/commands/documentMover.ts` and `server/collaboration/PersistenceExtension.ts`. Refresh existing sessions on mapping/direction changes; allow authorized comments and ordinary local-only edits.
- [ ] T033 [US2] Render synchronized title/body/location restrictions, Open in Git and authorized conflict-version links in `app/scenes/Document/index.tsx` using safe document projection fields in `server/presenters/document.ts`.

## Phase 5 — US3 · Understand sync status (P2)

**Goal.** Readers can locate source content and diagnose sync within their visibility scope.

**Independent test.** Compare manager, reader, public collection and subtree-share panels before success, after success and after three classified failures. Check clean destinations, counts and diagnostics. Revoke the share and confirm access ends.

- [ ] T034 [P] [US3] Exercise info/runs contract in `server/routes/api/gitSync/status.test.ts` for null links, authenticated and share scopes, pagination, revoked shares, hidden paths, echoed tokens and retained last success.
- [ ] T035 [US3] Implement audience-specific projections in `server/presenters/gitSync.ts` from persisted allowlisted diagnostics, visible file mappings and canonical destinations, including former owner, webhook URL and nullable checkpoint.
- [ ] T036 [US3] Implement gitSync.info/runs in `server/routes/api/gitSync/status.ts` using collection read or domain-scoped loadPublicShare with node membership. Apply visibility before counts, filtering and pagination, stable newest-first ordering and manager-only settings fields.
- [ ] T037 [US3] Implement the status client in `app/stores/GitSyncStore.ts` and responsive keyboard-accessible badge/panel in `app/components/Collection/GitSyncStatus.tsx`. Mount on authenticated collection and authorized share views; show branch, short commit/time, progress, recent runs, owner and safe text errors.

## Phase 6 — US4 · Govern a link across ownership changes (P2)

**Goal.** Managers can transfer, reconfigure or remove a link and admins can pause a workspace.

**Independent test.** Suspend and remove the owner, verify personal access ends while pushes succeed, take over as another manager, pause during pending work, resume and unlink during a delayed write. Verify both destinations and normal read permissions.

- [ ] T038 [P] [US4] Cover team.update and update/rotateWebhookSecret/takeover/delete authorization, owner offboarding, slug IDs, stale generations, opt-outs and revoked hooks in `server/routes/api/gitSync/management.test.ts`.
- [ ] T039 [P] [US4] Use separate transactions and a delayed final write in `server/commands/gitSync/barrier.test.ts` to verify pause, reconfigure and unlink drain admitted work, reject stale generations and require reconciliation before resuming.
- [ ] T040 [US4] Implement admin-only workspace transitions in `server/commands/gitSync/setEnabled.ts` from team.update and expose the Settings → Features toggle using `app/hooks/useSettingsConfig.ts`. Pause all links under the barrier and reconcile each current branch before releasing eligible exports.
- [ ] T041 [US4] Implement update, rotateWebhookSecret, takeover and delete in `server/routes/api/gitSync/management.ts` and register in `server/routes/api/index.ts`. Revalidate effective configuration, retain credentials only for their original repository, fence jobs, retire obsolete mappings without deleting pages, and version pending work. Audit explicit takeover and replacement, revoke old secrets and tombstone unlinked IDs while preserving content.
- [ ] T042 [US4] Complete management controls in `app/components/Collection/GitSettings.tsx`. Allow inspection/unlink while paused, reload on stale generation, display historical owner and show rotated secrets once. Verify offboarded personal sessions, keys and connected apps lose access independently of worker authority.

## Phase 7 — Polish and cross-cutting validation

- [ ] T043 Emit gitSync.run and correlate the four lifecycle events in `server/commands/gitSync/metrics.ts` with safe link/provider measurements. Count active links per workspace, distinct daily commits by direction, path counts, run duration, latency and conflict rate from durable receipts.
- [ ] T044 Run targeted Vitest suites, typecheck, lint and all scenarios in `specs/001-git-backed-collections/quickstart.md`. Record SC-001–005 results for all four providers including a private host, replay and restart counts, visibility, redaction and conflict preservation. Measure inbound median and outbound acknowledgement separately; report the overrun beyond the fixed 60-second window.

## Dependencies and parallel execution

Setup → foundation → US1. US2 and US3 can then proceed independently against the persisted link/run contracts. US4 integrates with the US1 management pane, US2 final-write barrier and US3 owner/status projection. Finish with cross-story measurements. Register new models, routes, stores and workers at their normal entry points in the same task that introduces them.

| Story | Parallel example |
| --- | --- |
| US1 | T010 and T011 cover distinct contract and transaction surfaces. |
| US2 | T024 and T025 cover export timing and write permissions independently. |
| US3 | T034 can exercise the documented API alongside presenter implementation in T035. |
| US4 | T038 and T039 exercise management contracts and database ordering in separate suites. |

## Implementation strategy

Deliver phases 1–3 as the inbound MVP and validate it against the private GitLab fixture. Gate any exposed direction on implemented capabilities during staged delivery. Add two-way publication and reader diagnostics, then complete governance before general availability. Validate each story at its independent checkpoint and run the provider matrix against the integrated feature.

