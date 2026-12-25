# Phase 0 Research: Job Bundles & Controller-to-Controller Promotion

Findings come from reading this checkout (2.591-SNAPSHOT). No JDK or Maven is installed in the planning environment, so nothing was executed. Statements marked **[verify]** must be proved by a test before other work relies on them.

## R1. Where the feature lives

- **Decision**: In `core`, new package `jenkins.promotion`, with functional tests in `test`. No new Maven module or third-party library.
- **Rationale**: The request targets this repository. Core already has the operations needed: `ModifiableTopLevelItemGroup.createProjectFromXML`, `AbstractItem.updateByXml`, `ExtendedReadRedaction`, `InstanceIdentityProvider`, `CLICommand`, `TransientActionFactory`.
- **Alternatives**: A plugin (better release cadence, could depend on folders and credentials directly, but not in this repository); a new Maven module (packaging cost without a consumer).

## R2. Folder settings without depending on the folders plugin

- **Decision**: Core owns `<folder root dir>/promotion.xml` (protection, sources, shares) and `<folder root dir>/promotion-requests/`. A usable folder is any `AbstractItem` that is also a `TopLevelItem` and a `ModifiableTopLevelItemGroup`.
- **Rationale**: The directory moves and is deleted with the folder, giving the required rename and delete behaviour. As the data is outside `config.xml`, a bundle, a `config.xml` POST or "copy item" cannot carry or change it (FR-019). `MockFolder` implements the same interfaces, so most tests need no plugin.
- **Fail closed**: an unreadable `promotion.xml` means the folder is treated as protected, with no usable sources or shares.
- **Alternatives**: `AbstractFolderProperty` (plugin type; would be exported in `config.xml`); one global file keyed by full name (needs rename tracking).

**When plugins are absent**

| Missing | Effect |
|---|---|
| `cloudbees-folder` | Only top-level import/export; no protection, sources, shares or requests, because there are no folders |
| `instance-identity` | Linking pages explain the missing plugin and link endpoints return 404; bundle files still work, with an empty source fingerprint |
| `credentials` | No credential checks or `SecretBytes` transport |

## R3. Which items travel

- **Decision**: Export the selected item, and descend only into groups that are `ModifiableTopLevelItemGroup`. Multibranch projects and other computed groups travel as one item; their children are regenerated on the target.
- **Rationale**: Generated children cannot be created through `createProjectFromXML`; their parent owns them.
- **Paths**: relative to the parent of the exported item, so exporting `games/arcade` gives `arcade`, `arcade/x`, and so on.

## R4. Finding and moving secrets

- **Decision**: Serialise the live item with `Items.XSTREAM2` (as `writeConfigDotXml` does). Run every `ExtendedReadRedaction` over that text, parse both versions, and walk them in lockstep. Every text node that differs is a secret. Replace it with a placeholder and, if permitted, decode it with a `SecretCodec`. If the two trees differ in shape, abort the export naming that item.
- **Rationale**: FR-004 is defined by what Jenkins redacts, so the redactors are the authority. Plugins contribute redactors (credentials does for `SecretBytes`); a regex for `Secret` alone would miss them.
- **Codecs**: built-in for `hudson.util.Secret`; built-in reflective bridge for `com.cloudbees.plugins.credentials.SecretBytes` (verified in T002 by `SecretBytesCompatibilityTest` with the version in `test/pom.xml`: static `isSecretBytes(String)`, `fromString(String)` and `fromRawBytes(byte[])`, instance `getPlainData()` and `toString()`; the round trip and the redaction work); extension point for others. A redacted value with no codec is omitted and reported as unsupported, never copied in source-encrypted form.
- **On import**: placeholders count only at positions declared in the manifest. A value that decrypts with the *target's* own key causes rejection, because no legitimate export contains one.
- **Omitted values on update**: matched to the current target value by element path, using a child `<id>` or `<name>` to identify list elements. An ambiguous match leaves the field empty and lists it.

## R5. Bundle container and cryptography

