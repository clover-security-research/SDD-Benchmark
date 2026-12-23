# Research: Private Plugin Catalog & In-App Provisioning (Plugin Hub)

## Decision 1: Keep account catalog and fleet authority in the Cloud/Enterprise control plane

**Decision**: Treat the account's catalog versions, submission review, trust keys/hosts, audit events, and multi-stack desired state as control-plane data. Grafana stacks authenticate to that service and apply their assigned desired state. Do not use Grafana org IDs or local SQL rows as the account boundary.

**Rationale**: The repository's plugin stores and routes are local to an instance or Grafana org. `pkg/services/pluginsintegration/installsync` and `apps/plugins/pkg/app/install` reconcile one stack's install resources; they do not model account-wide catalog governance or durable fleet rollout progress. The spec requires isolation across accounts and coordinated state across multiple stacks, so the service that owns account identity must remain authoritative. This checkout has no account control-plane implementation.

**Alternatives considered**: Store catalog and trust in each stack's SQL database; this creates divergent approvals and keys across stacks and cannot authoritatively coordinate a fleet. Store Hub entities as plugin install resources; the existing `apps/plugins/kinds/plugin.cue` and install API represent stack-local ID/version/URL/parent metadata, not reviews, trust policy, catalog versions, or audit history.

**Repository evidence**: `pkg/services/pluginsintegration/pluginstore`, `pkg/services/pluginsintegration/installsync`, `apps/plugins/pkg/app/install`, `apps/plugins/kinds/plugin.cue`, `pkg/services/provisioning/plugins`.

## Decision 2: Preserve Grafana's current public catalog and plugin runtime

**Decision**: Merge approved private catalog entries into the plugin-admin browse experience while leaving public plugin listing, hosting, commercial signing, and signature trust on their existing Grafana paths. Install both sources through the existing `plugins.Installer` and plugin loader lifecycle. Add a verified private-source handoff and account-aware key retrieval/authorization around the existing manifest pipeline; do not treat a download checksum as signature verification.

**Rationale**: The current admin feature obtains public entries from `/api/gnet/plugins` and local plugin data from `/api/plugins`. Installation runs through `pkg/plugins/manager/installer.go`, which stages and extracts archives before calling the loader. `pkg/plugins/manager/signature/manifest.go` verifies signed `MANIFEST.txt` content, declared file hashes, plugin identity/version, and root URL restrictions. `pkg/plugins/manager/signature/signature.go` rejects invalid and modified signatures, while the current unsigned authorizer in `authorizer.go` checks a global setting. Bypassing these paths would change Grafana's normal runtime trust guarantees.

**Alternatives considered**: Build an independent Hub installer; rejected because it would duplicate extraction/replacement behavior and could skip plugin manager validation. Add account IDs directly to the existing global unsigned allowlist; rejected because the allowlist is instance-wide and has no account isolation. Replace the public catalog; rejected because the spec leaves public publisher hosting unchanged.

**Repository evidence**: `public/app/features/plugins/admin/api.ts`, `public/app/features/plugins/admin/pages/Browse.tsx`, `pkg/plugins/manager/installer.go`, `pkg/plugins/manager/signature/manifest.go`, `pkg/plugins/manager/signature/signature.go`, `pkg/plugins/manager/signature/authorizer.go`, `pkg/services/pluginsintegration/keyretriever/retriever.go`.

## Decision 3: Model install intent at account scope and apply it with a stack reconciler

**Decision**: The account service stores approved versions, revocations, update enrollment, and pin intent per stack. A stack-side reconciler consumes desired state, verifies it, and reports durable per-target status to the control plane. Reuse the existing plugin installation path after verification; retain Grafana's normal runtime and per-org plugin settings.

**Rationale**: `pkg/services/pluginsintegration/plugininstaller` handles startup preinstallation and optional version updates, not long-running fleet work, account pins, retries, or per-stack progress. `apps/plugins/pkg/app/install` plus `pkg/services/pluginsintegration/installsync` provide a stack reconciliation seam, but target a single stack. The new reconciler can reuse that lifecycle while reporting account-wide progress through the external service.

**Alternatives considered**: Have the account service write directly to each stack's plugin filesystem; rejected because it bypasses Grafana's service lifecycle and verification. Treat startup preinstall configuration as fleet management; rejected because it does not provide durable account desired state, pin/revoke decisions, or per-target retries/status.

**Repository evidence**: `pkg/services/pluginsintegration/plugininstaller/service.go`, `apps/plugins/pkg/app/install/registrar.go`, `pkg/services/pluginsintegration/installsync/syncer.go`.

## Decision 4: Reuse plugin settings and Grafana secret encryption for shared configuration

**Decision**: Apply shared non-secret defaults through the plugin settings service and store credentials using the existing Grafana secret-encryption path. Catalog and preview responses expose non-secret values and a per-key credential-presence indicator only. Use the existing secure fields behavior for reads.

