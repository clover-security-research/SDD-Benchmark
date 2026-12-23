# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Add access requests to the bundled `files_sharing` app. Extend the Files item-link and sharing-sidebar flows, add authenticated request and decision APIs plus public request/status pages, and persist request lifecycle and folder rules in app-owned tables. Use Nextcloud's existing share manager to create or raise ordinary shares so normal share validation and policy remain authoritative. Add notification, email, Activity, audit, admin configuration, expiry, and aggregate metrics integrations.

## Technical Context

**Language/Version**: PHP 8.3+ (server app) and TypeScript/Vue 3 (frontend), matching the Nextcloud 36 checkout.

**Primary Dependencies**: Nextcloud AppFramework controllers and bootstrap, `OCP\Share\IManager` / `IShare`, `OCP\Files` node APIs, `OCP\Notification`, `OCP\Activity`, `OCP\Mail\IMailer`, `OCP\Log\Audit\CriticalActionPerformedEvent`, `OCP\OpenMetrics`, Doctrine DBAL through `OCP\IDBConnection`, and existing Nextcloud UI components.

**Storage**: App-owned relational tables in the configured Nextcloud database for requests, notified deciders, capability tokens, folder rules, and hourly public-submission buckets. App configuration stores global feature/category flags and expiry days. Ordinary grants remain in the existing share system.

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests`; frontend unit tests via root `npm test -- --run` with test paths filtered to `apps/files_sharing/src`. Validate runtime behavior on a live Nextcloud 36 instance and run the repository's PHP autoloader check if any new PHP files are added.

**Target Platform**: Self-hosted Nextcloud Server 36, supported SQL backends, desktop/mobile browsers, and supported outgoing federation destinations.

**Project Type**: Existing PHP web application with Vue/TypeScript frontend, implemented inside the bundled `apps/files_sharing` app with a small integration in `apps/files` and the login redirect flow.

**Performance Goals**: Request card and decision views should make only bounded node, owner, share, and preview lookups. Public submission must remain within the existing request latency budget; expiry processes requests in bounded batches and is idempotent. No measurable overhead on ordinary file opens when access requests are disabled or not applicable.

**Constraints**: Re-check item eligibility and decider Share permission on every mutation; request creation itself never grants access; commit one winning decision atomically; no share-table writes outside `IManager`; ordinary sharing policy remains authoritative; public capabilities must be unguessable and purpose-bound; public request throttling is exactly 20 submissions per source IP per UTC-hour bucket; unsupported group-folder and external-storage nodes are excluded; private-network federation verification must be narrowly scoped and preserve global remote-connection protections.

**Scale/Scope**: One request lifecycle per requester identity and item at a time; multiple historical requests per item are retained through terminal states; any number of notified deciders and folder rules; app-level controls and aggregate metrics cover the instance. Feature surface includes file and folder links, existing-share upgrade, public external and federated requests, Files details, admin settings, Activity, audit, and expiry.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only placeholder principle names and descriptions. It defines no enforceable project-specific gates. Repository contribution guidance still applies: add behavior tests for logic changes, validate runtime behavior on a live instance, use existing share/access-control helpers, and run `build/autoloaderchecker.sh` when new PHP files are added.

**Pre-design gate**: Pass. The design keeps the feature in the existing sharing app, reuses platform share APIs, and adds no new runtime dependency. The multi-surface scope is inherent in the specification; implementation should be discussed with maintainers before code work because it spans files, sharing, login, federation, notification, and admin subsystems.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── access-requests.openapi.yaml
└── tasks.md             # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/
│   ├── routes.php                 # authenticated APIs and public HTML routes
│   └── info.xml                   # register expiry job and existing app integrations
├── lib/
│   ├── AccessRequest/             # entities, state machine, mapper/repository, service
│   ├── Activity/                  # provider, settings and event publisher
│   ├── BackgroundJob/             # bounded pending-request expiry job
│   ├── Controller/                # authenticated APIs and guest-facing page/actions
│   ├── Migration/                 # feature-owned schema
│   ├── Notification/              # notifier, notification creation and dismissal
│   ├── Settings/                  # admin settings view/controller
│   └── OpenMetrics/               # opt-in aggregate request metrics
├── src/
│   ├── components/AccessRequests/ # request card, status, decision and rule UI
│   ├── services/                  # API client and typed models
│   ├── views/                     # sharing-sidebar and admin-settings integration
│   └── public/                    # guest request/status page entry points
└── tests/
    ├── AccessRequest/             # service, mapper, policy and controller tests
    ├── Activity/
    ├── Notification/
    └── Migration/

apps/files/
├── lib/Controller/ViewController.php  # inaccessible item-link integration seam
└── src/sidebar/                       # existing detail surfaces if additional wiring is needed

core/
└── login redirect integration         # preserve file target and expose public request URL
```

**Structure Decision**: Keep storage, routes, sharing UI, and lifecycle services in `apps/files_sharing`, which already owns the ordinary share APIs, public share controllers, and sharing sidebar. Add only the narrow item-link and login-redirect integration needed to reach the feature from the existing `/f/{fileid}` flow. Do not create a standalone service or a parallel share store.

## Phase 0: Research

See [research.md](research.md) for decisions, repository evidence, and alternatives. Resolved choices include the app boundary, share creation path, public capability model, permission revalidation, request replacement, exact rate limiting, and scoped federation verification.

## Phase 1: Design & Contracts

See [data-model.md](data-model.md) for entities, validation, relationships, transitions, uniqueness, and privacy boundaries. The public and authenticated route contract is in [contracts/access-requests.openapi.yaml](contracts/access-requests.openapi.yaml). [quickstart.md](quickstart.md) defines validation scenarios for local requests, public requesters, decisions, expiry, automatic rules, audit, and policy rejection.

The design separates authenticated OCS/API operations from guest-facing HTML and token-authorized POST actions. Public pages use opaque capabilities stored as hashes. The first decision and ordinary-share creation are one serialized operation; a failed share-policy check leaves the request pending and reports failure. Expiry is a timed, batched transition, not a side effect of page reads.

## Constitution Check (post-design)

**Gate**: Pass with explicit security review required before implementation of public item metadata and private-network federated identity verification. The design limits public item details to the fields required by the specification, requires an item-link capability for guest routes, re-checks Share permission at decision time, validates ordinary sharing policy through `IManager`, uses transactional state transitions, avoids putting secrets in Activity/audit records, and stores aggregate metrics without identity labels. No unresolved technical clarification remains in the plan. The placeholder constitution supplies no additional principles to evaluate.

## Complexity Tracking

The feature requires multiple tables and controllers because it retains independent request lifecycle, recipient capability, decider snapshot, rate-limit, and folder-rule state alongside ordinary shares. Reusing the share table would conflate a request with an access grant and could incorrectly grant access. A dedicated app or service would duplicate Nextcloud's existing share, notification, and public-page integrations. No other constitution violation is identified.
