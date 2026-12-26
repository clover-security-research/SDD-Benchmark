<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan: Offboarding and Handover

**Branch** `001-offboarding-handover` (Spec Kit identifier, detached checkout at f8338cb584e) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Ship a default-enabled Nextcloud 36 app coordinating preparation, filtered Files access and eight resumable cutoff steps. Manual and HR submissions share one transactional plan service. Keep account disablement independent of bulk storage and callback queues.

## Technical Context

- **Languages and dependencies** PHP 8.3+, AppFramework, OCP, Symfony Console, Vue 3.5, TypeScript, Vite, Nextcloud Vue and localized strings. See [research](research.md) for PDF and provider choices.
- **Storage** Portable Nextcloud database migrations, app data for reports and existing Files providers for work. [Data model](data-model.md)
- **Platform and scale** Web, DAV, desktop and mobile on supported server databases. One open departure per account, many concurrent departures, unbounded trees processed in bounded pages, streamed ZIP and latest 500 deliveries per connector.
- **Performance** Run due checks every minute via system cron with dedicated time-sensitive workers and indexed claims. Dispatch immediate disablement on commit. Alert on overdue claims and measure deadline to access loss against five minutes. Use separate bulk and callback workers.
- **Testing** PHPUnit, Vitest, integration DAV and OCS fixtures, browser and live client exercises in [quickstart](quickstart.md). [Interface contracts](contracts/interfaces.md) cover app, HR, CLI and events.

## Constitution Check

Before research, pass. The constitution contains unfilled template examples only. Apply AGENTS.md scope, licensing, authorization, test and human review requirements. After design, pass. No constitutional exceptions. Before implementation open a maintainer discussion covering privileged role inheritance, unsigned Setup, approved internal redirects and cross-app APIs. Split review by the boundaries below. Require SPDX headers, autoloader check for new PHP files, behavioral coverage and human live validation before submission.

## Project Structure

### Documentation

```text
specs/001-offboarding-handover/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/interfaces.md
  quickstart.md
```

### Source code

```text
apps/offboarding/
  appinfo/  lib/{AppInfo,Controller,Db,Migration,Service,BackgroundJob,Command,Settings,Listener,Notification}/
  src/  templates/  tests/
apps/settings/src/sections/account-management/components/Users/
apps/{files,files_sharing,files_versions,files_trashbin,dav}/
lib/{public,private}/
core/shipped.json
vite.config.ts
build/integration/
```

Register shipped and default-enabled metadata, bootstrap services and Vite entries. Keep orchestration in offboarding and expose narrow provider operations from owning components. Preserve existing manual transfer behavior.

## Design by review boundary

### Scheduling and oversight (FR-01–07, 29–31)

Add Start offboarding to UserRowActions.vue, My offboarding to personal settings and Offboarding to administration. Gate server actions as in research. Instance and Offboarding admins manage all plans and operations. Scoped user admins and responsible leads manage only eligible targets. The lead toggle gates creation alone. Creator, leaver and current successor retain view rights independent of management. Show From HR (product) for connector sources. Preserve original creator on upsert. Deliver message and scope to leaver by notification and account email, notify new successor immediately, publish leaver creation/change/cancellation and successor nomination/completion Activity.

Emit audit history and app events from committed transitions. Audit connector lifecycle including automatic promotion. Only when opted in, compute monthly volume, HR fraction, median creation-to-cutoff days, distinct failed plans per step over plans reaching it and first-open fraction per successor nomination. Exclude background scans from opens.

### Preparation (FR-08–12)

Mount Handover from <leaver name> only for current successor. Filter owned work by current ancestry, excluding incoming mounts. Resolve permission before listing, cache lookup, search, thumbnail, stream, history, public link and resharing, including embedded consumers. Deny uncertain ancestry. Invalidate caches, DAV etags and grants on mark or generation change. Recheck long streams between chunks. Suppress marked descendants of shared ancestors, including archives. Replacement and cancellation revoke derived grants. Cancellation lifts plan restrictions. Unmark restores only otherwise eligible access.

Provide leaver folder controls and successor sidebar notes. Warn that prior downloads persist. Stream distinct marked roots once after ownership checks. Schedule reminder at deadline minus three days or immediately during shorter preparation, recomputing on reschedule.

### Cutoff (FR-13–21)

Freeze edits and preview atomically. Suspend derived shares until conversion. Use [attempt and effect records](data-model.md) throughout. Stop on failure, expose safe reason and retry only after correction.

1. Disable via IUser, revoke access and queue device wipes per research. Keep account and roles. Verify successor eligibility before disposal and again before transfer. Stop safely if ineligible.
2. Inventory disjoint personal roots, remove shares, purge live data without trash and permanently remove matching trash and versions. Verify absence. Fail closed on unresolved lineage. Retain aggregate counts and bytes only.
3. Snapshot remaining owned inventory and provider share metadata before moves. Check quota and storage capability. Reserve a unique Handover from <leaver> (<YYYY-MM-DD>) using last working day and suffix collisions. Move preserving hierarchy, verify contents and map old IDs to new.
4. Rebind or recreate user, group, mail, federated, public and eligible preview shares. Preserve tokens, password hashes, permissions, expiry and recipients. Enforce original owner rights on third-party resources. Fail if eligible continuity cannot be verified.
5. Evaluate original sharer group overlap before role changes. Transfer same-group incoming shares. For others notify each owner with Re-share with successor and record pending until authenticated approval and fresh rights check.
6. Add missing memberships then group administration, excluding admin and its administration. Flag instance admin membership. Leave source assignments intact.
7. Start indefinite absence effective at cutoff using replacement and configured template, defaulting to “<name> has left <organisation>. Please contact <successor>.”
8. Reconcile history, attempts, moved counts/bytes, shares by outcome, assignments, exceptions and aggregate purge totals. Deliver in-app and account email with authenticated PDF link to distinct creator and successor, using connector owner for HR. Record channel receipts, finalize report with completion history and publish completion.

### HR (FR-22–28)

Provide name, product presets (canonical and configurable custom), mapping editor, state badge, address, one-time secret, test event, callback default and delivery inspector. Apply [transport rules](contracts/interfaces.md) before business processing. Keep HR access confined to its events. Isolate retries from plan execution and expose no personal paths in operational output.
