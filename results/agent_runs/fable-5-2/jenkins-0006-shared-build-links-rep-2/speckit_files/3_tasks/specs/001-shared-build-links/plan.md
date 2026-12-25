# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a signed-in Jenkins user hand out an expiring link to exactly one build. Whoever holds the link sees a read-only page with the build's Summary and only the sections the sharer chose (Console, Tests, Artifacts, Related builds, Run again), with no account. Sharers, job owners and administrators can see and end links, and ending takes effect on the next request.

Technical approach: a new core package `jenkins.share`. An `UnprotectedRootAction` at `/share/<identifier>/` resolves a 256-bit random identifier by its keyed MAC, runs one validity check on every request, and serves a facade that exposes only per-link view models — never `Run`, `Job` or other model objects — so nothing outside the link is routable. Links are stored one file each under `$JENKINS_HOME/shared-build-links/`, without the identifier. Download limits use per-file tickets with byte-range accounting; related builds are served only after a bounded connectivity walk over upstream causes and a new downstream index; chat delivery goes only to an administrator-managed host list with every redirect re-checked. Creation is one service used by the dialog, REST and a new CLI command. Design details and the reasons are in [research.md](./research.md).

## Technical Context

**Language/Version**: Java, built and run on JDK 21 or 25 (repository requirement); JavaScript (ES modules) and SCSS for the UI

**Primary Dependencies**: Jenkins core as it stands — Stapler (routing, Jelly views), XStream via `XmlFile`, Spring Security `Authentication` through `ACL`, args4j (CLI), `java.net.http` through `ProxyConfiguration`, localizer (`Messages.properties`); webpack/yarn for the bundle. **No new third-party dependency.**

**Storage**: XML files under `$JENKINS_HOME` (`shared-build-links/links/<reference>.xml`, `shared-build-links/downstream-index.xml`, a `GlobalConfiguration` file, a job property in `config.xml`, a per-item-group switch file, a `UserProperty`). In-memory indexes rebuilt at start-up. See [data-model.md](./data-model.md).

**Testing**: JUnit 5. Unit tests in `core/src/test/java/jenkins/share`; functional tests in `test/src/test/java/jenkins/share` with `@WithJenkins` / `JenkinsRule`, `MockAuthorizationStrategy`, HtmlUnit `WebClient`; Vitest for JavaScript in `src/test/js`. Lint: checkstyle, spotless, eslint, prettier, stylelint (all part of the Maven build).

**Target Platform**: Jenkins controller (WAR on Winstone/Jetty 12), any OS the controller supports; holder pages in current desktop and mobile browsers

**Project Type**: Feature inside an existing Java web application (server-rendered views plus a small script bundle)

**Performance Goals**: SC-007 — one finished build shared through 40 links polled every 30 seconds causes no measurable build slowdown; holder pages under 1 second. Validity check is in-memory only. SC-006 — a 3 GB interrupted-and-resumed download uses exactly one download.

**Constraints**: Validity, section scope and download limits are never stale (checked per request, no caching). Finished-build content may be up to 10 minutes old. Outbound chat requests: `https` only, permitted hosts only, 30-second deadline, controller proxy. The link identifier is never stored, logged or passed to listeners. No holder request may load builds in bulk.

**Scale/Scope**: Thousands of live links per controller; lists capped (100 related builds per direction, 500 rows per administration page). 69 functional requirements across 8 user stories; roughly 45 new Java classes, 15 Jelly views, 2 script entry points, 4 new extension points, edits to 4 existing files.

**Unknowns**: none remaining — resolved in [research.md](./research.md). Four decisions are flagged there for reviewer confirmation (R2, R4, R8, R10).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it imposes **no gates** and there is nothing to violate. This is recorded rather than worked around; ratifying a constitution is a separate Spec Kit step (`/speckit-constitution`).

In its absence the plan is held to the rules the repository itself states (`CONTRIBUTING.md`, `docs/MAINTAINERS.adoc`, and conventions visible in the code). These are treated as the gates:

| # | Gate (source) | Before research | After design |
|---|---------------|-----------------|--------------|
| 1 | Use the existing stack and layout; no new frameworks or dependencies (`CONTRIBUTING.md`, user instruction) | PASS | PASS — no new dependency; Caffeine deliberately not used because core excludes it |
| 2 | New code ships with tests: unit in `core`, functional in `test` (`CONTRIBUTING.md` "Testing changes") | PASS | PASS — every security property in the spec maps to a named test in [quickstart.md](./quickstart.md) |
| 3 | Lint clean: checkstyle, spotless, eslint, prettier, stylelint (`CONTRIBUTING.md` "Linting") | PASS | PASS — nothing in the design needs an exemption |
| 4 | New public API is deliberate and documented; internals are access-restricted (`@Restricted`, `@since TODO` conventions in core) | PASS | PASS — four extension points, `Beta`; the rest `NoExternalUse` ([contracts/extension-points.md](./contracts/extension-points.md)) |
| 5 | User-visible text is localisable through `Messages.properties` and view `.properties` (core convention; FR-021) | PASS | PASS |
| 6 | Backward compatibility: no behaviour change for existing controllers until an administrator opts in (LTS backporting practice) | PASS | PASS — feature off after upgrade; `Run.SHARE` not enabled by default; the only always-on addition is the downstream index listener, which writes one small file |
| 7 | Unauthenticated surface is minimal and reviewed (security practice evident in `jenkins.security`) | PASS | PASS with attention — one new `UnprotectedRootAction`, one narrow `CrumbExclusion`, one added prefix in `ResourceDomainFilter`. Each is justified in research R5 and R12 and has dedicated tests |

