# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a Jenkins user share one build with people who have no Jenkins account. The holder gets a link
`<root or resource root URL>/share/<256-bit id>/` that expires, can be revoked, and shows a
read-only page with the build's Summary plus only the chosen sections: Console, Tests, Artifacts
(with an optional download limit), Related builds and Run again. The sharer can also deliver the
link by email or chat webhook.

Technical approach:

- **Placement**: the feature is built in Jenkins core as package `jenkins.share`.
- **Holder endpoint**: a new `UnprotectedRootAction` (`share`) resolves the link and returns
  whitelisted view-model objects only, never `Run`/`Job` objects. Model data is read in short
  `ACL.SYSTEM2` blocks, and pages render as anonymous.
- **Link state**: all link state lives in one XStream store with an index by id hash. Download and
  re-run limits are reserved atomically under the store lock.
- **Permissions and policy**: the new `Run.SHARE` permission is implied by Job/Read through an
  admin-controlled setting. A per-item "don't allow sharing" set covers jobs and folders without a
  dependency on the folders plugin.
- **Re-checks**: related builds and re-runs are checked again against the sharer's current
  permissions on every request.
- **Webhooks**: delivery is limited to HTTPS chat hosts plus an admin allowlist, and each redirect
  is re-validated.

Details and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Java, at the level set by the repository's parent POM (`org.jenkins-ci:jenkins`
`2.1413.v65a_1fb_5a_dd02`, Jenkins `2.591` line). Jelly views (`escape-by-default='true'`).
JavaScript (ES modules bundled by webpack) and SCSS for the dialog and pages.

**Primary Dependencies**: Already in core, none added:

- Stapler `2128.v15795d9e27ca_` (`StaplerRequest2`/`StaplerResponse2`)
- XStream2 / `XmlFile`
- Spring Security (`ACL`, `ACLContext`)
- `hudson.util.Secret` / `HMACConfidentialKey`
- `ProxyConfiguration.newHttpClientBuilder()` (`java.net.http`)
- Guava cache
- args4j (CLI)
- `net.sf.json`
- Existing front-end components (`dialogs`, `row-selection-controller`, `copyButton`, app-bar
  overflow menu)

**Storage**:

- `$JENKINS_HOME/jenkins.share.SharedLinkStore.xml` for links, download records, re-run and delivery
  state, and the sharing-disabled item set.
- `GlobalConfiguration` XML for the settings.
- `UserProperty` for each sharer's recent webhook destinations.
- Secrets are stored as `hudson.util.Secret`.

**Testing**:

- JUnit 5 unit tests in `core/src/test/java/jenkins/share/`.
- `@WithJenkins`/`JenkinsRule` integration tests with HtmlUnit in `test/src/test/java/jenkins/share/`.
- Vitest for front-end modules.
- Spotless, SpotBugs, ESLint and Stylelint through the existing build.

**Target Platform**: Jenkins controller (servlet container / Winstone-Jetty), all supported OSes. Holder
pages run in any modern browser without a session.

**Project Type**: Web application inside an existing multi-module Maven monorepo (`core`, `war`, `test`,
`cli`, root `src/main/js`).

**Performance Goals**:

- Holder page for a finished build within 2 s (SC-002).
- 40 links × 1 poll / 30 s with no measurable build slowdown (SC-006).
- Console refresh every 5 s for running builds.
- Send test completes or times out within 30 s (SC-010).

**Constraints**:

- Zero content outside the link's build, permitted related builds and sections (SC-003).
- Revocation effective on the first next request, so link status is never cached (SC-004).
- No more than N download starts for a limit of N (SC-005).
- Cache memory below 64 MB, with a 48 MB cap (SC-006).
- No link ids or webhook URLs in logs or lists.
- No new third-party dependencies.
- Core must not depend on Mailer or cloudbees-folder.

**Scale/Scope**:

- Thousands of live links per controller, all held in memory.
- Related builds: upstream depth 10, downstream cap 50, related set ≤ 200.
- Re-runs: ≤ 10 per link per day, 1 active.
- 8 holder-page languages.
- 7 user stories, 53 functional requirements.

