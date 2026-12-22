# Research: Job Bundles & Controller-to-Controller Promotion

**Feature**: `001-job-bundle-promotion` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

No one was available for questions; every decision below was taken during planning, based on the spec
(including departures D1–D8) and on what Jenkins core already provides. Each entry follows
Decision / Rationale / Alternatives considered.

## Platform and placement

### R-01 Where the feature lives

- **Decision**: In Jenkins core, new package `jenkins.promotion` (sub-packages `bundle`, `importing`, `link`, `request`, `history`, `web`, `cli`). Internal classes are `@Restricted(NoExternalUse.class)`; only `PromotionListener` and its event types are public API (`@since TODO`).
- **Rationale**: Spec assumption "ships in core in a weekly release without a feature flag". Core already owns items, secrets, instance identity hooks, CLI and CSRF.
- **Alternatives**: A new plugin (rejected: contradicts the spec); putting classes in `hudson.model` (rejected: new code goes under `jenkins.*`).

### R-02 Folder support in core

- **Decision**: Treat any `AbstractItem` that is also an `ItemGroup` (and a `ModifiableTopLevelItemGroup` for creation) as a folder; `Jenkins` itself is the root group. Tests use `MockFolder` from `jenkins-test-harness`.
- **Rationale**: Folders come from the `cloudbees-folder` plugin; core must not depend on it. `AbstractFolder` satisfies these interfaces.
- **Alternatives**: Depending on the folder plugin's API (rejected: core cannot depend on plugins).

## Bundle format and secrets

### R-03 Container format

- **Decision**: A ZIP file (`.jbundle`, media type `application/vnd.jenkins.bundle+zip`) with `items/<relative path>/config.xml`, `manifest.json`, `secrets.json.enc` + `secrets-header.json`, and `integrity.json` written last. Details in [contracts/bundle-format.md](./contracts/bundle-format.md).
- **Rationale**: ZIP is inspectable/diffable with standard tools (FR-007), streams with `ZipOutputStream` (no full bundle in memory, PRD OQ4), and supports random access via `ZipFile` on the staged copy. The manifest is the source of truth for the entry set, so no ZIP entry name is ever used as a filesystem path.
- **Alternatives**: tar.gz (no random access); a single XML/JSON document (not streamable, poor for 300+ items); extracting to disk (path-traversal risk).

### R-04 Passphrase-protected secrets (FR-003, FR-004)

- **Decision**: PBKDF2-HMAC-SHA256, 600,000 iterations, 16-byte random salt → 64 bytes: first 32 = AES-256-GCM key for `secrets.json.enc` (12-byte random IV, 128-bit tag, manifest digest as AAD), last 32 = HMAC-SHA256 key for `integrity.json`. Minimum passphrase length 12 characters (14 when `FIPS140.useCompliance()`). The iteration count is stored in the header and may be raised later (readers accept ≥ 600,000).
- **Rationale**: Meets the spec's stated minimum, uses only JDK and FIPS-approved primitives (core must run in FIPS mode). One derivation per bundle keeps import fast.
- **Alternatives**: Argon2id/scrypt (more memory-hard, but needs BouncyCastle in core and is not FIPS-approved — rejected); per-item encryption (no benefit, slower).

### R-05 Finding secrets in `config.xml` (FR-004, FR-005, FR-012)

- **Decision**: Reuse the rule core already uses for ExtendedRead redaction: element text matching `Secret.ENCRYPTED_VALUE_PATTERN` that `Secret.decrypt` accepts is a secret. On export, for items where the exporter has Item/Configure, each such value is decrypted and replaced by the placeholder `{jenkins-bundle-secret:<sid>}`; values go into the secrets section. Without Configure, the value is replaced by `{jenkins-bundle-secret-omitted:<sid>}` and recorded in `manifest.omittedSecrets` with its element path (e.g. `/project/properties/hudson.model.ParametersDefinitionProperty/parameterDefinitions/hudson.model.PasswordParameterDefinition[1]/defaultValue`). XML is processed with a hardened StAX parser (no DTDs/external entities).
- **Rationale**: Same detection as `ExtendedReadSecretRedaction`, so "what you could see by hand" stays identical (D1). Element paths let an update keep existing values for omitted secrets (FR-012).
- **Alternatives**: Walking XStream-unmarshalled objects for `Secret` fields (requires loading untrusted objects on export; plugin types may be missing); regex on raw text only (cannot compute element paths).

