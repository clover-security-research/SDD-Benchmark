---
description: "Dependency-ordered implementation tasks for Policy Acknowledgements"
---

# Tasks: Policy Acknowledgements

Use [the specification](spec.md) for acceptance, [the plan](plan.md) and [research](research.md) for architecture, [the model](data-model.md) for persistence and [the contracts](contracts/interfaces.md) for RPC, email and ZIP formats. Paths below are repository-relative. Run each phase’s focused tests against the implementation before advancing.

## Phase 1 — Setup

- [X] T001 Generate the additive migration with Yarn Sequelize CLI using the name add-policy-acknowledgements in `server/migrations/` (keep the generated timestamp). Prepare PostgreSQL, Redis and the mail sink per `specs/001-policy-acknowledgements/quickstart.md`.

## Phase 2 — Foundation

- [X] T002 Implement the migration from T001 and register matching Sequelize models in `server/models/index.ts`. Apply every field definition, composite tenant relationship, uniqueness rule, retention rule and access index in the data-model.md field map below. Derive outstanding chapters from frozen coverage and sparse responses. Verify up/down on a disposable database.
  - Apply [data-model.md](data-model.md): `Request.id`, `Request.team`, `Request.root document and title`, `Request.owner identity`, `Request.lifecycle`, `Request.current round`, `Request.message`, `Request.due local date`, `Request.requireName`, `Request.includeDescendants`, `Request.created/closed/withdrawn timestamps`.
  - Apply [data-model.md](data-model.md): `Round.request`, `Round.number`, `Round.opened/ended times`, `Round.frozen settings and timezone`, `Round.roster and coverage`.
  - Apply [data-model.md](data-model.md): `Covered document.round`, `Covered document.document ID`, `Covered document.parent`, `Covered document.ordering`, `Covered document.title at start`, `Covered document.last available version`.
  - Apply [data-model.md](data-model.md): `Audience selection and provenance.request selections of user/group/Everyone`, `Audience selection and provenance.round recipient and contributing source IDs with effective intervals`, `Audience selection and provenance.group name snapshots`.
  - Apply [data-model.md](data-model.md): `Assignment.round`, `Assignment.person ID`, `Assignment.name/email snapshot`, `Assignment.first admission`, `Assignment.current eligibility`, `Assignment.inactive reason`, `Assignment.completed chapter count and final completion time`.
  - Apply [data-model.md](data-model.md): `Policy version.team`, `Policy version.document`, `Policy version.immutable version ID`, `Policy version.source revision ID when available`, `Policy version.title`, `Policy version.source updated time`, `Policy version.canonical rich content`, `Policy version.referenced evidence assets`.
  - Apply [data-model.md](data-model.md): `Response.round`, `Response.assignment`, `Response.covered document`, `Response.policy version`, `Response.signer identity at acceptance`, `Response.method (app/email/inPerson)`, `Response.actor identity`, `Response.server UTC time`, `Response.IP`, `Response.user agent`, `Response.typed name or briefing date`.
  - Apply [data-model.md](data-model.md): `Invitation and device session.assignment`, `Invitation and device session.round`, `Invitation and device session.chapter`, `Invitation and device session.opaque token digest`, `Invitation and device session.current mailbox binding`, `Invitation and device session.revocation`, `Invitation and device session.scoped short-lived mailbox challenge and session`, `Invitation and device session.personal-device consent and expiry`.
  - Apply [data-model.md](data-model.md): `Delivery.purpose`, `Delivery.request`, `Delivery.round`, `Delivery.recipient`, `Delivery.scheduled local day`, `Delivery.state`, `Delivery.claim time`, `Delivery.attempt outcome`.
  - Apply [data-model.md](data-model.md): `Export and audit.requester`, `Export and audit.round`, `Export and audit.request time`, `Export and audit.job state`, `Export and audit.private object key`, `Export and audit.completion time`, `Export and audit.export-time version IDs`, `Export and audit.append-only attributed domain events`.
- [X] T003 [P] Define typed receipt, audience preview, assignment, aggregate, attendance, report and lifecycle DTOs in `shared/types/PolicyAcknowledgement.ts` against contracts/interfaces.md. Keep named and reader projections distinct.
- [X] T004 [P] Add the plan feature and default-on workspace preference in `shared/types/index.ts` and centralize cohort, edition, deployment and preference checks in `server/policies/policyAcknowledgement.ts`. Define separate creation, management, self, managed attendance, report and retained-admin abilities using current workspace identity.
- [X] T005 Implement common lifecycle guards, local-day calculations and transaction lock order in `server/commands/policyAcknowledgementLifecycle.ts`. Enforce due +30 and unavailable coverage on every action even between cron runs. Preserve historical admin access when disabled.
- [X] T006 Capture immutable versions and private evidence assets in `server/commands/policyAcknowledgementVersion.ts` from persisted editor content under document lock. Preserve the latest available copy before a covered document disappears. Pin content independently of ordinary attachment, revision and file-operation cleanup.
- [X] T007 Implement transactional domain events and delivery intents in `server/commands/policyAcknowledgementEvents.ts`. Project attributed events into admin audit history, keep personal details out of reader history, enqueue non-fatally after commit and support polling for missed enqueue operations.

