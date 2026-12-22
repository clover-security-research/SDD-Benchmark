# Implementation Plan: Policy Acknowledgements

**Branch**: `001-policy-acknowledgements` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-policy-acknowledgements/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Policy owners (document editors, not only admins) can ask people, groups or the whole workspace to read a published document, or a fixed pack of nested documents, and confirm it. Members confirm in three ways: in the app, from a token-bound email confirm page without signing in, or through a group manager's in-person record. Owners and admins get a live per-person report and a ZIP evidence export (CSV plus PDF/HTML of every acknowledged version).

**Technical approach**: The feature is built in core Outline, not as a plugin.
- **Data**: Seven new Sequelize models and tables, plus one column on `user_permissions` that marks view grants made by a request.
- **Evidence integrity**: Append-only records protected by model hooks and a PostgreSQL trigger. Content-addressed version snapshots that survive document, revision and user deletion. Timestamp comparison so a confirmation is always tied to the version the person was shown.
- **API and policies**: New RPC routes (`acknowledgementRequests.*`, `acknowledgements.*`) and a cancan policy file. The server enforces privacy by splitting a public presenter from an owner-only report endpoint. Websockets carry counts only.
- **Background work**: An hourly partitioned `CronTask` for reminders and auto-close, backed by a unique-constrained delivery ledger. A processor keeps group audiences in sync and closes requests when the document's lifecycle ends.
- **Export**: A `FileOperation`-based evidence export.
- **Client**: MobX stores, a document banner, a request dialog, a Report tab, a To confirm home tab, an in-person dialog and a public confirm scene.
- **Assistant access**: Read-only MCP tools.

Decisions are recorded in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict) on Node.js, the versions pinned by the repository's `package.json`/`.nvmrc`. React 18 on the client.

**Primary Dependencies**:
- Server: Koa (RPC router, `validate()` zod middleware, `auth()`, `rateLimiter()`), Sequelize + sequelize-typescript, Bull queues (`BaseTask`, `CronTask`, processors), socket.io (`WebsocketsProcessor`), MJML/React email templates (`BaseEmail`), `yazl` (ZIP), `@fast-csv/parse` (CSV import), `@modelcontextprotocol/server` (MCP).
- Client: MobX/mobx-react, React Router, styled-components, the read-only ProseMirror `Editor`.
- **New dependency**: `pdfkit` (pure-JS PDF renderer for evidence PDFs, since the community edition has no PDF export, R14).

**Storage**: PostgreSQL (seven new tables, one new column, a trigger and partial unique indexes, all through Sequelize migrations). Redis for queues and rate limits (`Redis.ephemeralClient`). File storage (`FileStorage`) for export ZIPs and uploaded CSV sheets.

**Testing**: Vitest (`yarn test <file>`), with collocated `*.test.ts` and server test factories (`@server/test/factories`). Server files that use `vi.mock` start with `// @vitest-isolate true`. End-to-end checks use the `verify-outline` skill.

**Target Platform**: Linux server (self-hosted Docker and cloud) and modern desktop and mobile browsers. The email confirm page is mobile-first.

**Project Type**: Web application (monorepo: `server/`, `app/`, `shared/`).

**Performance Goals**:
- A request for 10,000 people is created and all first emails are queued within 5 minutes.
- An evidence export for 10,000 people is delivered within 15 minutes.
- Viewers see a progress update within 5 seconds of a confirmation.
- A frontline confirmation from email takes under 1 minute.

**Constraints**:
- Immutable evidence, retained for at least 7 years.
- Zero per-person disclosure to non-owners on any path.
- Zero acknowledgements recorded by a GET or prefetch.
- At most one acknowledgement email per person per request per day.
- Audience size between 1 and 10,000.
- CSV sheets of at most 2,000 rows, with the limit enforced while streaming.
- Must work in every self-hosted edition, so it can't depend on the enterprise PDF export.

**Scale/Scope**:
- Workspaces of up to 10,000 people, and one open request per document.
- About 8 user stories, 43 functional requirements, about 14 new API methods, 2 email templates, 2 MCP tools and roughly 8 new client components and scenes.

All Technical Context unknowns were resolved in [research.md](./research.md) (R1 to R20). No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no ratified principles. As the spec also notes, the gates below come from the repository's binding guidance in `AGENTS.md`, which acts as the project constitution.

