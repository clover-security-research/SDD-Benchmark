# Research: Job Bundles and Promotion

## Repository Findings

- This checkout is Jenkins' Maven multi-module repository. `pom.xml` includes `core`, `war`, `test`, and `cli`; Java core classes live under `core/src/main/java`, UI resources under `core/src/main/resources`, and controller-level tests under `test/src/test/java`.
- Item persistence and lifecycle are centered on `hudson.model.AbstractItem`, `Item`, `ItemGroup`, and `ModifiableItemGroup`. Folder implementations may come from plugins, so the feature must use those interfaces instead of assuming a core folder class.
- `AbstractItem.updateByXml(Source)` applies configuration to the existing item and keeps its item identity and separate build directories. `Job` stores the next build number separately. Replacing an existing job or copying over its directory would violate history/build/workspace retention. The existing XML update path alone is not a transaction for multiple items; failures during load can happen after mutation.
- Jenkins secret ciphertext is tied to the local controller key (`hudson.util.Secret` and `CryptoConfidentialKey`). Existing extended-read redaction is a useful precedent, but a portable export must not reuse source ciphertext. `ExtendedReadSecretRedaction` is not sufficient for an export that must carry secret values.
- Jenkins has `ConfidentialKey`, `HMACConfidentialKey`, and `RSADigitalSignatureConfidentialKey` primitives, controller identity support under `jenkins.model.identity`, permission constants on `hudson.model.Item`, and proxy-aware outbound HTTP client support on `hudson.ProxyConfiguration`.
- Existing UI and API patterns use Stapler `doX` methods, permission checks, `@RequirePOST` on mutations, Jelly resources, and Jenkins authentication. Existing tests use JUnit/JenkinsRule, including `CreateItemTest`, `AbstractItemTest`, `ItemGroupMixInTest`, and `NewJobCopyFromTest` as nearby examples.
- `.specify/memory/constitution.md` is the untouched Spec Kit placeholder and contains no effective project principles or gates.

## Decisions

### Decision: Implement in Jenkins core

**Rationale:** Import/export must operate on core item types, Jenkins' own secret abstraction and controller identity, and normal item persistence/listener lifecycles. Core is included in the main Jenkins WAR, while test harnesses already exercise it through `JenkinsRule`.

**Alternatives considered:** A standalone plugin could add UI and protocol endpoints, but it would complicate access to stable item lifecycle behavior and would make this core-level feature dependent on external installation. A new Maven module would add packaging and dependency overhead without a distinct deployable boundary.

### Decision: Preserve updates through in-place item configuration updates

**Rationale:** `AbstractItem.updateByXml` updates the existing object. Job build records, workspace, and next-build-number data are stored separately from job configuration, so retaining the existing item and path preserves the destination data required by the spec.

**Alternatives considered:** Delete/recreate or directory replacement can discard history, build-number state, and workspace contents. Raw `config.xml` replacement skips item loading and lifecycle behavior. For multi-item imports, the existing single-item update API needs transaction coordination because it can mutate state before failing.

### Decision: Stage the complete import and journal changes before commit

**Rationale:** FR-005 requires all-or-nothing behavior even when an item fails during load. A staged preview makes parsing, path validation, comparisons, and warnings observable before apply. A durable journal plus recovery snapshots permits restoration after runtime failures or controller restart. Promotion history and audit integrations are notified only after all selected item changes succeed.

**Alternatives considered:** Applying sequentially and stopping on first failure leaves partial changes. A purely in-memory rollback cannot recover from process termination. Replacing all item directories is unsafe because those directories also contain non-configuration state.

**Implementation point to resolve:** Integrate transaction behavior with Jenkins item callbacks, save events, and plugin-defined `onLoad` side effects. The current single-item update method notifies item/save listeners as it saves; the feature must defer promotion/audit publication until the complete transaction commits and define how other callbacks are rolled back or recovered.

### Decision: Define a versioned archive with separately encrypted secret values