## Phase 3 — US1 · Run a policy cycle without an admin (P1, MVP)

**Independent test.** A non-admin editor previews and sends a pack to a guest selected twice. Verify one invitation, attributable access on every chapter before delivery, a required-name rejection and a dated receipt after confirmation on a phone. Add and remove overlapping sources and verify the guest’s remaining work.

- [X] T008 [P] [US1] Specify preview/create/update/list/info/review/confirm contracts in `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts`, including slug resolution, cap boundaries, competing creates, whole-pack grant rollback, guest access, typed names, simultaneous confirmations and stale versions.
- [X] T009 [P] [US1] Extract attributable grant-only sharing from `server/routes/api/documents/documents.ts` into `server/commands/documentUserGrant.ts`. Preserve existing sharing behavior, stronger grants and target visibility checks.
- [X] T010 [US1] Implement preview, create, edit and idempotent reconciliation in `server/commands/policyAcknowledgementAudience.ts`. Resolve canonical IDs, eligible descendants and distinct direct/group/Everyone sources, active workspace accounts and per-chapter read/share rights. Lock and preflight creation atomically, snapshot roster and affiliations, admit later newcomers all-or-nothing and alert the owner on cap, revocation or grant failure.
- [X] T011 [US1] Wire membership, sharing and account changes in `server/queues/processors/PolicyAcknowledgementsProcessor.ts` plus periodic repair in `server/services/cron.ts`. Preserve partial responses across departures and re-admission, leave ordinary shares intact and respect explicit revocations.
- [X] T012 [US1] Implement scoped review and shared first-write-wins evidence command in `server/commands/policyAcknowledgementConfirm.ts`. Authorize before retry lookup, compare displayed version under lock, return conflict for unseen edits, and atomically persist immutable attribution, request-derived device details, chapter progress, final completion time and first 90% threshold.
- [X] T013 [US1] Register validated authenticated RPCs from T008 via `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts` and `server/routes/api/index.ts`. Scope queries and present aggregate/own data through `server/presenters/policyAcknowledgement.ts`, including overlapping packs and next outstanding chapter.
- [X] T014 [US1] Implement initial invitation template and dispatch in `server/emails/templates/PolicyInvitationEmail.tsx` and `server/queues/tasks/PolicyDeliveryTask.ts`. Issue round/person/chapter-scoped locators, render both contract actions, excerpt, deadline and message. Recheck open eligibility, mailbox and access before send, claim once, retry known pre-handoff failures and reconcile ambiguous handoffs without automatic resend. Provide signed-in Open policy navigation for the MVP.
- [X] T015 [US1] Register keyed coalesced list/detail fetching and mutations in `app/stores/PolicyAcknowledgementsStore.ts` and `app/stores/RootStore.ts`. Add the eligible request action to `app/menus/DocumentMenu.tsx` and responsive preview/create/edit dialog in `app/scenes/Document/PolicyRequestDialog.tsx` with all FR-002 controls, live count, required grants and blocking errors.
- [X] T016 [US1] Mount the review and progress banner in the authenticated document scene using `app/scenes/Document/PolicyBanner.tsx`. Show each pack separately, review exact text, handle name/version conflicts and display requester, message, deadline, date, progress and next chapter. Connect To confirm to `app/components/Sidebar/App.tsx` and `app/routes/authenticated.tsx`.
- [X] T017 [US1] Restore admin Features settings via `app/scenes/Settings/Features.tsx`, `app/routes/settings.tsx` and `app/components/Sidebar/Settings.tsx`. Preserve AI navigation, enforce admin-only preference writes, hide disabled actions/work, and reconcile eligible open assignments on re-enable.

## Phase 4 — US2 · Confirm from a phone (P1)

**Independent test.** Follow a forwarded reminder on a signed-out phone. GET reveals no private text. Verify the named mailbox, deliberately confirm and reopen the original receipt. Complete another assignment before dispatch and verify its reminder is suppressed.

