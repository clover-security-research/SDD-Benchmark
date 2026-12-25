# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` (spec directory name; no git branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a "Shared Build Links" feature to Jenkins core that lets a user with Run/Share on a build create an unguessable, expiring link to that build. Holders with no Jenkins account can open the link to read a read-only Summary plus the sections the sharer selected (Console, Tests, Artifacts, Related builds, Re-run). Links can be revoked, expire, be switched off per job/folder or controller-wide, and optionally carry a download limit. Delivery is by email (controller mail settings) or chat webhook (Slack, Teams, Mattermost, Google Chat).

Technical approach (details in [research.md](./research.md)):

- New core package `jenkins.share` in `core/src/main/java`, with Jelly views under `core/src/main/resources/jenkins/share/`, following the Stapler/Jelly model used by the rest of core.
- Links are stored in one controller-wide XML store (`$JENKINS_HOME/share-links.xml`) written through `hudson.XmlFile` and `Saveable`. Build and job lifecycle events (delete, rename, move) update the store. Lookup is by link ID.
- Holder pages are served by an `UnprotectedRootAction` at `/share/<id>/`. Every holder request runs as `ACL.SYSTEM2`, and every section is rendered from the link's own section whitelist. No standard Jenkins build page is ever rendered for a holder.
- Only one state-changing holder action exists (Run again). It is exempted from the crumb check by a narrow `CrumbExclusion` and is guarded by the server-side section and job checks.
- Downloads are counted per completed download through a reservation model, so the count never exceeds the limit, including with concurrent or resumed downloads.
- Chat and email delivery run off the request thread. Failed deliveries are retried at 1, 5 and 15 minutes from a persisted queue, using `PeriodicWork`.
- Finished-build page and JSON output is cached for 10 minutes in a Guava cache already used in core. Running builds are never cached.

## Technical Context

**Language/Version**: Java, compiled with the level set by the `jenkins` parent POM (CI builds on JDK 21 and 25, per `Jenkinsfile`). The repository is at `2.591-SNAPSHOT` (`pom.xml`).

**Primary Dependencies**: Jenkins core stack already in the repository: Stapler/Jelly views, Guava (`com.google.common.cache`, already used in `hudson.model.Queue` and `jenkins.security.UserDetailsCache`), `hudson.XmlFile`, `hudson.model.PeriodicWork`, `jenkins.util.Timer`, `hudson.model.ManagementLink`, `hudson.model.listeners.RunListener` and `ItemListener`, `hudson.ProxyConfiguration`, and `java.net.http.HttpClient`. Email goes through the controller's mail settings from the Mailer plugin. Core has no SMTP code, so this is a dependency on the bundled Mailer plugin. See research.md, Decision 9.

**Storage**: One XML file in `$JENKINS_HOME`: `share-links.xml`, holding links, delivery records and download reservations. The per-user webhook list is stored in a user property (`UserProperty`), so it is private to each user (FR-054). Existing build and job directories are not changed.

**Testing**: JUnit 5 unit tests in `core/src/test/java/jenkins/share/`, and integration tests in `test/src/test/java/jenkins/share/`. Integration tests use the Jenkins test harness (`JenkinsRule`) and `WebClient` against the live holder, sharer and admin endpoints (for SC-002 and SC-003). Chat delivery is tested against a local HTTP server. Download-limit concurrency (SC-005) is tested with a multi-threaded unit test on the reservation class.

**Target Platform**: Jenkins controller (Linux, Windows, macOS) on JDK 21 and 25. Holder pages must work in every browser the controller supports (SC-002).

**Project Type**: Core feature inside the Jenkins web application (Stapler/Jelly UI, REST-style JSON, CLI command, and a scheduled background worker).

**Performance Goals**: Holder traffic must not slow builds or build pages by more than 5% with 40 holders polling `api/json` every 30 seconds (SC-007). Median time from build finish to link visibility under 5 minutes (SC-006), which the delivery path and the link page make possible without extra wait.

