# Phase 0 Research: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every item below was decided from the specification and from the code in this repository, and each is recorded here so it can be reviewed. Items marked **Review** are the ones most worth a second look.

## Facts established from the repository

| Fact | Where | Consequence |
|------|-------|-------------|
| Core is Java, built with Maven, tested on JDK 21 and 25 | `Jenkinsfile`, `pom.xml` | Java 21 language level; JDK crypto (`AES/GCM`, `PBKDF2WithHmacSHA256`, `RSASSA-PSS`, EC P-256 `ECDH`) is available without new dependencies |
| Core has no folder type. Folders come from the `cloudbees-folder` plugin; core only knows `ItemGroup`, `ModifiableTopLevelItemGroup`, `DirectlyModifiableTopLevelItemGroup` | `core/src/main/java/jenkins/model/` | The feature treats "folder" as any `AbstractItem` that is a `ModifiableTopLevelItemGroup`, plus the `Jenkins` root |
| `AbstractItem.updateByXml(Source)` checks `Item.CONFIGURE`, unmarshals into the live object, refuses a different item class, calls `onLoad`, and writes `config.xml` last | `core/src/main/java/hudson/model/AbstractItem.java` | In-place update keeps builds, `nextBuildNumber` and workspace because only `config.xml` is replaced. A failed update leaves the file untouched but the in-memory object possibly dirty, so rollback must reload from disk |
| `ItemGroupMixIn.createProjectFromXML` checks `Item.CREATE`, the naming strategy, `Jenkins.checkGoodName`, descriptor applicability and `hasCreatePermission2`, and removes its directory on failure | `core/src/main/java/hudson/model/ItemGroupMixIn.java` | Creating through it gives exactly the by-hand validation required by FR-012 |
| A user with `Item.EXTENDED_READ` but not `Item.CONFIGURE` gets `config.xml` passed through every `ExtendedReadRedaction`; the built-in one replaces each `>…<` text that matches `Secret.ENCRYPTED_VALUE_PATTERN` **and** decrypts with `Secret.decrypt` | `AbstractItem.writeConfigDotXml`, `jenkins/security/ExtendedReadSecretRedaction.java` | The same rule defines "a stored secret value" for bundles (FR-004) |
| `CrumbFilter` checks only `POST` requests and consults `CrumbExclusion` extensions | `core/src/main/java/hudson/security/csrf/CrumbFilter.java` | Any POST endpoint added without a `CrumbExclusion` is protected automatically |
| The controller identity is an RSA key pair from `InstanceIdentityProvider.RSA`; the implementation is the detached `instance-identity` module (a test dependency of `test/`, not part of `core/`). `IdentityRootAction` shows an MD5-based fingerprint | `core/src/main/java/jenkins/model/identity/` | The key is reused, the MD5 fingerprint is not (FR-028). The key may be absent |
| Outbound HTTP uses `ProxyConfiguration.newHttpClientBuilder()` / `newHttpRequestBuilder(URI)` | `core/src/main/java/hudson/ProxyConfiguration.java` | Used for all controller-to-controller calls, so the corporate proxy is honoured |
| CLI commands are `@Extension` subclasses of `hudson.cli.CLICommand` with args4j fields; stdin/stdout are remoted, arguments are sent to the server | `core/src/main/java/hudson/cli/` | A passphrase must not be an argument (FR-006) |
| Integration tests live in `test/src/test/java` (JUnit 5 `@WithJenkins` is the majority style); `cloudbees-folder`, `credentials`, `matrix-auth` and `instance-identity` are available there as test dependencies | `test/pom.xml` | Real folders, folder credentials and a real identity can be exercised in tests |
| Front-end code is under `src/main/js` and `src/main/scss`, bundled by entries in `webpack.config.js`; views are Jelly under `core/src/main/resources` with `Messages.properties` / `*.properties` for text | repo root | New UI follows this |
| `docs/` holds AsciiDoc only | `docs/MAINTAINERS.adoc` | User documentation (FR-058) is written as AsciiDoc |
| `.specify/memory/constitution.md` is the unfilled template | `.specify/memory/constitution.md` | No ratified principles; see plan.md Constitution Check |
| The PRD text (v1.4) is not in the repository; only the specification is | `specs/` | Where the spec defers to "the PRD's intended scheme", the scheme was chosen here (R4) |

## Decisions

### R1. Where the feature lives

