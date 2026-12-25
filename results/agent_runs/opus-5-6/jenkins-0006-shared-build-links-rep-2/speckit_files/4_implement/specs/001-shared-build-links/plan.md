# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

## Summary

A signed-in user can share one build, with chosen sections, through a link that expires and can be revoked. The feature is a new core
package, `jenkins.share`. Holder requests go to one unprotected root action that answers only a fixed list of addresses, checks the link
on every request and runs as anonymous. The dialog, REST and CLI all use one service that checks permissions and limits. Links are XML
files that store a hash of the identifier, with an in-memory index.

Choices that shape the rest ([research.md](research.md) has the reasons):

- **No Jenkins object is handed to Stapler under a link.** An explicit router and plain view models prevent access to anything else (R2).
- **Only link-independent content is reused**, and only after the link has been checked (R21).
- **Downloads are claimed on disk before the first byte**, by a dedicated handler (R19).
- **Related builds come from recorded causes**; a build the link may not show also ends the search (R16, R17).
- **Test results and email use extension points** with reflective defaults, because core cannot depend on plugins (R14, R15).

## Technical Context

**Language/Version**: Java 21 (built with JDK 21 or 25); JavaScript and SCSS through the existing webpack build

**Primary Dependencies**: Stapler, Jelly, XStream, Guava and Spring Security, all already in core; `java.net.http`. No new dependencies

**Storage**: XML files under `$JENKINS_HOME/share-links/`, one small text file in upstream build directories, and `GlobalConfiguration`

**Testing**: JUnit 5, Mockito and Hamcrest in `core`; Jenkins Test Harness in `test`; Vitest for scripts

**Target Platform**: Jenkins controller on every supported operating system; current browsers for holder pages

**Project Type**: Web application, existing multi-module Maven project

**Performance Goals**: 40 links to one finished build, each polled every 30 seconds: 95% of responses within 1 second (SC-007)

**Constraints**: Under 64 MB held for reuse; no measurable effect on builds; revocation applies on the next request; link URLs never in
Jenkins logs or stored in readable form; works behind a proxy, on the resource domain and with a context path

**Scale/Scope**: Designed for 10,000 stored links per controller, multi-gigabyte artifacts and chains of up to 1,000 builds; about 8 holder
page types, 3 management pages and 1 CLI command

No unknowns remain. Assumptions to confirm are listed at the end.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no gates. The plan was checked against `CONTRIBUTING.md` and the
code's own conventions instead.

| Convention | Before research | After design |
|------------|-----------------|--------------|
| Existing languages, libraries and module layout only | Pass | Pass: no new dependencies |
| Core does not depend on plugins | Pass | Pass: extension points with reflection (R14, R15) |
| Changes over HTTP are POST with a crumb | Pass | Pass: one exemption, required by FR-037 (R9) |
| New API is minimal and marked | Pass | Pass: four public types; the rest `@Restricted(NoExternalUse.class)` |
| Tests at unit and functional level | Pass | Pass: see Testing |
| UI text is localizable, Jelly escapes by default | Pass | Pass |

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
│   └── cli-and-extensions.md
├── checklists/requirements.md
└── tasks.md                    # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/share/
├── ShareLinks.java                    # Master switch, clock
├── ShareLinksConfiguration.java       # Controller settings, first-start default
├── SharePermissions.java              # Run/Share check (public)
├── ShareLinkService.java              # Create, extend, duplicate, revoke: the only write path
├── ShareLinkListener.java             # Audit events (public)
├── ShareUrls.java                     # Build and redact link URLs
├── model/                             # ShareLink, Section, DownloadClaim, Rerun, Delivery
├── store/                             # ShareLinkStore, SharingRestrictions, JobRenameHistory, ItemAndRunListener
├── holder/                            # ShareRootAction, HolderRouter, ShareCrumbExclusion, view models,
│                                      #   BuildLocator, BuildContentCache, CauseRenderer, ConsoleSection, ShareAssets
├── download/                          # ArtifactDownload, ByteRange, ClaimLedger
├── related/                           # DownstreamIndex, ChainResolver, SharerAccess, IndexBackfill
├── rerun/                             # RunAgain, SharedLinkCause, SharedLinkRerunAction
├── tests/                             # SharedTestResultProvider (public), JUnitPluginResults
├── delivery/                          # DeliveryScheduler, WebhookClient, DestinationPolicy, message formats,
│                                      #   ShareMailSender (public), MailerPluginSender, RecentDestinationsProperty
├── ui/                                # RunShareAction, SharedLinksTab, FolderSharingAction, SharedBuildLinksManagement
└── telemetry/ShareLinksTelemetry.java
core/src/main/java/hudson/cli/CreateShareLinkCommand.java
core/src/main/resources/jenkins/share/…              # Jelly views, Messages*.properties, help files

core/src/main/java/hudson/model/Run.java                    # Changed: SHARE permission
core/src/main/java/jenkins/security/ResourceDomainFilter.java   # Changed: allow /share/, redact logs
core/src/main/java/jenkins/security/SuspiciousRequestFilter.java # Changed: redact logs
core/src/main/resources/hudson/model/Messages.properties    # Changed: permission description
core/src/main/resources/hudson/cli/Messages.properties      # Changed: command description

src/main/js/pages/share/                  # holder.js (refresh, run again), dialog.js (create, copy, test)
src/main/scss/pages/_share.scss           # Holder pages and dialog
webpack.config.js                         # Changed: "pages/share/holder" and "pages/share/dialog" entries

