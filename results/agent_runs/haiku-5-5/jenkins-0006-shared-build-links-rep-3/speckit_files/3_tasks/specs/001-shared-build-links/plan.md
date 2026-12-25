# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a user with Run/Share on a build create a link that gives people without a Jenkins account a read-only view of that build: its Summary plus the sections the sharer picked (Console, Tests, Artifacts, Related builds, Re-run). Links have a label, an expiry no later than the administrator's maximum lifetime, an optional artifact download limit, and optional delivery to email or a chat webhook. A link can be revoked, extended, or stopped by turning sharing off for a job, folder or the controller.

Technical approach, from [research.md](research.md): implement it in the Jenkins core codebase as a new `jenkins.share` package, following existing core patterns:

- Links are served from an unprotected root action at `/share/<id>/`, so holders need no login. Every request re-checks the link, its build, the sharing flags and the controller switch, so revocation and expiry take effect on the next request.
- Links are stored with `XmlFile` in the build directory, plus a controller-level index that maps a link identifier to its build. The index makes unknown identifiers return "not found" without a scan.
- A new `Run.SHARE` permission implied by `Item.READ` gates creation. Owners and administrators are checked with the existing `Item.CONFIGURE` and `Jenkins.ADMINISTER` permissions.
- Build and job pages get their Share action and Shared links tab through the existing `TransientBuildActionFactory` and `TransientActionFactory<Job>` extension points.
- Downloads use our own byte-range handling, because core has none today. Download counting is per file, not per request.
- Chat delivery uses `ProxyConfiguration`, so the controller's outbound proxy applies. Email delivery goes through an extension point, because core has no mail stack (the Mailer plugin is separate).
- Audit events go to the controller log and to a new `ShareLinkAuditListener` extension point, because core has no audit API.

## Technical Context

**Language/Version**: Java (the repository targets JDK 21 or 25, per `CONTRIBUTING.md`); Jelly/HTML views; minimal JavaScript for the 5-second console refresh on running builds. The repository version is `2.591-SNAPSHOT` (`pom.xml` `<revision>`).

**Primary Dependencies**: Jenkins core only. Existing APIs used: Stapler (`UnprotectedRootAction`, `doDynamic`), `TransientBuildActionFactory`, `TransientActionFactory<Job>`, `JobProperty`, `GlobalConfiguration`, `ManagementLink`, `RunListener`, `ItemListener`, `ParameterizedJobMixIn.scheduleBuild2`, `ParametersAction`, `Cause.UpstreamCause`, `ArtifactManager.root()`, `XmlFile`, `Secret`, `ProxyConfiguration.open`, `jenkins.util.Timer`, Guava `CacheBuilder`, `ResourceDomainConfiguration`, `InstallUtil`, `SystemProperties`, `CLICommand`. No new third-party dependencies.

**Storage**: Files under `$JENKINS_HOME` only, which is how core persists everything today:
- `<build dir>/shared-links.xml`: this build's links, with their deliveries and download counters.
- `$JENKINS_HOME/shared-links/index.xml`: link identifier to job full name and build number.
- `$JENKINS_HOME/shared-links/settings.xml`: controller settings (kept in a `GlobalConfiguration`), plus folder "don't allow sharing" flags.
- `$JENKINS_HOME/shared-links/relations.xml`: upstream to downstream build edges, used for Related builds.
- User properties: the last five webhook URLs, as `Secret` values.

**Testing**: JUnit 5 (`junit-jupiter`) for unit tests in `core/src/test/java/jenkins/share/`, and `JenkinsRule` (`jenkins-test-harness` 2587.v9791b_4544b_b_2 in `test/pom.xml`) for integration tests in `test/src/test/java/jenkins/share/`. Test-only time control, because core has no `Clock` convention: the service takes a `java.time.Clock` through a package-private setter.

**Target Platform**: Jenkins controllers on Linux, Windows and macOS, in any browser. Holder pages must work with no JavaScript for the static (finished-build) view.

**Project Type**: Jenkins core feature (server-side Java plus Jelly views), delivered in the core WAR.

**Performance Goals** (from the spec): 95% of link page loads under 1 second with 40 links to one finished build and each polled every 30 seconds (SC-007). Rendered pages and JSON of finished builds cached for 10 minutes, shared across links, with the cache under 64 MB at p99 (FR-048, SC-007). Chat webhook responses shown within 30 seconds (SC-010).

**Constraints**:
- No holder identity: holders have no Jenkins user, session or token (FR-040).
- No anonymous read on any job or the controller (FR-044).
- A link exposes only its build and sections (FR-039), and an unknown identifier reveals nothing (FR-037).
- Full identifiers are logged for audit, as the spec requires (Assumptions).
- Webhook URLs are credentials and are never shown to holders or logged in full.

