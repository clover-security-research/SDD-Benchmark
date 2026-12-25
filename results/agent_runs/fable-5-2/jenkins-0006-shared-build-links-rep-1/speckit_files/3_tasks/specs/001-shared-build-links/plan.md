# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a signed-in Jenkins user create an expiring, revocable link to **one build** that an outside person can open without an account, showing the Summary and the sections the sharer chose (Console, Tests, Artifacts, Related builds, Re-run), optionally delivered by email or chat webhook, creatable from the build page, REST and the CLI.

Technical approach, in Jenkins core (package `jenkins.share`):

- An unauthenticated root action at `/share/<id>/` whose single gate re-validates the link on **every** request (exists, not revoked, not expired, feature on, sharing allowed for the job and its folders, build still the same build) before anything is served.
- Holder requests are never served by exposing the real `Run` to Stapler. The gate loads the build in a narrow SYSTEM block; each section endpoint copies only what that section allows into plain view models, which are what Jelly and `api/json` render. The sharer is not impersonated, so links outlive the sharer.
- Links are stored one file each under `$JENKINS_HOME/shared-build-links/`, indexed by the SHA-256 of a 256-bit random id; logs, audit events and management URLs use a non-reversible reference.
- A new permission `Run.SHARE`, plus two rules the PRD lacked and the spec added: anonymous can never create links, and a sharer can only include sections they could use themselves.
- Download limits use reserved slots with per-transfer byte coverage, so resume is free and the cap holds under concurrent and partial requests.
- Related builds are verified by walking upstream-cause relationships from the shared build, through builds that pass eligibility checks, not trusted from the address.
- Outbound webhooks are HTTPS only and limited to recognised chat hosts plus an administrator allow list, with redirects re-checked.

Details and alternatives for each are in [research.md](./research.md).

## Technical Context

**Language/Version**: Java 21 (the checkout builds and tests on JDK 21 and 25, `Jenkinsfile`); JavaScript (ES modules bundled by webpack 5); SCSS; Jelly views

**Primary Dependencies**: Jenkins core 2.591-SNAPSHOT APIs already in this repository: Stapler (routing, Jelly, JSON export), Spring Security (`ACL`, authentication), XStream (`XmlFile`), args4j (CLI), `java.net.http.HttpClient` through `ProxyConfiguration`, `jenkins.util.Timer`, `jenkins.telemetry.Telemetry`. No new third-party dependency. Optional run-time integration with the junit, Mailer and cloudbees-folder plugins through new extension points (bundled bridges for junit and Mailer)

**Storage**: XML files under `$JENKINS_HOME`: `shared-build-links/<idHash>.xml` per link, a `GlobalConfiguration` file for settings, a job property in job `config.xml`, a sidecar file per item group, a `UserProperty` for recent webhook URLs. Secrets (link id, webhook URLs) use `hudson.util.Secret`

**Testing**: JUnit 5 with `@WithJenkins`/`JenkinsRule` in the `test` module; unit tests in `core/src/test`; Vitest for front-end code; ESLint, Prettier, Stylelint, Spotless, SpotBugs as configured in the repository

**Target Platform**: Jenkins controller (servlet container, Linux/Windows/macOS); link holders use any current browser or HTTP client

**Project Type**: Feature inside an existing multi-module Maven web application (Jenkins core + WAR) with a webpack front end

**Performance Goals**: SC-006: with 40 links on one build and holders polling `api/json` every 30 seconds, finished-build link pages load in under 1 second and build throughput is not measurably reduced. Holder requests never scan jobs or builds

**Constraints**: every request under a link re-validated with nothing cached in front of the check (FR-016); no content shared between links (FR-021); no session, crumb or token for holders (FR-025); no inline script or style (controller CSP); download cap is hard (FR-031); webhook destinations restricted (FR-039); link ids never logged (FR-047); no change in behaviour for controllers where the feature is off