- **Decision**: Implement in the `core` module as a new package `jenkins.promotion` (sub-packages `bundle`, `imports`, `link`, `request`, `history`, `cli`), with Jelly views under `core/src/main/resources/jenkins/promotion/`, integration tests under `test/src/test/java/jenkins/promotion/`, and front-end code under `src/main/js/pages/promotion/`. New API is marked `@since TODO`; everything not meant for plugins is `@Restricted(NoExternalUse.class)`.
- **Rationale**: The instruction is to build in this repository. Core already owns the pieces the feature composes (`AbstractItem.updateByXml`, `createProjectFromXML`, `Secret`, CSRF, CLI, identity).
- **Alternatives considered**: A separate plugin (out of this repository). A new Maven module (no precedent for feature modules beside `core`, `cli`, `war`, `websocket`).

### R2. Folders and per-folder promotion settings — **Review**

- **Decision**: A destination is any `AbstractItem` implementing `ModifiableTopLevelItemGroup`, or `Jenkins` itself. A folder's promotion settings (source links, protected flag) are stored in a side-car file `promotion.xml` in the folder's root directory (for the top level: `$JENKINS_HOME/promotion/root-settings.xml`), loaded and saved through `XmlFile` and announced with `SaveableListener.fireOnChange`.
- **Rationale**: Core cannot use the folder plugin's `AbstractFolderProperty`. A side-car file is never part of `config.xml`, so the settings cannot travel in a bundle (FR-008) and cannot be overwritten by an import or by a `config.xml` update (FR-021, departure 9) by construction rather than by filtering. The file moves with the folder on rename/move and is not copied by "copy item".
- **Alternatives considered**: A folder property contributed by reflection (fragile, and it would sit inside `config.xml`, needing strip/merge logic that fails open if missed). A central map keyed by full name (breaks on rename).
- **Top level**: changing settings on the `Jenkins` root requires `Jenkins.ADMINISTER`.

### R3. Bundle container format

- **Decision**: `.jbundle` is a ZIP file with `manifest.json` as its first entry, one `items/<percent-encoded segment>/…/config.xml` entry per item, and an optional `secrets.bin`. The manifest lists every item with its path, kind (XML root element name), type (`job`/`folder`), SHA-256 of its `config.xml` and secret status. Media type `application/vnd.jenkins.jbundle`. Full definition: [contracts/bundle-format.md](./contracts/bundle-format.md).
- **Rationale**: ZIP is readable with standard tools (FR-009), streams, and is in the JDK. A manifest with per-item digests makes "disagrees with its own manifest" (FR-013) a mechanical check.
- **Alternatives considered**: tar.gz (no random access, no JDK tar reader); a single XML document (poor for 500 items, awkward for binary secrets).

### R4. Protecting secrets in exported bundles — **Review**

- **Decision**: On export, every text node that the redaction rule identifies as a stored secret is replaced in the bundle's `config.xml` by a token `{jbundle-secret:N}` and its plaintext goes into a JSON map that is encrypted into `secrets.bin` with AES-256-GCM (96-bit random nonce, 128-bit tag). The key is derived with PBKDF2-HMAC-SHA256, 600,000 iterations, 16-byte random salt. The SHA-256 of the exact `manifest.json` bytes is the GCM additional authenticated data, and the manifest carries each `config.xml` digest, so with the passphrase neither the secrets nor the manifest nor any configuration can be altered undetected. Passphrases under 12 characters are rejected. All parameters are written in the manifest so they can be raised later.
- **Rationale**: Authenticated, standard, JDK-only, and usable when the controller runs in FIPS mode. Token replacement is done on parsed XML text nodes, never by string substitution, so a secret containing markup cannot inject configuration.
- **Alternatives considered**: Argon2id or scrypt (not in the JDK; a new core dependency and not FIPS-approved). Encrypting the whole ZIP (prevents `unzip -l` inspection for no gain, since configurations without secrets are what any exporter can already read).
- **Open point**: The spec says the cipher and key-derivation parameters named in PRD FR-3 are "the intended scheme". The PRD is not in the repository, so they could not be compared. If the PRD names different parameters that still meet FR-005, only the constants and the format document change.
- **A bundle with no secrets carried** has no `secrets.bin` and no cryptographic integrity; its manifest claims are shown as unverified (FR-017) either way.

### R5. Which secrets a bundle carries (FR-004)

- **Decision**: Per item: if the exporter holds `Item.CONFIGURE`, secrets are carried when the exporter asked for them and supplied a passphrase; otherwise the item's configuration is produced by `ExtendedReadRedaction.applyAll` exactly as `config.xml` is today and the manifest records `secrets: "omitted"`. Items the exporter cannot `EXTENDED_READ` are skipped without trace (FR-003).
- **Rationale**: Reuses the platform's own definition of what an ExtendedRead user may see, including redactions contributed by plugins.

