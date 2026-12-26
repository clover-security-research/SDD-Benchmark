# Phase 0 Research: Job Bundles & Controller-to-Controller Promotion

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Nobody was available to answer questions during planning. Every item below is a decision taken on the evidence in this repository and in the specification. The ones a product manager or engineering lead should look at before implementation are collected in [Decisions to review](#decisions-to-review) at the end.

No `NEEDS CLARIFICATION` markers remain in the Technical Context.

---

## R1. Where the feature lives

- **Decision**: A new package `jenkins.promotion` in the `core` module (Java), with Jelly views under `core/src/main/resources/jenkins/promotion/`, CLI commands in `hudson.cli`, integration tests in the `test` module and pure unit tests in `core/src/test`.
- **Rationale**: The spec assumes delivery in Jenkins core. `jenkins.*` is where new core code goes; CLI commands are discovered from `hudson.cli` with their messages in `hudson/cli/Messages.properties`; the `test` module already has `cloudbees-folder`, `credentials`, `matrix-auth` and `instance-identity` as test dependencies and uses JUnit 5 with `@WithJenkins`.
- **Alternatives considered**: A separate plugin (rejected: the spec places the feature in core and it needs `AbstractItem`/`ItemGroupMixIn` code paths unchanged); a new Maven module (rejected: no precedent for feature modules in this repository).

## R2. What a "folder" is in core

- **Decision**: A folder is any `Item` that is also a `ModifiableTopLevelItemGroup` (for example `com.cloudbees.hudson.plugins.folder.Folder`, or `MockFolder` in tests). The controller root (`Jenkins`) is the top-level destination and requires `Jenkins.ADMINISTER`. Items that are not `AbstractItem` cannot be updated in place and are shown as blocked rows ("unsupported item type").
- **Rationale**: Core has no folder class. `ModifiableTopLevelItemGroup.createProjectFromXML` and `AbstractItem.updateByXml` are the two existing by-hand code paths for creating and updating from XML; restricting the feature to types that offer them is what lets imports reuse every existing check (R6).
- **Alternatives considered**: Depending on `cloudbees-folder` types (rejected: core cannot depend on a plugin); supporting any `ItemGroup` (rejected: no create-from-XML entry point).

## R3. Where per-folder and per-item promotion data is stored

- **Decision**: Outside `config.xml`, in sidecar files in the item's root directory, written with `XmlFile`:
  - `<itemRoot>/promotion.xml`: the folder's protected flag, its protection change log and its source links.
  - `<itemRoot>/promotion-history/<sequence>/entry.xml` (+ `manifest.json`, `diff.xml`): one directory per history entry.
- **Rationale**: Keeping this out of `config.xml` satisfies several requirements structurally rather than by filtering: promotion settings can never be exported in a bundle (FR-008), an imported folder configuration can never switch protection off or add a source (FR-018, US3 scenario 7), history cannot be edited through item configuration (FR-046), and `ItemGroupMixIn.copy` (which copies only `config.xml`) does not clone links or history. The files move with the directory on rename/move and disappear on delete.
- **Alternatives considered**: A `JobProperty`/folder property (rejected: lives in `config.xml`, so every export/import/`config.xml` POST would have to strip and re-inject it, and core has no folder property mechanism); a central store keyed by full name (rejected: needs rename/delete bookkeeping and makes "a folder later created at the old path does not inherit" something to get right by hand).

## R4. Links must not survive rename, move or re-creation

- **Decision**: Each `SourceLink` records the folder's full name at the time it was confirmed (`boundFullName`). A link is usable only if `boundFullName` equals the folder's current full name and its state is `ACTIVE`/`AWAITING_ACCEPTANCE`. An `ItemListener.onLocationChanged` listener sets affected links to `BROKEN`; the owner must re-confirm. Deleting the folder deletes the sidecar. The source side independently refuses because its acceptance names the old folder path.
- **Rationale**: Edge case "Linked folder renamed, moved or deleted on the target". Two independent checks (target state + source acceptance path).
- **Alternatives considered**: Re-binding links automatically on rename (rejected by the spec).

## R5. Bundle container and layout

- **Decision**: A `.jbundle` is a ZIP file (media type `application/vnd.jenkins.jbundle+zip`) containing `manifest.json`, one `items/<relative item path>/config.xml` per item, and optionally `secrets.bin`. Written and read with `java.util.zip` and the `net.sf.json` library already in core. Full format in [contracts/bundle-format.md](./contracts/bundle-format.md).
- **Rationale**: FR-001 asks for a single file with each configuration "at the item's relative path". ZIP needs no new dependency and is inspectable with ordinary tools (FR-009: configurations stay readable when the passphrase is lost).
- **Alternatives considered**: tar.gz (rejected: no core dependency for tar writing outside `hudson.util.io` helpers aimed at workspaces; no random access); a single XML document (rejected: 300+ items, harder to bound memory).

## R6. Import reuses the by-hand code paths, as the acting user

- **Decision**: Apply calls `ModifiableTopLevelItemGroup.createProjectFromXML(name, stream)` for creates and `AbstractItem.updateByXml(Source)` for updates, inside `ACL.as2(<acting user's Authentication>)`. No `ACL.SYSTEM2` block wraps any write. The preview performs the same permission checks up front (`Item.CREATE` on the parent group including `ACL.hasCreatePermission2` for the descriptor where known, `Item.CONFIGURE` on each existing item, `Jenkins.ADMINISTER` at top level) so it can mark rows "not permitted", but the write path's own checks remain the enforcement point.
- **Rationale**: FR-011/FR-012 require by-hand parity, including "whatever further permission a by-hand save would require". Those further checks live in the existing methods and in plugin code that inspects `Jenkins.getAuthentication2()` while a configuration is loaded and saved (naming strategy, `TopLevelItemDescriptor.isApplicableIn`, descriptor-level create permission, script approval in plugins, `ItemListener` vetoes). Calling the same methods under the same identity is the only way to inherit all of them without enumerating them.
- **Alternatives considered**: Writing `config.xml` files and reloading as SYSTEM after checking permissions ourselves (rejected: this is exactly the "controller's own unrestricted authority" FR-012 forbids, and it silently skips plugin safeguards).

## R7. Whose authority applies an approved request

- **Decision**: An approved request is applied synchronously in the approver's HTTP/CLI request, under the approver's own authentication. Before applying, the controller additionally checks with the requester's impersonated authentication (`User.getById(id, false)` → `impersonate2()`) that the requester still exists and still holds `Item.CREATE` on the destination. The approval page states that the change will be made with the approver's permissions.
- **Rationale**: FR-041 requires the approver to hold every permission needed "to apply the request themselves", while raising a request needs only `Item.CREATE`; so the requester may lack `Item.CONFIGURE` for the updates and cannot be the applying identity. Running as the approver makes the approval equivalent to the approver importing the reviewed content by hand, which is the model FR-041 describes.
- **Alternatives considered**: Applying as the requester (rejected: fails for updates the requester may not make); applying as SYSTEM after checking both (rejected by FR-012); applying in a background task with an impersonated approver (rejected: impersonated authentications lose session-bound group memberships from some security realms; a synchronous apply keeps the real one).
- **Consequence to review**: Safeguards that key off the saving user's privileges (for example a script-approval plugin auto-approving scripts saved by an administrator) apply as they would if the approver had saved the configuration by hand.

## R8. Finding, carrying and re-protecting secrets

- **Decision**:
  1. **Detect** stored secrets in a serialized configuration the way `jenkins.security.ExtendedReadSecretRedaction` does: every token matching `Secret.ENCRYPTED_VALUE_PATTERN` for which `Secret.decrypt` returns non-null.
  2. **Export with secrets** (exporter holds `Item.CONFIGURE`): serialize with `Items.XSTREAM2`, replace each detected ciphertext with a placeholder `@jbundle-secret:<n>@`, and put `{item path → {n → plaintext}}` into the secrets payload, which is encrypted before it touches disk.
  3. **Export without secrets** (exporter holds only `Item.EXTENDED_READ`, or the acceptance excludes secrets): apply every `ExtendedReadRedaction` exactly as `AbstractItem.writeConfigDotXml` does today, then replace each redacted position with `@jbundle-secret-omitted@`. The manifest records the item under `withoutSecrets`.
  4. **Stage on import**: placeholders with a value are replaced by `Secret.fromString(value).getEncryptedValue()` (target controller key); `@jbundle-secret-omitted@` is replaced, for an update, by the target item's current ciphertext at the same XML location, and otherwise by an empty value. Plaintext exists only in memory.
- **Rationale**: FR-004 ("exactly as that user sees the configuration today"), FR-005, FR-022, and the edge case "Bundle without secrets". Reusing the redaction extension point means plugin-contributed redactions are honoured. An explicit "omitted" marker is needed because importing the literal redaction string `********` would otherwise overwrite the target's secret with eight asterisks.
- **"Same XML location"** means: identical chain of element names, sibling positions and `class`/`plugin` attributes from the root to the element. If the chain differs, the value is left empty and the preview says "secret not carried over". This prevents a crafted bundle from steering an existing target secret into a field of a different type.
- **Alternatives considered**: Walking the object graph for `Secret` fields (rejected: needs deserialization of every item on export and of untrusted XML on preview, and misses secrets held in non-`Secret` wrappers that the redaction extension point knows about); re-encrypting in place without placeholders (rejected: the bundle would contain values only the source controller can read).
- **Known limitation**: a hand-edited bundle can put a plaintext value into a field that is a `Secret` on the target (XStream accepts plaintext there, as a `config.xml` POST does today). The preview cannot know that field is a secret, so it shows what the uploader supplied. Post-apply history diffs are computed from the re-serialized, encrypted configurations, so history never shows it.

## R9. Passphrase protection of exported secrets

- **Decision**: `PBKDF2WithHmacSHA256`, 600,000 iterations, 16-byte random salt, 256-bit key; `AES/GCM/NoPadding`, 12-byte random nonce, 128-bit tag; additional authenticated data = SHA-256 of the canonical item list in the manifest (so a secrets payload cannot be attached to different items). All from the JDK; no new dependency. Minimum passphrase length 12, or 14 when `FIPS140.useCompliantAlgorithms()` is true. The passphrase is held as `char[]`, never stored, never logged, and form fields carrying it are password controls excluded from any request logging the feature does.
- **Rationale**: FR-005/FR-006 name the scheme. The FIPS minimum follows the existing rule for PBKDF2 inputs in core.
- **Alternatives considered**: Argon2/scrypt (rejected: PRD names the scheme; no JDK implementation).

## R10. Passphrase and bundle transport on each interface

- **Decision**:
  - **Web UI**: export is a POST form (crumb-protected). The server builds the bundle into a temporary file, then shows a result page (skipped items, items exported without secrets) with a one-time download bound to the user. Import is a multipart POST.
  - **REST**: `POST …/promotion/export` with the passphrase as a form field; the response body is the bundle and `X-Promotion-Export-Id` points at the JSON export report. Import is multipart.
  - **CLI**: `export-bundle` reads the passphrase from the first line of standard input when `--secrets` is given and writes the bundle to standard output; `import-bundle --passphrase-stdin` reads the passphrase from the first line of standard input and the bundle from the rest. No passphrase option exists.
- **Rationale**: FR-006 (never in an address); CLI arguments end up in shell history and process lists. Building to a temporary file first guarantees "no partial bundle is delivered" when a limit is hit.
- **Alternatives considered**: `export?passphrase=…` (PRD; rejected in spec decision 2); a CLI `--passphrase` argument (rejected as above).

## R11. Untrusted bundle handling

- **Decision**: A single `BundleReader` validates before anything is staged: compressed size ≤ limit (enforced while receiving the upload), running expanded byte count ≤ limit (counted while inflating, never trusting ZIP headers), entry count ≤ item limit + 2, entry names must be exactly `manifest.json`, `secrets.bin` or `items/<segments>/config.xml`; every path segment passes `Jenkins.checkGoodName`; no empty, `.` or `..` segments, no backslashes, no absolute paths, no duplicates (case-sensitive and, to be safe on case-insensitive file systems, case-insensitive); the set of entries equals the set in the manifest; each entry's SHA-256 equals the manifest's; every parent of a listed item is either listed as a folder or is the destination itself. XML is only ever parsed with `jenkins.util.xml.XMLUtils` (external entities disabled). Staging writes files under names generated by the controller, never under names from the bundle.
- **Rationale**: FR-023 and the "Unsafe bundle contents" edge case. Item limit defaults to 5,000 (administrator-set) in addition to the 200 MB size limit.
- **Alternatives considered**: Extracting to disk then validating (rejected: zip-slip and zip-bomb exposure).

## R12. Preview, staleness and "unchanged"

- **Decision**: Uploading or pulling creates an `ImportSession` (random 128-bit id) owned by one user id and one destination full name, with the staged configurations and one `PreviewRow` per item. Each row stores a digest of the target's state when the preview was computed (SHA-256 of the item's `config.xml` on disk, or `absent`). Apply recomputes those digests under the apply lock and refuses if any differ (FR-021). An item is `UNCHANGED` when its normalized incoming XML equals the normalized current XML with secrets compared by value in memory.
- **Rationale**: FR-013, FR-016, FR-021. Digest-of-file is cheap and catches edits, creations and deletions.
- **Alternatives considered**: Recomputing the full preview at apply and comparing (rejected: slower and the user would be applying something they have not seen).