**Constraints**:
- A holder can see only the build the link points to, plus related builds when Related builds is on, and only the sections the link lists (FR-042, SC-003).
- Link IDs carry at least 256 bits of randomness (FR-008).
- Revocation, expiry and switch-off take effect on the next request (SC-004), so access checks read the store on every request.
- Download reservations never let completed downloads exceed the limit (FR-021, SC-005).
- Links survive a restart (FR-053).
- Only authenticated users can create, extend, share-again or revoke links (spec Assumptions, anonymous principal).

**Scale/Scope**: One controller with up to thousands of builds and tens of thousands of links; holder pages used by external parties. The feature adds about 20 core classes, about 10 Jelly views, and 2 CLI commands. Feature scope is a single build per link. Jobs, folders, views, comments and guest accounts are out of scope.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution at `.specify/memory/constitution.md` is still the unfilled template (`[PROJECT_NAME]`, `[PRINCIPLE_1_NAME]` and so on). It defines no principles or gates, so there is nothing to check the plan against. The gate passes by default, and the gap is recorded here so it is not forgotten. The repository's own rules (CONTRIBUTING.md, the pull request template, the existing Jenkins core conventions for permissions, Jelly, i18n and tests) are followed instead.

**Initial gate result**: PASS (no constitution principles defined; repository conventions applied).

**Post-design re-check**: PASS (same reason). The Complexity Tracking table below records the design choices that a stricter constitution would most likely question.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── holder-http.md           # Holder pages, JSON and downloads (anonymous)
│   ├── sharer-and-admin-api.md  # REST, CLI and admin/job-tab endpoints (authenticated)
│   └── delivery-payloads.md     # Email and chat message content and webhook behaviour
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

The layout follows Jenkins core: Java sources under `core/src/main/java/jenkins/` (new package `jenkins.share`), Jelly and properties under `core/src/main/resources/jenkins/share/`, unit tests under `core/src/test/java/jenkins/share/`, and integration tests under `test/src/test/java/jenkins/share/`.

