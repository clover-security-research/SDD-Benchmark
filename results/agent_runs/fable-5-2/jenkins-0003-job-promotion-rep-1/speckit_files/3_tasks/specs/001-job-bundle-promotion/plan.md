# Implementation Plan: Job Bundles & Controller-to-Controller Promotion

**Branch**: `001-job-bundle-promotion` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-job-bundle-promotion/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add to Jenkins core a portable **bundle** format for jobs and folders (ZIP of `config.xml` files plus a JSON manifest and an optional protected-secrets section), an **import pipeline** (validate → stage → preview → authorise per item → journalled all-or-nothing apply), **controller links** (a signed, replay-protected controller-to-controller protocol whose responses are sealed to one target controller), **protected folders with second-person approval**, and a per-item **promotion history**. Everything is exposed three ways, backed by the same service layer: Jelly pages attached to items, Stapler endpoints usable with API tokens, and CLI commands.

Technical approach in one paragraph (details in [research.md](./research.md)): the feature lives in a new `jenkins.bundle` package tree in `core`. Item writes always go through the existing `AbstractItem.updateByXml` and `ModifiableTopLevelItemGroup.createProjectFromXML` code paths while impersonating the importing user (never `ACL.SYSTEM2`), so every existing permission check, naming rule, class filter and plugin-side validation applies unchanged. Folder-level promotion settings and history are kept in sidecar files beside (not inside) `config.xml`, so a bundle can neither carry nor overwrite them. Cryptography uses only JDK primitives (PBKDF2-HMAC-SHA256, AES-256-GCM, RSASSA-PSS, RSA-OAEP) and keys kept in the existing `ConfidentialStore`.

## Technical Context

**Language/Version**: Java 21 (repository baseline; builds on JDK 21 or 25). Jelly views, JavaScript (ES modules bundled by webpack) and SCSS for UI.

**Primary Dependencies**: Only what `core` already ships: Stapler (routing, `@POST`/`@RequirePOST`, Jelly), XStream via `XStream2`/`Items.XSTREAM2`, `jenkins.util.xml.XMLUtils` (XXE-safe XML), `net.sf.json` (JSON), args4j (CLI), Spring Security (`Authentication`, `ACL.as2`), `java.net.http.HttpClient` via `ProxyConfiguration.newHttpClientBuilder()`, `java.util.zip`, JCA. **No new third-party dependency** (see research R-03, R-14).

**Storage**: Files under `$JENKINS_HOME`, written with `XmlFile`/`AtomicFileWriter`: global settings and accepted links as XML at the home root; staged imports, promotion requests and the apply journal under `$JENKINS_HOME/bundles/`; per-folder promotion settings and per-item history as sidecar files in the item's root directory; keys in `ConfidentialStore` (`$JENKINS_HOME/secrets/`).

**Testing**: JUnit 5. Pure unit tests in `core/src/test/java`; integration tests in `test/src/test/java` with `JenkinsRule` (`@WithJenkins`), `MockFolder`, `MockAuthorizationStrategy`, `JenkinsSessionExtension` (restart recovery) and `RealJenkinsExtension` (two real controllers). CLI tests with `CLICommandInvoker`. Frontend lint via existing ESLint/Stylelint config.

**Target Platform**: Jenkins controller (the `war`), any OS/servlet container Jenkins supports; FIPS-140 mode must keep working (only FIPS-approved algorithms are used).

**Project Type**: Feature inside an existing multi-module Maven web application (`core`, `cli`, `war`, `test`).

**Performance Goals**: Export and import of a folder of ≥ 500 nested jobs in one operation with default heap (SC-010): streaming ZIP read/write, O(1 item) memory, diffs computed lazily per row. Preview of a single job rendered in < 2 s; single-job linked promotion end-to-end < 2 min of user time (SC-001). The unauthenticated controller-link endpoint does O(1) work and reads ≤ 64 KiB before signature verification.

**Constraints**: All-or-nothing apply including across a controller restart; no secret, passphrase or signature in any URL, log line, listener event or history file; no item name, configuration or secret disclosed beyond what the same user could obtain by hand; no state-changing browser-session request without a crumb; bundle size ≤ 200 MB transferred and unpacked (default), ≤ 5,000 items (default).

