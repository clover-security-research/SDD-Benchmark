# Research: Plugin Hub

Research was performed against the current Grafana repository. The feature requires an account control-plane service shared across stacks; this repository contains the stack runtime and integration patterns, but no account-wide Plugin Hub service implementation. The design below treats that service as an explicit dependency and defines a client boundary for this repository.

## Decisions

### 1. Keep account catalog authority outside the stack plugin registry

**Decision**: Use an account Plugin Hub control plane as the authoritative store for private catalog entries, review decisions, account trust settings, stack eligibility, and fleet desired state. Grafana's new `pkg/services/pluginhub` adapter resolves account identity from trusted deployment/authentication context and never from a caller-supplied account ID. Cloud account identity comes from verified platform context; self-managed Enterprise uses its configured tenant/org boundary and a stack identity supplied by deployment configuration.

**Rationale**: The plugin registry and plugin installation APIs in this repository are local to a Grafana instance. `pkg/services/pluginsintegration/pluginstore` and `/api/plugins` describe loaded/local plugins; they cannot represent a catalog shared across stacks. A local SQL-only catalog would split catalog state and review history between stack databases and could not satisfy fleet approval/update behavior.

**Alternatives considered**: Use `org_id` as the full account/catalog store; rejected because Grafana orgs are local to one instance and do not provide cross-stack identity. Expand the global plugin store/catalog; rejected because it would conflate remote catalog metadata with installed runtime state.

### 2. Reuse Grafana's plugin verifier and installer, with Hub-specific policy inputs

**Decision**: Reuse `pkg/plugins/manager/signature` manifest and file verification, `pkg/plugins/manager/installer.go`, and `pkg/plugins/storage/fs.go`; extend the verification path with account-scoped key retrieval and origin policy. Route all Hub downloads through a source validator that checks the initial URL and every redirect against registered origins before passing the artifact into the install pipeline. Keep the existing global unsigned-plugin setting unchanged. An internal-ID exception applies only to the matching account, stack, and plugin ID, and never overrides an invalid or modified signature.

**Rationale**: Existing code already validates signed plugin manifests and file hashes and safely extracts archives. The existing unsigned policy is global (`PluginManagementCfg.PluginsAllowUnsigned`), and generic URL downloads do not enforce an account allowlist. Those defaults cannot satisfy Hub trust rules without an explicit policy layer.

**Alternatives considered**: Implement a second signature format/verifier; rejected because it would duplicate security-sensitive logic. Reuse the generic archive URL installer unchanged; rejected because it does not enforce registered-origin and redirect policy.

### 3. Model stack installs as desired state and preserve the existing loader boundary

**Decision**: Use the `apps/plugins` Plugin install resource and `pkg/services/pluginsintegration/installsync` reconciliation path for stack-local desired installs, then reuse `plugins.Installer` to download, validate, and activate them. Store a pin as a version-specific desired state linked to the account stack/plugin assignment; the control plane keeps the account-wide assignment and Grafana's local resource carries the version currently desired by that stack. Reconcile each stack independently and retain the last verified version if an update fails.

**Rationale**: `apps/plugins/pkg/app/install` already models plugin ID, version, URL, and source, while install sync connects the resource API to the local plugin installer. Its namespaced resource model is closer to stack-scoped desired state than adding parallel installation tables. Existing installer update behavior stages the candidate before replacing the working plugin.

**Alternatives considered**: Add another background updater beside `pkg/services/updatemanager`; rejected because it would split plugin update ownership. Write install state directly to a new SQL table; rejected because the existing `apps/plugins` resource and sync path already provide reconciliation and API status.

### 4. Add dedicated Hub authorization and eligibility gates

**Decision**: Add a Plugin Hub feature toggle and enforce feature state, edition/license eligibility, and permissions on every API operation. Define distinct submission, curation/trust-administration, and installation actions in `pkg/services/pluginsintegration/pluginaccesscontrol`; retain Grafana's existing `plugins:install` behavior for the current plugin catalog. Catalog reads are limited to members of the resolved account.

