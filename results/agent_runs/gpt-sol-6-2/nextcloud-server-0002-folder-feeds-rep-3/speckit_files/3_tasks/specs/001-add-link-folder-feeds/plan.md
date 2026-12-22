<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->


# Implementation Plan — Add from Link and Folder Feeds

**Feature branch identifier** — `001-add-link-folder-feeds` (Spec Kit selection, Git detached at `f8338cb584e`)  
**Date** — 2026-12-08  
**Input** — [Feature specification](spec.md)

## Summary

Add asynchronous one-off imports and single-file recurring or triggered feeds to the bundled Files app. Use authenticated Files interfaces for management, durable background runs for transfers, a shared outbound policy and byte ledger, and the filesystem layer for permission-checked publication. Preserve managed file identity across updates and renames.

## Technical Context

| Area | Choice |
| --- | --- |
| Language | PHP 8.3-compatible server code, TypeScript and Vue 3 Files UI |
| Dependencies | Existing Nextcloud AppFramework, Files, HTTP client/proxy configuration, DBAL, background jobs, Activity, Notifications, Versions, admin audit and opt-in usage reporting |
| Storage | ConfigLexicon app settings, portable relational metadata via migrations and QBMapper, private temporary staging, ordinary Nextcloud destination files |
| Testing | PHPUnit via `autotest.sh`, existing Vitest and Playwright conventions, live two-user acceptance |
| Platform | Nextcloud 36 web and CLI cron on supported server databases and storage, including shared deployments |
| Performance | Bounded-memory streaming up to configured cap, immediate durable trigger acknowledgement, scheduled eligibility within five minutes under normal cron, independent feeds run concurrently |
| Constraints | Current Upload permissions and switch state at execution and publication, verified destinations on each request, one publisher per feed, atomic byte accounting, protected secrets |
| Scope | One HTTP(S) file per operation. Feeds in eligible home-backed folders and writable shares of those folders. One-off imports also support Team folders and external mounts |

## Constitution Check

**Before research** — The constitution is an unratified template with no operative gates. Apply the repository's AGENTS.md and contribution policies. Keep the design in Files, reuse existing services, require server-side authorization, and plan behavioral tests and live validation. Discuss the cross-subsystem design with maintainers before implementation.

**After design** — Pass. Existing app boundaries cover UI, jobs and metadata. Cross-app changes are limited to event consumers and any required shared filesystem or HTTP transport support. Access, lifecycle, privacy and concurrency invariants are specified in the research, data model and contracts. Implementation must test changed logic, run `build/autoloaderchecker.sh` for new PHP files, and validate runtime behavior on a live instance before submission. Human review, AI attribution and human DCO sign-off apply at submission.

## Project Structure

- `apps/files/appinfo/routes.php` and `apps/files/lib/Controller/` for OCS management and the external trigger.
- `apps/files/lib/{ConfigLexicon.php,Settings,Capabilities.php}` and `apps/files/src/main-settings-admin.ts` for switches, limits and admin UI.
- `apps/files/lib/{Db,Migration,Service,BackgroundJob,Listener,Event,Activity,Notification}` for persistence, worker orchestration, lifecycle and feedback.
- `apps/files/src/{newMenu,sidebar,components,services}` for the dialog, progress and Feeds tab. Review Files, public sharing and embedded entry points for eligibility.
- `apps/admin_audit` and usage reporting integration for structured audit events and aggregate metrics.
- `apps/files/tests/`, frontend tests beside their existing patterns, and `tests/playwright/` for coverage.

## Implementation sequence

1. Establish settings, persistence, authorization and folder identity. Verify owner-backed publication and outbound transport compatibility as early integration gates.
2. Deliver shared guarded transfer and staged publication with budget accounting, one-off dialog, progress and completion feedback (FR-001–003, FR-009–011).
3. Add feed CRUD, scheduling, run serialization, version-preserving publication and lifecycle recovery (FR-004–007, FR-012–014).
4. Add the external trigger, admin controls, activity, audit and opt-in reporting (FR-008, FR-015–017). Enforce release exclusions (FR-018).
5. Run [acceptance validation](quickstart.md), including upgrade defaults, permission changes, concurrent workers, proxy policy and live version preservation.

## Design artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [HTTP and UI contracts](contracts/interfaces.md)
- [Validation guide](quickstart.md)
