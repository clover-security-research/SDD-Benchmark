# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

## Summary

Let users move jobs and folders between controllers as a passphrase-protected bundle or over a signed link, through a preview, with optional second-person approval.

The feature goes in Jenkins core as a new `jenkins.promotion` package. Uploads and pulls become the same **staged import**, so one implementation handles preview, permissions, protection, apply and history. Four design choices carry most of the weight:

1. **One preview version.** A keyed hash of incoming content, secrets, target state and protection must be presented to apply or approve. Any difference produces a new preview.
2. **Existing core operations.** Items change only through `createProjectFromXML` and `updateByXml`, as the applying user, so existing checks apply.
3. **A journal on disk.** It allows complete rollback after a failure, and after a crash before any item loads.
4. **Read-only link endpoints.** Targets pull using signed GET requests, so no request-forgery exemption is needed.

Reasons and rejected alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Java 21 source level, tested on JDK 21 and 25; JavaScript bundled by webpack with Node.js 24+; Jelly and SCSS

**Primary Dependencies**: Existing only: Stapler, XStream (`XStream2`), args4j, json-lib, Ant zip/tar, commons-fileupload2, JDK cryptography. Optional at run time: `cloudbees-folder`, `credentials`, `matrix-auth`, `instance-identity`

**Storage**: Files under `$JENKINS_HOME` using `XmlFile` and `AtomicFileWriter`; see [data-model.md](data-model.md)

**Testing**: JUnit 5 and Mockito in `core`; `JenkinsRule` and `RealJenkinsExtension` in `test`; Vitest for JavaScript

**Target Platform**: Jenkins controller on Linux and Windows

**Project Type**: Existing multi-module web application (`core`, `cli`, `war`, `test`)

**Performance Goals**: 312 nested jobs in one import while the controller stays usable; a single-job promotion under 2 minutes including review

**Constraints**: Bundles to 200 MB without being held in memory; no plaintext secret on disk or in logs; no new library; no `CrumbExclusion`; no inline scripts

**Scale/Scope**: Up to 5,000 items per bundle; 55 functional requirements; about 10 views, 7 commands and 4 public types

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it sets no gates. The repository's own conventions were used instead:

| Gate | Before research | After design |
|---|---|---|
| No new module or library without need | Pass | Pass: none added |
| Public API minimal, others `@Restricted`, `@since TODO` | Pass | Pass: 4 public types |
| Every state change uses `@RequirePOST` and a permission check | Pass | Pass: [http-api.md](contracts/http-api.md) |
| Core works without optional plugins | Pass | Pass: research R2 |
| Unit and functional tests, Spotless, ESLint, Stylelint | Pass | Pass: planned below |
| Text in `Messages.properties`; accessible, CSP-compatible UI | Pass | Pass: [ui.md](contracts/ui.md) |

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
│   ├── link-protocol.md
│   ├── http-api.md
│   ├── cli.md
│   ├── extension-points.md
│   └── ui.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/
├── jenkins/promotion/
│   ├── PromotionListener, CompletedImport, SecretCodec, ConfigInspector   # public API
│   ├── PromotionConfiguration, PromotionStatistics
│   ├── bundle/    # BundleWriter, BundleReader, BundleManifest, BundleCrypto, SecretScanner, ItemExporter
│   ├── staging/   # StagedImport, StagingStore, Preview, PreviewBuilder, PreviewVersion, XmlDiff
│   ├── apply/     # ImportApplier, ImportJournal, JournalRecovery, ApplyQueueBlocker
│   ├── folder/    # FolderPromotionSettings, SourceLink, Share, ShareIndex
│   ├── link/      # LinkRootAction, LinkClient, SignedRequest, NonceStore, CheckedConnection, TrustedControllers
│   ├── request/   # PromotionRequest, PromotionRequestStore, PromotionRequestExpiry
│   ├── history/   # PromotionHistoryEntry, PromotionHistoryAction
│   ├── bridge/    # reflective credentials access, built-in inspectors and codecs
│   └── ui/        # PromotionAction, PromotionRootAction, their TransientActionFactory
├── hudson/cli/    # ExportBundleCommand, ImportBundleCommand, InspectBundleCommand, PromoteFromCommand,
│                  # ListPromotionRequestsCommand, ShowPromotionRequestCommand, ApprovePromotionRequestCommand
└── jenkins/management/LinkedControllersLink.java

core/src/main/resources/jenkins/promotion/…      # Jelly views, help files, Messages.properties
core/src/main/resources/hudson/cli/Messages.properties
src/main/js/pages/promotion/                     # preview, source picker, passphrase, hand-off
src/main/scss/pages/_promotion.scss
webpack.config.js                                # new page entry
docs/job-promotion.adoc, docs/jbundle-format.adoc

