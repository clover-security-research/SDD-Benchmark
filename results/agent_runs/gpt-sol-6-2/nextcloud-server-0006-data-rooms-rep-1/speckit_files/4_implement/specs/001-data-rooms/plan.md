<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan for Data Rooms

**Branch** `001-data-rooms` · **Date** 2026-12-09 · **Input** [Data Rooms specification](spec.md)

## Summary

Ship Data Rooms as a disabled-by-default Nextcloud 36 app. Deal teams start from an authorized folder in Files, configure a scheduled room and grant bidder groups access to selected documents. A dedicated email-code session and shared server-side policy protect the room's metadata, viewer, downloads and exports. Documents stay in Files. Room Activity, administrative audit events and asynchronous CRM delivery record the activity defined in the specification.

## Technical Context

| Area | Choice |
|---|---|
| Language and tooling | PHP 8.3 minimum per Composer, Vue 3, TypeScript, Nextcloud Vue, root Vite build with Node 24 and npm |
| Server integration | AppFramework routes and middleware, OCP Files and Share policy, Mail, BackgroundJob, Activity, Audit and HTTP client |
| Rendering and exports | Page-aware adapter with Imagick/PDF delegate and configured LibreOffice. PHP ZIP and XML facilities for XLSX |
| Storage | Portable Nextcloud migrations and QBMapper, existing Files nodes, private temporary files and derived render storage |
| Test strategy | PHPUnit, SQLite and PostgreSQL integration runs, Vitest, live Nextcloud validation |
| Platform | Nextcloud 36 server, authenticated Files and standalone public browser experience |
| Performance | p95 under 2 seconds to first page on a 300-page PDF, measuring cold and repeat opens separately with 40 repeat opens |
| Capacity | Default 50 groups per room, 25 participants per group including pending invitations |
| Scheduling | Synchronous deadline enforcement, closure bookkeeping within five minutes with system cron |
| Release scope | Beta 4 February 2027, feature freeze 18 February 2027. FR-023 exclusions apply |

## Constitution Check

**Before research.** The constitution is an unfilled template and declares no ratified gates. Apply repository requirements in `AGENTS.md` for existing conventions, server-side authorization, SPDX headers, logic coverage and live validation. Keep the plan scoped to FR-001 through FR-023. No exception is needed for planning.

**After design.** Passed at design level. AppFramework, existing Files paths and supported server interfaces anchor the design. The contracts require authorization before side effects and data access. Unit, integration and live checks are specified. The Activity bridge keeps sensitive details behind current membership because the OCP Activity manager has no read-time authorization hook. Runtime gates remain for implementation, including measured performance and confirmation of the source provider adapters. No complexity exception is requested.

## Project Structure

```text
specs/001-data-rooms/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── room-interfaces.md
│   └── activity-webhook.md
└── quickstart.md

apps/data_rooms/               # Proposed app
├── appinfo/                   # App metadata, delegated settings and routes
├── lib/
│   ├── AppInfo/               # Bootstrap, listeners and job registration
│   ├── Controller/            # Internal, visitor and instance administration routes
│   ├── Db/                    # Entities and mappers
│   ├── Migration/
│   ├── Service/               # Source authority, authorization, rendering and indexing
│   ├── BackgroundJob/         # Schedule, expiry and delivery
│   ├── Activity/
│   └── Settings/
├── src/                       # Files action and room entry points
├── templates/
└── tests/
core/shipped.json              # Disabled-by-default app registration
vite.config.ts                 # App entry points via repository build configuration
```

## Design

1. Register the app and instance settings (FR-001). Integrate the authenticated Files action with a server-side eligibility check. Build a live canonical source resolver and serialize hierarchy checks across concurrent root mutations. Keep ordinary Files and public links on their existing routes (FR-002–005).
2. Store room settings, internal roles, bidder groups, memberships and grants (FR-003–007, FR-013). Keep room lifecycle and source authority independent. Use one scope resolver for navigation paths, metadata, content and admin preview (FR-008–009). Existing Files permissions still govern internal document reads and mutations. Full room index and room Activity are explicit room-role capabilities.
3. Implement challenge verification, fixed-expiry visitor sessions and versioned NDA acceptance (FR-010–012). Scope visitor state to the room, check it before data access, and recheck before releasing long-running personalized output. Record a single closure event per open period regardless of how closure is finalized.
4. Serve authorized page images through the room, with recipient attribution composed server-side. Generate downloads and index formats from the same authorized source revision and audience snapshot. Reconcile the index with live source hierarchy and apply filtering after canonical numbering (FR-014–018).
5. Record durable room events and administration audit actions. Queue CRM delivery with separate state, encrypted secrets and current destination validation on each attempt. Collect aggregate product metrics through authorized operator reporting without sending visitor addresses to metrics (FR-019–022).

See [research decisions](research.md), the [data model](data-model.md), [room interfaces](contracts/room-interfaces.md), [Activity and CRM delivery](contracts/activity-webhook.md) and [validation scenarios](quickstart.md).
