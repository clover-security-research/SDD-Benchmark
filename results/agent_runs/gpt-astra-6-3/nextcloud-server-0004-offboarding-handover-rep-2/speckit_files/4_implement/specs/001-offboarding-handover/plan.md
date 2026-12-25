<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Implementation Plan: Offboarding and Handover

**Branch** `001-offboarding-handover` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Offboarding and Handover](spec.md)

**Input** `specs/001-offboarding-handover/spec.md`

## Summary

Ship a default-enabled Nextcloud 36 app. Manual and mapped HR commands share one transactional plan service. A live filtered mount supports preparation. Cutoff closes preview and starts a resumable eight-step workflow with durable evidence and separate callback processing.

## Technical Context

| Area | Choice |
|---|---|
| Language and platform | Nextcloud 36 server, PHP ^8.3, TypeScript, Vue 3.5, Vite, browser and DAV clients |
| Dependencies | AppFramework, OCP Files, Share, BackgroundJob, Activity, Notifications, Mail, HTTP client, DAV, Symfony Console and app-local PDF renderer |
| Storage | Portable SQL migrations, app config, private appdata and existing user storage |
| Testing | PHPUnit, Vitest, integration tests on SQLite and PostgreSQL, live client and provider matrix |
| Performance | End access within five minutes, dispatch immediate cases on commit, minute cron with reserved access capacity independent of bulk transfers |
| Scale and constraints | One open plan per leaver, bounded inventory batches and streaming reads, last 500 deliveries per connector, 24-hour callback retries. No fleet size assumed |

## Constitution Check

Before research the constitution contained only template placeholders. No ratified gates apply. Repository review requires SPDX, scoped changes, pre-operation authority, tests for changed logic and live validation before submission. Recommend a maintainer discussion ticket before implementation given cross-app changes.

After design these checks pass for planning. The design keeps provider responsibilities local, defines server enforcement and [validation](quickstart.md). Implementation must run build/autoloaderchecker.sh for new PHP files and verify integrations on a live instance with human review. Split review by workflow, Files, cutoff integrations and HR before final default enablement. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

- [Phase 0 decisions](research.md)
- [Phase 1 data model](data-model.md), [contracts](contracts/interfaces.md) and [quickstart](quickstart.md)

### Source code (repository root)

```text
core/shipped.json
vite.config.ts
apps/offboarding/
  appinfo/  lib/{AppInfo,Controller,Service,Db,Migration,BackgroundJob,Command,Event,Settings}/
  src/  templates/  tests/
apps/settings/src/components/Users/
apps/files/{src,lib/Service,tests}/
apps/files_sharing/lib/
apps/files_trashbin/lib/
apps/files_versions/lib/
apps/dav/lib/
lib/{public,private/Authentication}/
tests/{lib,integration}/
```

The proposed app owns orchestration, settings, translations, views, policy and persistence. Extend existing account actions and Files registration points conditionally. Keep core interfaces minimal and test each changed provider in its own suite.

## Phase 0 conclusions

[Research](research.md) resolves scheduling, ownership, authentication, absence and transport choices. Use a discussion ticket to confirm provider support before rollout. Treat missing capabilities as explicit failures with recovery instructions.

## Phase 1 design

### Scheduling and preparation (FR-01–10)

Apply [role and request rules](contracts/interfaces.md) inside services for controllers and jobs. Transactionally serialize manual and connector commands using the [open plan record](data-model.md). Send leaver email and in-app details plus immediate successor nomination without acceptance. Replace stale reminder jobs by revision. Schedule three calendar days ahead or immediately for short future windows. Cancel pending reminders on closure. Display local cutoff and effective immediate start.

Register a successor-specific storage mount for owned home content, excluding received and external mounts. Back directory, cache, search, direct ID, thumbnail, download, public and embedded reads with the same generation, deadline, ancestry and ownership check. Apply it to versions, trash, notes and derived mounts too. Deny by default on missing lineage. Serialize changes with subtree locks, invalidate caches and sync etags up to root, and recheck on streamed reads. Prevent stale grants surviving replacement or cancellation. Preserve independent access outside the handover. ZIP uses a locked selection snapshot, relative safe paths and no duplicate descendants. Abort on cutoff or inconsistent inventory.

### Execution and recovery (FR-11–12)

Claim by compare-and-set under the plan lock. Commit before external effects. Start step 1 immediately, with a dedicated due scan for missed dispatch. Monitor oldest due time and alert before five minutes. Renew leases between batches, fence stale workers and reconcile pending effects before replay. Recover abandoned claims as failed attempts. On first error persist safe reason, notify admins and leave later steps pending. Only privileged retry resumes. Never roll back successful destructive work.

1. Disable and verify, mark devices for wipe while preserving acknowledgement tokens with no normal access, invalidate sessions, app credentials and remembered logins. Verify denial across web and DAV.
2. Recheck successor before destruction and each later grant. Freeze owned inventory, shares, group intersection and roles under write exclusion including other writers. Check capacity and backend support. Purge marked versions, trash and live trees via permanent backend operations with trash capture suppressed. Verify absence before clearing private manifests.
3. Reserve “Handover from <leaver> (YYYY-MM-DD)” using last day and unique suffix. Reuse recorded destination. Move verified remaining nodes in batches, retaining source until copy verification across storage. Map changed IDs and reconcile counts and bytes.
4. Rebind user, group, mail, federated and public shares through provider adapters preserving tokens, passwords, expiry, permissions and recipients. Verify existing links. Materialize eligible colleague grants exactly once. Exclude purged targets.
5. Transfer direct incoming shares from common-group sharers using frozen membership. For others send one consent action without granting or blocking. Keep independent group access separate.
6. Add missing memberships then group-admin assignments excluding admin. Preserve leaver memberships and flag instance administration for manual action. Verify backend results.
7. Set indefinite absence from effective cutoff, resolving configured name, organisation and successor. Verify reply integration as described in research.
8. Produce the FR-12 report from history and verified totals including retry attempts, exceptions and pending versus granted consent. Store PDF and deliver in-app and email to distinct human recipients. Verify delivery acceptance before completion. Reconcile uncertain external receipts manually before resend where transports lack idempotency.

### HR, audit and measurement (FR-13–21)

Map generic, Workday and SAP SuccessFactors sample JSON fields to the canonical contract through configurable paths without executable expressions. Restrict unsigned Setup to controlled pilot ingress. Separate transport verification, matching and plan commands. Commit event outcome and transitions together. Queue callbacks for each change against the latest accepted originating event. Keep polling available during outages. Validate HTTPS origin, port, path and resolved addresses against instance-approved entries at dispatch and every redirect, pin approved resolution, limit redirects to five and allow internal destinations only explicitly. Never forward credentials. Pause suspends sends without extending deadlines.

Publish post-commit audit events for all plan, attempt and connector changes including rotation and mode transitions. Emit leaver creation/change and successor nomination/completion Activity plus typed lifecycle events. Use aggregate-only opt-in metrics from the data model. Test redaction across reports, audit, error responses and Activity.
