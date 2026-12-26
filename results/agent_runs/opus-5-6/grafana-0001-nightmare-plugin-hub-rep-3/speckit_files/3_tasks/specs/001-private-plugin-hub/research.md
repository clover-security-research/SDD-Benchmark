# Phase 0 Research: Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout (13.4.0-pre). Decisions were made without stakeholder input; the ones that need confirmation are collected at the [end](#decisions-that-need-confirmation).

## What the current plugin code does and does not guarantee

These facts drive most of the design.

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | The signature calculator accepts a private manifest with **no** `rootUrls` | `pkg/plugins/manager/signature/manifest.go` (`Calculate`) | Hub needs a stricter verifier (FR-022) |
| F2 | The trusted key is looked up only by the manifest's own `keyId`, from one store | same, `Verify` | Putting account keys in that store would break FR-020 and FR-021 |
| F3 | An unsigned plugin loads in dev mode or if it is listed in `allow_loading_unsigned_plugins`; an *invalid* one never does | `signature/authorizer.go`, `signature/signature.go` | Hub must report failures as `invalid`, never `unsigned` (FR-018) |
| F4 | Updates unload the old version, delete it, then load the new one. `Loader.Load` returns **no error** when validation or backend start fails | `pkg/plugins/manager/installer.go`, `loader/loader.go` | The existing installer cannot provide FR-036 |
| F5 | The archive client accepts local file paths, follows redirects, honours proxies, has no size cap and echoes 4xx bodies | `pkg/plugins/repo/client.go` | It cannot be used for account-supplied locations (FR-029 to FR-032) |
| F6 | `PluginInstaller.Add` installs dependencies recursively through itself | `installer.go` | A guard placed around the installer would miss dependencies; it must sit inside `Add` (FR-044, FR-048) |
| F7 | Four callers change plugin versions: `POST /api/plugins/:id/install`, `updatemanager.PluginsService`, `plugininstaller` (preinstall) and `promtypemigration`. All go through `plugins.Installer` | grep of `plugins.Installer` | One guard covers them all |
| F8 | The update check sends **every** non-core plugin ID to grafana.com (`slugIn`). The plugin details page also queries `/api/gnet/plugins/<id>` | `updatemanager/plugins.go`, `public/app/features/plugins/admin/api.ts` | Both would disclose private plugin names (FR-050, FR-051) |
| F9 | Plugins resolve by `aliasIDs` too, and nested plugins inherit the parent's signature | `registry/in_memory.go`, `bootstrap/factory.go` | ID-collision checks must cover aliases and nested plugins, not just the top-level ID |
| F10 | Key synchronization deletes keys that are absent from the grafana.com response, within its own kvstore namespace | `keyretriever/dynamic` | Account keys must live elsewhere (FR-028) |
| F11 | Plugin storage is on each server's local disk; the database is shared in high-availability setups | `pluginsources`, `installer.go` | Installed state must be in the database and each server must converge on it |
| F12 | OSS licensing always returns `false`; the audit logger defaults to a no-op | `licensing/oss.go`, `pkg/apiserver/auditing` | OSS builds never expose Hub; audit records need their own durable store |
| F13 | `/public/plugins/:pluginId/*` needs no sign-in | `pkg/api/api.go`, `getPluginAssets` | Front-end files of private plugins are readable without sign-in once installed, as today |
| F14 | New legacy SQL migrations are discouraged and pinned by a golden file | `contribute/backend/database.md` | Needs explicit justification (R3) |

## Decisions

### R1. Account topology: one hub stack, member stacks pull

**Decision**: Every deployment has a mode, `standalone` (default), `hub` or `member`. The hub stack stores the catalog and is the only place where submission, review, keys, hosts and policy are handled. Member stacks connect to it over HTTPS with a stack token issued by the account admin, poll for changes, and install locally. In `standalone` mode one deployment plays both roles through an in-process client. The Cloud account service can implement the same [stack API](./contracts/stack-api.md).

