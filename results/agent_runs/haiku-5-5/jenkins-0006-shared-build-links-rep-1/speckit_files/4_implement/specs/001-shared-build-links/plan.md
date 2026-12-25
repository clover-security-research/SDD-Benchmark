# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a controller-side "shared build link" feature to Jenkins core. A user who can see a build (holding the new Run/Share permission, implied by Job/Read) creates a time-limited, unguessable link to that one build. Holders with no account open `/share/<id>/…` and see a read-only page with the Summary plus the sections the sharer chose (Console, Tests, Artifacts, Related builds, Re-run). Access is decided by the link alone. The feature adds:

- a link store and service (create, extend, revoke, expiry, download accounting, kept-build handling);
- an unprotected, link-scoped web surface (`/share/<id>/…`) that exposes only the link's own build content;
- sharer-facing UI on the build and job pages, an administration page, and a controller-wide configuration;
- a REST/CLI create path with the same validation as the dialog;
- delivery of the link to email (through the Mailer when installed) and to Slack, Microsoft Teams, Mattermost and Google Chat webhooks, with retries and a Send test action;
- audit logging, plugin extension points for link events, and opt-in usage statistics.

Technical approach (details in [research.md](./research.md)): implement inside `core/` using the existing Stapler/Jelly/`UnprotectedRootAction` pattern, per-build XML persistence through `XmlFile` next to the build's other metadata, `AsyncPeriodicWork` for retries and expiry housekeeping, `java.net.http` with `ProxyConfiguration` for webhooks, and JUnit 5 + `JenkinsRule` for tests.

## Technical Context