core/src/test/java/jenkins/promotion/…           # format, crypto, diff, signatures, addresses
test/src/test/java/jenkins/promotion/…           # permissions, apply, recovery, links, requests, UI, CLI
```

**Structure Decision**: Use the existing modules. Sub-packages follow the data flow; dependencies run from `ui`, `request` and `link` towards `apply`, `staging` and `bundle`. CLI commands sit in `hudson.cli` with the others.

## Design

### Flow

```text
 upload ──► BundleReader ─┐
                          ├─► StagedImport ─► Preview(version) ─► apply(version) ─► journal ─► items ─► history
 link ────► LinkClient ───┘                         │                    ▲
                                                    └─ protected ─► PromotionRequest ─► approve(version)
```

### Rules that must hold everywhere

- **One gateway.** UI, API and CLI call one `ImportService`. It decides between applying and raising a request, so no route can skip protection. `ImportApplier` is not reachable otherwise and re-checks protection itself.
- **Permissions are checked three times**: at preview for display, before the journal is written, and by core during each change.
- **Approval**: compare user IDs with the security realm's `IdStrategy`, and refuse SYSTEM and anonymous. Item/Configure is checked on every affected protected folder. For linked sources, pull again before taking the apply lock, then compare versions.
- **Secrets**: plaintext exists only in memory. `Preview`, listener and history types have no field able to hold it. Exceptions from XStream or parsers may quote content, so users see a sanitised message and logs omit the config text.
- **Folder credentials**: importing requires credential-management permission whenever they would change, and exporting when they would be included.
- **Unavailable features stay hidden**: actions return no icon without permission, and every endpoint checks again.

### Delivery order

| Step | Contents | Depends on |
|---|---|---|
| 0 | Prove the **[verify]** items in research R4 and R10 on JDK 21 and 25 | |
| 1 | Bundle format, secret handling, staging, preview, apply, recovery, limits, basic history record (Story 1) | 0 for `SecretBytes` |
| 2 | Folder settings, identity, checked connections, signed protocol, shares (Story 2) | 0, 1 |
| 3 | Protection and requests (Story 3) | 1; re-pull needs 2 |
| 4 | Promote to… (Story 4) | 2 |
| 5 | Remaining CLI and API behaviour (Story 5) | 1; request commands need 3 |
| 6 | History page, statistics, documentation (Story 6) | 1–3 |

Story 1 can ship alone. History records are written from step 1 so that early imports remain traceable (SC-010). Protection must ship no later than the point where teams are told to promote into regulated folders.

### Test strategy

| Risk | Test |
|---|---|
| Permission gaps (SC-007) | Parameterised matrix: persona × route (UI, API, CLI, link) × action, with `MockAuthorizationStrategy` and `matrix-auth` |
| Partial imports (SC-006) | Fail at each item position; kill the JVM at each journal stage with `RealJenkinsExtension`; compare file bytes and in-memory config |
| Early builds | Timer and trigger jobs in an import that later fails: no build starts |
| Hostile bundles | One fixture per rejection rule in the format contract, plus zip bombs |
| Link attacks | Altered, replayed (including after restart), late, wrong source, wrong destination, forged response |
| Rebinding and redirects | Resolver returning a safe then a forbidden address; redirect cases; both schemes and a proxy |
| Unreviewed changes (SC-008) | Change source, target, secret or protection between review and approve |
| Secret leaks | Canary search over home directory, logs, responses and history |
| Scale (SC-005) | 312 nested jobs, and a bundle near the size limit under a small heap |
| Missing plugins | Run without folders, credentials and identity |

Final reviews: a security review of `bundle`, `link` and `apply`, and an accessibility check of the preview page.

## Risks and open points

- **JDK behaviour in `CheckedConnection`** could not be tested here. Step 0 settles it; research R10 gives a contained fallback.
- **Reflective plugin access** can break when a plugin changes. It fails closed. Ask the `credentials` and `matrix-auth` maintainers to adopt `SecretCodec` and `ConfigInspector`.
- **Failed recovery stops start-up** deliberately. The log must name the journal directory and explain manual repair.
- **Listener side effects** during a rolled-back import cannot be undone: other plugins may see a creation followed by a deletion.
- **To confirm with the product manager and engineering lead**: the spec's PRD deviations; no off-controller telemetry (R14); multibranch children regenerated rather than copied (R3); re-sharing needed after a controller is removed and accepted again.

## Complexity Tracking

No constitution violations. Three choices add notable complexity:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Custom checked connection | FR-026 covers the address actually connected to | `HttpClient` resolves separately, allowing DNS rebinding |
| On-disk journal and pre-load recovery | FR-020 covers interruption | In-memory rollback is lost in a crash |
| Reflective plugin bridge | FR-005 and FR-013 involve plugin data | Waiting for plugin releases would leave folder credentials unchecked |
