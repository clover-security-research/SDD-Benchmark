<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan for Add from Link and Folder Feeds

**Feature** `001-link-folder-feeds` · **Checkout** detached HEAD at `f8338cb584e` · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Extend the bundled Files app with background HTTP(S) imports and one managed file per folder feed. Use one transfer pipeline for imports and all feed initiators, with a dedicated outbound policy, bounded staging, durable accounting and permission checks before publication. Keep folder and managed file identity in Files. Use standard sharing, versions, locks, trash and quota behavior.

## Technical Context

| Area | Choice |
|---|---|
| Runtime | Nextcloud 36 dev, PHP 8.3+, TypeScript and Vue 3.5, Node 24 and npm 11 for the Vite build |
| Dependencies | Nextcloud AppFramework, Files, background jobs, DBAL, crypto, notifications and activity interfaces. Guzzle/cURL through a Files-scoped HTTP adapter. |
| Storage | Files app DB migrations and typed mappers, instance app config, bounded temporary files and existing Files storages. Portable across supported databases. |
| Testing | PHPUnit and SQLite/PostgreSQL integration checks, Vitest and a live Nextcloud verification pass. |
| Target | Authenticated Files UI and Files administration, plus an external POST trigger. Imports can target supported writable mounts. Feed creation is scoped to eligible regular folders. |
| Performance | Queue returns independently of transfer time. Transfer memory is bounded independently of file size. Due feeds are selected in bounded batches by indexed time. Independent feeds can run concurrently within shared user budgets. |
| Constraints | Verified destination for every outbound hop, current switches and permissions, protected secrets, no partial publication, stable managed identity, strict concurrent allowance and trigger accounting. |

## Constitution Check

**Before research and after design** — Pass. The constitution is an unratified template with no project-specific gates. Apply repository guidance for scoped changes, license headers, authorization before operations, supported UI contexts, automated behavior tests and live verification of runtime changes. Run `build/autoloaderchecker.sh` when implementing new PHP files. Confirm maintainer direction in a discussion ticket before implementation because transport and publication span several subsystems.

## Project Structure

```text
specs/001-link-folder-feeds/
  plan.md
  research.md
  data-model.md
  contracts/folder-feeds.md
  quickstart.md
apps/files/
  appinfo/                 Routes and app metadata
  lib/
    AppInfo/               Service and listener registration
    BackgroundJob/         Dispatch, execution and cleanup
    Controller/            Member, trigger and admin endpoints
    Db/                    Feed, attempt and allowance mappers
    Migration/             Schema and indexes
    Service/               Eligibility, transfer, publication and scheduling
    Activity/              Folder events
    Event/                 Sanitized audit integration events
    Notification/          Import completion and feed failure or pause notices
    Settings/              Files administration
  src/
    newMenu/               Add from link action
    sidebar/               Folder Feeds tab
    components/            Dialog, feed controls and import status
  tests/
apps/admin_audit/
  lib/                     Conditional feature event logging
  tests/
```

Extend existing components and event paths where they already satisfy the feature. Any narrowly scoped Files storage or versions changes needed for safe publication belong beside their existing primitives and tests. Expose aggregate usage through the opt-in reporting integration described in [research](research.md).

## Design Sequence

1. Establish migrations, configuration and eligibility checks. Build the scoped transport, staging, accounting and storage publication path used by imports.
2. Add persisted feed configuration, due-job dispatch, leases, identity-preserving publication and member lifecycle handling. Bind final publication to current state and permissions.
3. Wire authenticated Files and admin interfaces, external triggers and sanitized operational reporting. Validate eligibility in every entry point.
4. Run the [validation guide](quickstart.md), including multi-worker races, version retention, failure cleanup and the specification's acceptance measures.

[Research](research.md) · [Data model](data-model.md) · [Interface contract](contracts/folder-feeds.md)
