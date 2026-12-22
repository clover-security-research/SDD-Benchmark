# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a Jenkins user share one build with people who have no account, through an unguessable link
that always expires: `<root or resource root URL>/share/<id>/`. The link shows a read-only Summary
plus the sections the sharer picked (Console, Tests, Artifacts with an optional download limit,
Related builds, Run again). Links can be revoked by the sharer, the job owner or an administrator.
They stop working immediately when sharing is turned off for the job, a folder or the controller.
They can be sent by chat webhook (core) or email (Mailer plugin), and created from the UI, REST or the
`create-share-link` CLI command.

Technical approach (details in [research.md](./research.md)): a new `jenkins.share` package in
`jenkins-core`. An `UnprotectedRootAction` at `/share` checks the link's validity on every request.
It then hands Stapler only allow-listed **view models**, built from build data read under a narrowly
scoped `ACL.SYSTEM2`, so nothing else on the controller is reachable. Links are persisted one XML
file per link with the id stored as a `Secret` and indexed by its SHA-256. Downloads are counted
atomically at start, with a 24-hour same-file resume window. Rendered content is cached per
*set of sections* behind the validity check. Related builds are recomputed from the upstream-cause
chain on every request and filtered by sharing policy and the sharer's read access. Run again queues
with a `ShareLinkCause` and normal queue authorization, after a strict origin check. Webhooks are
validated against internal destinations on every redirect hop. A new `Run/Share` permission is implied
by Job/Read. Plugin-owned concerns (test results, folders, email) are reached through new extension
points.

## Technical Context

**Language/Version**: Java (the release level set by the `jenkins-parent` POM used by this checkout, core `2.591-SNAPSHOT`); Jelly/Groovy views; JavaScript (ES modules bundled by webpack) and SCSS for the front end

**Primary Dependencies**: Stapler (web binding, `StaplerRequest2/Response2`), Spring Security (ACL, `ACL.as2`), XStream/`XmlFile` (persistence), Guava `Cache` (page cache, already a core dependency), `java.net.http.HttpClient` via `ProxyConfiguration` (webhooks), args4j (CLI), existing core infrastructure: `ResourceDomainConfiguration`/`ResourceDomainFilter`, `DirectoryBrowserSupport` CSP, `jenkins.security.csp`, `AnnotatedLargeText`, `MarkupFormatter`, `TransientActionFactory`, `jenkins.model.Tab`, `ManagementLink`, `GlobalConfiguration`, `CrumbExclusion`, `Telemetry`, `Listeners`

**Storage**: Files in `JENKINS_HOME`: `share-links/<ref>.xml` (one per link), `jenkins.share.ShareLinksConfiguration.xml`, job `config.xml` (job property), user `config.xml` (recent destinations). Secrets via `hudson.util.Secret`. No database.

**Testing**: JUnit 5 + Jenkins test harness (`@WithJenkins`/`JenkinsRule`, `@TestExtension`, `MockFolder`, `MockAuthorizationStrategy`, `JenkinsRule.WebClient`/HtmlUnit) in `test/`; plain JUnit 5 unit tests in `core/src/test`; Vitest for JS (`yarn test`); Spotless/SpotBugs/ESLint/Stylelint as in CI

**Target Platform**: Jenkins controller (Linux/Windows/macOS JVM, served by Winstone/Jetty); holders use any current browser or HTTP client

**Project Type**: Web application inside an existing monorepo (`core` library + `war` + `test` + `cli` + root front-end build)

**Performance Goals**: One finished build shared through 40 links, each polled every 30 s, serves repeat requests in < 1 s with no noticeable effect on builds (SC-007). Console refresh about every 5 s for running builds (FR-015). Creating a link in < 30 s and two clicks (SC-001).

