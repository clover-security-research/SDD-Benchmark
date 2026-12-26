# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

## Summary

A signed-in user shares one build with people who have no account, through an expiring, revocable link with chosen sections.

The feature is a new core package, `jenkins.share`. An unprotected root action at `/share` checks the link on every request, copies only the permitted data into plain page models, and renders those as HTML or JSON. It never hands a Jenkins model object to Stapler, so a holder has no route to anything else. Link records are XML files under `JENKINS_HOME`, held in memory, and contain only a hash of the link id. Dialog, REST and CLI all use one service for permissions and validation.

Reasons and rejected alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Java 21 and 25; Jelly; JavaScript and SCSS built with webpack

**Primary Dependencies**: Those already in core: Stapler, Jakarta Servlet, XStream, Guava, `java.net.http`. No new ones. JUnit and Mailer plugins are optional at run time

**Storage**: XML files in `$JENKINS_HOME/shared-build-links/`, one small file per folder with sharing turned off, and a downstream index file in build directories

**Testing**: JUnit 5 in `core/src/test`; functional tests with `JenkinsRule` and `JenkinsSessionExtension` in `test/`; Vitest in `src/test/js`

**Target Platform**: Jenkins controller 2.591 or later on Linux and Windows

**Project Type**: Web application (Maven modules `core`, `war`, `test`, `cli`)

**Performance Goals**: 40 links polled every 30 seconds with 95% of responses within 1 second, and at most 2% lower build throughput (SC-008)

**Constraints**: At most 64 MB of cached content, planned 32 MB. Console and artifacts are streamed, never held in memory. Revocation applies to the next request

**Scale/Scope**: Thousands of links per controller; artifacts of several GB; 65 functional requirements; about 10 pages and dialogs

No open clarifications.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. These come from `CONTRIBUTING.md` and the conventions in the code:

| Gate | Before research | After design |
|---|---|---|
| No new dependency on core's class path | Pass | Pass: own allow-list sanitizer, reflection for JUnit and Mailer |
| Existing APIs and saved data stay compatible | Pass | Pass: only additions |
| New API is `@since TODO` and restricted where not meant for plugins | Pass | Pass: see [extension points](contracts/extension-points.md) |
| State changes need `POST`, a crumb and a permission check | Pass | Pass, with one exemption required by FR-044 |
| Text is localizable; Jelly escapes by default | Pass | Pass |
| Automated tests for all behaviour; Spotless, ESLint, Stylelint clean | Pass | Pass |
| Simplest design that meets the spec | Pass | Pass, with the justified items under Complexity Tracking |

## Design Overview

```text
 Holder ──► /share/<id>/… ──► SharedLinkRootAction (route table)
                                 │ 1 gate      LinkGate ◄── SharedLinkStore, SharingPolicy, ShareConfiguration
                                 │ 2 assemble  page models (as SYSTEM) ◄── console, tests, artifacts, related, re-run
                                 │ 3 render    HTML or JSON (as anonymous)
 User ───► <build>/share/ ─┐
           REST ───────────┼──► SharedLinkService ──► SharedLinkStore ──► SharedLinkListener, DeliveryService
           CLI ────────────┘         │
                                SharePermissions
```

### Security rules the implementation must keep

1. Nothing under `/share` returns or forwards to a `Run`, `Job`, `Action` or `DirectoryBrowserSupport`.
2. `LinkGate` runs before any cache lookup or content read.
3. Related builds are matched against the permitted set, never looked up by the supplied name.
4. Error pages are our own. `sendError` is not used under `/share`.
5. The link id appears only in the create response, in a delivered message, and encrypted in an unfinished delivery.
6. Download capacity is saved before data is sent.
7. No webhook request without `WebhookDestinations.check`, including redirects.
8. No link lock is held while calling the queue or the network.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── holder-http.md
│   ├── management-http.md
│   ├── cli.md
│   └── extension-points.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/share/
├── SharedLink.java, ShareSection.java, SharedLinkStore.java, SharedLinkCleanup.java
├── SharedLinkService.java, SharePermissions.java, SharingPolicy.java
├── ShareConfiguration.java, NoSharingJobProperty.java, FolderSharingSetting.java
├── SharedLinkEvent.java, SharedLinkListener.java, ShareUrls.java
├── SharedTestResultSource.java, SharedTestResults.java, SharedLinkMailTransport.java
├── web/        # holder side
│   ├── SharedLinkRootAction.java, LinkGate.java, ShareRoute.java, SharedLinkCrumbExclusion.java
│   ├── ShareContentCache.java, ShareHtmlSanitizer.java
│   ├── model/                       # immutable page models, JSON writer
│   ├── console/                     # SharedConsole, CauseLineFilter
│   └── artifacts/                   # ArtifactSender, DownloadLedger, ByteRange
├── related/    # RelatedBuilds, DownstreamIndex, DownstreamBackfill
├── rerun/      # RerunService, SharedLinkCause, SharedLinkRerunAction
├── delivery/   # DeliveryService, WebhookClient, WebhookDestinations, cards, RecentWebhooks
├── manage/     # RunShareAction, SharedLinksItemAction, SharedLinksTab, SharedLinksManagementLink
└── impl/       # JUnitTestResultSource, MailerMailTransport, LoggingSharedLinkListener
core/src/main/java/hudson/cli/CreateShareLinkCommand.java
core/src/main/java/jenkins/telemetry/impl/SharedLinks.java

