# Phase 0 Research: Job Bundles & Controller-to-Controller Promotion

Nobody was available to answer questions during planning. Every decision below was taken by the planner from the specification and from reading this repository, and should be reviewed by the engineering lead. Findings about existing code cite the file they come from.

## Findings about the existing code base

| Topic | Finding | Where |
|---|---|---|
| Reading configuration | `AbstractItem.writeConfigDotXml` requires `Item.EXTENDED_READ`; with `Item.CONFIGURE` it serialises the item as is (secrets in the controller's encrypted form), otherwise it runs every `ExtendedReadRedaction`, which replaces anything matching `Secret.ENCRYPTED_VALUE_PATTERN` that decrypts. | `core/src/main/java/hudson/model/AbstractItem.java`, `jenkins/security/ExtendedReadSecretRedaction.java` |
| `EXTENDED_READ` | Implied by `CONFIGURE`; as a separately grantable permission it is enabled only with the `hudson.security.ExtendedReadPermission` system property. | `hudson/model/Item.java` |
| Updating in place | `AbstractItem.updateByXml(Source)` checks `CONFIGURE`, passes the XML through `XMLUtils.safeTransform`, unmarshals into the live object, refuses a different class, calls `onLoad` under `Items.runWhileUpdatingByXml`, saves (which encrypts plaintext secrets) and fires `SaveableListener` and `ItemListener.onUpdated`. Builds and `nextBuildNumber` are separate files and are untouched. | `AbstractItem.java` |
| Creating | `ItemGroupMixIn.createProjectFromXML` checks `Item.CREATE`, the naming strategy, `Items.verifyItemDoesNotAlreadyExist` (vague failure for an undiscoverable item), `Jenkins.checkGoodName`, writes via `safeTransform`, loads, then checks `hasCreatePermission2` and `isApplicableIn` and deletes the directory on failure. | `hudson/model/ItemGroupMixIn.java`, `hudson/model/Items.java` |
| Folders | `core` has no folder type. A folder is any `Item` that is also an `ItemGroup`; creating inside needs `ModifiableTopLevelItemGroup`. The test harness provides `MockFolder`. No generic "folder property" exists in `core`. | `jenkins/model/ModifiableTopLevelItemGroup.java` |
| Controller identity | `InstanceIdentityProvider` is only an extension point; the key comes from the `instance-identity` plugin and may be absent. `RSAConfidentialKey` generates RSA-2048. `IdentityRootAction` shows an MD5 fingerprint. | `jenkins/model/identity/`, `jenkins/security/RSAConfidentialKey.java` |
| CSRF | `CrumbFilter` checks every POST unless a `CrumbExclusion` handles it; API-token requests are excluded by `ApiCrumbExclusion`. | `hudson/security/csrf/CrumbFilter.java` |
| HTTP client | `ProxyConfiguration.newHttpClientBuilder()` is the sanctioned way to build a `java.net.http.HttpClient` honouring the proxy settings. | `hudson/ProxyConfiguration.java` |
| CLI | Commands are `@Extension` subclasses of `CLICommand` with args4j fields, `stdin`/`stdout` streams and descriptions in `hudson/cli/Messages.properties`. Arguments travel as command arguments; only stdin can carry data that must not be an argument. | `hudson/cli/GetJobCommand.java` etc. |
| Uploads | `MultipartFormDataParser` has no size cap by default (`FILEUPLOAD_MAX_SIZE = -1`). | `hudson/util/MultipartFormDataParser.java` |
| Libraries | `core` has no diff library, no Argon2/scrypt, no metrics library; Jackson is excluded from `core`. | `core/pom.xml` |
| Tests | JUnit 5 with `@WithJenkins`; `RealJenkinsExtension` and `JenkinsSessionExtension` are already used in `test/`. | `test/src/test/java/hudson/` |
| URL names | The Promoted Builds plugin registers a job action with URL name `promotion`. | external knowledge; plugin not in this repository |

## Decisions

### R-01 Where the feature lives

- **Decision**: New package tree `jenkins.bundle` in `core`; CLI commands in `hudson.cli`; URL segment `bundle` on items and at the root, `controller-link` for the machine endpoint, `manage/controller-links` for administration.
- **Rationale**: The feature needs `AbstractItem`, `ItemGroupMixIn`, `Secret`, `ConfidentialStore` and init milestones. `bundle` avoids the Promoted Builds plugin's `promotion` URL. User-facing wording stays "Promote"/"Promotion" (spec assumption 3).
- **Alternatives considered**: A new plugin (out of scope: the request is to build in this repository); package `jenkins.promotion` with URL `promotion` (collides with an existing plugin).

### R-02 Bundle container and layout

- **Decision**: A ZIP file: `manifest.json`, `items/<name>/…/<name>/config.xml` (one directory level per item name), and optional `secrets.json`. JSON via `net.sf.json`, read with explicit size caps. Written and read as a stream. Full definition in [contracts/bundle-format.md](./contracts/bundle-format.md).
- **Rationale**: FR-010/FR-011 ask that operations teams can inspect and compare bundles with their own tools; ZIP + XML + JSON needs nothing special. Item names cannot contain `/` (`Jenkins.checkGoodName`), so the path mapping is unambiguous.
- **Alternatives considered**: tar.gz (no JDK reader in `core`); one XML document (unreadable for 500 jobs, diff-unfriendly); encrypting the whole archive (defeats inspection and makes "import without passphrase, secrets omitted" impossible).

### R-03 Passphrase protection of secrets

- **Decision**: PBKDF2-HMAC-SHA256, 600,000 iterations, 16-byte random salt per bundle, deriving 64 bytes: 32 for AES-256-GCM, 32 for an HMAC-SHA256 over the canonical manifest (which contains the SHA-256 of every `config.xml`). Each secret is encrypted separately with a random 96-bit nonce and associated data binding bundle id, item path and index. Minimum passphrase length 12. On import the iteration count read from the bundle must lie in [600,000, 10,000,000].
- **Rationale**: All primitives are in the JDK and FIPS-approved, so `core` gains no dependency and FIPS mode keeps working. The associated data detects a moved or swapped value (FR-005); the manifest MAC detects any altered configuration when a passphrase is given (US2-5). Bounding the iteration count stops a crafted bundle from burning CPU.
- **PRD parameters**: the spec says the PRD's parameters are the floor, but the PRD is not in the repository. 600,000 is the current OWASP figure for this function. If the PRD states more iterations or another approved function, raise the constants; the format carries the algorithm name and parameters so this is not a format change.
- **Alternatives considered**: Argon2id or scrypt (better per cost, but need Bouncy Castle, which `core` does not ship, and are not FIPS-approved); one GCM stream over a concatenation of secrets (no per-position binding; harder to inspect).

### R-04 How secrets are found, removed and restored

- **Decision**: `SecretExtractor` works on the serialised XML text, exactly like `ExtendedReadSecretRedaction`: every text value matching `Secret.ENCRYPTED_VALUE_PATTERN` that `Secret.decrypt` accepts is a secret. In the bundle it is replaced by `{jenkins-bundle-secret:N}` (value in `secrets.json`) or `{jenkins-bundle-secret-omitted}`. For an item the exporter may not `CONFIGURE`, values are never decrypted into the bundle and `ExtendedReadRedaction.applyAll` is run as well, so plugin-supplied redactions apply. An item whose XML already contains a literal placeholder token is refused at export. At staging, placeholders listed for that item in `secrets.json` are replaced by `Secret.fromString(plain).getEncryptedValue()`; omitted ones become an empty secret; a placeholder with no matching entry, or an entry with no placeholder, invalidates the bundle.
- **Rationale**: Reuses the definition of "secret" that view-only users are already subject to, so FR-004 ("matching what that user can obtain today") holds by construction. Per-item numbering plus associated data stop one item from claiming another item's secret.
- **Consequence to review**: FR-004 as specified lets a user with `Item.CONFIGURE` obtain plaintext-equivalent secrets under a passphrase of their choosing. Jenkins today gives such users only the encrypted form (they can usually recover values by running a build, but not always). This is the specification's decision; `BundleConfiguration` gets an administrator switch "allow secrets in exported files" (default on) so a site can restrict secret transfer to links.
- **Alternatives considered**: A thread-local hook in `Secret.ConverterImpl` (touches a security-critical class, and misses the same custom secret encodings the regex misses); carrying the source's ciphertext (useless on another controller).

### R-05 Reading untrusted bundles

- **Decision**: `BundleReader` streams with `ZipInputStream`, counting inflated bytes itself and aborting at the unpacked-size, per-entry and item-count limits; it rejects absolute names, `.`/`..`/empty segments, backslashes, control characters, names failing `Jenkins.checkGoodName`, duplicates (exact and after Unicode NFC normalisation), any entry other than `manifest.json`, `secrets.json` and `items/**/config.xml`, a child without its parent folder entry, and any mismatch with the manifest (set of paths and SHA-256 per item). Staged files are named by index (`items/000123.xml`), never by a name from the bundle. XML is only ever parsed through `XMLUtils` (external entities and DTDs disabled). The transferred size is limited while copying the request body; `Content-Length` is only an early hint.
- **Rationale**: FR-013, FR-014 and the edge cases "malformed or hostile bundle" and "oversized bundle" (checked while unpacking).
- **Alternatives considered**: `ZipFile` with declared sizes (declared sizes are attacker-controlled); extracting to a directory tree (path traversal and case-collision risks for no benefit).

### R-06 Authorisation model for import

- **Decision**: The preview resolves each row's item type from the XML root element through `Items.XSTREAM2`'s mapper to a `TopLevelItemDescriptor`, without instantiating anything, and decides the row as the importing user: `CREATE` (needs `Item.CREATE` on the immediate parent, parent is `ModifiableTopLevelItemGroup`, `isApplicableIn`, `hasCreatePermission2`, naming strategy), `UPDATE`/`UNCHANGED` (needs `Item.CONFIGURE` on the item; same class), `CONFLICT` (different class, or an item type this controller does not know), `NOT_PERMITTED` (anything denied, and any name taken by an item the user cannot discover, with no detail). Apply repeats the decision and then calls `createProjectFromXML`/`updateByXml` inside `ACL.as2` of that user. Bundle content is unmarshalled into objects only during apply, by those existing entry points and a detached pre-flight load, never during preview.
- **Rationale**: FR-017 to FR-019, FR-024, SC-006. Delegating the write to the existing entry points means their checks, `Items.currentlyUpdatingByXml()` semantics (which plugins such as script approval rely on to avoid granting approvals to XML submissions by non-administrators), class filtering and listeners all apply with the real user's identity. For an approved request the identity is the requester's, so an administrator approving does not lend their privileges to the content, and a requester whose account or permissions are gone makes the request fail (FR-051).
- **Unknown item type is a blocking row**: the spec treats a missing plugin as a warning, but when the item's own type is unknown the create is certain to fail. Reporting it up front as `CONFLICT` ("item type not available on this controller") avoids a guaranteed rollback. Missing plugins for nested components remain warnings.
- **Alternatives considered**: Writing `config.xml` directly and reloading as `SYSTEM` (bypasses every check the spec requires); checking `Item.CREATE` on the destination only (the PRD mechanism the spec rejected).

### R-07 Preview, diff and "unchanged"

- **Decision**: For each update row the bundle XML and the existing item's serialised XML are canonicalised (safe parse, re-serialise with stable indentation), `plugin="name@version"` attributes are ignored for equality, and secrets are compared by value in memory. Equal → `UNCHANGED`. For display both sides are masked first: each secret becomes `********`, and where values differ the incoming side reads `******** (secret changed)`. A small line-based diff (`ConfigDiff`, Myers) produces side-by-side hunks; diffs are computed on demand per row and capped in size. The existing side is produced only if the viewer has `Item.EXTENDED_READ` on that item. `previewDigest` is SHA-256 over destination, origin, and per row: path, action, staged content digest and target-state digest (SHA-256 of the on-disk `config.xml`, or "absent").
- **Rationale**: FR-015, FR-018, FR-023, FR-048. Secret equality is shown only on rows the viewer may configure or approve.
- **Alternatives considered**: Adding `java-diff-utils` (new dependency for ~150 lines); client-side diff (would ship unmasked XML to the browser unless masked anyway, and cannot be stored in history).

### R-08 Warnings

- **Decision**: Extension point `PreviewWarningProvider` receives the parsed (not unmarshalled) configuration, the destination group and the importing user's authentication. `core` ships two: plugins (from `plugin=` attributes in the XML, never from the manifest; reports only "missing" or "older than the bundle's", not the installed version) and agent labels (`assignedNode` of project-like items, evaluated with `Label.parseExpression`, reporting labels with no node or cloud). The credentials-identifier check is specified as a provider to be supplied by the Credentials plugin, which owns the notion of "available to this destination for this user".
- **Rationale**: FR-016. Credentials stores are not part of `core` (spec assumption on folders and credential stores). With the plugin absent or not yet updated, the check is not shown; this degradation is stated on the preview page ("credential references were not checked").
- **Alternatives considered**: Reflection into the Credentials plugin from `core` (fragile, and bypasses that plugin's own permission rules).

### R-09 Atomic apply and crash recovery

- **Decision**: `ImportApplier` (1) takes non-blocking locks on the full names of all affected items; (2) re-authorises; (3) re-checks target-state digests and the set of protected folders; (4) pre-flights every staged configuration by unmarshalling it detached and checking the class for updates; (5) writes a journal under `$JENKINS_HOME/bundles/journal/<id>/` with a copy of every `config.xml` to be replaced and the list of directories to be created, forced to disk before the first change; (6) applies parents before children; (7) on success removes the journal. On failure it restores each backup and reloads the item, deletes created items top-most first, and reports per item. `ApplyJournalRecovery` runs as an `@Initializer` before `InitMilestone.JOB_LOADED`: any journal left behind is rolled back purely on disk (restore backups; delete directories the journal says it created and that did not exist before) and the import is recorded as failed.
- **Rationale**: FR-022, FR-023, SC-005, edge cases "concurrent imports" and "controller restart during apply". Recovering before items load avoids reloading live objects.
- **Limits accepted**: `ItemListener` notifications already delivered for items that are later rolled back cannot be recalled; a second `onUpdated`/`onDeleted` follows the rollback. A build that started on a created item during the apply window is aborted by the delete, as for a manual delete.
- **Alternatives considered**: `BulkChange` (defers saves, does not restore state); a controller-wide apply lock (refuses unrelated imports, contrary to FR-023's "same items").

### R-10 Where folder settings and history are stored

- **Decision**: `PromotionSettings` (protected flag, source links) in `<item root>/bundle-settings.xml`; history entries in `<item root>/bundle-history/`. For the controller top level: `$JENKINS_HOME/jenkins.bundle.RootPromotionSettings.xml`, configurable with `Jenkins.ADMINISTER`.
- **Rationale**: Works for every `ItemGroup` implementation without depending on a folder plugin. Because the data is not in `config.xml`, it cannot be exported, cannot be changed by `updateByXml`, is not copied by "copy item" (which copies `config.xml` only), moves with the directory on rename and disappears on delete. That gives FR-009, FR-020 and US5-10 structurally rather than by filtering.
- **Alternatives considered**: A folder property (plugin API, serialised into `config.xml`, so bundles would carry it and every writer would need a filter that must never be forgotten).

### R-11 Protected folders and approval

- **Decision**: After the preview is built, `ProtectedFolders` collects every protected item group on the path from each row's nearest existing ancestor up to the root, plus the row's own item when it is an existing protected folder. Non-empty → the apply call (web, API or CLI, including "apply immediately") creates a `PromotionRequest` instead and says so. Approval requires `Item.CONFIGURE` on every protected folder involved, a caller different from the requester, and the `previewDigest` the approver was shown. Under the request's lock the approver's call: rejects a stale digest; for a linked origin re-pulls the same item list and compares a keyed content digest (configuration plus an HMAC of each secret value under a controller-local key); if it differs, replaces the held content and preview and refuses; if the source cannot be reached, refuses and stays open; rebuilds the target side of the preview and refuses if it changed; otherwise applies the held content as the requester. Refresh is a requester action that replaces content and digest. Expiry and held-content deletion run in an `AsyncPeriodicWork`.
- **Rationale**: FR-046 to FR-054, SC-007. What lands is the held content the approver saw; the re-pull is only a freshness test, so a stale version never lands and neither does an unreviewed one.
- **Visibility**: requester, or `CONFIGURE` on all protected folders involved. An approver sees the incoming configuration (masked); the existing side of a row still needs `EXTENDED_READ` on that item.
- **Alternatives considered**: Re-pull and apply the fresh content after approval (the PRD mechanism the spec rejected).

### R-12 Controller identity and link acceptance

- **Decision**: `ControllerIdentity` holds two RSA-3072 key pairs in `ConfidentialStore`: signing (RSASSA-PSS, SHA-256) and encryption (RSA-OAEP, SHA-256/MGF1-SHA-256). The public identity document is the two public keys with the encryption key signed by the signing key; the fingerprint is the SHA-256 of the signing key's DER encoding, shown as hex. A `SourceLink` gets a random 128-bit `linkId` when created. The link-request document the owner sends contains target URL, folder full name, `linkId` and the target's identity document. The source administrator (`Jenkins.ADMINISTER`) pastes it, sees the locally computed fingerprint, and selects scope folders. An `AcceptedLink` matches a request only if issuer fingerprint, `linkId` and target folder full name all match.
- **Rationale**: FR-028, FR-031 to FR-034. `linkId` closes name re-use: after a rename, a new folder created under the old name has a different `linkId`, and the renamed folder has a different full name, so neither can use the old acceptance. On the source, an `ItemListener` marks a scope entry stale when its folder is renamed, moved or deleted, so a later folder with the same name does not inherit it.
- **Alternatives considered**: The instance identity (see plan, Complexity Tracking); Ed25519/X25519 (smaller and faster, but FIPS provider support is less certain than RSA); mutual TLS (operationally heavy, and transport-bound while the spec allows plain HTTP with a warning).

### R-13 Request and response binding

- **Decision**: Request body is a JSON envelope `{v, op, aud (source fingerprint), iss (target fingerprint), linkId, targetFolder, path | items, iat, nonce}` signed over its exact bytes. The source reads at most 64 KiB, finds the accepted link by `(iss, linkId)`, verifies the signature, then checks `aud`, `op` against the endpoint, `targetFolder`, `iat` within ±5 minutes and not before this process started, and finally records the nonce (bounded cache, entries kept 10 minutes). Scope is enforced on canonical full names at segment boundaries. Every refusal is the same 404 with a fixed body. The response carries a signed header binding source fingerprint, target fingerprint, operation, request digest, nonce and body digest; the target verifies it against the pinned key before parsing the body. Secrets are sealed with a fresh AES-256-GCM key wrapped for the target's encryption key; associated data includes the nonce. Clock skew is diagnosed on the target from the response's standard `Date` header, so the source need not say which check failed.
- **Rationale**: FR-036 to FR-042, US4-3/4/5/7, edge cases "clock difference" and "no links accepted".
- **Alternatives considered**: Persisting the nonce cache (the start-time check gives the same protection after a restart); distinct error codes (an oracle for link and item existence).

### R-14 Outbound connection rules

- **Decision**: One `HttpClient` from `ProxyConfiguration.newHttpClientBuilder()` with redirects disabled, no cookie handler and no authenticator. `ConnectionChecker` follows at most three redirects by hand and only to the same host without leaving `https`; a redirect elsewhere is reported as "redirected to host X". Connect timeout 5 s, total 15 s, identity document at most 16 KiB. Result categories: reachable controller (with fingerprint), unreachable, not a Jenkins controller, redirected to host, HTTP status. `LinkClient` follows no redirects. An optional administrator allowlist of source host patterns is offered in `BundleConfiguration`, plus an option to forbid `http` sources.
- **Rationale**: FR-029, FR-030, FR-042. No response content is ever shown.
- **Residual risk to review**: the categorised result still tells a folder owner whether an address answers and with which status, which the spec explicitly keeps. The allowlist and a per-user rate limit on checks are the mitigations.

### R-15 Web, API and CLI surface

- **Decision**: One set of Stapler `do*` methods serves pages and scripts (JSON when `Accept: application/json`). State-changing methods are `@POST`. Export without secrets is also available by GET; with secrets only by POST with the passphrase in the body. `passphrase` in a query string is rejected with 400 before any processing. "Promote to" on the source is a plain link to the target's Promote-from page with `source` and `item` query parameters; that page renders a form and does nothing else until the user submits it (POST, crumb). CLI: `export-bundle`, `import-bundle`, `inspect-bundle`, `list-promotion-requests`, `approve-promotion-request`; the passphrase is the first line of stdin when `-passphrase-stdin` is given.
- **Rationale**: FR-002, FR-007, FR-012, FR-026, FR-044, FR-053, US6-2, US6-5, US7. CLI arguments are visible in process listings, so they are not an acceptable passphrase channel.
- **Alternatives considered**: a separate REST root (duplicates routing and permission resolution the item tree already does).

### R-16 Observability

- **Decision**: `BundleStatistics` keeps the FR-061 counters and a preview-to-apply duration histogram, persisted and shown on the administration page. `BundleListener` (extension point) receives exports, imports, link changes and request state changes with user, item paths, origin and outcome only. Diagnostic logging uses `java.util.logging` under `jenkins.bundle.*` at `FINE`; verification failures on the source are logged with a reason for the source administrator but never with the signature or body.
- **Rationale**: FR-061, FR-062; `core` has no metrics library, and audit plugins integrate through extension points.

### R-17 Capacity

- **Decision**: Export streams each item straight into the ZIP; import streams into staging; the preview stores row metadata only and renders the table in pages of 100 with diffs fetched per row; apply is synchronous within the request.
- **Rationale**: SC-010 and US1-9 without background-job infrastructure. A progress UI for very large applies is left as a follow-up.

## Open points for human review

1. PRD key-derivation parameters (R-03) were not available.
2. Whether file export of secrets by `Item.CONFIGURE` users should default to on (R-04).
3. The credential-identifier warning depends on a Credentials plugin release (R-08).
4. The narrowly scoped crumb exclusion for the controller-link endpoints (plan, Complexity Tracking).
5. An unknown item type blocks the import instead of warning (R-06).
