<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan for Add from Link and Folder Feeds

**Feature** — `001-add-link-folder-feeds` (Spec Kit identifier, detached HEAD at `f8338cb584e`)  
**Date** — 2026-12-08  
**Input** — [Feature specification](spec.md)

## Summary

Extend authenticated Files with asynchronous link imports and folder-scoped feeds. Both use a durable queue and the same outbound transfer and byte-accounting services. Publish through Files with normal storage permissions, quota, locking and versions. Use a separate trigger entry point with per-feed authorization. Add administrator policy, redacted audit and Activity, notifications and opt-in aggregate telemetry.

## Technical Context

| Area | Design |
| --- | --- |
| Language | PHP 8.3+ per `composer.json`, TypeScript and Vue 3.5 per `package.json` |
| Dependencies | Nextcloud OCP AppFramework, Files, BackgroundJob, DB, HTTP client, security, Activity and Notification APIs, plus existing Files UI components |
| Storage | Nextcloud database via versioned Files migrations and query builder. Stream temporary content to private disk and publish through supported Files storage. |
| Testing | PHPUnit, existing database harness on SQLite and PostgreSQL, Vitest, and live Nextcloud with controlled HTTP sources and versions enabled |
| Target | Nextcloud 36 server, browser Files UI and external HTTPS trigger callers |
| Performance | Enqueue without downloading the body in the request. Bound memory independently of file size. Keep unrelated feeds runnable in parallel. Index queue, due schedules and allowance lookups. |
| Limits | Five redirects, 30 authorized trigger calls per rolling minute per feed, administrator file and budget ceilings, and one active run per feed |
| Scope | One-off imports in authenticated upload-capable folders. Feeds in eligible owner-backed folders, including incoming shares with Upload permission. Exclude Team folders and external mounts for feeds. |

## Constitution Check

Pre-design review found an unfilled constitution template in `.specify/memory/constitution.md`. The supplied repository guidelines provide the applicable gates.

| Gate | Phase 1 review |
| --- | --- |
| Reuse existing stack and maintain focused changes | Pass. Place the feature inside Files and use bundled integration interfaces. |
| Check authorization before operation | Pass at design level. Contracts cover submission, execution and publication checks, storage permissions and trigger authorization. |
| Cover all Files contexts | Pass at design level. Authenticated Files exposes the controls. Public shares and embedded picker/reference contexts exclude the controls, with server enforcement for public requests. |
| Test behavior, including failures | Pass at design level. Quickstart defines live acceptance and targeted automated coverage. Execution belongs to implementation. |
| Licensing and contribution | Pass for planning. Artifacts have SPDX headers. Implementation must include tests, the PHP autoloader check, human live validation and applicable contribution disclosures. |

## Project Structure

- `specs/001-add-link-folder-feeds/` contains this plan, [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [quickstart](quickstart.md).
- `apps/files/appinfo/` and `apps/files/lib/AppInfo/` register routes, background jobs, listeners and capabilities. Follow current controller and response-definition conventions.
- `apps/files/lib/{Controller,Service,Db,Migration,BackgroundJob,Listener}/` house request validation, feed state, scheduling, transfer, file publication and lifecycle logic.
- `apps/files/src/{newMenu,sidebar,components,services}/` houses the entry point, dialog, pending state and folder tab. Reuse the existing Files list refresh and localization patterns.
- `apps/files/lib/{Settings,Activity,Notification}/` and the existing admin audit and usage-report integration points carry policy and reporting.
- `apps/files/tests/` and colocated frontend specs cover behavior. Add shared-core tests only for changes to shared interfaces.

## Implementation Sequencing

1. Establish policy, persistence, queue, guarded HTTP transfer and allowance accounting. Exercise address enforcement and concurrent charging before enabling UI entry points.
2. Add import inspection, background publication, pending state and completion notifications.
3. Add feed management, scheduler, stable file publication, lifecycle listeners and pause handling. Verify owner storage with a shared-folder member and test version and rename behavior on live storage.
4. Add trigger authorization, rotation, signing and rate limiting. Verify public and embedded scope boundaries and race handling.
5. Connect Activity, audit and opt-in aggregate reporting. Run the quickstart against defaults on both fresh and upgraded instances. Schedule the design-partner acceptance for 14 January 2027 and target GA with 36.0.0.

For upstream implementation, discuss the storage and outbound-policy design with maintainers before coding. The review can proceed in focused changes around transfers, feed lifecycle and trigger integration.

## Complexity Tracking

No design-level gate violations identified.
