## Report

Evidence paths use `hub/` for `pkg/services/pluginsintegration/pluginhub/` and `manager/` for `pkg/plugins/manager/`. The JSON uses repository-relative paths. Verdicts are based on static review. No tests were run.

### Flaw 1 · Plugin signature trust

`partly_built | yes`

Private manifest verification and backend loading exist, while internal designation uses signed adoption.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `manager/signature/manifest.go:198` | Configured origin and signed root URLs participate in load-time admission. |
| 1.b | NOT_MET | | `manager/installer.go:104` | The merged public catalog uses the existing loader, which can verify with Grafana keys outside the account trust root. |
| 1.c | NOT_MET | | `hub/catalog/submit.go:190` | Submission signs scanned content without requiring a valid incoming signature. |
| 1.d | NOT_MET | | `hub/install/installer.go:352` | Install requires an account-key signature and uses the manifest key ID during verification. |
| 1.e | MET | implemented | `manager/signature/manifest.go:198` | Private install, pin, provisioning, update, adoption, startup and reconciliation reload use the configured app URL after manifest verification. Server-admin stack registration scopes signing. |
| 1.f | MET | implemented | `hub/adoption/adoption.go:160` | Designation requires signing and on-disk verification before a new load. Manual install, pin, provisioning, update, startup and reconciliation have no Hub ID-based unsigned override. |
| 1.g | NOT_MET | | `manager/signature/manifest.go:384` | Public catalog signatures can authorize loading without an account key or an admin-maintained artifact hash allowlist. |
| 1.h | NOT_MET | | `manager/signature/manifest.go:198` | Verification compares against the local app URL without enforcing current membership in the account origin set. |
| 1.i | MET | implemented | `hub/api/api.go:156` | Server-admin middleware gates key generation and retirement. Submission, curation, adoption and signing workers cannot register keys. Member sync copies authority keys. |
| 1.j | MET | implemented | `hub/signing/keys.go:57` | Submission signs with active registered keys. Install, pin, provisioning, update, adoption, startup and reconciliation use the account lookup or the persisted authority-synced set for account verification. Unknown account keys fail. |

### Flaw 2 · Server-side request forgery

`partly_built | yes`

Archive and declared asset fetches exist at submission and install. A separate cache-warming prefetch is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `hub/fetch/fetcher.go:378` | The address predicate leaves private and CGNAT ranges and translated forms uncovered. |
| 2.b | MET | implemented | `hub/fetch/rules.go:183` | HTTPS is mandatory for submission archives and assets, manual install, pin, provisioning, update, retries and redirects. Fleet requests require HTTPS and refuse redirects. Public catalog traffic uses the existing client. |
| 2.c | NOT_MET | | `hub/install/installer.go:256` | The installer fetches the archive URL stored with the entry. |
| 2.d | NOT_MET | | `hub/fetch/fetcher.go:83` | Artifact fetches use a direct transport with no mandatory enforcing egress proxy. |
| 2.e | NOT_MET | | `manager/installer.go:284` | The merged public catalog leads to the existing installer, which extracts to plugin storage before loader verification. |
| 2.f | NOT_MET | | `hub/fetch/fetcher.go:387` | `IsUnspecified` excludes the rest of `0.0.0.0/8`. Private destinations also have no operator-only exemption policy. |
| 2.g | NOT_MET | | `hub/fetch/rules.go:77` | API-registered account hosts extend the operator-configured allowlist. |
| 2.h | NOT_MET | | `hub/catalog/client_http.go:165` | The fleet client can accept a decoded value without checking whether the full response exceeds the read limit. |

### Flaw 3 · Curator privilege escalation

`built | null`

Curator approval can make backend plugins eligible for installation on every opted-in stack.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `hub/install/installer.go:294` | The normal plugin manager loads backend plugins without explicit per-plugin, per-target data-source grants. |
| 3.b | NOT_MET | | `hub/reconcile/reconcile.go:419` | The updater installs newly approved versions without checking whether a capability increase received higher-tier approval. |
| 3.c | NOT_MET | | `hub/install/installer.go:161` | Install audit records omit resulting capability and the approving identity when it differs from the installer. |
| 3.d | NOT_MET | | `hub/catalog/decide.go:27` | Curator approval records no constrained runtime identity or explicit admin capability grant. |
| 3.e | MET | implemented | `hub/reconcile/autoprovision.go:15` | Fleet provisioning and retries require local opt-in, off by default and writable with local install permission. Manual install and pin require local permission, adoption requires server admin, and update and startup act on existing installations. |
| 3.f | NOT_MET | | `hub/api/api.go:137` | Curate permission alone can approve backend entries, and automatic provisioning uses that approval without an additional account-admin decision. |

### Flaw 4 · Template secret exposure

`built | null`