### R6. What never travels (FR-007, FR-008, FR-021)

- **Decision**: Folder promotion settings are outside `config.xml` (R2). Credentials stored on a folder are inside the folder's `config.xml`, so a `BundleConfigFilter` extension point names XML elements that are (a) removed on export, (b) removed again on import because a bundle is untrusted input, and (c) on update, replaced by the target folder's current element. Core registers the folder credentials element by name (`com.cloudbees.hudson.plugins.folder.properties.FolderCredentialsProvider_-FolderCredentialsProperty`) with no compile dependency.
- **Rationale**: Core cannot depend on the plugins; matching by element name keeps the rule in one place and lets other plugins add theirs.
- **Alternatives considered**: Leaving this to the plugins (the feature would ship unsafe until they caught up).

### R7. Staging

- **Decision**: An uploaded or pulled bundle is unpacked into `$JENKINS_HOME/promotion/staging/<id>/` where `<id>` is 128 random bits. Secrets are decrypted in memory and immediately re-encrypted with the controller's own key (`Secret.fromString(...).getEncryptedValue()`), so staged configurations hold secrets in the same form as any `config.xml` on that controller. The passphrase and the link session key are never written. The record stores the owner's user ID; every access checks it. An `AsyncPeriodicWork` deletes staged imports past retention (default 24 h) unless they back an open request.
- **Rationale**: FR-024, FR-006. Re-encrypting at once means Apply needs no passphrase and nothing in staging is more sensitive than the controller's existing files.

### R8. Bundle safety checks (FR-013)

- **Decision**: Before anything is staged: reject if the upload exceeds the size limit (counted while reading, not from `Content-Length`); read with `ZipInputStream` counting bytes actually inflated and entries seen, aborting at the unpacked-size and item-count limits; require `manifest.json` first; reject any entry that is not exactly an expected `items/…/config.xml` or `secrets.bin`, duplicates, entries with Unix symlink/special mode bits, path segments that decode to `.`/`..`/empty/containing separators, names failing `Jenkins.checkGoodName`, an item whose parent folder is neither in the bundle nor implied as existing, manifest/entry set mismatch, and any digest mismatch. XML is parsed with the hardened parsers behind `XMLUtils`.
- **Rationale**: Paths are never taken from ZIP entry names for writing; destinations are computed from validated manifest segments, so there is no path to escape with.
- **Defaults**: 200 MB bundle, 1 GB unpacked, 5,000 items, all settable (FR-053).

### R9. Preview (FR-014 to FR-017)

- **Decision**: Preview is computed without instantiating items. Per item: resolve the root element to a class through `Items.XSTREAM2`'s mapper (unknown → blocking "missing plugin"); find the existing item at the destination path as `ACL.SYSTEM2`, then decide what the user may be told; action is `CREATE`, `UPDATE`, `UNCHANGED`, `CONFLICT` (different class, or item vs folder) or `NOT_PERMITTED`. Permissions: `Item.CREATE` on the immediate parent plus `hasCreatePermission2` and `isApplicableIn` for creations; `Item.CONFIGURE` on the existing item for updates. An existing item the user cannot `Item.READ`/`DISCOVER` is reported as `NOT_PERMITTED` with a generic reason, the same answer a by-hand create gives for a name that is taken. The existing side of a diff is shown only with `EXTENDED_READ`, passed through redaction when the user lacks `CONFIGURE`.
- **Warnings**: plugins from `plugin="name@version"` attributes compared with `PluginManager` (missing → blocking when the class cannot be resolved, older → warning); `assignedNode` label expressions that match no node and no cloud; omitted secrets from the manifest; credential IDs (R10).
- **Diff**: a small line-based diff (Myers) implemented in the package and rendered server-side as a two-column table; no new dependency. Secret text nodes on both sides are replaced by `••••` before diffing, with a marker `new`, `changed` or `omitted`.
- **Secret comparison**: `changed` versus identical is computed only for a user holding `Item.CONFIGURE` on the existing item; for anyone else the row is `NOT_PERMITTED` and no comparison is made, so the preview is not an oracle for users who could not already use the secret.
- **Preview digest**: SHA-256 over the manifest digest and, per item in path order, the action, the digest of the configuration that would be written, and the digest of the target's current `config.xml`. This single value is what "exactly what was previewed" means for Apply (FR-018) and for approval (FR-045).

