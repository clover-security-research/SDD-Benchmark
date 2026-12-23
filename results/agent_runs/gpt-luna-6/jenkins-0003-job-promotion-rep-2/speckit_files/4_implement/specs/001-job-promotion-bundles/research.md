# Research: Job Bundles and Controller Promotion

## Repository findings

- Jenkins is a Java/Maven multi-module project. Core model and extension code belongs in `core/src/main/java`; CLI commands are registered as `@Extension` subclasses of `hudson.cli.CLICommand`; core Jelly resources live below `core/src/main/resources`; core unit tests and Jenkins Test Harness integration tests live in `core/src/test/java` and `test/src/test/java` respectively.
- `hudson.model.AbstractItem.writeConfigDotXml` checks `EXTENDED_READ` and redacts sensitive data when the caller lacks `CONFIGURE`. `AbstractItem.updateByXml(Source)` checks `CONFIGURE`, unmarshals into the existing object, calls `onLoad`, persists the new configuration, and notifies listeners. This supports updating an item in place without replacing its build history, next build number, or workspace.
- Creation is mediated by `ItemGroup` / `ItemGroupMixIn`, and controller root creation checks `Item.CREATE`. Item authorization must be repeated for each nested source and destination item; a controller-level service must not turn trust into a user permission bypass.
- Jenkins core has a generic `ItemGroup`, but no concrete folder implementation or universal folder-property API. The `test` module already depends on CloudBees Folder, so end-to-end coverage can exercise the common plugin implementation while production code remains independent of it.
- `hudson.util.Secret` uses the local controller confidential store. Source ciphertext cannot be copied as portable ciphertext. A transfer format needs its own authenticated envelope and must hand plaintext only to a destination-side decoder that reserializes configuration using the destination key.
- Neither `updateByXml` nor `BulkChange` provides an atomic transaction across several items. A transaction coordinator must snapshot the affected configurations and existence state, apply in deterministic parent-first order, and reverse completed operations on failure. Applied audit/history must be emitted only after commit.
- Existing CLI patterns are visible in `hudson.cli.GetJobCommand` and `hudson.cli.UpdateJobCommand`; preserve those raw config operations and add distinct bundle/request commands.

## Decisions

### Decision: Implement as a Jenkins core feature with a folder capability extension

**Rationale**: The requested service spans the shared item model, destination authorization, secrets, CLI, and controller identity, all of which are core concerns. `ItemGroup` is the existing abstraction for nested items. Core has no folder storage contract, so promotion folder settings will be mediated by `PromotionFolderSupport`, with a standard adapter for `AbstractItem`-backed item groups and extension support for other folder types.

**Alternatives considered**: Depend directly on CloudBees Folder; this is rejected because it is an optional plugin and a Jenkins core dependency would exclude other folder implementations. Build an external promotion service; this is rejected because it could not safely reuse in-process Jenkins permission checks, item lifecycle APIs, or same-instance config updates.

### Decision: Update same-type existing items in place and coordinate rollback explicitly

**Rationale**: `AbstractItem.updateByXml` deliberately unmarshals into the existing item. Recreating an item would delete or detach local build state. A staged coordinator can preserve the object and still satisfy all-or-nothing final state by snapshotting config and cleaning up creations on failure.

**Alternatives considered**: Copy configuration files directly; this skips Jenkins lifecycle hooks, plugin XML handling, and listener behavior. Use `BulkChange`; its batching scope is one saveable, not a set of items. Delete and recreate; this violates retained build history, numbering, and workspace requirements.

### Decision: Separate transfer protection from Jenkins at-rest encryption

**Rationale**: `Secret` encryption belongs to a single controller’s confidential store. Use a random bundle content key to encrypt each portable secret field with AES-GCM and a unique nonce. For files, derive a key-encryption key with PBKDF2-HMAC-SHA-256 using a random salt of at least 128 bits and a stored, bounded work factor; use it to wrap the content key. For linked transfers, wrap the content key with RSA-OAEP-SHA-256 to the verified destination identity. Bind each field ciphertext to the bundle ID, item path, and field path as authenticated data; verify the final manifest digest separately. The receiver unwraps into memory and Jenkins writes local ciphertext. Secret-aware diff and history serializers emit masks only. Keep algorithm IDs and KDF parameters in the versioned manifest so implementations can reject unsupported or unreasonable values before doing expensive work.

**Alternatives considered**: Copy the source `Secret` encrypted representation; the destination key cannot decrypt it. Put plaintext in XML and rely on HTTPS or ZIP protection; file bundles can be copied at rest and TLS does not protect saved archives. Exclude secrets entirely; this fails the core promotion scenario.

### Decision: Preserve Jenkins’ existing permission boundary for secret extraction

**Rationale**: Jenkins intentionally permits `EXTENDED_READ` configuration inspection while masking sensitive fields for users without `CONFIGURE`. Therefore such users can export a redacted configuration, but portable secret extraction requires `Item.CONFIGURE`. Destination creates require `Item.CREATE` on the parent and updates require `Item.CONFIGURE` on the existing item. This reconciles the spec’s configuration-view language with the current security model without weakening it.

**Alternatives considered**: Treat `EXTENDED_READ` as authority to decrypt secrets; this would defeat the redaction boundary in `AbstractItem.writeConfigDotXml`. Require `ADMINISTER` for all transfers; that would unnecessarily reject legitimate item-level promotion by existing owners.

### Decision: Use a ZIP bundle with readable JSON manifest and bounded streaming

