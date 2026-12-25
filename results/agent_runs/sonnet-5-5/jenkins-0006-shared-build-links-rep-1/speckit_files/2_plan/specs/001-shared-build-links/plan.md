# Implementation Plan: Shared Build Links

**Branch**: `001-shared-build-links` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-shared-build-links/spec.md`

## Summary

Let users who can see a build create an expiring, revocable, bearer-secret link that exposes that one build (summary plus the chosen Console / Tests / Artifacts / Related builds / Re-run sections) to people without a Jenkins account. The work is implemented inside Jenkins core as a new package `jenkins.sharedlinks`. Its pieces are:

- An `UnprotectedRootAction` at `/share/` that serves holders under `ACL.SYSTEM` and never as the sharer. Every request passes one gate: the link exists, is not revoked, is not expired, the feature is on, the job and its folders allow sharing, and the section is included.
- A link store that holds only the SHA-256 of each secret id. Each build's links live in a file in its build directory, and a small controller-level index maps id hash to job and build.
- Holder pages built as Jelly views on a minimal layout, with a CSP, `no-store` and `noindex`, and `Referrer-Policy: no-referrer`.
- An artifact streamer that counts downloads by byte-range coverage and enforces a byte budget.
- Related-build resolution through `Cause.UpstreamCause`, bounded and cycle-safe.
- A rerun path that goes through the normal queue with a new `SharedLinkCause`.
- Delivery through the Mailer plugin or chat webhooks, with an SSRF-safe HTTP client, retries and a recent-destinations list.
- Management UIs: a build link list, a job "Shared links" tab, and a Manage Jenkins page with settings.
- A REST endpoint, a CLI command, audit logging and telemetry.

## Technical Context

**Language/Version**: Java 17 (`core` module), Jelly/Stapler views, JavaScript (ES modules via webpack in `src/main/js`) and SCSS for the dialog. Messages are `.properties` files. The repo is at version `2.591`. The spec's "weekly 2.545 / LTS 2.552" targets are already behind the code base, so see research R12.

**Primary Dependencies**: Jenkins core APIs (Stapler `StaplerRequest2`/`StaplerResponse2`, `UnprotectedRootAction`, `ManagementLink`, `GlobalConfiguration`, `RunListener`, `ItemListener`, `Cause`, `TransientActionFactory`, `XmlFile`/`AtomicFileWriter`, `Timer`, `ProxyConfiguration`, `SystemProperties`, `Telemetry`, `ConfidentialStore`). The Mailer plugin is an optional runtime dependency that is detected reflectively. No new third-party libraries.

**Storage**: Files under `$JENKINS_HOME`, written with `XmlFile`/`AtomicFileWriter`.

- Per-build `<buildDir>/shared-links.xml` is the source of truth for that build's links.
- `$JENKINS_HOME/shared-build-links/index.xml` is a rebuildable index (id hash → job full name and build id).
- `$JENKINS_HOME/shared-build-links/settings.xml` holds the global settings, via `GlobalConfiguration`.
- Per-user recent destinations live in a `UserProperty`, stored as hashed or masked display values plus the encrypted URL (`Secret`).

**Testing**: JUnit 5 unit tests in `core/src/test`; `JenkinsRule` integration tests in `test/src/test/java/jenkins/sharedlinks` (the existing `jenkins/security` tests are the model). Jest/vitest for the dialog JS (`vitest.config.mjs`). Local webhook and HTTP servers are used in tests, with no external network.

**Target Platform**: Jenkins controller (Jetty 12 EE9 servlet container, Linux/Windows). Holder pages are plain server-rendered HTML that works in any browser.

**Project Type**: Java web application, a multi-module Maven build (`core`, `war`, `test`, `cli`) with a webpack front end.

**Performance Goals**: Holder page p95 < 1 s with 40 links on one finished build (SC-007). Concurrent builds slowed by < 2%. Reusable rendered content stays < 64 MB at p99 (SC-008).

**Constraints**:

- Access decisions are made fresh on every request.
- No holder request is ever evaluated as the sharer, needs a crumb or needs a session.
- Secret ids and webhook URLs never appear in logs or audit events.
- Console output is streamed and bounded, never loaded whole.
- Content reuse covers finished builds only, for at most 10 minutes (Guava/Caffeine-style cache with a weighted size cap).

**Scale/Scope**: Hundreds to low thousands of links per controller, with at most tens per build. Roughly 40 Java classes, about 15 Jelly views, a settings page, a CLI command and 8+ locale bundles.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It has no ratified principles, so there are no project-specific gates to violate. In its place the plan applies the spec's own non-negotiables and the repository's conventions (CONTRIBUTING.md, existing code style, `@Restricted(NoExternalUse.class)`, `@since TODO` markers, Jelly/i18n practice).

| Gate (derived) | Pre-design | Post-design |
|---|---|---|
| Spec G1 / FR-010: a link exposes only its build and permitted related builds | PASS (planned) | PASS: one `LinkGate` plus a related-chain membership check; negative tests in the matrix |
| FR-009: holder access never depends on the sharer's identity | PASS | PASS: holder requests run as `ACL.SYSTEM` behind the gate, and no `Run` page code is reused unguarded |
| Test coverage for security behaviour | PASS | PASS: quickstart and the test layout include a tamper/expansion matrix |
| No new Markdown outside Spec Kit docs, no secrets in logs | PASS | PASS: `ConfidentialKey`-free design, hash-only storage, log redaction tests |
| Conventions: Jelly, `Messages.properties`, `@Restricted`, `SystemProperties` | PASS | PASS |

No violations, so Complexity Tracking is empty. The constitution gap is recorded as a note, not a blocker.

## Project Structure

### Documentation (this feature)

```text
specs/001-shared-build-links/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── holder-http.md
│   ├── sharer-api.md
│   └── cli-and-events.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/sharedlinks/
├── SharedLink.java                  # persisted link (hash, label, sections, expiry, limits, counters, deliveries)
├── Section.java                     # enum CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN
├── SharedLinkStore.java             # per-build XML + index, lookup by id hash, locking, expiry sweep
├── SharedLinkSettings.java          # GlobalConfiguration: enabled, max days, sections, hosts, limits
├── SharedLinkProperty.java          # job/folder "Don't allow sharing" (OptionalJobProperty / folder-aware lookup)
├── LinkGate.java                    # the single access decision, returns Decision (OK / GONE / NOT_FOUND / LIMIT_USED)
├── SharedLinkService.java           # create / extend / duplicate / revoke with permission and validation rules
├── SharedLinkRootAction.java        # UnprotectedRootAction at /share/<id>/ (page, console, tests, json, rerun, related)
├── HolderResponse.java              # security headers, fresh-decision, JSON whitelisting
├── RelatedBuilds.java               # bounded, cycle-safe upstream/downstream resolution + visibility snapshot
├── ArtifactDownloads.java           # path confinement, Range handling, coverage/byte-budget accounting
├── PageCache.java                   # 10-minute weighted cache of finished-build rendered fragments
├── RerunSupport.java                # parameter edit rules, abuse limits, queueing as the queue authentication
├── SharedLinkCause.java             # Cause with label + sharer
├── BuildSharingActionFactory.java   # TransientActionFactory<Run>: Share entry + live-link list
├── JobSharedLinksAction.java        # "Shared links" tab for Job (Configure permission)
├── SharedLinksManagementLink.java   # Manage Jenkins → Shared Build Links (+ bulk revoke, settings)
├── SharedLinkLifecycle.java         # RunListener + ItemListener: delete, rename/move, finish→deliver, startup sweep
├── delivery/
│   ├── Destination.java, DeliveryRecord.java, DeliveryService.java
│   ├── EmailSender.java             # reflective Mailer use
│   ├── ChatCardFormatter.java       # Slack, Teams, Mattermost, Google Chat payloads
│   ├── SafeWebhookClient.java       # HTTPS-only, allowlist, resolved-IP checks, per-hop redirect re-validation, proxy, 30 s
│   └── RecentDestinations.java      # UserProperty (last 5, masked display)
├── SharedLinkAudit.java             # logging + audit event dispatch, non-secret reference
└── SharedLinkTelemetry.java         # (in jenkins/telemetry/impl) opt-in usage statistics
core/src/main/java/hudson/cli/CreateShareLinkCommand.java
core/src/main/java/hudson/model/Run.java        # add Run.SHARE permission
core/src/main/resources/jenkins/sharedlinks/    # Jelly views, Messages*.properties (8 locales), help files
src/main/js/pages/shared-links/                 # Share dialog, copy button, webhook test, 5 s console refresh
src/main/scss/pages/_shared-links.scss
test/src/test/java/jenkins/sharedlinks/         # Gate, Tamper, Related, Downloads, Rerun, Delivery, Lifecycle, Admin tests
core/src/test/java/jenkins/sharedlinks/         # unit tests (id, coverage accounting, URL validation, store)
```

**Structure Decision**: One cohesive package in `core` (it needs `Run`, `Queue`, `Cause`, root actions and permissions). Browser code goes in the existing `src/main/js` and `src/main/scss` trees. Integration tests go in the `test` module, following existing `jenkins/security` tests. A plugin is rejected (see research R1) because the feature needs a new core `Permission` and tight lifecycle hooks, and the PRD ties it to core release trains.

## Complexity Tracking

None. Constitution Check has no violations.
