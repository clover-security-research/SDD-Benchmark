# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

## Summary

A signed-in user creates an expiring, revocable link to one build and chooses which sections its holder sees. The feature is built into Jenkins core as package `jenkins.share`.

The design rests on four choices:

1. **The secret is removed at the front door.** The first servlet filter replaces the link's id with a non-secret reference, so no later filter, log, thread name or plugin sees it (R2).
2. **Holder pages never touch the Jenkins object tree.** A fixed route list serves immutable records, rendered as anonymous. Jenkins' own build pages and URL dispatch aren't reused (R3).
3. **Every request is decided per link.** Validity, sections, related builds and causes are computed each time. Only build-level content that is the same for everyone is cached (R22).
4. **One service enforces the rules** for the dialog, REST and CLI (R8).

R-numbers refer to [research.md](research.md).

## Technical Context

**Language/Version**: Java 21 (JDK 21 or 25 to build); JavaScript and SCSS built with webpack

**Primary Dependencies**: Stapler, Jelly, Spring Security, XStream, Guava cache and the JDK `HttpClient`, all already in core. No new dependencies. JUnit and Mailer are used at run time if installed, without compile-time dependencies

**Storage**: XML files in `$JENKINS_HOME/share-links/`, one per link; `share-downstream.xml` in build directories; `share-settings.xml` in folder directories

**Testing**: JUnit 5 and Mockito in `core/src/test`; `JenkinsRule` with HtmlUnit in `test/src/test`, which already has JUnit, Mailer, Folders and Matrix Authorization at test scope; Vitest in `src/test/js`

**Target Platform**: Jenkins controller on Linux, Windows and macOS; current mainstream browsers

**Project Type**: Server-rendered web application (existing multi-module Maven build)

**Performance Goals**: 40 links to one finished build polled every 30 seconds, with 95% of responses within 1 second and no measurable effect on builds (SC-006)

**Constraints**: Prepared content below 64 MB (planned cap 48 MB); revocation effective on the next request; nothing under `/share/` may need a session; no database

**Scale/Scope**: Thousands of links per controller; logs and artifacts of several GB, always streamed; 66 functional requirements in 7 user stories

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The plan follows the repository's own rules from `CONTRIBUTING.md` and existing code instead:

| Rule | Before research | After design |
|---|---|---|
| Existing modules, no new dependencies | Pass | Pass: `core`, `test`, `src/main/js`, `src/main/scss` only |
| New API marked `@since TODO`; internals `@Restricted` | Pass | Pass: five public entry points, listed in [extension-points.md](contracts/extension-points.md) |
| State changes require `POST`, permission and crumb | Pass | Pass: one crumb exemption, for the rerun route only (FR-042) |
| Upgrades don't change behavior | Pass | Pass: off by default on upgrade |
| Tests with every change; checkstyle, spotless, SpotBugs, ESLint and stylelint clean | Pass | Pass: see Test Strategy |
| Text localized through `Messages` and view properties | Pass | Pass |

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1–R25
├── data-model.md        # Records, states, files
├── quickstart.md        # How to validate the feature
├── contracts/
│   ├── holder-http.md
│   ├── management-http.md
│   ├── cli.md
│   └── extension-points.md
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── hudson/model/Run.java                      # + SHARE permission
├── hudson/cli/CreateShareLinkCommand.java     # new
├── jenkins/security/ResourceDomainFilter.java # + /share/<segment>
└── jenkins/share/                             # new package
    ├── ShareLinks, ShareLinksConfiguration, SharingPolicy, ShareAccess
    ├── SharedLink, BuildRef, Section, SharedLinkStore, ShareLinkService
    ├── SharedLinkItemListener, SharedLinkRunListener
    ├── SharedLinkListener, SharedLinkEvent, SharedLinkAudit, SharedLinkTelemetry
    ├── SharingDisabledJobProperty, SharingFolderAction
    ├── ShareRunAction, SharedLinksJobAction, SharedLinksManagementLink
    ├── holder/     SharedLinkRequestFilter, SharedLinkRootAction, HolderRouter, HolderHeaders,
    │               BuildContentReader, view records, CauseSanitizer, HolderMarkupFilter,
    │               PreparedContent, SharedTestResultProvider and built-in provider
    ├── artifacts/  ArtifactDownload, DownloadLedger, DownloadUse
    ├── lineage/    BuildLineage, LineageIndexer, JobRenameJournal, RelatedBuilds
    ├── rerun/      RerunService, RerunParameters, SharedLinkCause, SharedLinkRerunAction,
    │               RerunCrumbExclusion
    └── delivery/   Delivery, ShareDeliveryWork, WebhookClient, WebhookHostPolicy, WebhookFormat,
                    RecentWebhooks, ShareLinkMailSender, MailerBridge

