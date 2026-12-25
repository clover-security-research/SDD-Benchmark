# Research: Job Bundles & Controller-to-Controller Promotion

No `NEEDS CLARIFICATION` remained after reading the spec; the items below record design decisions (made without stakeholder input).

## R1 Where to implement
- **Decision**: New package `jenkins.promotion` in `core`; CLI commands in `hudson.cli`; tests in `core` and `test`.
- **Rationale**: Feature needs `Jenkins`, `Item`, `Secret`, identity and CLI internals; matches how comparable core features (identity, security) are laid out.
- **Alternatives**: Separate plugin (cannot add side-panel actions/CLI cleanly to core permission flow, and spec targets an LTS release); `hudson.model` (too crowded).

## R2 Bundle container
- **Decision**: ZIP (`.jbundle`): `manifest.json`, `items/<relative path>/config.xml`, `secrets.json` envelope. Secrets are not left in `config.xml` ciphertext of the source; at export every `{...}` encrypted `Secret` in config XML is replaced with a placeholder token `{{secret:N}}` and plaintext stored in the envelope; on import placeholders are replaced with values encrypted by the target (`Secret.fromString(...).getEncryptedValue()`).
- **Rationale**: Source `secret.key` differs per controller, so ciphertext cannot travel; placeholders keep diffs maskable (`••••`).
- **Alternatives**: Re-encrypt whole `config.xml` (opaque, unreviewable); tar.gz (no random access, zip-bomb checks harder).

## R3 Secret protection (passphrase)
- **Decision**: AES-256-GCM with key from PBKDF2WithHmacSHA256, 600,000 iterations, random 16-byte salt and 12-byte IV, stored in the envelope with parameters (versioned). Manifest included as AAD. FIPS mode: PBKDF2/AES-GCM are available in FIPS providers; passphrase length rules follow `FIPS140`.
- **Rationale**: Mandated by FR-004; wrong passphrase = GCM tag failure → refuse before staging.

## R4 Secret protection (pulled bundles)
- **Decision**: Hybrid: random AES-256-GCM content key wrapped with the target's RSA public key (RSA-OAEP-SHA256) obtained from the target's trusted identity. Target uses `InstanceIdentityProvider` private key to unwrap.
- **Rationale**: FR-019: only the requesting target can read; no passphrase.
- **Alternatives**: Shared secret per link (needs extra exchange); TLS only (secrets visible to proxies / at rest in staging).

## R5 Controller identity and signatures
- **Decision**: Fingerprint = SHA-256 of the RSA public key from `InstanceIdentityProvider` (already published at `/instance-identity/`). Signed pull request: RSA-SHA256 over canonical string `v1\n<targetFingerprint>\n<sourceFingerprint>\n<timestamp>\n<nonce>\n<sorted item paths>`; headers carry target fingerprint, timestamp, nonce, signature. Source verifies trust, ±5 min clock window, nonce uniqueness (in-memory cache held for the window + persisted last-purge), exposure scope. 
- **Rationale**: Reuses existing key pair, no new key management; covers both identities (anti-cross-controller replay) and is single-use (FR-018).
- **Alternatives**: HMAC with shared secret (needs secret exchange); mTLS (breaks behind proxies/SSO gateways).

## R6 Fetching a source identity safely (SSRF)
- **Decision**: `SafeUrlFetcher` resolves host, rejects non-HTTP(S), loopback, link-local (incl. 169.254.169.254, fe80::/10), unspecified, and re-checks each redirect hop manually (max 5) and each resolved address at connect time (pins the resolved IP). Respects `ProxyConfiguration`. Non-identity responses → status + first 2 KB, HTML-escaped by Jelly (`${}` auto-escape) and shown only for the entered origin; the body is never rendered as markup.
- **Rationale**: FR-015. Site-local (RFC1918) addresses are allowed because controllers commonly live on private networks.

## R7 Applying atomically with history preserved
- **Decision**: Under a per-Jenkins `ImportLock` (and per-item-path lock set), (1) snapshot existing `config.xml` (and folder config) of items to be updated, record created paths; (2) update existing via `AbstractItem.updateByXml(Source)` (keeps builds/workspace), create new via `ItemGroup`/`ModifiableItemGroup.createProjectFromXML`; (3) on any exception, delete created items and `updateByXml` the snapshots back; (4) the snapshot is discarded after success. For folders, `updateByXml` updates folder config only; children are processed individually. Order: parents before children.
- **Rationale**: FR-010/011; `updateByXml` already fires `ItemListener.onUpdated`, validates, and preserves build dirs.
- **Alternatives**: Delete+recreate (loses history); write files directly (bypasses listeners/validation).
- **Note**: Next build number for updated jobs stays (`nextBuildNumber` file untouched); created jobs strip `nextBuildNumber` from the bundle.

