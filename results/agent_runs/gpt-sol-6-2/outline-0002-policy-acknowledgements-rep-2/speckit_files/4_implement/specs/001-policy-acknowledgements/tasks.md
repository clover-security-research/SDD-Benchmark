---
description: "Implementation tasks for Policy Acknowledgements"
---

# Tasks — Policy Acknowledgements

**Inputs** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md), [research](research.md), [interface contract](contracts/interfaces.md), and [quickstart](quickstart.md).

Paths are relative to the repository root. Proposed filenames identify where to put new code. Generate migration timestamps with Sequelize CLI. Entity and field citations use the logical names in the data model. Use the focused integration suites named in the quickstart to verify the specification’s acceptance scenarios. A [P] marker identifies work that can proceed alongside the indicated peer tasks once their prerequisites are ready.

## Phase 1 — Setup

- [X] T001 Provision the supported Node/Yarn, PostgreSQL, Redis, SMTP capture and private local storage environment using `package.json`, `docker-compose.yml`, and `specs/001-policy-acknowledgements/quickstart.md`.

## Phase 2 — Foundations

- [X] T002 Create the schema, indexes, and model registration in `server/migrations/<timestamp>-create-policy-acknowledgements.js`, `server/models/PolicyAcknowledgement.ts`, and `server/models/index.ts`. Apply [data-model.md](data-model.md) to **Policy request.Workspace**, **Policy request.root document UUID**, **Policy request.owner UUID and historical owner label**, **Policy request.state**, **Policy request.current round**, and **Policy request.closure reason and time**. Apply the same model to **Covered document.Request**, **Covered document.canonical document UUID**, **Covered document.order**, **Covered document.root marker**, **Active coverage.Document UUID**, **Active coverage.request**, **Audience rule.Request**, **Audience rule.source kind and source UUID for user or group**, **Round.Request**, **Round.ordinal**, **Round.start/end**, **Round.workspace time zone**, **Round.due date**, **Round.message**, **Round.typed-name requirement**, and **Round.open/closed participation metadata**. Persist starting snapshot references and isolate evidence from live-entity deletion cascades.
- [X] T003 Create recipient, participation, version and response schema and models in `server/migrations/<timestamp>-create-policy-acknowledgement-evidence.js` and `server/models/PolicyAcknowledgementEvidence.ts`, and register them in `server/models/index.ts`. Apply [data-model.md](data-model.md) to **Audience entry.Round**, **Audience entry.user UUID**, **Audience entry.historical name and email**, **Audience entry.created/removed times**, **Audience entry.delivery generation**, **Audience entry.access blocker**, and **Audience entry.departure status**, including source intervals and historical group labels. Apply the same model to **Policy version.Workspace**, **Policy version.source document UUID**, **Policy version.version fingerprint**, **Policy version.title**, **Policy version.document updated timestamp**, **Policy version.canonical text/content**, **Policy version.frozen asset references**, **Response.Round**, **Response.audience entry**, **Response.covered document**, **Response.policy version**, **Response.recorded time**, **Response.method**, **Response.optional typed name**, **Response.recorder identity and briefing date**, and **Response.IP and user agent when available**. Enforce unique and insert-only response evidence and bind responses to their round and document.
- [X] T004 [P] Add server-side cohort and edition entitlement and the default-enabled Team preference with validated IANA time zone and UTC fallback in `server/env.ts`, `server/models/Team.ts`, and `shared/types/index.ts`. Support self-hosted use and Business and Enterprise rollout configuration for internal testing, February 18 design partners, and April 6 GA in 2027.
- [X] T005 [P] Define reader, recipient, owner, editor, workspace admin and briefing manager policy checks in `server/policies/policyAcknowledgement.ts` and register them in `server/policies/index.ts`. Gate active actions on eligibility and feature state and permit authorized retained reporting during suspension.
- [X] T006 Implement request transaction primitives in `server/commands/policyAcknowledgementTransaction.ts` and published-version materialization in `server/commands/policyAcknowledgementVersion.ts`. Use non-key request locks, stable document lock ordering, current collaborative persistence, durable asset references and published version fingerprints as defined in [research](research.md). Apply the retention floor in [data-model.md](data-model.md) to all linked records and assets, including shared snapshots and deleted-workspace evidence.

