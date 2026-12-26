# Implementation Plan: Scheduled Backups

**Feature** `001-scheduled-backups` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

A workspace owns schedules that export complete collection trees directly to customer-operated S3-compatible storage. A durable run coordinates cron, Run now, history and retention. A separate restore worker verifies a fixed archive before applying an authorized fresh import or identity-preserving recovery. Both the responsive client and automation call the same RPC operations.

## Technical Context

| Area | Baseline and target |
| --- | --- |
| Language and platform | Strict TypeScript 7, Yarn 4, Node versions from package.json, web and worker processes on existing cloud and self-hosted deployments |
| Application | React 19, MobX, styled-components, Koa 3 RPC with Zod schemas, Sequelize 6, PostgreSQL, Redis and Bull 4 |
| Data and I/O | Database metadata and encrypted connection credentials, customer S3-compatible archives, bounded temporary restore files, existing Outline attachment store |
| Performance | Due checks at least every five minutes, 20 seconds per probe step, 95% completion target and median below three minutes for workspaces under 5 GB |
| Scale | Default 20 GB single archive limit, operator override for 40 GB recovery, 1–365 successful copies, 90 days of activity. Stream payloads and page database scans. |
| Verification | Colocated Vitest suites, PostgreSQL concurrency tests, real S3-compatible integration fixture and browser acceptance checks |

## Constitution Check

Before research, `.specify/memory/constitution.md` contained the unratified template and supplied no enforceable principles. Repository gates apply. The design uses the existing app, server and workers, validated and authorized APIs, additive migrations, and tests of persisted state.

After design, the contracts cover secret-free presentation, resource authorization and bounded archive reads. The data model assigns concurrency invariants to PostgreSQL. The validation guide covers compatibility and recovery through the UI and RPC. Both gates pass without exceptions.

## Project Structure

| Location | Change and integration |
| --- | --- |
| `shared/types/`, `server/env.ts` | Shared enums, team preferences and summaries. Validate operator switch and positive byte limit on startup. |
| `server/migrations/`, `server/models/` | Generate additive Sequelize migrations and register backup models, constraints and indexes. Initialize existing teams with effective defaults. |
| `server/routes/api/`, `server/policies/`, `server/presenters/`, `server/commands/` | Implement destination, schedule, archive, run, restore and settings contracts. Use context-aware writes, server policies and filtered presenters. |
| `server/services/cron.ts`, `server/routes/api/cron/`, `server/queues/tasks/` | Add five-minute period to local and external dispatch. Deploy external scheduler with that cadence. Share a transactional claim between both triggers. Register backup, restore, reconciliation and maintenance tasks. |
| `server/storage/`, `server/utils/`, `server/queues/tasks/ExportJSONTask.ts`, `server/queues/tasks/JSONAPIImportTask.ts` | Factor reusable JSON serialization and fresh import logic. Add destination-specific S3 client, streaming archive writer and bounded verifier. |
| `server/queues/processors/`, `server/emails/templates/`, `server/logging/` | Publish committed activity, search and collaboration updates, notifications and scrubbed metrics. |
| `app/routes/`, `app/scenes/Settings/`, `app/menus/CollectionMenu.tsx`, `app/scenes/Collection/`, `app/stores/`, `app/models/` | Add lazy Backups settings and forms, collection restore action, progress view and minimal Overview status. Reuse permission-driven actions, store pagination and accessible dialogs. |

## Delivery and rollout

1. Land additive schema and shared policy/entitlement resolver. Operator disable takes precedence. On self-host enable by default. On hosted deployments check workspace beta admission, then Business/Enterprise at GA. Require Enterprise for hourly hosted schedules. Recheck on execution and on mutations. Downgrade suppresses ineligible work.
2. Implement destination checks and transactional schedule editing, then cron claims, worker delivery, signed archive upload, retention and history. Emitting outcomes and persisting last-success summaries follow successful publication. The creator is attribution, never the backup execution principal.
3. Implement verified archive browsing and restore, then expose the settings, shared maintenance controls and collection flows against those APIs. Roll out to beta on 1 February 2027, target freeze 26 March and GA 20 April after the validation gates below. Operator disable stops new work while retaining records and customer objects.
4. Measure outcomes, durations, bytes and connection failures by provider without bucket, key, page or credential labels. Track active schedules among eligible hosted workspaces at GA +60 days (target 20%) and consenting self-hosted instances at +90 days (30%). Measure backup reliability excluding skips, inspect median for sub-5 GB runs, and review restore-related broken-link tickets for two quarters (target zero).

## Design artifacts

- [Research decisions](research.md)
- [Data model and run lifecycle](data-model.md)
- [RPC and client contracts](contracts/rpc.md)
- [Archive and recovery contract](contracts/archive.md)
- [Validation quickstart](quickstart.md)

## Worker validation on 25 December 2026

PostgreSQL 16, a local SeaweedFS S3-compatible service and Node 22.20.0 ran on the same Linux host. Three manual requests used the scheduled worker, a daily schedule selecting four of five private collections, 20 selected pages and a shared 128 MiB incompressible attachment. All three runs succeeded, with zero skips. Recorded worker durations were 13.471, 7.988 and 7.297 seconds (median 7.988 seconds). Archive sizes were 134,265,059, 134,265,062 and 134,265,063 bytes. Each duration starts at lease acquisition and ends at the timestamp assigned during inventory finalization after multipart publication. The destination was a test fixture, so WAN and customer-provider latency remain rollout checks.

The built-in scheduler dispatches every five minutes. Hosted workers register the five-minute period in Bull on startup. The job IDs and repeat interval are stable across replicas. Deployments that drive cron externally can also POST to `/api/cron.5m` every five minutes using their utilities token. Hosted deployment, billing and storage bindings remain rollout dependencies.

A separate restore worker used a 45,000,000,000-byte archive limit and a pinned ZIP64 legacy export of 40,000,001,590 bytes. The input held one page referencing a 40,000,000,000-byte stored attachment. Restoring as new completed in 355.022 seconds. Peak process RSS sampled every 250 ms was 251,195,392 bytes (239.6 MiB). PostgreSQL recorded one committed page and one attachment. The local application storage file measured exactly 40,000,000,000 bytes. Timing began at worker invocation and includes re-reading and hashing the pinned ZIP, verifying its inventory, staging the attachment and committing content. The synthetic input file was sparse and contained zero-filled data. Extraction and application storage used ordinary files on the same host.

Chromium exercised destination verification, schedule creation, pause and resume, manual dispatch, history and the last-success indicator. The collection menu inspected a signed archive and restored it as a new collection. Settings fit a 390-pixel viewport without horizontal overflow. The multipart upload RPC also recovered a legacy ZIP, including when its private upload handle expired after admission. A changed pinned file failed before content writes.

PostgreSQL passed a migrate–rollback–migrate cycle on a fresh database. Recovery tests restored 150 trashed and 150 purged pages with their original URLs and verified PostgreSQL search results and updates on two connected WebSocket clients. Concurrent hosted scheduler registration against Redis produced one five-minute dispatcher and one maintenance job. Production hosted billing integration, customer WAN latency and provider-specific production credentials remain rollout checks.

The final focused run passed 135 tests in 16 files with the S3-compatible endpoint enabled. The production build and TypeScript check passed on Node 26.13.1. Repository lint completed with warnings and zero errors. All 95 changed JavaScript and TypeScript files passed the formatting check.