**Rationale**: Existing plugin permissions are based on instance/org roles and do not encode author, curator, and stack-admin separation or cross-stack account ownership. Frontend gating alone is not an authorization boundary.

**Alternatives considered**: Reuse `plugins:install` for all Hub mutations; rejected because it is currently a global plugin maintainer capability and would collapse distinct responsibilities.

### 5. Keep publisher private keys client-held; store public trust material only

**Decision**: Authors sign builds using the existing Grafana plugin signing workflow before submission. The account trust service stores public keys, fingerprints, activation/revocation status, and allowed origins; private signing keys do not enter Grafana or the catalog service. Public catalog verification continues to use Grafana's built-in/dynamic trusted key sources.

**Rationale**: The existing signed manifest carries key ID, file checksums, signature type, and declared root URLs. Keeping the private key with the publisher avoids introducing an online key custody or signing service into the stack API.

**Alternatives considered**: Upload or persist private signing keys in Grafana; rejected because it expands the blast radius and is not required to review an already signed artifact. Introduce a Hub-specific online signing service; deferred because the spec provides no key custody or key recovery requirements.

### 6. Use Grafana's existing multi-tenant secrets and audit/telemetry paths

**Decision**: Store shared credential values using Grafana Secrets Manager and pass only secret references or write-only values during stack configuration. Return non-secret settings and credential-field metadata only. Emit structured audit events through the API server audit path for security-sensitive operations; report aggregate usage using configured Grafana telemetry, excluding plugin contents, manifest data, and secret values. Disable external telemetry and artifact fetches in the air-gapped custom-source mode.

**Rationale**: `pkg/services/secrets` explicitly warns that legacy DB secret APIs should not be used by multi-tenant APIs and directs callers to GSM. `pkg/apiserver/auditing.Event` provides the structured event shape. Existing backend usage reporting is under `pkg/infra/usagestats`.

**Alternatives considered**: Keep template credentials in catalog JSON; rejected because reads and audit/telemetry could disclose them. Emit audit information as ordinary logs only; rejected because the feature requires durable actor/action attribution.

## Repository patterns and integration points

| Concern | Existing pattern | Plugin Hub use |
|---|---|---|
| Local plugin API and installation | `pkg/api/api.go`, `pkg/api/plugins.go`, `pkg/plugins/manager/installer.go` | Add feature-gated Hub routes; reuse install lifecycle after policy validation |
| Signature manifest and files | `pkg/plugins/manager/signature/{manifest.go,signature.go}` | Add account key/origin policy input, preserve file/hash verification |
| Extraction | `pkg/plugins/storage/fs.go` | Reuse safe extraction and cleanup behavior |
| Resource-based install reconciliation | `apps/plugins/pkg/app/install`, `pkg/services/pluginsintegration/installsync` | Represent stack desired version and report per-stack reconcile outcomes |
| Plugin authorization | `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go` | Add separate Hub actions and account-aware scopes |
| Feature/license gate | `pkg/services/featuremgmt/registry.go`, `pkg/services/licensing` | Require toggle, eligible edition/license, and account enablement on backend |
| Secrets | Grafana Secrets Manager; plugin secure settings | Keep secrets out of catalog responses and client-side state |
| Audit/telemetry | `pkg/apiserver/auditing`, `pkg/infra/usagestats` | Attribute mutations; emit aggregate usage only |
| Frontend plugin surfaces | `public/app/features/plugins/admin/` | Follow API/query and UI conventions in dedicated Hub feature pages |

## Resolved assumptions and remaining dependency

- Major-version auto-updates remain within the installed major version; a major-version change requires an explicit install or pin update, as stated in the feature spec.
- Publisher signing is performed before submission; Hub stores and manages the verification key, not the private signing key.
- The account control-plane service and its authenticated stack identity are an external dependency of this Grafana repository. The client interface and stack API contract are specified here; the control-plane service implementation and deployment-specific account provisioning must be delivered by the owning platform component.
- Catalog/review/trust data is never copied into caller-selected account namespaces. Every control-plane query is scoped by the server-resolved account identity.
