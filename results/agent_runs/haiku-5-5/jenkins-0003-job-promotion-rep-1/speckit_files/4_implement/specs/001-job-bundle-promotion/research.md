# Research: Job Bundles & Controller-to-Controller Promotion

**Feature**: 001-job-bundle-promotion | **Plan**: [plan.md](plan.md) | **Spec**: [spec.md](spec.md)

This file records the Phase 0 decisions. Each entry gives the decision, the rationale, and the alternatives considered. No `NEEDS CLARIFICATION` marker is left open; the points the spec left to planning are resolved here.

## Context gathered from the repository

- The repository is Jenkins core (`pom.xml`, revision `2.591-SNAPSHOT`, Maven multi-module: `core`, `cli`, `test`, `war`, `websocket`, `bom`).
- Java source lives under `core/src/main/java`, Stapler/Jelly views under `core/src/main/resources`, tests under `core/src/test/java` (JUnit 5 Jupiter, as in `core/src/test/java/hudson/cli/ListJobsCommandTest.java`).
- Formatting is enforced by Spotless (`pom.xml`, Eclipse-style Java formatter with import ordering and unused-import removal) and Checkstyle (`src/checkstyle/`).
- Existing building blocks that the feature reuses:
  - `hudson.util.Secret` (`core/src/main/java/hudson/util/Secret.java`): `Secret.fromString`, `Secret.decrypt`, `Secret.ENCRYPTED_VALUE_PATTERN`, and the XStream `ConverterImpl` that serializes secrets in `config.xml`.
  - `jenkins.security.ConfidentialStore`, `CryptoConfidentialKey`, `RSAConfidentialKey`, `RSADigitalSignatureConfidentialKey` (`core/src/main/java/jenkins/security/`): master-key crypto and RSA signing.
  - `jenkins.model.identity.InstanceIdentityProvider` and `IdentityRootAction`: the controller's RSA identity, used for fingerprints.
  - `hudson.model.ItemGroupMixIn.createProjectFromXML` (line 276) for creating an item from XML; `hudson.model.AbstractItem.updateByXml(Source)` (line 951) for updating configuration without touching run records.
  - `hudson.model.Job.nextBuildNumber` (persisted in the job's `nextBuildNumber` file, `Job.java:173`, `:240`), which `updateByXml` does not touch.
  - `hudson.cli.CLICommand` (name derived from class name, e.g. `CopyJobCommand` -> `copy-job`; `CLICommand.java:178`) and existing job commands `GetJobCommand`, `CreateJobCommand`, `UpdateJobCommand`, `CopyJobCommand`.
  - `hudson.security.csrf.CrumbExclusion` (extension point) for the browser handoff.
  - `hudson.model.PeriodicWork` for staging cleanup and request expiry.
- Not present in core: a "folder" type. Folders (`ComputedFolder`, `Folder`) come from the Folders plugin. Core only has the `ItemGroup` / `ModifiableTopLevelItemGroup` abstractions.
- `.specify/memory/constitution.md` is still the unfilled template (all `[PRINCIPLE_*]` placeholders). No constitutional gates can be evaluated. See the Constitution Check in [plan.md](plan.md).

---

## R1. Where the feature is implemented

**Decision**: Implement in this repository (Jenkins core), in a new package `jenkins.bundle`, with CLI commands in `hudson.cli` and views in `core/src/main/resources/jenkins/bundle/`.

**Rationale**: The user asked for the plan to be built in this repository. The requirements depend on core-only pieces: the controller identity, the `Secret` converter, the CLI framework, the CSRF exclusion mechanism, and `updateByXml` semantics. Keeping the logic in core lets the feature work with any folder implementation, because it is written against `ItemGroup` rather than the Folders plugin.

**Alternatives considered**:
- A separate plugin repository. Rejected for this step because the user asked for this repository, and because the identity and CSRF hooks needed for linked promotion are core-only.
- Depending on the Folders plugin for a `Folder` type. Rejected: core has no such type, and it would make core depend on a plugin.

**Risk recorded**: Shipping this in core makes it part of every release, and the spec says the feature has no feature flag (FR-047). Recorded for the design review in [plan.md](plan.md).

---

## R2. Bundle container format

**Decision**: A ZIP archive (`.zip`, the file name extension is the user's choice; the content type is `application/zip`) with this layout:

```text
manifest.json              # plain JSON, FR-002 fields
secrets/verifier.bin       # encrypted known constant, used to detect a wrong passphrase
secrets/<n>.bin            # one encrypted secret value per file
items/<relative-path>/config.xml   # one configuration per item, at its relative path
```

Items are written as individual entries, so the exporter streams them one at a time.

**Rationale**: ZIP is supported by every platform and by the `zip` tools operations teams already use, which meets FR-005 (inspectable with their own tools). Per-entry files allow streaming for the 300+ job case (SC-007) and keep memory bounded. JSON for the manifest and plain XML for items keep the format readable.

**Alternatives considered**:
- A single XML document holding all items. Rejected: it must be built in memory for a 300-job tree, and the secret section would be mixed into configuration.
- A tar archive. Rejected: ZIP is the more common format for operations tooling on the target platforms.

---

## R3. Passphrase protection of secret values

**Decision**:
- Key derivation: PBKDF2-HMAC-SHA256, 600 000 iterations, 16-byte random salt stored in `manifest.json`. Key length 256 bits.
- Each secret value: AES-256-GCM with a fresh 12-byte random nonce, stored as `nonce || ciphertext || tag`. The verifier entry holds a fixed known plaintext encrypted the same way.
- Import order: derive the key, decrypt the verifier. If the tag check fails, refuse the whole import (FR-011) before any item is touched.

**Rationale**: The JDK ships these primitives (`javax.crypto.SecretKeyFactory`, `AES/GCM/NoPadding`), so no new dependency is needed. GCM authenticates the data, so a corrupted or truncated bundle is detected as well as a wrong passphrase (spec Edge Cases). PBKDF2-HMAC-SHA256 and AES-GCM are FIPS-approved algorithms, which matters because the repository contains `jenkins.security.FIPS140`.

**Alternatives considered**:
- Reusing the controller master key (`CryptoConfidentialKey`) for bundles. Rejected: it would make the bundle readable only by the controller that wrote it, and it would make the passphrase meaningless (FR-004 requires the passphrase to protect the secrets).
- Scrypt or Argon2. Rejected: not in the JDK; adds a dependency with no benefit over PBKDF2 for this threat model.

---

## R4. Finding secret values inside a configuration

**Decision**: Do not scan configuration text for values that look like secrets. Instead, hook the existing `Secret.ConverterImpl` (`core/src/main/java/hudson/util/Secret.java`, `ConverterImpl`). During an export, a thread-local sink is active while the item's configuration is serialized. The sink records each plaintext secret, gives it an index `n`, and writes the placeholder `{bundle-secret:n}` into the XML in place of the encrypted value. During an import, the converter maps each placeholder to the value decrypted from the bundle, re-encrypts it with `Secret.fromString` for the target, and then writes it.

**Rationale**: `Secret.ENCRYPTED_VALUE_PATTERN` (`\{?[A-Za-z0-9+/]+={0,2}}?`) matches almost every alphanumeric string, so pattern-scanning the XML would both miss real secrets and misidentify ordinary values. Using the converter follows the exact serialization path that marks a value as a secret, so it covers every field type (including `PasswordParameterDefinition` defaults and SCM passwords).

**Alternatives considered**:
- Regex over the XML text. Rejected for the false-positive reason above.
- Walking the Java object graph with reflection. Rejected: more fragile and slower than the converter path.

**Open point for tasks**: Confirm the converter hook also fires for the `config.xml` written by `Items.XSTREAM2` used by `updateByXml`. The task list includes a test for this.

---

## R5. Preview and the "no change before Apply" guarantee

**Decision**: A preview is computed from the parsed bundle and the target state, without writes. The preview is stored as a staged record (`$JENKINS_HOME/promotion/staging/<previewId>/`) holding the parsed bundle, the item list, and a SHA-256 hash of each target `config.xml` observed at preview time. Apply reads the staged record, recomputes the hashes, and refuses with "re-preview required" if any hash differs (FR-017). Staged records are removed after 24 hours (FR-046 default).

**Rationale**: Hash-checked apply is the simplest way to meet FR-017 ("concurrent changes ... refused or re-previewed") without holding locks across a user's think time. The preview is pure reads, so SC-004 holds by construction.

**Alternatives considered**:
- Lock the target items from preview to apply. Rejected: a user closing the page would hold a lock until the timeout.
- Re-run the full preview at apply. Rejected: a changed target would be silently applied; the user must confirm what they saw.

---

## R6. All-or-nothing apply

**Decision**: Apply runs under a per-item lock (striped `ReentrantLock` keyed by item full name, acquired in sorted order to avoid deadlocks). For each item, the apply records the prior state (prior `config.xml` bytes, or "did not exist") before writing. If any item fails, every item already written by this import is restored from its record, and items created by the import are deleted. The result reports the failure and the list of rolled-back items.

**Rationale**: Matches FR-016 and the edge case "one item fails to load during apply". Rollback at the file level is simpler than database transactions, because Jenkins stores items as files under `$JENKINS_HOME`.

**Alternatives considered**:
- Write everything to a temporary directory and rename at the end. Rejected: renames across a folder tree are not atomic and the item registry in memory would still need reloading.

---

## R7. Preserving build history and build numbering

**Decision**:
- Update an existing item with `AbstractItem.updateByXml(Source)` for its configuration only. It does not touch `builds/`, the `nextBuildNumber` file, or the workspace.
- Create a new item with `ItemGroupMixIn.createProjectFromXML`. The `nextBuildNumber` is whatever the target assigns (FR-015): the source's number is never copied because the bundle does not contain it.
- Folder settings (FR-014) are updated with `updateByXml`; items inside the folder that are not in the bundle are not touched.

**Rationale**: These are the existing core paths that Jenkins itself uses when a user edits a configuration, so they already preserve the runtime directories.

**Alternatives considered**:
- Deleting and recreating items. Rejected by the spec (User Story 2).

---

## R8. Controller-to-controller trust and signing

**Decision**:
- Each controller's identity is its existing instance RSA key pair (`InstanceIdentityProvider`). The fingerprint is the SHA-256 digest of the DER-encoded public key, shown in hex groups.
- A source link is pending until the source administrator accepts the target's fingerprint on the source (FR-022). Acceptance creates a `TrustedController` record on the source.
- Each request from target to source carries headers: the target's identity fingerprint, a Unix timestamp (milliseconds), and an RSA-SHA256 signature over the method, path, query, timestamp and body SHA-256. The source rejects requests whose timestamp is more than 5 minutes from its clock (FR-025) or whose fingerprint is not trusted.
- Pulled bundles protect secret values for the target's public key: a random AES-256-GCM content key encrypts the secrets section, and the content key is wrapped with RSA-OAEP (SHA-256) for the target. The target unwraps with its private key, so no passphrase is needed (FR-027).

**Rationale**: Reuses the identity and RSA key infrastructure Jenkins already has. A hybrid RSA-OAEP plus AES-GCM is the standard way to protect a variable-size payload to a public key. Timestamp windows bound replay (FR-025).

**Alternatives considered**:
- Using the existing `RSADigitalSignatureConfidentialKey.sign` string signature. Rejected as the sole mechanism: it signs a string, so the design still needs a canonical request form, which the contract defines explicitly.
- Sending the user's credentials to the source. Rejected: the spec forbids it (FR-026).
- Mutual TLS. Rejected: operationally heavier than the fingerprint-acceptance model the spec asks for.

**Risk recorded**: A nonce cache is not added; replay is limited to the 5-minute window, and the apply path is additionally idempotent with respect to the hash check (R5). Recorded in the contract.

---

## R9. Browser handoff ("Promote to…") and CSRF

**Decision**: The source builds a handoff URL on the target that points at the target's import preview page and carries a one-time token referencing a pulled or uploaded bundle staged on the target. A `CrumbExclusion` (`hudson.security.csrf.CrumbExclusion`) exempts only the handoff *preview* route (GET) from crumb checking (FR-030). The handoff route still requires the user to be authenticated and holds the same permission checks as import (FR-031). **Applying** always requires a crumbed POST from the preview page, so the exemption cannot be used to apply a change cross-site.

**Rationale**: The spec requires the browser handoff to be exempt from crumb checks (FR-030) but also requires that no change happens without confirmation (User Story 4 and SC-004). Separating the preview from the apply meets both.

**Alternatives considered**:
- Exempt the apply endpoint too. Rejected: it would allow a cross-site page to apply a change under a victim's session.

---

## R10. Protected folders, source links, and the storage of new state

**Decision**: Core has no folder type, so the feature stores its state under `$JENKINS_HOME/promotion/` as XML via `XmlFile`, keyed by full item name, and registers an `ItemListener` to update keys on rename and delete:
- `protected-folders.xml`: protected folder marks (FR-034).
- `links/<folder-full-name-hash>.xml`: source links per folder.
- `trusted-controllers.xml`: accepted controllers on a source.
- `requests/<requestId>/request.xml`: promotion requests (FR-035 to FR-041).
- `staging/<id>/`: staged bundles and previews.
- Per-item history in `<item root dir>/promotion-history.xml` (FR-042, FR-043), so it is removed with the item.

**Rationale**: Keeps the feature independent of any folder plugin, and each store is small and inspectable. Per-item history follows the item's lifecycle.

**Alternatives considered**:
- A protected property on the folder config. Rejected: core `ItemGroup` has no property mechanism, and the Folders plugin is not in core.
- A database. Rejected: Jenkins has no database layer; XML files are the convention.

---

## R11. Export of large trees (streaming versus in-memory)

**Decision**: Stream. The exporter walks the tree depth-first and writes each item as a ZIP entry as it goes, flushing the response. The manifest is written last and lists all items, so it is buffered only as a list of paths and types. The size limit (FR-046, default 200 MB) is checked against the bytes written; the export stops with the limit stated if exceeded.

**Rationale**: Resolves the spec's open question on large exports (spec Assumptions) in favour of streaming, because SC-007 requires 300+ jobs in a single operation.

**Alternatives considered**:
- Build the whole archive in memory. Rejected: unbounded memory for large folders.

**Open point for tasks**: The ZIP manifest is written last, so a consumer that reads only the start of the file cannot see it. Import reads the central directory of the ZIP, which handles this, so the decision is safe.

---

## R12. Extension points for missing references

**Decision**: Add an extension point `jenkins.bundle.BundleReferenceChecker` with a core implementation that checks plugins (by `plugin="name@version"` attributes in the configuration) and label expressions (against known labels). Other plugins (for example a credentials plugin) contribute a checker that reports missing credential IDs. Findings are warnings in the preview and never block the import (FR-019).

**Rationale**: Core cannot know about credential stores, and the spec excludes credential contents (FR-006). An extension point keeps the core free of plugin dependencies.

**Alternatives considered**:
- Hard-coding `credentialsId` lookups in core. Rejected: core would have to know the credentials API.

---

## Summary of resolved points

| Spec item | Resolved in |
|---|---|
| Large exports: streamed or in-memory (Assumptions) | R11 |
| Build numbering on create (Assumptions) | R7 |
| Plugin version differences as warnings (Assumptions) | R12 |
| Passphrase handling and PBKDF2/AES-GCM | R3 |
| Secret re-protection for target | R4, R8 |
| Concurrency and all-or-nothing | R5, R6 |
| Browser handoff and CSRF | R9 |
| Where state is stored | R10 |