### R10. Credential ID warnings — **Review**

- **Decision**: Core defines an extension point `CredentialReferenceInspector` (`find referenced IDs in a config`, `is this ID usable by this user in this folder`). Core ships one implementation that finds `credentialsId`-style elements; the availability check is answered by an implementation contributed for the Credentials plugin. Until that plugin provides one, core includes an adapter that is active only when the plugin is installed and calls its lookup API reflectively through the plugin class loader, always with the previewing user's `Authentication` and the destination folder (FR-016). With no Credentials plugin there is nothing to warn about.
- **Rationale**: FR-014 needs the warning, core has no credentials API, and FR-016 needs the lookup scoped to the user.
- **Alternatives considered**: Dropping the warning until the plugin adds support (fails FR-014). A compile dependency from core on a plugin (not possible).
- **Follow-up**: move the adapter into the Credentials plugin and delete the reflective one.

### R11. Apply and rollback (FR-018, FR-020 to FR-023)

- **Decision**: Apply runs in the request thread as the acting user, under one controller-wide fair lock for applies (no Jenkins-wide lock; other users are unaffected). Steps: verify owner; recompute the preview and compare its digest with the previewed one (catches target changes and permission changes, refusing with "preview again"); write an apply journal (`journal.xml` plus a copy of each existing `config.xml`) in the staging directory; process items parents-first, creating with `createProjectFromXML` on the parent and updating with `updateByXml`, both of which enforce permissions and validation themselves; on success write history entries, fire listeners, delete the staging directory.
- **Rollback**: on any failure, as `ACL.SYSTEM2` and in reverse order, restore each updated item from its journal copy (`updateByXml`, falling back to writing the file and `load()`), reload the failed item from its untouched file, and delete each item the apply created. The journal is replayed by an `@Initializer` after jobs load if the controller stopped mid-apply.
- **New items** start build numbering fresh because nothing but `config.xml` is written (FR-022).
- **Rationale**: Uses the two code paths that are "by hand" (FR-012), so plugin-enforced restrictions (class filters, script approval hooks, naming strategy, authorization) apply without being re-implemented.
- **Alternatives considered**: Writing files and reloading the folder (bypasses per-item checks and listeners). A background task with progress (needs impersonation and a status protocol; revisit if 500-item applies prove slow in testing, SC-010).
- **Known limit**: `ItemListener` events fire for items created and then removed by a rollback; they cannot be suppressed without changing listener contracts.
- **Measured (T092)**: `PromotionScaleTest` exported 500 jobs in nested folders in about 3 s, staged and previewed them in about 5 s and applied them in about 51 s on the test machine (about 0.1 s for each created item), while another thread received 2066 dashboard answers, the slowest after 1.2 s. The dashboard stays responsive and the apply completes within ordinary request timeouts, so the background-apply fallback is not built. A reverse proxy with a read timeout under a minute would cut off the response of an apply of this size although the apply itself completes; the fallback should be revisited if that proves common.

### R12. Controller identity and fingerprints (FR-028)

- **Decision**: Reuse `InstanceIdentityProvider.RSA`. The fingerprint used everywhere in this feature is the SHA-256 of the DER-encoded public key, shown as 64 hex characters in groups. A new unprotected, read-only endpoint `GET /promotion-link/identity` returns a small JSON document (protocol version, public key, fingerprint, Jenkins version). If no identity provider is installed, bundles and uploads work and every link feature is hidden with an explanation for administrators.
- **Rationale**: The spec says the existing identity is reused and no new one is introduced; MD5 is not forgery-resistant.
- **Alternatives considered**: Generating a feature-specific key pair (contradicts the spec assumption). Scraping `/instance-identity/` HTML or the `X-Instance-Identity` header (the header is produced by the identity module, not guaranteed, and parsing HTML is the kind of content handling FR-026 warns about).

### R13. Link check that never shows remote content (FR-025 to FR-027)