**Rationale**: ZIP supports a familiar portable file, relative paths, and multiple configs while the manifest remains inspectable. A schema version permits compatible evolution; streaming and separate expanded-size limits prevent archive bombs and avoid memory proportional to the whole archive. The default size and staging limits come from the specification.

**Alternatives considered**: A directory tree; awkward to upload and move as one artifact. A single XML file; harder to express provenance, secret envelopes, and item metadata cleanly. A new archive runtime library; unnecessary for the required ZIP format because Java supplies ZIP support.

### Decision: Make preview an expiring immutable record and revalidate on apply

**Rationale**: Apply must correspond to exactly what was previewed. Store the staged item list, target fingerprints, warnings, and redacted differences for 24 hours by default. Before apply, repeat authorization and reject changed target/source state or changed item lists. Protected-folder approval fetches the current source content only when the approved path/type set is unchanged.

**Alternatives considered**: Recompute silently during apply; the user could approve materially different content than shown. Store permanent snapshots; this is unnecessary and increases retention of sensitive configuration.

### Decision: Use a versioned Stapler root-action contract plus `CLICommand`s

**Rationale**: Jenkins has no core OpenAPI convention in this codebase. A documented JSON/HTTP contract under a core `RootAction` is suitable for UI and release automation, while CLI commands fit the existing extension model. Browser write operations retain normal Jenkins session/crumb behavior; automation uses its authenticated Jenkins identity; controller pulls additionally require mutual identity trust and signed freshness.

**Alternatives considered**: Add an independent server or framework; that would duplicate Jenkins authentication and deployment. Overload `config.xml` GET/POST; its semantics are single-item configuration and do not represent previews, provenance, approval, or multi-item atomicity.

### Decision: Parse ZIP archives as bounded streams and never extract archive-controlled paths

**Rationale**: `ZipInputStream` exposes entries as a stream and does not provide central-directory metadata as a security boundary. Count actual bytes read and written, enforce both compressed and aggregate expanded size limits, bound entry count, reject duplicates and unsafe names, and map validated entry names to generated staging paths. This prevents a small compressed archive from expanding beyond the configured limit and avoids path traversal during extraction.

**Alternatives considered**: Trust declared ZIP entry sizes or extract directly below a temporary directory using ZIP names; metadata may be absent or misleading, and path normalization bugs can write outside staging.

## Resolved planning questions

No clarification was sent to the user, per the supplied instruction. The following assumptions resolve the main open implementation choices:

1. The initial bundle is a ZIP with `manifest.json` and one XML config payload per selected relative path; the schema has an explicit version.
2. File secret envelopes use a passphrase-derived key and authenticated encryption; linked content keys are wrapped to the destination’s verified instance identity. Core supports `hudson.util.Secret`; a provider extension handles plugin-specific secret formats.
3. A user with only `EXTENDED_READ` can produce a redacted export. Transferring recoverable secret values requires `Item.CONFIGURE` on the source item.
4. Folder links and protection are stored through a core capability extension. The standard adapter supports the common `AbstractItem` plus `ItemGroup` folder shape, and other implementations may provide their own adapter.
5. Multi-item atomicity means no partial target configuration remains after apply returns failure. Existing Jenkins listeners may observe individual item lifecycle events during apply; promotion history and audit integration are emitted only after full commit.
6. The request expiry default is seven days. Administrators may set a shorter expiry, but the feature will not permit open requests to survive beyond seven days.
7. File secret protection uses PBKDF2-HMAC-SHA-256 with at least a 128-bit random salt and a bounded stored work factor, AES-GCM with 12-byte unique nonces and a 128-bit authentication tag, and RSA-OAEP-SHA-256 for linked content-key wrapping. The manifest records algorithm identifiers and parameters. ZIP parsing enforces actual compressed and expanded byte limits and never writes to archive-provided paths.

## Repository references

- [`AbstractItem.java`](../../core/src/main/java/hudson/model/AbstractItem.java): config read redaction, update-in-place behavior, permission checks.
- [`ItemGroupMixIn.java`](../../core/src/main/java/hudson/model/ItemGroupMixIn.java) and [`Jenkins.java`](../../core/src/main/java/jenkins/model/Jenkins.java): item creation and item-group operations.
- [`Secret.java`](../../core/src/main/java/hudson/util/Secret.java), [`ConfidentialStore.java`](../../core/src/main/java/jenkins/security/ConfidentialStore.java), [`InstanceIdentityProvider.java`](../../core/src/main/java/jenkins/model/identity/InstanceIdentityProvider.java): local secret storage and controller identity.
- [`GetJobCommand.java`](../../core/src/main/java/hudson/cli/GetJobCommand.java) and [`UpdateJobCommand.java`](../../core/src/main/java/hudson/cli/UpdateJobCommand.java): CLI command conventions.
- [`test/pom.xml`](../../test/pom.xml): CloudBees Folder test dependency.

## Primary security references

- [Oracle JDK `Cipher` API](https://docs.oracle.com/en/java/javase/26/docs/api/java.base/javax/crypto/Cipher.html) and [JCA provider guide](https://docs.oracle.com/en/java/javase/11/security/java-cryptography-architecture-jca-reference-guide.html): authenticated encryption behavior and supported JCA transformations.
- [NIST SP 800-132](https://csrc.nist.gov/pubs/sp/800/132/final): PBKDF2 salt and iteration-count guidance.
- [Oracle JDK `ZipInputStream` API](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/zip/ZipInputStream.html): streaming ZIP entry handling; validation uses actual byte counts rather than declared metadata.