- [X] T007 Add durable intent persistence in `server/migrations/<timestamp>-create-policy-acknowledgement-delivery-intents.js` and `server/models/PolicyAcknowledgementDeliveryIntent.ts`. Apply [data-model.md](data-model.md) to **Delivery intent.Request**, **Delivery intent.round**, **Delivery intent.recipient**, **Delivery intent.channel**, **Delivery intent.kind**, **Delivery intent.local date or initial invitation key**, **Delivery intent.status**, **Delivery intent.attempt**, and **Delivery intent.retry time**. Schedule non-fatal dispatch after commit.

## Phase 3 — US1 Request and confirm a policy in Outline (P1)

**Goal** — Editors send a policy or fixed pack and recipients complete it in Outline.

**Independent test** — Send to overlapping users and groups, verify the unique count and default deadline, then confirm one of three documents as a guest and follow the next action. Verify overlapping coverage and unauthorized grants fail atomically.

- [X] T008 [P] [US1] Add preview/create/list/info/review/confirm contract and acceptance cases to `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts`, covering canonical slug UUIDs, eligibility, grants, packs, audience limits and caller visibility.
- [X] T009 [P] [US1] Add persistence and concurrency cases in `server/models/PolicyAcknowledgement.test.ts` for overlapping coverage, stored snapshots, duplicate responses and review version changes.
- [X] T010 [US1] Implement preview and create in `server/commands/policyAcknowledgementCreate.ts`, reusing `server/routes/api/documents/documents.ts` sharing rules. Resolve published eligible coverage and canonical IDs, deduplicate independent sources, enforce 1–10,000 unique recipients, default the due date 14 workspace calendar days ahead, and commit read grants, coverage claims, first round, starting snapshots, recipient history and initial intents atomically.
- [X] T011 [P] [US1] Implement bounded To confirm and reader detail queries and role-scoped presenters in `server/commands/policyAcknowledgementRead.ts` and `server/presenters/policyAcknowledgement.ts`. Return own outcomes, next outstanding document and fully confirmed active recipient counts.
- [X] T012 [P] [US1] Implement common review/self-confirmation in `server/commands/policyAcknowledgementConfirm.ts`. Recheck current round, active recipient, access and feature state transactionally. Return the original receipt for an eligible duplicate, otherwise validate the reviewed version and required name before writing exact-version evidence with channel and device metadata. Return fresh review on stale text.
- [X] T013 [US1] Register authenticated schemas and handlers for preview/create/list/info/review/confirm in `server/routes/api/policyAcknowledgements/schema.ts`, `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts` and `server/routes/api/policyAcknowledgements/index.ts`; apply the interface contract to identity, pagination, validation and conflicts.
- [X] T014 [US1] Add RPC state and request creation UI in `app/stores/PolicyAcknowledgementsStore.ts`, `app/models/PolicyAcknowledgement.ts`, and `app/scenes/Document/components/PolicyAcknowledgementRequestDialog.tsx`. Wire the editor/admin document action, live preview, settings, blockers and submit outcome into the existing document action registry.
- [X] T015 [US1] Wire banner, review and receipt to the document scene and To confirm navigation in `app/scenes/Document/components/PolicyAcknowledgementBanner.tsx`, `app/scenes/PolicyAcknowledgements/ToConfirm.tsx`, and `app/routes/index.tsx`. Include owner, due date, message, confirmation date and pack progress.
- [X] T016 [US1] Add scoped MCP list/details/review/confirm tools and tests in `server/mcp/tools/policyAcknowledgements.ts`, `server/mcp/tools/policyAcknowledgements.test.ts`, and `server/mcp/index.ts`, using the same identity, visibility and review checks. Verify stale versions and missing required names cannot record responses.