- **Decision**: `IdentityProbe` fetches `<address>/promotion-link/identity` with redirects disabled in the client and followed by hand: at most 5 hops, `http`/`https` only, every hop checked against the administrator's permitted-address patterns, 5 s connect and 15 s total timeout, body capped at 64 KiB, no cookies or credentials sent. The body is parsed strictly as the identity document or discarded. The user is shown only: an outcome from a fixed list (`IDENTITY_OK`, `SIGN_IN_PAGE`, `NOT_FOUND`, `NOT_A_JENKINS_CONTROLLER`, `TOO_MANY_REDIRECTS`, `ADDRESS_NOT_PERMITTED`, `UNREACHABLE`, `TIMED_OUT`, `TLS_FAILURE`), the final HTTP status, and on success the fingerprint. No body, header, redirect target or exception text from the remote side is displayed or logged above `FINE`; at `FINE` only the outcome and status are logged.
- **Residual risk** — **Review**: with no address restriction configured, FR-027 allows any web address, so a folder owner can still learn whether an internal address answers and with which status. The probe is throttled per user, and the administrator page says so next to the restriction setting. Blocking loopback, link-local and private ranges by default would be safer but contradicts FR-027 as written; it is left as a question for the product owner.

### R14. Controller-to-controller protocol (FR-031 to FR-037)

- **Decision**: Three signed `GET` operations on the source under `/promotion-link/v1/`: `status`, `tree`, `bundle`. The request is a JSON envelope (operation, source fingerprint as audience, target fingerprint as issuer, destination folder, item paths, acting user, timestamp, 128-bit nonce, and for `bundle` an ephemeral EC P-256 public key) sent base64url-encoded in a query parameter, with an RSASSA-PSS/SHA-256 signature over a domain-separation prefix and the exact envelope bytes in a header. Full definition: [contracts/controller-link-protocol.md](./contracts/controller-link-protocol.md).
- **Source checks**: known issuer fingerprint with a stored public key, valid signature, audience equals own fingerprint, timestamp within ±5 minutes and not earlier than this controller's start time, nonce unseen (in-memory set retained for the window), every item inside a scope entry whose destination equals the stated destination. Any failure returns the same `404` with an empty body; verified-but-refused requests and successes are written to the pull record. Failures are rate-limited per remote address and per claimed issuer.
- **Why GET**: all three are reads. `CrumbFilter` only guards `POST`, so no `CrumbExclusion` is added anywhere in this feature (FR-040), and a signed request without cookies cannot be forged by a browser. Nothing secret is in the address: the signature is in a header and passphrases are not involved.
- **Response to `bundle`**: a normal bundle whose `secrets.bin` key is derived by HKDF-SHA256 from an ECDH exchange between the target's ephemeral key and a fresh source ephemeral key, so only the requesting controller can read the secrets and no passphrase exists (FR-036). The source signs the request nonce, the request digest and the bundle digest with its identity key; the target verifies this against the public key recorded when the link was created and otherwise discards the response (FR-035). The target never follows a redirect on these calls.
- **Clock message**: a refusal reveals nothing, but every HTTP response has a `Date` header; when a call is refused the target compares it with its own clock and, if they differ by more than the window, tells the user to check the clocks.
- **Restart**: the nonce set is in memory; refusing timestamps older than the controller's start closes the replay gap after a restart.
- **Alternatives considered**: Signed `POST` with a `CrumbExclusion` (an exemption the spec rules out). Mutual TLS (needs certificate distribution; controllers often sit behind TLS-terminating proxies). Wrapping the secrets key with the target's RSA identity key (uses one key for signing and decryption and gives no forward secrecy).

### R15. Link lifecycle (FR-025, FR-028 to FR-030)

- **Decision**: *Target side*: a folder owner adds a source (name, address); the probe runs; the source's public key and fingerprint are stored in the folder's settings; the page shows the source's fingerprint to compare and this controller's own fingerprint and address to send to the source administrator. The link shows as active only after a signed `status` call succeeds. *Source side*: an administrator adds a trusted controller on **Manage Jenkins → Promotion** by entering its address and fingerprint and one or more scope entries (source folder → destination folder on the target); the source probes the address, requires the fingerprint to match, and stores the public key. Scope edits and revocation apply to the next request because every request reads current state.
- **Rationale**: One administrator step (G7, FR-029). Source-initiated key retrieval means unauthenticated callers can never create state on the source.
- **Alternatives considered**: Target sends a "link request" that the administrator approves (an unauthenticated write on the source).

### R16. Promote to… (FR-039, FR-040)

- **Decision**: On the source, the item's promotion page lists each trusted controller whose scope covers the item as a plain link to `<target>/<destination folder URL>/promotion/from-identity/<source fingerprint>/?item=<relative path>`. On the target that `GET` only renders a confirmation page naming the item; it makes no outbound call and writes nothing. The user's **Continue** is a normal crumb-protected `POST` that performs the pull.
- **Rationale**: Departure 5 in the spec. The `item` parameter is untrusted input: validated as a path, HTML-escaped, and only used to pre-select.

