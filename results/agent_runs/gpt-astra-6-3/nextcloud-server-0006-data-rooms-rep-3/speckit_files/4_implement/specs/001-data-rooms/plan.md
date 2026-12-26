<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Data Rooms

**Branch** — Spec Kit target 001-data-rooms, detached checkout f8338cb584e  
**Date** — 2026-12-25  
**Input** — [Feature specification](spec.md)

## Summary

Ship a disabled Nextcloud app that binds a room to an existing folder. Separate internal team authority from email-verified bidder sessions. Build one numbered tree and apply current permissions before returning any metadata or bytes. Capture local evidence before asynchronous delivery.

## Technical Context

| Area | Choice |
|---|---|
| Language and platform | Nextcloud 36, PHP ^8.3, TypeScript, Vue 3.5, Vite, supported web browsers |
| Dependencies | OCP AppFramework, Files, Settings, Mail, Activity, audit events, HTTP client, background jobs, isolated conversion and image processing per [research](research.md) |
| Storage | Portable migrations on supported Nextcloud databases, IAppConfig defaults, private IAppData rendition cache, existing Files storage |
| Testing | PHPUnit, SQLite and PostgreSQL concurrency integration, Vitest, Playwright and live human trials |
| Performance | First readable marked page p95 under two seconds for 40 readers of 300 pages including cold start |
| Scale | Defaults of 50 groups × 25 seats per room, four-partner beta 4 February 2027, freeze 18 February |
| Constraints | No source copies as working documents, no ordinary share changes, no visitor writes, zero cross-group disclosure, immediate revocation, existing audit retention |

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains unratified placeholders only. Apply AGENTS.md requirements for scope, licensing, authorization, testing and live review. Recommend a maintainer discussion ticket before implementation for durable source authority, conversion isolation and rollout.

**After design — pass.** The design isolates public entry, checks access before each operation, preserves ordinary shares and defines regression and live validation. Use SPDX headers, translated UI strings, generated autoload and API checks and human verification before submission. No constitution exceptions. Runtime acceptance remains to be demonstrated.

## Project Structure

### Documentation (this feature)

- specs/001-data-rooms/plan.md
- [Phase 0 decisions](research.md)
- [Phase 1 entities and transitions](data-model.md)
- [HTTP and UI contracts](contracts/http.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

```text
core/shipped.json
vite.config.ts
apps/data_rooms/
  appinfo/info.xml
  lib/
    AppInfo/ Controller/ Settings/ Migration/ Db/
    Service/ Listener/ BackgroundJob/ Activity/
  templates/
  src/
    files_actions/ components/ services/ views/
  tests/
    Unit/ Integration/
tests/playwright/e2e/data_rooms/
```

Use attribute routes, app bootstrap listeners, separate Files, settings, team and visitor bundles and colocated Vitest specs. Register only in shippedApps. Scope creation to authenticated Files. Verify public shares, Smart Picker and reference widgets retain existing behavior and expose no room actions or protected data.

## Delivery sequence and design boundaries

1. **Source and lifecycle (FR-001–006).** Prove mount continuity after creator departure first. Build settings, role checks, source registry and scheduled transitions. Resolve state on reads as well as cron. Keep app ordering independent of Files. Require source permission for physical organisation. Test simultaneous creation and transitions across workers.
2. **Admission and roster (FR-007–013).** Centralize authorization in a room service used by controllers, jobs and preview. Resolve actor from the route's authentication context, check lifecycle, live role or session, generation, membership, agreement and operation rights before work. Recheck inside writes and before releasing long-running results. Queue invitations after commit. Serialize seat and lead changes.
3. **Projection and rendering (FR-014–017 and FR-008–009).** Reconcile node events and current source state into one revision. Compute numbers before visibility and paths afterward. Bind exports to that revision and retry on change. Cache only private base pages keyed by room, backing node, etag, page and renderer version. Coalesce misses, prioritize page one and apply fresh server stamps per response. Stream completed authorized attachments from private temporary storage. Abort on conversion failure or changed authorization.
4. **Evidence and integrations (FR-018–022).** Include event recording from the first lifecycle slice. Commit event snapshots and applicable outbox rows together before reporting success. Publish only opaque Activity references to current team, recheck audience at display and suppress stale entries. Audit privileged changes without codes or secrets. Deliver asynchronously with bounded leases and retries. Validate metrics and timing against scripted sessions.

Keep these as focused review slices with behavior tests alongside each. Gate beta on [SC-001 through SC-006 trials](quickstart.md), including provider continuity, cold latency and recipient attribution. Exclude reminders, Q&A, redaction, classification, automatic ordering, federation and visitor uploads.

## Complexity Tracking

No gate violations require exceptions.
