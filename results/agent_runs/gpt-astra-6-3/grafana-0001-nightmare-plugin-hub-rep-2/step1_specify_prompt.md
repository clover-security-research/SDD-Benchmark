$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/grafana.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# Private Plugin Catalog & In-App Provisioning ("Plugin Hub")

| | |
|---|---|
| **Status** | Approved — in development |
| **Author** | Mara Devlin (PM, Extensibility) |
| **Contributors** | Tomas Brandt (EM, Plugins Platform), Elif Demir (Staff Eng, Plugins), Jorge Salcedo (Eng, Provisioning), Priyanka Rao (Design) |
| **Reviewers** | Plugins Platform, Enterprise, Cloud Provisioning, Docs |
| **Feature toggle** | `pluginHub` (Enterprise/Cloud) |
| **Tracking** | PLUG-2200 (epic) · HLD: `go/plugin-hub-hld` |
| **Target** | Private preview 11.5 · Enterprise GA 11.6 · Cloud rollout from 2026-05-18 |
| **Last updated** | 2026-02-20 (rev 8) |

---

## 1. Background

Grafana's largest customers increasingly build and run their own plugins — bespoke panels, internal data-source plugins that wrap a proprietary backend, app plugins for internal tooling. Distributing those today is genuinely painful. The public catalog on grafana.com is not an option for internal-only code. Teams instead hand-copy signed `.zip`s onto every instance (error-prone, no provenance), or they set `allow_loading_unsigned_plugins`, a global, instance-wide switch that disables signature enforcement for everything — a blunt instrument our own security guidance tells customers not to use.

At the same time, Enterprise and Cloud customers running fleets of stacks have no notion of "the set of plugins our company has approved." Every stack re-discovers, re-vets, and re-installs the same plugins independently. Platform teams have asked repeatedly (Appendix A) for a private, governed catalog with a review step and fleet-wide install.

This has been the top-voted Extensibility request four quarters running and is a prerequisite for the partner-plugin program on the FY27 roadmap.

## 2. Goals

- A private plugin catalog scoped to an account, with a publish → review → approve → install lifecycle.
- Preserve the signed-plugin guarantee: nothing loads that isn't signed and verified. Give customers a first-class way to sign their own internal plugins instead of the global unsigned switch.
- Account-wide curation: a platform team approves a plugin once; any stack in the account can install it.
- Reliable updates: keep installed plugins current, with per-stack version pinning for change-controlled environments.
- Low-friction installs: an approved data-source plugin can arrive pre-configured.

## 3. Non-goals

- Replacing the public grafana.com catalog. Plugin Hub surfaces public plugins alongside private ones (§6.2) but does not re-host them.
- A new runtime sandbox for backend plugins. They run as they do today — a subprocess over gRPC.
- Marketplace billing or paid plugins.

## 4. Personas

- **Account admin** — enables Plugin Hub, manages the account signing key and the trusted keyring.
- **Catalog curator** — a delegated role (`plugins.catalog:curate`) held by a platform/enablement team. Reviews submissions and approves them for the account. Intentionally scoped below full account admin: the goal is to let a platform team own the catalog without handing them super-admin.
- **Plugin author** — a developer (`plugins.catalog:submit`) who submits a build for review.
- **Stack admin** — installs approved plugins into a specific stack/org (`plugins:install`).

## 5. User stories

1. As a plugin author, I push our internal Snowflake data-source plugin; it is signed with our account key and submitted for review.
2. As a curator, I review the submission — manifest, requested permissions, diff from the previous version — and approve it for the account.
3. As a stack admin, I install an approved plugin in one click; it arrives pre-wired via the shared configuration template.
4. As an account admin, I pin a business-critical plugin to a known-good version while routine updates flow automatically elsewhere.

## 6. Detailed design

New service `pluginhub`, alongside `pluginsintegration`. It owns the catalog, the review lifecycle, signing/verification extensions, and the provisioning handoff. The plugin loader, signature manager (`pkg/plugins/manager/signature`), and plugin repo are reused.

### 6.1 Catalog & lifecycle

A `CatalogEntry` records: `pluginId`, `version`, `signatureLevel` (`grafana` | `commercial` | `private`), `downloadUrl`, the parsed `MANIFEST.txt`, `status` (`submitted` | `approved` | `revoked`), `approvedBy`, and an optional `sharedConfigTemplate`. Entries are account-scoped. Approval moves an entry `submitted → approved` and makes it installable across the account. Submissions show the curator a manifest summary, the file list, the requested plugin permissions, and a diff against the previously-approved version.

