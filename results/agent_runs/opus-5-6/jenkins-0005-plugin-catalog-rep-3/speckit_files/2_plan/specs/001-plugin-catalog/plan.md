# Implementation Plan: Plugin Catalog & Self-Service Plugin Requests

**Branch**: `001-plugin-catalog` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-plugin-catalog/spec.md`

## Summary

Add a delegated path for plugin management beside the existing Plugin Manager: an administrator-curated catalog, a
Plugins/Install permission, private update sites, requests approved by two people, and maintenance windows with rollback.

It is built in Jenkins core as a new package, `jenkins.plugincatalog`, with pages at `/plugin-catalog`. The central decision
is that the catalog does **not** reuse the update center's site list, dependency lookup or downloader. Those pick the first
site that lists a plugin, share trust between sites, accept SHA-1 and put raw addresses in logs. Instead, the catalog
resolves each plugin from an explicitly approved source, using its own planner and downloader. It joins the existing code
only for signature verification, the single installer thread that replaces plugin files, and the safe restart.
[research.md](./research.md) gives the reasons.

## Technical Context

**Language/Version**: Java 21 (core already uses its APIs); JavaScript and SCSS for the frontend

**Primary Dependencies**: Existing core dependencies only: Stapler, Jelly, XStream, json-lib, Spring Security, `crypto-util`,
`version-number`. No new dependency

**Storage**: XML files through `XmlFile`/XStream under `$JENKINS_HOME`; tokens and source links as `Secret`

**Testing**: JUnit 5, Mockito and Hamcrest in `core`; Jenkins Test Harness (with `matrix-auth`) in `test`; Vitest for JavaScript

**Target Platform**: Jenkins controller on every supported operating system, with or without restart support

**Project Type**: Web application: server-rendered feature inside the Maven modules `core`, `war` and `test`

**Performance Goals**: Preview result within 20 s; window with 40 actions under 15 min excluding waiting for builds; pages
usable with 2,000 entries (assumed) and 400 days of queue records

**Constraints**: Off by default with no effect while off; existing Plugin Manager and update center behaviour unchanged;
all authorization on the server; honours proxy settings; pages work under the content security policy; WCAG 2.1 AA

**Scale/Scope**: About 5 pages and 1 settings section, 64 functional requirements, tens of private sites, hundreds of requests

No item needs clarification. Interpretations of the spec are listed in
[research.md, R20](./research.md#r20-interpretations-of-the-spec-for-product-to-confirm).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so there are no ratified principles to check. These gates come
from `CONTRIBUTING.md`, the pull request template and existing code instead.

| Gate | Before research | After design |
|---|---|---|
| Existing APIs and behaviour stay compatible | Pass | Pass: one method extracted in `JSONSignatureValidator`, same behaviour |
| New types are `@Restricted` unless meant as API; new API has `@since TODO` | Pass | Pass: only `PluginCatalog.INSTALL` and its group are API |
| Changes need POST and a permission check | Pass | Pass: [contract](./contracts/http-endpoints.md) covers each action |
| No new library in core without need | Pass | Pass: a small guarded HTTP client is written instead (see Complexity Tracking) |
| Texts localisable; no inline scripts | Pass | Pass |
| Automated tests accompany the change; Spotless, SpotBugs, ESLint pass | Pass | Pass: see Test Strategy |

## Project Structure

### Documentation (this feature)

```text
specs/001-plugin-catalog/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions and reasons
├── data-model.md        # Records, rules, states
├── quickstart.md        # Validation guide
├── contracts/
│   ├── http-endpoints.md
│   ├── queue-api.md
│   ├── configuration-as-code.md
│   └── audit-log.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── jenkins/util/JSONSignatureValidator.java   # changed: digest-mismatch logging becomes overridable
└── jenkins/plugincatalog/
    ├── PluginCatalog.java                 # permission, lock, all state-changing operations
    ├── PluginCatalogConfiguration.java    # settings, entries, sites; Security page; configuration as code
    ├── model/       CatalogEntry, CatalogDependency, SourceRef, VersionPolicy, PrivateSite,
    │                CatalogRequest, Approval, QueueRecord, MaintenanceWindow
    ├── store/       RecordStore, RequestStore, QueueStore, WindowStore, RetentionWork
    ├── net/         AddressPolicy, GuardedHttpClient, Redactor, CatalogDownloader
    ├── site/        SiteSnapshot, PluginOffer, SiteRefresher, RegisteredCertificateValidator, SiteOrder
    ├── resolve/     PolicyResolver, InstallPlanner, InstalledPlugins, WarningChecker
    ├── request/     RequestContent, TwoPersonRule, LinkPreviewer, ArtifactReviewer, RateLimiter, ApprovalExport
    ├── window/      WindowScheduler, WindowRunner, CatalogInstallJob, StartupReconciler
    ├── audit/       CatalogAudit
    └── ui/          PluginCatalogAction and page objects

core/src/main/resources/jenkins/plugincatalog/
├── Messages.properties
├── PluginCatalogConfiguration/            # config.jelly, help files
└── ui/                                    # Jelly views and .properties per page

src/main/js/pages/plugin-catalog/index.js  # queue status refresh; entry added in webpack.config.js
src/main/scss/pages/_plugin-catalog.scss   # imported in pages/_index.scss