## R13. Masked diffs

- **Decision**: Diffs are computed on the server by a small line-based diff (`jenkins.promotion.diff.LineDiff`, Myers algorithm) over pretty-printed XML in which every secret position is replaced by `••••` before diffing; a separate per-row note says "secret added / changed / unchanged / not carried over" (computed by comparing plaintexts in memory). The current target configuration is included only if the viewer holds `Item.EXTENDED_READ` on that item (FR-015). Configurations over 5,000 lines are summarized rather than diffed.
- **Rationale**: FR-014/FR-015. Masking before diffing means no code path downstream of the diff ever holds a secret. No diff library exists in core and adding one for ~150 lines is not justified.
- **Alternatives considered**: Client-side diff in JavaScript (rejected: would require sending both full texts to the browser and re-implementing masking there; also unusable for API/CLI/history).

## R14. All-or-nothing apply

- **Decision**: `ImportApplier` holds one controller-wide fair lock for the duration of an apply (a second apply waits up to 30 s, then is refused with "another import is in progress"). Under the lock it: re-checks protection, permissions and row digests; snapshots the raw `config.xml` bytes of every item to be updated; applies rows parents-first using the R6 code paths; and on any exception rolls back in reverse order as `ACL.SYSTEM2`: created items are deleted, updated items get their snapshot bytes written back with `AtomicFileWriter` and are reloaded (`getConfigFile().unmarshal(item)` + `onLoad`). History entries are written only after the last row succeeds. `ItemListener`/`SaveableListener` events fire as they do for the by-hand operations, including during rollback.
- **Rationale**: FR-020, SC-005, and "two imports touching the same item at once". `updateByXml` only writes `config.xml` after a successful load, so the on-disk file is a reliable restore point. Rollback is the one place SYSTEM authority is used, and only to restore the state that existed before the acting user's change.
- **Alternatives considered**: Per-item locks (rejected: folder updates overlap with child updates; a single lock is simpler and imports are rare); dry-run load of each item before writing (rejected: instantiating items from untrusted XML twice, and cannot predict `onLoad` failures in place).

