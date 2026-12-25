# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams move jobs and folders between controllers as a single `.jbundle` file or over a one-time link between controllers, always through a preview, with in-place updates that keep build history, all-or-nothing apply, second-person approval for protected folders, and a per-item promotion history.

The technical approach is to add one package, `jenkins.promotion`, to Jenkins core that composes what core already does by hand rather than adding new ways to write items:

- **Create and update go through `createProjectFromXML` and `AbstractItem.updateByXml`**, run as the acting user, so every permission check, name rule, class filter and listener that applies to a by-hand change applies unchanged (spec goal G4, FR-011, FR-012). The feature adds its own checks before them and never bypasses them.
- **A bundle is a ZIP with a manifest and per-item digests.** Stored secrets are lifted out of the configurations into one AES-256-GCM sealed map, keyed from a passphrase (PBKDF2-HMAC-SHA256) for exported files or from an ephemeral ECDH exchange for pulls. Only users who may configure an item get its secrets; others get the same redacted configuration they see today.
- **Preview is computed without loading items** and is summarised by one digest over what would be written and what is there now. Apply and approval both require that digest, which is how "exactly what was previewed/reviewed" is enforced.
- **Controller-to-controller calls are signed, single-use `GET` reads** bound to source, operation, items, destination folder and a 5-minute window, answered only inside the scope an administrator accepted, with a signed response. No endpoint is exempted from CSRF protection.
- **Folder promotion settings live in a side-car file**, not in `config.xml`, so they cannot travel in a bundle or be overwritten by one.

Decisions and their alternatives are in [research.md](./research.md); entities in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation steps in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Java 21 (core is built and tested on JDK 21 and 25); Jelly for views; JavaScript (ES modules) and SCSS for the front end

**Primary Dependencies**: Jenkins core's own stack only — Stapler, XStream (`Items.XSTREAM2`, `XmlFile`), Spring Security ACLs, args4j CLI, `java.net.http` through `ProxyConfiguration`, JDK `javax.crypto`/`java.security`, `java.util.zip`. No new third-party dependency

**Storage**: Files under `$JENKINS_HOME` (XML through `XmlFile`, JSON manifests, staged `config.xml` files); layout in [data-model.md](./data-model.md)

**Testing**: JUnit 5; unit tests in `core/src/test/java`, integration tests in `test/src/test/java` with `@WithJenkins`/`JenkinsRule`, `MockAuthorizationStrategy`, and the `cloudbees-folder`, `credentials` and `instance-identity` test dependencies already declared in `test/pom.xml`; front end checked with `yarn lint`

**Target Platform**: Jenkins controller (the `war`), any OS the controller supports; modern browsers for the UI

**Project Type**: Feature inside an existing server application (core library + web UI + remote CLI)

**Performance Goals**: Promote one job over a link in under 2 minutes of user time (SC-001); export and import 500+ items in one operation without making the controller unresponsive (SC-010); preview of a 500-item bundle in seconds, since it parses XML without instantiating items

**Constraints**: No new powers beyond by-hand permissions (G4); no CSRF exemption; secrets and passphrases never in addresses, logs, staging or history in readable form; bundle limits 200 MB / 1 GB unpacked / 5,000 items by default; link requests valid 5 minutes and single-use; no remote content shown from link checks; usable when the controller runs in FIPS mode; one apply at a time per controller, without holding any Jenkins-wide lock

**Scale/Scope**: 58 functional requirements across 6 user stories; roughly 45 Java classes, 15 Jelly views, 5 CLI commands, 3 extension points, 1 front-end entry, 3 user documents

No item is left as NEEDS CLARIFICATION. Four decisions are flagged for review in [research.md](./research.md) (R2, R4, R10, R13).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it contains placeholder principle names and no ratified rules. There are therefore no constitutional gates to evaluate, and none is invented here. Establishing a constitution is a separate step (`/speckit-constitution`) and was not done as part of planning.

In its place, the plan is held to the repository's own conventions and to the specification's guiding rule. These are treated as gates:

