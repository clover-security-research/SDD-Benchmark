# Implementation Plan: Scheduled Backups

**Branch**: `001-scheduled-backups` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-scheduled-backups/spec.md`

## Summary

Add workspace-owned S3-compatible destinations and recurring backup schedules. A due-schedule scanner will create durable run records and enqueue Bull tasks. The exporter will reuse Outline's JSON ZIP format and stream full archives to the configured customer destination, with a signed manifest, bounded archive size, retention cleanup, 90-day run history, and notifications after three consecutive failures. Restore-as-new uses the JSON import experience; in-place restore needs its own identity-aware processor so it can preserve page IDs and URLs, record a recoverable revision before replacement, and leave post-archive pages untouched.

## Technical Context

**Language/Version**: TypeScript on the repository's current Node.js runtime; React and TypeScript client.

**Primary Dependencies**: Koa RPC-style API routes, Sequelize with PostgreSQL, Bull with Redis, `@aws-sdk/client-s3`, `@date-fns/tz`, React, MobX, ProseMirror, and existing JSON export/import helpers.

**Storage**: PostgreSQL for destinations, schedules, scope membership, signing keys, and run records; Redis/Bull for asynchronous work; customer-owned S3-compatible object storage for archives; Outline's configured `SECRET_KEY` protects encrypted database fields.

**Testing**: Vitest unit, model, route, and task tests; focused migration and S3-compatible storage integration validation. Tests are planned but are not run during this planning step.

**Target Platform**: Outline web application and Koa workers on supported self-hosted and cloud server deployments.

**Project Type**: Full-stack monorepo web application.

**Performance Goals**: Meet the specified median under three minutes for backups under 5 GB; stream archive and attachment bytes; reject a run as soon as it exceeds the configurable 20 GB default maximum; keep schedule due-time scanning bounded and indexed.

**Constraints**: Full archives only; retention is a count of 1–365; schedule history is retained for 90 days; scheduled times use the workspace IANA time zone while object names and persisted instants use UTC; private-network and HTTP S3-compatible endpoints remain supported; credential pairs are all-or-nothing and secrets never enter activity events or ordinary logs.

**Scale/Scope**: Workspace and selected-collection scopes, private collections included only in admin-created whole-workspace schedules, personal collections excluded; multiple destinations and schedules per workspace; one active run per schedule; a single archive cannot exceed the configured maximum.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The repository's `.specify/memory/constitution.md` contains only the generated placeholder text and no ratified project principles or gates. No project-specific constitution gate can be evaluated. The plan follows the supplied repository instructions and existing patterns: TypeScript, Sequelize migrations/models, Koa validation and policy checks, Bull tasks, encrypted secret columns, bounded archive reads/writes, and focused Vitest coverage.

**Pre-research gate**: PASS — no ratified constitution requirements are present; no unresolved technical-context questions remain after repository research.

**Post-design gate**: PASS — design keeps changes within the existing app/server/shared projects, uses transactions and model policies, persists background progress, bounds archive processing, and uses established tests and migrations. No unjustified architectural exception is introduced.

## Project Structure

### Documentation (this feature)

```text
specs/001-scheduled-backups/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── backup-api.md
```

### Source Code (repository root)

```text
app/
├── models/ and stores/                 # backup API models and observable state
└── scenes/Settings/ and Shared/         # settings UI and collection overview status
server/
├── commands/                            # schedule, destination, archive, and restore business logic
├── emails/templates/                    # repeated-failure notification
├── migrations/                          # backup tables, indexes, and workspace settings
├── models/                              # BackupDestination, BackupSchedule, BackupRun, signing key
├── policies/                            # destination, schedule, run, and restore abilities
├── presenters/                          # credential-safe response shapes
├── queues/tasks/                        # due scanner, archive, restore, retention, cleanup
├── routes/api/backups/                  # validated Koa RPC endpoints and schemas
└── storage/                             # destination-scoped S3 client/helper
shared/
├── types/                               # backup enums and request/response types
└── validations.ts                       # reusable limits and shared input constraints
```

**Structure Decision**: Implement this as a feature spanning the existing React client, shared TypeScript types, and Koa server. Follow each subsystem's existing folder conventions; do not create a new application or generic storage abstraction. Keep customer backup storage separate from Outline's attachment `FileStorage`.

## Complexity Tracking

No constitution violations require justification.
