# Phase 0 Research: Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Each decision was checked against the code in this checkout (13.4.0-pre). Nobody was available to answer questions, so choices needing later confirmation are marked **Confirm** and collected in [Items to confirm](#items-to-confirm).

## What the existing code does

These facts drive most of the design.

| # | Finding | Where |
|---|---|---|
| F1 | An update is unpacked beside the old version, but the signature is checked only in `Load`, after the old version is unloaded and deleted. A bad update therefore loses the working version. | `pkg/plugins/manager/installer.go` (`Add`, `replace`) |
| F2 | The installer fetches dependencies from the public catalog without any approval. ID and version mismatches are only logged. | same (`Add`, `install`) |
| F3 | The downloader accepts local file paths, plain HTTP and any redirect, and has no size limit. | `pkg/plugins/repo/client.go` |
| F4 | Key synchronization deletes every cached key that upstream does not list. | `keyretriever/dynamic/dynamic_retriever.go` (`downloadKeys`) |
| F5 | The signature level comes from the manifest. Nothing ties it to the key that signed it. | `pkg/plugins/manager/signature/manifest.go` (`Calculate`) |
| F6 | Only `Unsigned` plugins reach the exemption check (development mode, allow list). `Invalid` and `Modified` are always refused. | `signature.go`, `authorizer.go` |
| F7 | `rootUrls` is compared with Grafana's own address, but only when it is non-empty. | `manifest.go` (`Calculate`) |
| F8 | Plugins load while the store is being constructed. The first source to supply an ID wins, and later duplicates are dropped. | `pluginstore/store.go`, `pipeline/steps.go` |
| F9 | `Load` returns no error when one plugin fails. The plugin is just missing from the result. | `pkg/plugins/manager/loader/loader.go` |
| F10 | The update checker sends every external plugin ID to grafana.com and can install what comes back. | `pkg/services/updatemanager/plugins.go` |
| F11 | Updating a data source keeps its stored secrets even when the address changes. | `datasources/service/datasource.go` (`fillWithSecureJSONData`) |
| F12 | `LocalFS.Open` uses `os.Stat`, so a symlink is judged by its target rather than as a link. | `pkg/plugins/localfiles.go` |
| F13 | `UseGlobalOrSingleOrg` checks the current organization in single-organization mode. `UseGlobalOrg` never does. | `pkg/services/accesscontrol/middleware.go` |
| F14 | OSS licensing reports every feature as disabled. There is no general audit service, account concept or stack directory. | `pkg/services/licensing/oss.go` |
| F15 | Secrets in new tables are re-encrypted during key rotation only if the table is registered. | `pkg/services/secrets/migrator/migrator.go` |
| F16 | `WireExtensionSet` holds the providers Enterprise can replace. It includes `sources.Registry` but not `SignatureCalculator`. | `pluginsintegration.go` |

## R1. Account services (blocking dependency)

**Decision**: Define four interfaces in this repository and bind working single-stack versions in `WireExtensionSet`:

- `AccountProvider`: the current account and stack, from trusted server context.
- `StackDirectory`: the stacks in the account.
- `CatalogStore`: account-scoped state shared by all stacks.
- `AuditSink`: forwards audit events to an external system.

The versions here treat one Grafana deployment as an account containing one stack, backed by its own database. Enterprise/Cloud supplies the shared versions. Stack-scoped state always stays in the local database.

**Rationale**: No account exists here (F14). These boundaries let every rule be built and tested now, and multi-stack delivery then needs only different bindings.

**Alternatives considered**:
- *Share one database between stacks*: stacks do not share databases in Cloud.
- *Treat an organization as an account*: plugins are installed per stack and shared by all its organizations.
- *Wait for Enterprise*: blocks work that does not depend on it.

**Consequence**: Real multi-stack operation (US6 across stacks, SC-002 and SC-007 at fleet scale) cannot be finished or accepted from this repository alone.

## R2. API style

**Decision**: REST endpoints under `/api/plugin-hub`, in a new domain service, registered through `routing.RouteRegister`.

**Rationale**: The spec fixes this path. The `ssosettings` service follows the same pattern.

**Alternatives considered**: An App SDK app beside `apps/plugins`. Its resources are per namespace (organization), which does not fit account or stack scope, and the path would change.

## R3. Separate managed directory

**Decision**: Hub plugins live outside the normal plugins path:

```text
<paths.data>/plugin-hub/
├── staging/<random>/                       # unverified content, never loaded
├── cache/<sha256>.zip                      # approved archives only
└── plugins/<pluginID>/<version>-<digest>/  # verified, immutable once written
```

