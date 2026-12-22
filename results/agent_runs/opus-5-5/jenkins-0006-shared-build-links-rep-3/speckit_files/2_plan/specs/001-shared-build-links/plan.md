# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a Jenkins user share a single build with someone who has no Jenkins account through an expiring, unguessable link. The link opens a read-only page with the build's Summary plus chosen sections (Console, Tests, Artifacts with optional download limits, Related builds, Run again), with optional delivery by email or chat webhook. Sharers, job owners and administrators manage the links, and every link can be revoked or suspended immediately.

Technical approach: a new core package `jenkins.share`.
- **Holder pages**: an `UnprotectedRootAction` (`/share/<id>/`) that validates the link on every request (404 for unknown ids, 410 for revoked, expired or disabled links) and renders narrow view models read under `ACL.SYSTEM2`. Holder Jelly views never receive `Run`/`Job` objects.
- **Storage**: links are stored one XML file per link, with the id encrypted as a `Secret`, looked up by its SHA-256 and logged only by a separate non-secret `ref`.
- **Creation**: a single `ShareLinkService` behind the build action dialog, the REST endpoints and the `create-share-link` CLI command.
- **Permissions**: a new `Run.SHARE` permission, plus a Global Security toggle for "Job/Read implies Share".
- **Downloads**: artifacts are served as sandboxed attachments with single-range support and atomic per-file download reservation (24 h resume window, 2× byte cap).
- **Run again**: crumb-exempt only at `/share/<id>/runAgain`, one in-flight build and 10 per day, editable String/Choice parameters only.
- **Webhook delivery**: restricted to HTTPS chat-service hosts plus an admin allow-list, no private addresses, no automatic redirects.
- **Related builds**: bounded upstream/downstream traversal, checked against the sharer's current Job/Read.

All decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Java 21 (repository baseline; JDK 21 or 25 per `CONTRIBUTING.md`), Jelly/Groovy views, JavaScript (ES modules bundled by webpack) and SCSS for the dialog and holder page.

**Primary Dependencies**: Jenkins core (Stapler web framework, XStream persistence, Spring Security via `hudson.security.ACL`, `jenkins.security.csp`, `ResourceDomainConfiguration`, `CrumbExclusion`, `ProxyConfiguration` HTTP client, `hudson.cli.CLICommand`/args4j, `jenkins.telemetry.Telemetry`). Guava `Cache` for the render cache (already a core dependency; Caffeine is banned in `core/pom.xml`). No new third-party libraries. Email delivery comes from the Mailer plugin through a new extension point (R16).

**Storage**: Files in `JENKINS_HOME`: `share-links/<ref>.xml` (one per link), `share-links/item-settings.xml` (job/folder disallow flags), `jenkins.share.ShareLinksConfiguration.xml`, `jenkins.share.ShareLinksSecurityConfiguration.xml`, and a `UserProperty` in each user's `config.xml` (recent webhook destinations). In-memory indexes are rebuilt at startup (R4).

**Testing**: JUnit 5. Unit tests in `core/src/test/java/jenkins/share/`. Integration tests with `@WithJenkins`/`JenkinsRule`, HtmlUnit `WebClient`, `MockAuthorizationStrategy` and `CLICommandInvoker` in `test/src/test/java/jenkins/share/`. Vitest for frontend JS. Spotless, Checkstyle, SpotBugs, ESLint/Prettier/Stylelint as wired in the Maven build (R22).

**Target Platform**: Jenkins controller (servlet container: Winstone/Jetty), any OS supported by Jenkins. Holder pages work in current evergreen browsers without JavaScript for static content. JavaScript is used only for live console refresh, Run-again progress and the Copy button.

**Project Type**: Web application, as a feature module inside the existing monolithic Jenkins core (`core/`, `war/` frontend build from `src/main/js`, `test/`).

**Performance Goals**: Holder page for a finished build served in under 2 s at p95 on a busy controller (SC-002). Link lookup is O(1) in memory. Validity check uses no disk I/O. Console is streamed, not buffered.