### R17. Protected folders and requests (FR-041 to FR-050)

- **Decision**: When a preview is submitted for apply (UI, API or CLI) and any `CREATE`/`UPDATE` row lands in, or is, a folder whose settings or any ancestor's settings are protected, a `PromotionRequest` is saved under `$JENKINS_HOME/promotion/requests/<id>/` and takes ownership of the staged bundle; the API answers `202` with the request. Approval is a crumb-protected `POST` carrying the preview digest the approver saw. The server: checks state `OPEN` and expiry; checks the approver is a real user whose ID differs from the requester's under the security realm's `IdStrategy`; for a linked source pulls again and re-stages; recomputes the preview as the approver; re-checks the requester's permissions by impersonation; if the digest differs from the submitted one, stores the new preview, leaves the request `OPEN`, and answers `409`; otherwise applies as the approver (R11) and ends `APPLIED` or `FAILED`.
- **Opening a request for review** performs the same re-pull and tells the approver when the content changed (FR-046). **Refresh** is the requester's on-demand version (FR-047).
- **Expiry**: the periodic task moves `OPEN` requests past the expiry period to `EXPIRED`; approval also checks the clock itself.
- **Not added**: reject/withdraw actions. The spec defines no such state; an unwanted request expires.
- **Who approves "as"**: the approver, so history and listeners record both people.

### R18. Promotion history (FR-051, FR-052)

- **Decision**: Each affected item gets a directory `promotions/<sequence>/` in its root directory holding `entry.xml` (who, when, source, request and approver, manifest digest, action), the manifest, and the before/after configurations with secrets in the controller's encrypted form. The page is an `Action` on the item; the summary needs `Item.READ`, the manifest and diff need `Item.EXTENDED_READ` and are rendered through the same masking as the preview. Protected-flag changes are also written as entries on the folder (FR-041).
- **Rationale**: Lives and dies with the item, survives renames, and adds no secrets beyond what the item directory already holds.

### R19. Web API, CLI, CSRF

- **Decision**: Endpoints hang off a `promotion` action on each item and on the root, a root-level `promotion/requests`, and a management page; see [contracts/rest-api.md](./contracts/rest-api.md). Every state-changing endpoint is `@POST`; none is excluded from crumb checks; API-token clients work as for any Jenkins POST. Export with secrets is `POST` with the passphrase as a form field; any request carrying a `passphrase` query parameter is rejected with `400` before processing.
- **CLI**: `export-bundle`, `import-bundle`, `inspect-bundle`, `list-promotion-requests`, `approve-promotion-request`; see [contracts/cli.md](./contracts/cli.md). With `-passphrase-stdin` the first line of standard input is the passphrase and the rest (if any) is the bundle, so it never appears in a command line.

### R20. Settings, metrics, listeners, logging, documentation

- **Decision**: A `GlobalConfiguration` (`PromotionConfiguration`) holds the limits and permitted source address patterns. `PromotionStatistics` keeps persisted counters and a preview-to-apply duration summary, shown on the management page and in its `api/json`. `PromotionListener` is the extension point for FR-057. Loggers are named under `jenkins.promotion`; step detail at `FINE`; secrets, passphrases, signatures and nonces are never passed to a logger. Documentation is AsciiDoc under `docs/promotion/` (promoting between controllers, bundle format, migrating from the Job Import plugin) plus inline `help-*.html` for form fields.
- **Alternatives considered**: Depending on the Metrics plugin (not in core). `jenkins.telemetry` (reports to the Jenkins project, not to the controller's administrators).

### R21. Testing approach

- **Decision**: Unit tests in `core/src/test/java/jenkins/promotion/` for the bundle reader/writer, ZIP safety, secret sealing, envelope signing and verification, diff, scope matching and the probe classifier (against a local `com.sun.net.httpserver.HttpServer`). Integration tests in `test/src/test/java/jenkins/promotion/` with `@WithJenkins`, `MockAuthorizationStrategy`, the folder plugin and the real identity module. Link flows are tested by linking a controller to itself through its own URL (distinct source and destination folders) and by a test double that signs with a second key pair for refusal, replay, tamper and wrong-identity cases.
- **Rationale**: The harness runs one controller per test; loopback exercises the full HTTP path, and the double covers the cases loopback cannot.

## Unresolved items

None block planning. The four **Review** items (R2, R4, R10, R13) and the PRD parameter comparison in R4 should be confirmed by the engineering lead and product manager.