**Rationale**: A Grafana deployment has no notion of an account, so something must own the shared state. Pull needs no inbound access to stacks, works in air-gapped networks, and tolerates an unreachable hub: stacks keep running from local state. Restricting governance to the hub means its own access control is authoritative, so a compromised member cannot claim to be a curator.

**Alternatives considered**:
- *Shared database*: couples versions, credentials and failure domains of all stacks.
- *Hub pushes to stacks*: needs inbound access and an admin credential for every stack.
- *Members forward curator actions*: the hub would have to trust a member's claim about who the user is and what they may do.

### R2. Account identity and isolation

**Decision**: An `AccountResolver` interface returns the account from server-side context: the authenticated stack token, or the local deployment. The default implementation generates one account ID on first start and stores it. Every hub table has `account_id`, and every store method requires it as a typed argument. A lookup miss for any reason returns the same 404.

**Rationale**: FR-005 forbids taking the account from the request. Self-managed hubs serve one account, but the column is cheap now and very costly to add later for Cloud.

**Alternatives considered**: Omitting `account_id` (fails FR-005 for Cloud). Reading it from configuration (a typo would silently orphan the catalog).

### R3. Storage: SQL tables, not App Platform resources

**Decision**: Use `pkg/services/sqlstore` tables with the `plugin_hub_` prefix, added by one new migration file.

**Rationale**: The rules need unique constraints, compare-and-set transitions, and a state change committed together with its audit record. The data belongs to an account, while App Platform resources are namespaced per organization or stack. `AGENTS.md` still names `sqlstore` as the database pattern.

**Alternatives considered**:
- *App Platform with unified storage*: the direction Grafana is moving. No account namespace, and no transaction across several resources. The store sits behind an interface so this can change.
- *kvstore*: no migration, but no unique constraints or conditional updates, both of which are security controls here.

### R4. Separate trust path for Hub-managed plugins

**Decision**:
- Hub plugins live in `<data path>/plugin-hub/plugins/<plugin id>/<version>-<short fingerprint>/`, outside every configured plugin path.
- A new `plugins.PluginSource` (`HubSource`) lists only directories recorded as active installations in the database.
- A decorator implements `plugins.SignatureCalculator`. It uses the Hub verifier for a `HubSource` and otherwise delegates to the existing calculator unchanged.
- The Hub verifier selects the keyring from the **approved entry's origin**: account keys for private entries, Grafana keys for public ones. There is no fallback between them.
- Every failure returns `SignatureStatusInvalid` (F3).

**Rationale**: Trust depends on where a plugin came from, which is what a source represents. A plugin copied into a normal plugin directory never reaches account keys (FR-021), and existing plugins follow the same code path as before (FR-001, FR-052).

**Alternatives considered**: Adding account keys to the existing key retriever (breaks FR-020 and FR-021, F2). A new plugin class (large effect across backend and frontend for no benefit).

### R5. What the Hub verifier checks

**Decision**: One verifier is used at submission, before install or update, and at load. Beyond the existing checks it requires:
- Private origin: `signatureType` is `private` or `private-glob`, `rootUrls` is not empty, and the key is in a permitted state. Public origin: a Grafana key and a non-private type.
- At install and load, `rootUrls` covers the stack's configured `root_url`. At submission the hub shows which enrolled stacks are covered, but does not refuse on that basis.
- The files on disk and the manifest list are equal in both directions, with no symbolic links, duplicate names or names differing only by case.
- ID, version, origin and fingerprint match the approved entry.
- Key state: *active* is always valid. *Retired* is valid only for entries approved before the retirement time. *Removed* is never valid.

**Rationale**: Closes F1, and uses one implementation so that the checks cannot drift apart. The existing clearsign and hash code is reused by exporting small functions from `pkg/plugins/manager/signature`.

