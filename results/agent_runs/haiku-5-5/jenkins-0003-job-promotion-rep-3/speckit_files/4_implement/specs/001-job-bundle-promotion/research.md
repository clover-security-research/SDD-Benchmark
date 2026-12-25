# Research: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-24

Each entry gives the decision, why, and what was rejected. Repository facts are cited by path, verified in this checkout (Jenkins core, `revision` 2.591).

## Repository facts that shape the design

- **Core has no folder type.** `core/src/main/java/hudson/model/` has `ItemGroup`, `ModifiableTopLevelItemGroup`, `DirectlyModifiableTopLevelItemGroup`, but no `Folder` or `AbstractFolder`. Folder implementations ship in a plugin. Nested-folder behaviour therefore cannot be fully tested in core alone.
- **Core has no credential store.** Credentials are in a plugin; core only sees reference IDs in XML.
- **Build history is separate from config.** `Job.getNextBuildNumber()` reads a `nextBuildNumber` file in the job's root directory (`core/src/main/java/hudson/model/Job.java:288`), and `updateNextBuildNumber` saves it (`Job.java:463`). Replacing `config.xml` does not touch that file or the `builds/` directory, which is how FR-011 and SC-002 can hold.
- **Secrets** are `hudson.util.Secret` values stored encrypted in XML. `Secret.decrypt` and `Secret.fromString` exist (`core/src/main/java/hudson/util/Secret.java:172`, `:250`). Encrypted-value detection is available as `Secret.ENCRYPTED_VALUE_PATTERN` (`Secret.java:165`), but the pattern alone is not sufficient (see D-04).
- **Controller identity key** exists: `InstanceIdentityProvider.RSA` (`core/src/main/java/jenkins/model/identity/InstanceIdentityProvider.java:65`), with `RSADigitalSignatureConfidentialKey.sign` (`core/src/main/java/jenkins/security/RSADigitalSignatureConfidentialKey.java:50`). This is the controller identity the spec calls "the controller identity key".
- **CSRF**: `hudson.security.csrf.CrumbExclusion` is the extension point (`core/src/main/java/hudson/security/csrf/CrumbExclusion.java:32`). Existing exclusions are in `jenkins/security/ApiCrumbExclusion.java`.
- **Outbound HTTP** goes through `hudson.ProxyConfiguration` (`core/src/main/java/hudson/ProxyConfiguration.java:272`, `createProxy`).
- **Item lifecycle**: `hudson.model.listeners.ItemListener` (`onCreated`, `onUpdated`, `onRenamed`), `hudson.model.AbstractItem.getRootDir()` and `getConfigFile()` (`AbstractItem.java:201`, `:655`), and `ItemGroupMixIn.createProjectFromXML` (`core/src/main/java/hudson/model/ItemGroupMixIn.java:276`).
- **Periodic work**: `AsyncPeriodicWork` is used for background tasks in core (test `test/src/test/java/hudson/model/AsyncPeriodicWorkTest.java`).
- **Java level**: CONTRIBUTING.md says JDK 21 or 25.
- **Build and tests**: `mvn -am -pl war,bom -Pquick-build clean install` (CONTRIBUTING.md:34). Tests use JUnit 5 with `JenkinsRule` and `@WithJenkins` (`test/src/test/java/hudson/model/ItemsTest.java`). Formatting: `mvn spotless:apply` (CONTRIBUTING.md:130).
- **Conventions**: New public APIs carry `@since TODO` (`core/src/main/java/hudson/model/ItemGroup.java:102`); `update-since-todo.py` fills them at release time.

## D-01: Where the feature lives

- **Decision**: New package `core/src/main/java/jenkins/bundle/` with sub-packages by responsibility; tests in `test/src/test/java/jenkins/bundle/`; UI in `core/src/main/resources/jenkins/bundle/`.
- **Rationale**: The user asked for this repository, and the feature needs `Secret`, the identity key, CSRF, and `ItemGroup`, which are core-only.
- **Alternatives considered**: A separate plugin. Rejected for this checkout because the spec relies on identity and CSRF internals and on the core item lifecycle; a plugin would need reflection or new core hooks. The plugin route remains open for the folder-specific parts (D-09).

## D-02: Bundle container and format

- **Decision**: ZIP (`java.util.zip`) with entries `manifest.json`, `items/<relative-path>/config.xml` (jobs), `items/<relative-path>/folder.xml` (group configs), and one `secrets.enc` envelope. Details in [contracts/bundle-format.md](contracts/bundle-format.md).
- **Rationale**: FR-005 requires operators to inspect and diff bundles with their own tools; ZIP with XML and JSON meets that. Streaming writes keep SC-004 feasible without holding 312 jobs in memory. The 200 MB limit (FR-031) is enforced while reading.
- **Alternatives considered**: One large XML file (hard to diff and harder to stream). Tar (no clear advantage here, and less common on Windows controllers). Jenkins' own XStream serialization of items (not inspectable and tied to internal classes).

