# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams need to move jobs and folders between controllers as one file or one "promote" step, with secrets, a preview, in-place updates, all-or-nothing apply, second-person approval for protected folders, and a record of who did what.

Technical approach (details and rationale in [research.md](./research.md)):

- A new core package `jenkins.promotion` with one service layer used by the web UI, the remote API and the CLI.
- **Bundles** are ZIP files (`.jbundle`) with a JSON manifest and one `config.xml` per item. Stored secrets are found the way core's extended-read redaction finds them, replaced by placeholders, and carried in a passphrase-encrypted payload (PBKDF2-HMAC-SHA256 600,000 / AES-256-GCM) only for items the exporter may configure.
- **Import** validates the bundle as untrusted input, stages it with secrets re-encrypted under the target's key, computes a per-item preview with masked diffs, and applies through the existing by-hand code paths (`createProjectFromXML`, `updateByXml`) **as the acting user**, under one apply lock, with snapshot-and-restore rollback.
- **Links** use a dedicated promotion identity key per controller, fingerprints confirmed by people, per-folder acceptances on the source with an explicit scope and secrets flag, and a signed, single-use, encrypted request/response protocol for browse and pull.
- **Protected folders** turn every apply into a promotion request; approval is tied to digests of the exact content and target state the approver saw.
- **Promotion settings and history** are stored beside, not inside, `config.xml`, so they can neither travel in a bundle nor be changed by one.

## Technical Context

**Language/Version**: Java 21 (core is built and tested on JDK 21 and 25); Jelly for views; JavaScript (ES modules, webpack) and SCSS for the small amount of client code

**Primary Dependencies**: Existing Jenkins core only: Stapler (routing, `@POST`, JSON export), XStream via `XmlFile`/`Items.XSTREAM2`, `net.sf.json`, `jenkins.util.xml.XMLUtils`, `hudson.util.Secret`, `jenkins.security.ConfidentialKey`, `ExtendedReadRedaction`, `ProxyConfiguration.newHttpClientBuilder()` (`java.net.http`), args4j for CLI; JDK `java.util.zip` and JCA (PBKDF2, AES-GCM, ECDSA/ECDH P-256, HMAC). **No new third-party dependency.**

**Storage**: Files under `$JENKINS_HOME` (XStream XML, JSON manifests, staged configurations): global settings and trusted controllers, per-folder `promotion.xml`, per-item `promotion-history/`, `promotion/{imports,exports,requests}/`. Identity key through `ConfidentialStore`. See the storage map in [data-model.md](./data-model.md).

**Testing**: JUnit 5 (Jupiter) with Hamcrest. Unit tests in `core/src/test/java`; controller tests in `test/src/test/java` with `@WithJenkins`/`JenkinsRule`, `MockFolder`, `MockAuthorizationStrategy`, `CLICommandInvoker`; two-controller tests with `RealJenkinsExtension`; frontend with Vitest, ESLint, Prettier, Stylelint.

**Target Platform**: Jenkins controller (the `jenkins.war` built by this repository) on any supported OS/JDK; controllers at both ends of a link must contain this feature.

**Project Type**: Feature inside an existing Java web application (multi-module Maven: `core`, `war`, `test`, `cli`), exposing web UI, remote API and CLI.

**Performance Goals**: Export and import of a folder with 312 nested jobs in one operation each (SC-009), bounded memory (streaming; no whole-bundle buffering); preview of that folder rendered with paging and on-demand diffs; promotion between linked controllers achievable in under 2 minutes of user time (SC-001); peer request verification rejects invalid callers before any item is read.

**Constraints**: Secrets never in readable form at rest outside a passphrase- or controller-key-encrypted value, and never in any response, log, history entry or URL; every user-facing state change is POST with crumb protection; every write runs with the acting user's authority; apply is all-or-nothing; bundles, remote responses and query parameters are untrusted input; outbound calls only to addresses passing the guard; bundle size limit 200 MB (compressed and expanded) and 5,000 items by default; peer messages valid ±5 minutes and once.

**Scale/Scope**: About 60 new Java classes in one package tree, 5 CLI commands, ~25 Jelly views, 1 JS module, 1 SCSS partial, 3 AsciiDoc pages, ~20 test classes. No change to the behaviour of existing classes; existing methods are called, not modified.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so it imposes no gates. This was recorded rather than worked around; nobody was available to ratify a constitution, and writing one is a separate step (`/speckit-constitution`).

So that the plan is still checked against something, the gates below are taken from this repository's own contribution rules and conventions (`CONTRIBUTING.md`, existing code) and from the spec's non-negotiable requirements. They are working gates for this feature, not a substitute constitution.