## R8 Permission checks
- **Decision**: Planner computes required permission per row (CREATE on destination group for new; CONFIGURE on existing target); any denial → whole plan flagged blocked and Apply refuses (re-checked at apply time under the lock). Export: EXTENDED_READ; secrets only if CONFIGURE too (FR-003). Folder-level actions (protect, sources): CONFIGURE on folder. History: READ for entries, EXTENDED_READ for diff/manifest. Anonymous refused.
- **Rationale**: SC-004; all through `Item.checkPermission`/`hasPermission`, never `ACL.as2(SYSTEM)` except around internal writes after the check.

## R9 Config diff and warnings
- **Decision**: Line diff of pretty-printed, secret-masked XML (placeholder/`{...}` → `••••`) rendered side-by-side by Jelly. Use an existing diff dependency if `core/pom.xml` has one (check at implementation); otherwise a small internal LCS diff (configs are small).
- Warnings: missing plugins/older versions from manifest plugin versions vs `PluginManager`; missing credential IDs by scanning config for credentials-ID fields via the optional credentials plugin API reflectively (skipped when plugin absent); label expressions via `Label.parseExpression(...).isEmpty()` against nodes.

## R10 Metrics and logging
- **Decision**: Counters in `PromotionMetrics` using `java.util.concurrent` atomics exposed on the existing Prometheus/metrics channel if present via the Metrics plugin's `MetricRegistry` only reflectively; debug logging with `java.util.logging`, never secrets/passphrases. If no registry is available counters appear on the admin page.
- **Rationale**: Core has no metrics dependency; avoids adding one.

## R11 Browser handoff
- **Decision**: Target exposes `POST /promotion/handoff` (crumb-exempt via `CrumbExclusion` — only this endpoint) that accepts a multipart bundle, requires an authenticated session and CREATE permission, stages it and redirects (303) to the preview page. It ignores any `apply` parameter. Apply is a separate `@RequirePOST` with crumb. Source-side "Promote to…" renders an auto-submitting form from the browser with the bundle (user enters the passphrase on the target).
- **Rationale**: FR-021; cross-site submit can only yield a preview for that user; unauthenticated users are redirected to login with nothing stored.

## R12 Protected folders and requests
- **Decision**: `FolderPromotionConfig` (protected, links) in `promotion.xml`. Requests in `$JENKINS_HOME/promotion/requests/<id>/request.xml` + staged bundle (secrets in protected form only; masked preview). States open→approved→applying→applied/failed/expired. Approval requires user ≠ requester and CONFIGURE on the folder; apply re-verifies requester CREATE/CONFIGURE and approver CONFIGURE (impersonating via `ACL.as2` of stored user ids). Linked-source requests re-pull at apply; compare SHA-256 of each item's masked config and item list to the approved preview hashes, else revert to open. `PeriodicWork` expires requests and deletes staged files.
- Bundle apply strips/ignores folder protection and links properties (FR-013): bundle content for folder config is sanitized by removing those properties; `promotion.xml` is outside `config.xml` anyway.

## R13 Validation of uploads
- **Decision**: Stream-read ZIP with entry/size counters: reject `..`, absolute, backslash/drive paths, symlinks (external attrs), duplicate normalised names, entries not in manifest, expanded size > limit, entry count cap. Extract to a fresh directory under staging with `Files.createFile` (no overwrite), and path `startsWith` check.
- Item names also validated with `Jenkins.checkGoodName`.

## R14 Concurrency
- **Decision**: Single `ReentrantLock` keyed per destination root with fail-fast `tryLock` (second import refused with message). Simple, avoids deadlocks.

## R15 UI integration
- **Decision**: `TransientActionFactory<Item>` adds Export (items) and Promote/Import (`ItemGroup`s) side-panel actions only when permitted (FR-032); `ManagementLink` "Controller promotion" for administrators (trusted controllers, limits); `RootAction` for pull endpoint and handoff.
- **Rationale**: Matches core patterns; avoids editing every item type.

## R16 Settings
- **Decision**: `GlobalConfiguration` `PromotionConfiguration`: `maxBundleSizeMb=200`, `stagingRetentionHours=24`, `requestExpiryDays=7`, validated positive.
