# Phase 0 Research

No NEEDS CLARIFICATION remained in the spec; decisions below were made without a human available and are recorded for review.

## R1. Where the feature lives
- **Decision**: New package `jenkins.promotion` in `core`, CLI commands in `hudson.cli`, tests in `core` and `test`.
- **Rationale**: Needs `Item`, `Secret`, `ConfidentialStore`, `InstanceIdentityProvider`, `CLICommand`; the spec says core features need no flag.
- **Alternatives**: Separate plugin (cannot add permission-neutral core hooks; spec targets LTS release of Jenkins itself).

## R2. Folder settings without the Folder plugin
- **Decision**: Protected flag and source links are held in a `promotion.xml` in the item directory of any `ItemGroup` that is an `AbstractItem`, read/written via `XmlFile`, edited through an action in the folder side panel requiring Item/Configure. Protection is evaluated by walking from each target path up through ancestors.
- **Rationale**: Core has no folder type or folder-property extension. A sidecar file works for any folder implementation and is covered by item copy/rename via `ItemListener`.
- **Alternatives**: Depend on cloudbees-folder `FolderProperty` (not possible in core); store in global config (loses locality, breaks on rename).

## R3. Bundle format and large exports (FR-001, FR-012, FR-015)
- **Decision**: Zip with `manifest.json`, `items/<relpath>/config.xml`, `secrets.json`. Written and read as streams to a temp file; configs are processed one item at a time. Reader enforces max size, max entries, per-entry and total expansion ratio, normalised-path confinement, no duplicates, and manifest/content match before anything is staged.
- **Rationale**: Memory is O(largest config), not O(bundle).
- **Alternatives**: In-memory zip (fails SC-007/FR-015); tar (less tooling for `bundle-inspect`).

## R4. Secret handling (FR-003, FR-021)
- **Decision**: On export, each config is scanned for values that decrypt via `Secret.decrypt` (and `ConfidentialKey`-protected forms); the XML keeps a placeholder and plaintext is moved into `secrets.json` keyed by item and XPath-like location, then the whole section is AES-256-GCM encrypted with a PBKDF2-HMAC-SHA256 (600,000 iterations, random salt, IV) key. On import, secrets are substituted and re-encrypted with the target `Secret` key. Pulled bundles use hybrid encryption: random content key wrapped to the target's instance-identity public key (RSA-OAEP).
- **Rationale**: Meets the "publicly documented" requirement with standard primitives and no new dependency. Passphrases are held only in memory (char[] zeroed) and never persisted.
- **Alternatives**: Leaving secrets in config under source key (unusable on target); a custom scheme (unaudited).

## R5. Atomic apply (FR-011)
- **Decision**: Under a lock keyed per destination root, snapshot each existing item's config and (for folders) its config file into a temp dir, write updates via `Items.load`/`Item.updateByXml`-style paths, and create new items; on any failure restore snapshots and delete created items, using `ItemListener` suppression guards. Re-validate existence, type and permissions immediately before writing.
- **Rationale**: Preserves history/workspace because updates reuse the item object. Type mismatch is rejected at preview.
- **Alternatives**: Delete/recreate (loses history).

## R6. Linked controllers and signed pulls (FR-016..FR-022)
- **Decision**: Fetching identity page uses `ProxyConfiguration`-aware client with ≤5 redirects, http/https only, no credentials forwarded, SSRF host allow-list from admin setting. Pull request: JSON body signed with the target's instance identity key (RSA SHA-256) over `{source fingerprint, items, timestamp, nonce, target fingerprint}`; source checks trusted-controller entry, timestamp ≤5 min, a nonce cache (persisted until expiry), scope, then serves a bundle encrypted to the target key and signed by the source identity; target verifies against the pinned fingerprint. Pull endpoint is an `UnprotectedRootAction` that authenticates solely by signature and runs as SYSTEM restricted to scope.
- **Alternatives**: API tokens on source (requires source accounts, rejected by spec).

## R7. Browser handoff (FR-023)
- **Decision**: Source page does an auto-submitting cross-site form POST of the bundle to the target `promote/stage`. Because the target's crumb cannot be known, this endpoint only stages (no state change to items), requires authentication (redirect to login preserving the request via a short-lived server-side holder), is tied to the user, and the staged preview's Apply is a normal `@RequirePOST` with crumb. Referer/Origin are not trusted; staging is rate-limited and size-limited.
- **Alternatives**: Exempting apply from CSRF (rejected by spec).

## R8. Protected folders and requests (FR-024..FR-028)
- **Decision**: Single `PromotionService.submit()` entry point used by UI, HTTP, CLI and handoff decides apply vs create request, so no path bypasses protection. Requests persisted as XML with SHA-256 digests of each reviewed config; approval stores approver ≠ requester and Configure check; apply re-fetches (linked) and compares digests. Expiry by `AsyncPeriodicWork`.

## R9. Preview diff and masking
- **Decision**: Normalised line-based diff of pretty-printed XML; secrets masked as `********` before diff computation, so plaintext never reaches rendering. Warnings: plugin set from manifest vs `PluginManager`, credential IDs found by scanning for `credentialsId` elements vs the credentials providers lookup (via reflection-free `ExtensionList` of an optional `CredentialIdResolver` extension point, default no-op), label expressions against `Jenkins.getLabel(...).isEmpty()`.

## R10. History, metrics, audit (FR-029..FR-031)
- **Decision**: `PromotionHistory` appends to `promotion-history.xml` per item; UI action `Item/Read`, details gated by `Item/EXTENDED_READ`. `PromotionListener` ExtensionPoint. Counters via existing `jenkins.metrics` facilities if present, else JMX-free in-memory counters exposed in a management page.

## R11. Permissions
- **Decision**: Reuse existing permissions only (no new `Permission`): export-with-secrets = `Item.CONFIGURE`; export-without = `Item.EXTENDED_READ`; import = `Item.CREATE` on destination + `Item.CONFIGURE` on updated items; root import and trusted controllers = `Jenkins.ADMINISTER`; settings = `Jenkins.ADMINISTER`.

## R12. Diff library
- **Decision**: Check core's classpath for an existing diff utility; otherwise implement a small LCS-based line diff internally. No new dependency either way.