**Constraints**:
- 40 links × 30 s polling on one build adds ≤ 64 MB at p99 (SC-003). The render cache is capped at 32 MB by weight with a 30 s TTL, and the console is never cached.
- Revocation is effective on the next request, with 0 stale cache hits (SC-004).
- No address under a link exposes anything outside it (SC-005).
- Every link expires: max lifetime 1–180 days, kept builds ≤ 400 days.
- Download limit is never exceeded under concurrent or ranged requests.

**Scale/Scope**: Thousands of live links per controller (each a few KB on disk, < 2 KB in memory). Related-build graphs are capped at depth 10 and 100 builds. Admin list is paged 50 per page, and bulk revoke takes up to 500 refs per request. About 7 user stories, 53 functional requirements, an estimated 45–60 new Java classes, about 25 Jelly views, 2 JS bundles and 8 holder-page locales.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: no principles have been ratified, so it defines no gates. Without it, the plan is checked against the repository's own established rules (`CONTRIBUTING.md`, existing core conventions). These stand in as gates:

| Gate (source) | Status (pre-research) | Status (post-design) |
|---|---|---|
| Use the existing stack and structure; no new third-party libraries without need (CONTRIBUTING, core `pom.xml` banned deps) | PASS: Java/Stapler/Jelly/XStream/Guava only | PASS |
| Security: every new web endpoint has explicit permission checks, POSTs need `@RequirePOST` + crumb, and any CSRF exemption is narrow (core security practice) | PASS by design | PASS: only `/share/<id>/runAgain` is exempt (R12). Holder endpoints are deliberately unauthenticated and guarded by `ShareLinkValidator` (R6) |
| User-controlled content must not run in the Jenkins origin (resource domain / CSP practice) | PASS | PASS: attachments + `sandbox` CSP, resource domain allow-list narrowly extended (R7) |
| API hygiene: new public API documented `@since TODO`, internals `@Restricted(NoExternalUse.class)` | PASS | PASS: public surface listed in [contracts/java-extension-api.md](./contracts/java-extension-api.md) |
| Compatibility: off by default on upgrade, no change to existing permissions' semantics, data stored outside `config.xml` of jobs | PASS | PASS (R5, R17, R11 note) |
| Tests: automated tests for every behaviour change (JenkinsRule integration tests for web/security behaviour) | PASS | PASS: one test class per user story plus security probe suite (R22) |
| Localization through `Messages.properties`/view `.properties` | PASS | PASS (R21) |

