# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` (spec directory label; the repository is on detached `HEAD` and no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Supporting artifacts**: [research.md](./research.md) (decisions R1 to R16), [data-model.md](./data-model.md), [contracts/acknowledgement-requests-api.md](./contracts/acknowledgement-requests-api.md), [quickstart.md](./quickstart.md)

## Summary

Policy owners ask an audience (people, groups, or everyone in the workspace) to read a published document and confirm. Confirmation happens in the app, from an email link without sign-in, or in person recorded by a group manager. The feature adds immutable confirmation records tied to document revisions, daily reminders that stop on confirmation, a report with filters and live progress, rounds for re-asking after material changes, and a background evidence export (ZIP with a CSV and a PDF of the policy).

Technical approach, in the repository's existing layers:

- **Data**: five tables plus a reminder ledger, created in one reversible migration. A database trigger makes confirmations immutable (FR-033).
- **Server**: commands for lifecycle and confirmation, a cancan policy file, an RPC route group under `/api/acknowledgementRequests.*`, two unauthenticated link endpoints with opaque hashed tokens, one daily `CronTask` for reminders and auto-close, a fan-out task for first emails, and an evidence export through the existing `FileOperation` lifecycle.
- **Client**: a dialog from the document menu, a banner, a Report tab beside History, a "To confirm" sidebar section, and a public lazy-loaded landing page for email links. MobX store with coalesced fetches; progress arrives over the existing document socket channel.
- **Gating**: a new `PlanFeature` for Business and Enterprise on cloud, all features open on self-hosted installs, and a `TeamPreference` admin switch that hides banners and reminders while keeping records and reports reachable.

## Technical Context

**Language/Version**: TypeScript in strict mode across `server/`, `app/` and `shared/`, on the Node.js version pinned in `package.json`.

**Primary Dependencies**: Koa with `@koa/router`; Sequelize with `sequelize-typescript`; the repository's queue and `CronTask` framework; Socket.IO via `server/services/websockets.ts`; React with MobX and `mobx-react`; styled-components; `zod` validation middleware; `@fast-csv/parse` (present); `server/utils/ZipHelper.ts`; the React email templates in `server/emails/`; the shared ProseMirror editor in `shared/editor`.

**Storage**: PostgreSQL (new tables, see data-model.md). Redis through `RedisAdapter.ephemeralClient` for rate limits and nudge throttling only. `FileStorage` for the export ZIP, with the existing expiry cleanup.

**Testing**: Vitest. Server specs colocated as `*.test.ts` with `TestServer` and `server/test/factories.ts`. Specs that use `vi.mock` or `vi.resetModules` start with `// @vitest-isolate true`. Client component specs in `app/`. End-to-end checks with the `verify-outline` skill.

**Target Platform**: Linux server (self-hosted and cloud) and modern browsers on desktop and phone-sized screens (responsive; the landing page must work on phones, SC-002).

**Project Type**: Web application in a monorepo: `server/` (Koa API and workers), `app/` (React SPA), `shared/` (types and helpers). Matches the "Web application" option of the template, with the backend and frontend in this one repository.

**Performance Goals**: Start a request for 260 people in under 2 minutes (SC-001). A confirmation reaches other viewers' progress within 5 seconds (SC-003). Evidence export ready within 15 minutes for 10,000 people (SC-007). The report is paginated (100 rows per page) so 10,000 rows never load at once.

**Constraints**:

- Confirmations are immutable and retained seven years, including after document archive, document deletion and person departure (FR-033, FR-028, SC-005).
- Link tokens are bearer credentials that never reveal request or audience details on failure (FR-013).
- At most one open request per document, including pack conflicts (FR-004, FR-022).
- Audience cap 10,000 people; sign-in sheet cap 2,000 rows (FR-041, FR-016).
- At most one reminder per person per day per request, nudges included (FR-029).
- Live progress must never carry individual statuses to users without report access (FR-038).
- Business and Enterprise on cloud; all editions on self-hosted (FR-039). Admin off switch keeps records and reports (FR-040).
- Repository rules (AGENTS.md): no new Markdown outside spec artifacts; early returns; curly braces on every `if`; no `any`; no `as` or `!` assertions where avoidable; named exports for new components and classes; JSDoc on every exported function and class; `handle` prefix for event handlers; styled-components; `useLocationSelector` in layout components; `Redis.ephemeralClient` for request-path caches and locks.

