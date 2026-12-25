# Phase 0 Research: Private Plugin Hub

Findings come from reading this checkout (13.4.0-pre). Each entry records a decision, why, and what was rejected. No `NEEDS CLARIFICATION` markers remain. Decisions that a person should confirm are collected in [Needs confirmation](#needs-confirmation).

## R1. Who owns the account catalog, and how stacks are reached

**Decision**: Each Grafana instance runs in one of three roles, set by `[plugin_hub] mode`:

- `standalone` (default): an account with one stack. Catalog and stack are the same instance.
- `hub`: owns the account's catalog, keys, hosts and stack registry. It is also a stack itself.
- `member`: a stack that pulls approved state from its hub over HTTPS.

Members poll every 60 seconds (with jitter) and authenticate with a per-stack credential issued by an account admin. The hub never calls a member and never sends it an install command. A Cloud control plane can implement the same [sync contract](./contracts/stack-sync.md); it is not built in this repository.

**Rationale**: Nothing in this repository maps an account to its stacks (only `cfg.StackID`). Pull works through customer firewalls, matches the spec's "when affected stacks next synchronize", and meets the 10-minute targets (SC-002, SC-011). Because install, pin and opt-in requests are served only by the stack they affect, that stack's own RBAC decides them. This satisfies FR-028 without trusting another instance's claims about a user.

**Alternatives considered**: Hub pushes to stacks (needs inbound access and a credential able to change every stack). Shared database (couples stack versions and breaks isolation). grafana.com as the only control plane (impossible for air-gapped and self-managed customers).

## R2. Storage

**Decision**: New tables in the Grafana SQL database, accessed through `db.DB`. Secret values go in the existing `SecretsKVStore`.

**Rationale**: `pluginstore` can load plugins inside its Wire provider, before the embedded API server exists. Trusted keys and revocations must be readable at that moment, or a revoked plugin would start on every restart. Approval also needs an atomic compare-and-set and unique constraints. The repository calls migrations a "last resort", so this is justified in the plan's Complexity Tracking.

`SecretsKVStore` is used instead of a new encrypted column because its table is already covered by secret re-encryption.

**Alternatives considered**: App Platform kinds in unified storage (preferred direction for Grafana, but unavailable at plugin load and namespaced per org or stack rather than per account). `kv_store` (no compare-and-set or uniqueness, so concurrent approvals could both win).

## R3. Where Hub plugins live on disk

**Decision**: A separate root, `[plugin_hub] path` (default `data/plugin-hub`), never inside `paths.plugins`:

```text
staging/<random>/                       # holding area; emptied at startup
versions/<plugin-id>/<version>-<digest>/ # verified, immutable
active/<plugin-id>.json                 # which version this disk runs; replaced by atomic rename
cache/<sha256>                          # prefetched archives, never loaded
```

A new `HubSource` implements `plugins.PluginSource`, keeps `ClassExternal`, and lists only directories named by `active/`.

**Rationale**: Anything under `paths.plugins` is loaded by the ordinary source, where `allow_loading_unsigned_plugins` and development mode apply. A separate root is what makes FR-014 enforceable. Versioned directories leave the old version untouched until the new one runs.

**Alternatives considered**: Reuse `PluginInstaller.Add`. Rejected because it extracts a new plugin directly into the plugins directory before checking its signature, only logs an ID or version mismatch, treats a plugin that failed validation as success (`Load` returns no error), deletes the old version before loading the new one, and fetches dependencies from grafana.com automatically.

## R4. Signature verification

**Decision**: Decorate `plugins.SignatureCalculator`. For any source other than `HubSource`, call the existing calculator unchanged. For `HubSource`, run a strict verifier that:

1. selects the keyring from the *installation's recorded source*: public keys for `public`, this account's keys for `private`;
2. requires a V2 manifest and an allowed type (`grafana`, `commercial`, `community` for public; `private`, `private-glob` for private);
3. requires `rootUrls` for private plugins and matches them against this stack's `root_url`;
4. requires the file set to equal manifest files plus listed assets, with matching SHA-256 values;
5. requires the manifest digest to equal the approved entry's, and the entry not to be revoked with "stop".

Every failure returns `invalid` or `modified`, **never `unsigned`**.

**Rationale**: `Validation.ValidateSignature` consults the unsigned-plugin allowlist and development mode only when the status is `unsigned`. Never returning that status closes both exemptions without changing existing behaviour (FR-002). Nested plugins still inherit the parent's valid signature, whose manifest covers their files.

`modulehash` also reads manifests through the public keyring, but only for CDN plugins. Hub plugins are always served from the stack, so `pluginscdn` must report them as unsupported even if a `cdn` plugin setting exists.

**Alternatives considered**: Add account keys to the existing `KeyRetriever`. This is the combined keyring the spec prohibits, and `downloadKeys` deletes any key grafana.com does not list.

## R5. Public keys

**Decision**: The Hub reads public keys through `*dynamic.KeyRetriever`, even when refresh is disabled. Account keys live only in `plugin_hub_key`. When the Hub toggle is on, the refresh refuses a non-HTTPS key URL; redirects from HTTPS to HTTP are always refused.

**Rationale**: `keyretriever.ProvideService` falls back to the single built-in key when refresh is disabled, which would drop keys already fetched. FR-016 requires the last trusted set to stay in use. `dynamic.GetPublicKey` reads the stored set and seeds the built-in key if it is empty.

## R6. Account keys and signing

**Decision**: OpenPGP, compatible with today's `MANIFEST.txt`. Use the `ProtonMail/go-crypto` version already required by `pkg/plugins`. The Hub generates Ed25519 keys; registered keys must be Ed25519 or RSA of at least 3072 bits. Exactly one key per account is the signing key. Refuse keys whose ID or fingerprint matches a public key or another key in the account.

For an internal plugin, submission stores each file's SHA-256. Approval builds the manifest from *those stored hashes* and signs it; nothing is fetched again. The manifest is stored in the entry and added to the archive in the holding area. The customer's archive is never changed or re-hosted.

The manifest names the exact addresses of all stacks registered at approval, plus any address patterns the account admin configured. Patterns must contain a literal registrable domain, so `*` or `https://*` is refused.

**Rationale**: Signing the recorded hashes guarantees the signature covers what the curator reviewed.

**Consequence**: A stack registered after approval is not covered unless a pattern matches; it reports "address not covered" and needs a new version.

**Alternatives considered**: Re-sign existing entries when a stack joins (changes approved content after review). Omit `rootUrls` (violates FR-017).

## R7. Fetching

**Decision**: A new `fetch` package used for every Hub download: submission, prefetch, assets, install, update and public metadata.

- HTTPS only; exact `host:port` match after IDNA normalization; the same check on every redirect (maximum 5).
- Refuse user info, fragments and known signed-URL parameters such as `X-Amz-Signature` and `sig`.
- Check addresses at *connection* time through `net.Dialer.Control`, so a DNS answer cannot change between check and use.
- Always refuse loopback, unspecified, link-local, multicast, the server's own interface addresses, and known metadata addresses including `fd00:ec2::254`, `100.100.100.200` and `168.63.129.16`, also in IPv4-mapped and NAT64 form.
- Allow other private addresses only for registered hosts, never for the public source.
- Send a store credential only when the request's `host:port` equals that store's.
- Ignore `HTTP_PROXY`/`HTTPS_PROXY`, because a proxy would resolve names itself and bypass the address check.
- Errors and logs contain the host, never the full URL.

| Limit | Default |
|---|---|
| Download size, per archive or asset | 500 MiB |
| Expanded size | 2 GiB |
| Files | 20,000 |
| Total time per fetch / idle time | 10 min / 60 s |

**Rationale**: `repo.Client.Download` must not be reused. It opens the "URL" as a *local file* if such a path exists, has no size limit, follows redirects anywhere, and attaches the grafana.com token by string prefix. The validator in `apps/provisioning` checks before connecting and permits anything on its allowlist, including loopback.

**Extraction**: Extend `storage.FS` with optional limits and strict member checks. Its `os.Root` confinement and symlink checks are already hardened. Strict mode also refuses duplicate names, special files and set-ID bits, and counts bytes actually written rather than trusting ZIP headers.

## R8. Submission is asynchronous

**Decision**: `POST /submissions` returns `202` with a submission ID; a worker fetches and verifies. Only success creates a catalog entry. Submission records expire after 24 hours.

**Rationale**: Fetching up to 500 MiB outlasts common 60-second proxy timeouts. Keeping attempts separate from entries preserves "nothing is added to the catalog" on failure (US1-6).

## R9. Separation of duties

**Decision**: Submit, approve, reject and revoke require an interactive human user. Service accounts, API keys and anonymous users are refused. The submitter's user UID is compared with the reviewer's, with no administrator exception. Approval must include the `reviewDigest` the curator was shown.

**Rationale**: A user who controls a service account could otherwise submit as one identity and approve as the other. `reviewDigest` covers archive, assets, manifest and template, so approval cannot apply to something else.

**Consequence**: CI pipelines cannot submit directly in this version.

## R10. Permissions

**Decision**: Add `plugins.catalog:submit`, `plugins.catalog:curate` and `plugins.catalog:admin`. Evaluate them, and `plugins:install`, with `AuthorizeInOrgMiddleware` and `UseGlobalOrSingleOrg`, as plugin install does today. By default only Grafana server admins receive the new roles.

**Rationale**: Checking in the current organization would let an organization admin affect every organization on the instance (FR-028). The spec gives no action name for account administration; `plugins.catalog:admin` follows the pattern of the other two.

## R11. Entitlement

**Decision**: The Hub is available only if the `pluginHub` toggle is on **and** `licensing.FeatureEnabled("plugins.hub")` is true. Both are checked per request and on each background run. `HubSource` and the strict verifier are always wired, so verified plugins keep loading and recorded revocations still apply after expiry.

**Consequence**: `OSSLicensingService.FeatureEnabled` always returns false, so an OSS build of this repository cannot turn the Hub on. No development bypass is added, because it would also bypass licensing. Tests inject an entitled fake. The Enterprise and Cloud builds must recognise the `plugins.hub` name.

## R12. Installation model and high availability

**Decision**: Install, update, pin and remove change one *desired state* row per stack and plugin, using compare-and-set on a `generation` counter. A reconciler in every replica moves its own disk and process to that state.

Activation order: verify in staging → move to `versions/` → confirm approval with the catalog → unload old → load new → check that the new plugin is actually in the returned list → write the active pointer. On failure, load the old version again and report.

If any replica cannot run a new version, the desired state returns to the previous version and that version is retried with backoff, so replicas do not diverge.

**Rationale**: Replicas have separate disks, which may be empty after a restart. One desired state gives ordering of overlapping requests and restores plugins automatically. A crash before the pointer is written restarts the old version.

**Consequence**: The registry holds one version per plugin ID, so an update has a brief gap in service, as updates do today. A stack that lost its disk needs the hub and artifact host to restore plugins; one with its disk does not.

## R13. Ownership of a plugin ID

**Decision**: Once the Hub manages an ID on a stack, `HubSource` is listed before external sources, and external copies of that ID are skipped. An ownership check in `PluginInstaller` refuses `Add` and `Remove` for managed IDs while the Hub is available. If the Hub is unavailable, the ordinary uninstall works.

**Rationale**: Without this, the existing install API, preinstall, `promtypemigration` or the auto-updater could replace a private plugin with a public one of the same ID (FR-008). Skipping external copies also stops an old manual copy from taking over after a revocation.

Built-in IDs are always refused. A manually installed plugin requires `replaceManual: true`. Submission also checks IDs of *nested* plugins and `aliasIDs`, since the registry resolves aliases during lookup.

## R14. Dependencies

**Decision**: If a plugin depends on others that are not installed, the install stops with `dependency_missing` and lists them. Automatic rollouts retry once the dependencies are present.

**Rationale**: Fetching them silently from grafana.com, as the existing installer does, would install unapproved plugins (FR-029).

## R15. Public plugins

**Decision**: Submitted with `source: public`, ID and version. The server gets metadata and archives from the official source and checks their published SHA-256. A public version may have one archive per platform; submission fetches and records *all* of them, and approval covers the set. Private entries have one archive.

The browser reads the public listing from the Hub API, which reports availability separately from private entries. The last known list of public IDs is stored for collision checks. If no list has ever been fetched, the submission is accepted with a warning to the curator.

**Rationale**: A version cannot be resubmitted, so recording only the current platform would strand other stacks.

## R16. Templates

**Decision**: Allowed fields are name, URL, basic-auth user, `jsonData` and `secureJsonData`. Type is always the plugin's ID and access is always `proxy`. Secrets are split off on receipt. Reusing a stored secret requires an identical digest of every other setting; the value is copied, so deleting one entry's secret does not affect another.

The data source is created with `DataSourceService.AddDataSource` under a deterministic UID. An existing UID or a "created" marker means nothing is written, so local edits and deliberate deletions are both respected. The requester needs `datasources:create` in the chosen organization as well as install permission.

## R17. Updates

**Decision**: Use `Masterminds/semver/v3`. Automatic updates require: approved, same source, same major version, strictly higher precedence, `grafanaDependency` satisfied, an archive for this platform, not pinned, and not a pre-release. Versions differing only in build metadata (`1.0.0+x`) have equal precedence, so they are offered but never applied automatically.

`updatemanager` is not reused because it treats the newest upstream release as eligible.

## R18. Audit

**Decision**: Write an append-only `plugin_hub_audit` row in the same transaction as each change, and forward it to the existing `auditing.Logger`. Refusals are written in their own transaction.

**Rationale**: The OSS `auditing.Logger` does nothing, so it cannot satisfy SC-010 alone.

## R19. Keeping private plugin names on the instance

**Decision**: Exclude privately sourced Hub plugins from every existing path that sends plugin IDs to grafana.com:

- `updatemanager.pluginsEligibleForVersionCheck` (`slugIn` query);
- Advisor's plugin and missing-data-source checks (`GetPluginsInfo`);
- `/api/gnet/plugins/<id>` calls and logo URLs in the plugin admin frontend;
- `stats.ds.<type>` and `stats.ds_access.<type>` in usage statistics. `UsageStatsValidator.ShouldBeReported` returns true for any validly signed plugin, so signing a private plugin would start reporting its name. It must return false for them, which counts them as `other`;
- interaction tracking on the plugin pages.

**Rationale**: These paths would leak identifiers even if the Hub itself sent nothing (FR-045, FR-046).

Hub metrics have no plugin-name label. In air-gapped mode the Hub also disables the public listing, public submissions and the key refresh.

## R20. Fetch concurrency across a fleet

**Decision**: Fixed slots per account in the hub's database, claimed by an atomic conditional write and expiring after the fetch time limit. Members request a slot from the hub. Default 5.

**Rationale**: FR-033 is a per-account limit, so an in-process semaphore would multiply it by the number of replicas and stacks.

## Needs confirmation

| # | Item | Assumed for now |
|---|---|---|
| 1 | The spec treats the PRD's **API routes** as agreed contracts, but does not list them, and the PRD is not in this repository. | `/api/plugin-hub/...`; paths are defined in one Go file and one generated client, so renaming is cheap **before release** |
| 2 | A database migration needs deliberate human approval, including regenerating `testdata/migration_ids.txt`. | One migration file, reviewed on its own |
| 3 | Private plugins already signed through grafana.com are signed by a *Grafana* key, so FR-015 makes the Hub refuse them. | Re-sign with an account key, or list the ID and submit without `MANIFEST.txt` |
| 4 | `plugins.hub` as the licence feature name, and Cloud's implementation of the sync contract. | Owned by the Enterprise and Cloud teams |
| 5 | Fetching through an outbound HTTP proxy. | Not supported in this version |
| 6 | CI submission through service accounts. | Not supported in this version (R9) |
| 7 | Hosts that grafana.com redirects plugin downloads to. | Operator setting `public_download_hosts`; the default must be checked against the live service during implementation |