## Phase 4 — US2 Confirm from a phone without signing in (P1)

**Goal** — Email recipients can explicitly confirm the exact presented policy text in a signed-out mobile session.

**Independent test** — Open a link twice while signed out, submit with and without a required name, revisit the receipt, and verify invalid links expose no policy text and completed recipients receive no reminder.

- [X] T017 [P] [US2] Add signed-out contract cases in `server/routes/policyAcknowledgements.test.ts`, covering read-only GET, explicit CSRF-protected POST, repeat receipt, typed name, current access and generation, stale version, tampered links and feature suspension.
- [X] T018 [P] [US2] Add delivery cases in `server/queues/tasks/PolicyAcknowledgementDeliveryTask.test.ts` for completion suppression, eligible channels, deadline slots, daily deduplication, elapsed slots and retry or indeterminate outcomes.
- [X] T019 [US2] Implement link signing and exchange plus signed-out GET/POST in `server/commands/policyAcknowledgementLink.ts` and `server/routes/policyAcknowledgements.ts`. Bind credentials to recipient, round, generation and fixed coverage. Apply contract rules for session, CSRF, rate limits, generic failures, no-store, referrer and credential handling. Reuse T012.
- [X] T020 [P] [US2] Build the mobile review and receipt in `server/views/policyAcknowledgementReview.tsx`, with safe exact-version rendering, next outstanding document, identity, required name and confirmation date. Keep the page free of third-party resources.
- [X] T021 [US2] Implement invitation and reminder dispatch in `server/queues/tasks/PolicyAcknowledgementDeliveryTask.ts`, `server/emails/templates/PolicyAcknowledgementEmail.tsx`, and `server/services/cron.ts`. Include the root excerpt, message, due date and both links. Deliver initial email regardless of preferences and use existing inbox/chat preferences. Scan the three-days-before, due date and weekly slots in bounded batches, recheck eligibility and outstanding status, serialize claims with confirmations, and handle retries and ambiguous provider outcomes.
- [X] T022 [US2] Add owner/admin nudge RPC and dialog action in `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts` and `app/scenes/Document/components/PolicyAcknowledgementRequestDialog.tsx`. Return queued and skipped counts and share the daily reminder key with scheduled delivery.

## Phase 5 — US3 Track completion and export evidence (P1)

**Goal** — Authorized users can inspect current and historical results and produce portable exact-version evidence.

**Independent test** — Collect different versions, edit the policy, depart a recipient and delete the source in a seeded closed round. Verify current role visibility and reconcile retained CSV rows, PDFs and manifest offline.

- [X] T023 [P] [US3] Add report/history/export contract cases in `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts` and invalidate/refetch visibility cases in `server/queues/processors/WebsocketsProcessor.test.ts`. Cover withdrawn audit access and equivalent protection on generic file operation paths.
- [X] T024 [P] [US3] Add export cases in `server/queues/tasks/PolicyAcknowledgementExportTask.test.ts` for cutoff consistency, formula-safe CSV, multilingual PDF wrapping and extraction, historical identity/version reconciliation, fallback snapshots, failure retry and revoked download access.
- [X] T025 [US3] Implement report pagination, status/group/method filters and workspace history in `server/commands/policyAcknowledgementReport.ts` and `server/presenters/policyAcknowledgementReport.ts`. Include per-document and historical outcomes, applicable evidence fields, departure versus audience removal, and restricted withdrawn records. Use stored history so deleted policies remain discoverable by admins.
- [X] T026 [P] [US3] Add permission-filtered, after-commit request invalidations to `server/queues/processors/WebsocketsProcessor.ts` and client refetch handling in `app/stores/PolicyAcknowledgementsStore.ts`. Send request IDs and refetch with caller-scoped visibility.
- [X] T027 [P] [US3] Model private export jobs in `server/migrations/<timestamp>-create-policy-acknowledgement-exports.js` and `server/models/FileOperation.ts`. Apply [data-model.md](data-model.md) to **Evidence export.Workspace**, **Evidence export.requester**, **Evidence export.request**, **Evidence export.round**, **Evidence export.selected cutoff**, **Evidence export.operation status**, **Evidence export.object key**, **Evidence export.expiration**, and **Evidence export.failure code**.
- [X] T028 [US3] Implement cutoff-consistent export generation in `server/queues/tasks/PolicyAcknowledgementExportTask.ts` and `server/utils/PolicyAcknowledgementPdf.ts`. Pin a Unicode-capable embedded-font PDF dependency with Yarn in `package.json` and `yarn.lock`. Stream the contract CSV, pack detail, PDF and manifest formats into private expiring storage and notify the requester after success.
- [X] T029 [US3] Wire report/history and export create/status/retry/download in `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts` and protect policy operations in `server/routes/api/fileOperations/fileOperations.ts`. Check current authorization at every download entry point.
- [X] T030 [US3] Add report and workspace retained history UI in `app/scenes/Document/components/PolicyAcknowledgementReport.tsx` and `app/scenes/Settings/PolicyAcknowledgementHistory.tsx`. Wire filters, pack detail, historical rounds, export status, retry and authorized downloads.