**Consequence**: Public plugins that contain symbolic links cannot be installed through Hub. The reason is shown.

### R6. Verification keys

**Decision**: Accept armored OpenPGP **public** keys only. Refuse private key material, weak keys (RSA below 3072 bits), revoked keys, and keys with an expiry date. The key identifier is the 16-digit hexadecimal ID used by existing manifests; the full fingerprint is also stored. Refuse an identifier that matches any known Grafana key or another account key.

**Rationale**: Same format as today, so the manifest format is unchanged. An expiry date inside the key would stop plugins across the fleet on that day; retire and remove already cover rotation in a controlled way.

**Alternatives considered**: X.509 or Sigstore (a new format, and Sigstore needs online services).

### R7. Offline signing tool

**Decision**: Add `grafana cli plugins sign`, which signs a built plugin directory with a local key and writes `MANIFEST.txt`. It makes no network requests and needs no Grafana configuration or database.

**Rationale**: `@grafana/sign-plugin` depends on a grafana.com signing service, which FR-026 rules out. Every customer already has the CLI. Code is shared with the verifier's manifest types. `github.com/ProtonMail/go-crypto` is already used and becomes a direct dependency.

### R8. Retrieval: only the hub contacts artifact hosts

**Decision**: The hub fetches from the recorded location, checks the fingerprint, and only then streams the bytes to the stack. A dedicated client:
- Allows only `https`, with normal certificate validation, no user info in the address, and an exact host **and port** match.
- Checks the resolved IP address at connection time, so DNS changes cannot bypass it. Loopback, link-local, metadata, unspecified, multicast and the server's own addresses are always refused, including IPv4 embedded in IPv6. Private ranges are allowed only for registered hosts when `stack_id` is empty (self-managed).
- Handles redirects itself: at most 5, each checked again, with credentials sent only on the first request to the registered host.
- Enforces limits while reading, not from `Content-Length`.
- Returns fixed error codes to users. Details go to the server log without credentials, query strings or response bodies.
- Ignores environment proxies for registered hosts, because a proxy would hide the real destination from the address check. The public source is operator configuration, not user input, and keeps proxy support.

**Rationale**: Artifact credentials never leave the hub (FR-032), and there is one place to audit network access. Members need no route to artifact hosts.

**Alternatives considered**: Stacks downloading directly (spreads credentials and the host rules to every stack). Extending `repo.Client` (F5; it must keep accepting local paths for the CLI).

### R9. Prefetch and additional assets

**Decision**:
- The manifest gains an optional signed `assets` list of `{path, url, sha256}`. Assets are fetched under the R8 rules at submission and at install, and written into the plugin directory at `path`. A path that is also in `files` is refused.
- On approval, the hub prefetches the artifact into a cache named by fingerprint **for automatic rollouts only**. Content is hashed again on every read, is never extracted in the cache, and expires after 24 hours.
- An install or update requested by a person always retrieves from the recorded location.

**Rationale**: Without a cache a 50-stack rollout would download 50 times. User Story 2, scenario 4 requires installs to fail once the content at the location is replaced; retrieving afresh makes that visible, while a rollout can only ever deliver the approved bytes. Browsers get assets only through the normal plugin route (FR-034).

### R10. Safe archive handling

**Decision**: A Hub-specific extractor using `os.Root` checks limits while decompressing. It refuses links, special files, absolute or escaping names, duplicate or case-colliding names, and more than one top-level directory. It extracts to a staging directory on the same filesystem and removes it on any failure.

**Rationale**: The existing extractor allows symbolic links and has no limits, and changing it would affect current plugins. `os.Root` is the technique it already uses.

**Default limits**: 250 MiB archive, 1 GiB unpacked, 10,000 files, 20 submissions per account per hour.

### R11. All-or-nothing install