**Language/Version**: Java 21 (the baseline in `CONTRIBUTING.md`; CI also runs JDK 25) for the server side; JavaScript (ES modules, bundled by the repo's webpack setup) for the console auto-refresh and Share dialog behaviour.

**Primary Dependencies**: Jenkins core in this repository (`core/`, Stapler, Jelly, Jenkins `Permission`/`ExtensionPoint` model, `jenkins.util.Timer`, `AsyncPeriodicWork`, `ProxyConfiguration`, `UnprotectedRootAction`, `CrumbExclusion`/`ApiCrumbExclusion`, `UsageStatistics`, `ArtifactManager`). The Mailer plugin is an optional runtime dependency for email delivery only; it is not in `core/`. No new third-party libraries are planned; webhooks use `java.net.http.HttpClient`.

**Storage**: Per-build XML file (`<build dir>/shared-links.xml`, written through `XmlFile`) holding that build's link records and delivery records; a controller-wide in-memory index from link identifier to build (rebuilt at startup, updated on every mutation) for O(1) holder lookup; a per-sharer recent-webhook list in a `UserProperty` on the sharer's user record (R-7). Controller configuration in a `GlobalConfiguration` XML file, and job and folder sharing switches in their existing `JobProperty` and folder-property XML.

**Testing**: JUnit 5 with `JenkinsRule` and `JenkinsRule.createWebClient()` for holder (anonymous) and sharer requests, in `core/src/test/java/jenkins/sharedlink/`; end-to-end coverage in `test/src/test/java/` (the repo's integration-test module); JavaScript unit tests through the existing Vitest setup (`npm test`, `vitest.config.mjs`). Acceptance (browser) tests via the repo's `ath.sh` are a later addition, not a gate for this plan.

**Target Platform**: Jenkins controller on Linux, macOS and Windows (JVM server), served to holders in ordinary browsers without JavaScript required for the static pages.

**Project Type**: Web application feature inside an existing Java web application (Jenkins core). No new deployable.

**Performance Goals**: SC-002: a finished build with a typical console (under 10 MB) reaches the link page in under 5 seconds. SC-008: 40 holders polling the JSON form every 30 seconds do not measurably slow other builds. Link lookup is O(1) via the in-memory index; the JSON and HTML pages stream console and test data rather than loading it whole.

**Constraints**:
- Holder access must not go through the ACL system at all: the link action is `UnprotectedRootAction`, and every holder path is validated by the link service before any content is read (FR-043, FR-045, SC-004, SC-005).
- No holder request may reach any controller page outside `/share/<id>/…` (FR-012, SC-005).
- Downloads are capped atomically under concurrency; resumed transfers are not charged twice (FR-023, SC-006, SC-007).
- Webhook delivery goes through the controller's configured outbound proxy, follows redirects and times out after 30 seconds (FR-034).
- Behaviour is off by default on upgraded controllers and on for new installs (FR-056).
- Holder-facing strings are translatable (FR-047).

**Scale/Scope**: Typical controllers have thousands of builds; a link is created on a small fraction of them. Expected live links per controller: low thousands. One build may have dozens of links (edge case: 40 customer links).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (all `[PRINCIPLE_*]` and `[GOVERNANCE_RULES]` placeholders). It defines no principles or gates, so there are no gate violations to evaluate. Recorded decision: the repository's own rules apply instead, namely `CONTRIBUTING.md` (tests accompany changes, `needs-docs` labelling for user-visible behaviour, translations through the existing `translation-tool.pl` workflow) and the Maven checks configured in `pom.xml` (Spotless and SpotBugs are both enabled). No complexity justification is required because no principle is violated.

**Result after Phase 0**: PASS (no gates defined; repository conventions respected in design).

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── spec.md              # Feature specification (/speckit-specify)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output (/speckit-plan)
├── data-model.md        # Phase 1 output (/speckit-plan)
├── quickstart.md        # Phase 1 output (/speckit-plan)
├── contracts/           # Phase 1 output (/speckit-plan)
│   ├── holder-routes.md     # Holder-facing HTTP surface under /share/<id>/
│   ├── management-api.md    # REST create/extend/revoke and the CLI command
│   └── delivery-payloads.md # Email and chat webhook message formats
├── checklists/
│   └── requirements.md  # Existing spec quality checklist
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created by /speckit-plan)
```

### Source Code (repository root)

Jenkins core layout (the repository has no `src/` for this feature; `src/` at the root holds the Jenkins web-app root and is not changed):

```text
core/src/main/java/jenkins/sharedlink/
├── SharedLinkService.java          # Create, extend, revoke, lookup by id, expiry rules, kept-build rule
├── SharedLink.java                 # Link record (per build), XML-persisted, see data-model.md
├── SharedLinkDelivery.java         # Delivery record (email or chat destination), retry state
├── SharedLinkStore.java            # Per-build XmlFile I/O and the controller-wide id→build index
├── SharedLinkRootAction.java       # UnprotectedRootAction at /share; dispatches to a link by id
├── SharedLinkPage.java             # Link-scoped object: Summary, Console, Tests, Artifacts, Related, Re-run
├── SharedLinkDownloads.java        # Download reservation, resume matching, counting, cap enforcement
├── SharedLinkRerun.java            # Run-again handling: parameter edits, cause, ACL.SYSTEM2 queueing, CSRF token
├── SharedLinkCause.java            # Cause "Started through shared link '<label>' (created by <sharer>)"
├── SharedLinkRelated.java          # Upstream/downstream traversal evaluated per view
├── SharedLinkDeliveryChannel.java  # ExtensionPoint for email and chat channels
├── SharedLinkWebhookChannel.java   # Slack, Teams, Mattermost, Google Chat payloads + HttpClient send
├── SharedLinkRetryWork.java        # AsyncPeriodicWork: due deliveries, expiry sweep, send-when-finished
├── SharedLinkListener.java         # ExtensionPoint for plugin audit events (FR-060)
├── SharedLinkConfiguration.java    # GlobalConfiguration: enabled, max days, section toggles
├── SharedLinkJobProperty.java      # JobProperty: sharing off for a job
├── SharedLinkFolderProperty.java   # AbstractFolderProperty: sharing off for a folder subtree
├── SharedLinkUserProperty.java     # UserProperty: sharer's five most recent webhook URLs (R-7)
├── SharedLinkPermissions.java      # Run.SHARE permission registration (implied by Item.READ)
├── SharedLinkCrumbExclusion.java   # Narrow CSRF exemption for /share/<id>/rerun only
├── SharedLinkUsage.java            # UsageStatistics contribution (FR-061)
└── SharedLinkAdminAction.java      # Administration page: filter, bulk revoke (FR-040)

core/src/main/java/hudson/model/Run.java           # Hook for keepLog changes (FR-051) via listener, not a rewrite
core/src/main/java/hudson/model/Job.java           # Shared links tab (job owners) via TransientActionFactory

core/src/main/resources/jenkins/sharedlink/
├── Messages.properties             # Holder and sharer strings (translatable, FR-047)
├── SharedLinkRootAction/           # Jelly: holder pages, "no longer available", "not found"
├── SharedLinkPage/                 # Jelly: summary, console, tests, artifacts, related, rerun
├── Share dialog views under core/src/main/resources/hudson/model/Run/   # Share action and link list on build page
└── …/JobShareTab/ , …/SharedLinkAdminAction/ # Job tab and administration views

src/main/js/sharedlink/                 # Share dialog and console auto-refresh (5 s), bundled by the repo's webpack config
src/main/scss/sharedlink/               # Holder page styles (standard Jenkins look only, Open question 3)

core/src/test/java/jenkins/sharedlink/
├── SharedLinkServiceTest.java      # Expiry, max lifetime, extend, revoke, kept builds
├── SharedLinkRootActionTest.java   # Holder isolation (SC-004, SC-005), unknown id, disabled states
├── SharedLinkDownloadsTest.java    # Cap, resume-as-one, abort-not-counted, concurrency (SC-006, SC-007)
├── SharedLinkRerunTest.java        # Parameter edit rules, cause text, disabled job, CSRF token
├── SharedLinkWebhookChannelTest.java # Payloads, redirects, timeout, test-send exact response
├── SharedLinkRetryWorkTest.java    # 1/5/15-minute schedule, restart survival, send-when-finished
└── SharedLinkPermissionsTest.java  # Run/Share implied by Item.READ, matrix and folder strategies
# Recommended order: write each test file first and watch it fail before implementing the class it covers.

test/src/test/java/jenkins/sharedlink/
└── SharedLinkIntegrationTest.java  # Create via UI-equivalent, open anonymously, revoke, rerun end-to-end

core/src/main/js/ (or the existing webpack entry in core) → share-dialog.test.js and console-refresh.test.js (Vitest)
```

**Structure Decision**: All server code goes in one new package, `jenkins.sharedlink`, inside `core/`, because the feature needs package-private access to build persistence and must ship with core (the spec's Mailer dependency is handled through an extension point, see research R-5). Holder and sharer views follow the repository's existing Jelly layout (`core/src/main/resources/...`). Tests mirror the main package under `core/src/test/java/jenkins/sharedlink/` and the integration test lives in the existing `test/` module. No new module, no new Maven artifact, and no changes to the `war/` or `bom/` modules are planned.

## Complexity Tracking

> No constitution gates exist (see Constitution Check), so there are no violations to justify. The table below lists the design choices that add the most moving parts, with the simpler alternative each one replaced.

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Controller-wide id→build index in addition to per-build files | O(1) holder lookup for every request without scanning all builds (SC-008) | Scanning build directories per request is too slow on large controllers and would make unknown-id responses slow |
| `AsyncPeriodicWork` retry queue persisted in per-build files | 1/5/15-minute retries must survive a controller restart (FR-037) | In-memory `Timer` tasks are lost on restart |
| Separate `UnprotectedRootAction` with its own dispatch instead of the existing ACL | Holders have no identity; the spec requires link-only access (FR-043) and a strict fence against other pages (SC-005) | Anonymous read on the controller (the workaround being replaced) grants every job |
| Narrow CSRF exclusion for `/share/<id>/rerun` | Holders have no crumb (FR-048) | Disabling CSRF for the whole `/share` tree would widen the exemption to unrelated POST paths |
