# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

## Summary

Add expiring, revocable, capability-style links that let anonymous holders view one build (Summary plus chosen Console, Tests, Artifacts, Related builds, Re-run) without a Jenkins account. The implementation lives in Jenkins core as a new package `jenkins.model.sharedlinks`, following existing patterns:

- an `UnprotectedRootAction` (like `ResourceDomainRootAction`) serves holder requests and decides access only from the link's own state (FR-016/017);
- a new `Run/Share` permission is implied by `Job/Read` (FR-046);
- links are persisted as XML under `$JENKINS_HOME/shared-links/` via `XmlFile`/`Saveable`, with a `Run`/`Item` listener to cascade deletes;
- admin settings are a `GlobalConfiguration` with a Manage Jenkins link;
- REST uses Stapler `@RequirePOST` `do*` methods and the CLI uses a `CLICommand` extension;
- delivery (email via Mailer, chat via webhooks) uses `ProxyConfiguration` with SSRF validation;
- holder pages are Jelly views.

Detailed decisions are in [research.md](research.md).

## Technical Context

**Language/Version**: Java 17 (core `pom.xml`), Jelly/Stapler views, vanilla JS/SCSS in `src/main` (webpack) for the dialog

**Primary Dependencies**: Stapler (Jakarta EE 9 `StaplerRequest2`), Jenkins core (`Run`, `Cause`, `ParametersAction`, `ProxyConfiguration`, `Telemetry`/`UsageStatistics`, `ResourceDomain*`), optional Mailer plugin via reflection/`ExtensionPoint`; no new third-party libraries

**Storage**: One XML file per link in `$JENKINS_HOME/shared-links/<shortRef>.xml` (id stored as a hash, see data-model); global settings in `jenkins.model.sharedlinks.SharedLinkConfiguration.xml`; per-job/folder "sharing off" flag as a `JobProperty`/`FolderProperty`-style opt-out stored in item `config.xml`; recent webhooks per user as a `UserProperty` (encrypted `Secret`)

**Testing**: JUnit 5 + `JenkinsRule` in `test/src/test/java/jenkins/model/sharedlinks/`; unit tests in `core/src/test/java/...`; CLI tests like `hudson/cli/BuildCommandTest`; Jest/Vitest for dialog JS where applicable

**Target Platform**: Jenkins controller (Linux/Windows servlet container), modern browsers

**Project Type**: Web application (Jenkins core, multi-module Maven: `core`, `cli`, `test`, `war`)

**Performance Goals**: 40 links to one finished build polled every 30s add no measurable build slowdown; rendered-content cache ≤ 64 MB p99, 10-minute TTL (SC-007, FR-047)

**Constraints**: Revocation/expiry/sharing-off effective on the next request even for cached content (cache holds rendered bodies only; the gate runs before every cache read); id ≥ 256 bits; no secrets (id, webhook) in logs; holder pages leak no navigable links; flag-gated before GA (FR-051); SSRF-safe webhooks

**Scale/Scope**: Hundreds to low thousands of links per controller; ~9 user stories, 51 functional requirements

No NEEDS CLARIFICATION items remain.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template (no ratified principles), so there are no project-specific gates. In its place the plan applies the repository's own conventions (CONTRIBUTING.md and existing code): changes stay in existing modules; new classes use `@Restricted(NoExternalUse)` unless meant as API; permissions via `Permission`/`PermissionGroup`; i18n via `Messages.properties`/Jelly properties; tests with `JenkinsRule`; `@since TODO` tags for new public API.

**Pre-research gate**: PASS (no violations).
**Post-design gate**: PASS. Complexity (a new package, a persisted entity, an anonymous endpoint) is required by the spec and is recorded below.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── holder-endpoints.md
│   ├── management-api.md
│   └── cli-and-pipeline.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── jenkins/model/sharedlinks/
│   ├── SharedLink.java                 # entity (XML persisted)
│   ├── SharedLinkStore.java            # load/save/index, expiry cut-down, cascade deletes
│   ├── SharedLinkConfiguration.java    # GlobalConfiguration: enabled, max days, sections, allowed hosts
│   ├── Section.java                    # enum CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN
│   ├── SharedLinkRootAction.java       # UnprotectedRootAction at /shared/<id>/...
│   ├── SharedLinkAccess.java           # single gate: live/gone/not-found decision
│   ├── SharedBuildView.java            # holder-facing view model (summary, sections, JSON)
│   ├── RelatedBuilds.java              # upstream/downstream walk + reachability check
│   ├── ArtifactDownloads.java          # range-aware counting, atomic limit
│   ├── RerunHandler.java               # parameter edit/validate, queue, one-waiting rule
│   ├── SharedLinkCause.java            # Cause "Started through shared link ..."
│   ├── RenderCache.java                # 10-min, 64 MB bounded cache keyed by content-affecting fields
│   ├── SharingDisabledProperty.java    # per-job/folder opt-out
│   ├── SharedLinkLifecycle.java        # ItemListener/RunListener: delete cascade, finish-delivery
│   ├── ShareAction.java                # build-page Action: dialog, create/extend/again/revoke, list
│   ├── ShareLinksJobAction.java        # job "Shared links" tab (Job/Configure)
│   ├── ManageSharedLinks.java          # Manage Jenkins page, filters, bulk revoke
│   ├── delivery/
│   │   ├── Deliverer.java              # ExtensionPoint: email, chat
│   │   ├── WebhookValidator.java       # https + SSRF check incl. redirects
│   │   ├── ChatWebhookDeliverer.java   # Slack/Teams/Mattermost/Google Chat cards via ProxyConfiguration
│   │   ├── MailDeliverer.java          # only when Mailer is present
│   │   ├── DeliveryRetry.java          # 1/5/15 min retries
│   │   └── RecentWebhooksProperty.java # per-user UserProperty (Secret)
│   └── SharedLinkTelemetry.java        # anonymous usage counts
├── hudson/model/Run.java               # add Run.SHARE permission (Run/Share, implied by Item.READ)
└── hudson/cli/ShareBuildCommand.java   # CLI "share-build"

core/src/main/resources/
├── jenkins/model/sharedlinks/          # Jelly: holder page, related page, dialog, lists, Messages.properties
├── hudson/model/Run/                   # Messages: Run.SharePermission.Description
└── jenkins/model/Jenkins/manage.jelly  # entry via ManagementLink in ManageSharedLinks

src/main/js/ and src/main/scss/         # dialog behaviour/styles (webpack), if not served inline

core/src/test/java/jenkins/model/sharedlinks/    # unit tests (validator, cache, range counting)
test/src/test/java/jenkins/model/sharedlinks/    # JenkinsRule integration/security tests
test/src/test/java/hudson/cli/ShareBuildCommandTest.java
```

**Structure Decision**: Keep everything inside the existing `core` module (plus `test` for harness tests), in one new package so the feature is removable and reviewable. `Run.java` is touched only for the permission. The holder endpoint is a root action, matching how `ResourceDomainRootAction` serves unauthenticated content, and it is added to the CSP/crumb/anonymous exclusions the same way.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New anonymous root action | Holders have no account (FR-009, FR-016) | Granting anonymous read is the very thing the feature replaces |
| Per-link XML store instead of one list | Atomic revoke/limit updates; cheap load per link | A single file would make concurrent counter updates and revocation contend |
| Reachability check for related builds | Spec FR-024 / SC-002 | Serving any job/build address would break the one-build guarantee |
