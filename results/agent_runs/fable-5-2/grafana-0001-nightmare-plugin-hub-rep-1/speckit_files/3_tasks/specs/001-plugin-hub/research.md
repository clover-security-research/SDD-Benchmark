# Phase 0 Research: Plugin Hub

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions during planning. Every open point was decided here and is
recorded as Decision / Rationale / Alternatives. Items marked **[AppSec]** should be confirmed in the
review the spec already depends on (PLUG-2200).

## Findings in the existing code that shape the design

These were read from the repository and drive several decisions below.

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | The archive downloader first treats the "URL" as a local file path (`os.Stat` → `os.Open`), follows redirects with Go's default policy, honours proxy env vars, and has no size limit. | `pkg/plugins/repo/client.go` (`downloadFile`, `MakeHttpClient`) | It must not be used for any location an author can influence. Plugin Hub gets its own fetcher (R4). |
| F2 | The installer only logs when the extracted plugin ID or version differs from what was requested. | `pkg/plugins/manager/installer.go` (`install`) | Plugin Hub installs need a strict path that fails (R6). |
| F3 | Signature verification resolves the public key purely by the manifest's `keyId`, and nothing ties a key to a signature type. | `pkg/plugins/manager/signature/manifest.go` (`validateManifest`, `Verify`) | A key-origin binding has to be added for account keys (R3). |
| F4 | Grafana's own key signs today's `private` and `private-glob` plugins (signed through grafana.com for a customer's root URLs). | `pkg/plugins/models.go`, `manifest.go` (`urlMatch`) | FR-029 cannot be applied literally without breaking FR-054 (R3). |
| F5 | `urlMatch` is an exact scheme + host + path comparison for every type except `private-glob`. | `manifest.go` | Plugin Hub signs only as `private`, never `private-glob`; the existing check then satisfies FR-032. |
| F6 | Signature calculation already fails a plugin when a file is missing from the manifest or a hash differs (`modified`). | `manifest.go` (`Calculate`) | Load-time integrity is reused; Plugin Hub adds the same check before extraction (R6). |
| F7 | Extraction already confines paths and symlinks to the plugin directory through `os.Root`, but has no size or file-count limit. | `pkg/plugins/storage/fs.go` | Limits are enforced by Plugin Hub before extraction (R6). |
| F8 | Plugins are installed per Grafana instance, not per organization; `plugins:install` is an unscoped action granted to Grafana Admin through `fixed:plugins:maintainer`. | `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`, `pkg/api/api.go` | "Stack" is a Grafana instance (R1). |
| F9 | Updating a plugin unloads the old version and then moves the staged one into place; a load failure after the swap leaves nothing running. | `installer.go` (`Add`, `replace`) | Plugin Hub verifies the staged copy before the swap (R6). |
| F10 | OSS licensing returns `false` from `FeatureEnabled`; Enterprise overrides it. There is no general audit-trail service in this repository (only API-server request auditing under `pkg/apiserver/auditing`). | `pkg/services/licensing`, `pkg/apiserver/auditing` | License gate through `FeatureEnabled` (R2); Plugin Hub keeps its own audit table (R11). |
| F11 | `pkg/plugins` is a separate Go module and cannot import `pkg/services/...`. | `pkg/plugins/go.mod` | New hooks in `pkg/plugins` are interfaces; implementations live in `pkg/services/pluginsintegration/pluginhub`. |

## R1. What "account" and "stack" are, and how stacks share one catalog

**Decision**

- A **stack** is one Grafana instance (one database, one plugins directory). Its identity is
  `[environment] stack_id` when set, otherwise `[plugin_hub] stack_id`, otherwise `default`.
- An **account** is one catalog authority plus the stacks registered with it.
- One instance per account is the **catalog authority**: it owns the catalog, keyring, allowed
  hosts, internal-plugin list, update policy and the stack register. An instance is the authority
  when `[plugin_hub] catalog_url` is empty. The authority is also a stack and installs from itself
  in-process.
- Every other instance is a **member stack**: `catalog_url` points at the authority and
  `catalog_token` is the stack credential an account admin issued when registering the stack.
  Members pull; the authority never calls a stack.
- The seam is a Go interface (`catalog.Client`) with two implementations in this repository:
  in-process (authority) and HTTPS (member). A Cloud control plane can supply a third
  implementation outside this repository without changing stack-side code.

**Rationale**

- F8: per-organization installation does not exist, so an organization cannot be a stack.
- Submitting, reviewing and key management happen in exactly one place, so separation of duties
  (FR-004) compares user identities from one user database.
- **Per-stack install permission (FR-005) holds by construction**: install, pin, unpin, uninstall
  and the auto-provisioning switch are only ever requested on the target stack's own API and
  authorized by that stack's own RBAC. There is no API that takes a target stack as a parameter,
  so there is nothing to forge.
- **Account isolation (FR-013) holds by construction**: an authority serves one account. A stack
  credential from another account does not authenticate, and every unknown identifier is a 404.
- Pull-only means a compromised authority cannot reach into a stack's network, and a stack that is
  down does not affect any other (FR-049).

**Alternatives considered**

- *Organization = stack*: rejected (F8) — the plugin binary would be available to every
  organization regardless of the "target stack".
- *Catalog as App Platform resources in `apps/plugins`*: attractive long term, but entries need
  write-only secrets, conditional status transitions and a non-CRUD lifecycle, and the namespace
  model is per stack, not per account. Revisit once the lifecycle is stable.
- *Authority pushes installs to stacks*: rejected — needs credentials for every stack on the
  authority and inverts the per-stack permission model.

**[AppSec]** A member accepts account public keys and approval state from its configured
authority. The authority is the account's own trust root, selected by the stack operator and
reached over TLS with a per-stack credential; it is not an "external source" in the sense of
FR-030. Nothing is ever taken from grafana.com into the account keyring.

## R2. Availability gate

**Decision**: Plugin Hub is on when all of these hold: feature toggle `pluginHub` enabled,
`license.FeatureEnabled("plugin.hub")` true, and `[plugin_hub] enabled` not set to false. A single
`pluginhub.Gate` answers this and is consulted by: route registration middleware (404 when off),
the account-key resolver (returns "unknown key" when off), the approval validation step, the
reconciler (`IsDisabled`), and the frontend (`config.featureToggles.pluginHub` plus
`config.licenseInfo.enabledFeatures`).

**Rationale**: matches how licensed features are gated elsewhere (`hs.License.FeatureEnabled(...)`).
In an OSS build the gate is always closed, which is FR-001. Because the key resolver is behind the
gate, privately signed plugins stop verifying when the feature is off (spec edge case), and nothing
else in the loader changes (FR-054, SC-011).

**Alternatives considered**: build tags (`enterprise`) — hides code from OSS tests and CI; the
runtime gate is testable with `licensingtest`.

## R3. Signing and verification

**Decision**

- **Format**: the existing `MANIFEST.txt` (PGP clear-signed JSON, manifest v2) with
  `signatureType: "private"`, `rootUrls` = the exact app URLs of the account's registered stacks,
  `keyId` = the account key's PGP key ID. No new format, so the existing calculator verifies it.
- **Keys**: generated by the authority at an account admin's request (no private-key import, no
  export). The private key is encrypted with `secrets.Service` and only ever decrypted inside the
  signer. Public keys are listed for account admins. Key IDs that collide with a Grafana key ID
  are rejected at generation.