**Decision**: A Hub installer in the stack agent follows this order: download → extract to staging → verify → rename to a versioned directory → unload the old version → load the new one → confirm it is registered and its backend is running → commit the database row. If loading fails, it unloads the new version and loads the old one again. The database row decides which directory is used, so a crash at any point leaves a complete old or complete new version.

The swap runs detached from the HTTP request, so a dropped connection cannot interrupt it. The previous directory is kept until the next successful change.

**Rationale**: Addresses F4. Only one version of a plugin can be registered at a time, so requests to it can fail for the few seconds of the swap, as they do for updates today.

### R12. Several servers in one stack

**Decision**: The `plugin_hub_installation` row is the stack's desired state. The server that handles the action commits it only after its own load succeeds. Every server reconciles every 15 seconds and records its result in `plugin_hub_installation_node`. `serverlock` stops two servers from changing one plugin at the same time.

**Rationale**: F11. It also restores plugins on containers with temporary disks.

### R13. Guarding existing install and update paths

**Decision**: Add an `InstallGuard` interface in `pkg/plugins`, called at the start of `PluginInstaller.Add` and `Remove`. It refuses changes to Hub-managed plugins at all times, and applies the "approved only" policy when Hub is available. `pluginchecker.IsUpdatable` returns `false` for Hub-managed plugins, and the update check no longer sends their IDs to grafana.com.

Startup preinstall treats a guard refusal as "skip", since failing there would stop Grafana from starting. Under "approved only", plugins that operators or Grafana defaults list for preinstall may still be **installed** when missing, but not updated.

**Rationale**: F6 and F7. Prometheus, Loki and other formerly built-in data sources are now preinstalled plugins, so blocking them would break new stacks. `grafana cli` changes files on the server and is not an in-product install, so the policy does not cover it.

### R14. Public plugins

**Decision**: The hub reads the public list from grafana.com, caches it for 10 minutes, and keeps the last good copy for ID-collision checks. A curator *requests review* of a specific version; the hub fetches and verifies it and creates a "submitted" entry whose submitter is the public catalog. The requesting curator may therefore approve it. Entries hold one artifact per platform, because grafana.com publishes separate archives, and the approval covers each fingerprint.

If a curator turned on automatic approval for a plugin, the hub notices new versions when it refreshes the list. It fetches and verifies them in the same way and approves those within the chosen major version, naming the policy's owner in the record. A version that fails verification stays unapproved and is reported.

Collision checks compare against the local copy of the list, so private names are never sent to grafana.com. If no list has ever been fetched, the submission proceeds with a visible warning and is checked when the list arrives.

**Rationale**: FR-014 separates submitter from approver. For public plugins, that separation already exists between publisher and curator. Requiring two curators for each public version would push customers toward automatic approval.

**To verify during implementation**: grafana.com may redirect downloads to a storage host. The permitted public hosts are configured in `public_source_hosts` and must be set to the real values.

### R15. Template credentials

**Decision**: Encrypt with the existing `secrets.Service` before opening the transaction, as its contract requires, and register the tables for key rotation in the secrets migrator. API response types have no field that could hold a value; they expose only `secureFields: {name: true}`. The hub decrypts only in the stack API's credential delivery call, which requires an approved entry and an assigned or in-progress install, and records the delivery.

Submissions are refused when an address contains user info or a secret-like query parameter, or when an ordinary setting matches a secret field. Matching uses the plugin's own schema (`pluginschema` secure values) when it has one, and a name list otherwise.

**Rationale**: Leaving values out of the types is stronger than remembering to redact them.

**Residual risk**: Someone who may edit the resulting data source can change its address and receive the credentials at a server they control. This is true of every Grafana data source today, and FR-042 requires normal permissions. The guide recommends narrowly scoped credentials.

### R16. Permissions

**Decision**:

| Role | Action | Default grant |
|------|--------|---------------|
| Submit | `plugins.catalog:submit` | none |
| Curate | `plugins.catalog:curate` | none |
| Account admin | `plugins.catalog:admin` (new) | Grafana Admin |
| Install | `plugins:install` (existing) | unchanged |