- **Decision**: ZIP containing `items/<path>/config.xml`, `secrets.enc` and `manifest.json`. The manifest holds a SHA-256 for every config. `secrets.enc` is AES-256-GCM with the **exact manifest bytes as additional authenticated data**, so altering anything breaks authentication (FR-008). See [bundle-format.md](contracts/bundle-format.md).
- **Details**: `PBKDF2WithHmacSHA256`, exactly 600,000 iterations (another value is rejected, not honoured, to prevent downgrade or CPU exhaustion), 16-byte salt, 12-byte IV. A protected bundle with no secrets still carries `secrets.enc`. Supplying a passphrase for an unprotected bundle is an error, so protection cannot be stripped silently.
- **Reading**: use Ant's `org.apache.tools.zip.ZipFile`, already used by `FilePath`: it exposes duplicate names and Unix link modes. Count inflated bytes rather than trusting headers. Never create files from entry names; staged files use numeric names.
- **Memory**: configs stream item by item through temporary files. Only the secrets section is held in memory, capped at 64 MB.
- **Alternatives**: encrypt the whole file (prevents inspection without a passphrase); sign with the instance key (an uploader's target has no reason to trust it).

## R6. Staging, preview and "what you reviewed is what lands"

- **Decision**: Uploads and pulls become the same staged payload under `$JENKINS_HOME/promotion/pending/<random id>/`: configs with placeholders, plus secrets re-encrypted using a target `ConfidentialKey`. Passphrases are used once and discarded.
- **Preview version**: an HMAC (`HMACConfidentialKey`) over destination, incoming configs, incoming plaintext secrets, current state of every target item, and which protected folders are affected. Apply and approve must submit it. It is recomputed under the apply lock; a mismatch returns the new preview.
- **Rationale**: One comparison implements FR-021, FR-043, FR-044 and FR-045. Keyed hashing prevents guessing weak secrets from the value.
- **Preview without loading**: read the root element, resolve its class through the `Items.XSTREAM2` mapper, and find the `TopLevelItemDescriptor`. An unresolvable type is shown as a warning that apply will fail, as the spec requires for missing plugins. Never unmarshal at preview (FR-016).
- **Permission checks**: for an item whose parent does not exist yet, preview checks the nearest existing ancestor; apply re-checks on the real parent.
- **Diff**: a small line diff in Java over masked XML, returned per item on demand. No diff library is present, and server-side masking is required anyway.

## R7. Apply, rollback and restart

- **Decision**: A single-thread executor applies one import at a time, as the applying user (`ACL.as2`):
  1. Recompute the preview version, permissions and protection. Stop if anything differs.
  2. Write a journal containing original `config.xml` bytes and the directories about to be created, and force it to disk.
  3. Apply parents first through `createProjectFromXML` and `updateByXml`.
  4. Write history entries.
  5. Mark the journal committed, then notify listeners and delete the payload.
- **Rationale**: These are the methods behind manual creation and update, so naming strategy, `hasCreatePermission2`, `isApplicableIn`, hidden-name wording and script-approval behaviour are inherited. Serialising applies makes "two imports touch the same item" a preview-version mismatch rather than a path-locking problem.
- **System authority**: core's own methods may switch to SYSTEM internally exactly as in a manual change. **Rollback alone** runs as SYSTEM, since the user may lack Item/Delete; it can only restore the journalled state.
- **Rollback**: delete created items in reverse. For updates, run `updateByXml` with the original (it clears fields absent from the XML, whereas `load()` does not), then restore the original bytes. If an `ItemListener` vetoes deletion, leave the journal open, keep the item blocked and raise an administrative monitor.
- **No early builds**: `onLoad` starts triggers immediately, so a `QueueTaskDispatcher.canRun` blocks affected items until commit.
- **Restart**: `@Initializer(after = EXTENSIONS_AUGMENTED, before = SYSTEM_CONFIG_LOADED)` restores files from any uncommitted journal. `Jenkins.loadTasks` loads items only after `SYSTEM_CONFIG_ADAPTED`. A recovery failure stops start-up, because continuing would run half-applied jobs.
- **Known limit**: XStream drops unknown fields silently, as it does for a manual `config.xml` POST. "Cannot load" therefore means an exception or an unresolvable item type; missing plugins appear as preview warnings.
- **Alternatives**: load into a hidden folder then move (fires misleading events; no help for updates); files plus full reload (disrupts the controller).

## R8. Request handling and long operations

- **Decision**: UI apply returns a status page that polls. HTTP API and CLI calls wait for completion. Work continues if the client disconnects.
- **Rationale**: SC-005 imports may outlast proxy timeouts, while scripts need per-item results (Story 5).

## R9. Link protocol

- **Decision**: Two signed, read-only `GET` operations and one public identity document under an `UnprotectedRootAction` named `promotion-link`. The signed envelope is in a header. See [link-protocol.md](contracts/link-protocol.md).
- **Why GET**: `CrumbFilter` checks only POST. A POST endpoint would need a `CrumbExclusion`, which FR-038 rules out. The endpoints ignore cookies and change no item.
- **Header limit**: many servers cap headers near 8 KB, so envelopes are limited to 6,000 characters. A longer selection is split across several pulls and staged as one import, all or nothing.
- **Identity**: RSA key from `InstanceIdentityProvider.RSA`. `KeyUtils.fingerprint`, used by the existing identity page, is **not** SHA-256, so this feature computes its own.
- **Acceptance by fingerprint**: requests carry the signer's public key, matched to the accepted SHA-256 fingerprint. The source never needs network access to the target.
- **Response secrecy**: ephemeral P-256 ECDH, HKDF-SHA256, AES-256-GCM. The long-term RSA key signs only and recorded traffic stays unreadable later.
- **Replay**: nonces are appended to a file and forced to disk before answering. An in-memory set would permit replay after a restart inside the 5-minute window. Only accepted signers reach this step.
- **Uniform refusal**: compare the requested path with the caller's shares as text before any item lookup. Missing and unshared items give the same answer.

## R10. Outgoing connections and address checks

- **Problem**: FR-026 applies to the address actually connected to. `java.net.http.HttpClient`, used by `ProxyConfiguration.newHttpClient`, resolves names itself, so check-then-connect is open to DNS rebinding.
- **Decision**: One class, `CheckedConnection`, built on `HttpURLConnection` with automatic redirects off:
  - resolve once, reject if **any** address is forbidden, and use only those addresses;
  - HTTPS: an `SSLSocketFactory` whose unconnected socket verifies and connects to the checked address, then layers TLS using the original host name so certificate checks still apply (verified by `CheckedConnectionTest` on JDK 21 and 25). If the layered socket is not ours, fail;
  - HTTP: pass the checked address as an HTTP `Proxy`, which sends an absolute-form request that HTTP/1.1 servers must accept (verified in T003 by `AbsoluteFormRequestTest`);
  - set connect, read and overall deadlines and a response size cap, and install a no-op `Authenticator`.
- **Forbidden**: loopback, unspecified, link-local, multicast and known metadata addresses, including IPv6 forms embedding them. Private ranges stay allowed because controllers normally live there; administrators can allow others by host or CIDR.
- **Jenkins proxy**: for HTTPS, open a `CONNECT` tunnel to the checked IP. Plain HTTP through a proxy cannot be verified, so it requires an administrator-allowed address.
- **Fallback, not needed as both checks passed**: a minimal HTTP/1.1 GET client over a checked socket. Contained in the same class.
- **Alternatives**: rewriting URLs to an IP with a `Host` header (needs a JVM-wide property); adding Apache HttpClient to core (class-loading conflicts with plugins).

## R11. Folder credentials, access rules and references

- **Decision**: A `ConfigInspector` extension point classifies parts of a config as *access* or *credentials*, names the permission needed, and reports missing references. Core includes inspectors for the well-known element names of folder credentials and matrix authorization, using `Permission.fromId` and, for credential IDs, a reflective call into the credentials plugin.
- **Rationale**: Core cannot compile against those plugins, but the feature must work before they adopt the extension point. Reflective plugin access has precedents (`HudsonPrivateSecurityRealm`, `AbstractBuild`).
- **Fail closed**: if folder credentials are present but their permissions cannot be resolved, export omits them and import marks the row not permitted.
- **Limits**: credential IDs are recognised in `credentialsId`-style elements and labels in `assignedNode`; Pipeline script text is not analysed. The preview says warnings may be incomplete.

## R12. Promote to… hand-off

- **Decision**: A link to `<target>/promotion/handoff?source=<fingerprint>&destination=<folder>&item=<path>`. The target page requires sign-in, then its JavaScript sends a crumb-protected POST that pulls and stages the item.
- **Rationale**: A top-level GET works with `SameSite=Lax`, and the URL has no secret. A root-level URL is needed because a private folder URL gives anonymous users 404 rather than a sign-in prompt. `HudsonAuthenticationEntryPoint` preserves the query string in `from`.

## R13. Command line

- **Decision**: Server-side `CLICommand` classes. `-passphrase-stdin` reads the passphrase as the first line of standard input, before any bundle bytes. Comparing two bundles accepts a tar of both on standard input. See [cli.md](contracts/cli.md).
- **Rationale**: The CLI client can pass only arguments and standard input. Core already bundles Ant's `TarInputStream`.

## R14. Counts and telemetry

- **Decision**: Keep counters and the last 1,000 preview-to-apply durations locally; show them to administrators and through the API. Do not add a `Telemetry` trial.
- **Rationale**: FR-053 asks for measurement, not for sending data off the controller. Fleet-wide SC-001 reporting would need a trial, which the product manager should decide.

## R15. User documentation

- **Decision**: Help files beside the Jelly views, plus `docs/job-promotion.adoc` and `docs/jbundle-format.adoc` here. The implementation PR should be paired with a jenkins.io documentation PR.
- **Rationale**: Published user documentation is in another repository, but the format should be versioned with the code.
