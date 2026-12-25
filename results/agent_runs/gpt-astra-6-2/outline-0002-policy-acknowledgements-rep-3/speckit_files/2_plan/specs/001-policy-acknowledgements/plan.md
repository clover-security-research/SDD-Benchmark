# Implementation plan for Policy Acknowledgements

**Feature** `001-policy-acknowledgements` · **Checkout** detached HEAD · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Give an editor a way to request acknowledgement of a published policy or chapter pack and give an auditor a way to verify exactly what each person confirmed. Keep the round, roster and reviewed versions in PostgreSQL. Route app, email, MCP and briefing submissions through one transactional evidence writer. Use Outline's permission system for sharing, its worker services for delivery and export, and its responsive client for review and reporting.

## Technical context

| Area | Implementation target |
|---|---|
| Runtime | Repository Node engine (e.g. 24.22.3), Yarn 4.18, strict TypeScript 7. React 19, MobX 6, React Router and styled-components. |
| Services | Koa 3 RPC, Zod validation, Sequelize 6/PostgreSQL, Bull/Redis queues, Socket.IO, existing email, MCP and private file storage. Add PDFKit and embeddable Unicode fonts for evidence PDFs. |
| Supported deployment | Outline cloud Business and Enterprise in enabled cohorts and every self-hosted edition. Responsive web, signed-out mobile browser, existing MCP clients. |
| Scale | 10,000 distinct active recipients per request, up to 2,000 CSV records per import, potentially multiple chapters. Bulk-resolve grants and provenance by page, paginate named reports, stream ZIP data and bound worker parallelism. Avoid allocating a row for every outstanding person/chapter pair; derive missing responses from coverage. |
| Correctness and performance | Read and accept the exact displayed version, preserve evidence for seven years after closure, support a signed-out single-policy email flow under one minute, invalidate progress without a page reload. |
| Verification | Collocated Vitest tests with PostgreSQL/Redis, real concurrent transactions, worker clock control, MCP tests, responsive browser walkthrough and offline export reconciliation. |

## Constitution check

Before research, `.specify/memory/constitution.md` contains an unratified template with no active principles. The supplied repository instructions apply. After design, the storage, RPC, worker, MCP and UI boundaries below use existing project conventions. Plans for schema validation, transaction-scoped authorization, non-fatal after-commit scheduling, indexed access, coalesced fetching and focused tests satisfy the applicable repository gates. No exception requires complexity tracking.

## Project structure

| Location | Planned change |
|---|---|
| `shared/types/` | Round/status/method DTOs, PlanFeature and a default-on TeamPreference. |
| `server/migrations/`, `server/models/`, `server/commands/` | Additive schema, evidence snapshots, transactional audience and submission commands. Factor the grant-only part of documents.add_user for ordinary attributable shares. |
| `server/policies/`, `server/routes/api/`, `server/presenters/`, `server/mcp/tools/` | Scoped request abilities, narrow projections, RPC and MCP registration. Extend file-operation authorization for the owner of a retained request. |
| `server/services/cron.ts`, `server/queues/tasks/`, `server/queues/processors/`, `server/emails/templates/` | Reconcile open requests, deliver, publish invalidations, generate evidence exports. |
| `app/models/`, `app/stores/`, `app/routes/` | MobX request store, keyed coalesced fetches, authenticated workload/report routes, isolated passwordless review route. |
| `app/menus/DocumentMenu.tsx`, `app/scenes/Document/`, `app/components/Sidebar/` | Request action, preview, pack banner, To confirm, Report alongside History, attendance picker/import and progress. Restore Features page in settings and keep AI settings reachable. |
| `specs/001-policy-acknowledgements/` | [Research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md). |

## Implementation sequence

1. **Eligibility and storage (FR-001–004, 011, 015–016).** Add models, keys, indexes and retention protections before enabling entry points. Centralize cloud entitlement/cohort and workspace preference. Use Document.findAllChildDocumentIds with published/active filtering. Resolve same-team active users including guests and viewers; exclude invited-only, suspended and deleted accounts. For each chapter test effective read as the recipient, and manageUsers plus target visibility as the requester before creating a missing read membership. Preserve stronger shares. Process group and user changes idempotently and repair missed events periodically. On a later cap or sharing failure skip that newcomer as a unit and notify the owner.
2. **Evidence and surfaces (FR-005–007, 009–013).** Implement read and write contracts together. Distinguish live aggregate, own assignment, managed-group picker, named report and restricted archive abilities. Apply them at the query boundary. Render the same immutable content in each self-review channel. Integrate the report with History, paginate attendees and reports, and test every projection as a guest. Collect device details from the request context only. For an explicit edit race preserve outstanding status until the person reviews the replacement.
3. **Delivery and lifecycle (FR-007–008, 015–016).** Persist intents with the domain change, enqueue after commit and recover unqueued rows by polling. Send an initial invitation per recipient on admission and each fresh round. Schedule reminders on due −3, due, then due +7n calendar days while open. Changing a deadline invalidates obsolete slots. Recheck eligibility, access, preference and current round immediately before dispatch. Use template beforeSend checks for optional inbox/chat-linked delivery and independent mandatory policy email eligibility. Apply the final check to manual nudges too. Issue only preference-respecting inbox/chat notifications through existing channels.
4. **Export and operations (FR-014, 017).** Generate the selected round in a worker using a consistent export cut-off and private storage. Stream packaged assets with bounded reads and abort handling. Email an authenticated download route after finalization. Record request creation, audience/settings changes, self-confirmation with method, attributed briefing, reask, close, withdraw and export with time and actor (system for automatic closure). Keep named evidence out of reader-visible history. Monitor failed admission, uncertain mail outcomes, queue lag and failed exports without logging secret links, policy text or signatures.
5. **Rollout and outcomes.** Enable design partners first (18 February 2027), exercise limits and auditor acceptance before feature freeze (12 March), then expand cloud cohorts toward 6 April GA with zero open P1 defects. Preference defaults on for eligible teams. A release rollback disables new work and delivery while retaining historical evidence. Measure requests per active workspace, elapsed time from round start to first 90% eligible completion, confirmation share by method, delivered reminders per confirmation and exports per closed request. Emit first-threshold time transactionally so roster changes cannot rewrite it. Review three-of-four partner cycle completion, Tallis's offline reconciliation, non-admin completion and the 40% frontline email target separately from engineering tests.