core/src/main/resources/jenkins/share/       # Jelly views, help, Messages*.properties
core/src/main/resources/lib/layout/share-page.jelly

src/main/js/pages/share/                     # holder page: console refresh, re-run progress
src/main/js/pages/share-dialog/              # share dialog, copy, send test
src/main/scss/share-page.scss
src/test/js/                                 # share-console.test.js, share-dialog.test.js

core/src/test/java/jenkins/share/            # ledger, sanitizer, routes, destinations, expiry
test/src/test/java/jenkins/share/            # functional tests per user story
test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java
```

**Changes to existing files**

| File | Change |
|---|---|
| `hudson/model/Run.java` and `Messages.properties` | `Run.SHARE` |
| `jenkins/security/ResourceDomainFilter.java` and its texts | Accept `/share/` and the static files it needs |
| `ResourceDomainFilter`, `SuspiciousRequestFilter`, `CrumbFilter`, `StaplerDispatchValidator`, `CspFilter` | Redact link ids in log messages |
| `webpack.config.js` | New bundles |

**Structure Decision**: One new package in `core`, following `jenkins.run` and `jenkins.security.csp`. Functional tests go in `test/`, as for all core features. The CLI command sits with the others in `hudson.cli`.

## Delivery Order

Each step leaves a working, tested state. Stories 1 and 2 ship together, because sharing without control is not acceptable.

| Step | Content | Requirements |
|---|---|---|
| 1. Foundation | Record, store, lifetime, permission, settings, policy, events, redaction, cleanup | FR-005, 009–012, 055–062 |
| 2. Story 1 | Gate, router, layout, Summary, Console, Tests, artifact listing, JSON, dialog, resource root, cache | FR-001–004, 013–023, 064, 065 |
| 3. Story 2 | Revoke, extend, share again, build, job, folder and controller lists | FR-007, 008, 052–054, 059 |
| 4. Story 3 | Downloads, ranges, ledger | FR-031–037 |
| 5. Story 4 | Index, graph, decisions, related pages | FR-024–030 |
| 6. Story 5 | Re-run, crumb exemption, limits | FR-038–044 |
| 7. Story 6 | Email, webhooks, test, timing, retries | FR-045–051 |
| 8. Story 7 | REST documentation, CLI | FR-006 |
| 9. Finish | Statistics, translations, load test, accessibility | FR-063, 065, SC-008 |

The REST endpoint exists from step 2, since the dialog uses it. Until step 4, the Artifacts section cannot be chosen.

## Test Strategy

- **Isolation (SC-003)**: One parameterized test goes through all 32 combinations of the five optional sections and requests every route, including encoded, `..`, `;` and extra-parameter variants. It asserts that marker strings planted in other builds, sections and links never appear.
- **Refusal (SC-004)**: Every route is requested after revocation, expiry, and each of the three switches.
- **Downloads (SC-006, SC-007)**: Unit tests drive the ledger with random sequences of concurrent, partial and dropped requests, and check that total bytes stay within the limit. Functional tests cover resume, restart and an artifact manager with external addresses.
- **Locks**: Re-run under load, with cancellation and quick completion, to detect deadlocks with the queue.
- **Secrets**: Log capture and a search of `JENKINS_HOME` for the id and webhook address after each main flow.
- **Optional plugins**: Tests with the versions in `test/pom.xml`, and with JUnit and Mailer absent.
- **Restart**: Links, download counts, pending deliveries and re-run slots survive.

## Risks and Points for Design Review

| Item | Effect | Handling |
|---|---|---|
| Every signed-in reader can publish builds by default | Explicit PRD decision with wide effect on enabled controllers | Off for upgrades; the setting to require Run/Share is next to the on/off switch |
| `hasPermission(Run.SHARE)` is false for readers in the default mode | Plugins calling it directly get the wrong answer | Helper method, Javadoc, permission description |
| Interrupted small downloads may not be resumable | Network buffers can exceed the 10% allowance | Documented. Changing it means changing FR-034 |
| Reflection on JUnit and Mailer | Breaks if those classes change | Tests against real versions; extension points let the plugins take over |
| Pipeline can remove the job-level "no sharing" setting | Jenkinsfile authors could turn sharing back on | Folder and controller settings are unaffected; help text |
| Link ids in proxy access logs | Readers of those logs can open links | Cannot be fixed in Jenkins; administrator help |
| Teams webhook address format | Based on secondary sources | Check against a newly generated address before release |
| Builds that started before the feature was turned on are not in the downstream index | Their downstream builds must be found by a scan | Bounded background scan; the page says when incomplete |

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own HTML sanitizer | Console annotations and descriptions contain links into the controller (FR-018) | Core has none; a library on core's class path affects plugins; plain text would lose the annotations the spec requires |
| Own file sender instead of `DirectoryBrowserSupport` | Counting, saving before sending, no storage redirects (FR-031 to FR-037) | It redirects to storage, offers zip files, and cannot report bytes sent |
| Downstream index file | Pipeline builds are missing from `DependencyGraph` (FR-024, FR-030) | Scanning all builds per view would load most of the controller's history |
| Two storage forms for "no sharing" | Core has no folder property type (FR-059) | A central list for both would not appear in the job's configuration |
| Two extension points with reflective defaults | Tests and email come from plugins | Core cannot depend on them, and waiting for plugin releases would leave both sections empty |