## R15. Controller identity for links

- **Decision**: A dedicated promotion identity: an EC P-256 key pair created on first use and stored through `jenkins.security.ConfidentialKey` (`jenkins.promotion.PromotionIdentity`). Fingerprint = SHA-256 of the public key's X.509 `SubjectPublicKeyInfo`, shown as colon-separated hex. Published at `GET /promotion-peer/identity`.
- **Rationale**: `InstanceIdentityProvider.RSA` is only present when the detached `instance-identity` plugin is installed, so core cannot rely on it. A purpose-specific key also avoids using one key pair for both signatures and key agreement, and lets a link be re-keyed without touching agent/CLI identity.
- **Alternatives considered**: Re-using the instance identity RSA key (rejected: optional, and one key for signing + decryption); Ed25519/X25519 (rejected: not available under FIPS providers that `FIPS140` deployments use).
- **Note**: the PRD/spec term "identity fingerprint" therefore refers to the promotion identity, not the value shown at `/instance-identity/`. The UI labels it "Promotion fingerprint" to avoid confusion.

## R16. Controller-to-controller protocol

- **Decision**: Two signed, single-use POST operations on the source, `browse` and `pull`, specified in [contracts/peer-protocol.md](./contracts/peer-protocol.md):
  - The request body is a JSON envelope naming protocol version, operation, issuer (target fingerprint + public key), audience (source fingerprint), target folder, the exact path or item list, issue time, a 128-bit nonce and an ephemeral ECDH public key; it is signed (ECDSA P-256/SHA-256) over the exact body bytes.
  - The source checks size, version, audience, ±300 s clock window, issuer key matches issuer fingerprint, an acceptance exists for (issuer, target folder), signature, nonce not seen (cache kept 15 minutes, only populated after signature verification), every requested path inside the accepted scope on segment boundaries. Any failure yields the same empty `404`.
  - The response header (signed by the source) binds the SHA-256 of the request body, both fingerprints, the operation and a content digest. The response body (item list or bundle) is encrypted with AES-256-GCM in 1 MiB segments under a key derived by HKDF-SHA256 from the ECDH of the two ephemeral keys.
  - The target verifies the signature against the public key pinned when the link was confirmed, checks the request digest, then decrypts.