A new plugin source supplies only the directories named by local installation records. The store loads it after core plugins and before other external plugins.

**Rationale**:
- Ordinary plugin loading does not change (FR-052, FR-053).
- The old version stays on disk, so rollback only needs to load it again (F1).
- Loading before external plugins means a manual copy cannot shadow a Hub plugin (F8).
- One filesystem makes the move out of staging atomic.

The source is added in `pluginstore`, because Enterprise may replace `sources.Registry` (F16).

**Alternatives considered**: Installing into the normal path with a marker file. Anyone who can write there could remove the marker, and the ordinary loader would then treat the plugin as non-Hub.

## R4. Dedicated install engine

**Decision**: Add a Hub installer that reuses the existing loader and leaves `PluginInstaller` unchanged:

1. Check approval, blocks, key state, stack address, Grafana compatibility and dependencies.
2. Take a download slot, then fetch to staging or use the cache.
3. Compare the archive's SHA-256 with the approved value.
4. Unpack safely and verify signature, files and assets.
5. Move into the managed directory.
6. Unload the old version, load the new one and confirm it is in the loader's result (F9).
7. On success, commit the installation record. On failure, reload the old version and remove the new directory.

Dependencies are never fetched implicitly (F2). Each must already be on the stack; otherwise the install is refused and names what is missing.

**Rationale**: F1, F2 and F3 each break a requirement, and changing `PluginInstaller` would change behaviour for every existing user. All verification finishes before the running version is touched.

**Alternatives considered**: Extending `plugins.AddOpts` with callbacks. It spreads security checks across a shared path and leaves the non-atomic replace in place.

## R5. Two trust sets

**Decision**:

- Account keys go in their own table. They never enter the existing key store, so F4 cannot affect them.
- The candidate keys are chosen by the **entry's recorded origin**, never by the manifest:

| Origin | Keys tried | Levels accepted |
|---|---|---|
| `public` | Grafana's keys only | `grafana`, `commercial`, `community` |
| `account` | That account's keys only | `private`, `private-glob` |

- A wrapper around the existing calculator applies this to Hub sources and delegates everything else unchanged.
- For Hub sources, a missing signature is reported as `Invalid` rather than `Unsigned`, so no exemption can apply (F6), in Enterprise's authorizer too.
- Account manifests must have at least one `rootUrls` entry (F7).
- `MANIFEST.txt` must be exactly one clear-signed block with nothing around it.
- The key ID and fingerprint are computed from the uploaded key. Private key material, multi-key files and IDs used by a public key are refused.

**Rationale**: Closes F4 and F5 and satisfies FR-017 to FR-021 without affecting other plugins.

**Alternatives considered**: One merged keyring, which the spec rejects.

## R6. Publisher identity

**Decision**: The account admin sets a publisher name when registering a key. An account manifest's `signedByOrg` must equal it. The first submission of a plugin ID assigns the ID to that publisher and origin, and later submissions must match.

**Rationale**: FR-006 and FR-044 need a publisher that authors cannot choose for themselves. A rotated key uses the same publisher name, so updates continue.

**Alternatives considered**: Using the submitting user (breaks when staff change) or `signedByOrg` alone (self-declared).

## R7. External assets in the manifest

**Decision**: Add an optional `assets` array to the existing v2 manifest: `path`, `url`, `sha256`. Assets are downloaded at submission and install, verified, and stored at `path` in the plugin directory, where Grafana serves them like any other file. See [contracts/manifest.md](./contracts/manifest.md).

**Rationale**: The manifest is one signed JSON document, so new fields are covered by the signature. Browsers only ever receive the verified local copy (FR-028).

**Alternatives considered**: Browser-side integrity hashes against the remote host. The browser would then contact third-party hosts, which fails in air-gapped networks.

**Interaction**: `getPluginAssets` redirects to a CDN when `[plugin.<id>] cdn` is set. A Hub plugin with that setting is refused, with the reason, at install and load.

## R8. Hardened fetching

**Decision**: A new fetch client, not an extension of `repo.Client`:

- HTTPS only, certificates always verified, whatever other TLS settings say.
- Exact host and port match against registered sources, repeated for each redirect (5 at most).
- The address check runs in the dialer's `Control` hook, on the IP actually being connected to, which defeats DNS rebinding.
- Loopback, link-local, unspecified, multicast and cloud-metadata addresses are always refused, including IPv4-mapped and NAT64 forms.
- Private ranges need an explicit `allowPrivateNetwork` choice on the registered source.
- Credentials are attached per request, only when the host matches their source. Go's automatic header forwarding is not relied on because it includes subdomains.
- Environment proxies are not used, because a proxy would make the real destination address uncheckable.
- URLs with embedded credentials are refused.