**Constraints**: Page cache ≤ 64 MB at p99 (SC-007). Validity checked before every response, cached or not (FR-018). Webhook timeout 30 s, ≤ 5 redirect hops, response shown ≤ 2 KB (FR-043–FR-045). Related traversal bounded (depth 10, 100 builds) (FR-028). No session created for holders. Ids and webhook URLs are never logged (FR-058). Must work with and without a resource root URL. Must not require any plugin. JUnit/Folders/Mailer integration is through extension points.

**Scale/Scope**: Controllers with thousands of jobs and up to tens of thousands of live links. 8 user stories, 61 functional requirements. About 40 new Java classes, about 25 Jelly views, 1 JS page module. Touches `Run` (permission), `ResourceDomainFilter` (allow `/share/`). Dependent changes in JUnit, cloudbees-folder and Mailer plugins are tracked separately (research R4–R6).

All items that were NEEDS CLARIFICATION while drafting have been resolved in [research.md](./research.md): governing principles (R1), code placement (R2), target version (R3), where test results come from (R4), folders (R5), email (R6).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no principles. Per
research R1, the gates below come from the repository's written rules (`CONTRIBUTING.md`, `docs/`,
the PR template) and the spec's security goals.

| # | Gate | Pre-research | Post-design | Evidence |
|---|------|:---:|:---:|---|
| G-1 | **Follow existing structure and conventions**: core code in `core/src/main/java`, views next to classes in `core/src/main/resources`, functional tests in `test/`, front end in `src/main/js`, Spotless formatting, `@since TODO`, `@Restricted(NoExternalUse)` for internal API | PASS | PASS | Project Structure below; R2, R3 |
| G-2 | **No new third-party dependencies in core** | PASS | PASS | Uses only Guava, XStream, Stapler, JDK `HttpClient` (all present) |
| G-3 | **Core must not depend on plugins** | ⚠ (Tests, Folders, Mailer are plugins) | PASS | Extension points `ShareableSection`, `SharingPolicy`, `ShareLinkDeliveryChannel` (R4–R6, [contracts/extension-points.md](./contracts/extension-points.md)) |
| G-4 | **Security: nothing outside the link is reachable (G1)** | PASS | PASS | View models only. Allow-listed routes. Related set recomputed and membership-checked. Path traversal refused (R9, R11, R13) |
| G-5 | **Security: every link expires; revocation and policy changes are immediate (G2/G3)** | PASS | PASS | `expiresAt` non-null invariant. Clamp on max change. Guard before cache. `no-store` (data-model §1, R12) |
| G-6 | **Security: CSRF/authentication on every mutating endpoint**; the only crumb exclusion is `/share/<id>/rerun`, which has an origin check | PASS | PASS | [contracts/management-rest.md](./contracts/management-rest.md), R14 |
| G-7 | **Security: user content cannot script the main origin; SSRF-safe outbound requests** | PASS | PASS | Resource domain / CSP / attachment disposition (R10). Per-hop destination validation and IP pinning (R15) |
| G-8 | **Secrets protected at rest and out of logs** (ids, webhook URLs) | PASS | PASS | `Secret` storage, `ref` in logs/events (R7, R16, R21) |
| G-9 | **Backward compatibility**: no behaviour change for upgraded controllers until enabled; no existing API changed | PASS | PASS | Off by default on upgrade (R3). Only additions (`Run.SHARE`, `ResourceDomainFilter` allow-list entry) |
| G-10 | **Tests accompany changes** (functional tests per story, unit tests for security-critical logic) | PASS | PASS | [quickstart.md](./quickstart.md) §1 test map |
| G-11 | **Localisable UI** (`Messages.properties`, Jelly `.properties`), accessibility of new UI follows existing components | PASS | PASS | R22. The dialog uses the existing `dialogs` component |
| G-12 | **Documented system properties and admin-facing changes** | PASS | PASS | [contracts/extension-points.md](./contracts/extension-points.md) "Other public API". Changelog/upgrade-guide entries go in the PR |

