<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Data Rooms

**Feature** `001-data-rooms` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [Data Rooms specification](spec.md)

## Summary

Build a disabled-by-default bundled app that discloses selected parts of an existing folder to invited bidders. The app owns visitor identity, room grants, numbered indexes and attributable document delivery. Source bytes stay in Files. An internal user acts with their own Files authority. External disclosure runs through one room policy service for both metadata and bytes.

## Technical Context

| Area | Design baseline |
| --- | --- |
| Runtime | Nextcloud 36.0.0 dev, PHP ^8.3, AppFramework controllers and dependency injection, Vue 3 and TypeScript built through the root Vite configuration |
| Persistence | App migrations and IDBConnection query builder on supported Nextcloud databases. Private app data holds regenerable document derivatives. Store settings in app configuration. |
| Integrations | Files and Share APIs, Mail, brute-force protection, background jobs, delegated settings, Activity and admin_audit. See [research decisions](research.md) for renderer and delivery boundaries. |
| Test layers | PHPUnit for behavior and transactions, Vue component tests for role-dependent actions, Playwright and live server exercises for journeys and latency |
| Operating envelope | Default 50 groups per room and 25 participants per group. Two minutes to create from each eligible folder kind. First marked page p95 below two seconds for 40 visitors and a 300-page document, including first open. |
| Release | Four-partner beta on 4 February 2027, feature freeze on 18 February. Validate the conversion pipeline and source-policy adapters on partner configurations before enabling rooms there. |

## Constitution Check

The constitution in `.specify/memory/constitution.md` contains template placeholders only. It establishes no ratified project-specific gates. The repository contribution and testing requirements apply.

| Gate | Before research | After design |
| --- | --- | --- |
| Scope and integration | One opt-in bundled app with narrow registration changes | Pass. Existing links keep their semantics. External sessions confer authority only through the app. |
| Permissions before use | Require current authority on every disclosure | Pass at design level. Apply the common guard before listing, exporting, rendering, streaming and serving cached data. |
| Tests and review | Each logic change needs behavioral tests and live validation before submission | Pass at design level. The [validation guide](quickstart.md) covers isolation, revocation, rendering, mail, events and partner timings. Implementation supplies executable tests and human validation. |
| Contribution hygiene | SPDX on new files, translated strings, autoloader check for PHP additions | Apply per implementation slice. Discuss the cross-subsystem design in a maintainer ticket before implementation. Split review by the delivery boundaries below. |

## Project Structure

### Documentation

`specs/001-data-rooms/` contains [spec.md](spec.md), this plan, [research.md](research.md), [data-model.md](data-model.md), [the interface contracts](contracts/interfaces.md) and [quickstart.md](quickstart.md).

### Source code

Planned layout relative to the repository root:

```text
apps/data_rooms/
  appinfo/                  app metadata, routes and registrations
  lib/AppInfo/              bootstrap and event subscriptions
  lib/Controller/           settings, deal team, visitor and document endpoints
  lib/Service/              policy, lifecycle, OTP, numbering, rendering and delivery
  lib/Db/                   entities and scoped queries
  lib/Migration/            portable schema and indexes
  lib/BackgroundJob/        schedule reconciliation, derivatives and webhook retries
  lib/Settings/             delegated administration
  lib/Activity/             deal-team event presentation
  src/                      Files action, admin, deal-team and visitor views
  templates/                authenticated and public shells
  tests/                    service, controller and persistence coverage
core/shipped.json           shippedApps registration
vite.config.ts              bundle registration following Files app conventions
tests/playwright/e2e/       browser journeys
```

## Delivery boundaries

1. **Room foundation (FR-001–005, FR-016).** Ship disabled, expose delegated instance settings, build source-root resolution and lifecycle transactions, then add Files creation, internal roles, ownership and group administration. Keep source permissions live when content moves or sharing policy changes.
2. **Bidder disclosure (FR-006–010).** Implement one visibility projection for list, search, links, embeddings, group preview and subsequent exports. Ship mail verification, room-scoped cookies, versioned consent and atomic team management with that projection.
3. **Documents and citations (FR-011–013).** Validate a page-addressable renderer early against the performance fixture. Connect private derivatives, per-reader attribution, typed downloads and index writers to the same policy and revision checks.
4. **Activity and operations (FR-014–015, FR-017–018).** Capture durable events at the corresponding operations, then wire deal-team reports, Activity, audit, aggregate measurements and destination-controlled delivery. Run the complete partner exercise before release.

## Complexity Tracking

No constitution exceptions. The persistent delivery queue and private page derivatives support explicit retry and latency requirements.
