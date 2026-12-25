# Implementation Plan: Scheduled Backups

**Feature** `001-scheduled-backups` · **Date** 2026-12-25 · **Input** [Feature specification](spec.md). Git checkout is detached.

## Summary

Give workspaces a full, portable copy in customer-owned S3-compatible storage and let authorized users recover a collection with its page links intact. PostgreSQL owns scheduling, archive ownership and restore state. Existing Outline workers transfer and verify files. Settings and authenticated automation call the same RPC commands.

## Technical context

| Area | Design target |
| --- | --- |
| Runtime | Repository-supported Node.js (22, 24 or 26 within package.json engine ranges), strict TypeScript 7, Yarn 4 |
| Application | Responsive React, React Router, MobX, styled-components and Vite. Koa RPC, validation schemas, cancan policies and presenters |
| Persistence and jobs | PostgreSQL with Sequelize 6 migrations, Bull 4 on Redis, existing cron and worker services |
| File transfer | AWS SDK v3 S3 client and multipart uploader, yazl/yauzl, Node streams and crypto, bounded worker-local temporary storage |
| Testing | Collocated Vitest suites, PostgreSQL concurrency tests, S3-compatible integration bucket and browser acceptance checks |
| Operating envelope | Claim due work within five minutes, at most one active backup per schedule, 90 days of history, retention 1–365. Default cap 20 GB, configurable for 40 GB archives |
| Success measures | At least 95% of started scheduled runs complete. Median under three minutes for workspaces under 5 GB. Validate 300-page recovery and original links |

## Constitution check

Before research, `.specify/memory/constitution.md` contains an unratified template with no project-specific gates. The repository instructions and the feature's permission, compatibility and deployment constraints apply. After design, the proposed migrations, scoped policies, transaction/queue boundary, bounded archive reads and collocated tests follow those constraints. The design adds no service. Both reviews pass without exceptions.

## Project structure

| Repository area | Planned changes |
| --- | --- |
| server/models, server/migrations, server/commands | Destination, schedule, scope, run and retained archive records. Commands for connection checks, due claims, export, retention and restore |
| server/routes/api, server/policies, server/presenters | Authenticated, scoped RPCs with validated inputs, redacted outputs and paginated history |
| server/queues/tasks, server/services/cron.ts | Minute sweep and durable worker dispatch, export/restore processing and periodic cleanup |
| server/storage, server/utils/ZipHelper.ts, server/models/helpers | Customer-only S3 adapter, bounded ZIP handling, shared JSON serialization and transactional document repair |
| server/emails, server/queues/processors, shared/types | Failure notifications, committed change events, shared result types and abilities |
| app/scenes/Settings, app/scenes/Collection, app/models, app/stores, app/routes | Backups settings, restore dialog, progress, collection Overview and navigation |
| specs/001-scheduled-backups | [Research](research.md), [data model](data-model.md), [RPC and UI](contracts/backups.md), [archive format](contracts/archive.md), [validation guide](quickstart.md) |

## Delivery sequence

1. Establish workspace/operator controls, entitlement policy, additive migrations and secret-safe presenters. Activate dispatch only once all worker versions understand the new job types. Roll back by disabling dispatch, draining active jobs and retaining records and signing material.
2. Deliver destination setup and the schedule editor with shared policies. Validate effective storage ownership on every create, change and resume. Lock related rows when checking authority over shared destinations.
3. Add the minute sweep, manual claim, streamed version 2 writer and history. Persist an archive receipt before retention. Compute collection Overview from successful run membership. Wire alerts and operational metrics.
4. Add source-scoped browsing, private uploads, preflight and both restore modes. Integrate revision, collaborative state, tree updates, search and WebSocket events. Exercise authorization at execution as well as submission.
5. Validate freeze readiness by 26 March 2027. Use UTC release dates for cloud eligibility. Before 1 February 2027 keep cloud closed. From that date use workspace beta opt-in until GA on 20 April 2027, then require Business or Enterprise. Require Enterprise for hourly cloud schedules throughout. Recheck entitlement at dispatch and configuration time. Self-hosting defaults on subject to workspace and operator switches.

## Measurement

Track provider check failures and low-cardinality run outcomes, sizes, durations and restore times. Count active schedules by eligible workspace cohort at GA+60 days (target 20%) and among telemetry-reporting self-hosted instances at GA+90 days (30%). Review restore-tagged link-breakage tickets for two quarters (target zero). Keep keys, URLs, page names and credentials out of metric labels.
