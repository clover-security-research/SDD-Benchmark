# Implementation Plan: Directory Sync

**Branch** `001-directory-sync` (feature identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Directory Sync](spec.md)

## Summary

Add inbound SCIM provisioning to Outline 1.16. Keep the directory connection independent of SSO, apply changes through transactional commands and expose scoped settings through the existing RPC API. Company authority covers direct domain matches only.

## Technical Context

- Strict TypeScript 7, Node 22.23.5+ within 22.x or supported 24/26 versions from package.json, Yarn. Koa, Sequelize, PostgreSQL, Redis, existing workers and cron. React, MobX, React Router and styled-components for responsive browser settings.
- Cloud and self-hosted web, websocket and collaboration services. Vitest with PostgreSQL and Redis, provider acceptance tests and timed load runs.
- Budget for 9,000 people per 40-minute cycle, 100 per page, bursts of 25 requests/s, 50 requests/s per token and 1,000 membership changes per transaction. Setup evidence within one second, role convergence within one minute, suspension median below 5s and p99 below 60s with every interactive disconnect within 60s.

## Constitution Check

Before research, pass. The constitution contains unratified placeholders only. Apply repository rules for typed validation, authorization, transactions, secret handling and focused testing. After design, pass. The design uses existing services, additive migrations, explicit authorization boundaries and post-commit effects. No exceptions required.

## Project Structure

### Documentation

Under specs/001-directory-sync/ use [research.md](research.md), [data-model.md](data-model.md), [contracts/scim.md](contracts/scim.md), [contracts/management.md](contracts/management.md) and [quickstart.md](quickstart.md) alongside spec.md and plan.md.

### Source code

| Area | Existing integration point and proposed additions |
| --- | --- |
| Eligibility and settings (FR-001–006) | server/env.ts, server/policies/team.ts, server/routes/api/index.ts and new directorySync RPC module, server/presenters, shared/types, app/hooks/useSettingsConfig.ts, app/scenes/Settings/{Authentication,Users,Groups,DirectorySync}.tsx and app/stores |
| Protocol (FR-007–011) | server/services/web.ts mounts server/routes/scim before browser middleware. Dedicated authentication, body limits, validation, error translation and resource presenters. |
| Identity and access (FR-012–021) | server/models, server/migrations, server/commands, server/policies, server/commands/{userProvisioner,groupsSyncer}.ts, server/queues/tasks/SyncUserGroupsTask.ts, server/middlewares/authentication.ts, server/routes/auth, server/routes/oauth, server/emails |
| Evidence and delivery (FR-022–024) | server/logging, server/queues/{processors,tasks}, server/services, server/collaboration and collocated tests |

## Implementation sequence

1. Deploy schema and eligibility first. Separate administer and manage abilities. Lock connection during rotation and disablement. Revalidate token and enabled state inside writes. Disablement restores local authority and fences pending mapping and profile jobs. Re-enable with fresh credentials.
2. Normalize provider input into typed commands. Resolve direct TeamDomain overlap by exact domain join, deduplicate teams and match pre-change email once. Propagate only name, address, title, photo and activity to existing matches. Never copy external IDs, groups, roles or delegation. Apply [transaction rules](data-model.md) with contextual per-model events. Guard local writes at shared command/model boundaries including pending email confirmations, SSO profile updates and group reconciliation. Keep existing SSO avatar import safeguards and verified identity linking.
3. Batch membership reads and writes and recompute affected roles before commit. Run configuration reviews on a dedicated high-priority queue path in bounded pages. Monitor oldest pending revision and retry missed work. Key list cache by team, resource, normalized query, selection, page and authoritative revision vector including direct neighbors for fallback. Read versions before loading results, cache under those versions for at most 600s and bypass on Redis cache failure. Never cache individual reads. Version changes make stale concurrent fills unreachable.
4. Publish suspension events after commit to websocket and collaboration processors on all nodes. Revalidate active sessions at most every 30s as fallback. Deny interactive sign-in and stale JWTs. Restrict integration exceptions to exact pending credentials, including refresh descendants under the same deadline. Recheck owner, scopes, access ceiling and recipient rights. Prevent new grants during suspension. Run daily reminders and expiry cleanup independently of request-time enforcement.
5. Capture original parsed shapes before validation. Recursively sanitize sensitive keys regardless of punctuation or case, token patterns, embedded query values and path-based password operations before serialization, indexing or error reporting. Record attributable failures outside rollback. Unattributable failures receive operational telemetry only. Purge nightly in indexed batches. Emit Directory sync events with source and connection ID, and human actor events for token and mapping changes. Record sanitized method, path, status, duration and known team. Track counts by provider/status, latency and suspension histograms, cache hits/lookups and logging failures without high-cardinality metric labels.

## Release and verification

Use [quickstart](quickstart.md) for regression and acceptance gates. Deploy compatible readers and workers before enabling writes. Pilot March 15, freeze May 7 and GA June 1, 2027. Roll back exposure through the eligibility gate and revoke tokens while retaining data, suspension and handover enforcement. Before GA require four provider checks and partner walkthroughs. Report first successful authenticated exchange per eligible team against Business/Enterprise teams over 100 members by GA + 90 days (target 30%). Compare offboarding ticket counts in Q3 2027 with Q2 (target 60% reduction).
