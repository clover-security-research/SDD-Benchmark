# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Let a signed-in Jenkins user create an expiring link to exactly one build, choosing which parts of it (Console, Tests, Artifacts, Related builds, Re-run) a person without an account may see or use, with revocation, download caps, delivery by email or chat, and oversight for job owners and administrators.

Technical approach: a new core package `jenkins.sharing`. Holders are served by one `UnprotectedRootAction` at `/share/<id>/` that routes a closed set of paths itself and passes every request through a single access check before any build data is read; it never hands model objects to Stapler. Link records are stored one file per link under `$JENKINS_HOME/shared-build-links/`, keyed by the SHA-256 of a 256-bit random id, with a separate non-secret reference for lists, logs and audit events. Signed-in users manage links through an action on the build, a tab on the job/folder, a Manage Jenkins page, REST web methods and a CLI command, all calling one validation service that limits a link to what its creator may do personally. Details and rationale are in [research.md](./research.md).

## Technical Context

**Language/Version**: Java (the level this repository builds core with, 2.591-SNAPSHOT line); Jelly views; JavaScript (ES modules, webpack) and SCSS for the front end

**Primary Dependencies**: Jenkins core only — Stapler, XStream (`XmlFile`), args4j (CLI), `java.net.http` through `hudson.ProxyConfiguration`, `hudson.util.Secret`, `HMACConfidentialKey`. No new third-party dependency (Caffeine and HTML parsers are not available to core; see research R8, R11)

**Storage**: XML files under `$JENKINS_HOME`: `shared-build-links/<reference>.xml` per link, `jenkins.sharing.SharedBuildLinksConfiguration.xml`, `jenkins.sharing.SharingPolicy.xml`; per-user recent webhooks in the user's own record as a `UserProperty`

**Testing**: JUnit 5; unit tests in `core/src/test`, integration tests in `test/src/test` with `@WithJenkins`/`JenkinsRule`, `MockAuthorizationStrategy`, `MockFolder`; vitest for JavaScript helpers

**Target Platform**: Jenkins controller (any platform core supports); holder pages in current browsers without a session

**Project Type**: Feature inside an existing multi-module Maven web application (`core`, `war`, `test`, `cli`) with a webpack-built front end at the repository root

**Performance Goals**: SC-007 — 40 links to one finished build polled every 30 s leave build start times and signed-in page loads within 5% of baseline; access decisions never served from a cache

**Constraints**: link traffic memory under 64 MB (fragment cache budget 16 MiB by default); outbound chat posts time out after 30 s; no session, cookie or crumb for holders; no link id, webhook or email address in any log, list, audit event or statistic

**Scale/Scope**: thousands of live links per controller held in memory; about 45 new Java classes, 25 Jelly views, 3 webpack entries; 4 existing files touched (`Run.java`, `ResourceDomainFilter.java`, `webpack.config.js`, `hudson/cli/Messages.properties` plus `hudson/model/Messages.properties` for the permission text)