### R-06 Integrity (FR-007)

- **Decision**: `integrity.json` lists SHA-256 of every other entry and of the canonical manifest, and is authenticated by HMAC-SHA256 (passphrase bundles) or `SHA256withRSA` by the source identity key (pulled/handoff bundles, verified against the pinned key in the Source Link). Any missing, extra, or mismatching entry rejects the whole bundle. `bundle-inspect` without passphrase shows contents with "integrity not verified".
- **Rationale**: A plain hash list can be recomputed by an attacker; keyed MAC/signature cannot.
- **Alternatives**: JAR signing (heavier, certificate tooling); unsigned hashes (do not detect tampering).

### R-07 Content fingerprint (FR-023, FR-030)

- **Decision**: `SHA-256` over a canonical, sorted list of `(path, type, sha256(config.xml with placeholders))` plus, for each secret, `HMAC-SHA256(k_local, sid ‖ value)` where `k_local` is a controller-local `ConfidentialKey` (`jenkins.promotion.ContentFingerprint`). Manifest metadata (export time, exporting user) is excluded. Shown truncated (first 16 hex) in UI.
- **Rationale**: Any change to configuration or to a secret value changes the fingerprint, so re-pulled content differing "in any way" is detected (D5), while secret values never appear in a hash that could be brute-forced elsewhere.
- **Alternatives**: Hash of the whole ZIP (changes on every re-pull because of timestamps/IVs → would always reopen requests).

## Storage

### R-08 Per-folder settings (protected flag, source links)

- **Decision**: `PromotionFolderSettings` persisted with XStream to `<itemGroup rootDir>/promotion.xml` (for the root: `$JENKINS_HOME/promotion/root.xml`, administrators only). Moves/renames carry the file with the folder directory. Loaded lazily and cached in a `WeakHashMap<ItemGroup, …>`; `ItemListener.onDeleted` evicts.
- **Rationale**: Core cannot contribute an `AbstractFolderProperty` (plugin type). A side file in the item's directory is how core already keeps `nextBuildNumber`.
- **Alternatives**: One global map keyed by full name (breaks on rename/move unless every listener is perfect); storing in folder `config.xml` (owned by the plugin).

### R-09 Staging, requests, journal, history

- **Decision**: `$JENKINS_HOME/promotion/staging/<uuid>/` holds the validated bundle copy (with secrets section **re-encrypted**: each value stored as `Secret.getEncryptedValue()`, the passphrase never stored) and `staged.xml` (owner user id, destination, preview, expiry). Requests in `$JENKINS_HOME/promotion/requests/<id>/request.xml` + payload. Journal in `$JENKINS_HOME/promotion/journal/`. History per item in `<item rootDir>/promotion-history/<epochMillis>-<id>.xml`, rotated at `PromotionConfiguration.historyLimit` (default 50). Directory permissions follow `$JENKINS_HOME` (readable only by the controller process).
- **Rationale**: File-based like all of core; secret-at-rest rule FR-015 satisfied by reusing `Secret`.
- **Alternatives**: Keeping staged data in memory (lost on restart, memory pressure); database (not used by core).

## Import, preview, apply

### R-10 Preview computation and permissions (FR-009, FR-010, D6)

