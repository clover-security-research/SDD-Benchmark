# Research: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-13

No stakeholders were available. Each decision below was made by the planner from the spec, the PRD deviations it records, and the existing Jenkins core code. They should be reviewed with the spec's "Decisions & Deviations".

---

## R-01 Where the feature lives and what a "folder" is

- **Decision**: Put the feature in `core`, under the new package `jenkins.promotion`. A "folder" is any `TopLevelItem` that implements `ModifiableTopLevelItemGroup`; `Jenkins` itself is the root. Item creation uses `ModifiableTopLevelItemGroup#createProjectFromXML(String, InputStream)`. Updates use `AbstractItem#updateByXml(Source)`.
- **Rationale**: Both methods already exist and check `Item.CREATE` / `Item.CONFIGURE` as the calling user. `createProjectFromXML` also checks `ACL#hasCreatePermission2` and `isApplicableIn`, and `updateByXml` keeps build history, `nextBuildNumber` (a separate file) and the workspace. Using them means the feature cannot do anything the user couldn't do via `POST config.xml` / `createItem` (G4). Targeting core interfaces works with `cloudbees-folder` and with `MockFolder` in tests.
- **Alternatives considered**: A separate plugin was rejected because the spec ships it in a weekly core release with no flag. Writing `config.xml` files directly and reloading was rejected because it bypasses permission checks and listeners.

## R-02 Bundle container and streaming

- **Decision**: The bundle is a ZIP file with the `.jenkins-bundle` extension and media type `application/vnd.jenkins.bundle+zip`. It contains `manifest.json`, `items/<relative path>/config.xml` and `secrets.json` (an encrypted envelope), plus `manifest.sig` for pulled and handed-off bundles. Export streams through `ZipOutputStream` straight to the HTTP response or the CLI stdout. Import streams the upload to a staging file while counting bytes (enforcing the max size), then opens it with `java.util.zip.ZipFile`, which gives random access without loading the whole bundle. The full format is in [contracts/bundle-format.md](./contracts/bundle-format.md).
- **Rationale**: ZIP is inspectable with standard tools, which FR-007 requires for third-party tools. `ZipFile` allows the entry count and declared sizes to be checked before any entry is extracted. Answers PRD open question 4 (streaming).
- **Alternatives considered**: tar.gz was rejected because it has no central directory, so validation would need a full pass. A single XML document was rejected because it doesn't stream well and diffs poorly.

## R-03 Bundle hardening (FR-015)