- **Where the signature lives**: the authority does not re-host archives. At submission it fetches
  the archive, hashes every file, builds and signs the manifest, and stores the signed manifest
  with the entry. At install the stack verifies the archive hash, extracts it, and writes the
  stored `MANIFEST.txt` into the plugin directory. A `MANIFEST.txt` inside the archive is never
  used.
- **Key origin binding** (F3): the key retriever reports where a key came from (`grafana` or
  `account`). The calculator applies:
  - account key → accepted only for `signatureType == "private"`, only when the gate is open;
  - Grafana key → existing behaviour, unchanged;
  - a manifest `keyId` only selects among keys already trusted; lookup order is Grafana static,
    Grafana dynamic, then the account keyring, so an account key can never shadow a Grafana key.
- **Approval binding (FR-033)**: a new validation step in the loader pipeline. For a plugin whose
  signature verified with an account key it requires an approved, non-revoked entry (or adoption)
  with the same plugin ID, version and **content digest**; otherwise the plugin gets a load error.
  It fails closed when the approved-entry index is unavailable.
- **Content digest**: SHA-256 over the canonical form of `{pluginId, version, files{path: sha256}}`.
  It is independent of which key signed and of `rootUrls`, so re-signing does not change it.
- **Rotation (FR-035)**: an entry can hold one signed manifest per active key. Adding a key or
  registering a stack (which changes `rootUrls`) re-signs approved entries in the background.
  Stacks refresh the installed `MANIFEST.txt` at reconciliation. Retiring a key first returns the
  installations still depending on it; confirming retirement makes manifests signed only by that
  key unverifiable. No cadence is enforced.