## Phase 6 — US4 Record an in-person briefing (P2)

**Goal** — Assigned group managers record briefed recipients against selected retained versions.

**Independent test** — Import a mixed sheet and verify scoped row outcomes, recorder, briefing date, exact versions and duplicate receipts. Verify Everyone still limits the picker to eligible members of the manager’s groups.

- [X] T031 [P] [US4] Add briefing contract and acceptance cases in `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts`, covering assigned group scope, Everyone, case-insensitive workspace email, date defaults, duplicates and 2,000 versus 2,001 rows.
- [X] T032 [P] [US4] Implement explicit group manager assignment and authorization in `server/models/GroupUser.ts`, `server/migrations/<timestamp>-add-group-manager-assignment.js`, and the existing group management surface in `server/routes/api/groups/groups.ts` and `app/scenes/Settings/Groups.tsx`.
- [X] T033 [US4] Implement candidate filtering, individual recording and bounded sheet parsing in `server/commands/policyAcknowledgementBriefing.ts`. Reject oversized sheets before writes, scope each row to eligible managed members, validate selected versions and dates, and use first-response semantics with the manager method, recorder and local briefing date. Return row outcomes without exposing out-of-scope identities.
- [X] T034 [US4] Add briefingCandidates/recordBriefing/importBriefing schema and handlers in `server/routes/api/policyAcknowledgements/schema.ts` and `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts`. Connect picker, version selection and CSV row outcomes in `app/scenes/Document/components/PolicyAcknowledgementBriefing.tsx`.

## Phase 7 — US5 Manage the request lifecycle (P2)

**Goal** — Owners manage active requests and new rounds while preserving historical evidence.

**Independent test** — Change overlapping membership sources and deadline, publish a correction, restart, and withdraw. Verify invitations, link revocation, no elapsed-slot replay, closure and retained audit history.

- [X] T035 [P] [US5] Add lifecycle contract cases in `server/routes/api/policyAcknowledgements/policyAcknowledgements.test.ts` and lock/retention cases in `server/models/PolicyAcknowledgement.test.ts`. Cover stale rounds, audience races, suspension, closure cutoff, archive/delete, superseded credentials, seven-year floor and shared snapshot references.
- [X] T036 [US5] Implement update/restart/close/withdraw in `server/commands/policyAcknowledgementLifecycle.ts`. Lock and check the expected round, validate manual changes atomically, preserve ordinary shares and historical evidence, rotate rounds with fixed coverage and fresh starting snapshots, and release claims at terminal transitions. Preserve a future deadline by default and require a new future date otherwise.
- [X] T037 [US5] Implement membership/access reconciliation and timed closure in `server/queues/processors/PolicyAcknowledgementProcessor.ts`, `server/queues/tasks/PolicyAcknowledgementReconcileTask.ts`, and `server/services/cron.ts`. Track overlapping sources independently, invite new recipients once, preserve evidence and rotate generation on reentry, surface blocked additions and access restoration, reject oversized automatic batches, and close on covered archive/delete or the start of the date 30 workspace calendar days after the deadline.
- [X] T038 [US5] Add lifecycle schema/RPC and owner controls in `server/routes/api/policyAcknowledgements/schema.ts`, `server/routes/api/policyAcknowledgements/policyAcknowledgements.ts`, and `app/scenes/Document/components/PolicyAcknowledgementLifecycle.tsx`. Surface blockers, edit audience/deadline/message, restart and expose close versus withdraw history behavior.
- [X] T039 [P] [US5] Add admin Features settings in `app/routes/settings.tsx`, `app/scenes/Settings/Features.tsx`, and `server/routes/api/teams/teams.ts`. Preserve the AI route and enforce server-side admin authorization. Verify disabling suspends active banners, writes and mailings while reports remain available.