- **Decision**: `BundleReader` rejects:
  - entry names containing `..`, a leading `/` or `\`, drive letters, NUL, or backslashes;
  - non-normalised paths;
  - entries flagged as symlinks via Unix mode bits in the extra field;
  - duplicate names;
  - more than 10,000 entries;
  - a total uncompressed size above 4× the max bundle size;
  - any single `config.xml` larger than 10 MB;
  - any entry whose compression ratio is above 100:1.

  Uncompressed sizes are measured while reading; the header values are not trusted. Each path segment must pass `Jenkins.checkGoodName`, and `ProjectNamingStrategy.checkName` runs at preview time. `manifest.json` must parse, declare `formatVersion` major 1, and list exactly the item entries present.
- **Rationale**: Covers the spec's path-traversal, zip-bomb and malformed-bundle edge cases before any preview is produced.
- **Alternatives considered**: Relying on the HTTP max upload size alone was rejected because it doesn't stop decompression bombs.

## R-04 Finding and carrying secrets

- **Decision**: Export serialises each item with `Items.XSTREAM2.toXMLUTF8`, exactly like `AbstractItem#writeConfigDotXml`. Then `SecretExtractor` finds every text node matching `Secret.ENCRYPTED_VALUE_PATTERN` that `Secret.decrypt` accepts. This is the detection rule `ExtendedReadSecretRedaction` already uses.
  - **User holds Item/Configure**: each match is replaced with a placeholder `{{jenkins-bundle-secret:<id>}}`, and the decrypted value is added to the in-memory secrets map, which is then encrypted (R-05).
  - **User holds only ExtendedRead**: all `ExtendedReadRedaction.applyAll` redactions are applied unchanged. Secrets become `********` and the manifest marks the item `secretsRedacted: true`.

  On apply, each placeholder is replaced with `Secret.fromString(plain).getEncryptedValue()` (the target's key) before the XML reaches `updateByXml` / `createProjectFromXML`. Plaintext therefore exists only transiently in memory (FR-017). Credential IDs are plain strings, so they are carried unchanged (FR-006).
- **Rationale**: Gives exactly the same redaction a user sees today (FR-003) and reuses an existing extension point for plugins that hold other sensitive data.
- **Alternatives considered**:
  - A custom XStream converter that captures `Secret`s during marshal was rejected: it's more invasive and misses plugins that store secrets as encrypted strings in other ways.
  - Passing plaintext into `updateByXml` and relying on its re-serialisation was rejected because `XMLUtils.safeTransform` writes into a `StringWriter`, so plaintext would sit in a larger buffer for longer. The pre-encrypted value is equivalent and safer.

## R-05 Passphrase cryptography (FR-004/005)

- **Decision**:
  - KDF: PBKDF2WithHmacSHA256, 600,000 iterations (recorded in the envelope; values below 600,000 are rejected on read), 16-byte random salt.
  - Cipher: AES-256-GCM with a 12-byte random nonce and a 128-bit tag.
  - AAD: the SHA-256 of the canonical `manifest.json` bytes, which binds the secrets to the manifest.
  - Passphrase: at least 12 characters when the bundle contains secrets. It is accepted only from POST bodies or CLI stdin.

  On upload, the passphrase is checked immediately by attempting decryption; a failed tag check gives "passphrase does not match" and nothing is staged. After a successful check, the decrypted secrets map is re-encrypted for staging under a new `CryptoConfidentialKey("jenkins.promotion.staging")`, and the passphrase is discarded.
- **Rationale**: These are exactly the algorithms the spec requires, all available in the JDK and FIPS-approved, so they work with `FIPS140.useCompliantAlgorithms()`. Re-wrapping under a controller key avoids keeping the passphrase while keeping staged secrets controller-only (FR-016).
- **Alternatives considered**: Argon2 was rejected because it isn't in the JDK, would add a dependency, and isn't FIPS-approved.

## R-06 Controller identity, fingerprints and secrets to a target (FR-018/023/026)

- **Decision**:
  - **Identity key**: the RSA key from `InstanceIdentityProvider.RSA` (supplied by the bundled `instance-identity` module).
  - **Fingerprint shown to users**: SHA-256 over the DER `SubjectPublicKeyInfo`, rendered as colon-separated uppercase hex. The legacy `KeyUtils.fingerprint` is also shown in small text for comparison with `/instance-identity/`.
  - **Secrets to a target**: a random AES-256 key encrypts the secrets map (AES-GCM, AAD = manifest digest). That key is wrapped with RSA-OAEP (SHA-256, MGF1-SHA-256) using the target's public key.
  - **Signatures**: `manifest.sig` is a `SHA256withRSA` signature by the source over the manifest digest.
- **Rationale**: Every controller already has this key and publishes it, so no new key management is needed. OAEP-SHA256 and RSA signatures are FIPS-compatible.
- **Alternatives considered**: mTLS between controllers was rejected because it depends on the reverse-proxy setup. A new dedicated key pair was rejected because it adds rotation and backup complexity for no gain.
- **Risk noted**: If `instance-identity` is absent (`InstanceIdentityProvider.RSA.getKeyPair()` returns null), linking and hand-off are disabled with an explanatory message. Passphrase bundles still work.

## R-07 Fetching the source identity safely (FR-019)

- **Decision**:
  - The source exposes `GET /promotion-source/identity`, which returns small JSON `{protocolVersion, publicKey (base64 DER), fingerprint, rootUrl}`.
  - `IdentityFetcher` only runs from `@POST` form actions with Item/Configure on the folder. It accepts `http`/`https` URLs only.
  - It uses `ProxyConfiguration.newHttpClientBuilder()` with `followRedirects(NEVER)` and follows up to 5 redirects manually. Each hop must keep the same scheme and host, unless the host is in `PromotionConfiguration.additionalRedirectHosts`.
  - Limits: a 10 s connect/read timeout and a 16 KB read cap. The response must have content type `application/json` and parse into exactly that schema, and the `publicKey` must match the `X-Instance-Identity` response header.
  - Failures map to an enum: `HTTP_STATUS(code)`, `REDIRECT_OFF_HOST(finalHost)`, `NOT_IDENTITY_PAGE`, `TLS_ERROR`, `TIMEOUT`, `UNREACHABLE`. The body is never returned or logged.
- **Rationale**: Turns the feature from a potential SSRF read primitive into a yes/no identity probe (Decision 7). Using the proxy configuration is required.
- **Alternatives considered**: Parsing the HTML `/instance-identity/` page was rejected as fragile, and it would require reading arbitrary HTML.

## R-08 Signed source protocol, replay protection, scoping (FR-021/022/024/025)

- **Decision**:
  - **Request format**: the target sends `POST /promotion-source/{browse|pull}` with a JSON body `{targetFingerprint, targetFolder, items[], ts, nonce}`. The nonce is 128-bit random, base64url. The signature is sent in the `X-Jenkins-Promotion-Signature` header and is `SHA256withRSA` over the exact body bytes.
  - **Source checks, in this order**:
    1. The fingerprint is a `TrustedController`.
    2. The signature verifies.
    3. `|now − ts| ≤ 300 s`, and `ts` is not before controller start.
    4. The nonce has not been seen in a `NonceCache` (in memory, 10 min retention).
    5. `targetFolder` is within the target scope.
    6. Every item is within the source scope.

    Each item path is normalised and resolved with `Jenkins.getItemByFullName` as SYSTEM, then checked to be the same as or a descendant of a scope folder.
  - **Failure response**: always the same `403 {"error":"not authorised"}`. The failing check is logged at `FINE` on the source.
  - **Serving**: the source runs the export as SYSTEM, limited to the scope, and encrypts secrets to the trusted controller's key (R-06). Each served pull goes into a capped rolling log (`promotion/served-pulls.log`, newest 10,000 entries) shown on the management page.
  - **Identity pinning**: before each call, the target checks that the response's `X-Instance-Identity` and the `manifest.sig` key match the pinned `SourceLink` fingerprint. A mismatch gives "source identity changed" (FR-024).
  - Rejecting timestamps from before startup prevents replaying nonces that were in the in-memory cache before a restart.
- **Rationale**: Implements FR-022 and Decisions 3 and 10 with a single signature primitive. The uniform error avoids giving an oracle.
- **Alternatives considered**: HTTP Message Signatures (RFC 9421) was rejected as heavier than needed for a single fixed request shape.

## R-09 Permission evaluation per row (FR-011, Decisions 1/2/5)

- **Decision**: `PreviewBuilder` runs as the acting user and evaluates each row:
  - **Update** requires `item.hasPermission(Item.CONFIGURE)`.
  - **Create** requires, on the nearest existing ancestor, `hasPermission(Item.CREATE)` and `getACL().hasCreatePermission2(auth, parent, descriptor)`, plus `descriptor.isApplicableIn(parent)` where the parent exists. Folders created by the same import are evaluated with the ACL of the nearest existing ancestor. Grants embedded in the bundle are never used to authorise the bundle.
  - **Root import** requires `Jenkins.ADMINISTER`.
  - **Extra permission**: the `PromotionPermissionCheck` extension point lets plugins (for example matrix-auth or role-strategy for folder authorisation properties) declare what extra permission a configuration change needs. Core's built-in fallback fails closed. Changing an item's `<properties>` child requires `Jenkins.ADMINISTER` when its class is on the sensitive list and no `PromotionPermissionCheck` claims it. The list covers any class whose name contains `Authorization` or `RoleBased`, plus any class in the system property `jenkins.promotion.sensitivePropertyClasses` (see [contracts/extension-points.md](./contracts/extension-points.md)).
  - **Type mismatch**: a different item type at the same path gives a `blocked` row.

  Any `blocked` row blocks the whole apply. At apply time, `createProjectFromXML` / `updateByXml` re-check as the user (defence in depth). For approved requests, the apply runs as the approver (FR-031).
- **Rationale**: Mirrors "what they could do by hand"; never relies on the bundle to grant itself permissions.
- **Alternatives considered**: Running the apply as SYSTEM after a preview check was rejected because of the TOCTOU risk and because it violates G4.

## R-10 Atomic apply, locking, crash recovery (FR-012/013/014, edge cases)

- **Decision**: `ImportApplier`:
  1. Acquires `PathLockManager` locks on all affected full names and their ancestors. Overlap with an in-flight import gives `409` "another import is in progress for <path>"; it is not queued, to keep the HTTP request bounded.
  2. Re-validates that each existing item's `config.xml` SHA-256 still equals the value recorded at preview, which detects concurrent changes. A mismatch means "re-preview required".
  3. Pre-flight: unmarshals each new config via `Items.XSTREAM2.fromXML` into a detached object to catch missing classes and `ConversionException` before writing anything.
  4. Writes `promotion/journals/<importId>.xml`, listing each update with a backup copy of the current `config.xml` and each planned create, and marks it `IN_PROGRESS`.
  5. Applies parents before children: updates via `updateByXml`, creates via `createProjectFromXML` on the (possibly just-created) parent.
  6. On any exception, rolls back in reverse order: deletes created items as SYSTEM (`Item#delete`) and restores updated items with `updateByXml(backup)` as SYSTEM. Then reports the failing item and reason.
  7. Marks the journal `COMMITTED` and deletes it and the backups.

  An `@Initializer(after = PLUGINS_STARTED, before = JOB_LOADED)` scans for `IN_PROGRESS` journals. It restores backed-up `config.xml` files and deletes the directories of planned creates before items load. If a restore fails, the journal is marked `FAILED_RECOVERY`, the backup is retained, and an `AdministrativeMonitor` is shown.

  New items start at build 1 because `nextBuildNumber` is a separate file that is never in a bundle (FR-013). Items not in the bundle are never touched.
- **Rationale**: Meets SC-007 (100% pre-import state in fault-injection tests) using only existing item APIs.
- **Alternatives considered**: Copy-on-write of the whole folder directory was rejected: it is too expensive with large build histories and would interfere with running builds.

## R-11 Folder-scoped settings storage (FR-018/029, Decision 5)

- **Decision**: `FolderPromotionSettingsStore` persists `promotion/folders.xml` as a map from folder full name (or `""` for the root) to `{protected, sources[]}`. An `ItemListener` handles `onLocationChanged` (rename/move) and `onDeleted` to keep the keys correct. Changes to the protected flag append a history entry to the folder's `promotion-history.xml` (kind `PROTECTION_CHANGED`) and fire `SaveableListener`, so job-config-history-style plugins record it (FR-029).
- **Rationale**: Core cannot add properties to `cloudbees-folder` folders. Storing the settings outside `config.xml` means imports cannot change them by construction.
- **Alternatives considered**: An `AbstractFolderProperty` was rejected because it lives in the plugin and would be part of the bundle.

## R-12 Protected-folder routing and requests (FR-030..035, Decision 4)

- **Decision**:
  - **Routing**: after preview, compute for each row the nearest protected ancestor-or-self on the target. If any row has one, the whole import becomes one request on the nearest protected folder that covers all such rows (in practice, the outermost protected folder among them). If rows fall under two unrelated protected folders, the import is blocked: "split this import; it touches protected folders A and B".
  - **What a request stores**: the staged bundle (moved from staging into `promotion/requests/<id>/`, secrets still under the staging confidential key), the preview, and per-item `ContentFingerprint`s. A `ContentFingerprint` is SHA-256 over the normalised `config.xml` bytes with placeholders, concatenated with an HMAC-SHA256 under a controller-local `HMACConfidentialKey` of the sorted secret values. Secret changes are therefore detected without storing hashes that could be brute-forced offline.
  - **Approval** is permitted when the approver is not the requester (compared with `User.idStrategy()`), holds Configure on the protected folder, and passes FR-011 for all rows. It records the approver and the fingerprints shown.
  - **Apply after approval**:
    - for linked sources, re-pull; if any fingerprint differs, the request returns to `open` with the new preview and the approval is cleared;
    - for uploads and hand-offs, the stored content is applied as is.
  - **State changes** are serialised per request with a lock. `Refresh` is refused in `applying`.
  - **Expiry**: `RequestExpiryWork` (an `AsyncPeriodicWork`, hourly) expires requests and purges staging.
- **Rationale**: Content-bound approval delivers G5 and SC-006.
- **Alternatives considered**: One request per protected folder for multi-folder imports was rejected because it breaks all-or-nothing.

## R-13 Browser hand-off (FR-026..028, Decision 6)

- **Decision**: On the source, **Promote to…** renders a page with an auto-submitting HTML form. The form POSTs `bundle` (base64), `folder` and `sourceFingerprint` to `<targetRoot>/promotion/handoff`. The bundle's secrets are encrypted to the target's key and its manifest is signed by the source. `HandoffReceiver`:
  1. checks size;
  2. checks that the signature key matches a `SourceLink` on the destination folder (FR-028);
  3. stages the bundle with origin `HANDOFF`;
  4. ignores any `apply` parameter;
  5. redirects (303) to the staged preview.

  If the user is anonymous, the staged import is held under a single-use claim token (random 256-bit, 15 min expiry) and the user is redirected to login and then to `…/handoff/claim?token=…`. The claim binds the staged import to the first authenticated user who opens it. That user must still have Item/Read on the folder to view it, and Create or Configure to apply it.
- **Rationale**: The worst a CSRF can do is create a preview that expires (spec US4 scenario 3).
- **Alternatives considered**: An OAuth-style code exchange was rejected as more complex, and it has the same security properties given that the endpoint is stage-only.

## R-14 Diff rendering

- **Decision**: A small in-house Myers line diff (`LineDiff`) over pretty-printed XML. Placeholders render as `••••`, with a "secret changed" / "unchanged" indicator computed by comparing per-secret HMACs. Output is side-by-side in Jelly, with large diffs collapsed beyond 2,000 lines. For updates, the target side is the current `config.xml` with `ExtendedReadSecretRedaction`-style masking.
- **Rationale**: Avoids adding a dependency to core (G-5), and XML config files are small.
- **Alternatives considered**: `java-diff-utils` was rejected because it adds a new core dependency; client-side JS diff was rejected because it would ship target config to the browser before masking.

## R-15 Warnings in preview (FR-009)

- **Decision**:
  - **Missing plugin**: a manifest plugin (from the `plugin="name@version"` attributes XStream writes, collected at export) is not installed, or `XSTREAM2` reports a `CannotResolveClassException` during pre-flight.
  - **Older plugin**: the installed version is lower than the bundle version (`VersionNumber`).
  - **Missing credential**: any `<credentialsId>` element value that is not resolvable. Resolution is a best-effort lookup through an optional `CredentialsLookup` hook. Core has no credentials API, so without a provider the warning reads "cannot verify credentials".
  - **Label expression**: `Label.parseExpression` followed by `Label#isEmpty()` / no nodes or clouds.

  None of these block. A load failure in pre-flight blocks.
- **Rationale**: Matches PRD open-question answers 2 and 4.

## R-16 CLI passphrase input, metrics, configuration

- **CLI decision**: When `-passphrase-stdin` is given:
  - `export-bundle` reads the passphrase as the first line of stdin and writes the bundle to stdout;
  - `import-bundle` reads the first line as the passphrase and the remaining bytes as the bundle;
  - without the flag, `import-bundle` accepts only target-encrypted or secret-free bundles.

  Passphrases are never accepted as arguments, because CLI arguments can be logged. See [contracts/cli.md](./contracts/cli.md). Alternative rejected: an interactive prompt, because CLI over HTTP/WebSocket has no TTY on the server.
- **Metrics decision**: `PromotionStatistics` keeps persisted counters (exports, imports created/updated, pulls, requests opened/approved/expired) and a preview-to-apply duration histogram (bucketed). They are shown on the Trusted Controllers management page and passed to `PromotionListener` so that metrics or OpenTelemetry plugins can export them. Logging uses `java.util.logging` loggers under `jenkins.promotion.*`. Signature-verification details are logged at `FINE`. A unit test checks that no log record contains a known secret or passphrase.
- **Configuration decision**: `PromotionConfiguration extends GlobalConfiguration`, in the Security category, with `maxBundleSizeMb=200`, `stagingRetentionHours=24`, `requestExpiryDays=7` and `additionalRedirectHosts=[]`. It is configurable through JCasC automatically because it is a `GlobalConfiguration` with a `@DataBoundSetter`.