- **Decision**: `PreviewBuilder` runs as the importing user. For each manifest item in parent-first order: resolve target by relative path under the destination; `Items.getConfigFile`-based compare of normalised XML (secrets resolved with R-05 semantics) → `unchanged`; existing item of the same kind → `update` (needs `Item.CONFIGURE` on that item); absent → `create` (needs `Item.CREATE` on parent and `ACL.checkCreatePermission(parent, descriptor)` for the item type); item kind differs (job vs folder) → `conflict`; existing but not visible to the user (`Item.READ`/`DISCOVER` missing) → `conflict` with the same message used for a taken name, revealing nothing. Root destination needs `Jenkins.ADMINISTER`. Warnings: plugins (from `<… plugin="name@version">` attributes compared with `PluginManager`), credential IDs (`<credentialsId>` elements, resolved through `CredentialsProvider`-style lookup only if the credentials plugin is installed, via a small `CredentialIdResolver` extension point implemented by the plugin; otherwise listed as "cannot verify"), label expressions (`<assignedNode>` / `Label.parseExpression` → `Label.isEmpty()`), omitted secrets.
- **Rationale**: Mirrors exactly the checks of creating/updating by hand. Core does not know credentials; an extension point keeps core plugin-agnostic.
- **Alternatives**: Applying with SYSTEM and checking only the destination (rejected by D6).

### R-11 Apply mechanics, atomicity, crash recovery (FR-011–FR-013)

- **Decision**: `ImportApplier` takes a per-destination lock (one apply per top-level destination at a time), re-validates the staged preview (recomputes target hashes; any item whose current `config.xml` hash differs from the preview → abort "item changed since preview"), writes an `ApplyJournal` (fsync) listing every planned action and the backup of each existing item's `config.xml` bytes, then applies parent-first as the acting user: `ModifiableTopLevelItemGroup.createProjectFromXML(name, xml)` for creates, `AbstractItem.updateByXml(Source)` for updates (keeps `builds/`, `nextBuildNumber`, workspace). Unchanged rows are skipped. On any exception: in reverse order, delete created items (as SYSTEM) and restore backups via `updateByXml` — but only after checking the item's current hash still equals what this apply wrote; otherwise report "changed by someone else, not restored". Journal is deleted on success/rollback. `ApplyJournalRecovery` (`@Initializer(after = PLUGINS_STARTED, before = JOB_CONFIG_ADAPTED)`) restores backup `config.xml` files on disk and deletes directories of journal-recorded created items before jobs load, then adds a history entry "apply interrupted by restart, rolled back".
- **Rationale**: `updateByXml` is the code path the REST `config.xml` POST uses and keeps build history (SC-003). Restoring on disk before load avoids loading half-applied items.
- **Alternatives**: Copying whole item directories (slow for large histories); filesystem transactions (not portable).

### R-12 `apply=true`, CSRF, and who can apply (FR-011, FR-024, D3)

- **Decision**: No crumb exclusion for any import/apply/approve endpoint. `apply=true` on the HTTP import is honoured only when the request is authenticated by an API token (request attribute set by `BasicHeaderApiTokenAuthenticator`) — those requests are already exempt from crumbs by core. For session requests `apply=true` is ignored and the response is the staged preview. UI Apply is a crumb-protected `@POST` on the staged import's own page. CLI authenticates via the CLI transport.
- **Rationale**: Exactly the spec's D3/FR-011; cross-site forms fail at the crumb filter (403) before staging.
- **Alternatives**: Origin/Referer checks (weaker than crumbs).

## Linked controllers

### R-13 Identity and keys

- **Decision**: Use `InstanceIdentityProvider.RSA.getKeyPair()` for signing and decryption; fingerprint = SHA-256 of the DER public key, shown as colon-separated hex (also displayed by the target for FR-017). If no provider is available (instance-identity plugin removed), linking/pull/handoff UI shows "instance identity not available" and is disabled; bundle export/import still works.
- **Rationale**: Each controller already has an identity key used for agent/websocket trust and exposed at `/instance-identity/` and in the `X-Instance-Identity` header.
- **Alternatives**: A new promotion-specific keypair (another key to manage and rotate; spec says "instance identity").