core/src/main/resources/
├── META-INF/web-fragment.xml                  # + first filter
├── hudson/{model,cli}/Messages*.properties    # + permission and command texts
└── jenkins/share/                             # Jelly views, Messages, help, translations

src/main/js/pages/share/                       # share dialog, link lists; holder.js
src/main/scss/share/holder.scss                # small standalone stylesheet
webpack.config.js                              # + two entries

core/src/test/java/jenkins/share/              # unit tests
test/src/test/java/jenkins/share/              # functional tests
src/test/js/                                   # frontend tests
```

**Structure Decision**: Keep the existing layout. All new server code is in `jenkins.share` and its subpackages, except the CLI command, which joins the other commands in `hudson.cli`. Existing files change only where marked `+`.

## Design

### Holder request

```text
SharedLinkRequestFilter   hash id → find link → mask the id in the request
  → existing filters      (see only the reference)
  → SharedLinkRootAction  no attribute → 404; set headers; switch to anonymous
  → HolderRouter          link state → route → section check (data-model.md, "Link state")
  → BuildContentReader    system access, returns records only
  → holder Jelly view, JSON writer or stream
```

- State is checked before the route, so an expired link always gives 410 and an excluded section always gives the same 404 as a missing page.
- HTML and JSON use the same records, so they can't disagree.
- Every subroute, including progress, plain text and downloads, goes through the router. There is no other way in.

### Creating and managing

`ShareLinkService` is the only class that changes links. It checks, in order: feature and switches, root URL, signed-in user, Run/Share, section permissions, section availability, label, lifetime, limit and delivery. Then it saves, publishes the audit event and starts delivery. The dialog posts the same JSON as REST users.

| Action | Who |
|---|---|
| Extend | The link's sharer, with permissions checked again |
| Revoke | The link's sharer with Run/Share; Job/Configure on the job; Overall/Administer |
| Share again | Anyone with Run/Share, limited to what they may share |

Revocation is applied in memory first and then saved. If saving fails, the link stays revoked until restart and the user sees an error.

### Dialog texts that carry risk

These are requirements for the wording, because the design can't remove the underlying exposure:

- **Console**: the full log is shown, and may include user names and names of other jobs.
- **Artifacts**: a holder can keep and forward files.
- **Re-run**: lists the parameters the holder can change and says that values come from outside the organization (FR-038).
- **Related builds**: shows builds of other jobs, including later ones.

## Delivery Order

Each step can be tested alone. Steps 1–5 are the P1 release candidate; the feature isn't safe to enable before they are complete.

| Step | Content | Stories | Requirements |
|---|---|---|---|
| 1 | Foundations: settings, permission, policy, store, listeners, request masking, root action, router, headers, audit | All | FR-009, 010, 014–016, 018, 019, 021, 054–058, 060–063 |
| 2 | Create, revoke, build link list; Summary, Console, Tests; prepared content | US1 | FR-001–006, 011–013, 017, 020, 050, 053, 066 |
| 3 | Artifacts and download limits | US2 | FR-026–034, 064 |
| 4 | Job tab, switches, administration page | US3 | FR-051, 052, 059 |
| 5 | Security review of steps 1–4 with the section-combination and concurrency tests | US1–3 | SC-002, 004, 005 |
| 6 | Lineage and related builds | US4 | FR-022–025 |
| 7 | Run again | US5 | FR-035–042 |
| 8 | Email and webhooks | US6 | FR-043–049 |
| 9 | CLI, extend, share again | US7 | FR-006–008 |
| 10 | Usage statistics, translations, accessibility, load test | All | FR-065, 066, SC-006 |

Sections not yet built are missing from the dialog and rejected by the service. Lineage recording (step 6) is best merged early, because it reduces the later background indexing.

## Test Strategy

| Risk | Test |
|---|---|
| Content outside the chosen sections (SC-002) | All 32 section combinations against every route, HTML and JSON, with several links to one build and a warm cache |
| Reaching other Jenkins objects | Holder requests for known `Run` addresses, plugin actions, encoded and doubled slashes, `..`, and JSON options |
| Session changes the page | Same page compared as anonymous, reader and administrator |
| Secret in logs | Capture all loggers at the finest level and thread names, over successful and failed requests on both domains |
| Stale access (SC-004) | Revoke, expire, lower the maximum, and each switch, between two requests with a warm cache |
| Related builds (SC-003) | Unrelated, hidden, sharing-off, deleted, renamed, recreated and looping builds; sharer disabled or deleted |
| Download limit (SC-005) | Unit tests of `DownloadLedger` with a controlled clock and random ranges; functional tests with 20 parallel starts, dropped connections and restart |
| Artifact storage | Test `ArtifactManager` whose files have an external address: no redirect |
| Rerun | Each parameter type, changed definitions, parallel posts, identical queued item from another user, cancelled queue item, 21st rerun |
| Webhooks (SC-007) | Fake HTTP client and local server: unapproved host, user information, port, redirect chain, slow body, large body |
| Permissions | Matrix, folder matrix and explicit grant; anonymous with Job/Read; security disabled |
| Markup | Unit tests of `HolderMarkupFilter` with split tags, scripts, relative and controller links; labels in every message format |
| Upgrade | `@LocalData` home from an older version: feature off |

Manual and load checks are in [quickstart.md](quickstart.md).

## Risks and Items for Review

| Item | Effect | Handling |
|---|---|---|
| Spec milestones name versions 2.543, 2.545 and 2.552; this checkout is 2.591 | FR-058's version condition is already met, so new installations get the feature on | Coded as written, with one method to change (R10). **Release team to confirm** |
| Run/Share is not shown as implied by Job/Read in matrix tables | Administrators may be confused | Explained in the permission text (R7) |
| Email and test results use the plugins' current structure | A plugin change could break them | Isolated in two classes, covered by functional tests, replaceable through extension points (R13, R20) |
| First indexing reads all retained builds | Extra disk activity after enabling | Low priority, throttled, resumable (R14) |
| Folder switch is a separate page and file, not part of the folder's configuration | Not covered by folder configuration as code | Accepted; the Folders plugin can add this later (R9) |
| Container access logs and reverse proxies record link addresses | Working addresses outside Jenkins' control | Stated in administrator help (R2) |
| A dropped connection at the very end of a file can use up a download | A holder may need a new link | Stated in help (R17) |
| Teams webhook domains change | Deliveries refused | Administrators can add hosts; list rechecked before release (R19) |
| Spec decisions D1–D12 are not confirmed | Rework | D1, D4 and D6 affect the data model or permissions; confirm them before steps 2, 6 and 7 |

## Complexity Tracking

There are no constitution violations. These parts are more complex than usual, for the reasons given:

| Part | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate holder pages | FR-010, FR-015 | Existing pages expose plugin actions, navigation and the viewer's identity |
| First-in-chain filter | FR-054 | Fixing individual log statements misses thread names and plugins |
| Persistent downstream records | FR-022, FR-023 | No existing index covers Pipeline; scanning when viewed is unbounded |
| Byte-level download accounting | FR-030–032 | Counting starts or last bytes fails on resumes or can be bypassed |