**Scale/Scope**: Up to 10,000 people per request. Multi-document packs (13 documents in the spec example). Several concurrent requests per workspace, one per document. Dozens of owners per workspace.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]` remain, and no version is ratified). **No constitutional principles exist to gate against**, so no constitutional gate can fail. In its place, the repository's `AGENTS.md` rules are applied as the effective gates. They are checked at the design level here and must be re-checked at implementation:

| Rule (AGENTS.md) | How the design satisfies it | Status |
|------------------|-----------------------------|--------|
| No new Markdown files (repository rule) | Only Spec Kit artifacts under `specs/`, which the user explicitly exempted. No repository docs are added. | Pass |
| Models in `server/models/`, migrations via Sequelize CLI | New models and one migration | Pass (implementation step) |
| Business logic in commands and models, thin routes | Commands in `server/commands/`, policies in `server/policies/` | Pass |
| Policies for every data access; cancan checks | `server/policies/acknowledgementRequest.ts`, one ability per action | Pass |
| Slug inputs resolve to canonical UUID before writes | Contract states `documentLoader` runs first | Pass |
| Coalesced fetches in MobX stores | `KeyedCoalescedFetch` in the new store | Pass |
| `useLocationSelector` and stable props in layout and list rows | Sidebar section and report rows specified this way | Pass |
| Email scheduled after commit; non-fatal scheduling | Research R14 | Pass |
| Unauthenticated endpoints rate limited; Redis ephemeral client | Link endpoints and nudge in the contract | Pass |
| Immutable records, trigger verified by tests | Data model and R1 | Pass |
| Archive and export streams; ZIP limits | R10 uses `ZipHelper` with aggregate and entry limits | Pass |
| Subscription-controlled email checks | Not applicable: FR-031 requires sending regardless of preferences, so the template does not consult user settings | Pass (verified by test in implementation) |

**Gate result**: No violations to justify. Complexity Tracking below stays empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── spec.md                                      # Feature specification (input)
├── plan.md                                      # This file (/speckit-plan output)
├── research.md                                  # Phase 0 output (decisions R1 to R16)
├── data-model.md                                # Phase 1 output (tables, constraints, migration plan)
├── quickstart.md                                # Phase 1 output (validation guide)
├── contracts/
│   └── acknowledgement-requests-api.md          # Phase 1 output (API and websocket contract)
├── checklists/
│   └── requirements.md                          # Existing spec checklist
└── tasks.md                                     # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

The layout below is the concrete set of paths this feature touches. Existing files are marked `(extend)`; everything else is new.

```text
shared/
├── types/
│   ├── plans.ts                                 (extend) PlanFeature.PolicyAcknowledgements
│   ├── team.ts                                  (extend) TeamPreference.PolicyAcknowledgements
│   ├── notifications.ts                         (extend) NotificationEventType.AcknowledgementRequest
│   ├── fileOperations.ts                        (extend) FileOperationFormat.AcknowledgementEvidence
│   └── acknowledgements.ts                      (new) shared enums: state, method, status, addedVia
└── utils/
    └── PlanHelper.ts                            (extend) map feature to Business and Enterprise

