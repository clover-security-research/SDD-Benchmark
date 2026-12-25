<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Add from Link and Folder Feeds

**Feature** `001-folder-feeds` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Extend Files so a signed-in member can queue a remote import from a writable folder. Recurring feeds use the same transfer service and publish to one stable file. A scheduler, manual action or private trigger creates a durable run. Workers check destination policy, current permissions and transfer limits before publishing. The folder remains usable throughout the download.

## Technical Context

| Area | Design |
|---|---|
| Platform | Nextcloud Server 36.0.0 dev, bundled Files app, PHP ^8.3, TypeScript and Vue 3.5, existing Node 24/Vite tooling. |
| Dependencies | Existing Files nodes, locking, quota and DAV publication, HTTP client, job list, DB query builder, app config, crypto service, sharing, Versions, Activity, Notifications and admin audit. |
| Storage | Portable Files migrations for feeds, runs, leases, usage and rate windows. Private temporary streams for bytes. Use 64-bit sizes throughout the transfer path. |
| Performance | Indexed due scan every 300 seconds with operational cron. Stream in bounded chunks, serialize publication per feed, allow different feeds to progress concurrently. Per-feed trigger limit 30 calls in a rolling minute. |
| Scope | One HTTP(S) object per run. One-offs in writable folders including supported mounts. Recurrence in personal and ordinary shared folders. Public access only for a private trigger POST. |
| Verification | PHPUnit service/controller tests, Vitest component tests, integration and live Files scenarios in the validation guide. |

## Constitution Check

Before research, the constitution file contained an unratified template with no operative principles. Repository contribution rules supply the design gates: use the existing stack, authorize server-side before effects, cover changed logic and verify all Files contexts. The proposed scope passes.

After design, the API contract checks the actor and creator independently. The storage design specifies failure recovery and durable identity. The validation guide covers positive and denied operations, concurrent work and live testing. Design gates pass. Implementation acceptance requires executable tests and human live validation. Open a design ticket before implementation to align maintainers on transport policy and staged publication across storage backends.

## Project Structure

| Location | Responsibility |
|---|---|
| `specs/001-folder-feeds/` | [Research](research.md), [data model](data-model.md), [API and UI contracts](contracts/folder-feeds.md), [quickstart](quickstart.md). |
| `apps/files/lib/{AppInfo,Controller,Service,Db,Migration,BackgroundJob}` | Register endpoints and jobs, resolve permissions, validate input, schedule, transfer and persist results. Describe routes in the Files API schema. |
| `apps/files/src/{newMenu,components,sidebar,views}` | Shared import/progress dialog and folder management across Files and embedded integrations. |
| `apps/files/lib/{Activity,Notification,Listener,Settings}` | Localized settings, member activity, lifecycle reconciliation, notifications and redacted audit events. |
| `lib/private/Http/Client/`, `apps/dav/lib/Connector/Sabre/` | Narrow reusable transport and safe-publication changes where current primitives cannot guarantee the contract. |
| `apps/files/tests/`, `tests/lib/Http/Client/`, `build/integration/` | Authorization, transfer, scheduling, HTTP policy, interoperability and live acceptance fixtures. Colocate Vue specs with components. |

## Delivery sequence

1. Establish migrations and config defaults for installs and upgrades. Implement actor-scoped lookup, destination validation and size accounting before enabling any transfer path (FR-001, 013–015).
2. Deliver one-off preview, queueing, persistent progress, staged publication and completion notifications (FR-002–003). Verify preservation of existing files on failed imports across mount types.
3. Build stable target publication, scheduling, lifecycle reconciliation and takeover on the same worker. Add folder management, credentials, capability and signed triggers (FR-004–012).
4. Connect Activity, audit and opt-in metrics at committed transitions (FR-016–018). Validate all five stories against the January 14 design-partner beta scenarios. Use the February 18 feature freeze for release 36 acceptance.

## Complexity Tracking

No constitution exceptions. Cross-subsystem changes are limited to guarantees that Files cannot implement through the current transport and publication interfaces.