**Scale/Scope**: ~45 new Java classes in `core`, 5 CLI commands, ~12 Jelly views, 1 webpack entry, ~30 test classes. Controllers with tens of thousands of items; tens of accepted links per source.

**Unknowns resolved in Phase 0**: none remain as NEEDS CLARIFICATION. One input was unavailable: the PRD text itself is not in the repository, so the PRD's "stated" key-derivation parameters could not be read. The plan fixes a floor that meets current guidance (research R-03); if the PRD states stronger parameters, the constants in `PassphraseProtector` must be raised to match before release.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. Nothing can be violated and nothing needs justification under it. In its place the plan holds itself to the repository's own contribution rules (`CONTRIBUTING.md`, `docs/MAINTAINERS.adoc`) and to the specification's cross-cutting goals, treated as gates:

| Gate | Source | Pre-research | Post-design |
|---|---|---|---|
| G-1 No new third-party runtime dependency in `core` without need | repo convention | PASS | PASS (JDK crypto, own line diff) |
| G-2 New public API carries `@since TODO`; everything not meant for plugins is `@Restricted(NoExternalUse.class)` | repo convention | PASS | PASS (only 3 extension points are public) |
| G-3 Every user-visible string in `Messages.properties`; Jelly with `escape-by-default='true'`; no inline script (CSP) | repo convention | PASS | PASS |
| G-4 Every change covered by automated tests in `core`/`test` | repo convention | PASS | PASS (test matrix in quickstart) |
| G-5 An import can do only what its user could do by hand (spec G4, SC-006) | spec | PASS | PASS (writes impersonate the user and reuse existing entry points; R-06) |
| G-6 Nothing lands in a protected folder unseen by a second person (spec G5, SC-007) | spec | PASS | PASS (approval bound to preview digest; R-11) |
| G-7 No crumb exemption on any session-authenticated promotion address (FR-026) | spec | PASS with note | PASS with note (see Complexity Tracking) |

Result: no unjustified violations; one item recorded under Complexity Tracking.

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
│   ├── http-api.md
│   ├── controller-link-protocol.md
│   ├── cli.md
│   └── extension-points.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/bundle/
├── BundleConfiguration.java          # GlobalConfiguration: limits, retention, expiry, host allowlist, switches
├── BundleStatistics.java             # FR-061 counters (persisted), shown on the admin page
├── BundleListener.java               # extension point: audit notifications (FR-062)
├── format/
│   ├── BundleManifest.java           # manifest.json model + strict parser/writer
│   ├── BundleWriter.java             # streaming ZIP writer
│   ├── BundleReader.java             # streaming, limit-enforcing, validating ZIP reader (FR-013)
│   ├── BundlePaths.java              # entry-name <-> relative item path, name legality, containment
│   ├── SecretExtractor.java          # Secret values <-> per-item placeholders; masking for display
│   ├── SecretsSection.java           # secrets.json model
│   ├── PassphraseProtector.java      # PBKDF2 + AES-GCM + manifest MAC (file bundles)
│   └── RecipientProtector.java       # AES-GCM content key wrapped with RSA-OAEP (pulled bundles)
├── export/
│   └── BundleExporter.java           # per-item permission filtering, secrets policy (FR-002..FR-009)
├── imports/
│   ├── StagedImport.java / StagedImportStore.java   # owner-bound staging area + retention sweep
│   ├── Preview.java / PreviewRow.java / PreviewBuilder.java
│   ├── ItemTypeResolver.java         # root element -> TopLevelItemDescriptor without instantiating
│   ├── ImportAuthorizer.java         # per-row create/configure checks as the importing user (FR-017)
│   ├── PreviewWarningProvider.java   # extension point (plugins, labels in core; credentials by plugin)
│   ├── ConfigDiff.java               # canonicalise, mask, line diff
│   ├── ImportApplier.java            # locks, re-checks, journal, apply, rollback
│   ├── ApplyJournal.java / ApplyJournalRecovery.java   # crash-safe rollback before JOB_LOADED
│   └── ImportResult.java
├── link/
│   ├── ControllerIdentity.java       # signing + encryption key pairs, SHA-256 fingerprint
│   ├── SourceLink.java               # target side, per folder
│   ├── AcceptedLink.java / AcceptedLinkStore.java    # source side, scope, staleness on rename/delete
│   ├── LinkRequestDocument.java      # text the folder owner sends to the source administrator
│   ├── ConnectionChecker.java        # FR-029 categorised reachability/identity check
│   ├── SignedRequest.java / SignedResponse.java / NonceCache.java
│   ├── LinkClient.java               # target -> source browse/pull
│   ├── ControllerLinkEndpoint.java   # UnprotectedRootAction "controller-link" (identity, browse, pull)
│   ├── ControllerLinkCrumbExclusion.java
│   └── ControllerLinksManagementLink.java            # Manage Jenkins: accept/scope/revoke (ADMINISTER)
├── protect/
│   ├── PromotionSettings.java        # sidecar: protected flag + source links (per item group)
│   ├── ProtectedFolders.java         # which protected folders an import touches
│   ├── PromotionRequest.java / PromotionRequestStore.java   # state machine, expiry sweep
│   └── RequestApprover.java          # FR-047..FR-051
├── history/
│   ├── PromotionHistory.java / PromotionHistoryEntry.java   # sidecar per item
└── ui/
    ├── BundleAction.java             # per-item action "bundle": export, history, promote-to
    ├── BundleGroupAction.java        # additionally for item groups: import, promote-from, staged, requests, settings
    ├── BundleActionFactory.java      # TransientActionFactory<Item>
    └── RootBundleAction.java         # RootAction "bundle" for the controller top level