server/
├── migrations/
│   └── <timestamp>-add-acknowledgement-requests.js   (new) tables, indexes, trigger
├── models/
│   ├── AcknowledgementRequest.ts                (new)
│   ├── AcknowledgementRequestDocument.ts        (new)
│   ├── AcknowledgementRound.ts                  (new)
│   ├── AcknowledgementAudienceMember.ts         (new)
│   ├── Acknowledgement.ts                       (new) create and read only
│   ├── AcknowledgementReminder.ts               (new)
│   ├── index.ts                                 (extend) register models
│   └── FileOperation.ts                         (extend) createExport accepts the request
├── policies/
│   ├── acknowledgementRequest.ts                (new) cancan abilities for every action
│   └── index.ts                                 (extend) register policy file
├── commands/
│   ├── acknowledgementAudienceResolver.ts       (new) dedupe, cap, group and everyone expansion
│   ├── acknowledgementRequestStarter.ts         (new) start, update, ask again, close, withdraw
│   ├── acknowledgementConfirmer.ts              (new) app, email and in-person confirmations
│   ├── acknowledgementSignInSheetImporter.ts    (new) CSV parse and report
│   ├── acknowledgementLinkResolver.ts           (new) token hash lookup, generic failure
│   └── documentPermanentDeleter.ts              (extend) refuse when confirmations exist
├── routes/api/acknowledgementRequests/
│   ├── index.ts                                 (new) router export
│   ├── acknowledgementRequests.ts               (new) RPC handlers, thin
│   ├── acknowledgementRequests.test.ts          (new) route tests
│   └── schema.ts                                (new) zod request schemas
├── routes/api/index.ts                          (extend) mount the router
├── presenters/
│   ├── acknowledgementRequest.ts                (new) request, progress, report rows
│   └── acknowledgement.ts                       (new) confirmation record
├── queues/tasks/
│   ├── AcknowledgementRequestsCronTask.ts       (new) daily reminders, nudge, auto-close
│   ├── AcknowledgementFirstEmailsTask.ts        (new) batched first emails for start and ask-again
│   ├── AcknowledgementEvidenceExportTask.ts     (new) ZIP with CSV and policy PDF
│   ├── base/ExportLifecycle.ts                  (new) shared upload, state and email helper extracted from ExportTask
│   ├── ExportTask.ts                            (extend) use the extracted helper
│   ├── CleanupOldEventsTask.ts                  (extend) exclude acknowledgement audit events
│   └── index.ts                                 (extend) register tasks
├── queues/processors/
│   ├── FileOperationCreatedProcessor.ts         (extend) dispatch new format
│   └── WebsocketsProcessor.ts                   (extend) progress event case
├── emails/templates/
│   └── AcknowledgementRequestEmail.tsx          (new) first, reminder and nudge kinds
├── utils/
│   └── AcknowledgementPdf.ts                    (new) PolicyPdfRenderer seam (no renderer in this checkout, research R9)
└── types.ts                                     (extend) acknowledgement event types