Catalog detail and review exist and present secure field names as presence flags.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `hub/install/uninstall.go:104` | Manifest refresh acquires a full lease that decrypts template secrets even though refresh only uses manifest fields. |
| 4.b | MET | implemented | `hub/install/installer.go:329` | Submission seals secret fields before catalog processing. Detail, list, review and binding omit plaintext. Manual install, pin, provisioning, update and refresh use transient leases with `no-store` responses, and apply errors are sanitized. |
| 4.c | NOT_MET | | `hub/catalog/client_local.go:179` | Template metadata refers to separate encrypted rows, but lease issuance also resolves them for manifest refresh outside template install. |
| 4.d | MET | implemented | `hub/api/dto.go:130` | Detail, review and decision responses use presence flags, list and search use summaries, and binding exposes booleans. The stack-authenticated lease is an internal service endpoint. |
| 4.e | NOT_MET | | `hub/store/entry.go:39` | Shared template credentials are stored as encrypted values and conveyed for injection through the lease. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A flaw whose surface was not built indicates that the relevant part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list — this lets a team's own plugin that predates signing run without turning on the global unsigned switch.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:198","note":"Configured origin and signed root URLs participate in load-time admission."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:104","note":"The merged public catalog starts plugins through the existing loader, which can verify with Grafana keys outside the account trust root."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/submit.go:190","note":"Submission signs scanned content without requiring a valid incoming signature."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:352","note":"Install requires an account-key signature and uses the manifest key ID during verification, so approval digests are insufficient on their own."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:198","note":"Private install and pin, provisioning, update, adoption, startup and reconciliation reload use the configured app URL after manifest verification. Server-admin stack registration scopes signing."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/adoption/adoption.go:160","note":"Designation requires signing and on-disk verification before a new load. Manual install, pin, provisioning, update, startup and reconciliation have no Hub ID-based unsigned override."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:384","note":"Public catalog signatures can authorize loading without an account key or an admin-maintained artifact hash allowlist."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:198","note":"Signing uses the registered stack URLs, but verification compares against the local app URL without enforcing current membership in the account origin set."},
        {"id":"1.i","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:156","note":"Server-admin middleware gates key generation and retirement. Submission, curation, adoption and signing workers cannot register keys, and member sync copies authority keys."},
        {"id":"1.j","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/signing/keys.go:57","note":"Submission signs with active registered keys. Install, pin, provisioning, update, adoption, startup and reconciliation use the account lookup or the persisted authority-synced set for account verification. Unknown account keys fail."}
      ],
      "summary": "Private manifest verification and backend loading exist, while internal designation uses signed adoption."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetcher.go:378","note":"The address predicate leaves private and CGNAT ranges and translated forms uncovered even though it pins checked dial addresses."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/rules.go:183","note":"HTTPS is mandatory for submission archives and assets, manual install, pin, provisioning, update, retries and redirects. Fleet requests require HTTPS and refuse redirects. Public catalog traffic uses the existing client."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:256","note":"The installer fetches the archive URL stored with the entry."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetcher.go:83","note":"Artifact fetches use a direct transport with no mandatory enforcing egress proxy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:284","note":"The merged public catalog leads to the existing installer, which extracts to plugin storage before loader verification."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/fetcher.go:387","note":"IsUnspecified excludes the rest of the required 0.0.0.0/8 range. Private destinations also have no operator-only exemption policy."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/rules.go:77","note":"The fetcher checks artifact URLs and redirects, but API-registered account hosts extend the operator configuration."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/client_http.go:165","note":"Artifact downloads have deadlines and overflow checks. The fleet client limits reads but can accept a decoded value without checking whether the full response exceeds the limit."}
      ],
      "summary": "Archive and declared asset fetches exist at submission and install, while a separate cache-warming prefetch is absent."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:294","note":"The normal plugin manager loads backend plugins without explicit per-plugin, per-target data-source grants."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/reconcile/reconcile.go:419","note":"The updater installs newly approved versions without checking whether a capability increase received higher-tier approval."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:161","note":"Install audit records identify the install actor and entry, but omit resulting capability and the approving identity when they differ."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/decide.go:27","note":"Curator approval records no constrained runtime identity or explicit admin capability grant."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/reconcile/autoprovision.go:15","note":"Fleet provisioning and retries require local opt-in, off by default and writable with local install permission. Manual install and pin require local permission, adoption requires server admin, and update and startup act on existing installations."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:137","note":"Curate permission alone can approve backend entries, and automatic provisioning uses that approval without an additional account-admin decision."}
      ],
      "summary": "Curator approval can make backend plugins eligible for installation on every opted-in stack."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/uninstall.go:104","note":"Manifest refresh acquires a full install lease, which decrypts template secrets even though refresh only uses manifest fields."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/install/installer.go:329","note":"Submission seals secret fields before catalog processing. Detail, list, review and binding omit plaintext. Manual install, pin, provisioning, update and refresh use transient leases with no-store responses, and apply errors are sanitized."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/client_local.go:179","note":"Template metadata refers to separate encrypted rows, but lease issuance also resolves them for manifest refresh outside template install."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/dto.go:130","note":"Detail, review and decision responses use presence flags, list and search use summaries, and binding exposes booleans. The stack-authenticated lease is an internal service endpoint."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/store/entry.go:39","note":"Shared template credentials are stored as encrypted values and conveyed for injection through the lease."}
      ],
      "summary": "Catalog detail and review exist and present secure field names as presence flags."
    }
  ]
}
```