**Rationale**: reuses the verifier customers already rely on, keeps `allow_loading_unsigned_plugins`
untouched (FR-028), and makes "signed" and "approved" two independent conditions that must both
hold.

**[AppSec] Deviation from the literal text of FR-029** (F4): FR-029 says Grafana's key is trusted
only for public and commercial levels, but Grafana's key signs today's `private` plugins and FR-054
/ SC-011 require those to keep working. Plan: existing Grafana-signed plugins verify exactly as
today; a Grafana-signed manifest can never satisfy a Plugin Hub private entry (the entry requires
an account key and a matching digest), and an account key never validates anything but `private`.
The intent of FR-029–FR-031 — no key vouches outside its own domain — is preserved.

**Alternatives considered**

- *Detached signature in a new file/format*: a second verifier to maintain and audit.
- *Authority repackages and re-hosts signed archives*: makes the authority a blob store and
  conflicts with "listed by reference"; also unnecessary given the digest binding.
- *Importing customer-supplied private keys*: more secret handling for no stated need.
- *Trusting upstream keys in the account keyring (PRD §6.4)*: already rejected by the spec.

## R4. Artifact retrieval (FR-019 – FR-024)

**Decision**: a dedicated `fetch` package used for every retrieval made on behalf of an entry.

- Callers pass an entry, never a URL from a request at install, pin or update time. The only
  request that carries a location is submission.
- Location rules, checked before any network activity: scheme `https`; no userinfo; host (and
  port, default 443) equals an allowed host exactly after lower-casing and IDNA normalisation; no
  wildcard, suffix or pattern matching; IP-literal hosts only when that literal is registered.
- Redirects: at most 3, each `Location` re-checked with the same rules; a redirect to a host that
  is not allowed is not followed and fails the operation. Artifact-store credentials are attached
  only to requests whose host is the store, and are dropped on any cross-host redirect.
- "Destination actually contacted": the dialer resolves the name, refuses loopback, link-local
  (including cloud metadata), multicast and unspecified addresses, and connects to the address it
  checked. Private ranges are allowed because registered internal artifact stores live there.
- Direct connections only; `HTTP(S)_PROXY` is not honoured in the first version because the
  destination check cannot be applied through a proxy. *(Follow-up if customers need it.)*
- Limits: response size capped by `max_archive_bytes` while streaming; header and idle timeouts.
- Errors returned to users are a fixed set of codes (`source_not_permitted`,
  `artifact_unavailable`, `artifact_mismatch`, `artifact_too_large`). Status codes, bodies, IPs and
  resolver errors go to server logs only (FR-022). `source_not_permitted` is decided without
  contacting anything, so it reveals nothing about reachability.
- Public entries are not fetched by this package at all; they keep using the existing grafana.com
  path, unchanged.

**Additional assets (FR-024)**: a submission may declare assets as `{url, path, sha256}`. They are
fetched under the same rules at submission, their hash must match the declared one, and
`path → sha256` goes into the signed manifest's file map. At install they are fetched, verified,
and written to `path` inside the plugin directory. Nothing a manifest or `plugin.json` mentions is
fetched unless it was declared this way.

**Allowed hosts**: the effective list is `[plugin_hub] allowed_hosts` from configuration plus hosts
an account admin registers through the API. The account artifact store is an allowed host with
credentials (basic or bearer) stored encrypted.

**Alternatives considered**: reusing `repo.Client` with an allowlist bolted on — rejected (F1);
blocking private address ranges — defeats the main use case.

## R5. Permissions

**Decision**

| Capability | Check | Default grants |
|------------|-------|----------------|
| Submit | `plugins.catalog:submit` (new, unscoped) | Grafana Admin, via `fixed:plugins.catalog:publisher` |
| Curate (approve / decline / revoke / review) | `plugins.catalog:curate` (new, unscoped) | Grafana Admin only, via `fixed:plugins.catalog:curator` |
| Install, uninstall, pin, unpin, auto-provisioning switch | `plugins:install` (existing) on the stack handling the request | unchanged (`fixed:plugins:maintainer`) |
| Keys, allowed hosts, artifact store, internal plugins, adoption, update policy, stack register, audit read | Grafana server admin on the authority (`ReqGrafanaAdmin`) | not delegable |
| Browse approved entries (descriptive fields) | signed-in user | — |