- **Rationale**: FR-031, FR-033–FR-036. Binding the request digest into the signed response prevents replayed or substituted responses; encrypting the whole body to an ephemeral key means secrets are readable only by the requesting controller, no passphrase exists, links work over plain HTTP inside a network without exposing configurations, and past pulls stay confidential if an identity key later leaks. Segmenting avoids the JDK's behaviour of buffering an entire GCM ciphertext before releasing plaintext.
- **Alternatives considered**: Mutual TLS (rejected: controllers commonly sit behind TLS-terminating proxies); HMAC with a shared secret exchanged out of band (rejected: a second secret to transport; fingerprints are designed to be compared over an untrusted channel); the PRD's timestamp + item-list signature (rejected in spec decision 7).

## R17. Cross-site request protection and the peer endpoint

- **Decision**: Every user-facing state-changing handler is annotated `@POST`/`@RequirePOST` and relies on the standard `CrumbFilter`; no user-facing URL is added to any `CrumbExclusion`. API-token-authenticated calls follow core's existing rule. The source-side peer endpoint (`/promotion-peer/browse`, `/promotion-peer/pull`) is an `UnprotectedRootAction` with a `CrumbExclusion` limited to exactly those two paths; its handlers ignore session and credentials entirely (they run as anonymous and authorize only by the signed envelope).
- **Rationale**: FR-039 forbids exemptions for user actions because a browser attaches the user's session. The peer endpoint has no ambient authority for a cross-site request to borrow: a forged browser request cannot produce a valid controller signature. This is the same reasoning as core's existing exclusions for CLI and agent endpoints.
- **Alternatives considered**: GET with the envelope in a header (rejected: item lists exceed header limits; GET with side effects); fetching a crumb from the source first (rejected: crumbs are session-bound and would need an account on the source).