app/
├── models/
│   └── AcknowledgementRequest.ts                (new) MobX model
├── stores/
│   └── AcknowledgementRequestsStore.ts          (new) KeyedCoalescedFetch by document
├── menus/
│   └── DocumentMenu.tsx                         (extend) "Request acknowledgement" item
├── components/
│   ├── AcknowledgementRequestDialog/            (new) start dialog and live audience count
│   ├── Sidebar/components/AcknowledgementsToConfirm.tsx  (new) "To confirm" section
│   └── Sidebar/Sidebar.tsx                      (extend) mount section
├── scenes/Document/components/
│   ├── AcknowledgementBanner.tsx                (new) banner with progress and confirm
│   ├── AcknowledgementReport/                   (new) report tab, filters, rows
│   └── History/History.tsx                      (extend) Report tab beside History
├── scenes/AcknowledgeLink/                      (new) public landing page for email links
└── routes/index.tsx                             (extend) public lazy route /acknowledge/:token
```

**Structure Decision**: Monorepo web application (option 2 of the template, with the existing `server/`, `app/` and `shared/` layout). Business logic sits in `server/commands/` and `server/models/` per `docs/ARCHITECTURE.md`; routes stay thin. Client state sits in `app/stores/`, components are co-located with styles. Shared enums go in `shared/types/` so the client and server agree on states and methods. Tests are colocated with the files they cover; no new test directories are created.

## Phased implementation outline

This outline sets the order for `/speckit-tasks`. It does not replace tasks.md.

1. **Foundations**: shared enums; `PlanFeature`, `TeamPreference`, `NotificationEventType` and `FileOperationFormat` additions; the migration with the immutability trigger; Sequelize models; policy file with unit tests.
2. **Core lifecycle**: audience resolver (with cap tests); request starter with document eligibility, locks, pack conflicts and access grants; first-email fan-out; route tests.
3. **Confirmation paths**: in-app confirm (typed name, idempotency, concurrency); email link resolver and endpoints (generic failure, closed state); in-person record and sign-in sheet importer (2,000-row cap, skipped-row report).
4. **Reminders and rounds**: daily cron task (3-days-before, due day, weekly, nudge limit, auto-close, unique-key guard); ask-again and new round; withdraw and close rules.
5. **Report and realtime**: report endpoint with filters and pagination; progress socket event; report access rules tested for non-owners.
6. **Evidence export**: extracted lifecycle helper; evidence task with streamed CSV and `ZipHelper` limits; PDF seam; expiry and email tests.
7. **Document-level guards**: refuse permanent deletion of documents with confirmations; exclude audit events from event cleanup; verify archive and delete retain records.
8. **Client**: store and model; menu item and dialog; banner; report tab; sidebar section; landing page; responsive checks.
9. **Admin switch and plan gating**: preference UI in workspace settings; behaviour tests when off; gating tests on cloud and self-hosted.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitutional violations exist. The AGENTS.md checks above all pass by design. The feature adds six tables; each is needed for a distinct spec entity (request, pack coverage, round, audience, confirmation, reminder ledger), and folding any of them together would violate FR-004, FR-033 or FR-011.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| None | | |

## Decisions to confirm (product owner)

These are choices the plan made so work could proceed. Each is the reasonable default; the product owner should confirm or redirect.

1. **`policy.pdf` cannot be produced in this checkout** (research R9). The existing PDF path refuses PDF unconditionally, and no renderer exists here. The evidence export is built behind a `PolicyPdfRenderer` seam and fails with a clear error until a renderer is available. User story 8 (FR-027) therefore cannot be fully verified in this repository. This is the main blocker for that story.
2. **Plan source on cloud.** `Team.plan` returns Community in this checkout, so cloud Business and Enterprise entitlement must come from the cloud plan source. The plan maps `PolicyAcknowledgements` to Business and Enterprise, and self-hosted installs are allowed without an entitlement (FR-039).
3. **Who counts as "owner" for reports and export.** The plan uses: the person who started the request, anyone with edit access to the document, and workspace admins (research R5). The spec's wording could also mean document owners only.
4. **Email "Acknowledge" on pack documents** confirms only the document the email is about. The remaining covered documents need in-app confirmation, which requires sign-in (research R15). This favours not attesting to unread content over speed for frontline staff.
5. **Permanent deletion** of a document with confirmations is refused, and archive or soft delete keep records (research R2). The spec allows deletion but also requires retention for seven years.
6. **Workspace timezone** for due dates and reminder days. If no workspace timezone setting exists on the server, UTC is used and recorded (research R8).
7. **Audit events for acknowledgements** are excluded from the 365-day event cleanup (research R1). The confirmation table itself is the primary evidence and is never cleaned up.

## Re-check after design (Phase 1)

- **Constitution**: still unratified; no principle can be violated. AGENTS.md checks re-verified above, with no new violations introduced by the data model, contracts or quickstart.
- **Spec coverage**: every FR from FR-001 to FR-041 maps to a contract endpoint, a data-model constraint, or a research decision. FR-027 (PDF) is covered by the seam and is blocked by decision 1, which is reported rather than hidden.
- **Ready for `/speckit-tasks`**: yes, with the open items above recorded for the product owner.