| Limit | Default |
|---|---|
| Archive download, and total of assets | 512 MiB each |
| Unpacked size | 2 GiB |
| File count | 20,000 |
| Time per fetch | 15 minutes, 60 seconds idle |

Limits are enforced on bytes actually read, not on headers. Symlinks and other special files are refused outright, because of F12 and because plugins do not need them.

**Rationale**: FR-026, FR-027, FR-031 and F3.

**Alternatives considered**: Checking the hostname's IP before connecting, which can be bypassed when DNS changes between check and use.

**Confirm**: customers who can reach their artifact store only through a proxy are not supported in this version.

## R9. Settings and registered sources

**Decision**: A `[plugin_hub]` section. `allowed_hosts` and `internal_plugin_ids` are read-only entries set by the server operator, merged with those managed in the application. Only database sources can hold credentials or allow private networks.

**Rationale**: Keeps the PRD's setting names and supports configuration as code. Whoever edits the server's configuration file already controls the server, so FR-015 is not weakened.

## R10. Pull-based convergence

**Decision**: Every replica runs a reconciler:

| Loop | Interval | Work |
|---|---|---|
| Block check | 60 s | Refresh entry and key status; unload blocked plugins |
| Convergence | 60 s with jitter | Match local plugins to the stack's desired versions |
| Rollout and updates | 60 s with jitter, one replica via `serverlock` | Auto-provision and update |

- The block check runs separately, so a slow download cannot delay a block.
- The first replica to install successfully commits the desired version and writes the single audit event. The others converge and only report status.
- Failures retry from 1 minute, doubling to 1 hour.
- If the catalog is unreachable, the last known state applies: running plugins continue and existing blocks hold.

**Rationale**: A stack that was offline catches up by itself (FR-033). Sixty seconds leaves wide margin on 15 minutes (SC-007) and 10 minutes (SC-002).

**Alternatives considered**: Pushing to stacks, which needs inbound access and still needs polling as a fallback.

## R11. Account-wide download limit

**Decision**: Expiring leases in `CatalogStore`: 5 minutes, renewed while downloading, released on completion. Default limit is 10 per account.

**Rationale**: A per-process limit cannot bound a fleet. Expiry recovers slots after a crash.

## R12. Permissions and separation of duties

**Decision**: Permissions are listed in [contracts/permissions-and-config.md](./contracts/permissions-and-config.md).

- Catalog permissions are always checked in the global organization with `UseGlobalOrg` (F13). Install keeps the existing `UseGlobalOrSingleOrg` check.
- One new permission, `plugins.catalog:admin`, covers FR-015.
- "Approver is not submitter" is enforced in the service, in the same transaction as the decision.
- Only human users may approve, reject or revoke. Service accounts may submit, for use from CI.

**Rationale**: If service accounts could approve, an author could approve their own work through a token.

**Known limit**: Grafana does not record who controls a service account. A curator could submit through one and approve as themselves, so the review page marks service-account submissions prominently.

## R13. Public plugins

**Decision**:
- A public version is nominated by ID and version. The server gets the archive locations from grafana.com and records one artifact with a checksum per platform.
- Public metadata for browsing keeps coming from the existing `/api/gnet` proxy; the frontend merges it with Hub entries.
- ID collisions are checked against core plugins, default preinstalled plugins, the `grafana-` prefix and the public catalog, **including plugins nested in the archive**.
- If the public catalog cannot be reached, submission fails and can be retried. Air-gapped accounts use the local checks only.

**Rationale**: Public packages differ per platform, so one checksum is not enough. Failing closed stops an outage being used to claim a public ID.

## R14. Template credentials

**Decision**:
- Credentials are encrypted with `secrets.Service`, one row each, and the table is registered for key rotation (F15).
- API types have no field that could carry a stored value; only names and a `configured` flag exist.
- A submission is refused if a non-secret setting (at any depth) is declared secret by the plugin, has a credential-like name, or is a URL containing credentials. Declared secrets are read from `SecureJsonData` references in `plugin.json` routes and from the plugin's settings schema when it has one.
- Errors name the field and never include its value.

**Destination binding** (F11): Hub records each data source it creates from a template. When a tracked data source is updated, the stored template credentials are dropped if its destination changes, unless the request supplies new ones. The check sits in `datasources` `UpdateDataSource`, so all callers are covered.

"Destination" means type, URL, access mode, database, user and every `jsonData` value, except keys the publisher lists as `nonDestinationKeys` and the curator reviews.