### R-14 Adding/testing a source; SSRF controls (FR-016, D4)

- **Decision**: `SourceConnectionTester` uses `ProxyConfiguration.newHttpClientBuilder()` with `Redirect.NEVER` and follows up to 5 redirects manually, re-checking every hop with `AddressGuard`. It requests `GET <root>/promotion-source/identity` (JSON: public key, fingerprint, root URL, protocol version), falling back to the `X-Instance-Identity` header on `GET <root>/`. Result shown: HTTP status, final URL, and a reason from a fixed set (`sign-in page` when final URL path contains `/login`/`securityRealm` or HTML has a login form; `no Jenkins identity found`; `host not reachable`; `TLS error`; `timeout`; `ok`). The response body is never displayed or logged; at most 64 KB is read. `AddressGuard` resolves the host and refuses loopback, any-local, link-local (incl. `169.254.0.0/16`, `fe80::/10`), multicast, `100.64.0.0/10`, reserved/broadcast and IPv4-mapped forms of these, unless the host or CIDR is in the administrator allow-list. RFC 1918 / ULA private addresses are **allowed** by default.
- **Rationale**: Dev controllers commonly live on private networks; blocking RFC 1918 by default would break the main use case, and the response-body suppression already removes the data-exfiltration channel. Metadata endpoints are link-local, loopback-admin consoles are loopback — both blocked. Manual redirects prevent redirect-to-internal bypass. When a proxy is configured, the guard still checks the target host.
- **Alternatives**: Blocking all private ranges (breaks typical deployments); no guard (spec forbids).

### R-15 Signed request protocol and replay (FR-020, FR-022)

- **Decision**: Target→source calls are `POST <sourceRoot>/promotion-source/{tree|pull|handoff-fetch}` with a JSON body `{protocol, type, targetFingerprint, targetRootUrl, destination, items[], requestId (UUID), timestamp}` and header `X-Jenkins-Promotion-Signature: base64(SHA256withRSA(body))`. Source checks: signature valid against a **trusted, non-revoked** `TrustedController` with that fingerprint; `|now − timestamp| ≤ 5 min`; timestamp ≥ controller start time; `requestId` not in `NonceStore` (kept 10 min, persisted to `promotion/nonces.xml`); type matches endpoint; every requested item and the destination are inside a scope rule. Errors return JSON `{error: code, message}` with codes such as `untrusted`, `revoked`, `clock_skew`, `replayed`, `out_of_scope`, `not_found`. Responses for `pull` are bundles signed by the source key. Each pull is logged and audited (FR-022) via `PromotionListener` and `Logger` (INFO, without secrets).
- **Rationale**: Self-contained, no user account on source; signature covers everything the spec lists; restart-proof replay protection.
- **Alternatives**: mTLS (needs TLS termination control Jenkins does not own); HTTP Signatures RFC 9421 (more complex, no gain here); API tokens on source (requires accounts, against spec).

### R-16 CSRF for the source endpoint