No violations; **Complexity Tracking is empty**.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R16
├── data-model.md        # Phase 1: entities, storage, states
├── quickstart.md        # Phase 1: build, run and validation scenarios
├── contracts/
│   ├── holder-http.md       # What a link holder can request
│   ├── management-http.md   # Sharer / job owner / administrator HTTP interface
│   ├── cli.md               # create-share-link
│   └── extension-points.md  # New Java extension points
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
core/src/main/java/
├── hudson/model/Run.java                         # EDIT: add Run.SHARE permission
├── hudson/cli/CreateShareLinkCommand.java        # NEW: CLI command
├── jenkins/security/ResourceDomainFilter.java    # EDIT: allow /share/ on the resource domain
└── jenkins/share/                                # NEW package
    ├── SharedLink.java, Section.java, Revocation.java
    ├── SharedLinkStore.java                      # persistence + in-memory indexes
    ├── LinkToken.java                            # identifier generation, MAC, reference
    ├── LinkValidity.java                         # the one validity check (FR-027)
    ├── SharedBuildLinks.java                     # service: create / extend / duplicate / revoke
    ├── SharingPermissions.java                   # share check, section grant rules
    ├── SharedBuildLinksConfiguration.java        # GlobalConfiguration (settings)
    ├── SharedBuildLinksManagementLink.java       # Manage Jenkins page, bulk revoke
    ├── SharingRestriction.java                   # extension point
    ├── DisableSharingJobProperty.java            # job switch
    ├── ItemGroupSharingSwitch.java               # folder switch (file in item dir)
    ├── ShareRunAction.java, ShareRunActionFactory.java        # build: Share + link list + REST
    ├── SharedLinksItemAction.java, SharedLinksItemActionFactory.java, SharedLinksTab.java
    ├── SharedBuildLinkLifecycle.java             # RunListener + ItemListener
    ├── SharedBuildLinkMaintenance.java           # PeriodicWork
    ├── SharedBuildLinkListener.java, SharedBuildLinkEvent.java, DeliveryOutcome.java
    ├── SharedBuildLinksTelemetry.java
    ├── holder/                                   # everything an anonymous holder can reach
    │   ├── SharedBuildLinkRootAction.java        # UnprotectedRootAction "share"
    │   ├── HolderView.java                       # facade for the shared build
    │   ├── RelatedHolderView.java                # facade for a related build
    │   ├── HolderResponses.java                  # 404 / 410 / headers
    │   ├── HolderJson.java                       # api/json writer
    │   ├── SectionCache.java                     # per-build, per-section fragments
    │   ├── SummaryModel.java, CauseLine.java
    │   ├── ConsoleEndpoint.java
    │   ├── TestsEndpoint.java, SharedTestResultsProvider.java, SharedTestSummary.java, SharedTestCase.java
    │   ├── ArtifactsEndpoint.java, RangeRequest.java
    │   ├── DownloadTicket.java, DownloadAccounting.java
    │   ├── RerunEndpoint.java, RerunParameters.java, RerunRecord.java, SharedLinkCause.java
    │   └── HolderRerunCrumbExclusion.java
    ├── related/
    │   ├── DownstreamIndex.java
    │   ├── RelatedBuilds.java                    # bounded walk, membership, lists
    │   └── ConfirmedJobs.java                    # confirmation as the sharer
    └── delivery/
        ├── DeliveryRecord.java, DeliveryService.java   # immediate, when-finished, retries
        ├── WebhookSender.java, PermittedDestination.java, ChatMessageFormat.java
        ├── SharedLinkMailer.java                 # extension point
        ├── RecentWebhooksProperty.java
        └── SendTestRateLimiter.java

core/src/main/resources/
├── hudson/model/Messages.properties              # EDIT: Run.SharePermission.Description
├── hudson/cli/Messages.properties                # EDIT: CreateShareLinkCommand.ShortDescription
└── jenkins/share/
    ├── Messages.properties
    ├── ShareRunAction/{index,dialog,_links}.jelly (+ .properties)
    ├── SharedLinksItemAction/index.jelly
    ├── SharedBuildLinksManagementLink/index.jelly
    ├── SharedBuildLinksConfiguration/config.jelly, help-*.html
    ├── DisableSharingJobProperty/config.jelly, help.html
    └── holder/
        ├── page.jelly                            # minimal holder page template (no l:layout)
        ├── HolderView/{index,tests,testCase,artifacts,rerun}.jelly (+ .properties)
        ├── RelatedHolderView/index.jelly
        └── HolderResponses/{gone,notFound}.jelly