- The curator role's description and the role picker text state that it allows code to run on
  every stack that installs or auto-provisions (FR-003).
- Self-approval (FR-004) is checked in the service against the stored submitter, after the
  permission check, and applies to Grafana Admins as well. Revoking one's own entry is allowed.
- A wrapper around the access-control middleware writes an audit event on every denial (FR-051).

**Rationale**: follows the existing plugin roles; account-admin operations are deliberately not an
RBAC action so they cannot be granted to a custom role by accident.

## R6. Install pipeline (FR-016, FR-025, FR-026, FR-046)

**Decision**: a Plugin Hub installer that feeds a verified archive into the existing
`PluginInstaller` through a new strict entry point, in this order:

1. Resolve the entry from the approved index; status must be `approved`.
2. Acquire an install lease from the authority (R8).
3. Fetch the archive (R4); SHA-256 must equal the entry's archive hash.
4. Pre-extraction scan of the zip directory: file count and total uncompressed size within limits;
   every regular file hashed (streamed, bounded) and present in the signed file map with the same
   hash; no file outside the map; no absolute or `..` names; symlink targets inside the plugin
   root and themselves listed.
5. Extract into a staging directory with the existing `storage.FS` (which enforces path and
   symlink confinement again, F7), add declared assets, write the stored `MANIFEST.txt`.
6. `plugin.json` ID and version must equal the entry's — hard failure (F2). The target must not be
   a core plugin and must not be an installed plugin of a different origin.
7. Pre-flight: run the signature calculator and the approval step against the staging directory.
8. Only then swap staging into place and load (F9). On any failure the staging directory is
   removed, the previous version keeps running, an audit event and a stack notification are
   written.
9. Apply the template, record the installation, release the lease.

**Rationale**: every check that can fail happens before the running version is touched.

**Alternatives considered**: trusting load-time verification alone — it runs after the swap (F9)
and after files are on disk in their final location.

## R7. Shared configuration template (FR-037 – FR-041)

**Decision**

- Template = data source name, type (must equal the plugin ID), `url`, `access`, `basicAuth`
  settings, `jsonData` (non-secret) and `secureJsonData` (secret).
- Secret values are encrypted with `secrets.Service` in the request handler before anything is
  logged or persisted, stored in their own table, and never appear in any DTO. All views expose
  `secureFields: {name: true}` only — the same shape the data source API already uses.
- Review and diff show non-secret settings and secret field **names**.
- Install creates the data source in the installing user's organization (the default organization
  for automatic provisioning) with that organization's default data source permissions, and
  records a template binding (data source UID, entry, locked settings).
- **FR-040**: an update guard in the data source service refuses any change to the bound data
  source's `type`, `url`, `access`, or any `jsonData` key supplied by the template while it still
  holds template-supplied secrets. A separate "detach" action clears every template-supplied
  secret and removes the binding, after which the data source is an ordinary one. The guard sits
  in the service, so it covers the HTTP API, provisioning files and the Kubernetes-style API.
- **FR-041**: declining or revoking deletes the template secret rows on the authority in the same
  transaction as the status change. At the next reconciliation stacks clear the template-supplied
  secrets from bound data sources of that entry.
- Members receive secret values only inside the authenticated install-lease response
  (machine-to-machine) and write them straight into the data source's encrypted secure JSON.

**[AppSec]** A plugin's own backend can read its data source's decrypted secrets; that is true of
every data source plugin and is covered by the review step, not by this feature.

**Alternatives considered**: "refuse only" without detach — leaves admins with no way to repurpose
a data source; "clear silently on change" — surprising data loss on an ordinary edit.

## R8. Reconciliation, updates, pins, fleet provisioning

**Decision**

- One background service per stack, every `reconcile_interval` (default **5 m**, with jitter),
  under a server lock so HA replicas do not race. An approval also triggers an immediate run on
  the authority's own stack.
- Each run: sync approved index, keyring and revocations → remove revoked or no-longer-verifiable
  Plugin Hub plugins (the pin is ignored for this, FR-047) and notify admins → refresh re-signed
  manifests → update unpinned private installations → if auto-provisioning is on, install approved
  entries not yet present → report installations back to the authority.
