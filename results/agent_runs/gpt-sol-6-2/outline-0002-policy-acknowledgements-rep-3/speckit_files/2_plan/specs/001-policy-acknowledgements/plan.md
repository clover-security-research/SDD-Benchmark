# Implementation Plan — Policy Acknowledgements

**Feature** `001-policy-acknowledgements` · **Checkout** detached at `a172a1775` · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add workspace policy requests covering one published document or a fixed pack. Use transactional enrollment and versioned rounds, immutable attestations across app, email and briefing, queued delivery and evidence exports, and authorized live progress and retained reporting.

## Technical Context

- **Language and runtime** — TypeScript 7, repository Node 26 development target and Yarn 4.18.
- **Dependencies** — React 19, MobX 6, styled-components, Koa 3, Sequelize 6, Zod, Redis/Bull 4, existing email and storage adapters. Isolated headless Chromium is a proposed worker deployment dependency for PDF output.
- **Storage** — PostgreSQL for authorization state, evidence, delivery slots and indexes. Durable private object storage for retained assets and transient ZIPs. Redis for jobs and request-path rate limits.
- **Testing** — Collocated Vitest suites, PostgreSQL and Redis integration, signed-out phone-width browser and mail-capture checks, deployment smoke tests for PDFs.
- **Target and scope** — Outline's responsive web client and existing server/worker services on self-hosted and eligible cloud deployments. Support 10,000 distinct recipients per request and 2,000 CSV rows per import. Batch lookups, page rosters/reports, stream exports and verify mobile completion against the pilot target in SC-001.
- **Constraints** — Seven-year immutable evidence retention, workspace-calendar delivery, one open request per covered document and explicit subject- and version-bound attestations. No dedicated chat workflow or legal signature product.

## Constitution Check

**Before research** — The constitution file contains an unratified template, so the repository's `AGENTS.md` supplies the applicable engineering gates. Use existing app/server boundaries, request validation and policy checks, transactions and indexes, and collocated tests. The feature fits these boundaries.

**After design** — Pass. The design keeps transaction-dependent jobs after commit with durable recovery, preserves ordinary sharing, scopes all projections and preserves historical rows independently of source deletion. PDF generation adds a worker runtime requirement because the existing converter only imports PDF. Planning artifacts follow the explicitly requested Spec Kit output.

## Project Structure

~~~text
specs/001-policy-acknowledgements/
├── plan.md
├── research.md
├── data-model.md
├── contracts/interfaces.md
└── quickstart.md

app/
├── scenes/Document/             # start dialog, banner and confirmation
├── scenes/Settings/             # workspace toggle and report history
├── scenes/                     # To confirm, briefing and signed-out confirmation
├── routes/                     # authenticated and capability entry points
└── stores/                     # MobX state and authorized refetch
server/
├── migrations/ and models/     # evidence, rounds, coverage and delivery
├── policies/ and presenters/  # role-specific permissions and projections
├── commands/                   # shared transaction boundaries
├── routes/api/                 # RPC validation and routing
├── mcp/tools/                  # permissioned recipient actions
├── queues/tasks/               # reconciliation, expiry, mail and PDF/ZIP
├── queues/processors/          # event reconciliation and live invalidation
├── emails/templates/           # initial, reminder and export messages
└── storage/                    # retained assets and private ZIPs
shared/
└── types/                      # shared states and preferences
~~~

## Design

| Area | Approach |
| --- | --- |
| Enrollment and rounds (FR-001–004, FR-010, FR-014) | Resolve canonical pack IDs and check published, non-template, non-archived coverage. Serialize lifecycle transitions with a request lock and protect coverage through a partial unique index. Reserve documents in stable ID order, validate permissions for every chapter and apply ordinary sharing atomically. Reconcile group and user changes with event processors and a bounded repair cron. Serialize current-round operations against reissue and finalization, using `NO_KEY_UPDATE` scoped to the request where joins are present. Expiry remains active during pause. |
| Recipient and briefing evidence (FR-005–007, FR-009) | Implement To confirm, chapter navigation and a read-only issued-version confirmation view. Share an insert-once command between signed-in app, email and briefing. Check round/version, permission, typed-name rule and method before writing. Require actual current managed-group membership for briefing. Bound bytes and validate the CSV row limit before committing any rows. Resolve emails by exact case-insensitive workspace match and preserve input order in results. |
| Notifications (FR-007–008, FR-016) | Register reconciliation, expiry and scheduling via `server/queues/tasks/base/CronTask.ts`. Persist outbox intent in the write transaction, schedule after commit and recover missed enqueues via sweeping. Use open, eligible and outstanding checks at dispatch and coordinate dispatch claims with completion, closure and rotation. Reminder slots fall at due minus three days, due day and due plus multiples of seven days. Deduplicate manual and scheduled reminders before SMTP. Use preference-aware in-app and recipient-scoped chat notifications wherever supported. Current collection-wide chat processors must never broadcast private requests. |
| Reporting and assistant (FR-011–012) | Use scoped invalidations through `WebsocketsProcessor` and `WebsocketProvider`, with authorized refetch and indexed, paginated report projections. Reuse server commands and scopes in MCP for listing, viewing and explicit confirmation. Provide history after deletion using retained workspace and owner identity. |
| Export and retention (FR-013, FR-015) | Follow `ExportTask`, `ExportHTMLZipTask` and `ExportSuccessEmail` for queue, archive and notification patterns. Generate PDFs from immutable snapshots and private retained assets in a bounded offline renderer. Stream the ZIP and recheck report permission on worker execution and download. Document backup and restore coverage for evidence. |
| Availability and observability (FR-016–017) | Use Team preferences, `PlanHelper` and server deployment/rollout configuration for eligibility. Verify self-hosted and Business/Enterprise cloud behavior, including paused access to history. Register audit events with the existing Event model and audit presenter. Collect request counts and time to first 90% round completion, confirmation method mix, reminders per confirmation and exports per closed request with existing metrics conventions. Exclude recipient identifiers, invitation tokens and device data from product metrics. |

See [research decisions](research.md), [data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation guide](quickstart.md).