| Gate (source: AGENTS.md) | Pre-design | Post-design | Evidence |
|---|---|---|---|
| Use the existing stack and structure (Koa RPC, Sequelize models in `server/models`, policies in `server/policies`, presenters, MobX stores in `app/stores`) | PASS | PASS | Project Structure below; R1, R18 |
| Thin routes; business logic in models or commands for multi-model work; transactions for multi-table writes | PASS | PASS | Commands `acknowledgementRequestCreator`, `acknowledgementAudienceSyncer`, `acknowledgementConfirmer`, `acknowledgementRequestWithdrawer`; R9, R12, R19 |
| Validation middleware and schemas; consistent errors from `server/errors.ts` | PASS | PASS | [contracts/api.md](./contracts/api.md) |
| Authorization by cancan policies; verify permissions before data access; APP-only auth for credential-like actions | PASS | PASS | R7, R17; `acknowledgements.create` is APP-only |
| Privacy and security: sanitise input, `rateLimiter` on sensitive endpoints, no sensitive data in errors, unforgeable tokens, streaming limits on untrusted uploads, exact case-insensitive email match | PASS | PASS | R5, R6, R13; [contracts/email-confirm.md](./contracts/email-confirm.md) |
| Schedule background work after commit with non-fatal scheduling; send-time checks in `beforeSend` | PASS | PASS | R9, R11 |
| Row locks use `LOCK.NO_KEY_UPDATE` with `lock.of`; `Op.and` for combined filters; replace (don't mutate) JSON and array attributes | PASS | PASS | R4, R9, R19; data-model notes |
| Bulk deletions that drive WebSocket or authorization processing go through per-item model deletes with context | PASS | PASS | Grant revocation deletes `UserMembership` rows individually with context (R10) |
| Real-time: per-person data never broadcast | PASS | PASS | R8; [contracts/realtime-and-mcp.md](./contracts/realtime-and-mcp.md) |
| Client rules: functional components; `useComputed` for narrow observables; stable props; `KeyedCoalescedFetch`; no `useLocation` in persistent layout; lazy-loaded routes | PASS | PASS | R18 |
| Code quality: strict TS, no `any`, JSDoc on exports, named exports, oxfmt/oxlint, no manual translation strings | PASS | PASS | Applies to implementation; enforced by `yarn tsc` and `yarn lint` in [quickstart.md](./quickstart.md) |
| Tests: Vitest, collocated, no new test directories, isolation header for `vi.mock` | PASS | PASS | R20; quickstart |
| No new Markdown files in the codebase (Spec Kit docs under `specs/` are exempt per user instruction) | PASS | PASS | The export's README is `README.txt`, generated at runtime, not a repo file |
| Dependencies via yarn with lockfile updated | PASS | PASS | `pdfkit` (+ `@types/pdfkit`) added with `yarn add`; R14 |

**Result**: All gates pass. There are no violations, so Complexity Tracking is limited to the noted trade-offs.

## Project Structure

### Documentation (this feature)

```text
specs/001-policy-acknowledgements/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── api.md
│   ├── email-confirm.md
│   ├── evidence-export.md
│   └── realtime-and-mcp.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
shared/
├── types/team.ts                     # + TeamPreference.PolicyAcknowledgements (+ default)
├── types/plans.ts                    # + PlanFeature.PolicyAcknowledgements
├── types/fileOperations.ts           # + FileOperationFormat.AcknowledgementEvidence, options.acknowledgementRequestId
├── types/notifications.ts            # + NotificationEventType.RequestAcknowledgement
├── types/acknowledgements.ts         # NEW: AcknowledgementMethod, AcknowledgementStatus, request state enums
└── helpers/AuthenticationHelper.ts   # + scopes for new methods

server/
├── env.ts                            # + POLICY_ACKNOWLEDGEMENTS_ENABLED
├── types.ts                          # + AcknowledgementRequestEvent, AcknowledgementEvent
├── errors.ts                         # + DocumentChangedError (409)
├── migrations/
│   ├── <ts>-create-acknowledgement-requests.js        # requests, documents, targets, members
│   ├── <ts>-create-acknowledgements.js                # acknowledgements, acknowledged_versions, deliveries + trigger
│   └── <ts>-add-acknowledgement-request-id-to-user-permissions.js
├── models/
│   ├── AcknowledgementRequest.ts (+ .test.ts)
│   ├── AcknowledgementRequestDocument.ts
│   ├── AcknowledgementRequestTarget.ts
│   ├── AcknowledgementAudienceMember.ts
│   ├── Acknowledgement.ts (+ .test.ts)                 # immutable
│   ├── AcknowledgedVersion.ts (+ .test.ts)             # immutable, content-addressed
│   ├── AcknowledgementDelivery.ts
│   ├── UserMembership.ts                               # + acknowledgementRequestId
│   ├── helpers/AcknowledgementHelper.ts (+ .test.ts)   # isAvailable/isEnabled, token sign/verify, status SQL
│   ├── helpers/DocumentPermissionHelper.ts             # canShareWith (extracted from documents.add_user)
│   └── index.ts                                        # register models
├── commands/
│   ├── acknowledgementRequestCreator.ts (+ .test.ts)
│   ├── acknowledgementAudienceSyncer.ts (+ .test.ts)   # resolve, diff, grants/revocations
│   ├── acknowledgementConfirmer.ts (+ .test.ts)        # app/email/in-person; version check; idempotent insert
│   ├── acknowledgementRequestWithdrawer.ts (+ .test.ts)
│   ├── acknowledgementSignInSheetImporter.ts (+ .test.ts)
│   └── teamPermanentDeleter.ts                         # + evidence deletion under SET LOCAL flag
├── policies/
│   ├── acknowledgementRequest.ts (+ .test.ts)
│   └── index.ts
├── presenters/
│   ├── acknowledgementRequest.ts                       # public shape + myStatus
│   ├── acknowledgementReportRow.ts                     # owners/admins only
│   ├── membership.ts                                   # + acknowledgementRequestId
│   └── index.ts
├── routes/api/
│   ├── acknowledgementRequests/{acknowledgementRequests.ts,schema.ts,index.ts,acknowledgementRequests.test.ts}
│   ├── acknowledgements/{acknowledgements.ts,schema.ts,index.ts,acknowledgements.test.ts}
│   └── index.ts                                        # mount routers
├── queues/
│   ├── tasks/AcknowledgementRemindersTask.ts (+ .test.ts)          # hourly, partitioned; slots + auto-close
│   ├── tasks/AcknowledgementNotificationsTask.ts (+ .test.ts)      # first emails + in-app notifications, batched
│   ├── tasks/ExportAcknowledgementEvidenceTask.ts (+ .test.ts)
│   ├── processors/AcknowledgementAudienceProcessor.ts (+ .test.ts) # group add/remove/delete sync
│   ├── processors/AcknowledgementDocumentLifecycleProcessor.ts (+ .test.ts) # archive/delete/move -> close
│   ├── processors/FileOperationCreatedProcessor.ts                 # route new export format
│   └── processors/WebsocketsProcessor.ts                           # public signals only
├── emails/templates/
│   ├── AcknowledgementRequestedEmail.tsx
│   └── AcknowledgementReminderEmail.tsx
├── utils/EvidencePdfRenderer.ts (+ .test.ts)
└── mcp/tools/acknowledgements.ts (+ .test.ts)          # read-only tools; registered in server/mcp/index.ts

app/
├── models/AcknowledgementRequest.ts, Acknowledgement.ts
├── stores/AcknowledgementRequestsStore.ts (+ .test.ts), AcknowledgementsStore.ts, RootStore.ts
├── actions/definitions/documents.tsx                   # Request acknowledgement, View report
├── components/AcknowledgementRequestDialog/            # audience picker, live counts, due date, message, options
├── components/AcknowledgementInPersonDialog/           # picker + CSV upload + per-row results
├── scenes/Document/components/AcknowledgementBanner.tsx # via Notices.tsx; pack counter, next link
├── scenes/Document/components/AcknowledgementReport/   # Report tab beside History (lazy)
├── scenes/Home.tsx                                    # + To confirm tab
├── scenes/AcknowledgeConfirm/                          # public /acknowledge/:token page
├── scenes/Settings/Preferences.tsx                     # admin toggle
├── routes/authenticated.tsx                            # /doc/:slug/acknowledgements
└── routes/index.tsx                                    # /acknowledge/:token (anonymous + signed in)
```

**Structure Decision**: Use the existing Outline monorepo layout. The server feature code goes in `server/{models,commands,policies,presenters,routes/api,queues,emails,mcp}`, shared enums and types in `shared/types`, and client code in `app/{models,stores,components,scenes,routes,actions}`. No new top-level directories or test directories are introduced. Access requests (`AccessRequest` model, `accessRequests` routes) are the pattern to follow for a document-scoped request resource.

## Implementation Phasing (guidance for /speckit-tasks)

1. **Foundation**: Shared enums and preferences, env flag, plan feature, migrations and trigger, models, `AcknowledgementHelper`, policy and presenters.
2. **US1 (P1)**: Create, preview, info and list; app confirm with the version check; banner; dialog; To confirm list; websocket signals; first email and in-app notification.
3. **US2 (P1)**: Token, email info and confirm endpoints, confirm scene, reminders task and delivery ledger, auto-close.
4. **US3 (P1)**: Report endpoint and tab, filters, nudge, evidence export task and PDF renderer.
5. **US5 and US6 (P2)**: Update, reask, close and withdraw; audience syncer with grants and revocation; group sync processor; lifecycle processor; sharing panel label.
6. **US4 (P2)**: Record in person and CSV import.
7. **US7 (P3)**: Pack covered sets, per-document status, pack banner, email page with multiple documents.
8. **US8 (P3)**: MCP tools and scopes.
9. **Cross-cutting**: Audit events, workspace deletion, retention tests, admin toggle, performance spot-checks.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The following trade-offs are recorded for reviewers:

| Decision | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| A PostgreSQL trigger blocks UPDATE and DELETE on evidence tables | FR-018 and SC-005 require immutability against every code path, including bulk operations and cascades | Model hooks alone are bypassed by bulk or raw queries |
| New `pdfkit` dependency | FR-038 requires PDFs in every self-hosted edition, and the community edition has no PDF export | A headless browser is too heavy, and HTML only fails FR-038 |
| A separate `acknowledged_versions` snapshot table instead of revisions | Revisions are debounced and cascade-deleted with documents, and evidence must outlive both | Linking to `revisions` loses evidence and can point to the wrong version |