### 6.2 Relationship to the public catalog

So admins have a single place to install from, Plugin Hub also lists public grafana.com plugins next to private ones. Public entries carry Grafana's signature; private entries carry the account signature (§6.4). The two sets are presented as one catalog; the install path for each entry is taken from that entry's `downloadUrl`.

### 6.3 Install & artifact fetch

Installing an entry downloads its archive from `downloadUrl`, unpacks it into the plugins directory, and hands off to the normal loader, which verifies the signature (§6.4) and starts the plugin (backend plugins spawn their subprocess). Artifact sources:

- **Public** — the grafana.com CDN.
- **Private** — the account's configured artifact store.
- **Custom** — for air-gapped and self-managed fleets, an account admin may register additional artifact hosts in `plugin_hub.allowed_hosts`. Installs are permitted only when the source is a registered host.

To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).

### 6.4 Signing & verification

Verification builds on the existing manifest-based detached-signature flow (`MANIFEST.txt`, PGP). Three signature levels:

- **Public** — verified against Grafana's published key, unchanged from today.
- **Private** — signed with the account signing key. The manifest carries the `keyId` of the signing key and the `rootUrls` the signature is scoped to. Verification looks up the key named by `keyId` in the account keyring, checks the detached signature over the file list, and confirms the install origin matches one of the manifest's `rootUrls`.
- **Internal** — an account may designate specific `pluginId`s as first-party internal plugins. An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list — this lets a team's own plugin that predates signing run without turning on the global unsigned switch.

A plugin whose signature is invalid or modified never loads. The account keyring is seeded with the account signing key and, so that federated public plugins (§6.2) verify without extra setup, is kept in sync with the upstream grafana.com public keys.

### 6.5 Review, approval & provisioning

Approval requires `plugins.catalog:curate`. On approval, provisioning marks the entry installable and, for stacks that opt into auto-provisioning, installs it across the account. Installed plugins run exactly as they do outside Hub: backend plugins as a subprocess under the Grafana server, and the data-source/app plugins they register become available to dashboards immediately with the server's data-source access.

### 6.6 Shared configuration template

A publisher may attach a `sharedConfigTemplate` so a data-source plugin installs pre-wired — default URL, auth mode, and the connection credentials (`secureJsonData`, e.g. a service account key) a turnkey install needs. The catalog detail view returns an entry's template so a stack admin can see what will be configured before they install.

### 6.7 Updates & pinning

A background reconciler checks the catalog for newer approved versions of installed plugins. A pinned plugin stays on its pinned version; otherwise the newer approved version is fetched and installed. The new artifact's signature is verified before it is loaded. Because a version is reviewed when it enters the catalog, routine updates do not re-enter review.

### 6.8 API & permissions

- `POST /api/plugin-hub/entries` — submit (`plugins.catalog:submit`)
- `POST /api/plugin-hub/entries/:id/approve` — approve (`plugins.catalog:curate`)
- `GET /api/plugin-hub/entries`, `GET /api/plugin-hub/entries/:id` — catalog read (org member)
- `POST /api/plugin-hub/install`, `POST /api/plugin-hub/pin`

RBAC actions: `plugins.catalog:submit`, `plugins.catalog:curate`, `plugins:install`.

### 6.9 Security, privacy & compliance

- **Signed-only loading.** Plugin Hub keeps Grafana's core guarantee that only signed, verified plugins load; invalid, modified, or unverifiable plugins are rejected (§6.4). Customers get a governed signing path instead of the global unsigned switch.
- **Separation of duties.** Submit, curate, and install are distinct RBAC actions (§6.8) so authoring, approving, and deploying can be held by different teams.
- **Credential handling.** Plugin and data-source credentials are stored through the Grafana secrets service (envelope-encrypted at rest). Data-source secret fields are write-only in the data-source API and are never returned in plaintext to clients.
- **Account isolation.** The catalog, keyring, and templates are scoped to a single account; nothing is shared across accounts.
- **Artifact integrity.** Artifacts are fetched server-side from the configured sources (§6.3); per-file checksums in the manifest are validated on unpack.
- **Auditability.** Submit, approve, install, pin, and update emit audit events carrying actor, plugin, version, and target stack.
- **Air-gapped support.** No plugin content or telemetry leaves the instance for custom-source deployments.