| # | Gate | Source | Before research | After design |
|---|---|---|---|---|
| G1 | Use the repository's languages, frameworks and layout; no new third-party dependency without need | user instruction, repo conventions | PASS | PASS: JDK + existing core libraries only |
| G2 | Do not change or weaken existing permission checks; imports use by-hand code paths as the acting user | FR-011, FR-012 | PASS | PASS: R6, R7; SYSTEM used only for rollback and for scoped source-side serving |
| G3 | No secret, passphrase or key material in URLs, logs, responses, history or at rest in readable form | FR-006, FR-014, FR-022, FR-049 | PASS | PASS: R8–R10, R13, R25 |
| G4 | No user-facing action exempt from cross-site protection | FR-039 | PASS | PASS with one recorded interpretation: the source peer endpoint (no user authority) has a narrow crumb exclusion (R17) |
| G5 | Untrusted input (bundles, remote responses, addresses, query parameters) validated before use | FR-023, FR-027, FR-028 | PASS | PASS: R11, R16, R18, R23 |
| G6 | New behaviour covered by automated tests in the existing test modules, JUnit 5 | `CONTRIBUTING.md`, repo conventions | PASS | PASS: R28, suites listed in quickstart |
| G7 | User-visible text localizable; new API annotated (`@since TODO`, `@Restricted` for internals) | repo conventions | PASS | PASS: Messages/view properties; only `PromotionListener` and its event types are public API |
| G8 | Backward compatible: no change to existing data formats, URLs or CLI commands | repo conventions | PASS | PASS: sidecar files and new URLs only; `config.xml` untouched |

No gate fails. One interpretation (G4) and several unconfirmed decisions are listed in [research.md](./research.md) → "Decisions to review".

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
│   ├── peer-protocol.md
│   ├── rest-api.md
│   └── cli.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/promotion/
├── PromotionAction.java                 # per-item/folder action (URL "promotion"), all folder/item handlers
├── PromotionManagementLink.java         # manage/promotion: settings, trusted controllers, counters, root import
├── PromotionConfiguration.java          # GlobalConfiguration: limits, retention, expiry, permitted hosts
├── PromotionListener.java               # extension point for audit/metrics
├── PromotionStatistics.java
├── PromotionCleanup.java                # AsyncPeriodicWork: staging/exports/requests expiry
├── PromotionLog.java                    # logging helper that cannot take secret-bearing values
├── bundle/
│   ├── BundleManifest.java, BundleItem.java
│   ├── BundleWriter.java                # streaming ZIP writer with size accounting
│   ├── BundleReader.java                # validating reader (untrusted input)
│   ├── SecretExtractor.java             # ciphertext ↔ placeholder, redaction reuse, XML-location matching
│   └── PassphraseCrypto.java            # PBKDF2 + AES-GCM
├── export/
│   ├── BundleExporter.java              # permission-filtered walk, report
│   └── ExportResult.java
├── imports/
│   ├── ImportService.java               # stage → preview → apply/raise request (single entry for UI/API/CLI)
│   ├── ImportSession.java, PreviewRow.java, PreviewWarning.java, ItemOutcome.java
│   ├── PreviewBuilder.java              # actions, permission rows, warnings, target digests
│   ├── ImportApplier.java               # apply lock, by-hand code paths as user, rollback
│   └── StagingStore.java
├── diff/
│   ├── LineDiff.java                    # Myers line diff
│   └── MaskedConfigDiff.java            # mask, pretty-print, secret notes
├── link/
│   ├── PromotionIdentity.java           # EC P-256 identity via ConfidentialKey
│   ├── FolderPromotionSettings.java, SourceLink.java
│   ├── SourceAddressGuard.java, SourceProbe.java, ProbeOutcome.java
│   ├── TrustedControllers.java, TrustedControllerAcceptance.java, ScopeMatcher.java
│   ├── PeerEnvelope.java, PeerCrypto.java, NonceCache.java, PeerRateLimiter.java
│   ├── PeerClient.java, PeerTransport.java   # target side
│   ├── PeerEndpoint.java                # source side: UnprotectedRootAction "promotion-peer"
│   ├── PeerCrumbExclusion.java          # exactly /promotion-peer/browse and /promotion-peer/pull
│   └── LinkLocationListener.java        # ItemListener: break links on rename/move
├── request/
│   ├── PromotionRequest.java, PromotionRequestStore.java
│   └── PromotionRequestService.java     # raise, refresh, review, approve
└── history/
    ├── PromotionHistory.java
    └── PromotionHistoryEntry.java

core/src/main/java/hudson/cli/
├── ExportBundleCommand.java
├── ImportBundleCommand.java
├── InspectBundleCommand.java
├── ListPromotionRequestsCommand.java
└── ApprovePromotionRequestCommand.java

core/src/main/resources/jenkins/promotion/
├── Messages.properties
├── PromotionAction/                     # index, export, exportResult, import, preview, diff, settings,
│                                        # promote, requests, request, history, historyEntry (+ .properties, help-*.html)
├── PromotionManagementLink/             # index, trusted controller form (+ .properties, help-*.html)
└── PromotionConfiguration/              # config.jelly, help-*.html
core/src/main/resources/hudson/cli/Messages.properties        # short descriptions for the 5 commands (existing file)

