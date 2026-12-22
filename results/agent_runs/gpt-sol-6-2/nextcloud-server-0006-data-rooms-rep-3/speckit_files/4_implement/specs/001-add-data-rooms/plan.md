<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation plan for Data Rooms

**Feature** — `001-add-data-rooms`  
**Checkout** — Detached HEAD at `f8338cb584e`  
**Date** — 2026-12-09  
**Specification** — [Data Rooms](spec.md)

## Summary

Publish a governed, read-only bidder view of existing Nextcloud folders. Add a disabled-by-default bundled app with its own room lifecycle, deal-team roles, email-code sign-in, NDA acceptance and group grants. Reuse Nextcloud Files and sharing authority, with dedicated routes for room pages, watermarked delivery, exports, administration and CRM events.

## Technical context

| Area | Design |
|---|---|
| Languages | PHP 8.3 or newer per `composer.json`, TypeScript and Vue 3 per `package.json` |
| Framework | Nextcloud 36 AppFramework, Files Node API, sharing policy, mail, background jobs, Vue and Vite build |
| Storage | Nextcloud DBAL migrations and mappers on supported instance databases, existing source storage, private bounded conversion cache |
| Rendering | Isolated Office-to-PDF conversion and server-side page rasterization, see [research](research.md) |
| Tests | PHPUnit, Vitest, Nextcloud integration tests and contributor validation on a live instance |
| Platform | Nextcloud server and supported browsers, with mail and rendering capabilities provisioned for enabled deployments |
| Scale | Defaults of 50 groups per room and 25 participants per group including pending invitations. Paginate listings and bound conversions, exports and webhook response capture. |
| Performance | Under 2 seconds p95 to display the first personalized page of the representative 300-page document, including cold and repeat opens. Measure on representative beta storage and hardware. |

## Constitution check

Before research, `.specify/memory/constitution.md` contained the unfilled template, so the applicable gates came from repository contributor guidance and the feature specification. The design uses established app boundaries, places authorization before operations and plans behavior coverage and live validation.

After Phase 1 the same gates pass at design level. The contracts scope public sessions to one room, apply current authority to every read and mutation, and keep integration egress subject to instance approval. Migrations, translations, SPDX headers and the PHP autoloader checker are part of implementation acceptance. Live checks, regression coverage for existing public shares and contributor review remain release gates.

## Project structure

```text
apps/data_rooms/
├── appinfo/                  Registration, routes and settings
├── lib/
│   ├── AppInfo/              Bootstrap and listener registration
│   ├── BackgroundJob/        Lifecycle reconciliation, rendering warmup and deliveries
│   ├── Controller/           Deal-team, visitor and delegated settings routes
│   ├── Db/                   AppFramework entities and mappers
│   ├── Listener/             File lifecycle, audit and Activity integration
│   ├── Migration/            Portable room schema
│   ├── Service/              Access, rooms, identity, index, rendering and CRM
│   └── Settings/             Data rooms administration panel
├── src/                      Vue views, stores and API clients
├── templates/                Authenticated and visitor page shells
└── tests/                    PHP unit and integration coverage
apps/files/src/actions/       Folder action entry point
build/integration/            Live cross-app contract coverage
specs/001-add-data-rooms/     Planning artifacts
```

Use a dedicated app because the room lifecycle, credentials, data and rendering differ from the ordinary share model. Keep the Files action on eligible folders in the authenticated Files application. Review public shares, Smart Picker and embedded references for action exposure and preserve their existing file behavior.

## Design sequence

1. **Room foundation (FR-001–005, FR-028, FR-030).** Establish source identity, overlap protection, application settings and role-specific routes. Evaluate scheduled state on access using an injectable clock. Reconcile transitions and emit close events once using a background job and transactional state updates. Resolve current file permissions for each internal principal. Retire room data and credentials on deletion while preserving source storage and administrator audit.
2. **Visitor access and bidder teams (FR-006–016).** Implement nearest-folder grants and an identical read-only projection for admin preview. Gate sign-in, NDA acceptance, team management and document access against current room state and group membership. Serialize invitations and role changes to enforce pending capacity, normalized email uniqueness and lead continuity.
3. **Documents and index (FR-017–022).** Authorize source reads and render pages or downloads in the appropriate format. Use request-specific watermark composition and protect conversion intermediates. Compute hierarchical numbers from room-wide sibling order before filtering for any audience. Invalidate index metadata on file changes and reconcile against the source on access.
4. **Activity and governance (FR-023–029).** Store immutable event attribution and separately aggregate active dwell time. Implement CSV filters, Activity integration, audit and aggregate metrics. Queue signed webhooks for an instance-approved destination and expose delivery diagnostics through the admin interface.

## Acceptance evidence

Use the [data model](data-model.md) and [interface contracts](contracts/rooms.md) for behavior tests. The [quickstart](quickstart.md) covers lifecycle, role and grant isolation, normal Files and public-share regression, first-page measurement, index fidelity, webhook retry and delegated settings. Track the specification's usability thresholds during beta. Before implementation, discuss source authority, rendering infrastructure and egress policy with maintainers in a feature ticket. These areas are natural review boundaries for focused contributions.