core/src/test/java/jenkins/share/         # Unit tests
test/src/test/java/jenkins/share/         # Functional tests
test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java
src/test/js/share-*.test.js
```

**Structure Decision**: Java and views go in `core`, scripts and styles in `src/main`, functional tests in `test`, as for other core
features. Subpackages follow the user stories, so later stories add files instead of changing earlier ones.

## Design

### Holder request

```text
filters (resource domain, crumb exclusion)
  → ShareRootAction: rename thread, set headers, become anonymous
  → ShareLinkStore: hash → link, or 404
  → BuildLocator: job, number and start time match, or 404
  → state: revoked, expired or suspended → 410
  → HolderRouter: known path, section chosen and enabled, or 404
  → ChainResolver (related addresses only): in chain and visible, or 404
  → handler: page, JSON, console, tests, file or run again
```

The handler receives a `HolderContext` that only this sequence can create, so no handler can run without the checks. Page and JSON use
the same view model, which keeps them equal (FR-021). All failures end in the feature's own error pages.

### Sharing and management

- `RunShareAction` is a transient action with URL `share`. It appears in the sidebar and "⋯" menu, and in the new build page's menu, and opens
  `share/dialog` through the existing `dialog-opener`. The same URL works as a page without scripts.
- `SharedLinksTab` extends `Tab` for jobs, and `FolderSharingAction` covers item groups. Both use the URL `shared-links`.
- `SharedBuildLinksManagement` is a `ManagementLink` in the Security category.

### Concurrency

Each link has one lock. Changes to claims, re-runs and state happen and are saved under it, but no streaming, scheduling or network
call does. Revocation therefore never waits for a download. A download already being sent when its link is revoked may finish; the next request is refused.

## Requirement coverage

| Requirements | Where |
|--------------|-------|
| FR-001–003 | `Run.SHARE`, `SharePermissions`, `ShareLinkService` |
| FR-004, FR-037 | `@RequirePOST` endpoints, `ShareCrumbExclusion` |
| FR-005–011 | `RunShareAction`, `ShareLinkService`, `CreateShareLinkCommand`, `ResourceDomainFilter` |
| FR-012–014 | `ShareUrls`, `ShareLinkStore`, response headers |
| FR-015–019 | `ShareRootAction`, `HolderRouter`, `CauseRenderer` |
| FR-020–022 | `ConsoleSection`, `SharedTestResultProvider`, `BuildContentCache` |
| FR-023–027 | `related` package |
| FR-028–031 | `download` package |
| FR-032–036 | `rerun` package |
| FR-038–043 | `delivery` package |
| FR-044–048 | `ui` package, `SharingRestrictions`, `ShareLinksConfiguration` |
| FR-049–051 | `ShareLink` state rules, `ItemAndRunListener` |
| FR-052–054 | `ShareLinkListener`, `ShareLinksTelemetry`, `Messages*.properties` |

## Delivery order

Each step can be tested on its own behind the master switch.

1. **Foundation**: switch, settings, permission, model, store, listeners, service, redaction.
2. **Story 1 (P1)**: holder pages for Summary, Console and Tests; dialog and `create`; resource domain; reuse of content.
3. **Story 2 (P1)**: lists, revoke, extend, share again, restrictions, management page. Stories 1 and 2 are the smallest version to preview;
   Story 1 must not be released alone.
4. **Story 3 (P2)**: artifacts and limits. **Story 4 (P2)**: related builds. **Story 5 (P2)**: run again. These are independent, but
   the downstream index should land early, because it only records builds from then on.
5. **Story 6 (P3)**: delivery. **Story 7 (P3)**: CLI; REST and JSON already exist from step 2.
6. **Finish**: translations, telemetry, help, load and accessibility checks, then switch the default on for general release.

## Testing

- **Unit**: state rules with a fake clock, router (accepted and hostile paths), byte ranges and claims, destination and redirect checks,
  message escaping, cause text, parameter validation, rename history.
- **Functional**: every section combination against every address, with links used alternately (SC-002); stopping a link in each way (SC-003);
  each role; resource domain; crumbs; restart (`JenkinsSessionExtension`); rename, move and delete, including name reuse; parallel and
  interrupted downloads (SC-006); chains with hidden, cyclic and unrelated builds (SC-005); webhook service with redirects; matrix-auth and folders.
- **Leak check**: a test captures all Jenkins logging and reads all stored files, then asserts that no link identifier appears.
- **Manual**: Pipeline, real chat services, load and accessibility, as listed in [quickstart.md](quickstart.md).

## Risks

| Risk | Handling |
|------|----------|
| Mailer or JUnit changes the methods used by reflection | Section or channel becomes unavailable with a reason; functional tests use the real plugins |
| External artifact storage cannot skip efficiently, so resuming is slow | Works, but reads from the start; documented |
| Files from external storage now pass through the controller | Necessary for limits and revocation; mentioned in the administrator help |
| Reverse proxies and access logs record link URLs | Administrator help explains it; links expire |
| Listener for downstream builds slows build start | One small append; failures are logged and never affect the build |

## To confirm at design review

These add to the list in the spec's Assumptions. None blocks implementation.

1. **Versions**: the spec names 2.543 and 2.545, but the checkout is at 2.591-SNAPSHOT (R26).
2. **Languages**: the spec does not name the eight; the plan proposes them by existing translation coverage (R27).
3. **Console text** can name upstream jobs, because full output is required (R13).
4. **Run again** is unavailable for jobs with file parameters (R20).
5. **Job and folder restrictions** are stored centrally, not in `config.xml` (R25).
6. **Teams webhook hosts** in the default list need checking (R22).
7. **Access logs** outside Jenkins' control still contain link URLs (R12).

## Complexity Tracking

No violations to justify.