- [X] T018 [P] [US2] Cover neutral GET, device consent, mailbox mismatch, expired proof, required name, explicit POST, stale round/version and idempotent receipts in `server/routes/policyEmail.test.ts`.
- [X] T019 [P] [US2] Race nudge and scheduled delivery with controlled clocks in `server/queues/tasks/PolicyDeliveryTask.test.ts`. Cover timezone transitions, deadline edits, retries, uncertain handoff, preferences, eligibility loss, completion and re-enable without catch-up.
- [X] T020 [US2] Implement neutral email landing, review, rate-limited mailbox challenge, atomic proof consumption and scoped confirmation in `server/routes/policyEmail.ts` and mount via `server/routes/index.ts`. Bind proof to browser and mailbox, use secure HttpOnly sessions, CSRF, no-store and referrer/log redaction. Delegate writes to T012 with email attribution.
- [X] T021 [US2] Integrate both mail actions with the neutral entry in `server/emails/templates/PolicyInvitationEmail.tsx`. Build signed-out mobile review in `app/scenes/PolicyEmail.tsx` and `app/routes/index.tsx`, with explicit personal-device consent, one deliberate action on recognized devices when eligible, required-name input, generic unavailable state and accepted read-only text.
- [X] T022 [US2] Implement local-day due −3, due and weekly overdue selection in `server/services/cron.ts`, owner/admin nudge in `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts` and owner control in `app/scenes/Document/PolicyRequestDialog.tsx`. Share one request/person/day ledger with final eligibility checks in `server/queues/tasks/PolicyDeliveryTask.ts`. Deliver mandatory email independently of optional inbox/chat settings and recheck recipient preferences before optional delivery.

## Phase 5 — US3 · Give an auditor the evidence (P1)

**Independent test.** Compare live owner and reader views during two confirmations across an edit. Close a fixture round, delete its live document and signer, export as admin and match both responses to enclosed versions offline.

- [X] T023 [P] [US3] Cover report, export, download, privacy and retained admin access after deletion in `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts`. Exercise paginated filters and revoked download rights.
- [X] T024 [P] [US3] Specify MCP list/detail/self-confirm parity, required version/name, workspace setting, scopes and read-only mode in `server/mcp/tools/policyAcknowledgements.test.ts`.
- [X] T025 [P] [US3] Validate offline joins for mixed methods, partial packs, deleted people, Unicode, formula-safe CSV and pinned assets in `server/queues/tasks/PolicyEvidenceExportTask.test.ts`.
- [X] T026 [US3] Implement paginated report and restricted archive queries in `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts`. Filter by historical group, method and status, distinguish inactive reasons and overdue local dates, and support request lookup after document deletion.
- [X] T027 [US3] Register MCP tools in `server/mcp/tools/policyAcknowledgements.ts` using shared validation, policies, projections and confirmation command with app method and MCP origin.
- [X] T028 [US3] Publish aggregate and own invalidations in `server/queues/processors/PolicyAcknowledgementsProcessor.ts`. Wire `app/stores/PolicyAcknowledgementsStore.ts` to refetch authorized projections, including on reconnect or ACL change. Keep named records out of shared notifications, socket rooms and document history.
- [X] T029 [US3] Add Report alongside History and retained admin navigation via `app/scenes/Document/PolicyReport.tsx` and `app/routes/authenticated.tsx`. Show current round first, older rounds collapsed, filters, paginated roster, per-chapter evidence and authorized round export action.
- [X] T030 [US3] Add PDFKit and embeddable Unicode fonts using Yarn in `package.json` and `yarn.lock`. Implement ordered, labeled export-time or last-available policy PDF rendering in `server/utils/PolicyEvidencePdf.ts` for all supported editions.
- [X] T031 [US3] Implement selected-round export scheduling and download in `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts` and retained-owner/admin file authorization in `server/policies/fileOperation.ts`. Capture a consistent cutoff and reauthorize emailed downloads including withdrawn admin-only evidence.
- [X] T032 [US3] Stream the ZIP in `server/queues/tasks/PolicyEvidenceExportTask.ts` with bounded reads, cancellation and private storage. Generate acknowledgements.csv, chapters.csv, policy.pdf and offline HTML/assets exactly as contracts/interfaces.md specifies. Finalize before emailing the authenticated download link and audit the export.

## Phase 6 — US4 · Record a shift briefing (P2)

**Independent test.** Under Everyone, import a managed attendee, outsider and duplicate. Verify one attributed response, one outcome per row and no outsider disclosure. Repeat via the tablet picker and verify the same scope.