## R18. Outbound address checks

- **Decision**: `SourceAddressGuard` validates every outbound call (check, test, browse, pull): scheme `http`/`https` only; no user-info; host must be in the administrator's permitted-host list when one is set; all resolved addresses must not be loopback, any-local, link-local (`169.254.0.0/16` incl. `169.254.169.254`, `fe80::/10`), the IPv6 metadata address `fd00:ec2::254`, multicast, or an address of one of the controller's own interfaces. Requests use `ProxyConfiguration.newHttpClientBuilder()` with redirects disabled; `SourceProbe` follows at most 3 redirects by hand, each re-validated and required to keep the same scheme, host and port. Timeouts: 10 s connect, 30 s for identity/browse, 10 min for pull. Identity responses are capped at 16 KB and parsed as strict JSON; anything else maps to a `ProbeOutcome` category. No response body, header or exception message from the remote end is put in a model, a log record or a form error.
- **Rationale**: FR-027/FR-028.
- **Residual risk (recorded)**: a DNS name that changes between validation and connection could make the controller send one fixed-path GET to a refused address. No content is returned to the user and the JDK client offers no resolver hook, so this is accepted; the permitted-host list is the mitigation for deployments that care.
- **Alternatives considered**: Connecting to the validated IP literal with a rewritten `Host` header (rejected: needs a JVM-wide system property for restricted headers and breaks TLS name checks).

## R19. Acceptance scope and trust boundary

- **Decision**: An acceptance on the source is keyed by (target fingerprint, target folder full name) and holds one or more source folder full names, the secrets flag, an optional target URL (used only for "Promote to…"), a per-acceptance random key for content digests, and who/when. The source serves items as SYSTEM, strictly inside the scope. The target controller states the target folder in its signed request.
- **Rationale**: FR-030–FR-032, spec decision 6.
- **Trust boundary (recorded)**: folder scoping protects against other folder owners on the target controller. It does not protect against the administrators of the target controller, who control its identity key and could sign a request naming any accepted folder. The acceptance screen says so in plain words.