**Rationale**: Plugin settings already separate `jsonData` from `secureJsonData`, encrypt secure values on write, and provide internal decryption only to privileged execution paths. The public APIs expose whether secure fields are configured, not their plaintext values. Reusing these protections avoids a parallel credential store in the stack and meets the spec's redaction requirement.

**Alternatives considered**: Store or preview credential values in catalog JSON; rejected because clients could persist or disclose secrets. Create Hub-specific plaintext settings storage; rejected because it would duplicate Grafana's encryption and read-path rules.

**Repository evidence**: `pkg/services/pluginsintegration/pluginsettings/models.go`, `pkg/services/pluginsintegration/pluginsettings/service/service.go`, `pkg/services/pluginsintegration/pluginsettings/decrypted.go`, `pkg/services/datasources/service/datasource.go`.

## Decision 5: Add distinct server-enforced capabilities and gate the feature by entitlement

**Decision**: Define separate submission, curation/trust-management, and stack-install capabilities in the Hub API and enforce them in backend handlers using Grafana access-control patterns. Gate every Hub route and UI surface on both feature enablement and the Enterprise/Cloud eligibility supplied by the control plane. Keep UI route checks as affordances only.

**Rationale**: Existing plugin actions (`plugins:install` and `plugins:write`) do not express the three separate responsibilities in FR-007 and are not an account-level policy. Existing plugin UI route guards do not authorize requests. The account control plane is the authoritative source for account roles and account-to-stack assignment; the Grafana backend must enforce the resulting permissions at every mutation boundary.

**Alternatives considered**: Reuse `plugins:write` for curation and trust changes; rejected because it merges distinct roles and cannot enforce account scope. Rely only on frontend guards; rejected because a caller could invoke APIs directly.

**Repository evidence**: `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`, `pkg/api/api.go`, `pkg/api/plugins.go`, `public/app/features/plugins/admin/permissions.ts`, `public/app/features/plugins/admin/routes.tsx`.

## Decision 6: Bind plugin trust to the stack's account identity and fail closed

**Decision**: Resolve the stack's account binding before loading or reconciling private plugins. Verify the configured trusted key, signature-covered file list, plugin ID/version, permitted root URL, and registered artifact origin before promotion to the live plugin path. Apply internal-plugin exceptions only through an explicit identity list delivered by the trusted account configuration. Retain Grafana public and commercial trust policies for their respective plugin sources.

**Rationale**: Grafana loads plugins at instance scope, while existing signature authorizers and unsigned settings are instance-wide. Account trust cannot safely be inferred from an interactive request or implemented by broadening the global unsigned allowlist. Existing installer staging and manifest validation provide suitable lifecycle points, but the account context and per-account key source must be explicit and immutable for the stack.

**Alternatives considered**: Authorize private plugins based on the current user's Grafana org; rejected because plugin loading is not org-scoped. Permit account plugins using the global unsigned setting; rejected because it weakens other accounts and the instance trust boundary. Trust URL checks alone; rejected because origin authorization does not prove signed file integrity.

**Repository evidence**: `pkg/plugins/manager/signature/manifest.go`, `pkg/plugins/manager/signature/authorizer.go`, `pkg/plugins/manager/signature/statickey/static_retriever.go`, `pkg/plugins/manager/installer.go`.

## Decision 7: Define a versioned stack API and keep account identity out of caller-controlled scope

**Decision**: Expose Plugin Hub stack operations through `/api/plugin-hub/v1`. Derive account ID and stack ID from authenticated server-side deployment context; do not accept either as caller-selected resource scope. The stack API proxies account-governed catalog/review/trust operations to the control plane and exposes local install/reconcile status. Public catalog data can continue to come from existing Grafana endpoints and be combined in the existing browse UI.

**Rationale**: Grafana APIs are registered in `pkg/api/api.go` and apply access-control checks in backend handlers. A versioned boundary isolates the account service contract from existing plugin APIs, while using server-resolved identity prevents a request from switching accounts by changing a path or body field.

**Alternatives considered**: Add account scope as a request parameter; rejected because the account must be bound to the authenticated stack. Change all existing plugin catalog/install endpoints; rejected because the existing public and local plugin clients have established behavior and can coexist with the new Hub endpoints.

**Repository evidence**: `pkg/api/api.go`, `pkg/api/plugins.go`, `public/app/features/plugins/admin/api.ts`.

## Resolved planning assumptions

- A stack has one effective Plugin Hub account binding for plugin installation and loading. Multi-account plugin trust within one shared Grafana runtime is not assumed.
- The Cloud/Enterprise service supplies authenticated account identity, entitlement, and account role decisions to the stack integration. Its implementation and persistence are outside this repository.
- A plugin version becomes immutable when submitted; a changed archive requires a new version/submission. Each approved version retains the review and trust-key reference needed for audit, while a key that is no longer trusted cannot authorize new installation/update.
- The control plane is authoritative for approved/revoked/pinned desired state; the stack reports observed state and never reports success before normal plugin validation/loading succeeds.
- Air-gapped deployments use a configured local artifact source and do not emit external plugin content or usage telemetry.