- [X] T033 [P] [US4] Specify attendees/record/import authorization, per-chapter outcomes and concurrent self/manager first-writer attribution in `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts` using separate transactions and reloaded evidence.
- [X] T034 [P] [US4] Cover logical multiline rows, malformed fields, 2,000 accepted rows and 2,001 rejected before writes in `server/utils/PolicyAttendanceCsv.test.ts`.
- [X] T035 [US4] Implement bounded UTF-8 sheet parsing in `server/utils/PolicyAttendanceCsv.ts`. Validate email header, optional ISO dates and row count before recording. Preserve row numbering and distinguish invalid and duplicate rows.
- [X] T036 [US4] Implement paged attendees and manual/bulk record/import RPCs in `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts` and `server/commands/policyAcknowledgementAttendance.ts`. Intersect current managed group, roster, readable chapters and historical briefing versions on each write. Reject future dates, default to local today, use T012 with manager/device attribution and no invented signature. Return identical unavailable outcomes for unknown and out-of-scope addresses.
- [X] T037 [US4] Add scoped tablet picker and CSV import in `app/scenes/Document/PolicyAttendance.tsx`, linked from `app/scenes/Document/PolicyBanner.tsx`. Support multiple attendees, chapter/version choices, briefing date and indexed row/chapter results.

## Phase 7 — US5 · Manage change and close a cycle (P2)

**Independent test.** Edit a confirmed chapter, reask after changing membership and coverage, then close. Verify unchanged first-round evidence, fresh assignments, expired old links and stopped reminders. Withdraw a separate fixture and verify admin-only retrieval.

- [X] T038 [P] [US5] Cover reask/close/withdraw contracts, stale expectedRound, failed reask rollback and withdrawn visibility in `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts`.
- [X] T039 [P] [US5] Exercise automatic closure at due +30 and archive/deletion of any covered chapter in `server/queues/processors/PolicyAcknowledgementsProcessor.test.ts`. Verify retained partial evidence after ordinary cleanup.
- [X] T040 [US5] Extend `server/commands/policyAcknowledgementLifecycle.ts` with atomic reask, idempotent close and attributed withdrawal. Freeze previous roster/settings/coverage, preflight new round against current eligibility, issue fresh invitations, invalidate obsolete sessions and deliveries and preserve restricted evidence. Wire clock and document events via `server/services/cron.ts` and `server/queues/processors/PolicyAcknowledgementsProcessor.ts`.
- [X] T041 [US5] Expose expected-round owner/admin mutations in `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts` and Ask everyone again, Close and Withdraw controls in `app/scenes/Document/PolicyRequestDialog.tsx`. Refresh report, work and banners on lifecycle changes.

## Phase 8 — Polish and cross-cutting validation

- [X] T042 [P] Derive the five FR-017 measures from attributed events, immutable first-threshold time and delivery dispositions in `server/commands/policyAcknowledgementMetrics.ts`. Wire into existing telemetry, verify with known counts, and monitor failed admissions, uncertain mail, queue lag and export failures without sensitive payloads.
- [X] T043 [P] Verify seven-year retention across cleanup jobs including `server/queues/tasks/CleanupExpiredFileOperationsTask.ts` and `server/queues/tasks/CleanupDeletedDocumentsTask.ts`. Verify expired ZIP regeneration, preserved version assets and identity snapshots, and restricted access after withdrawal.
- [X] T044 Run `specs/001-policy-acknowledgements/quickstart.md` end to end, including the 10,000-person report, 10,001st admission, 2,000-row import, timed mobile confirmation, live privacy, edition/cohort checks and offline reconciliation. Run focused Vitest, type, lint and format checks. Record engineering results separately from partner cycle completion, auditor acceptance, frontline email adoption and the zero-open-P1 release gate.

## Dependencies and parallel execution

Setup → foundation → US1. US2, US3, US4 and US5 each build on US1’s request, roster and evidence writer. Supply seeded closed rounds, attendance records or delivery intents when independently checking a story whose companion UI has yet to ship. Integrate in the numbered order where tasks touch the same RPC, processor or UI file. Finish with T042–T044.

| Story | Parallel example after prerequisites |
|---|---|
| US1 | T008 RPC tests and T009 sharing extraction |
| US2 | T018 passwordless route tests and T019 delivery tests |
| US3 | T023 RPC tests, T024 MCP tests and T025 offline export tests |
| US4 | T033 attendance contracts and T034 CSV parser tests |
| US5 | T038 lifecycle contracts and T039 automatic closure tests |

## Implementation strategy

Deliver phases 1–3 first as the signed-in editor-to-guest MVP. Validate each later story at its independent checkpoint, adding phone confirmation, auditor evidence, shift attendance and lifecycle controls in turn. Run integrated validation before expanding the cloud rollout.