No `NEEDS CLARIFICATION` items remain. Every open point was decided in [research.md](./research.md)
(R1–R21), including the release-number mismatch between the spec (2.545/2.552) and this checkout
(2.591), which is resolved in R7.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it has no ratified
principles. In its place, the gates below come from this repository's own conventions
(`CONTRIBUTING.md`, the core security model, existing code patterns) and from the spec's own
security assumptions. These gates are binding for this plan.

| # | Gate | Pre-design | Post-design |
|---|------|-----------|-------------|
| G1 | **Use existing structure and stack**: code goes in existing modules (`core`, `test`, `war`, `src/main/js`). No new Maven module or third-party dependency. | ✅ R1 | ✅ Project Structure below adds only files to existing modules. |
| G2 | **Permission checks on every entry point**: every Stapler web method, CLI command and REST endpoint checks permissions. State changes are `@POST` with crumb, except the single documented link-token path. | ✅ | ✅ [sharer-rest.md](./contracts/sharer-rest.md), [holder-http.md](./contracts/holder-http.md) (rerun token, R15) |
| G3 | **Least privilege for unauthenticated endpoints**: whitelist routes, never expose model objects to Stapler, use no SYSTEM rendering. | ✅ R2 | ✅ DTO list in [data-model.md §9](./data-model.md) |
| G4 | **Secrets handling**: `Secret` at rest, no secrets in logs, lists or audit events, and HMAC from `ConfidentialStore`. | ✅ R4, R16 | ✅ [extension-points.md](./contracts/extension-points.md) logging table |
| G5 | **Compatibility**: no behaviour change while the feature is off. Upgraded controllers default to off. Existing APIs are unchanged apart from the additive `Run.SHARE` and the `ResourceDomainFilter` allow-list (restricted class). | ✅ R7 | ✅ |
| G6 | **Tests with the change**: unit tests plus `JenkinsRule` integration tests for each user story and for SC-003 isolation. Front-end tests for the new JS. | ✅ R21 | ✅ [quickstart.md](./quickstart.md) |
| G7 | **i18n and accessibility**: all UI strings come from `Messages`/`.properties`, holder pages are translated into 8 languages, and the dialog uses existing accessible components. | ✅ R20 | ✅ |
| G8 | **Formatting and static analysis**: Spotless, SpotBugs, ESLint and Stylelint stay clean. New public types are `@Restricted(NoExternalUse.class)` unless they are intended extension points (`SharedLinkListener`, `SharedLinkMailSender`, `ShareLinkCause`, `Run.SHARE`). | ✅ | ✅ |