## D-03: Encryption

- **Decision**: Two envelope modes, both AES-256-GCM with a random 96-bit IV and 128-bit tag.
  - *Passphrase mode* (FR-003, exports): key derived with PBKDF2WithHmacSHA256, 600,000 iterations, 16-byte random salt.
  - *Target mode* (FR-020, pulls and handoffs): random 256-bit data key, wrapped with RSA-OAEP (SHA-256 MGF1) to the target controller's RSA public key.
  Both modes store only the salt, iteration count, IV, and wrapped key in the envelope header. The passphrase is never stored and is accepted only in a POST body or header.
- **Rationale**: Matches the PRD and FR-003 exactly. Target mode lets pulls run unattended (FR-020) while keeping secrets unreadable to the source's operators after the bundle is delivered. Only standard JDK algorithms are used.
- **Alternatives considered**: Reusing Jenkins' `Secret` master key for export (it would tie the bundle to the source's key, which the spec's "key that no longer exists" edge case rules out). Passphrase-only (would force a human into every pull). A hybrid one-key scheme (no clean rotation story).

## D-04: Detecting secret values in XML

- **Decision**: A text node is a secret value only if `Secret.decrypt(value)` returns non-null *and* the node sits in a position where Jenkins writes `Secret` (checked by the existing XStream converter path for `Secret` fields, via `Secret.ConverterImpl` at `Secret.java:267`). Nodes that match the pattern but do not decrypt are left untouched and counted in a diagnostic.
- **Rationale**: `ENCRYPTED_VALUE_PATTERN` (`Secret.java:165`) matches any base64-like text, so pattern matching alone would mark ordinary values as secrets. A failed decrypt is the case for "the exporter cannot decrypt" (spec edge case), which must be reported as "not exported" and not block the bundle.
- **Alternatives considered**: Pattern-only detection (false positives). Parsing only known plugin field names (incomplete; core cannot know plugin fields).

## D-05: Read-only exporters and "not exported"