**Rationale:** Use a ZIP-compatible container with `manifest.json`, per-item `config.xml`, and an authenticated encrypted secret payload. The manifest records format version, relative paths/types, source identity and export metadata, plugin versions, checksums, and secret references. Strip source-controller ciphertext from portable config and resolve secret references into fresh destination `Secret` values on import. AES-GCM plus PBKDF2-HMAC-SHA-256 and random salt/nonce provide confidentiality and integrity using JDK cryptography APIs. Require a passphrase for file-based export/import as FR-002 states. Linked transfers use the authenticated HTTPS trust channel; destination persistence uses its own local key.

**Alternatives considered:** Copying encrypted Jenkins values fails across controllers because the ciphertext is local-key bound. Plaintext values or preview files leak secrets. Encrypting with a fixed application key would not provide a user-controlled portable bundle. A new cryptography dependency is unnecessary unless the chosen JDK/provider support is insufficient.

**Implementation point to resolve:** Jenkins configuration is plugin-extensible; secret-aware serialization must identify actual `Secret` values without accidentally treating unrelated encrypted-looking strings as Jenkins secrets. Tests should cover core and representative plugin-owned secret-bearing XML, including malformed or undecryptable data.

### Decision: Use authenticated Stapler JSON operations for web and automation

**Rationale:** Jenkins already exposes authenticated Stapler endpoints and item APIs. Sharing the preview/apply/request services between endpoints and Jelly UI keeps authorization and validation consistent. Automation can use normal user/API-token identities and the same permission checks. POST-only mutations follow current Stapler conventions and Jenkins CSRF behavior.

**Alternatives considered:** A bespoke unauthenticated transfer protocol would duplicate authorization and identity handling. A separate CLI-only workflow does not satisfy web use and would create a second contract. A generated OpenAPI stack is not the repository's current interface convention.

### Decision: Link controllers through accepted identities and signed, fresh requests

**Rationale:** Existing Jenkins identity/signature primitives can bind a source link to an accepted controller identity. The source should return only requested items after validating a signature over canonical request fields, destination identity, timestamp, and nonce; replay state and freshness limits prevent re-use. The initiating user authenticates separately to the destination.

**Alternatives considered:** Shared static tokens are harder to rotate and identify securely. Trust-on-first-use without explicit source administrator acceptance violates FR-007. User credentials forwarded to the source violate the spec's account-separation requirement.

### Decision: Treat redirects and bundle inputs as untrusted

**Rationale:** The spec permits redirects but requires a clear rejection of proxy/sign-in pages. Jenkins provides proxy-aware HTTP clients; promotion code must also limit redirects, time, and body size, verify each target remains in policy, and validate the final controller identity. Archives need path traversal, entry-count, compressed/expanded-size, type, checksum, and malformed XML checks before any item change.

**Alternatives considered:** Trusting the URL after one identity check permits redirect-based access to unexpected hosts. Extracting archive entries directly into item directories enables path traversal and overwrites state outside the bundle scope.

### Decision: Keep approvals and history as controller-managed promotion records

**Rationale:** Folder-scoped protected state, review requests, seven-day expiry, refresh, approver identity, and per-item history need durable records independent of an item's mutable config. Store records under a dedicated `$JENKINS_HOME` subdirectory and avoid placing them under job build/workspace paths. Global defaults belong in Jenkins global configuration.

**Alternatives considered:** Encoding request state only in the item's `config.xml` couples approval lifecycle to item edits and cannot naturally track multi-item requests. A system outside Jenkins would break native authorization and attribution.

## Resolved Technical Questions

- **Portable format:** Versioned ZIP-compatible archive; JSON manifest plus XML per item and encrypted secret payload.
- **Cryptographic envelope:** AES-GCM with random salt/nonce and PBKDF2-HMAC-SHA-256 key derivation; passphrase required for file bundles. Verify implementation parameters against the supported Jenkins JDK and security review before coding.
- **Linked authentication:** Controller identities, accepted source identity, signed canonical destination request, timestamp/nonce freshness, and HTTPS transport.
- **Atomic application:** Durable staging/journal and recovery-aware coordinator around item creation/in-place update; history and promotion audit events after commit.
- **Automation interface:** Authenticated Stapler JSON endpoints sharing service-layer authorization with the browser flow.
- **Bundle limits:** Default 200 MB maximum for the upload and expanded aggregate content; 24-hour staging retention; seven-day request expiry.
- **Constitution gates:** None are specified because the constitution file is still a placeholder.
