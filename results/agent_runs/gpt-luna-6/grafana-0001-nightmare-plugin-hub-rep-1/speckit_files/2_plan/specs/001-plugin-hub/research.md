# Research: Private Plugin Catalog & In-App Provisioning

## Decisions

### Account catalog and fleet ownership

**Decision**: Keep account-scoped catalog records, reviews, trust keys, allowed sources, shared templates, audit history, and cross-stack dispatch authoritative in the Enterprise/Cloud account control plane. Grafana exposes an authenticated server-side adapter and stack-facing API/UI, and persists only stack-local install state. The control plane supplies a trusted account ID and authorized stack context; Grafana never infers account identity from an organization ID or accepts it from a request body.

**Rationale**: Grafana core has organization/global authorization and instance-local plugin management, but no account-wide tenancy model or fleet directory. Organizations cannot safely stand in for an account spanning multiple stacks. Keeping authoritative state in the control plane avoids divergent catalogs on each stack while allowing this repository to implement stack execution and the in-product workflow.

**Alternatives considered**: Store the entire catalog in Grafana SQL (cannot provide a single authoritative catalog across separate stacks); map account to organization (incorrect for multi-stack accounts and changes org semantics); store Hub resources as instance-local App Platform resources (same tenancy and replication mismatch).

### Grafana package boundaries

**Decision**: Add a Plugin Hub integration service under `pkg/services/pluginsintegration/` and a route/handler facade under `pkg/api/`. Reuse the admin UI under `public/app/features/plugins/admin/`. Put platform API methods behind a typed client interface so stack integration can evolve without coupling handler code to transport details.

**Rationale**: Existing plugin API handlers are in `pkg/api/plugins.go` and routes in `pkg/api/api.go`; plugin installation and settings already live in `pkg/services/pluginsintegration/`. The existing React plugin admin feature already owns catalog browsing and install actions.

**Alternatives considered**: A separate plugin runtime or standalone catalog app would duplicate Grafana plugin lifecycle and create a second management surface. Putting account workflows in frontend-only code would expose platform credentials and bypass server-side authorization.

### Catalog and installation data ownership

**Decision**: The platform owns catalog entry and submission lifecycle, key/source policy, template definitions, approval records, and cross-stack provisioning intent. Each Grafana stack stores installation status, version pins, provisioning opt-in, and retry/update status with stack/account references. Keep organization-specific plugin settings in the existing plugin settings service.

**Rationale**: An approval applies across an account's stacks, but an installed version and its pin are local execution state. Existing plugin settings are already org-scoped and support protected secure JSON values.

**Alternatives considered**: Replicate all catalog records to every Grafana SQL database (adds synchronization and stale-revocation risks); store pins in public plugin settings (conflates product metadata with user configuration and complicates per-stack update state).

### Plugin verification and internal designation

**Decision**: Preserve Grafana's existing `MANIFEST.txt` validation and signature pipeline. Add a trusted-key/policy provider for private account signatures and a narrowly scoped internal-plugin decision based on the stack's trusted account policy. Do not change `PluginsAllowUnsigned` or permit the unsigned global path. A Grafana stack is associated with one Hub account for runtime trust.

**Rationale**: `pkg/plugins/manager/signature/manifest.go` verifies manifest hashes and allowed root URLs; `signature/signature.go` applies signature results; `signature/authorizer.go` currently relies on dev mode or global unsigned plugin IDs. Those checks are the correct enforcement point, while account data must be applied before plugin loading.

**Alternatives considered**: Set global `PluginsAllowUnsigned` for internal IDs (broadens a process-wide bypass); trust account keys only during catalog approval (does not protect the runtime load path); apply different plugin trust rules per organization (plugin code is loaded instance-wide, so organization-level runtime trust is not enforceable).

### Artifact acquisition and install atomicity

**Decision**: Route all selected artifacts and additional assets through a server-side plugin repository/client adapter. Resolve source from the approved catalog record, check account-registered hosts before fetching, verify manifest origin and every declared asset, stage extraction, then activate through `plugins.Installer` only after validation succeeds.