src/main/js/
├── pages/project/share-dialog.js                 # NEW: dialog behaviour, copy, send test
└── pages/shared-build/index.js                   # NEW: holder page: console polling, re-run status
src/main/scss/pages/_shared-build.scss            # NEW (imported by the existing stylesheet)
webpack.config.js                                 # EDIT: two entries

core/src/test/java/jenkins/share/                 # unit tests (pure logic)
test/src/test/java/jenkins/share/                 # functional tests (@WithJenkins)
└── support/                                      # test-scope SharedTestResultsProvider (junit plugin),
                                                  # SharedLinkMailer (mailer plugin), fake webhook server
test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java
src/test/js/share-dialog.test.js, shared-build-console.test.js
```

**Structure Decision**: No new module. The feature is a new package `jenkins.share` in the existing `core` module with views beside it under `core/src/main/resources/jenkins/share`, scripts under the existing `src/main/js/pages`, unit tests in `core/src/test`, functional tests in the existing `test` module. The `holder` sub-package is the complete set of code an unauthenticated request can execute, which keeps that surface small enough to review as a unit. File names above are the intended ones; `/speckit-tasks` may split or merge classes but not move them out of this layout.

## Design overview

### Request flow for a holder

```text
GET /share/<identifier>/<rest>
 └─ SharedBuildLinkRootAction.getDynamic
     ├─ LinkToken.mac(identifier) → SharedLinkStore lookup        → miss: 404
     ├─ LinkValidity.check(link, now)                             → fail: 410
     ├─ (resource domain configured and request on main domain)   → redirect
     └─ HolderView(link)                    ← no Run/Job is ever exposed to Stapler
         ├─ require(section)                                      → absent: 404 (same as unknown path)
         ├─ SectionCache (finished builds; build+section keyed)   ← only this link's sections
         ├─ + link-specific data (label, downloads, re-run state) ← never cached
         └─ render page.jelly / HolderJson / stream file
```

### The properties the design must hold, and what holds them

| Property | Mechanism | Research |
|----------|-----------|----------|
| G1: nothing else reachable | Facade of view models only; per-method `require(section)`; own JSON writer; related membership walk | R5, R10, R11 |
| G2: every link expires | `expiresAt` mandatory; cap checked at create/extend and again against the current maximum on every request | R6 |
| G3: ending is immediate | Uncached validity check at the single entry point | R6 |
| G4: outlives the sharer | Access is decided by the link record; sharer's account is only consulted to *add* confirmed jobs | R5, R10 |
| No cross-link leakage | Cache holds per-build, per-section fragments without link data | R7 |
| Identifier secrecy | MAC only at rest; separate reference; temporary `Secret` for pending delivery | R4 |
| Sharer cannot grant more than they have | `SharingPermissions` at create/extend/duplicate, server-side, one code path for UI, REST, CLI | R8 |
| Download limit under any request pattern | Tickets with range accounting and bounded repeat allowance, serialised admission | R9 |
| No request leaves for a non-permitted host | Manual redirect handling with per-hop host check | R13 |
| Opening a link never starts a build | POST-only submit | R12 |

### Delivery order

Follows the spec's priorities; each step leaves the controller shippable with the feature off.

1. **Foundation** — permission, settings, store, token, validity, lifecycle listeners, sharing switches.
2. **US1 + US2 (P1)** — create from the dialog; holder Summary and Console; `api/json`; expiry, revoke, switches; build link list.
3. **US3 (P2)** — Artifacts and download tickets.
4. **US4 (P2)** — job tab, administration page, bulk revoke, Extend, Share again.
5. **US5 (P3)** — downstream index (the listener itself lands in step 1 so the index fills early), related pages.
6. **US6 (P3)** — Run again.
7. **US7 (P3)** — chat and email delivery, Send test, when-finished and retries.
8. **US8 (P3)** — REST polish and the CLI command; telemetry; Tests provider SPI with its test-scope implementation.

## Risks and follow-ups

| Risk / follow-up | Handling |
|------------------|----------|
| Tests and Email are invisible to users until `junit` and `mailer` implement the new extension points | Flagged for confirmation (research R2). Reference implementations live in this repository's test sources. |
| Downstream builds from before the upgrade are not listed | Flagged (R10). Listener is always on so the gap closes from the upgrade onwards. |
| Holder pages on the resource domain load style and script cross-origin | Verified by a functional test with a configured resource domain (R5); fallback is inlining the small holder stylesheet and script in the page. |
| New unauthenticated surface in core | Kept in one sub-package; needs review by the Jenkins security team before merge, as is usual for such changes. |
| The spec's departures from the PRD are unconfirmed | The plan implements the spec; none of the departures is hard to reverse except identifier storage (R4). |
| `README`/handbook documentation | User documentation belongs to `jenkins.io` (`needs-docs` process in `CONTRIBUTING.md`); in-product help files are part of this change. |
| Acceptance tests for the dialog | ATH repository follow-up, per `CONTRIBUTING.md`. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
