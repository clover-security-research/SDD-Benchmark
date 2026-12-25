<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan: Access Requests for Files and Folders

**Branch** `001-access-requests` (Spec Kit feature identifier, detached checkout at `f8338cb584e`) · **Date** 2026-12-24 · **Input** [Feature specification](spec.md)

## Summary

Extend files_sharing with an owner-bound request lifecycle shared by Files, login, email and folder rules. Keep existing internal links and grant ordinary revocable shares through Nextcloud providers. Deliver the local manual flow first, then upgrades and external identities, followed by automation. Include policy, expiry and history in every slice.

## Technical Context

- **Language/Version** — PHP 8.3 baseline, TypeScript and Vue 3.5 with Vite.
- **Primary dependencies** — AppFramework, OCP Files, Share, Notifications, Mail, Activity, event dispatcher, background jobs and existing federation and mail providers. No new packages.
- **Storage** — Nextcloud database migrations and query builder, typed app configuration and existing share storage.
- **Testing** — PHPUnit, Vitest, SQLite and PostgreSQL integration runs, live browser and mail trials.
- **Target platform and type** — Nextcloud 36 bundled web apps and OCS APIs, desktop and mobile browsers. Partner beta target 14 January 2027.
- **Performance and scale** — Batch fan-out and expiry by indexed cursor. Resolve candidates from target shares and rules from ancestors without scanning all accounts or descendants. Keep eligible automation synchronous. Enforce 20 combined public submissions per IP per rolling hour.
- **Constraints** — Preserve disclosure boundaries, normal opening, existing passwords and expiry, private partner network controls and one outcome per generation. See [research](research.md) for resolved choices.

## Constitution Check

Before design, the constitution contains only unratified template placeholders. No project-specific constitutional gates apply. Repository gates require scoped changes, SPDX, server checks before access, reuse, tests for changed logic and live human validation before submission.

After design, pass for planning. The [model](data-model.md) centralizes authorization-sensitive transitions, the [contract](contracts/access-requests.md) separates audiences and the [validation guide](quickstart.md) covers failure and success paths. Runtime gates remain for implementation. Discuss cross-app policy and mail interactions in a maintainer ticket before coding.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/access-requests.md
  quickstart.md
```

### Source Code (repository root)

```text
apps/files/lib/Controller/ViewController.php
core/Controller/LoginController.php
core/src/views/Login.vue
apps/files_sharing/
  lib/{AppInfo,Controller,Db,Migration,Service,Listener,BackgroundJob,Notification,Activity}
  src/{views,components,services,files-sidebar.ts}
  tests/{Controller,unit}
apps/settings/src/sections/sharing/
apps/admin_audit/
lib/public/Log/Audit/
```

**Structure decision** — Keep lifecycle services and migrations in files_sharing. Use optional event listeners for Files and login so disabling the app preserves existing navigation. Reuse audit events and provider APIs. Keep Vue tests beside components and PHP tests in the owning app.

## Design and delivery boundaries

1. **Entry and policy (FR-001–005, 015).** Add typed settings to AdminSettingsSharingForm and useSharingSettings. Compute effective options server-side, intersecting outgoing settings on every operation. Master off hides entry points and blocks submissions, decisions and automation while allowing withdrawal, status and expiry. Reuse one localized card for missing access and public login continuation. Validate before enrichment or notification.
2. **Manual lifecycle (FR-005–010, 012).** Register request, authority and grant services in the app. Use the slot and operation protocol in the model. Recompute eligibility for every answer including signed-out actions. Add Requests to SharingTab, dispatch actionable notifications and mail, and register a timed expiry and delivery worker. Cancel stale alerts on transitions. Send local outcomes through Notifications and external outcomes through verified mail with status, note and applicable provider link. Retry delivery independently.
3. **Upgrades and partners (FR-004, 010–012).** Add Request edit access to the recipient's own UnifiedShareEntry via UnifiedShareList. Bind the direct share and update in place. Resolve partner profiles with bounded trusted requests and retain sanitized snapshots. Route grants through user, mail or remote providers. Disable unsupported levels and fail closed on policy changes.
4. **Rules (FR-013–014).** Add folder-only Rules under Requests. Evaluate on submission and mailbox verification through the same grant service. Suppress pending alerts on immediate success. Fall back to manual review when ineligible. Rule removal leaves grants intact.
5. **History and measurement (FR-016–017).** Emit creation, approval by channel, decline, withdrawal, expiry and rule changes to owner and deduplicated decider Activity and CriticalActionPerformedEvent for admin audit. Include actor, applicable level and rule creator. Audit additionally records requester type and identifier, item ID, path and resulting share ID when applicable. Exclude capabilities and private messages. With consent aggregate creations by type, median decision duration, email and rule shares of decisions and final missing opens over internal opens. Correlate login continuations once. Drop measurement samples on opt-out.

## Complexity Tracking

No constitutional exceptions. Provider reconciliation and the mobile email interaction require dedicated acceptance trials before rollout. Keep review units aligned with the delivery boundaries above.