```text
core/src/main/java/jenkins/share/
├── ShareLinks.java                  # Feature facade: enabled switch, max lifetime, section availability, sysprop override
├── ShareLink.java                   # Persisted link record (data-model.md)
├── ShareLinkStore.java              # $JENKINS_HOME/share-links.xml; lookup by ID; Saveable; atomic writes
├── ShareLinkService.java            # Create, extend, share-again, revoke; policy checks (lifetime, sections, permissions)
├── ShareLinkAccess.java             # Per-request decision: OK / NOT_FOUND / GONE, applies feature switch, job and folder switches, expiry, revocation
├── ShareLinkPermissions.java        # Run/Share permission check, anonymous exclusion, optional implication by Item/Read
├── ShareLinkRootAction.java         # UnprotectedRootAction at /share/{id}/; dispatches to holder views
├── ShareLinkPage.java               # Holder page model: summary, section list, related list
├── ShareLinkRelatedBuilds.java      # Upstream and downstream walk from UpstreamCause; cycle-safe; computed per request
├── ShareLinkDownloads.java          # Artifact downloads: reserve, commit on final byte, release on abandon or timeout
├── ShareLinkRunAgain.java           # Holder re-run: parameter edits, job checks, queue via ParameterizedJobMixIn
├── ShareLinkCause.java              # Cause "Started through shared link '<label>' (created by <sharer>)"
├── ShareLinkCache.java              # 10-minute Guava cache for finished-build page and JSON output
├── ShareLinkApi.java                # JSON representation for /share/{id}/api/json (same model as the page)
├── ShareLinkBuildAction.java        # TransientActionFactory<Run>: Share action, live-link list, causes
├── ShareLinkJobAction.java          # Job "Shared links" tab for job owners
├── ShareLinkJobProperty.java        # Per-job sharing switch under the job configuration (Job/Configure)
├── ShareLinkFolderProperty.java     # Per-folder sharing switch (inherited by everything under the folder)
├── ShareLinkManagementLink.java     # Admin page: all links, filters, bulk revoke (Overall/Administer)
├── ShareLinkGlobalConfiguration.java# Admin settings: on/off, max lifetime (1-180), per-section switches
├── ShareLinkInstallDefault.java     # Sets the on/off default: off for upgraded controllers, on for new installs
├── ShareLinkCrumbExclusion.java     # Crumb exclusion for the holder Run again POST only
├── ShareLinkListeners.java          # RunListener (send when finished), ItemListener (rename, move, delete), Run/Job delete
├── ShareLinkEvent.java              # Event published for audit extensions (FR-055)
├── delivery/
│   ├── ShareLinkDeliveryService.java    # Records attempts, schedules retries, sets failure state on links
│   ├── ShareLinkDeliveryWork.java       # PeriodicWork that drains the retry queue
│   ├── ShareLinkEmailSender.java        # Mail via controller mail settings (Mailer plugin)
│   ├── ShareLinkChatSender.java         # Slack, Teams, Mattermost, Google Chat payloads; java.net.http with proxy and redirects
│   ├── ShareLinkChatFormat.java         # Per-service card or message body
│   └── ShareLinkRecentDestinations.java # Last five webhook URLs per user (UserProperty)
└── cli/
    ├── ShareLinkCreateCommand.java      # CLI create (same fields as the dialog)
    └── ShareLinkRevokeCommand.java      # CLI revoke

core/src/main/java/hudson/model/Run.java
    # Add Run.SHARE permission next to Run.ARTIFACTS (PermissionScope.RUN)

core/src/main/resources/jenkins/share/
├── ShareLinkRootAction/             # Holder page views: index, sections, related, unavailable, not-found
├── ShareLinkBuildAction/            # Share dialog and live-link list (build page)
├── ShareLinkJobAction/              # Job Shared links tab
├── ShareLinkManagementLink/         # Admin page
├── ShareLinkGlobalConfiguration/    # Global config section
├── ShareLinkJobProperty/            # Job config section
├── Messages.properties              # Holder and sharer strings (English); other languages via translation flow
└── Messages_*.properties            # Translations follow the normal translation flow (spec Open question 4)

core/src/test/java/jenkins/share/
├── ShareLinkAccessTest.java
├── ShareLinkServiceTest.java
├── ShareLinkDownloadsTest.java      # Concurrency and resume rules (SC-005)
├── ShareLinkRelatedBuildsTest.java  # Cycles, both directions
├── ShareLinkStoreTest.java          # Restart survival (FR-053)
├── ShareLinkCacheTest.java          # 10-minute TTL, running builds never cached
└── delivery/
    ├── ShareLinkDeliveryServiceTest.java   # 1, 5, 15 minute retry schedule
    └── ShareLinkChatSenderTest.java        # Redirects, timeout, status and body returned unchanged

test/src/test/java/jenkins/share/
├── ShareLinkCreateIT.java           # Create, open anonymously, section whitelist (SC-002, SC-003)
├── ShareLinkRevokeIT.java           # Revoke, expire, job and folder switch, feature switch (SC-004)
├── ShareLinkRerunIT.java            # Holder re-run, cause text, crumb exclusion scope (FR-023 to FR-027, FR-044)
├── ShareLinkDownloadIT.java         # Range resume, limit, abandoned download (FR-019 to FR-022)
├── ShareLinkDeliveryIT.java         # Chat send test, send when finished, mail-not-configured message
└── ShareLinkManagementIT.java       # Admin-only access, bulk revoke, job tab permissions
```

