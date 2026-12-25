# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

## Summary

Teams export jobs and folders as one `.jbundle` file, import it through a preview, and promote directly between linked controllers. Protected folders need a second person's approval.

The feature is a new package, `jenkins.promotion`, in Jenkins core. Every import, whether uploaded, pulled or handed off, takes the same path:

```text
upload ─┐
pull ───┼─► validate ─► stage ─► preview ─┬─► apply (journalled) ─► history
handoff ┘                                 └─► request ─► approve ─► re-pull ─► apply
```

Four choices shape the design; [research.md](./research.md) has the reasons:

1. **Apply through Jenkins' own create and update methods, as the acting user.** Naming rules, item types, script controls and permissions are then enforced as they are by hand (R6).
2. **A journal on disk makes an apply all-or-nothing**, and unfinished ones are undone at startup before any job loads (R7).
3. **Folder promotion settings are kept outside `config.xml`**, so bundles cannot carry or change them (R2).
4. **Promote to… uses a one-time ticket, not a cross-site upload.** Jenkins' session cookies are not sent with cross-site POSTs, so the upload would arrive signed out. This also means no exception to request-forgery protection (R10).

## Technical Context

**Language/Version**: Java 21 (CI also runs 25); JavaScript (ES modules, webpack), SCSS, Jelly

**Primary Dependencies**: Existing only: Stapler, XStream2, Spring Security, args4j, json-lib, commons-fileupload2, JDK `java.util.zip`, `javax.crypto` and `java.net.http`. No new dependency