| Gate | Source | Before research | After design |
|------|--------|-----------------|--------------|
| Promotion grants nothing a user could not do by hand | spec G4, SC-006, SC-007 | PASS | PASS — writes only through `createProjectFromXML`/`updateByXml` as the acting user; export uses `ExtendedReadRedaction`; previews and history gated by Item/ExtendedRead |
| No exemption from CSRF protection | spec FR-040 | PASS | PASS — no `CrumbExclusion`; all state changes are `POST`; link protocol is read-only `GET` |
| Secrets never exposed | spec FR-005, FR-006, FR-015, FR-024, FR-056 | PASS | PASS — sealed in bundles, controller-encrypted in staging and history, masked in every view, excluded from logs and events |
| Use the repository's languages, frameworks and layout | user instruction, `CONTRIBUTING.md` | PASS | PASS — Java in `core`, Jelly views, tests in `test`, JS in `src/main/js` |
| No new third-party dependencies in core | repository practice | PASS | PASS — JDK and existing core libraries only |
| New API marked `@since TODO`; internals `@Restricted` | repository practice | PASS | PASS — see [contracts/extension-points.md](./contracts/extension-points.md) |
| Code passes spotless, checkstyle, spotbugs, eslint/prettier | `CONTRIBUTING.md` | PASS | PASS — included in [quickstart.md](./quickstart.md) |
| User-visible text is localisable | repository practice | PASS | PASS — `Messages.properties` and per-view `.properties` |

No violations; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── bundle-format.md
│   ├── controller-link-protocol.md
│   ├── rest-api.md
│   ├── cli.md
│   └── extension-points.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── PromotionAction.java                 # `promotion` action on items; export, import, staged, sources, protect, history routes
├── PromotionRootAction.java             # same for the top level, plus `promotion/requests`
├── PromotionActionFactory.java          # TransientActionFactory<AbstractItem>
├── PromotionManagement.java             # ManagementLink: trusted controllers, pull records, statistics
├── PromotionConfiguration.java          # GlobalConfiguration: limits, retention, expiry, permitted addresses
├── PromotionStatistics.java             # persisted counters (FR-055)
├── PromotionListener.java               # extension point (FR-057)
├── BundleConfigFilter.java              # extension point: controller-local config elements
├── CredentialReferenceInspector.java    # extension point: credential ID warnings
├── FolderPromotionSettings.java         # side-car promotion.xml: sources, protected flag
├── PromotionCleanupWork.java            # AsyncPeriodicWork: staging retention, request expiry
├── bundle/
│   ├── BundleManifest.java, BundleItem.java
│   ├── BundleWriter.java                # export: walk items, redact or lift secrets, stream ZIP
│   ├── BundleReader.java                # limits, entry and path validation, manifest agreement
│   ├── SecretSealer.java                # PBKDF2 / ECDH-HKDF keys, AES-256-GCM seal and open
│   └── ConfigSecrets.java               # find, lift, restore and mask secret text nodes
├── imports/
│   ├── StagedImport.java, StagingStore.java
│   ├── PreviewBuilder.java, Preview.java, PreviewRow.java
│   ├── ConfigDiff.java                  # line diff with masked secrets
│   ├── ImportApplier.java               # ordered apply, journal, rollback
│   └── ApplyJournalRecovery.java        # @Initializer: roll back an interrupted apply
├── link/
│   ├── ControllerIdentity.java          # SHA-256 fingerprint over InstanceIdentityProvider.RSA
│   ├── IdentityProbe.java               # bounded, classified fetch of the identity document
│   ├── SourceLink.java                  # target-side link record
│   ├── TrustedController.java, LinkScope.java, TrustedControllerStore.java
│   ├── LinkEnvelope.java                # build, sign, verify request and response signatures
│   ├── LinkEndpoint.java                # UnprotectedRootAction `promotion-link`: identity, status, tree, bundle
│   ├── LinkClient.java                  # target side: signed calls, response verification
│   ├── ReplayGuard.java, RefusalLimiter.java
│   └── PullRecord.java, PullRecordStore.java
├── request/
│   ├── PromotionRequest.java, PromotionRequestStore.java
│   └── PromotionRequestService.java     # open, view-refresh, on-demand refresh, approve, expire
├── history/
│   ├── PromotionHistoryEntry.java, PromotionHistory.java
└── cli/
    ├── ExportBundleCommand.java, ImportBundleCommand.java, InspectBundleCommand.java
    ├── ListPromotionRequestsCommand.java, ApprovePromotionRequestCommand.java