core/src/test/java/jenkins/plugincatalog/      # unit tests
test/src/test/java/jenkins/plugincatalog/      # functional tests
test/src/test/resources/jenkins/plugincatalog/ # test certificates and keys, migration homes
```

**Structure Decision**: One new package in `core`, divided by responsibility, with resources beside it by the Stapler
convention and functional tests in the `test` module as elsewhere. Planning, policy, approval and address rules are plain
classes without `Jenkins.get()`, so they can be tested exhaustively without starting Jenkins.

## Design

### Request to installed plugin

1. `PluginCatalogAction` checks the permission and passes the input to `PluginCatalog`.
2. Any fetch runs without the lock. The request is then stored with its plan and `contentDigest`.
3. Each approval re-plans, compares the digest the reviewer saw with the current one, and applies `TwoPersonRule`.
4. The second counting approval creates or moves the entry and queues the action, in one locked operation.
5. `WindowRunner` refreshes sites, plans, downloads and verifies complete groups, then submits `CatalogInstallJob`, which
   repeats the authorization checks and swaps files.
6. If anything changed, it asks for a safe restart. `StartupReconciler` then sets the final status.

### How one Steward is prevented from choosing plugin code (SC-012)

| Attempt | Prevented by |
|---|---|
| Register a site that also lists `git` or a library | Sources are explicit (FR-008); order affects only search |
| Get a harmless plugin approved, then change plugin, version or link | `contentDigest` on each approval |
| Change the site's address or certificate after approval, or between two approvals | Confirmation by others; `trustRevision` in the digest |
| Delete a site and register another under the same name | Random, never reused ids |
| Deliver a different plugin under an approved name | `Short-Name` and version checked in the downloaded file |
| Change a vendor file after review | SHA-256 and size compared at install |
| Hide a warning by publishing one with the same id | Private sites' warnings ignored; no de-duplication by id |
| Approve own request, or approve twice under another capitalisation of the id | `TwoPersonRule` with the realm's id strategy |
| Use the token, preview or test function to reach other systems | Address policy per connection and hop; token bound to origin |
| Call an action directly | Checks in `PluginCatalog`, repeated before the swap |

### Failure behaviour

Every check fails closed: missing warnings, an unreachable or unconfirmed source, a weak checksum or an unknown reviewer
means nothing is installed, and the reason is shown in the queue. A failed action never causes another source to be tried.

### Compatibility and rollout

- Off by default. While off, nothing is scheduled, fetched or written, and the sidebar link is hidden.
- `UpdateCenter`, `UpdateSite` and `PluginManager` keep their checks and behaviour. No existing file format changes.
- Returning to an older Jenkins leaves the new files unused. Plugins/Install grants are then unknown to the older core;
  test how `matrix-auth` treats them and put the result in the release notes.
- A converted site must be added again by hand after going back.

## Test Strategy

| Level | Covers |
|---|---|
| Unit (`core`) | `PolicyResolver` and `InstallPlanner` tables; base-version warnings; `TwoPersonRule`; digest sensitivity to each field; `AddressPolicy` ranges including wrapped IPv6; `GuardedHttpClient` against rebinding, redirects, slow, oversized and malformed responses; signature trust; redaction; CSV and audit escaping |
| Functional (`test`) | Every action × every actor (administrator, Steward, requester, other reader, auditor, anonymous), GET and missing crumb; every acceptance scenario; concurrent approve and edit; configuration round trip; proxy use |
| Restart (`test`) | Install, upgrade, rollback and interrupted window across real restarts |
| Token search (`test`) | A canary token is absent from pages, API, CSV, audit, logs, records and thread names after success and failure of each flow (SC-011) |
| Regression (`test`) | Plugin Manager offers, core update, tool metadata and warnings are the same with and without private sites |
| Accessibility | Keyboard-only and screen-reader pass of each page, automated contrast and label checks |

Test plugins and signed metadata are generated by tests, using a certificate and key checked in for tests only.

## Delivery Order

Each step can be merged separately, with the catalog off by default. The user stories depend on shared parts, so those come first.

1. **Foundation**: permission, settings, stores, audit, redaction, address policy, HTTP client, snapshots, policy, planner,
   warnings.
2. **US1**: seeding, entries, queue, windows, install job, restart, catalog and queue pages. Checksums, warnings and
   execution-time checks are part of this step, not later hardening.
3. **US2**: requests for plugins from registered sites, approvals, export.
4. **US3**: private sites, tokens, confirmation, order, conversion.
5. **US4**: policy upgrades and their display.
6. **US5**: rollback and held-back versions.
7. **US6**: source links.
8. **US7**: auditor views, retention, configuration as code, accessibility and token search over the whole feature.

**Schedule conflict**: the spec dates the catalog, permission and private sites milestone 18 Dec 2026, which has passed with
no feature code in this repository. The PRD also puts private sites before requests, while the spec ranks them P2 after
requests. This plan follows the spec's priorities. Product needs to set new dates before the 9 Mar 2027 code freeze.

## Risks

| Risk | Response |
|---|---|
| Hand-written HTTP reader has defects | Small scope, adversarial tests, separate security review before merging |
| Two holders of Plugins/Install can together add any plugin | Inherent in the feature; stated in the permission description |
| A proxy that resolves names can reach internal addresses | Documented for administrators; the controller refuses what it can identify |
| Sites offer only one version, so *Latest patch* can miss a patch once a new minor is published (SC-006) | Shown on the entry; `SiteSnapshot` allows several versions later |
| Realms without user lookup report outdated groups | Documented; permission removal itself is still effective |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Own HTTP client instead of the JDK's | FR-036 requires checking the address actually connected to | JDK clients resolve names themselves, which allows DNS rebinding; a library would be exposed to all plugins |
| Own planner and downloader beside `UpdateCenter`'s | FR-008, FR-011, FR-021 and FR-045 contradict the existing behaviour | Changing the existing code would change administrators' Plugin Manager, which is out of scope |
