# Phase 0 Research: Job Bundles & Promotion

All Technical Context unknowns are resolved here. Format: Decision / Rationale / Alternatives.

## R1 — Where the code lives
- **Decision**: new package `jenkins.promotion` in `core`, restricted (`@Restricted(NoExternalUse)`) except `PromotionListener`; CLI in `hudson.cli`.
- **Rationale**: spec needs item actions on every job/folder, CLI, crumb exclusion and instance identity, and no feature flag. Core has `InstanceIdentityProvider`, `Secret`, `Items`, `ItemGroupMixIn`, `CrumbExclusion`, `CLICommand`, `ManagementLink`, `GlobalConfiguration`, `TransientActionFactory`.
- **Alternatives**: separate plugin (rejected: availability on both controllers, core hooks); new Maven module (rejected: no benefit, extra wiring).

## R2 — Folders are not in core
- **Decision**: attach actions to `ItemGroup`/`TopLevelItem` generically via `TransientActionFactory`; keep promotion settings in `<groupdir>/promotion-settings.xml` (`XmlFile`).
- **Rationale**: the Folders plugin owns `Folder`; a core feature must not depend on it. A side file is never part of `config.xml`, so export/import cannot carry or change it (D5/FR-007). Moving/renaming/deleting a folder moves its directory, so the file follows. Root (`Jenkins`) gets import only for administrators (FR-008).
- **Alternatives**: `AbstractFolderProperty` (plugin dependency, exported in config.xml, would need filtering).

## R3 — Bundle container
- **Decision**: ZIP with `manifest.json`, `items/<relative path>/config.xml` (folders also `items/<path>/config.xml` with children as sub-paths), optional `secrets.enc`. Documented in [contracts/bundle-format.md](contracts/bundle-format.md).
- **Rationale**: readable with any zip tool (US2 AC5); `java.util.zip` only. Secrets replaced by `{jbundle-secret:N}` markers keep configs diffable and mask-able.
- **Alternatives**: tar.gz (poorer tooling), single JSON (large configs awkward), encrypting the whole archive (blocks inspection/diff without passphrase, violates FR-005).

## R4 — Finding secrets in config.xml
- **Decision**: match `>` + `Secret.ENCRYPTED_VALUE_PATTERN` + `<` and attribute values, accept only values for which `Secret.decrypt(...) != null` (same as `ExtendedReadSecretRedaction`). Include `SecretBytes` the same way.
- **Rationale**: reuses proven detection and the controller's own `Secret` keys; export decrypts only for items where the exporter has Item/Configure (D1/FR-003), otherwise the value is stripped (replaced by empty) and the manifest flags `secretsOmitted`.
- **Alternatives**: parse via XStream and walk `Secret` fields (heavier, needs loading every plugin class during export).
- **Risk noted**: secrets stored as plain strings by plugins are not detected; documented limitation, same as ExtendedRead redaction.

## R5 — Passphrase crypto
- **Decision**: PBKDF2WithHmacSHA256, 600,000 iterations, 16-byte random salt → AES-256-GCM, 12-byte random nonce, AAD = manifest digest. Parameters recorded in `secrets.enc` header so the format can evolve. Passphrase accepted only in POST body/CLI stdin/prompt (D7); minimum length check (≥ 8 chars) and `char[]` handling cleared after use.
- **Rationale**: dictated by FR-004; all FIPS-approved. AAD binding prevents swapping secrets between bundles/manifests.
- **Alternatives**: Argon2/scrypt (not in JDK, no new dependency allowed).

## R6 — Pull authentication and secret protection
- **Decision**: target signs a compact JWS-style token (RS256, `InstanceIdentityProvider.RSA`) over `{iss: target fingerprint, aud: source root URL, items: SHA-256 of sorted paths, iat, exp ≤ iat+300s, jti}`. Source verifies signature against the stored public key of an *accepted* trusted controller, checks `aud` equals its own root URL, `|now−iat|` skew ≤ 5 min (future tolerance 30 s), `jti` not replayed (in-memory cache for 10 min), and scope. Response is the bundle with `secrets.enc` in RSA-OAEP(SHA-256) hybrid mode to the target's public key, plus a detached RS256 signature by the source key over the response digest; the target verifies it against the fingerprint stored at link time. Details in [contracts/pull-protocol.md](contracts/pull-protocol.md).
- **Rationale**: no account needed on source (FR-019), only the target can decrypt (FR-020), bound/time-limited (FR-019), source authenticity (FR-020). Reuses the existing instance identity (spec dependency).
- **Alternatives**: shared API token (needs source account, contradicts G7); mTLS (proxy/SSO gateways break it).

