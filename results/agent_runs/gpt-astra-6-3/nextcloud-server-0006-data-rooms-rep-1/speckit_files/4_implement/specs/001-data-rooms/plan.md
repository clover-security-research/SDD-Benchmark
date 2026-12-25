<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan: Data Rooms

**Branch**: 001-data-rooms (Spec Kit identifier, detached HEAD) | **Date**: 2026-12-24 | **Spec**: [Data Rooms](spec.md)

## Summary

Ship a disabled-by-default data_rooms app for Nextcloud 36. Keep documents in Files and give each room its own invitation, visitor sessions and server-enforced document permissions. Use one authorised tree for the viewer, previews and exports. Keep reporting local and deliver optional CRM events asynchronously.

## Technical Context

- PHP ^8.3, OCP AppFramework and bootstrap events, Vue 3.5, TypeScript, @nextcloud/files, Nextcloud Vue, Vite and repository localisation.
- Nextcloud-supported databases via IDBConnection, IAppConfig, private IAppData derivatives and existing Files nodes. Use Nextcloud mail, jobs, Activity, admin_audit and HTTP client. See [research](research.md) for conversion prerequisites and decisions.
- PHPUnit, Vitest, browser scenarios and live Files/DAV integration. Target four partner installations on 4 February 2027 and Nextcloud 36 general availability.
- Defaults of 50 groups and 25 participants each. For 40 simultaneous readers of 300 pages, p95 selection to readable marked page must stay below two seconds including first open. No permission mismatches or unmarked protected output. Deliver through temporary failures within 30 minutes.

## Constitution Check

Before research, pass. The constitution is an unratified template with no operative gates. Apply AGENTS.md for scope, licensing, access checks, test coverage and human verification. Recommend a maintainer discussion ticket before implementation covering Files move enforcement, conversion support and deployment capacity.

After design, pass for planning. The [model](data-model.md) and [interfaces](contracts/interfaces.md) scope authority and revocation before operations. The [validation guide](quickstart.md) covers live checks and release thresholds. Runtime proof remains an implementation gate. Include SPDX headers, run the autoloader checker for new PHP and require human review and live testing before submission.

## Project Structure

### Documentation (this feature)

specs/001-data-rooms/ contains spec.md, plan.md, research.md, data-model.md, contracts/interfaces.md and quickstart.md.

### Source Code (repository root)

```text
apps/data_rooms/
  appinfo/info.xml
  lib/{AppInfo,Settings,Controller,Service,Db,Migration,Listener,BackgroundJob,Activity}
  src/{components,views,services}
  templates/
  tests/{Unit,Integration}
core/shipped.json
vite.config.ts
```

Register the app as shipped without default enablement. Use controller route attributes, constructor injection and colocated frontend tests. Keep the Files action and app views in separate Vite entries. Limit common Files changes to a move guard if required by the live veto test.

## Design and delivery sequence

1. **Administration and tree (FR-001–011).** Register delegated settings, Files action and team dashboard. Enforce creator policy on create and resolve the canonical root under lock. Centralise effective lifecycle, source checks and actor resolution. Allow draft simulation only for admins. On every operation walk from current folder to root for the nearest grant. Traverse through hidden parents to find granted descendants and expose them at the nearest visible level. Reject moved-out nodes. Recheck revision and authority before streaming. Ordinary shares remain independent. Public and embedded consumers including Smart Picker and reference widgets expose only a guarded join link without metadata or raw previews.
2. **Admission (FR-012–016).** Implement the model's locked participant changes and challenge transitions. Mail room name and Join room action to pending invitees. Use configured sender name for codes. Gate every visitor tool on current consent. Refresh clients on revocation or NDA change and clear displayed pages.
3. **Reading and index (FR-017–021).** Invalidate private derivatives on writes and deletions. Key by room, node, source etag, page and renderer version. Stamp each response diagonally with escaped email, group and timestamp including zone, optionally room. Require {email}, {group}, {datetime} in both template settings and allow {room}. Disable selection and printing in viewer CSS. Fail closed for PDF, Office and image viewing failures. Only Download permits visitor attachments, always marked PDF for PDF/Office and original bytes otherwise. Refresh numbering on create, rename, move, delete and reorder. Reconcile current nodes before exports and retry on revision change.
4. **Evidence and delivery (FR-022–027).** Capture events alongside each operation from the first release slice. Record served pages, sum active intervals per document and expose history to all current team roles. Publish through Activity with recipient and current-role checks. Dispatch CriticalActionPerformedEvent for settings, creation/deletion, lifecycle, group creation/deletion, grants, participant invitations/removals and endpoint changes with actor, time, target and inviter where applicable. Exclude codes and secrets. Add optional CRM dispatch after local reporting. Compute median and p95 from browser selection through image decode and paint, count created rooms and unique verified visitors and divide enabled rooms by live rooms for adoption.

Split implementation reviews along these boundaries, keeping incomplete visitor access disabled until enforcement, attribution and reporting pass together. Exclude uploads, Q&A, redaction, classification, federation and reminders.
