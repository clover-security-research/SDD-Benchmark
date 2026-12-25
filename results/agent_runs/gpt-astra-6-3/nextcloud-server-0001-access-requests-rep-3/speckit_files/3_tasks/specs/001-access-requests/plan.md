<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan: Access Requests for Files and Folders

**Branch** 001-access-requests (Spec Kit identifier, detached HEAD) · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Keep ordinary file navigation and sharing intact. Build the request lifecycle inside files_sharing, with one authorization and grant service for Files, notifications, email and automatic rules. Persist decisions separately from ordinary revocable shares. Introduce manual local flows first, then external providers and automation.

## Technical Context

| Area | Choice |
|---|---|
| Language/version | PHP ^8.3, TypeScript, Vue 3.5 and existing JavaScript entry points |
| Primary dependencies | Nextcloud AppFramework, OCP Files, Share, Federation, Mail, Notification, Activity, background jobs, Nextcloud Vue and Vite. No new packages. |
| Storage | Existing SQL connection, portable migrations and app config. Private app data for cached avatars. |
| Testing | PHPUnit via autotest, Vitest, provider integration and live browser/phone trials |
| Target platform | Nextcloud Server 36 web app, desktop and mobile, optional email sharing, federation and admin audit |
| Performance | SC-001 through SC-005 in [quickstart](quickstart.md). Keep ordinary opens free of recipient enumeration. Batch notification fan-out and expiry. Cache partner profiles once per generation. |
| Constraints | No authority from a numeric ID, no implicit domain proof, 20 public attempts per IP per rolling hour, one grant per approval. Preserve existing public links. |
| Scale/scope | One active generation per item and identity. Page reviews and candidate expansion, index deadlines and lookup by ancestor IDs. No instance-wide user scan, inbox or extra approval chain. |

## Constitution Check

**Before research — pass.** The checked-in constitution contains template placeholders only. No ratified gates apply. Apply AGENTS.md requirements for scope, authorization before operations, licensing, tests and human verification. Recommend a maintainer discussion ticket before implementation because this crosses Files, sharing providers and core login.

**After design — pass.** The design uses existing frameworks and provider checks, scopes signed-out authority, and specifies unit, integration and live validation. Require SPDX headers, translated UI, build/autoloaderchecker.sh for new PHP files and human live verification before submission. Split review by the stages below with incomplete entry points kept unavailable. No constitution exceptions.

## Project Structure

### Documentation (this feature)

- [plan.md](plan.md) and [research.md](research.md)
- [data-model.md](data-model.md), [contracts/access-requests.md](contracts/access-requests.md) and [quickstart.md](quickstart.md)

### Source Code (repository root)

```text
apps/files/lib/Controller/ViewController.php
core/Controller/LoginController.php
core/src/views/Login.vue
apps/files_sharing/
  appinfo/
  lib/{AppInfo,Controller,Migration,Db,Service,BackgroundJob,Notification,Activity,Listener}/
  src/{files-sidebar.ts,views,components,services,public}/
  tests/
apps/settings/lib/Settings/Admin/Sharing.php
apps/settings/src/sections/sharing/
apps/admin_audit/lib/Listener/
```

**Structure decision** Keep new Db and Service classes app-local. Use optional listeners for Files and login integration so disabling files_sharing retains existing behavior. Keep tests alongside existing app tests and frontend suites.

## Implementation sequence

### 1. Policy, storage and entry points (US1, US6 · FR-001–005, 017)

Implement the [model](data-model.md) and [contract](contracts/access-requests.md). Register services and jobs via app bootstrap and metadata. Bind AdminSettingsSharingForm.vue and useSharingSettings.ts to validated app configuration. Default master and automation on, expiry 30 days, unset external flags inherit provider settings. Intersect explicit flags with live sharing availability on every submission and decision. Preserve tracking, withdrawal and expiry while disabled.

In ViewController::showFile intercept only failed numeric resolution after redirectToFile, preserving indexViewFileid fallback. Validate loginRedirectUrl server-side against the local route before providing invitation state to Login.vue. Resolve live owner and storage type separately from viewer access. Exclude trash, group folders and external mounts. Use viewer-authorized preview endpoints only. Count public POST attempts atomically using the framework's trusted-proxy-aware client IP before validation or remote work.

### 2. Manual workflow and upgrades (US1–3, US6 · FR-005–013, 018)

Seed candidates from IManager::getAccessList with ancestor expansion, owner and provider membership including groups and teams. During absence include the last modifier if available. Reopen each candidate's mount and verify effective SHARE or ownership, exclude requester and deduplicate. Recompute at review and decision, filtering stale notifications on render. Never wait for optional last-editor data. Expose Requests through files-sidebar.ts and own-entry upgrades in both SharingTab.vue variants. Keep shared components safe in public and embedded views.

Map View to READ, Edit adds UPDATE and folder CREATE/DELETE, Edit & share adds SHARE. Intersect choices with actor grant rights and instance restrictions. Reject excessive levels. Extract applicable ShareAPIController policy checks for explicit principals. Recheck owner, item, group restrictions, expiry and provider password requirements before writes. Use IManager newShare/createShare with owner node and owner as sharedBy for user, email or remote types. For upgrades reload the qualified share ID, verify owner, item and individual recipient, union current bits and require a strict gain within authority before updateShare. Block revoked, changed or conflicting targets and never edit group grants. Verify owner management and independence from the answering colleague.

Use the model's reservation and recovery protocol. Require provider-specific correlation tests before enabling a channel. Deliver confirmation with “See your request” to account, supplied email or trusted partner contact, preserving status when mail is unavailable. Notify each eligible manual decider in-app and by mail using the same profile snapshot. Clear alerts on closure, suppress obsolete queued sends and route outcomes to local notifications or external mail with status, note and applicable share link. Coordinate provider mail to avoid duplicate delivery.

### 3. External flows and rules (US4–5 · FR-014–016)

Follow [research decisions](research.md) for trusted profiles, mailbox proof and signed-out actions. Limit rule management to live folder deciders and group selection to current memberships. Match exact domains or group IDs on current ancestry only for View. Recheck creator authority, owner continuity, membership, proof and automation inside the approval reservation. Exclude self-approval. Fall back to manual review for ineligible matches, higher levels and federation. Use the ordinary provider's password and delivery flow, opening only a policy-permitted verified destination in the same tab.

### 4. Review and measurement (US6 · FR-018–019)

Publish creation, manual/automatic approval, decline, withdrawal, expiry and rule changes through Activity for owner and eligible deciders and typed events consumed by admin_audit. Include actor, level and rule creator. Audit adds requester type and identifier, item ID and path, requested level and share ID when applicable. Exclude secrets and message bodies. Gate measurement at collection and export on explicit telemetry consent, default absent consent to off. Count one final result per internal link navigation across login redirects. Use the validation guide for formulas and rollout checks ahead of 14 January partner beta, 18 February freeze and 36.0.0 release.