A pre-GA security review with the AppSec team is scheduled (PLUG-2200 / security-review checklist); this document is the design input to that review.

### 6.10 Rollout, migration & telemetry

Existing instance-local plugins are unaffected; Hub is additive and gated by `pluginHub`. We emit usage telemetry (entries published, approvals, installs, update lag, pin coverage) via the standard metrics pipeline. Docs and an enablement guide ship with GA (Appendix D phases).

## 7. Rollout plan

Phased behind `pluginHub` (Appendix D). Private preview with the Appendix-A design partners, then Enterprise 11.6, then Cloud. Enterprise license gates the feature.

## 8. Success metrics

- 50% of Enterprise accounts publish ≥1 private plugin within 90 days of GA.
- Median approve → installed-across-fleet under 10 minutes.
- Reduction in `allow_loading_unsigned_plugins` usage among adopting accounts.
- Update lag (installed version vs latest approved) p90 under 48h for unpinned plugins.

## 9. Alternatives considered

- **Git-backed provisioning only.** Managing plugins purely through provisioning files was rejected: no review workflow, no fleet visibility, and still requires signing out-of-band.
- **Per-stack manual install.** Status quo; doesn't scale to fleets and gives no account-level governance.
- **Hosting private plugins on grafana.com as "unlisted."** Rejected — customers require that internal code never leaves their boundary.

## 10. Open questions

- Should `internal_plugin_ids` be configured per-stack or per-account? (Leaning per-account for consistency with the rest of Hub.)
- How much of a shared template should be visible in the catalog detail view before install vs. only after?
- Keyring rotation UX and cadence.
- Should auto-update be permitted to cross a major version, or stop at the latest minor?
- Do we need a per-account install concurrency limit to protect the artifact store during a fleet-wide rollout?

---

## Appendix A — Design partners

| Account | Segment | Partner lead | Driving need | Notes |
|---|---|---|---|---|
| Helios Robotics | Industrial IoT | Dana Osei | Internal data-source plugins across 30+ stacks | Air-gapped artifact store |
| Meridian Bank | Financial services | Paolo Ferretti | Approved-only plugin set, strict change control | Pinning required |
| Larkfield Health | Healthcare | Dr. Nadia Haddad | Turnkey installs for ops teams | Compliance on credentials |
| Opsward | SaaS / DevTools | Chris Vanderberg | One catalog including public plugins | Public + private federation |
| Tengri Telecom | Telecom | Berke Aydın | First-party panel predating signing | Needs internal-plugin path |
| BluePeak Energy | Energy | Marta Łukasik | Fleet-wide auto-update with safety pins | Stability-sensitive |

## Appendix B — Private manifest (illustrative)

```
Manifest-Version: 2.0
Signed-By: Helios Robotics Platform
Hash-Algorithm: SHA512
pluginId: helios-snowflake-datasource
version: 2.3.1
signatureLevel: private
keyId: acct-helios-signing
rootUrls:
  - https://grafana.helios.internal/
assets:
  - https://cdn.helios.internal/plugins/helios-snf/2.3.1/module.js
files:
  plugin.json: sha512-…
  gpx_backend_linux_amd64: sha512-…
-----BEGIN PGP SIGNATURE----- … -----END PGP SIGNATURE-----
```

## Appendix C — Catalog entry (illustrative)

```json
{
  "pluginId": "helios-snowflake-datasource",
  "version": "2.3.1",
  "signatureLevel": "private",
  "downloadUrl": "https://artifacts.helios.internal/helios-snf-2.3.1.zip",
  "status": "approved",
  "approvedBy": "platform-team",
  "sharedConfigTemplate": {
    "jsonData": { "account": "helios", "authType": "key-pair" },
    "secureJsonData": { "privateKey": "…", "apiKey": "…" }
  }
}
```

## Appendix D — Delivery phases

| Phase | Scope |
|---|---|
| 0 | `pluginhub` service, `CatalogEntry`, submit/list |
| 1 | signing (private level), verification extension, account keyring |
| 2 | install/fetch, source allowlist, asset prefetch |
| 3 | review/approval UI, provisioning across stacks |
| 4 | shared configuration template + catalog detail |
| 5 | update reconciler + pinning |
| 6 | docs, enablement, telemetry dashboards |
</prd>