**Result**: PASS before Phase 0 and again after Phase 1. No violations, so Complexity Tracking is
empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── holder-http.md
│   ├── sharer-rest.md
│   ├── cli.md
│   └── extension-points.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/hudson/model/Run.java                          # + public static final Permission SHARE
core/src/main/java/jenkins/security/ResourceDomainFilter.java     # + allow /share/ and holder static resources on resource domain
core/src/main/java/jenkins/share/
├── ShareSection.java                     # enum CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN
├── SharedLink.java                       # persisted entity (data-model §1)
├── DownloadRecord.java  RerunState.java  BuildRef.java
├── SharedLinkStore.java                  # XmlFile store, indexes, atomic reservations, sharing-disabled set
├── SharedLinkIds.java                    # SecureRandom id, SHA-256 hash, ref generation
├── SharedLinkService.java                # create / extend / shareAgain / revoke: single validation path
├── SharePermissions.java                 # canShare, section eligibility, sharer re-checks (impersonation)
├── SharePolicy.java                      # isSharingAllowed(item) with ancestor walk, link status
├── SharedBuildLinksConfiguration.java    # GlobalConfiguration (@Symbol sharedBuildLinks)
├── SharedBuildLinksSecurityConfiguration.java  # shareImpliedByRead (Security category)
├── ShareRootAction.java                  # UnprotectedRootAction "share": lookup, status, headers, redirect to resource domain
├── LookupThrottle.java                   # per-client unknown-id throttle
├── SharedBuildPage.java                  # holder model for the shared build (whitelisted routes)
├── RelatedBuildPage.java                 # holder model for a related build
├── ShareResponseHeaders.java             # Referrer-Policy, X-Robots-Tag, frame options, cache headers
├── ShareCspContributor.java              # frame-ancestors 'none' via jenkins.security.csp
├── view/                                 # DTOs: BuildSummary, ConsoleView, TestSummaryView, TestSuiteView,
│                                         #   TestCaseView, ArtifactEntry, RelatedBuildEntry, RelatedBuildsView, RerunView
├── ShareViewCache.java                   # Guava cache keyed by build + effective sections (+ related target, locale)
├── ByteRangeResponder.java               # single-range RFC 9110 file responses
├── ArtifactDownloads.java                # path resolution + reservation + serving
├── RelatedBuildsResolver.java            # upstream chain, downstream, bounds, filters
├── DownstreamRecorder.java               # RunListener.onStarted → observedDownstream
├── RerunService.java  SharedLinkRerunToken.java  ShareLinkCause.java  ShareCrumbExclusion.java
├── SharedLinkRunListener.java            # onDeleted, onCompleted (send-when-finished, rerun tracking)
├── SharedLinkItemListener.java           # onDeleted, onLocationChanged
├── SharedLinkCleanup.java                # AsyncPeriodicWork: purge after 30 d, prune windows/throttle
├── ShareBuildAction.java  ShareBuildActionFactory.java      # Run action: dialog, create, sendTest, links, extend, shareAgain, revoke
├── SharedLinksTabFactory.java            # build-page "Shared links" list
├── ItemSharedLinksAction.java  ItemSharedLinksActionFactory.java  # job/folder tab, revoke, sharing toggle
├── SharedLinksManagementLink.java        # Manage Jenkins page, filters, bulk revoke
├── CreateShareLinkCommand.java  RevokeShareLinkCommand.java
├── SharedLinkListener.java  SharedLinkEvent.java             # audit extension point
├── SharedBuildLinksTelemetry.java
└── delivery/
    ├── Delivery.java  DeliveryType.java  DeliveryService.java   # dispatch, retries (1/5/15 min), restart recovery
    ├── WebhookDestinationPolicy.java  WebhookClient.java          # SSRF-safe HTTP, manual redirects, 2 KB body
    ├── SlackPayload.java  TeamsPayload.java  MattermostPayload.java  GoogleChatPayload.java
    ├── SharedLinkMailSender.java  SharedLinkMessage.java          # email extension point
    └── RecentWebhookDestinationsProperty.java                     # UserProperty, 5 Secrets