**Result**: PASS. G-3 was flagged before research and is resolved by design. There are no unjustified
violations, so Complexity Tracking lists only the intentional extra moving parts.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── holder-http.md
│   ├── management-rest.md
│   ├── cli.md
│   └── extension-points.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/hudson/model/
└── Run.java                                  # + public static final Permission SHARE (FR-054)

core/src/main/java/jenkins/security/
└── ResourceDomainFilter.java                 # allow "/share/" prefix on the resource domain (FR-004)

core/src/main/java/jenkins/share/
├── package-info.java
├── Section.java                              # enum CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN
├── ShareLink.java                            # persisted entity (data-model §1–4)
├── DownloadReservation.java, RerunRecord.java, DeliveryRecord.java
├── ShareLinkId.java                          # SecureRandom id, SHA-256 hash, ref (R7)
├── ShareLinkStore.java                       # in-memory index + per-link XmlFile persistence, purge (R8)
├── ShareLinkLifecycleListener.java           # RunListener/ItemListener: delete, rename/move, onFinalized delivery (R8, R15)
├── ShareLinkPurgeWork.java                   # PeriodicWork
├── ShareLinkService.java                     # create / extend / shareAgain / revoke: single rule set for UI, REST, CLI
├── ShareLinkGuard.java                       # validity + section checks, 404 vs 410 (FR-017/018)
├── ShareLinksConfiguration.java              # GlobalConfiguration @Symbol("shareLinks") (R18)
├── ShareLinksManagementLink.java             # Manage Jenkins → Shared Build Links (FR-050)
├── ShareLinksJobProperty.java                # "Don't allow sharing" on jobs (FR-056)
├── SharingPolicy.java                        # ExtensionPoint + ancestor walk (R5)
├── ShareableSection.java, ShareContext.java  # ExtensionPoint for plugin sections (Tests) (R4)
├── ShareAction.java, ShareActionFactory.java # Run action: dialog, create, list, per-link actions, sendTest (FR-001…008, 048)
├── JobShareLinksTab.java, JobShareLinksTabFactory.java  # job "Shared links" tab (FR-049)
├── ShareLinksRootAction.java                 # UnprotectedRootAction "/share" (R9)
├── ShareLinkView.java                        # holder Stapler object; console, artifact, related, rerun, api/json
├── SharedBuildSummary.java, SharedArtifact.java, RelatedBuildRef.java, SharedRerunForm.java  # view models
├── SharePageCache.java                       # Guava cache keyed by section set (R12)
├── DownloadLedger.java                       # atomic reservation (R11)
├── RelatedBuildResolver.java                 # bounded cause-chain walk + filters (R13)
├── ShareLinkCause.java                       # Cause for Run again (FR-037)
├── ShareLinkCrumbExclusion.java              # only /share/<id>/rerun (R14)
├── HolderResponseHeaders.java                # no-store, nosniff, CSP, referrer, robots (R10)
├── ShareLinkDeliveryChannel.java, ShareLinkMessage.java, ShareLinkDeliveryQueue.java  # delivery + retries (R15)
├── ChatWebhookDeliveryChannel.java, WebhookPayloads.java, WebhookDestinationValidator.java  # SSRF-safe webhooks
├── ShareLinkRecentDestinations.java          # UserProperty, 5 Secret URLs (FR-046)
├── ShareLinkListener.java, ShareLinkEvent.java, LoggingShareLinkListener.java  # audit (FR-058/059)
└── CreateShareLinkCommand.java               # CLI create-share-link (FR-006)

core/src/main/java/jenkins/telemetry/impl/
└── ShareLinksTelemetry.java                  # FR-060

core/src/main/resources/hudson/model/Messages*.properties   # Run.SharePermission.Description
core/src/main/resources/jenkins/share/
├── Messages.properties (+ de, es, fr, it, ja, pt_BR, zh_CN, zh_TW)
├── ShareAction/{index,dialog,linkRow}.jelly (+ .properties)
├── JobShareLinksTab/index.jelly
├── ShareLinksManagementLink/index.jelly
├── ShareLinksConfiguration/config.jelly
├── ShareLinksJobProperty/config.jelly, help.html
├── ShareLinksRootAction/{notFound,gone}.jelly
├── ShareLinkView/{layout,index,summary,console,artifacts,related,rerun,downloadsUsed}.jelly
└── ShareLinkCause/description.jelly