No item remains marked NEEDS CLARIFICATION; all were decided in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template: it contains placeholders only and therefore defines no principles and no gates. Nothing can be violated and nothing needs justification. The constitution was not edited as part of this step (that is `/speckit-constitution`'s job).

In its place the plan holds itself to this repository's own rules, taken from `CONTRIBUTING.md`, `.github/PULL_REQUEST_TEMPLATE.md` and the build configuration:

| Gate | Before research | After design |
|---|---|---|
| Uses existing languages, frameworks and module layout; no new third-party dependency | PASS | PASS |
| New code under `jenkins.*`; new public API marked `@since TODO`; everything else `@Restricted(NoExternalUse.class)` | PASS | PASS — public surface is limited to [contracts/extension-points.md](./contracts/extension-points.md) |
| Automated tests accompany the change (unit in `core`, integration in `test`) | PASS | PASS — research R19 |
| User-visible text is localisable (`Messages.properties`, per-view `.properties`); no hard-coded English in Jelly or JavaScript | PASS | PASS — FR-049 |
| Passes Spotless, SpotBugs, ESLint/Prettier, Stylelint as configured | PASS | PASS (verified at implementation) |
| Backward compatible: no existing URL, permission or extension point changes meaning | PASS | PASS — one additive change to `ResourceDomainFilter` |
| Security-sensitive change is reviewable: unauthenticated surface is one class with a closed route table | n/a | PASS — research R2 |

Result: no gate failures, before or after design.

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
│   ├── management-http.md
│   ├── cli.md
│   └── extension-points.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/
├── hudson/model/Run.java                          # + SHARE permission
├── hudson/cli/CreateShareLinkCommand.java         # new CLI command
├── jenkins/security/ResourceDomainFilter.java     # admit /share/ on the resource address
└── jenkins/sharing/
    ├── SharedBuildLinks.java                      # availability switch, facade
    ├── SharedBuildLinksConfiguration.java         # controller settings
    ├── SharingPolicy.java                         # per job/folder on-off
    ├── SharedLink.java, Section.java, LinkId.java # record, enum, id/hash/reference
    ├── SharedLinkStore.java                       # load, index, save, purge, listeners
    ├── SharePermissions.java                      # who may create/extend/revoke, per-section rules
    ├── SharedLinkService.java                     # create, extend, shareAgain, revoke (one code path for UI, REST, CLI)
    ├── SharedLinkCause.java
    ├── SharedLinkListener.java, SharedLinkEvent.java
    ├── SharedTestResultProvider.java, TestSummary.java
    ├── SharedBuildLinksTelemetry.java
    ├── holder/                                    # everything reachable without an identity
    │   ├── SharedLinkRootAction.java              # /share, closed route table
    │   ├── LinkAccess.java                        # the per-request check
    │   ├── SummaryModel.java, HolderMarkupFilter.java, ConsoleHandler.java
    │   ├── ArtifactDownloadHandler.java, DownloadLedger.java, CountedDownload.java, ByteRanges.java
    │   ├── RelatedScopeCalculator.java, RelatedBuildResolver.java
    │   ├── RerunHandler.java, RerunCrumbExclusion.java
    │   ├── HolderJson.java                        # fixed api/json document
    │   └── FragmentCache.java
    ├── delivery/
    │   ├── DeliveryRecord.java, DeliveryService.java   # immediate, when-finished, retries
    │   ├── ChatDestinationPolicy.java, ChatWebhookSender.java
    │   ├── SharedLinkMailSender.java, SharedLinkMessage.java
    │   └── RecentChatDestinationsProperty.java
    └── ui/
        ├── ShareRunAction.java (+ factory)        # build: Share entry, dialog, list, web methods
        ├── SharedLinksTab.java (+ factory)        # job tab
        ├── SharedLinksItemGroupAction.java (+ factory)  # folder page
        └── SharedBuildLinksManagementLink.java    # Manage Jenkins page

core/src/main/resources/
├── jenkins/sharing/Messages.properties            # and per-class view folders with .jelly/.properties/help-*.html
├── jenkins/sharing/holder/SharedLinkRootAction/   # index, console, related, rerun, gone, notFound, downloadsUsed
├── lib/layout/share-page.jelly                    # bare holder layout
└── hudson/cli/Messages.properties, hudson/model/Messages.properties   # + entries

src/main/js/pages/share/                           # holder.js (console refresh, run status), dialog.js, manage.js
src/main/scss/pages/_share.scss, share-holder.scss # holder stylesheet bundle
webpack.config.js                                  # + entries

core/src/test/java/jenkins/sharing/                # unit tests (ledger, ranges, policy, markup filter, ids, expiry)
test/src/test/java/jenkins/sharing/                # integration tests, one class per user story + HolderRouteConfinementTest
test/src/test/java/hudson/cli/CreateShareLinkCommandTest.java
src/main/js/pages/share/*.spec.js                  # vitest
```

**Structure Decision**: The feature is added inside the existing modules, following the repository's layout: Java and Jelly in `core`, integration tests in `test`, front-end sources at the repository root. All new server code sits in one package tree, `jenkins.sharing`, split so that everything reachable by a holder is in `jenkins.sharing.holder` and can be reviewed as a unit. No new Maven module.

## Design overview

Ordered so that each stage is usable and testable on its own; this is the order `/speckit-tasks` should follow.

1. **Foundation** — availability switch, configuration, `SharedLink` record and store, id/hash/reference, `Run.SHARE`, `SharePermissions`, `SharingPolicy`, listener/event types, lifecycle hooks (rename, delete, purge, expiry clamp).
2. **US1 Share and view** (P1) — `SharedLinkService.create`, `ShareRunAction` with dialog and list, REST create, CLI command; `SharedLinkRootAction`, `LinkAccess`, holder layout, Summary, Console (filtered, progressive), `api/json`, headers, resource-address support.
3. **US2 Expiry and revocation** (P1) — revoke by sharer/owner/administrator, job/folder/controller switches, lifetime maximum and clamping, 404 vs 410 behaviour.
4. **US3 Artifacts with a cap** (P2) — `ArtifactDownloadHandler`, range support, `DownloadLedger`.
5. **US4 Manage links** (P2) — job tab, folder page, Manage Jenkins page with filters and bulk revoke, extend, share again, section switches.
6. **US5 Related builds** (P2) — scope calculation, listing, reachability check, related pages, cause naming.
7. **US6 Run again** (P3) — confirmation form, crumb exclusion for the one path, parameter rules, run limits, `SharedLinkCause`, run status.
8. **US7 Delivery** (P3) — chat destination policy and sender, send test, mail extension point, send when finished, retries, recent webhooks.
9. **Cross-cutting** — Tests-section extension point, telemetry, help text, translations, load check.

Invariants every stage must keep (each has a dedicated test):

- A holder request reads build data only after `LinkAccess.resolve` succeeded for that route.
- The id exists in memory only during the create response and holder requests; it is persisted only as a hash, except the `Secret`-protected pending address of a "send when finished" delivery.
- Creation, extension and share-again go through `SharePermissions.validate` whatever the entry point.
- Cached fragments contain no link-specific data and are filtered per link on every response.
- No outbound request is made before `ChatDestinationPolicy.check` passes for that exact URI.

## Points for maintainer review

Decisions taken without anyone to ask, where a different answer would change the work (details in research.md):

1. **Tests section and email delivery need plugin-side work.** Core has no test-result model and no mailer, so both are extension points (R14, R15). Until the JUnit and Mailer plugins implement them — outside this repository — Tests cannot be selected and email is not offered on a real controller.
2. **Download cap and resumed downloads (R12).** Each byte position is delivered once per counted download, plus one repeat of the tail (default 4 MiB) of each interrupted response. No extra content can be obtained, but raw bytes sent can exceed one file length. A zero window makes it strict and makes resumed downloads sometimes cost two.
3. **Run/Share (R6).** "Held by default but restrictable" is implemented as a controller switch that turns the explicit permission check on, because an implied Jenkins permission cannot be withdrawn.
4. **Causes from plugins (R9)** are shown to holders as generic text.
5. **Related scope (R10)** is computed in the background with fixed bounds; the related list is empty for a short time after creation.
6. **Built-in Microsoft Teams webhook hosts (R14)** need checking against current vendor documentation.
7. **Per-job sharing switch (R7)** is stored in a core policy file rather than as a `JobProperty`, so it does not travel with a copied job.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The constitution defines no gates and the repository-rule gates above all pass.