core/src/main/resources/jenkins/share/
├── Messages.properties (+ _de _es _fr _it _ja _pt_BR _ru _zh_CN)
├── ShareRootAction/{notFound,gone,tooManyRequests}.jelly
├── SharedBuildPage/{index,console,artifacts,exhausted,rerun,rerunStatus}.jelly + tests/*.jelly + related.jelly
├── RelatedBuildPage/index.jelly
├── ShareBuildAction/{dialog,linkList}.jelly
├── ItemSharedLinksAction/index.jelly
├── SharedLinksManagementLink/index.jelly
├── SharedBuildLinksConfiguration/config.jelly  SharedBuildLinksSecurityConfiguration/config.jelly
├── ShareLinkCause/description.jelly
└── (+ .properties for each view, translated for holder-facing views)
core/src/main/resources/hudson/model/Messages.properties       # + Run.SharePermission.Description

src/main/js/pages/share/
├── share-dialog.js        # opens dialog, section toggles, lifetime/custom date, send test, create, copy
├── share-dialog.test.js
├── holder-console.js      # 5 s progressive console polling
└── manage-links.js        # filters + bulk revoke with row-selection-controller
src/main/scss/pages/_share.scss                                   # holder page + dialog styles
webpack.config.js                                                 # + entries pages/share/*
war/src/main/resources/images/symbols/share.svg                   # if no suitable symbol exists

core/src/test/java/jenkins/share/
├── SharedLinkIdsTest.java  ByteRangeResponderTest.java  WebhookDestinationPolicyTest.java
├── SharedLinkStoreReservationTest.java   # concurrent download/rerun reservations
├── RerunParameterFilterTest.java  LifetimeValidationTest.java  ChatPayloadEscapingTest.java

test/src/test/java/jenkins/share/
├── SharedLinkViewTest.java          # US1
├── SharedLinkLifecycleTest.java     # US2 + rename/delete/restart (JenkinsSessionExtension)
├── SharedLinkArtifactsTest.java     # US3
├── SharedLinkRelatedBuildsTest.java # US4
├── SharedLinkRerunTest.java         # US5
├── SharedLinkDeliveryTest.java      # US6 (local HTTPS stub, @TestExtension mail sender)
├── SharedLinkManagementTest.java    # US7
├── SharedLinkIsolationTest.java     # SC-003 path sweep, cache keying, JSON whitelist, headers
├── CreateShareLinkCommandTest.java  # CLI (CLICommandInvoker)
└── ResourceDomainShareTest.java     # resource root URL behaviour
```

**Structure Decision**:

- The feature is added to the existing Jenkins monorepo, mostly as a new core package
  `jenkins.share` with its views, translations and tests. The package name matches the required
  `jenkins.share` log category.
- Two existing core files are touched: `hudson.model.Run`, for the permission constant, and
  `jenkins.security.ResourceDomainFilter`, for the resource domain allow-list.
- Front-end code goes in the existing `src/main/js/pages` and `src/main/scss` trees and is bundled by
  the existing webpack config.
- Tests follow the repository split: unit tests in `core/src/test`, `JenkinsRule` tests in
  `test/src/test`.

## Phase 0 / Phase 1 Outputs

| Artifact | Purpose |
|---|---|
| [research.md](./research.md) | R1–R21 decisions, rationale and alternatives. All unknowns are resolved. |
| [data-model.md](./data-model.md) | Entities, fields, validation, derived status, state transitions, DTOs |
| [contracts/holder-http.md](./contracts/holder-http.md) | Unauthenticated `/share/<id>/` whitelist, status codes, headers, download and re-run rules, JSON schema |
| [contracts/sharer-rest.md](./contracts/sharer-rest.md) | Build, job/folder and Manage Jenkins endpoints, permissions and validation |
| [contracts/cli.md](./contracts/cli.md) | `create-share-link`, `revoke-share-link` |
| [contracts/extension-points.md](./contracts/extension-points.md) | `SharedLinkListener`, `SharedLinkMailSender`, chat payloads, logging, telemetry |
| [quickstart.md](./quickstart.md) | Build and test commands and 21 end-to-end validation scenarios |

## Requirement Traceability (summary)

| Requirements | Design element |
|---|---|
| FR-001, FR-005 | `SharedBuildLinksConfiguration` (R7) |
| FR-002, FR-003 | `Run.SHARE`, `SharePermissions` (R6) |
| FR-004 | `SharePolicy` + `sharingDisabledItems` (R8) |
| FR-006 – FR-011 | `ShareBuildAction`, `SharedLinkService`, `CreateShareLinkCommand`, `SharedLinkIds` (R3, R4, R17, R18) |
| FR-012 – FR-019 | `ShareRootAction`, `SharedBuildPage`, DTOs, `ShareResponseHeaders`, `ShareViewCache`, `LookupThrottle` (R2, R11 – R14) |
| FR-020 – FR-025 | `RelatedBuildsResolver`, `DownstreamRecorder`, `RelatedBuildPage` (R9) |
| FR-026 – FR-030 | `ArtifactDownloads`, `ByteRangeResponder`, `SharedLinkStore.reserveDownload` (R10) |
| FR-031 – FR-037 | `RerunService`, `SharedLinkRerunToken`, `ShareCrumbExclusion`, `ShareLinkCause` (R15) |
| FR-038 – FR-042 | `delivery.*` (R16) |
| FR-043 – FR-046 | `SharedLinksTabFactory`, `ItemSharedLinksAction`, `SharedLinksManagementLink` (R17) |
| FR-047 – FR-049 | `SharedLinkService` lifetime rules, `SharedLinkRunListener`, `SharedLinkItemListener`, `SharedLinkCleanup` (R5) |
| FR-050 – FR-053 | `jenkins.share` logger, `SharedLinkListener`, `SharedBuildLinksTelemetry`, translations (R19, R20) |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. Nothing to justify.