src/main/js/pages/share-dialog/index.js      # dialog behaviour, recent destinations, send test, copy
src/main/js/pages/share-holder/index.js      # console polling (5 s), Run again submit + status polling
src/main/scss/pages/_share.scss              # + @use in src/main/scss/pages/_index.scss
webpack.config.js                            # + entries "pages/share-dialog", "pages/share-holder"

core/src/test/java/jenkins/share/
├── ShareLinkIdTest.java, WebhookDestinationValidatorTest.java
├── DownloadLedgerTest.java, ShareLinkGuardTest.java, WebhookPayloadsTest.java

test/src/test/java/jenkins/share/             # functional tests, see quickstart.md §1
test/src/test/java/jenkins/security/ResourceDomainTest.java   # + /share/ allowed, other paths still refused
src/main/js/pages/share-*/index.test.js       # Vitest
```

**Structure Decision**: Single feature package `jenkins.share` in the existing `core` module, following the
layout already used for `jenkins.run`/`jenkins.job` tabs and `jenkins.security` (Java next to its Jelly views
under the same package path in `core/src/main/resources`). Front-end code is added as new webpack entries
under `src/main/js/pages/`. Functional tests go in the `test` module, and pure logic tests in `core/src/test`.
Plugin integrations (JUnit test results, cloudbees-folder "don't allow sharing", Mailer email delivery) are
separate changes in those plugins against the extension points in
[contracts/extension-points.md](./contracts/extension-points.md). Core works without them: Tests is greyed
out, folders are not checked beyond core policies, and email is hidden.

## Phase summary

- **Phase 0 – Research**: [research.md](./research.md) (R1–R23). All unknowns resolved.
- **Phase 1 – Design**: [data-model.md](./data-model.md), [contracts/](./contracts/) (holder HTTP,
  management REST, CLI, extension points), [quickstart.md](./quickstart.md).
- **Suggested delivery slices** (input for `/speckit-tasks`, matching spec priorities):
  1. Foundation: permission, configuration, store, guard, root action, view models, layout, `ResourceDomainFilter` change.
  2. US1 + US2 (P1): create dialog/REST, Summary + Console, JSON, gone/not-found, revoke, extend, share again, lifecycle listeners, job property, cache.
  3. US3 + US4 (P2): build/job/admin lists, bulk revoke, settings clamp; artifacts and download ledger.
  4. US5, US6, US7, US8 (P3): related resolver; Run again; delivery and webhooks; CLI. Then telemetry, audit listener, translations.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The entries below record design elements that add moving parts, so reviewers can see why they exist.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Three new extension points (`ShareableSection`, `SharingPolicy`, `ShareLinkDeliveryChannel`) | Tests, folders and email live in plugins (G-3) | Reflection or optional dependencies are not used in core, and hard-wiring would break without the plugins |
| Serving content with `ACL.SYSTEM2` behind view models | Links must work regardless of the sharer's account (G4/FR-011) | Impersonating the sharer breaks when the account is removed. Anonymous ACL grants are far too broad |
| Section-keyed page cache with a pre-check guard | SC-007 load target without leaking sections or serving revoked content (FR-018/019) | HTTP/public caching serves after revocation. No cache misses the load target |
| Manual redirect following with IP pinning for webhooks | SSRF protection on every hop (FR-044, SC-008) | `Redirect.NORMAL` cannot validate hops. Hostname-only checks are open to DNS rebinding |
| Download reservations persisted synchronously | Strict limit across parallel/range requests and restarts (FR-032, SC-006) | Counting on completion is bypassable. Asynchronous persistence can lose counts on restart |