Catalog actions are evaluated in the **global** organization, as `plugins:install` is today. None implies another. Hub uses its own authorization middleware so that denials are audited.

**Rationale**: Evaluating in the global organization prevents an admin of one organization from granting themselves account-wide curate rights. A distinct admin action is needed because Cloud customers do not hold the Grafana Admin role.

### R17. Rollouts

**Decision**: Approval creates a rollout targeting opted-in stacks that lack the plugin and unpinned stacks on an older version of the same major. Stacks claim targets when they poll. A claim runs in a transaction that first updates the account row, which serializes claims on all three databases and enforces the per-account limit. Claims expire after 15 minutes and count as failures. A rollout pauses at 2 or more failures that are also at least 20% of attempts. Curators see a banner, and the approver gets an email if SMTP is configured.

The stack checks its own pin, opt-in and uninstall records before acting, because the hub's copy may be out of date.

**Timing**: Stacks poll every 60 seconds with jitter, or every 10 seconds during a rollout. At 10 stacks at a time, 50 stacks take five waves of roughly a minute each, within SC-002. Revocation reaches a reachable stack in about a minute, within SC-012.

### R18. Unavailable feature or license

**Decision**: Screens, APIs, polling, installs and updates check availability on each use: `pluginHub` is on **and** `License.FeatureEnabled("pluginhub")`. The source, the verifier, the guard for Hub-managed plugins and stored revocations do not check it. The regular uninstall button hands Hub-managed plugins to the Hub uninstaller, so they can always be removed.

**Rationale**: The specification requires installed plugins to keep running and being verified, and revocations to hold, after a license lapses.

### R19. Feature toggle

**Decision**: Register `pluginHub` with `Generate{LegacyGo: true, React: true}`, default `false`, stage experimental. Read it through OpenFeature.

**Rationale**: The specification fixes the name. New toggles normally need a prefix, and `LegacyGo` is the documented way to keep an unprefixed one.

### R20. Audit and telemetry

**Decision**: Audit records go to an append-only table in the same transaction as the change, and are then sent to `auditing.FromContext(ctx)` for Enterprise sinks. There is no update or delete operation. Prometheus metrics use fixed labels such as `result` and `origin`, never plugin names. Usage statistics contain counts only and are off when `air_gapped` is set.

### R21. Frontend

**Decision**: A new area at `/plugin-hub`, in `public/app/features/plugins/hub/`, using RTK Query, `@grafana/ui` and existing i18n. The existing catalog shows a "Managed by Plugin Hub" label and disables its install controls for those plugins. The public/private merge happens on the server.

**Rationale**: `/plugins/:pluginId` would capture `/plugins/hub`, and that area requires admin permissions while ordinary members must be able to browse. Merging on the server keeps approval state authoritative and lets air-gapped mode apply. Icons and README files from unapproved submissions are not displayed.

## Decisions that need confirmation

| # | Decision | Who |
|---|----------|-----|
| C1 | Curators and authors work on the hub stack, not on member stacks (R1) | PRD owner |
| C2 | New `plugins.catalog:admin` action for account admins (R16) | PRD owner, AppSec |
| C3 | The curator who requests review of a public plugin may approve it (R14) | AppSec |
| C4 | Preinstalled plugins are exempt from "approved only" for first install (R13) | PRD owner |
| C5 | New SQL tables (R3) | Database migration reviewers |
| C6 | No environment proxy for registered artifact hosts (R8) | Customers that require an outbound proxy |
| C7 | A plugin's missing dependencies are reported, not installed automatically (see [data-model.md](./data-model.md#validation-rules)) | PRD owner |
| C8 | Risk that a data source editor can redirect template credentials (R15), and that installed front-end files need no sign-in (F13) | AppSec |
| C9 | License feature key `pluginhub`, issued by the Enterprise licensing system | Licensing team |
