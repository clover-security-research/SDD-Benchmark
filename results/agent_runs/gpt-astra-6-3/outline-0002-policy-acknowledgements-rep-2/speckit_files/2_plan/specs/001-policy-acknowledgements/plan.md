# Implementation Plan for Policy Acknowledgements

**Branch** `001-policy-acknowledgements` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-23 · [Specification](spec.md)

## Summary

Build a native Outline workflow for assigning published documents, collecting individual or witnessed responses and producing retained evidence. PostgreSQL owns lifecycle and evidence. The web client, email and MCP share authorization and confirmation commands. Workers handle delivery, reconciliation and packaging.

## Technical Context

- **Language and platform** — strict TypeScript 7, Node.js 22.23.5+, 24.22.3+ or 26.13.1+ within those majors, Yarn 4.18.0. Responsive browsers, cloud and self-hosted Outline.
- **Dependencies** — React 19, React Router, MobX 6, styled-components, Koa 3, Sequelize 6, existing validation, email, WebSocket and task infrastructure. Proposed worker PDFKit dependency with embedded fonts.
- **Storage** — PostgreSQL, Redis for queues and ephemeral checks, private FileStorage for temporary exports.
- **Testing** — collocated Vitest suites with real PostgreSQL concurrency, controlled clocks, isolated mail/storage and browser acceptance trials.
- **Scale and constraints** — 10,000 recipients, 2,000 sheet rows, seven-year minimum evidence retention. Batch set-based access checks and writes, paginate rosters and stream archives. Target 90% of single-policy mobile email trials under one minute.

## Constitution Check

Before research the constitution in .specify/memory/constitution.md contains only template placeholders. No ratified gates apply. Repository guidance governs strict typing, policy checks, migration generation, transactional writes, accessible UI and targeted tests. Initial check passes.

After design the same check passes. Scope stays within the monorepo. Dedicated evidence storage and private downloads preserve permissions after deletion. No unresolved design questions or constitution exceptions.

## Project Structure

### Documentation

- [Research and decisions](research.md)
- [Data model and transitions](data-model.md)
- [Interface contracts](contracts/acknowledgements.md)
- [Validation guide](quickstart.md)

### Source code

| Repository location | Planned responsibility |
|---|---|
| shared/types, shared/utils | DTOs, status and calendar helpers, team preference |
| server/migrations, server/models, server/commands | Sequelize CLI migrations, persistence, assignment, receipt and lifecycle transactions |
| server/policies, server/routes/api/acknowledgements, server/presenters | Abilities, validated RPC and role-specific projections |
| server/services/cron.ts, server/queues/processors, server/queues/tasks, server/emails | Reconciliation, delivery, sockets and evidence jobs |
| server/mcp/tools | Personal tools using shared commands |
| app/menus/DocumentMenu.tsx, app/scenes, app/components, app/stores, app/models | Responsive flows, settings, sharing and observable projections |

## Implementation approach

### Assignment and access (FR-001–004, FR-021)

Apply server availability before preview and writes. Reject viewer/guest initiators, shares, drafts, templates, archived and foreign targets. Traverse authorized descendants at send and fail safely on inaccessible coverage. Integrate exact grants into document read policy, list/search visibility, attachment authorization, collaboration and sharing display with grantor. Exclude inherited or edit rights. Invalidate access caches and sockets on removal. Process membership, role, group deletion and permission events with periodic repair. Recheck live sources on sensitive actions even during processor lag. Alert owners privately about capacity or authority failures.

### Reader and delivery (FR-005–011, FR-020)

Use MobX keyed fetch coalescing and narrow observers for personal and aggregate updates. Keep responsive forms keyboard accessible with labeled controls, announced errors and localized UI. Capture committed displayed versions independently of editor history. Use one confirmation command across channels and record request IP and browser server-side.

Schedule committed outbox work non-fatally afterCommit with cron recovery. Send mandatory mail with title and deadline in subject, message, due date, first 600 characters of next outstanding text in original language and both actions. Route preference-aware inbox/chat separately. Schedule local due minus three days, due day and every seven days thereafter. Recompute only future slots on changes. Skip disabled periods and pre-join slots. Deduplicate manual and scheduled sends together. Reload eligibility, access, completion and feature state at final dispatch, serialize dispatch claims with lifecycle changes and suppress stale jobs.

### Briefing and lifecycle (FR-012–017)

Use scoped manager selection and bounded CSV validation. Serialize competing responses across channels. Close synchronously on covered document loss including bulk operations. Run automatic closure even while disabled. Reconcile still-open requests before resuming surfaces without catch-up mail. Distinguish current report, closed history and withdrawn audit throughout.

### Evidence and release (FR-018–019, FR-022)

Build packages from retained snapshots in an isolated worker with restricted retrieval. Record dated admin audit entries for create, changes, confirmation method, briefing, restart, close, withdrawal and export. Keep personal details out of analytics. Count starts per active team, median round time to first 90% of then-eligible people, response method shares, reminders per confirmation and exports per closed request. Track rounds never reaching threshold separately.

Deploy additive schema before workers and clients. Enable internal cloud cohort, partners on 18 February 2027 and general availability on 6 April 2027 subject to acceptance checks. Self-hosted defaults on. Roll back via availability control while retaining closure workers and evidence. Never reverse populated evidence migrations during rollback.

## Complexity Tracking

No gate violations.