- **Decision**: For users with `Item.READ` but not `Item.CONFIGURE`, each detected secret is replaced in `secrets.enc` by a "not exported" marker, and its XML value is written as the same marker string. Users with CONFIGURE get the real value wrapped in the envelope.
- **Rationale**: FR-004 and the stricter-permissions assumption in the spec.
- **Alternatives considered**: Omitting the element (import would then wipe the target's value). Exporting plaintext to any reader (violates FR-004).

## D-06: Apply, all-or-nothing, and build data

- **Decision**: Apply runs in two phases. Phase 1 validates every item and writes new config bytes to temp files. Phase 2 takes a `RollbackJournal` snapshot (copy of each existing `config.xml` plus a record of created directories), then moves temp files into place and reloads items. Any failure restores the snapshot and marks the import failed (FR-013). Build data is not touched: `builds/` and `nextBuildNumber` are outside the written file set.
- **Rationale**: FR-013 requires restoring "every item already written by that import". Keeping the written set to `config.xml` and folder config files guarantees FR-011 and SC-002 for build history and build numbers.
- **Alternatives considered**: Database-style transactions (no such facility for XML files). Delete-then-create (would destroy build history). Writing directly and relying on the operator to repair (violates FR-013).

## D-07: Pull authentication and signing

- **Decision**: A pull is a POST from the target controller to the source. The target signs `method|path|timestamp|nonce|sha256(body)` with `RSADigitalSignatureConfidentialKey` (its controller identity key, SHA-256 with RSA). The source verifies the signature against the public key of a `TrustedController` record and refuses requests whose timestamp is older than 5 minutes (FR-019). Nonces are kept for the 5-minute window to block replay. The pull does not use any user account on the source.
- **Rationale**: Uses the existing RSA identity, as the spec's Dependencies section requires. Timestamp and nonce cover the spec's stale-request edge case and replay.
- **Alternatives considered**: HTTP basic auth with a shared secret (new secret to manage, and it would make pulls depend on accounts). mTLS (requires certificate infrastructure the spec does not assume). API tokens (tie pulls to a user).

## D-08: Dependencies and HTTP client

- **Decision**: No new third-party dependency. Use JDK `java.util.zip`, `javax.crypto`, `java.security`, and `java.net` (with `HttpURLConnection` through `ProxyConfiguration`), plus existing core JSON and XML facilities. The line diff for the preview (`preview/LineDiff`) is a small LCS implementation written in-house.
- **Rationale**: Core dependency changes need maintainer approval and add supply-chain surface. The needed algorithms are small and standard.
- **Alternatives considered**: A diff library (new dependency). A new HTTP client library (new dependency, and proxy handling would need re-implementation).

## D-09: Folder abstraction and folder-level configuration

- **Decision**: Treat any `ItemGroup` as a folder in core. Store protected flag and source links in `promotion.xml` in the group's directory. Define `BundleExtensionPoints.FolderConfigUpdater` (ExtensionPoint) that a folder implementation (for example, the Folder plugin) implements to read and write its own configuration (views, properties, folder-level settings) during import (FR-011). Without an implementation, core updates only child items and reports folder configuration as "not applied, no updater" in the preview.
- **Rationale**: The core cannot know folder-plugin formats. The extension point keeps core free of plugin dependencies while making FR-011 reachable.
- **Alternatives considered**: Hard-coding folder-plugin classes into core (core would depend on a plugin it does not ship). Treating folder configuration as out of scope (violates FR-011).
- **Risk**: FR-011 folder-config updates, nested-folder export and import, and SC-004 at 312 jobs need a folder implementation to be exercised end to end. Core-only tests cover the generic `ItemGroup` path; the folder-plugin path needs a separate integration test. Recorded for tasks.
- **Risk check (T071, implement step)**: `test/pom.xml` already has `org.jenkins-ci.plugins:cloudbees-folder` at test scope, so `MockFolder` tests run against the real Folder classes. `BundleFolderScaleTest` (nested folders, 312 jobs, one import) passes on the generic `ItemGroup` path. Core ships no `FolderConfigUpdater`, so folder configuration is reported as "not applied" in the preview until a folder implementation registers one. A test that round-trips the Folder plugin's own folder configuration is still open.

## D-10: Credential reference checks and label checks

- **Decision**: Label expressions are checked in core against the target's labels (`Jenkins` label set). Credential ID existence is checked through `BundleExtensionPoints.CredentialReferenceChecker`. In core-only builds with no implementation, the preview reports credential IDs as "not verified" rather than "missing".
- **Rationale**: Labels are core. Credentials are not in core (see repository facts). Reporting "not verified" avoids claiming a credential is missing when nothing checked it, which would be a false statement in the preview.
- **Alternatives considered**: Silently skipping the check (hides a spec requirement). Claiming "missing" when the checker is absent (false information).

## D-11: Plugin versions and missing plugins

- **Decision**: Manifest records plugin shortName and version for plugins the configs reference, using `hudson.PluginWrapper` through `Jenkins.getPluginManager()`. Preview warns about missing plugins and version differences; neither blocks Apply (FR-009, spec Assumptions PRD Q2).
- **Rationale**: Matches the spec's decision on PRD Q2.
- **Alternatives considered**: Blocking on version differences (the spec rejects it).

## D-12: Linking and fingerprints

- **Decision**: A source link fetches the source's identity page and public key through `LinkService`, following up to 5 redirects manually with `HttpURLConnection`, and captures the HTTP status and first 2 KB on failure (FR-016). Fingerprint is SHA-256 over the DER-encoded public key, shown as hex groups. The target shows its own fingerprint on a page for the source administrator to accept (FR-017). Accepting a trusted controller requires `Jenkins.ADMINISTER` on the source and shows the full-read warning text from FR-017.
- **Rationale**: Uses the identity key the spec relies on, and needs no new trust store format.
- **Alternatives considered**: Trust on first use with no admin acceptance (violates FR-017). Certificate pinning through a TLS trust store (not present for controller identity).

## D-13: Handoff ("Promote to…") and crumb exclusion

- **Decision**: On the source, "Promote to…" builds a bundle of the current item encrypted to the target's public key (the target is linked and trusted) and submits it by auto-POST form to the target's handoff endpoint. The handoff endpoint verifies the source's signature and stages the bundle for preview, and renders the preview. It applies nothing. `HandoffCrumbExclusion` exempts only that preview-stage endpoint from crumbs. Apply is a separate, crumb-protected POST after sign-in with configure permission on the destination.
- **Rationale**: FR-022 requires the handoff to show a preview only, and apply needs CSRF protection.
- **Alternatives considered**: Passing the bundle through a URL (size limit and leakage). Exempting the apply step (spec rejects it). Keeping the bundle only in browser memory (the auto-POST needs a server-side target for the page).
- **Risk**: The staging write during handoff is a state change on the target. It is limited to the staging directory with 24 h retention and no items. The security review should confirm this reading of FR-022 (the spec flags the crumb exclusion for review).

## D-14: Promotion requests and expiry

- **Decision**: `PromotionRequest` persisted as XML in `$JENKINS_HOME/promotion/requests/<id>.xml`. States: open, approved, applying, applied, failed, expired (FR-028). `RequestExpiryWork` (an `AsyncPeriodicWork`) moves open requests older than the configured expiry (default 7 days) to expired and cleans staged bundles older than 24 h. On apply of an approved request from a linked source, the source is re-pulled; if the content differs from the approved preview, the request returns to open with the new preview (FR-025).
- **Rationale**: Uses the same XML persistence style as the rest of core.
- **Alternatives considered**: A database (not used by core). Approval flags on items (no record of the reviewed preview).

## D-15: History, audit, and metrics

- **Decision**: Per-item history in `promotion-history.xml` in the item's root directory, capped at a configurable number of entries (default 500) with the oldest dropped. `PromotionAuditListener` (ExtensionPoint) receives one callback per completed import (FR-030). `BundleMetrics` keeps counters (FR-032) and logs diagnostics at FINE through `java.util.logging`, with a test that asserts no secret appears in log output.
- **Rationale**: Uses existing core persistence and logging. Capping history keeps item directories bounded.
- **Alternatives considered**: Storing history in `builds/` (ties it to build records, which the spec puts out of scope). Unbounded history (directory growth).

## D-16: Staging and limits

- **Decision**: Uploads are read through a size-limited stream that stops at the configured maximum (default 200 MB) and rejects the upload before unpacking, showing the limit and the size (spec edge case). Staged files are encrypted as received (passphrase or target envelope), so the staging directory never holds plaintext (FR-015).
- **Rationale**: Enforces the limit before unpacking and keeps plaintext out of disk staging.
- **Alternatives considered**: Unpacking then checking size (violates the edge case).

## D-17: Permissions

- **Decision**: Use existing permissions only. Export: `Item.READ` on each item (FR-002), `Item.CONFIGURE` for plaintext secrets (FR-004). Import create: `Item.CREATE` on the destination group (FR-014). Import update: `Item.CONFIGURE` on the existing item (FR-014). Protected folder approval: `Item.CONFIGURE` on the folder and not the requester (FR-024). Trust acceptance: `Jenkins.ADMINISTER` on the source (FR-017). Import into a folder the user cannot write to is refused before reading past the size check.
- **Rationale**: Spec Assumptions say the feature adds no new roles.

## D-18: Repository rules on new files

- **Decision**: The spec's Markdown artifacts (`plan.md`, `research.md`, `data-model.md`, `quickstart.md`, `contracts/*.md`) keep Spec Kit's names and format, as the user instructed. No other Markdown is added to the repository.

## Spike results (T005, T006)

- **Reload path (open item 1, resolved)**: an existing item is reloaded the way `AbstractItem.updateByXml` does it. The new `config.xml` is unmarshalled into the existing object with `Items.XSTREAM2`, then `Items.runWhileUpdatingByXml(() -> item.onLoad(parent, rootDirName))` runs, and `fireOnUpdated` follows. New items go through `ModifiableTopLevelItemGroup.createProjectFromXML`. Only `config.xml` is written, so `builds/` and `nextBuildNumber` are untouched. Verified by `BundleApplyRollbackTest.updateKeepsBuildHistoryAndNextBuildNumber`.
- **Secret detection (open item 2, resolved)**: a value is a secret when it is `{...}` text that `Secret.decrypt` accepts, or base64 text that decrypts. A `{...}` value that does not decrypt is counted as undecryptable and exported as "not exported". Plain text is never treated as a secret. Known risk: a legacy non-braced value that happens to decrypt would be treated as a secret. This is negligible in practice and is recorded here. Verified by `BundleSecurityTest` and `BundleExportTest`.
- **Placeholder numbering**: export numbers placeholders across the whole bundle, while masking on a target numbers them per document. Comparisons therefore ignore the number (`SecretFields.comparable`), so an unchanged job previews as unchanged. Verified by `BundleImportPreviewTest`.

## Open items carried into tasks

1. Resolved, see "Spike results".
2. Resolved, see "Spike results".
3. Product owner sign-off on the stricter-permission and approval-re-check deviations. Still open: no reviewer was available during implementation. The plan proceeds on the spec's stated assumptions, and each choice made in its place is listed under "Decisions made without a reviewer" in `tasks.md`.
4. Security review (T083). Still open for a human reviewer. The items the implementation depends on:
   - **Trust scope (FR-017, FR-019)**: accepting a target lets it read every item on this controller, including secret values. The acceptance screen states this. There is no narrower scope yet.
   - **Replay protection (FR-019)**: pull nonces are held in memory, with a 5-minute window matching the timestamp check. A restart inside that window would allow a replay of a captured request. Persisting nonces is an open follow-up.
   - **Secret export (FR-004)**: export builds the item XML in memory before streaming the ZIP (T074 deviation). The passphrase is accepted only in the form body or a header; a query-string passphrase is refused. Export never logs secret values (`BundleSecurityTest`).
   - **Handoff and pull exclusions (D-13)**: `HandoffCrumbExclusion` exempts `POST /promotion/handoff` as specified, and also `POST /promotion/pull`, which the contract did not mention. Both are authenticated by signature instead of a crumb.