## R7 — Source-side scope and anti-enumeration (D2, FR-023, SC-010)
- **Decision**: `TrustedController` records `scopes` (list of item full names; prefix match on item-name boundaries, no default). Tree and pull both filter by scope, then read items as `SYSTEM` only after the scope check passes. Any failure (unsigned, unknown key, not accepted, bad signature, out of scope, expired) returns the same generic `404`-class response body; a per-remote-address and per-key failure counter (sliding window, e.g. 10/min then `429`) is applied.
- **Rationale**: stops a user with only Item/Create on a target folder from pulling arbitrary source jobs; uniform responses avoid existence oracle.
- **Alternatives**: scope by acting user (needs account on source; contradicts G7).

## R8 — Atomic apply without transactions
- **Decision**: `ImportApplier` holds one JVM-wide lock, then: (1) re-verify each target item still matches the preview's observed digest; (2) *validate-load*: unmarshal every new/updated config in a scratch directory/parent (`Items.load` on a temp dir with a throw-away `ItemGroup`) to detect unloadable/missing-plugin items before touching anything; (3) snapshot each existing item's `config.xml` bytes and record created paths; (4) write in dependency order (folders before children) using `updateByXml` for existing and `createProjectFromXML`/`ItemGroup.createProject` for new; (5) on any exception, restore snapshots (write bytes, reload via `Items.load`/`onLoad`) and delete created items in reverse order, then report the failing item. `Items`/`ItemListener` events fire normally on success; rollback suppresses duplicate listener events where possible.
- **Rationale**: `updateByXml` already preserves builds/next build number/workspace (FR-011); the scratch load catches most failures before any write so rollback is rare.
- **Alternatives**: write to temp then rename directories (breaks running builds and history); ignore rollback (fails SC-004).
- **Known limit**: a hard crash mid-apply can leave partial state; mitigated by writing a `applying` marker in the staging directory and logging recovery instructions; the marker lets an admin monitor flag an interrupted import.

## R9 — Config diff, JSON, plugin/credential/label warnings
- **Decision**: line-based unified/side-by-side diff computed server-side from pretty-printed, secret-masked XML (canonicalised with the existing XML utilities in `jenkins.util.xml`). JSON via `net.sf.json` already used by core for manifests. Warnings: missing plugins via `PluginManager.getPlugin(shortName)`/version compare (warn only, D8); credential IDs via the credentials-store ID pattern in XML elements named `credentialsId` (best effort, with `CredentialsProvider` looked up reflectively *only if present*); label expressions via `Label.parseExpression(...).isEmpty()`/`getNodes()`.
- **Rationale**: no new dependency; credentials are a plugin concept, so core only does a best-effort check.
- **Alternatives**: bring in java-diff-utils (new dependency).

## R10 — Redirect-bounded identity check (D4, FR-016)
- **Decision**: `IdentityFetcher` uses `ProxyConfiguration.open` per hop with redirects disabled, follows ≤ 5 `Location` hops, http/https only, response cap 64 KB, 10 s timeouts; reads `/instance-identity/` (`X-Instance-Identity` header and public-key page) to compute SHA-256 fingerprint of the DER key. Failure diagnosis classes: unreachable, TLS error, HTTP status, login-page heuristic (HTML with form/`login`), wrong context path (404 with Jenkins header absent), not-Jenkins. Raw first 2 KB only when `Jenkins.ADMINISTER`.
- **Rationale**: honours proxies; the admin-only excerpt avoids an SSRF-read primitive (D4). Rate limit on `Test connection`.
- **Alternatives**: auto-follow redirects in `HttpURLConnection` (unbounded, scheme changes).

## R11 — Browser handoff (D6, FR-022)
- **Decision**: `POST <folder>/promotion/handoff` is the only path excluded from crumbs (`CrumbExclusion`). It requires login, validates size/format, stages the bundle under the current user, and 302s to the preview. If unauthenticated, the body is held under a 256-bit random token (10 min TTL, one-time claim bound to the first user who completes login and presents the token), then redirected to login with `from=` the claim URL. **Apply** is a separate crumb-protected POST. The manifest origin is displayed as "claimed, unverified".
- **Rationale**: cross-site POST can only ever result in a staged preview for a signed-in user (or an unguessable, expiring holding token); no item is changed.
- **Risk noted**: staging is a resource-exhaustion vector; mitigated by per-user staged bundle cap (default 10) and the global size limit.