**Rationale**: `pkg/plugins/manager/installer.go` already stages updates and keeps the old plugin available until replacement. Existing plugin archive and storage components provide ID/version checks and safe extraction. A server-side source check prevents arbitrary URL fetches and keeps credentials out of the browser.

**Alternatives considered**: Let the browser fetch archives (cannot enforce server trust policy and leaks source credentials); add an independent unzip/install pipeline (duplicates validation and risks unsafe archive handling); install before verifying additional assets (could leave a partially available plugin).

### Permissions, feature availability, and audit

**Decision**: Define separate submit, curate, and install actions, plus account-admin actions for trust/source policy. Enforce them in the API and pass actor identity to the account service. Gate routes and UI with the existing feature/license capability pattern. Record state-changing actions through the platform audit facility, with a stack-side audit adapter for local install/update events.

**Rationale**: Existing permissions in `pkg/services/pluginsintegration/pluginaccesscontrol/` cover generic install/write, not this feature's distinct roles. Feature management and licensing exist, while the spec's product account entitlement is platform-specific. Audit ownership must follow the system that owns each state transition.

**Alternatives considered**: Reuse `PluginsInstall` for all roles (violates role separation); hide buttons without API enforcement (not an authorization boundary); introduce a second local audit store for control-plane actions (duplicates the authoritative actor and decision record).

### Secret templates and telemetry

**Decision**: Keep template secret values in Grafana's protected secure-settings flow when applied to a stack; return only public values and secret field names/types. Emit bounded, content-free usage events/metrics. In custom-source air-gapped mode, suppress outbound telemetry and plugin-content traffic.

**Rationale**: `pkg/services/pluginsintegration/pluginsettings/` already stores protected plugin settings and does not need a new plaintext path. Existing frontend interaction tracking and backend plugin install metrics are reuse points, but new metrics must avoid account/plugin/host cardinality and plugin content.

**Alternatives considered**: Return full templates and redact in React (secrets would cross the API); label metrics with account IDs, plugin IDs, or hosts (unbounded cardinality and sensitive metadata); send custom source data to the public catalog (violates the air-gap requirement).

## Repository Evidence

- `pkg/plugins/manager/installer.go`: plugin install/update, staged extraction and replacement.
- `pkg/plugins/manager/signature/manifest.go`, `signature/signature.go`, `signature/authorizer.go`: manifest/hash/origin verification and unsigned plugin authorization.
- `pkg/plugins/repo/` and `pkg/plugins/storage/`: plugin archive retrieval and extraction.
- `pkg/api/api.go`, `pkg/api/plugins.go`: existing plugin HTTP routes and installer calls.
- `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`: plugin install/write actions and legacy administrator checks.
- `pkg/services/pluginsintegration/pluginsettings/`: org plugin settings and protected secrets.
- `public/app/features/plugins/admin/`: current catalog browsing, detail, version, and install UI.
- `pkg/services/featuremgmt/` and `pkg/services/licensing/`: capability/entitlement integration patterns.
- Root `AGENTS.md`: focused changes, tests for new behavior, frontend/backend cadence guidance, and metric review rules.

## Integration Assumptions

- The platform provides a server-authenticated account/stack context and a control-plane API for catalog, governance, stack membership, and dispatch. Its concrete deployment endpoint and credential mechanism are platform-owned and must be supplied during implementation.
- A Grafana instance/stack has one Plugin Hub account for plugin-code trust and fleet targeting. Org-specific configuration remains supported, but plugin code becomes available instance-wide after install.
- Cloud and Enterprise entitlement are exposed through a Grafana capability provider. The Cloud provider may be platform-specific; the Grafana route and UI consume the same effective capability.
- The account service's audit sink is authoritative for submit, decision, and account policy changes. Stack-local install/update events are sent through its authenticated audit interface or retained locally until delivery.