core/src/main/java/hudson/cli/
├── ExportBundleCommand.java
├── ImportBundleCommand.java
├── InspectBundleCommand.java
├── ListPromotionRequestsCommand.java
└── ApprovePromotionRequestCommand.java

core/src/main/resources/jenkins/bundle/**      # Jelly views, Messages.properties, help-*.html
core/src/main/resources/hudson/cli/Messages.properties   # CLI descriptions (existing file)

src/main/js/pages/bundle/index.js             # preview table: row expansion, lazy diff loading
src/main/scss/pages/_bundle.scss              # diff and preview styles
webpack.config.js                             # new entry "pages/bundle"

core/src/test/java/jenkins/bundle/**          # unit: format, crypto, paths, diff, signed envelopes, nonce cache
test/src/test/java/jenkins/bundle/**          # integration: export/import, permissions, rollback, links, requests, history
test/src/test/java/hudson/cli/*Bundle*Test.java, *PromotionRequest*Test.java
```

**Structure Decision**: The feature is built inside the existing `core` module in a new `jenkins.bundle` package tree, with CLI commands in the conventional `hudson.cli` package, views under the matching `core/src/main/resources` paths, frontend sources in the root `src/main/js` and `src/main/scss` trees, unit tests in `core/src/test` and `JenkinsRule`-based tests in the `test` module. No new Maven module is added: the feature needs `AbstractItem`, `ItemGroupMixIn`, `Secret` and `ConfidentialStore` internals that are only reachable from `core`. The URL segment is `bundle` (not `promotion`) because the widely installed Promoted Builds plugin already owns `…/job/x/promotion`.

## Design overview

The numbered decisions referenced below are in [research.md](./research.md); entities in [data-model.md](./data-model.md); wire and file formats in [contracts/](./contracts/).

### Layers

1. **Format** (`jenkins.bundle.format`) knows nothing about Jenkins items except names: it reads and writes ZIPs, the manifest and the secrets section, and enforces every structural rule of FR-013 while streaming. Bundle-derived names are never used as file-system names on the controller.
2. **Export** turns live items into a bundle, deciding per item whether the caller may read the configuration at all and whether secrets may be included.
3. **Import** turns a bundle into a `StagedImport` with a `Preview`, and later applies it. It is the only component that changes items, and it does so only through `updateByXml` and `createProjectFromXML` running as the importing user.
4. **Link** authenticates controllers to each other and moves a bundle from source to target. Its output on the target is an ordinary bundle fed to layer 3; it gets no shortcut (FR-043).
5. **Protect** decides whether an apply becomes a `PromotionRequest` and governs approval.
6. **History / statistics / listener** record what happened.
7. **UI / CLI** are thin: each web method and CLI command resolves its arguments, calls one service method and renders the result.

### Rules that every task must respect

These are the places where a locally reasonable implementation choice would break a goal of the spec. They are stated once here and repeated in the contracts where they bind.

- **Writes run as the user.** `ImportApplier` wraps the whole apply in `ACL.as2(user.impersonate2())` for the importing user (the requester, for an approved request) and calls the existing entry points. It never elevates to `ACL.SYSTEM2` to write, load or look up an item on the target. The only `SYSTEM2` use on the target is the existence probe that `Items.verifyItemDoesNotAlreadyExist` already performs, whose result is reported as "not permitted" with no detail when the user cannot discover the item.
- **Authorise each row, twice.** At preview and again at apply (FR-017, FR-024): create needs `Item.CREATE` on the immediate parent, a `ModifiableTopLevelItemGroup` parent, `TopLevelItemDescriptor.isApplicableIn(parent)` and `ACL.hasCreatePermission2`; update needs `Item.CONFIGURE` on the existing item. Permission on the folder where the import was started is never consulted for a row.
- **Existing configuration is shown only with `Item.EXTENDED_READ`.** Checked per row against the viewer of the page (importer, approver or history reader), not once per import.
- **Secrets leave a controller only two ways**: under a passphrase for an item the exporter may `CONFIGURE`, or sealed to the encryption key of an accepted link's target for an item inside that link's scope. Every other path emits the omitted-secret placeholder. A sealed (recipient-mode) bundle is accepted only from `LinkClient` after response verification; the upload and CLI paths reject it.
- **Secrets on a target are at rest only under the target's own `Secret` key.** Decryption of a bundle happens in memory during staging and the staged XML holds `Secret.getEncryptedValue()` output.
- **Masking is done before storing or rendering.** Diffs, history entries, listener events and inspect output are produced from XML that has already passed `SecretExtractor.mask`. No unmasked diff is ever persisted.
- **Promotion settings are not configuration.** They live in `bundle-settings.xml` next to the item's `config.xml`, are never read by the exporter and never written by the applier (FR-009, FR-020, US5-10).
- **An approval names a preview.** Apply and approve both take the `previewDigest` the client was shown and fail if it is not the current one. Approval applies the held content, byte for byte; the source is consulted only to decide whether that content is still current (FR-048, FR-049).
- **The requester never approves.** Compared with `User.idStrategy()`, for web, API-token and CLI callers alike; anonymous and `SYSTEM` cannot approve.
- **The source says one thing to strangers.** Every failure of the controller-link endpoints before and after verification that concerns identity, scope or existence returns the same status and body; the nonce is recorded only after the signature verifies.
- **Outbound requests are constrained.** `ConnectionChecker` and `LinkClient` accept only `http`/`https` URLs without user-info, query or fragment, never follow a redirect automatically, send no cookies or credentials, cap time and bytes, and never return, store or log a response body that failed verification.
- **State changes are POST with a crumb.** Every `do*` method that stages, applies, discards, approves, refreshes, configures or accepts is annotated `@POST`; pages reached by GET (including the Promote-from page opened by "Promote to") perform no outbound call and no write. Passphrases are read from the form body only and a request carrying a `passphrase` query parameter is rejected.
- **Untrusted text is text.** Everything originating in a bundle, a manifest, a link-request document, a source's browse listing or a query string is rendered through Jelly's default escaping, never with `<j:out>` or as a URL scheme other than `http`/`https`.

### Import pipeline

```text
upload / CLI stdin / LinkClient.pull
        │  bounded copy to a temp file (transferred-size limit)
        ▼
BundleReader.validate ── reject whole bundle (FR-013) ──► error, nothing staged
        │  streaming; unpacked-size and item-count limits enforced while inflating
        ▼
secrets: passphrase mode → PBKDF2 + manifest MAC + AES-GCM   (wrong/altered → refuse)
         recipient mode  → only via verified pull → RSA-OAEP unwrap + AES-GCM
         none / skipped  → omitted placeholders become blank secrets, rows flagged
        │  re-encrypt each value with Secret (target key)
        ▼
StagedImportStore.create (owner = current user, random id, index-named files)
        ▼
PreviewBuilder: per row → action, per-row authorisation, target-state digest,
                warnings (extension point), protected folders touched; previewDigest
        ▼
 ┌──────────── any row NOT_PERMITTED / CONFLICT ────────────► not applicable
 │
 ├─ touches a protected folder ──► PromotionRequest(OPEN) ──► approve by second person
 │                                                             (source re-check, digest match)
 ▼                                                                        │
ImportApplier.apply(previewDigest)  ◄─────────────────────────────────────┘
   1 lock all affected full names (tryLock → "apply in progress")
   2 re-authorise every row as the importing user
   3 recompute target-state digests and protected set → mismatch → re-preview
   4 pre-flight: unmarshal each staged config detached; type must match for updates
   5 write journal (fsync) with backups of every config.xml to be replaced
   6 parents first: createProjectFromXML / updateByXml
   7 success → history entries, statistics, listener, delete journal + staged content
     failure → restore backups + reload, delete created items, report per item
```

A journal that still exists at start-up is rolled back on disk by `ApplyJournalRecovery` in an `@Initializer` that runs before `InitMilestone.JOB_LOADED`, so the items load in their pre-import state, and the import is recorded as failed.

### Controller link in brief

Each controller has a `ControllerIdentity`: an RSA-3072 signing key and a separate RSA-3072 encryption key, both in `ConfidentialStore`; the fingerprint is the SHA-256 of the signing public key. The folder owner adds a source (URL + name); the target fetches the source's identity document, shows the fingerprint and pins it on confirmation. The owner sends the generated link-request document (target identity, URL, folder full name, random link id) to the source administrator, who pastes it under Manage Jenkins → Controller links, compares the fingerprint and chooses the scope. Browse and pull are signed POSTs bound to operation, audience, target folder, link id, path/items, time and nonce; the response is signed by the source over the request digest and the body digest, and secrets inside are sealed to the target's encryption key. See [contracts/controller-link-protocol.md](./contracts/controller-link-protocol.md).

### Delivery order (input to `/speckit-tasks`)

| Slice | Stories | Content |
|---|---|---|
| 1 | US1 | format, exporter without secrets, reader/validator, staging, preview, authoriser, applier + journal, item/folder pages, `export-bundle`/`import-bundle`/`inspect-bundle` |
| 2 | US2 | `SecretExtractor`, `PassphraseProtector`, export/import secrets UI and CLI stdin handling, masking in diff |
| 3 | US8 (minimal) | history entry written by the applier (needed by later slices' tests); history page |
| 4 | US3 | identity, promotion settings sidecar, connection checker, link-request document, accepted links admin page |
| 5 | US4 | signed envelopes, nonce cache, endpoint, client, `RecipientProtector`, Promote-from page |
| 6 | US5 | protected flag, request store and states, approver, refresh, expiry, requests page |
| 7 | US6, US7 | Promote-to links on the source, apply-immediately API, request CLI commands |
| 8 | cross-cutting | global configuration, statistics, listener, diagnostic logging, 500-job scale test |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

The constitution defines no gates, so there are no constitution violations. One design choice touches a spec gate closely enough to justify here.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| A `CrumbExclusion` for exactly `/controller-link/browse` and `/controller-link/pull` (gate G-7, FR-026) | These are controller-to-controller POSTs with no browser session; the calling controller cannot hold a crumb. The handlers ignore any session or credentials on the request, authenticate solely by signature, and change no item, setting or staged content. FR-026 restricts requests "authenticated by a browser session"; these never are. No address under `…/bundle/` is excluded, and a test asserts that every state-changing `…/bundle/` and `manage/controller-links` endpoint returns 403 without a crumb. | GET with the signed envelope in a header avoids the exclusion but caps the item list at the header size limit and is unreliable through proxies; fetching a crumb from the source requires anonymous read access or an account on the source, which FR-039 rules out. |
| Dedicated promotion key pairs instead of the controller's existing instance identity | The instance identity is supplied by a plugin (absent from `core`), is RSA-2048, is already used for other protocols, and would be used here for both signing and decryption. | Reusing it would make `core` depend on a plugin for a core feature and reuse one key for two purposes. |
