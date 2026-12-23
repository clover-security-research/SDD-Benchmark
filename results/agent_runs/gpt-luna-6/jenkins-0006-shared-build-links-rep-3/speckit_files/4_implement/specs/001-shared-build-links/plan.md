# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

## Summary

Add first-party shared build links to Jenkins core. A build action creates and manages scoped links; a controller-level registry resolves high-entropy bearer tokens; and a narrow unauthenticated root action serves only the summary and sections authorized by the link. Global and job/folder policies are checked on every request. Core build, console, artifact, test-result, parameterized-build, mail, and Stapler APIs supply the selected features without forwarding the holder to existing ACL-protected build endpoints.

## Technical Context

**Language/Version**: Java, using the JDK baseline inherited from this Jenkins checkout's parent POM; JavaScript/SCSS for the existing UI build.

**Primary Dependencies**: Jenkins core APIs, Stapler, Jelly, XStream/`XmlFile`, `GlobalConfiguration`, `RunAction2`, `TransientActionFactory`, `RunListener`, `ItemListener`, `ArtifactManager`/`VirtualFile`, and existing frontend tooling. Do not add a runtime dependency for the core feature.

**Storage**: Controller registry and audit/delivery state under `JENKINS_HOME`, persisted through Jenkins XML persistence conventions with atomic saves; controller policy through `GlobalConfiguration`; per-job policy through a persisted job property. Link-to-build references use a stable build identifier and are updated for item moves/renames. Folder integrations contribute scope policy through an extension adapter so core does not depend on a particular folder plugin.

**Testing**: Jenkins core Java tests in `core/src/test/java` using the existing JUnit 5/Jenkins test harness; browser JavaScript tests in `src/test/js` with Vitest where interaction behavior needs coverage. No test commands were run for this planning step.

**Target Platform**: Jenkins controller, packaged in `jenkins.war`; holder pages are browser-accessible without a Jenkins account.

**Project Type**: Multi-module Java server application with a JavaScript/CSS/Jelly web UI; feature implementation belongs in the `core` module, with shared styles/scripts in the existing frontend source tree.

**Performance Goals**: O(1) token-index lookup; avoid scanning jobs/builds on recipient requests. Running console refresh uses the specified five-second interval. No numeric throughput or latency target is specified by the feature.

**Constraints**: Every public request must revalidate token state, expiry, controller/job/folder policy, and allowed section. Return the same unavailable response for unknown, expired, revoked, deleted-build, and disabled links. Do not grant ambient anonymous Jenkins permissions or call regular Run endpoints as anonymous. Encode all build-controlled text, limit responses to selected fields, prevent caching/referrer leakage, and stream artifacts through `VirtualFile` with path checks and Range support. Protect webhook delivery against unsafe outbound destinations and redirects. Preserve links when a creator account is removed. New-install and upgrade defaults differ as specified; this needs explicit configuration migration behavior.

**Scale/Scope**: One link grants access to one build, with optional links to currently related builds. Registry operations, view/download counters, and audits must be safe under concurrent controller requests. No link-volume or audit-retention target is supplied; the design must compact/expire records and avoid unbounded per-request writes where practical.

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template containing placeholder principle names and descriptions. It defines no ratified gates to evaluate. **Gate: pass with no applicable constitutional rules**; design constraints are taken from repository conventions and the feature's security requirements. The implementation stays in the existing core module, uses established Jenkins extension and persistence patterns, and needs no additional product module or runtime dependency.

**Post-design re-check**: Pass. The design preserves the single core module and existing Java/Jelly/frontend layout. Folder policy is provided by an extension seam rather than a dependency on an optional folder implementation. Public bearer-token access is isolated from normal Jenkins authorization and validated for each request.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── shared-build-links.md
└── tasks.md              # Phase 2; not created by this plan
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/share/
├── SharedBuildLink.java                 # Persisted link record and state
├── SharedBuildLinkManager.java           # Token index, persistence, audit and counters
├── SharedBuildSharingConfiguration.java  # Controller defaults and policy
├── SharedBuildLinksAction.java           # Authenticated build-level management/automation
├── SharedBuildLinkRootAction.java        # Token-validated public holder routes
├── SharedBuildLinkRunListener.java       # Completion, deletion and retention transitions
├── SharedBuildLinkItemListener.java      # Rename/move/delete association maintenance
├── SharedBuildLinkDelivery.java          # Mail/webhook delivery and durable retry state
└── SharedBuildFolderPolicy.java          # Folder-scope policy extension contract

core/src/main/resources/jenkins/share/
├── SharedBuildLinksAction/               # Share/manage dialogs and build link list
├── SharedBuildLinkRootAction/             # Holder page and section views
├── SharedBuildSharingConfiguration/      # Manage Jenkins settings
└── messages*.properties                  # Localized interface strings

src/main/js/                               # Share-flow browser behavior as appropriate
src/main/scss/pages/_shared-build-links.scss
core/src/test/java/jenkins/share/          # Core behavior and Stapler integration tests
src/test/js/shared-build-links.test.js     # Frontend behavior tests, if needed
```

**Structure Decision**: Implement the server feature in `core`, use the current run-page action and Jelly conventions, and place reusable frontend assets under the existing top-level `src` tree. The new public action is the only holder entry point; existing run routes remain ACL-protected.

## Complexity Tracking

No constitution violations identified; no additional project/module is proposed.