**Storage**: XML and JSON files under `$JENKINS_HOME`; layout in [data-model.md](./data-model.md#storage-layout)

**Testing**: JUnit 5 in `core/src/test`; `JenkinsRule` and `RealJenkinsExtension` in `test/`; Vitest in `src/test/js`

**Target Platform**: Jenkins controller on Linux, Windows and other supported systems

**Project Type**: Feature inside an existing Maven multi-module web application

**Performance Goals**: 312 jobs exported and imported in one operation while other pages respond; median promotion under 2 minutes including the user's time

**Constraints**: Bundles up to 200 MB by default, streamed through temporary files with one configuration in memory at a time; no feature flag; works without the Folder, Credentials and Instance Identity plugins (R1); no inline scripts (CSP); FIPS-approved algorithms

**Scale/Scope**: 47 functional requirements, 5 CLI commands, 4 extension points, about 8 pages

No open clarifications remain. Facts about external plugins that must be confirmed in code are marked **[verify]** in the research.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The gates below are taken from `CONTRIBUTING.md`, the build configuration and existing code. They should be replaced if a constitution is adopted.

| Gate | Before research | After design |
|---|---|---|
| Existing stack, no new dependency | Pass | Pass |
| Core does not depend on plugins | Pass | Pass: extension points and one reflective bridge (R9) |
| POST with `@RequirePOST`, permission checked in the method, not only in the view | Pass | Pass: [http-api.md](./contracts/http-api.md) |
| New public API is minimal, `@since TODO`; the rest is `@Restricted` | Pass | Pass: [extension-points.md](./contracts/extension-points.md) |
| User text in `Messages.properties` and Jelly properties | Pass | Pass |
| Spotless, Checkstyle, SpotBugs, ESLint, Prettier and Stylelint clean | Pass | Pass, enforced by the build |
| Automated tests for changed behaviour | Pass | Pass: see Testing |

No violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-job-bundle-promotion/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── bundle-format.md
│   ├── http-api.md
│   ├── controller-protocol.md
│   ├── cli.md
│   └── extension-points.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── jenkins/promotion/
│   ├── PromotionConfiguration, PromotionStatistics, PromotionAuditLog
│   ├── PromotionListener, PromotionConfigFilter, CredentialAvailability, AccessControlElement
│   ├── ItemPromotionAction (+ TransientActionFactory), PromotionRootAction
│   ├── bundle/      BundleWriter, BundleReader, BundleManifest, SecretCipher, ConfigSecrets
│   ├── export/      BundleExporter
│   ├── imports/     ImportService, StagedImport, StagingStore, ImportPreview, PreviewBuilder,
│   │                PreviewView, ConfigDiff, ImportApplier, ApplyJournal, JournalRecovery,
│   │                AffectedItemsDispatcher
│   ├── link/        FolderPromotionSettings, SourceLink, TrustedControllers, PromotionLinksManagement,
│   │                ControllerIdentity, IdentityProbe, OutboundAddressPolicy, SignedProtocol,
│   │                NonceStore, SourceClient, SourceEndpoint, HandoffStore
│   ├── request/     PromotionRequest, PromotionRequestStore, ApprovalService
│   └── history/     PromotionHistory, PromotionHistoryEntry
├── hudson/cli/      ExportBundleCommand, ImportBundleCommand, ListPromotionRequestsCommand,
│                    ApprovePromotionRequestCommand, BundleInspectCommand
└── jenkins/telemetry/impl/   JobPromotion

core/src/main/resources/jenkins/promotion/   Jelly views, help files, Messages.properties
core/src/main/resources/hudson/cli/Messages.properties        command descriptions
src/main/js/pages/promotion/                 tree, preview and lazy diff
src/main/scss/pages/_promotion.scss
webpack.config.js                            entry "pages/promotion"
docs/promotion/                              three guides in AsciiDoc

core/src/test/java/jenkins/promotion/        unit tests
test/src/test/java/jenkins/promotion/        integration tests
test/src/test/java/hudson/cli/               CLI tests
src/test/js/promotion.test.js
```

**Structure Decision**: One package in the existing `core` module with a sub-package per concern, integration tests in `test`, and front-end sources in the root `src/main/js` and `src/main/scss`. The CLI commands sit in `hudson.cli` beside `CreateJobCommand` and `UpdateJobCommand`.

## Design

### Responsibilities

| Component | Sole responsibility |
|---|---|
| `BundleReader` | The only way bundle bytes become objects; performs all FR-018 checks |
| `ConfigSecrets` | Finds, replaces and restores secrets in configurations |
| `ImportService` | Entry point for page, API, CLI, pull and handoff. Checks the user, stages, previews, and decides between apply and request |
| `PreviewView` | The only form of a preview that leaves the server; filters for the viewer |
| `ImportApplier` | The only code that changes items; owns the lock and journal |
| `ApprovalService` | Request state changes and approval rules; calls `ImportApplier` |
| `SignedProtocol` | Signs and verifies; no other class parses protocol headers |

Web methods and CLI commands translate input and output only. They contain no rules of their own, so FR-022 holds by construction.

### Apply sequence

1. Take the apply lock.
2. Re-evaluate, as the acting user: permissions, protection, blocking reasons, and every baseline. If a baseline changed, compute a new preview and stop. If a protected folder is now affected and this is not an approved request, create a request instead.
3. Write the journal and before-images, and force them to disk. Start holding builds of affected items.
4. Process parents before children. For each item, check its baseline once more, build the final XML (secrets under the local key, retained withheld values, the target's local-only elements), then create or update it as the acting user.
5. Write history entries.
6. Commit the journal, release builds and the lock, then notify listeners, update counters and delete the staged content.

Any exception before step 6 rolls back in reverse order as `SYSTEM2` and reports the item and cause. If the rollback itself fails, the journal is kept so that the next start completes it, builds of the affected items stay held, and an administrator is alerted in the log.

### Approval sequence

1. Under the request lock, check eligibility and `previewId`, then save `APPROVED`.
2. For a linked source, pull again and compare the content digest. A difference stores the new content and preview and returns to `OPEN`.
3. Save `APPLYING` and run the apply sequence as the approver. A changed baseline also returns the request to `OPEN`.

### Security rules to hold during implementation

| Risk | Control |
|---|---|
| Reading secrets by exporting | Secrets only with Item/Configure on each item; redaction reused from core (R3) |
| Testing guesses through preview | Per-viewer results (R15) |
| Altered or re-targeted bundle | Authenticated data covers manifest and field; recipient mode never accepted from files (R4) |
| Zip and XML attacks | `BundleReader` limits; names never used as file paths before validation |
| Request forgery | Crumb or token on every POST; `receive` only stages |
| Reading internal services | `OutboundAddressPolicy` and `IdentityProbe`; no remote content shown (R13) |
| Replay, relay or forged response | Signed protocol (R11) |
| Skipping approval | Protection evaluated at apply from item objects and their ancestors; user IDs compared by the realm's rules |
| Secrets in logs or pages | Passphrases held only for the request; `PreviewView`, audit and listener types have no field that can hold a secret |

### Staged content clean-up

An hourly `AsyncPeriodicWork` deletes expired staging, handoffs and nonces, and expires requests. Expiry is also checked on use, so a late run cannot allow a late approval.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001 to FR-008 | `bundle/`, `export/`, `BundleInspectCommand`; [bundle-format.md](./contracts/bundle-format.md) |
| FR-009 to FR-019 | `imports/` |
| FR-020 to FR-022 | `ItemPromotionAction`, `ImportService`; [http-api.md](./contracts/http-api.md) |
| FR-023 to FR-034 | `link/`; [controller-protocol.md](./contracts/controller-protocol.md) |
| FR-035 to FR-041 | `FolderPromotionSettings`, `request/` |
| FR-042, FR-043 | `history/` |
| FR-044 to FR-046 | Audit log, configuration, statistics, telemetry, `PromotionListener` |
| FR-047 | Action visibility and checks in each web method |

SC-001 and SC-004 are measured after release: the first from the preview-to-apply counter and user timing, the second from support data.

## Delivery Order

Each step can be tested alone. Date limit: code freeze 2 March 2027.

1. **Bundle**: format, secrets, export page, API and CLI, `bundle-inspect`.
2. **Import** (Story 1): validation, staging, preview, journalled apply, history records, global settings, audit log.
3. **Links** (Story 2): identity probe, folder sources, acceptance and scope, signed protocol.
4. **Pull** (Story 3): browse tree, pull, same preview.
5. **Protection and requests** (Story 4). Until this exists, no setting to protect a folder is shown.
6. **Handoff** (Story 5).
7. **Large folders, automation and history page** (Stories 6 to 8).
8. **Counters, telemetry and documentation**.

Steps 1 to 4 deliver the P1 stories. There is no feature flag, so a step is merged only when its pages, permissions and tests are complete.

## Testing

| Level | Main cases |
|---|---|
| Unit | Bundle round trip and every refusal; tampering with each authenticated field; fixed test vectors for independent tools; withheld-secret matching after reorder; diff; address policy including embedded IPv4; protocol rejections |
| One controller | Preview changes nothing; history, build number and workspace preserved; failure at each step rolls back live objects and disk; stale baseline; request states; self-approval; crumb enforcement; folder credentials untouched; missing plugins |
| Two controllers | Link, scope, revoke, identity change, replay across restart, forged response, handoff with sign-in, secret-only change after review |
| Crash | Halt after each journal step, then restart |
| Permission table | Every address and command against every persona; fails on an unlisted web method |
| Scale | 312 jobs, and a bundle near the size limit with a restricted heap |
| Front end | Tree selection, lazy diff, keyboard use |

Runnable scenarios are in [quickstart.md](./quickstart.md).

## Risks

| Risk | Response |
|---|---|
| Scope against the March freeze | P1 stories come first and are releasable alone |
| promoted-builds uses the same job URL | Alias and test (R16) |
| Item types with unusual storage or loading | Children are exported only from `ModifiableTopLevelItemGroup`; computed children such as multibranch branches are left out and regenerated |
| Plugins caching state on update | Same exposure as `update-job` today; documented |
| Reflective credentials bridge breaks after a plugin change | Fails to a visible warning; covered by an integration test |
| Security review time | Request early review from the Jenkins security team after step 3 |

## Decisions to Confirm

Made without the product team, in addition to those in the spec:

- **Promote to…** needs the target to reach the source over the network. A file remains the way to cross a one-way boundary.
- An imported item keeps only its own name: pulling `payments/api/deploy` into `payments` creates `payments/deploy`. The preview shows the final path.
- The root cannot be protected or hold sources.
- A folder that is deleted and created again needs its links accepted again.
- If startup recovery fails, Jenkins does not start until an administrator resolves it.

## Complexity Tracking

No gate violations.

| Added complexity | Why needed | Simpler alternative rejected because |
|---|---|---|
| Own small HTTP client for the identity check | Must connect to the exact address that was checked | `HttpClient` resolves the name again, which allows DNS rebinding |
| Own journal | All-or-nothing across restarts | Undo in memory is lost in a crash |
| Nonces on disk | One-time use must survive a restart | A memory cache allows replay for 5 minutes |