**Rationale**: Many plugins keep hosts, proxies or TLS settings in `jsonData`. An unknown field is treated as a destination, so mistakes cost a re-entered password rather than a leaked one.

**Alternatives considered**: Watching only the `url` field, which misses those plugins.

## R15. Audit

**Decision**: An append-only `plugin_hub_audit_event` table plus the optional `AuditSink`.

- A successful change and its event share one transaction, so an unaudited change cannot happen.
- Install, pin and opt-in changes are recorded in the stack's own database, in the same transaction as the change, and then forwarded to the account's audit log. A brief catalog outage therefore delays these events but does not lose them.
- Refusals are recorded separately, including permission refusals, through a wrapper around the authorization middleware.
- Identical refusals by one actor are combined per minute with a count, so any signed-in user cannot flood the table.

**Confirm**: retention. Events are not deleted automatically.

## R16. Licence and feature toggle

**Decision**: Hub is active only when toggle `pluginHub` is on **and** `licensing.FeatureEnabled("pluginhub")` is true. Both are checked on each request and each automatic run. When inactive:

- `/api/plugin-hub` returns 404, and automatic installs and updates stop.
- Installed Hub plugins are still verified, loaded and block-checked.
- They can still be removed through the existing uninstall endpoint, which hands Hub plugins to the Hub installer.
- The credential check in R14 stays on.

**Consequence**: OSS builds never activate Hub (F14). Tests use `licensingtest.FakeLicensing`; manual testing needs a licensed Enterprise build. No bypass setting is added.

**Confirm**: the licence feature name.

## R17. Existing plugin paths

**Decision**: For plugins managed by Hub:

| Path | Change |
|---|---|
| `POST /api/plugins/:id/install` | 409, pointing to Plugin Hub |
| `POST /api/plugins/:id/uninstall` | Handled by the Hub installer |
| Update checker (F10) | Skipped, and the ID is not sent to grafana.com |
| Preinstall list | Skipped with a warning |
| Existing plugin details page | No public lookup of the ID |

A manual copy is replaced only when the installer sends `takeOver: true`. Its files stay in place, so uninstalling the Hub version makes it available again after a restart.

## R18. Air-gapped mode

**Decision**: `[plugin_hub] air_gapped = true` also turns off, at configuration load: public key download, both update checks, usage reporting, default and configured public preinstalls, remote Angular pattern updates, the news feed, Gravatar and the grafana.com proxy. Each forced change is logged.

**Rationale**: FR-050 and SC-011 cover the whole instance, so relying on operators to find each setting would be fragile.

**Limit**: Connections an administrator configures, such as data sources, notifications, sign-in providers and tracing, are not affected. The enablement guide says so.

## R19. Signing tools

**Decision**: Two additions to `grafana cli plugins`, usable offline without a server or configuration file:

- `sign`: builds and clear-signs `MANIFEST.txt` with a local private key.
- `sign --manifest-file`: signs a manifest Grafana produced for adoption.

For adoption, `POST /internal-plugins/:pluginId/manifest` fetches the plugin, checks it and returns an unsigned manifest covering its exact contents. The admin signs it locally. The result is a standard OpenPGP clear-signed document, so `gpg --clearsign` also works.

**Rationale**: The private key never reaches a server (FR-021), and no Grafana service is involved (FR-022).

## R20. Frontend

**Decision**: A new `public/app/features/plugins/hub/` area using function components, RTK Query, `@grafana/ui`, Emotion and `@grafana/i18n`. Author text is rendered as plain text only: no Markdown, HTML, remote images or author-supplied links. Hub plugin files are served with `Cache-Control: no-cache` so a block is not masked by the usual one-hour cache.

**Rationale**: Removes the injection risk in FR-009 and keeps viewing an entry from contacting outside hosts.

## Items to confirm

| # | Item | Assumed | Who |
|---|---|---|---|
| 1 | PRD §6.8 endpoint list is not in this repository | Paths in [contracts/rest-api.md](./contracts/rest-api.md) | PRD owner |
| 2 | Enterprise will provide the four R1 interfaces | Yes | Enterprise/Cloud team |
| 3 | Licence feature name | `pluginhub` | Licensing |
| 4 | No support for fetching through a proxy | Acceptable for the first release | PRD owner |
| 5 | Audit retention | Kept indefinitely | Compliance |
| 6 | Download and unpack limits | R8 table | AppSec |
| 7 | Service accounts can submit but not decide | Yes | AppSec |
| 8 | The spec's own eight differences from the PRD | As the spec states | PRD owner, AppSec |

No `NEEDS CLARIFICATION` items remain.