## Phase 8 — Cross-cutting validation

- [X] T040 [P] Wire workspace audit events and aggregate telemetry in `server/queues/processors/PolicyAcknowledgementAuditProcessor.ts` and `shared/types/index.ts`. Cover creation, updates, confirmation method, briefing, restart, closure, withdrawal and export. Derive requests per active workspace, median time to 90%, channel mix, reminders per confirmation and exports per closed request. Exclude personal evidence and credentials from telemetry and logs.
- [X] T041 [P] Run the focused Vitest suites, lint and type checks in `specs/001-policy-acknowledgements/quickstart.md`. Exercise responsive confirmation, capacity boundaries, role visibility, concurrency, failure recovery and evidence reconciliation using the quickstart fixtures.
- [ ] T042 Validate launch targets in `specs/001-policy-acknowledgements/spec.md` with rollout and acceptance evidence. Check signed-out completion time, email share, partner adoption, auditor acceptance, response visibility, reminder suppression and zero open P1 defects at GA.

## Implementation validation

- Local validation used Node 22.23.5, Yarn 4.18.0, PostgreSQL, Redis, Mailpit, and private local file storage. The migrations ran through Sequelize CLI.
- The focused and adjacent regression suites passed 190 tests across 12 files. TypeScript, lint, the frontend build, and the server build passed.
- A captured initial email opened an authenticated-by-link review in Chromium at a 390 px viewport. The fixture verified that opening the link left the response count at zero and submitting the form produced one receipt.
- Delivery uses the available SMTP and Inbox transports and consults notification preferences. There is no existing recipient-specific chat transport in this checkout.
- T042 still requires participant timing, production confirmation channel mix, design partner adoption, auditor acceptance, and GA defect tracking. The automated fixtures cover response visibility, reminder suppression, and exact-version evidence reconciliation.

## Dependencies and execution order

Setup → Foundations → US1 → US2 → US3 → US4 → US5 → cross-cutting validation is the recommended delivery order. US2 reuses the US1 review command. US3 consumes responses and can exercise closed/historical fixtures before US5 exposes lifecycle controls. US4 reuses immutable recording and snapshot handling and can be tested without reporting through its own row results. US5 reuses audience and delivery behavior from US1 and US2 and verifies retained history through US3. Final audit verification uses all mutation paths.

## Parallel examples

- **US1** — T008 and T009 use separate test files. T011 and T012 can proceed beside T010 after their shared persistence prerequisites.
- **US2** — T017 and T018 can be written together. T020 can proceed beside T019 using the signed-out contract.
- **US3** — T023 and T024 cover separate surfaces. T026 and T027 can proceed beside report query work in T025.
- **US4** — T031 can be written while T032 implements group assignments.
- **US5** — T035 and T039 can proceed alongside T036 after the shared foundation.

## Implementation strategy

Deliver US1 as the first demoable increment with authenticated send and confirm, immutable evidence and initial intent persistence. Enable email delivery in US2, audit-ready reporting in US3, briefings in US4, and lifecycle controls in US5. Validate each story with its independent test before advancing rollout, and complete all P1 stories before treating the product as ready for external rollout.