**Structure Decision**: The feature lives in one new package, `jenkins.share`, with delivery and CLI in sub-packages. This keeps it inside core (not a plugin) because the spec's requirements depend on core behaviour: `UnprotectedRootAction` for `/share`, the `ACL.SYSTEM2` identity for holder reads, the permission model (`Run.SHARE`), the crumb check, the Run and Job lifecycle, and the default on/off by install state. Views and strings follow the existing `core/src/main/resources/jenkins/...` layout. Tests follow the existing split between `core/src/test` (unit) and `test/src/test` (integration with `JenkinsRule`).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution defines no gates, so there are no formal violations. The following design choices add weight to core and would be the first things a reviewer would question. Each one is needed by the spec.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New package with about 35 classes in core | The spec needs holder routing, its own permission, a persisted store, download reservations, a background retry worker, delivery, and admin, job and build UI. | Putting this in a plugin cannot provide the `ACL.SYSTEM2` holder identity, the core `Run.SHARE` permission, or the crumb exclusion for one POST, and it cannot be enabled by default in core for new installs (FR-048). |
| Global store file (`share-links.xml`) instead of per-build storage | Lookup by link ID must be fast and must not scan every build on large controllers. A separate store also lets revocation and expiry apply without loading builds. | Per-build files would make every holder request scan builds, which violates SC-007 on busy controllers. The store is kept consistent by listeners for delete, rename and move (FR-051, FR-052). |
| Dependency on the Mailer plugin for email | The spec requires email through the controller's existing mail settings (FR-028). Core has no SMTP settings. | Adding SMTP settings to core would duplicate the Mailer plugin's configuration and create a second place to set mail. |
| In-process 10-minute Guava cache for finished builds | FR-058 and SC-007 require it, and a plain cache is the simplest way to meet them. | No cache risks load on busy build pages. A shared cache across controllers is unnecessary because each controller has its own store and builds. |

## Phase 0 Output

`research.md` resolves the Technical Context and the spec's open points. It records 15 decisions with rationale and alternatives. No NEEDS CLARIFICATION markers remain in this plan. The points that could not be verified in the repository are marked as tasks to confirm during implementation, not as open questions.

## Phase 1 Output

- `data-model.md`: entities, fields, validation rules, and state transitions (link, delivery, download reservation, user recent destinations).
- `contracts/holder-http.md`: anonymous holder URLs, status codes, and JSON shape.
- `contracts/sharer-and-admin-api.md`: REST, CLI, job tab and admin endpoints, with permission rules.
- `contracts/delivery-payloads.md`: email content and chat webhook payloads per service, plus retry and failure rules.
- `quickstart.md`: runnable validation scenarios for the feature.

## Post-Design Constitution Re-check

PASS (no principles defined, as above). The design adds no unplanned external interface beyond the spec's holder pages, sharer and admin endpoints, CLI commands, and outbound email and chat delivery.

## Decisions recorded for this plan

These are the choices made without a user to answer. Each one is also explained in `research.md`.

1. **Target release and default switch**: The spec says release 2.545. The repository is at `2.591-SNAPSHOT`, so 2.545 is already behind this code. The plan implements the spec's rule (off for upgraded controllers, on for new installs) using install-state detection, and does not hard-code the version number. The release number must be confirmed by the PM (flagged for the user).
2. **Run/Share implication**: The implication from Item/Read is applied in code (`ShareLinkPermissions`), not in the Permission graph, so administrators can switch it off in global security (FR-045). Anonymous users cannot create links, even where Job/Read is granted (spec Assumptions).
3. **Download counting**: Each completed download counts once. A resumed download counts once in total. A new download of the same file counts again. This follows FR-021 and the spec's own "download three times" test, not the "once per file" wording in the tension note (flagged in research.md Decision 6).
4. **Concurrent downloads**: A new download is refused at start when completed downloads plus active reservations would reach the limit, so the count can never exceed it (FR-021, SC-005).
5. **Related builds and sections**: Related pages show only the link's Console and Tests sections (FR-016), and related builds in a job with sharing off are hidden (spec User Story 6, scenario 5).
6. **Send when finished**: Delivery also happens when a build is aborted (spec Open question 1).
7. **Localisation**: Holder strings are added to `Messages.properties`. Translations follow the translation flow (spec Open question 4).