src/main/js/pages/promotion/index.js     # browse tree, fingerprint confirmation step, diff expansion
src/main/scss/pages/_promotion.scss      # preview table and diff styles (registered in the pages index)
webpack.config.js                        # one new entry (existing file)

docs/promotion/
├── promoting-jobs.adoc                  # includes what accepting a link grants
├── bundle-format.adoc
└── migrating-from-job-import.adoc

core/src/test/java/jenkins/promotion/    # unit: BundleReader/Writer, SecretExtractor, PassphraseCrypto,
                                         # PeerEnvelope/PeerCrypto/NonceCache, SourceAddressGuard, LineDiff, ScopeMatcher
test/src/test/java/jenkins/promotion/    # controller tests listed in quickstart.md
test/src/test/java/hudson/cli/           # *BundleCommandTest, *PromotionRequest*CommandTest
```

**Structure Decision**: The feature is added inside the existing modules, following where comparable core features live: Java in `core/src/main/java/jenkins/promotion` (sub-packages by concern), CLI commands in `hudson.cli` beside the existing job commands, Jelly views and messages under `core/src/main/resources/jenkins/promotion`, client code in the root `src/main/js` and `src/main/scss` trees built by the existing webpack configuration, unit tests in `core/src/test`, controller tests in the `test` module. No new Maven module and no change to `pom.xml` dependencies.

## Design notes that tasks must respect

These are the points where a plausible shortcut would break a requirement. Each is explained in research.md at the reference given.

1. **Writes go through `createProjectFromXML` / `updateByXml` inside `ACL.as2(user)`** — never a direct file write plus reload, never `ACL.SYSTEM2` around a write (R6). Rollback is the only SYSTEM write and only restores snapshots (R14).
2. **Preview permission rows are advisory; apply re-checks everything under the lock**: protection (any ancestor-or-self), per-row permissions, target digests, session owner, expiry (R12, R14).
3. **Secrets on export require `Item.CONFIGURE` per item**; otherwise the existing `ExtendedReadRedaction` chain runs and positions become "omitted" markers (R8).
4. **An omitted marker never overwrites a target secret and never becomes a literal value**; carry-over only at an identical XML location (R8).
5. **Mask before diffing**; history diffs come from re-serialized configurations (R13, R8).
6. **Promotion settings and history are sidecar files**; nothing reads them from a bundle (R3).
7. **Source-side serving checks acceptance, signature, nonce and scope on every request, in the documented order, with one uniform refusal** ([peer-protocol.md](./contracts/peer-protocol.md)).
8. **The target stores the key it fetched during the check**, bound to a server-side check token, not a fingerprint posted back by the form ([rest-api.md](./contracts/rest-api.md)).
9. **No remote text reaches a model, log or message**; outcomes are enum categories (R18).
10. **Approval compares digests submitted by the approver with current ones, re-checks the source digest, and applies staged content only** (R20).
11. **Every handler that changes state is POST-only and stays inside the crumb filter**; `GET …/promote` only pre-selects (R17, R23).
12. **Ids of sessions, exports and requests are not capabilities**: every access also checks owner/permission and answers `404` otherwise.

## Phase outputs

- **Phase 0**: [research.md](./research.md) — 28 decisions, no open clarification, 10 decisions flagged for review.
- **Phase 1**: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).
- **Phase 2** (`/speckit-tasks`, not run here): suggested slicing by user story priority — US1 (bundle, import service, preview, apply, history write) → US2 (identity, links, acceptances, peer protocol, promote-from) → US3 (protection, requests) → US4 (promote-to) → US5 (API `apply`, CLI) → US6 (history views) → settings/statistics/docs. US1 is independently shippable.

## Complexity Tracking

No constitution principles exist to violate. The items below are the places where the design is more complex than the simplest thing that could work, with the reason.

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Dedicated identity key and custom signed + encrypted peer protocol | FR-033–FR-036: single-use, bound, verifiable messages; secrets readable only by the requesting controller | Instance identity is an optional plugin; TLS alone gives neither replay protection nor per-folder authorization; the PRD's timestamp + item-list signature was rejected in the spec |
| Crumb exclusion for two peer paths | Controller-to-controller POSTs have no session to carry a crumb | GET cannot carry item lists; user-facing endpoints stay protected |
| Secret placeholders with XML-location matching | FR-004, FR-022, "bundle without secrets" edge case | Copying controller-encrypted values is unreadable elsewhere; copying redaction text destroys target secrets |
| Own line diff (~150 lines) | FR-013/FR-014 server-side masked diff for UI, API, CLI and history | A new dependency for one small algorithm; client-side diff would need both full texts in the browser |
| Snapshot/restore rollback under a global lock | FR-020, SC-005 | Existing create/update methods are per-item and not transactional |
| Sidecar files instead of item properties | FR-008, FR-018, FR-046 | Properties live in `config.xml` and would travel with, and be overwritten by, bundles |