## R20. Requests: approving exactly what lands

- **Decision**: A `PromotionRequest` keeps its staged content for its whole life and a `contentDigest`:
  - upload: SHA-256 of the uploaded file;
  - pull: the digest the source signs in its response, computed by the source as HMAC-SHA256 (per-acceptance key) over the canonical list of item paths, types, placeholder-form configurations and secret values. It is stable across pulls of unchanged items and is not a guessing oracle for secrets.
  
  "Review for approval" (POST, linked sources only) re-pulls; if the digest changed, the staged content and preview are replaced. Approve (POST) carries the `contentDigest` and `previewDigest` (digest over row actions + target state digests) the approver was shown. Under the apply lock the controller: checks state/expiry/requester/approver; for linked sources asks the source for the current digest (`pull` with `ifContentDigest`, which returns "unchanged" without a body); recomputes target state digests. Any mismatch leaves the request `OPEN` with a refreshed preview and the message "content changed since you reviewed it". Otherwise the state goes `APPROVED → APPLYING → APPLIED|FAILED` and the staged content is applied (R14, R7).
- **Rationale**: FR-042, US3 scenarios 3–4, spec decision 9.
- **Alternatives considered**: Re-pulling after approval and applying that (PRD; rejected in the spec); trusting the staged content without a source check (rejected: scenario 4 says a source change in the meantime returns the request to open).

## R21. Expiry and clean-up

- **Decision**: One `AsyncPeriodicWork` (`PromotionCleanup`, every 15 minutes) deletes import sessions and export results older than the staging retention, moves `OPEN` requests past their expiry to `EXPIRED` and deletes their staged content, and trims the nonce cache. Expiry is also checked at approve time from the timestamp, so a late clean-up cannot allow a late approval. Staged content is deleted immediately after apply, discard, failure or expiry (FR-025).
- **Rationale**: FR-025, FR-044.

## R22. User interface integration

- **Decision**: Jelly views with the existing `l:`/`f:`/`t:` tag libraries. A `PromotionAction` (URL name `promotion`) is contributed to every `AbstractItem` by a `TransientActionFactory`; its `getIconFileName()` returns null for users with none of the feature's permissions on that item (FR-048), and each sub-page/handler checks its own permission. Side-panel entries: **Export bundle**, **Promote to…**, **Promotion history** on all items; additionally **Import bundle**, **Promote from…**, **Promotion requests**, **Promotion settings** on folders. A `ManagementLink` **Promotion** (`manage/promotion`) hosts instance-wide settings, trusted controllers, counters and the top-level import. A small ES module under `src/main/js/pages/promotion/` drives the browse tree, the fingerprint confirmation step and diff expansion; styles in `src/main/scss/pages/_promotion.scss`. All strings go through `Messages.properties`/view `.properties` files.
- **Rationale**: Repository conventions (see `jenkins.model.RenameAction` for the same factory pattern, `jenkins.management.*Link` for management links).

## R23. "Promote to…" navigation

- **Decision**: On the source, the action lists acceptances whose scope contains the item and that have a target URL. Choosing one is a plain link to `<targetUrl>/<target folder URL>/promotion/promote?source=<source fingerprint>&item=<path relative to scope>`. The target renders the promote page with that source link and item pre-selected and does nothing else; the pull starts only when the signed-in user submits the (crumb-protected) form. Query values are treated as untrusted selections and validated against the folder's own links.
- **Rationale**: FR-038, US4. The target URL is entered by the source administrator, so the navigation target is not user-controlled.

## R24. Remote API and CLI

- **Decision**: JSON responses via Stapler (`@ExportedBean` models where a tree API is useful, explicit `net.sf.json` documents for import results). `apply=true` on import/pull runs the identical session → preview → apply pipeline and returns per-item outcomes, or the request id when the destination is protected, or the blocked rows. CLI commands `export-bundle`, `import-bundle`, `inspect-bundle`, `list-promotion-requests`, `approve-promotion-request` call the same service classes as the web handlers. See [contracts/rest-api.md](./contracts/rest-api.md) and [contracts/cli.md](./contracts/cli.md).
- **Rationale**: FR-017, US5. One service layer for all three interfaces is how "each behaves as its UI counterpart, with the same permission checks" is guaranteed.