**Scale/Scope**: Designed for hundreds of live links per controller, with dozens of links per finished build. Scale is bounded by the link store and page cache; the relations index keeps Related builds lookups O(edges) rather than O(all builds).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, with placeholders such as `[PRINCIPLE_1_NAME]`. It defines no principles, so there is nothing to check against it. The gates applied are the repository's own rules from `CONTRIBUTING.md` and the spec's non-negotiable requirements:

| Gate | Source | Status |
|------|--------|--------|
| Feature is off by default on upgraded controllers and gated by a controller setting | FR-047, FR-035 | PASS (design in [research.md](research.md) R-9) |
| No anonymous read is required on any job or the controller | FR-044 | PASS (only the `/share/` root action is unprotected; all data access goes through the link check) |
| A link exposes only its build and its sections; nothing else reachable | FR-039, SC-002 | PASS (URL and artifact path validation; related pages limited to Summary, Console, Tests) |
| Revocation, expiry and sharing-off take effect on the next request | FR-031, FR-034, SC-003, SC-004 | PASS (checked on every request, not in a background sweep) |
| Tests are included; lint is configured through spotless and checkstyle | `CONTRIBUTING.md` (Linting, Testing) | PASS (planned in [quickstart.md](quickstart.md)) |
| User-facing text is localisable with English fallback | FR-050 | PASS (strings in `Messages.properties`; translations through the existing translation workflow) |
| User documentation and Javadoc are provided | `CONTRIBUTING.md` (`needs-docs`) | PENDING (Javadoc in the plan; the Jenkins handbook update is a follow-up, noted in the spec's Out of Scope) |
| Open security review items are flagged, not silently decided | Spec Assumptions | FLAGGED (Run-again authorization, related-build reach, identifiers in logs; see research.md R-11) |

**Result**: PASS, with flagged items. No violations, so Complexity Tracking below records design choices only.

**Post-design re-check**: Same result. The design in `data-model.md` and `contracts/` adds no route or data path outside the link check, and every write path requires an authenticated permission or a valid link.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output: decisions for every open technical question
├── data-model.md        # Phase 1 output: entities, fields, rules, state
├── quickstart.md        # Phase 1 output: how to build, run and validate the feature
├── contracts/           # Phase 1 output: holder web, sharer API/CLI, admin and audit contracts
│   ├── holder-web.md
│   ├── sharer-api-and-cli.md
│   ├── admin-and-job-settings.md
│   └── audit-events.md
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

The feature lives in Jenkins core, using the existing layout (`core/src/main/java/jenkins/<area>/`, Jelly views next to classes under `core/src/main/resources/`, and tests in `core/src/test/java` and `test/src/test/java`):

```text
core/src/main/java/
├── hudson/model/Run.java                      # EDIT: add Run.SHARE permission (implied by Item.READ)
├── hudson/cli/CreateShareLinkCommand.java     # NEW: create-share-link JOB BUILD ... (CLICommand)
└── jenkins/share/                             # NEW package
    ├── ShareLinks.java                        # Feature switch: system property override, settings access, sharing-allowed check
    ├── ShareLinksConfiguration.java           # GlobalConfiguration: enabled, max lifetime 1-180 days, section switches
    ├── ShareLink.java                         # Model: id, build ref, label, sections, times, download counters, revocation
    ├── ShareSection.java                      # Enum: CONSOLE, TESTS, ARTIFACTS, RELATED_BUILDS, RERUN (SUMMARY implicit)
    ├── ShareLinkStore.java                    # Per-build XmlFile + controller index; synchronized; atomic writes
    ├── ShareLinkService.java                  # Create/extend/share-again/revoke, policy and expiry rules, audit calls
    ├── ShareLinkRootAction.java               # UnprotectedRootAction at /share; routes holder pages and JSON
    ├── ShareLinkPageRenderer.java             # Builds section models; Guava cache for finished builds (10 min, 64 MB)
    ├── ShareDownloads.java                    # Artifact serving, byte ranges, per-file counting, limit checks
    ├── RelatedBuilds.java                     # Upstream chain (UpstreamCause walk); downstream via relations index
    ├── ShareRelationIndex.java                # RunListener.onStarted records upstream->downstream edges; one-time backfill
    ├── ShareRerun.java                        # Run again: validates changed values, queues build with ShareLinkCause
    ├── ShareLinkCause.java                    # Cause: "Started through shared link '<label>' (created by <sharer>)"
    ├── ShareRunAction.java                    # TransientBuildActionFactory: Share action, link list on the build page
    ├── ShareJobAction.java                    # TransientActionFactory<Job>: Shared links tab with Revoke
    ├── ShareJobProperty.java                  # JobProperty: "Don't allow sharing builds of this job"
    ├── ShareLinksManagementLink.java          # ManagementLink: Manage Jenkins -> Shared Build Links (admin list, filters, bulk revoke)
    ├── ShareLinkListeners.java                # RunListener (completed, deleted), ItemListener (deleted, renamed, moved)
    ├── delivery/
    │   ├── ShareDelivery.java                 # Delivery record: destination, status, attempts, trigger
    │   ├── ChatWebhookClient.java             # Slack, Teams, Mattermost, Google Chat payloads; POST with 30 s timeout
    │   ├── DeliveryScheduler.java             # Retries at 1, 5, 15 minutes on jenkins.util.Timer; reschedules after restart
    │   ├── ShareEmailSender.java              # ExtensionPoint: email delivery provided by the mail plugin
    │   └── WebhookHistory.java                # UserProperty: last five webhook URLs (Secret)
    └── audit/
        ├── ShareLinkAuditListener.java        # ExtensionPoint: receives every sharing event
        └── ShareLinkAuditEvent.java           # Event value object

core/src/main/resources/jenkins/share/
├── ShareLinkRootAction/                       # holder pages: index.jelly, related.jelly, api JSON view
├── ShareRunAction/                            # build page: Share dialog, live links list
├── ShareJobAction/                            # job page: Shared links tab
├── ShareLinksManagementLink/                  # admin page with filters and bulk revoke
├── ShareLinksConfiguration/config.jelly       # global settings form
├── ShareJobProperty/config.jelly              # job configuration checkbox
└── Messages.properties                        # all strings (English source)

core/src/test/java/jenkins/share/              # unit tests: validation, tokens, ranges, counting, payloads, cache bounds
test/src/test/java/jenkins/share/              # JenkinsRule integration tests: routes, permissions, events, Run again, deletion, rename
```

**Structure Decision**: One new core package, `jenkins.share`, with subpackages `delivery` and `audit`. This matches how core groups larger features (`jenkins.security`, `jenkins.agents`, `jenkins.console`). Edits to existing core code are limited to `Run.java` (permission) and registration in the existing extension lists. Holder pages are served by `ShareLinkRootAction`, a Stapler root action, rather than a plugin, so they can run on a stock controller. The `test` module holds the integration tests, as core does for JenkinsRule-based tests.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The following design choices add more than a minimal change and are recorded here so reviewers can challenge them:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Controller-level link index in addition to per-build files | Unknown identifiers must return "not found" quickly, and links must be found by identifier from `/share/<id>/` with no scan of all builds | Scanning every build directory per request does not meet SC-007 on busy controllers |
| Relations index for downstream builds (`relations.xml`) | Downstream builds scheduled after link creation must appear (US6, FR-013), and pipeline builds have no built-in downstream index in core (`AbstractBuild.getDownstreamBuilds` covers only freestyle projects) | Scanning every build's causes on each page open is O(all builds) |
| Extension point for email delivery | Core has no mail stack, and the Mailer settings belong to the mail plugin, so core cannot send mail itself | Adding a mail dependency to core changes its dependency footprint for a feature that the mail plugin already provides |
| Extension point for audit events | Core has no audit API, but the spec requires that audit integrations receive these events | Logging only would not let audit integrations receive structured events |
| In-memory tracking of partial artifact downloads | FR-016 counts a file once however many range requests complete it, and the counter must not change on a dropped request | Counting every request would break SC-006; persisting partial state for each byte range adds write churn |
| Own byte-range handling | Core has no byte-range serving for artifacts (no `Range` handling in `core/` or `war/`) | Relying on the servlet container would change how artifacts are served for every build |

## Decisions Made Without a Human Reviewer

The skill ran non-interactively. Each choice where a reviewer would normally decide is recorded here and in [research.md](research.md), with its reason:

1. **Storage location**: per-build `XmlFile` plus controller index, not a database (core has no database layer).
2. **Email**: delivered through a `ShareEmailSender` extension point; the email option is disabled, with the reason shown, when no implementation is installed.
3. **Folder "don't allow sharing"**: kept in the controller settings file, keyed by folder full name, and edited from the folder's Shared links page, not from a folder property (the folder type lives in a plugin, not in core).
4. **Run again identity**: the queued build runs as `ACL.SYSTEM2` after the link, build, parameter and sharing checks pass. The holder and the sharer may have no usable identity (FR-038), so the sharer's identity cannot be used. This is flagged for security review in the spec.
5. **Default on for new installations**: decided from the install state (`InstallUtil`) and the controller version. The spec's version target (2.545) is already below this repository's version (2.591), so the default applies to new installations on this version. This needs confirmation from the release owner.
6. **Translations**: English strings are the source. The eight languages are provisional, because the list named by the documentation team is not in the repository.
7. **Feature flag**: `jenkins.share.ShareLinks.enabled` (the PRD's flag), when set, overrides the controller setting. When unset, the setting applies.

## Post-Execution Checks

Extension hooks: `.specify/extensions.yml` does not exist, so no `before_plan` or `after_plan` hooks are registered and none were run.