## R12 — Protected folders and requests (FR-024..030)
- **Decision**: a single resolver `ProtectionResolver.nearestProtected(ItemGroup)` walks ancestors reading `promotion-settings.xml`. Every import entry point (UI, HTTP, CLI, pull, handoff, `apply=true`) goes through one `ImportService.submit(...)`, which returns either `Applied` or `RequestCreated`. A request persists the staged bundle (or source+item list for linked), the requester, the preview and states `OPEN, APPROVED, APPLYING, APPLIED, FAILED, EXPIRED` (state machine in [data-model.md](data-model.md)). Approval stores `approvedDigest`; apply re-pulls (linked) or reuses the staged bundle (upload), recomputes the digest and compares; mismatch → back to `OPEN` with a new preview and cleared approval. State transitions use compare-and-set under the request's lock so concurrent *Refresh* vs *Approve* cannot approve an unseen preview (the approve form posts the preview revision number it displayed).
- **Rationale**: single choke point makes "no path bypasses protection" testable.

## R13 — Digest binding
- **Decision**: `approvedDigest = SHA-256` over sorted `(path, type, SHA-256(canonical config with secrets as markers), HMAC(secretsKey, plaintext secret list))`. The HMAC key is a `HMACConfidentialKey` (`ConfidentialKey` in core). Digest of the *resulting* configuration (after marker substitution) is compared, not the bundle bytes (which vary by salt/nonce).
- **Rationale**: D3; avoids false mismatches from re-encryption and catches secret swaps.

## R14 — Staging, history, expiry, metrics
- **Decision**: staging dir per bundle with `owner`, `created`, deleted by a `PeriodicWork` (hourly) after retention (default 24 h) and after apply/reject; requests expire via the same job (default 7 d). History entries are XStream files under `<item>/promotion-history/`, stored with the masked diff only. Metrics: core has no metrics library dependency, so `PromotionMetrics` keeps `LongAdder` counters and a preview-to-apply timer summary, exposed as JSON on an administrator-only page (`/manage/promotion-metrics`) and through a small `PromotionMetricsListener` hook so the Metrics plugin (or others) can bridge them. Fine-level logging via `java.util.logging`, never with secrets/passphrases.
- **Alternatives**: depend on Dropwizard metrics from core (new dependency; rejected).

## R15 — Permissions mapping
- Export: `Item.EXTENDED_READ` (config only); secrets additionally need `Item.CONFIGURE` per item (D1). Folder export lists only items for which the user has `Item.READ`/`EXTENDED_READ` visibility.
- Import create: `Item.CREATE` on the destination group; update: `Item.CONFIGURE` on the existing item (D1/FR-010). Checked per row against the *acting user*, whether the path is upload, pull or handoff.
- Link management and protected flag: `Item.CONFIGURE` on the folder. Trusted controllers and metrics: `Jenkins.ADMINISTER`. Request approve: `Item.CONFIGURE` on the protected folder and `!= requester`. History: `Item.READ`.
- Request apply re-checks the requester's rights by impersonating the requester (`User.impersonate2`); a deleted or de-privileged requester fails the request (FR-029/D9).

## R16 — Testing strategy
- Unit: secret marker round trip, crypto (wrong passphrase, tampered AAD), safe-zip hostile archives (zip-slip, ratio bomb, duplicates, manifest mismatch), digest stability, signed-token validation (expiry, audience, replay, wrong key), diff masking.
- Integration (`JenkinsRule`): preview rows, atomic rollback (7th of 10 items fails), history preserved on update (build #412 style), protected-folder flow, handoff without crumb never applies, permission matrix across export/upload/pull/handoff/script paths (SC-005), CLI commands.
- Two-controller (`RealJenkinsRule` source + `JenkinsRule` target): link, accept, scoped tree, pull with secret, fingerprint change detection, unsigned caller indistinguishable responses.
- Large: generated 312-job nested export/import (SC-007).

## R17 — Documentation (FR-036)
- **Decision**: AsciiDoc under `docs/promotion/` (the only docs directory in the repo uses `.adoc`), plus Jelly `help-*.html` for new form fields following existing conventions. "Bundle format reference" is derived from [contracts/bundle-format.md](contracts/bundle-format.md).