No violations. Complexity Tracking is not needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── holder-endpoints.md
│   ├── sharer-rest-api.md
│   ├── cli.md
│   └── java-extension-api.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/hudson/model/Run.java                  # + Run.SHARE permission
core/src/main/java/hudson/model/Messages.properties       # + Run_SharePermission_Description
core/src/main/java/jenkins/security/ResourceDomainFilter.java   # allow /share/ + static assets on resource domain (R7)
core/src/main/java/jenkins/share/
├── ShareLinks.java                         # isEnabled, canShare, checkCanShare, isSharingAllowed, URL building
├── ShareLink.java, Section.java, CountedDownload.java, RevocationInfo.java, RerunState.java, Delivery.java
├── ShareLinkStore.java                     # load/save/index, janitor, rename/delete listeners
├── ShareLinkService.java, ShareLinkRequest.java   # create/extend/revoke/validation (UI, REST, CLI)
├── ShareLinkValidator.java                 # 404/410/section checks (R6)
├── ShareLinksConfiguration.java            # GlobalConfiguration (R17)
├── ShareLinksSecurityConfiguration.java    # jobReadImpliesShare (R5)
├── ShareLinkItemSettings.java              # job/folder disallow (R11)
├── ShareLinkCause.java
├── ShareLinkListener.java, ShareLinkEvent.java, ShareLinkSettingsEvent.java   # audit extension point
├── SharingPolicy.java, RelatedBuildsProvider.java
├── ShareLinkTelemetry.java
├── holder/                                 # unauthenticated side
│   ├── ShareRootAction.java                # UnprotectedRootAction "share"
│   ├── ShareLinkView.java                  # per-request object, headers, api/json
│   ├── ShareConsoleSection.java, InternalLinkStrippingWriter.java
│   ├── ShareTestsSection.java
│   ├── ShareArtifactServer.java, RangeRequest.java, CappedOutputStream.java
│   ├── RelatedBuildsResolver.java, RelatedDispatcher.java, ShareLinkDescendantRecorder.java
│   ├── RunAgain.java, ShareRunAgainCrumbExclusion.java
│   ├── ShareRenderCache.java
│   └── model/ SharedBuildModel.java, ShareArtifactModel.java, RelatedBuildModel.java, ShareTestsModel.java, RunAgainModel.java
├── manage/                                 # authenticated side
│   ├── ShareLinksRunAction.java, ShareLinksRunActionFactory.java   # build: dialog, list, REST
│   ├── ShareLinksItemAction.java, ShareLinksItemActionFactory.java # job/folder tab
│   └── ShareLinksManagementLink.java       # Manage Jenkins page + admin list
├── delivery/
│   ├── ShareLinkDeliveryMethod.java, ShareLinkMessage.java, DeliveryResult.java
│   ├── ChatWebhookDelivery.java, ChatService.java, WebhookTarget.java, AddressClassifier.java
│   ├── DeliveryRateLimiter.java, ShareLinkDeliveryRunListener.java
│   └── ShareLinkRecentDestinations.java    # UserProperty
├── ShareKeepLogListener.java               # SaveableListener (FR-047)
└── cli/CreateShareLinkCommand.java
core/src/main/resources/jenkins/share/
├── Messages.properties (+ _de, _es, _fr, _it, _ja, _ko, _pt_BR, _zh_TW for holder strings)
├── holder/ShareLinkView/{index,layout,gone,console,tests,testCase,artifacts,related,runAgain}.jelly (+ .properties per locale)
├── manage/ShareLinksRunAction/{dialog,summary,list}.jelly
├── manage/ShareLinksItemAction/index.jelly
├── manage/ShareLinksManagementLink/index.jelly
├── ShareLinksConfiguration/config.jelly, ShareLinksSecurityConfiguration/config.jelly (+ help-*.html)
└── cli/CreateShareLinkCommand/help.properties
src/main/js/pages/share/
├── dialog.js            # share dialog: section greying, copy, send test (plain-text render), recent destinations
├── holder.js            # console polling (5 s), Run-again status polling
└── manage.js            # bulk select/revoke
src/main/scss/pages/_share.scss
webpack.config.js        # + entries "pages/share/dialog", "pages/share/holder", "pages/share/manage"
core/src/test/java/jenkins/share/              # unit tests (R22)
test/src/test/java/jenkins/share/              # JenkinsRule integration tests, one class per user story + ShareLinkSecurityTest
```

**Structure Decision**: The feature is part of Jenkins core and follows the repository's existing layout. Java is in `core/src/main/java/jenkins/share` (with `holder`, `manage`, `delivery` and `cli` sub-packages separating unauthenticated, authenticated, outbound and CLI code). Views and translations are in `core/src/main/resources/jenkins/share` next to their classes, frontend code is in `src/main/js/pages/share` and is registered in `webpack.config.js`, styles are in `src/main/scss`, unit tests are in `core/src/test`, and integration tests are in `test/src/test`. The only edits to existing files are `Run.java` (permission), `ResourceDomainFilter.java` (allow-list), `hudson/model/Messages*.properties`, `webpack.config.js` and the SCSS index.

## Phase 0: Research (complete)

All Technical Context items were resolvable from the codebase. There are no `NEEDS CLARIFICATION` markers. The 22 decisions in [research.md](./research.md) cover: placement (R1), unauthenticated serving (R2), id/ref/secret storage (R3), persistence (R4), permission model (R5), per-request validity (R6), resource domain (R7), headers (R8), downloads (R9), console/tests (R10), job/folder switch (R11), Run again (R12), caching (R13), related builds (R14), webhooks/SSRF (R15), email via Mailer (R16), settings/defaults/lifetimes (R17), creation API (R18), management lists (R19), audit/telemetry (R20), localization (R21) and testing (R22).

Decisions made in place of stakeholder answers (also listed in research.md):
- The spec's target versions (2.545/2.552) predate the repo's `2.591-SNAPSHOT`. The plan uses `@since TODO` and targets the next weekly.
- FR-002's "removable implication" is a Global Security setting because `Permission.impliedBy` is static (R5).
- Folder-level "Don't allow sharing" is a core-owned store, because core has no folder-property API (R11).
- Email is a `ShareLinkDeliveryMethod` that the Mailer plugin implements. Core only defines the contract (R16).
- Downstream discovery for Pipeline `build`-step children that ran before the link was created depends on a `RelatedBuildsProvider` (known limitation, R14).
- Console annotator links to internal pages are rendered as plain text to meet FR-010 (R10).
- Only one byte range per request is supported for shared artifact downloads (R9).

## Phase 1: Design & Contracts (complete)

- [data-model.md](./data-model.md): entities, fields, validation, state transitions, view models, extension points.
- [contracts/holder-endpoints.md](./contracts/holder-endpoints.md): unauthenticated URL space, status codes, headers, `api/json` schema, download and Run-again rules.
- [contracts/sharer-rest-api.md](./contracts/sharer-rest-api.md): build, job/folder and admin endpoints, request/response bodies, permissions.
- [contracts/cli.md](./contracts/cli.md): `create-share-link` syntax and exit codes.
- [contracts/java-extension-api.md](./contracts/java-extension-api.md): `Run.SHARE`, `ShareLinks` helpers, extension points, `ShareLinkCause`, system property.
- [quickstart.md](./quickstart.md): build/test commands and manual end-to-end scenarios S1–S7.

### Requirement → design traceability (summary)

| Requirements | Design element |
|---|---|
| FR-001 – FR-009 | `ShareLinksRunAction`, `ShareLinkService`, `CreateShareLinkCommand`, `Run.SHARE`, `ShareLinksSecurityConfiguration` (R5, R18) |
| FR-010 – FR-019 | `ShareRootAction`, `ShareLinkView`, `ShareLinkValidator`, view models, `InternalLinkStrippingWriter`, `ResourceDomainFilter` change (R2, R6 – R8, R10) |
| FR-020 – FR-023 | `RelatedBuildsResolver`, `RelatedDispatcher`, `ShareLinkDescendantRecorder`, `RelatedBuildsProvider` (R14) |
| FR-024 – FR-027 | `ShareArtifactServer`, `CountedDownload`, `CappedOutputStream` (R9) |
| FR-028 – FR-033 | `RunAgain`, `ShareRunAgainCrumbExclusion`, `ShareLinkCause`, `RerunState` (R12) |
| FR-034 – FR-039 | `ShareLinkDeliveryMethod`, `ChatWebhookDelivery`, `WebhookTarget`, `AddressClassifier`, `DeliveryRateLimiter`, `ShareLinkDeliveryRunListener`, `ShareLinkRecentDestinations` (R15, R16) |
| FR-040 – FR-044 | `ShareLinksRunAction` list, `ShareLinksItemAction`, `ShareLinksManagementLink`, `ShareLinkItemSettings` (R11, R19) |
| FR-045 – FR-049 | `ShareLinksConfiguration`, `ShareKeepLogListener`, `ShareLinkStore` listeners, system property (R17, R4) |
| FR-050 – FR-053 | `jenkins.share` logger, `ShareLinkListener`, `ShareLinkTelemetry`, locales (R20, R21) |
| SC-002 – SC-005 | In-memory index, `ShareRenderCache` keyed by section set, validator-before-cache, `ShareLinkSecurityTest` (R13, R22) |

### Post-design Constitution Check

Re-evaluated after Phase 1 (see table above, "post-design" column): all gates pass, with no new dependencies, no broad CSRF exemptions and no unchecked endpoints. The planned unauthenticated surface is enumerated in full in the holder contract.

## Complexity Tracking

No constitution or convention violations require justification.