**Scale/Scope**: thousands of live links per controller, tens per build; 49 functional requirements across 7 user stories; roughly 45 new Java classes, 25 Jelly views, one JS bundle, message bundles in 8 languages, small edits to 6 existing core files

No item remains marked NEEDS CLARIFICATION; see [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, constraints or governance. There are therefore no constitutional gates to pass or violate, and none were invented. In its place the plan holds itself to the repository's own contribution rules (`CONTRIBUTING.md` and existing code), treated as working gates:

| Working gate (from repository conventions) | Status |
|---|---|
| Use existing languages, frameworks and module layout; no new third-party dependency | Pass |
| New public API is minimal, documented, `@since TODO`; internals `@Restricted(NoExternalUse.class)` | Pass (see `contracts/extension-points.md`) |
| User-visible text localised through `Messages.properties` / Jelly `.properties` | Pass |
| No inline JavaScript or styles; views escape by default | Pass |
| Behaviour changes covered by automated tests in `core` and `test` | Pass (research R25) |
| State-changing endpoints require POST; permission checks on every endpoint | Pass |
| No behaviour change when the feature is off; off by default on upgrade | Pass (research R23) |

**Initial gate (before Phase 0)**: Pass, no violations.

**Post-design re-check (after Phase 1)**: Pass. The design adds no module and no dependency. Its one unusual element, bundled reflective bridges to the junit and Mailer plugins, follows existing precedents in core (`AbstractBuild.getTestResultAction()`, `HudsonPrivateSecurityRealm.isMailerPluginPresent()`) and sits behind extension points that the plugins can take over.

**Recommendation**: run `/speckit-constitution` before `/speckit-tasks` if project principles should formally gate this work.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── link-holder-api.md      # /share/<id>/… addresses, checks, JSON schema
│   ├── management-api.md       # create / extend / revoke / duplicate / admin
│   ├── cli.md                  # create-share-link
│   └── extension-points.md     # permission, cause, extension points, system properties
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/
├── jenkins/share/                         # NEW package
│   ├── SharedBuildLinks.java              # availability flag, logger, facade
│   ├── ShareLink.java, Section.java       # link record, section enum
│   ├── ShareLinkStore.java                # per-link XML files, indexes, flushes
│   ├── ShareLinkService.java              # create / extend / revoke / duplicate (one path for UI, REST, CLI)
│   ├── SharePermissions.java, SectionPolicy.java, LifetimePolicy.java
│   ├── ShareLinkGate.java, LinkGrant.java # per-request validation
│   ├── ShareRootAction.java               # UnprotectedRootAction "share"
│   ├── ShareCrumbExclusion.java           # only POST /share/<id>/rerun
│   ├── holder/                            # objects Stapler serves to link holders
│   │   ├── SharedBuildPage.java, RelatedBuildPage.java, ShareApi.java
│   │   ├── ConsoleSection.java, TestsSection.java
│   │   ├── ArtifactsSection.java, DownloadLedger.java
│   │   ├── RelatedSection.java, RerunSection.java
│   ├── view/                              # plain view models (Jelly + JSON)
│   ├── related/                           # RelatedBuildIndex, RelatedBuildResolver, SharerAccess
│   ├── delivery/                          # Delivery, DeliveryService, WebhookDestinationPolicy,
│   │                                      # WebhookSender, card formatters, ShareLinkMailSender,
│   │                                      # MailerPluginMailSender, RecentShareWebhooksProperty
│   ├── tests/                             # SharedTestResultsProvider, data classes, JUnitPluginTestResultsProvider
│   ├── SharedLinkCause.java
│   ├── SharedLinkListener.java, SharedLinkEvent.java
│   ├── SharingRestriction.java, DisallowSharingJobProperty.java, ItemGroupSharingAction.java
│   ├── ShareRunAction.java (+ factory)    # <build URL>/share/
│   ├── SharedLinksJobAction.java (+ factory)   # <job URL>/sharedLinks/ (Tab)
│   ├── SharedBuildLinksConfiguration.java # GlobalConfiguration
│   ├── SharedBuildLinksManagement.java    # ManagementLink
│   ├── ShareLinkListeners.java            # RunListener / ItemListener: delete, rename, completed, started
│   ├── ShareLinkMaintenance.java          # daily sweep: purge, kept-build backstop
│   └── SharedBuildLinksTelemetry.java
├── hudson/cli/CreateShareLinkCommand.java # NEW
├── hudson/model/Run.java                  # EDIT: SHARE permission; keepLog(boolean) hook
├── jenkins/security/ResourceDomainFilter.java   # EDIT: allow /share/ on the resource domain
└── jenkins/install/SetupWizard.java       # EDIT: enable on new installs

core/src/main/resources/
├── jenkins/share/**                       # NEW Jelly views, Messages*.properties (en + 7 locales)
├── hudson/cli/CreateShareLinkCommand/     # NEW CLI help (as other commands)
├── hudson/model/Messages.properties       # EDIT: permission description
└── hudson/model/Run/new-build-page.jelly, index.jelly   # EDIT only if the action's own views cannot place Share and the link list

src/main/js/pages/share/                   # NEW: dialog (create, send test, copy) and holder page (console polling, re-run status)
src/main/scss/pages/_share.scss            # NEW
webpack.config.js                          # EDIT: two entries

core/src/test/java/jenkins/share/          # NEW unit tests
test/src/test/java/jenkins/share/          # NEW integration tests
test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java   # NEW
src/test/js/                               # NEW Vitest specs for the share bundle
```

**Structure Decision**: Extend the existing modules in place. Server code goes in a new `jenkins.share` package in `core`, following how recent core features are organised (`jenkins.run`, `jenkins.job`, `jenkins.security.csp`); views and messages mirror the package under `core/src/main/resources`; front-end code goes in `src/main/js/pages/` and `src/main/scss/`, bundled by the root `webpack.config.js`; integration tests go in the `test` module, which already has the junit, Mailer, cloudbees-folder and matrix-auth plugins as test dependencies. No new Maven module.

## Design Overview

A condensed map from requirement groups to design elements. Reasons and rejected alternatives are in [research.md](./research.md); fields in [data-model.md](./data-model.md); addresses in [contracts/](./contracts/).

| Requirements | Design element | Research |
|---|---|---|
| FR-016, FR-017, FR-020, FR-025 | `ShareRootAction.getDynamic` → `ShareLinkGate.resolve` on every request; `grant.require(section)` in each endpoint; fixed 404/410 pages | R2, R3 |
| FR-019, FR-021, FR-024 | View models only; dedicated page skeleton; `ShareApi` JSON only; no response caching | R2, R10, R22, R24 |
| FR-005, FR-049 | `Run.SHARE`; `SharePermissions.checkCanShare` refuses anonymous and SYSTEM | R7 |
| FR-004 | `SectionPolicy.grantable` shared by dialog, REST, CLI, extend, duplicate | R8 |
| FR-006, FR-007, FR-044, FR-047 | 256-bit id, stored hashed plus encrypted for the sharer; `ref` for everything else; resource root URL support | R4, R11, R20 |
| FR-010 to FR-012 | `LifetimePolicy`; `Run.keepLog` hook with two backstops; clamp on settings save | R18 |
| FR-013 to FR-015, FR-018 | Settings, job property, `SharingRestriction`, listeners for delete/rename, start-time check | R6, R9, R23 |
| FR-022, FR-023 | `AnnotatedLargeText` reuse; test-results extension point with junit bridge | R12, R13 |
| FR-026 to FR-029 | `RelatedBuildIndex` and reachability walk; eligibility per request; last-known sharer verdicts | R15 |
| FR-030 to FR-032 | Own artifact endpoint with ranges; `DownloadLedger` slots and coverage | R14 |
| FR-033 to FR-036 | `RerunSection`, parameter whitelist by exact definition type, `SharedLinkCause`, narrow crumb exclusion | R16 |
| FR-037 to FR-043 | `WebhookDestinationPolicy`, manual redirects, bounded plain-text response, mail extension point, secrets, retries | R17 |
| FR-001 to FR-003, FR-008, FR-009, FR-045, FR-046 | `ShareRunAction`, dialog bundle, job tab, management link, CLI command, one `ShareLinkService` | R19, R24 |
| FR-048 | `SharedBuildLinksTelemetry` with aggregate counters | R21 |

### Suggested build order (input for `/speckit-tasks`)

1. Foundation: availability flag, settings, `Run.SHARE`, link record and store, service, gate, root action with fixed pages, listeners. (Blocks everything.)
2. User Story 1 (P1): create from the build page and REST, holder page with Summary and Console, `api/json`, route-matrix isolation tests.
3. User Story 2 (P1): revoke, extend, expiry, kept builds, job/folder/controller switches, link lists, admin page.
4. User Story 3 (P2): artifacts endpoint and download ledger.
5. User Story 4 (P2): related builds.
6. User Story 5 (P3): run again.
7. User Story 6 (P3): delivery.
8. User Story 7 (P3): CLI and Share again. Tests section and telemetry can follow story 1 at any point.

## Decisions that differ from, or add to, the spec and PRD

These were taken without anyone to confirm them and should be reviewed.

1. **An abandoned partial download keeps its slot** (R14). A resumed download costs one, as required, but one that is started and never finished also costs one. The spec allows this ("the cap takes precedence"); the PRD's count-at-completion rule cannot be made safe.
2. **Removing the Job/Read implication of Run/Share is a start-up system property**, not a checkbox (R7), because permission implication is fixed when the permission is created.
3. **The folder switch is provided by core for any item group** through a sidecar file and a new extension point (R9), since folders are not a core type.
4. **Tests and email rely on bundled bridges** to the junit and Mailer plugins behind new extension points (R13, R17). The plugin methods the bridges call must be verified during implementation.
5. **Built-in chat hosts** are `hooks.slack.com`, `*.webhook.office.com`, `chat.googleapis.com`, `*.cloud.mattermost.com` (R17); to be verified against vendor documentation. Other hosts need the administrator's allow list.
6. **Email recipients are capped at 20 per link** (R17).
7. **Revoked and expired links answer 410 for 30 days, then 404** (R5), so tombstones do not accumulate for ever.
8. **Related-build walks are bounded** to 10 hops and 200 builds, and a downstream build is listed once the background index has found it (R15); until then it is absent, never wrongly shown.
9. **Only exact string and choice parameter definitions are editable** in Run again; text and other subclasses keep the shared build's value (R16).
10. **Version targets in the spec (2.545 / 2.552) are behind this checkout (2.591)**; API is marked `@since TODO` (R23).

## Open risks

- **Run again has no rate limit.** A link with Re-run lets anyone holding it queue builds until it expires. The spec leaves this to reviewers; the design leaves room for a per-link throttle in `RerunSection` but does not add one.
- **Kept-build links never expire** and may include Artifacts and Re-run (FR-012). They depend entirely on revocation. The spec notes reviewers may prefer a long finite cap.
- **Resource domain origin sharing** (R11): link pages on the resource root URL share an origin with untrusted build files Jenkins serves there. No path was found from that to a link id, but it deserves a security review; the alternative contradicts FR-006.
- **Send test has no throttle.** Destinations are restricted, so the exposure is repeated posts to an allowed chat host by a user who can already create links.
- **External plugin APIs** used by the junit and Mailer bridges are outside this repository (marked VERIFY in research).
- **SC-009** (adoption, time to view, support tickets) is measured after release and is not verifiable by this implementation.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations: the constitution defines no gates, and the working gates above all pass.