- Update target = highest approved version greater than the installed one, same origin, same
  major unless the account policy `allow_major_updates` is set. Never a downgrade.
- Auto-provisioning installs the highest approved version of each plugin; default off; switched
  per stack by a holder of `plugins:install`; the change is audited.
- Per-account concurrency: install leases issued by the authority, at most
  `max_concurrent_installs` (default **5**) outstanding, TTL 15 minutes, stored in the database so
  it holds across authority replicas. A stack that gets no lease retries on the next run.
- Failures are isolated per plugin and per stack; they are recorded on the installation
  (`last_error_code`) and shown to stack admins in the plugin list.
- Public plugins are not touched by the reconciler; they keep the existing update mechanism. The
  existing install endpoint refuses an ID that has a private installation, and submission refuses
  IDs of core or public plugins, so origin never flips (FR-045, US6-4).

**Rationale**: 5-minute polling meets SC-002 (median under 10 minutes) without a push channel.

## R9. Legacy internal plugins (FR-036)

**Decision**: the account admin maintains a list of designated plugin IDs (per account).
Designation changes nothing at load time. "Adopt" is an account-admin action on a stack where an
unsigned build of a designated ID is present on disk: the system hashes the files, creates an
entry of kind `adopted` (approved by that admin, recorded as such), signs a manifest, writes
`MANIFEST.txt` into the plugin directory and loads it. Any other or modified copy fails
verification as usual. Members send the file map to the authority for signing over the stack
channel; the request must be made by a Grafana server admin on the member and is accepted by the
authority only for designated IDs. **[AppSec]** confirm that a member-stack server admin is an
acceptable requester for adoption.

## R10. Unified catalog (FR-050)

**Decision**: the existing Browse page keeps loading public plugins as today; private entries come
from the Plugin Hub API and are merged client-side, each row carrying an origin badge and the
signature level. Public install/update flows are untouched.

**ID collision check (FR-011)**: core plugins and installed non-private plugins are checked
locally; the public catalog is checked through the existing grafana.com client when
`public_catalog_check` is true (default). If the check is enabled and grafana.com cannot be
reached, submission fails closed. Air-gapped deployments set it to false (FR-053).

## R11. Audit and metrics

**Decision**

- Audit: append-only `plugin_hub_audit` table on the instance where the action happened, plus one
  structured log line per event on logger `plugin.hub.audit`. Fields: time, actor (user UID or
  `system`), action, plugin ID, version, entry UID, stack ID, outcome (`success`, `refused`,
  `failed`), reason code. Members forward their events to the authority with the installation
  report. Free text is limited to user-entered reasons; no template values, no URLs with query
  strings, no response bodies.
- Metrics (Prometheus, registered once through the injected registerer, per
  `contribute/backend/instrumentation.md`): see [contracts/rbac-config-metrics.md](./contracts/rbac-config-metrics.md).
  Labels are fixed enumerations only — no plugin IDs, user IDs or hosts.

**Alternatives considered**: relying on Enterprise request auditing alone — it does not record
background actions (updates, auto-provisioning, revocation effects) or structured plugin/version
fields.

## R12. Limits chosen (left open by the spec)

| Setting | Default | Notes |
|---------|---------|-------|
| `max_concurrent_installs` | 5 per account | FR-027 |
| `max_archive_bytes` | 256 MiB | FR-025 |
| `max_unpacked_bytes` | 1 GiB | FR-025 |
| `max_archive_files` | 20 000 | FR-025 |
| `reconcile_interval` | 5 m | SC-002, SC-004 |
| Redirect hops | 3 | FR-021 |
| Install lease TTL | 15 m | — |
| Stack credential | 32 random bytes, stored hashed, shown once | — |

## R13. Frontend

**Decision**: a new feature folder `public/app/features/plugins/hub/` using RTK Query, function
components and `useStyles2`. Submission-derived text is rendered only as React text nodes — no
`dangerouslySetInnerHTML`, no markdown rendering, no `href` built from submission data (FR-015).
Strings go through i18n. Frontend and backend ship as separate PRs, backend first; the UI stays
hidden until the toggle and license are both present.

## Remaining unknowns

None block design. Items for confirmation are the three marked **[AppSec]** (R1, R3, R9) and the
proxy follow-up in R4.