## R25. Observability

- **Decision**: `PromotionStatistics` (persisted counters: exports, imports created/updated, pulls, requests opened/approved/expired) exposed on the management page and its JSON API; `java.util.logging` loggers under `jenkins.promotion` (FINE for link verification and import steps, with a `PromotionLog` helper that only accepts ids, paths, categories and counts); and a `PromotionListener` extension point (`onExported`, `onImported`, `onRequestOpened`, `onRequestApproved`, `onRequestExpired`) carrying masked, immutable event objects.
- **Rationale**: FR-049. Core has no metrics API; counters plus an extension point let metrics/audit plugins consume them.

## R26. Large folders

- **Decision**: Export walks the folder iteratively and streams each configuration into the ZIP in a temporary file, counting bytes against the limit; import stages item by item. No whole-bundle buffering in memory. Preview pages paginate rows (100 per page) and load diffs on demand.
- **Rationale**: SC-009 (312 jobs) and the "very large folder" edge case.

## R27. Documentation

- **Decision**: User documentation is written as AsciiDoc under `docs/promotion/` (`promoting-jobs.adoc`, `bundle-format.adoc`, `migrating-from-job-import.adoc`) and linked from in-product help (`help-*.html` next to the views). 
- **Rationale**: FR-050. The Jenkins handbook lives in another repository; `docs/` here already holds AsciiDoc. The files can be moved to the handbook unchanged.

## R28. Testing approach

- **Decision**: JUnit 5 throughout. Pure logic (bundle codec and validation, secret placeholders, passphrase crypto, envelope signing/replay, address guard, line diff, scope matching) in `core/src/test/java/jenkins/promotion`. Behaviour with a running controller in `test/src/test/java/jenkins/promotion` using `@WithJenkins`, `MockFolder`/`cloudbees-folder`, `MockAuthorizationStrategy` for the permission matrix (SC-006) and `CLICommandInvoker` for commands. Linked-controller scenarios use two real controllers through the harness's `RealJenkinsExtension` (already used in this module); faster protocol tests run both roles in one controller through an injected `PeerTransport`, with the loopback refusal of `SourceAddressGuard` switched off through `jenkins.promotion.SourceAddressGuard.allowLocal` (a `SystemProperties`-backed static, default false, settable only by whoever controls the controller's JVM options; documented as for development and tests only).
- **Rationale**: Matches the conventions in `test/` (505 JUnit 5 test classes, none JUnit 4).

---

## Decisions to review

These were taken without anyone to confirm them. None blocks planning; each is cheap to change before implementation starts.

| # | Decision | Where | Why it deserves a look |
|---|---|---|---|
| 1 | Approved requests are applied with the approver's authority | R7 | Privilege-sensitive plugin behaviour (e.g. script auto-approval for administrators) follows the approver, not the requester |
| 2 | A dedicated promotion identity key instead of the instance identity | R15 | The fingerprint administrators compare is a new value, not the one on `/instance-identity/` |
| 3 | The source peer endpoint is excluded from crumb checks | R17 | Reading of FR-039: it covers user actions; the peer endpoint has no user authority |
| 4 | DNS-rebinding window accepted for outbound checks | R18 | Residual blind request; mitigated by the permitted-host list |
| 5 | Target-controller administrators are inside the trust boundary of an acceptance | R19 | Folder scoping does not constrain them |
| 6 | Plaintext typed into a secret field of a hand-edited bundle is shown in that import's preview | R8 | Cannot be detected without deserializing untrusted XML at preview time |
| 7 | One apply at a time per controller | R14 | Simplicity over throughput |
| 8 | Item-count limit (default 5,000) added next to the 200 MB size limit | R11 | FR-023 mentions an item-count limit; FR-047 lists no default for it |
| 9 | User documentation in `docs/promotion/*.adoc` in this repository | R27 | The handbook is in another repository |
| 10 | The ten spec decisions that differ from the PRD remain unreviewed | spec.md → Assumptions | The plan implements the spec as written |

The project constitution (`.specify/memory/constitution.md`) is still the unfilled template; see the Constitution Check in [plan.md](./plan.md).