core/src/main/resources/jenkins/promotion/
├── Messages.properties
├── PromotionAction/                     # index, import, preview, diff, sources, from, history *.jelly + .properties, help-*.html
├── PromotionRootAction/                 # requests list and request view
├── PromotionManagement/                 # index.jelly
└── PromotionConfiguration/              # config.jelly, help-*.html

core/src/test/java/jenkins/promotion/    # unit tests: bundle, sealing, envelope, diff, scope, probe

test/src/test/java/jenkins/promotion/    # integration tests, grouped by user story
├── BundleExportTest, BundleImportPreviewTest, BundleImportApplyTest, BundleSafetyTest
├── LinkSetupTest, LinkProtocolTest, PromoteFromTest, PromoteToTest
├── ProtectedFolderRequestTest, RequestApprovalTest
├── PromotionApiTest, PromotionCliTest, PromotionCsrfTest
├── PromotionHistoryTest, PromotionPermissionsTest, PromotionScaleTest

src/main/js/pages/promotion/             # source tree browser, preview row/diff toggles
├── index.js
└── index.scss
webpack.config.js                        # new entry `pages/promotion`

docs/promotion/                          # user documentation (FR-058), AsciiDoc
├── promoting-jobs-between-controllers.adoc
├── bundle-format.adoc
└── migrating-from-job-import-plugin.adoc
```

**Structure Decision**: The feature is a new package in the existing `core` module with views beside it in `core/src/main/resources`, following how core features such as `jenkins.security` and `jenkins.model.identity` are laid out; integration tests go in the existing `test` module because that is where the harness and the folder, credentials and identity test dependencies are; front-end code is a new webpack entry under `src/main/js/pages/`. No new Maven module is added. CLI commands sit in `jenkins.promotion.cli` and are registered by `@Extension` like those in `hudson.cli`.

## Delivery order

Each stage is independently testable and matches a user story in the spec; `/speckit-tasks` breaks them down.

| Stage | Story | Delivers | Depends on |
|-------|-------|----------|------------|
| 1 | — | Package skeleton, `PromotionConfiguration`, `FolderPromotionSettings`, `ControllerIdentity`, extension points | — |
| 2 | 1 (P1) | Bundle writer/reader with limits and sealing; export; staging; preview and diff; apply with journal and rollback; import pages | 1 |
| 3 | 2 (P2) | Identity endpoint and probe; source links; trusted controllers and scopes; signed protocol; browse and pull; pull records | 2 |
| 4 | 3 (P2) | Protected flag; requests, refresh, approval with digest; expiry task | 2 (3 for linked refresh) |
| 5 | 4 (P3) | **Promote to…** links and the confirmation landing page | 3 |
| 6 | 5 (P3) | One-call API option, JSON documents, CLI commands | 2, 4 |
| 7 | 6 (P3) | History entries and pages | 2, 4 |
| 8 | — | Statistics, listener events, logging review, user documentation, scale test | all |

Security-specific tests are written with the stage that introduces the surface, not at the end: bundle safety and permission equivalence with stage 2; refusal uniformity, replay, scope, tamper and probe-content checks with stage 3; requester-cannot-approve and reviewed-content checks with stage 4; cross-site checks with stage 5.

## Risks and open points

| Item | Effect | Handling |
|------|--------|----------|
| Core has no folder or credentials API (R2, R6, R10) | Folder-stored credentials and credential-ID warnings depend on element names and an adapter | Extension points defined in core; integration tests run against the real plugins; follow-up to move the adapter into the Credentials plugin |
| Controller identity comes from a detached module (R12) | Link features unavailable without it | Detected at run time; link UI hidden with an administrator message; bundles still work |
| PRD cipher parameters could not be compared (R4) | Constants may need to change | Parameters are data in the manifest, isolated in `SecretSealer` |
| With no address restriction, the link check can reveal whether an internal address answers (R13) | Limited information exposure permitted by FR-027 as written | Outcome and status only, throttled; question raised for the product owner about a safer default |
| `ItemListener` events fire for items created then removed by a rollback (R11) | Listeners may observe transient items | Documented; no listener contract change |
| Long synchronous apply for very large bundles (R11) | A slow request for the acting user | Measured by the scale test (SC-010); background apply is the fallback design |
| Twelve spec decisions depart from the PRD and were never confirmed | Product may reverse some | The plan follows the spec; each is isolated enough to change, but reverting any of departures 1–7 or 11 would reopen a security exposure and should not be done without review |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