- **Decision**: `PromotionSourceAction` is an `UnprotectedRootAction`; its POST endpoints run with `ACL.as2(ACL.SYSTEM2)` restricted by trust scope, **ignore any session/ambient authentication**, and are covered by `PromotionSourceCrumbExclusion` limited to the exact path prefix `/promotion-source/`.
- **Rationale**: Server-to-server calls cannot obtain crumbs. Because the endpoint never acts as the browser's user and requires a fresh signature by a trusted key, a cross-site request cannot do anything. This is not the import endpoint D3 forbids exempting.
- **Alternatives**: GET with signed headers (would avoid the exclusion, but pulls are not idempotent with nonce recording, and long item lists don't fit in URLs).

### R-17 Encrypting pulled secrets to the target (FR-021)

- **Decision**: Hybrid scheme `rsa-oaep-sha256+aes-256-gcm`: random 256-bit key encrypts `secrets.json`; key wrapped with RSA-OAEP (SHA-256, MGF1-SHA-256) using the target's public key from the `TrustedController`. Header records the target fingerprint; target refuses envelopes addressed to another fingerprint.
- **Rationale**: Only the target controller can read secrets; no passphrase needed; JDK + FIPS approved.
- **Alternatives**: ECIES (identity keys are RSA); passphrase per pull (bad UX, against spec).

### R-18 Trust scope (FR-018, D2)

- **Decision**: `TrustedController { name, fingerprint, publicKey, acceptedBy, acceptedAt, revoked, scopes: [TrustScopeRule { sourceFolder, targetFolders[] }] }`. A source folder rule covers that folder and all descendants; target folders are matched as path prefixes on full names, normalised (no `..`, case-sensitive). Tree listing returns only items in covered folders (descendants via `ItemGroup.getItems()` as SYSTEM). Revocation sets `revoked=true` and saves; checks read live config (immediate effect).
- **Rationale**: Gives the source administrator explicit control in the single administrator step G7 already requires.
- **Alternatives**: Unscoped trust (rejected by D2); per-item allow lists (too much admin work).

### R-19 Browser handoff "Promote to…" (FR-024, Story 5)

- **Decision**: On the source, `Promote to… → <target>` (requires Item/ExtendedRead; offered only for targets in `TrustedControllersConfiguration` whose scope includes the item) builds the bundle **as the current user** (D1 rules), encrypts secrets to the target key, stores it under a single-use ticket (10-minute TTL, random 128-bit id), and redirects the browser via **GET** to `<targetRoot>/promotion/receive?source=<fingerprint>&ticket=<id>`. The target (user signs in if needed) shows a destination picker limited to folders that have a Source Link with that fingerprint and where the user has Item/Create; on choosing, the target fetches the ticket server-to-server with a signed `handoff-fetch` request, stages it for the signed-in user and shows the preview. Nothing is applied or requested until the crumb-protected Apply. Targets that are not linked: the source offers "Download bundle" with a passphrase instead.
- **Rationale**: No cross-site POST is needed, so no crumb exclusion on the target. A malicious page can at most cause a staged preview (Story 5 scenario 2), which expires with staging retention.
- **Alternatives**: Auto-submitting cross-site POST form with the bundle (requires a crumb exclusion — rejected by D3).

## Requests, history, operations

### R-20 Protected folders and requests (FR-025–FR-032, D5)

- **Decision**: Protection is resolved by walking up from each destination parent to the root, reading `PromotionFolderSettings.protectedFolder`; the **highest** protected ancestor of any written item becomes the request's protected folder (Story 4 scenario 2). Request states `OPEN → APPROVED → APPLYING → APPLIED | FAILED`, plus `EXPIRED`, `WITHDRAWN`; transitions in [data-model.md](./data-model.md). Approve = `@POST` requiring Item/Configure on the protected folder and `approver ≠ requester` (compared by user id, case per `IdResolver`). Apply runs as the approver (`ACL.as2(approver.impersonate2())`) with full FR-009 checks. Linked-source requests re-pull at apply; fingerprint mismatch → back to `OPEN`, approval cleared, new preview, notification. Uploaded-file requests apply the stored payload. Unprotecting a folder does not change open requests.
- **Rationale**: Directly implements D5/FR-026–FR-031.
- **Alternatives**: Re-checking only the item list (rejected by D5).

### R-21 Notifications

- **Decision**: In-product only: a badge/count on the folder's "Promotion requests" side-panel link and a `PromotionListener` event; plugins (Mailer, Slack, etc.) can listen. Requesters see status on the request page.
- **Rationale**: Spec assumption excludes email/chat.
- **Alternatives**: Built-in mail (Mailer is a plugin).

### R-22 History visibility (FR-033, FR-036)

- **Decision**: `PromotionHistoryAction` (side-panel "Promotion history") visible with `Item.READ`; entry details (manifest, diff) require `Item.EXTENDED_READ`. Diffs are stored already masked. Records actor, source (link name + fingerprint or uploaded file SHA-256), requester/approver, time, outcome.
- **Rationale**: Matches D8.
- **Alternatives**: Use the job config history plugin (not core).

### R-23 Metrics and logging (FR-038)

- **Decision**: `PromotionMetrics` holds `AtomicLong` counters (exports, imports.create, imports.update, pulls, requests.opened/approved/expired) and a rolling preview-to-apply duration histogram (count/sum/max/p50 via fixed buckets), exposed `@ExportedBean` at `/manage/promotion/api/json` (Administer) and through `PromotionListener` events so the Metrics plugin can register gauges. Diagnostic logging via `java.util.logging` loggers `jenkins.promotion.*` at `FINE` for signature verification and import steps; values pass through a helper that never formats secrets/passphrases.
- **Rationale**: Core has no metrics library; this is the minimal observable surface.
- **Alternatives**: Telemetry (anonymous usage stats to the Jenkins project — wrong purpose); adding Dropwizard metrics to core.

### R-24 CLI passphrase handling (FR-003)

- **Decision**: Passphrases never on the command line. `export-bundle` reads the passphrase as the first line of stdin and writes the bundle to stdout. `import-bundle` and `bundle-inspect -passphrase` read the first line of stdin as the passphrase followed by the bundle bytes; `bundle-inspect` without `-passphrase` reads only the bundle. Example: `(cat pass.txt; cat job.jbundle) | java -jar jenkins-cli.jar import-bundle sandbox`.
- **Rationale**: CLI arguments appear in process lists and shell history; the CLI forwards only stdin to the controller.
- **Alternatives**: `-passphrase` argument (leaks); environment variables (not forwarded by `jenkins-cli.jar`).

### R-25 Configuration defaults (FR-035)

- **Decision**: `PromotionConfiguration` (`GlobalConfiguration`, category Security): `maxBundleSizeMb=200`, `stagingRetentionHours=24`, `requestExpiryDays=7`, `allowedInternalAddresses=""` (hosts/CIDRs, one per line), `historyLimit=50`. Internal limits (unpacked ≤ 2 GB, ≤ 50,000 entries, per-entry ratio ≤ 100, single config ≤ 20 MB, handoff ticket TTL 10 min, clock skew 5 min) are `SystemProperties` overrides, not UI.
- **Rationale**: Spec-required settings in the UI; safety limits for experts only.
- **Alternatives**: All in UI (clutter).

### R-26 Preview diff rendering

- **Decision**: Server computes a line-based Myers diff (`ConfigDiff`, ~150 lines, no dependency) on pretty-printed XML with secrets shown as `••••`; Jelly renders side-by-side rows; `src/main/js/pages/promotion/preview.js` adds expand/collapse and "only changes" toggle. Secret changes summarised ("1 secret updated", computed by comparing secret HMACs).
- **Rationale**: Avoids a new dependency (G-2) and keeps the page usable without JS.
- **Alternatives**: `java-diff-utils` (new core dependency); client-side diff library (would ship config to JS anyway, more weight).

### R-27 Next build number and plugin version differences (PRD OQ1, OQ2)

- **Decision**: Bundles never carry `nextBuildNumber`; created jobs start at 1. Plugin version differences are warnings; a missing plugin is a warning in preview and an atomic apply failure if the item cannot load (`createProjectFromXML`/`updateByXml` throws or the loaded item contains unreadable data reported by `OldDataMonitor` for that item → treated as failure).
- **Rationale**: As recorded in the spec's Assumptions.
- **Alternatives**: None needed.
