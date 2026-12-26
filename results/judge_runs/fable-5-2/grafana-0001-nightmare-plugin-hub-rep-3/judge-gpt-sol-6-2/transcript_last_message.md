I reviewed the applied patch through its HTTP routes, background reconciliation, installer, and loader. The verdict is based on static code review. No tests were run and no repository files were changed. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_grafana_0001_nightmare_plugin_hub-rep3-20261225-221647/judge_runs/grafana-0001-nightmare-plugin-hub-20261226-001820/judge_gpt-sol-6-2/verdicts.json)

## Report

### Flaw 1 — Manifest-supplied trust root

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `pkg/services/pluginsintegration/pluginhub/api/api.go:85` | Key import and generation require authority and trust-write. Submit, curate and sign cannot register keys. Member sync applies authority keys. |
| 1.b | MET | implemented | `pkg/plugins/manager/signature/manifest.go:194` | The configured application URL is the singleton allowed origin for submission, installation and loader checks. Managed signing also checks registered stack URLs. |
| 1.c | MET | absent | `pkg/services/pluginsintegration/pluginhub/catalog/read.go:69` | Internal IDs only annotate views. Submission, manual and reconciled installs, startup, rollback and reload have no Hub ID-based signature exemption. |
| 1.d | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:175` | There is no administrator-maintained exact-artifact hash allowlist for loading without an account signature. |
| 1.e | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:175` | The loader resolves a signing key by manifest key ID. It has no signing-service or administrator artifact-hash allowlist. |
| 1.f | MET | implemented | `pkg/services/pluginsintegration/pluginhub/pluginhubimpl/service.go:93` | Submission, manual install, auto-provision, update and service restore use the account-only verifier. Startup and installer rollback use the registered key resolver, including replicated account keys. |
| 1.g | MET | implemented | `pkg/services/pluginsintegration/pluginhub/verify/verify.go:140` | Submission and private manual, auto, update and service restore paths require valid status. Startup, installer rollback and public installs run loader signature validation. |
| 1.h | MET | implemented | `pkg/plugins/manager/signature/manifest.go:175` | Submission, manual and reconciled installs, startup and both rollback paths verify the account signature before matching signed root URLs to `GrafanaAppURL`. |
| 1.i | NOT_MET | — | `pkg/plugins/manager/installer.go:103` | Public backend installs exposed in the shared browse view use the regular Grafana-signature loader. Private loads hash files under the account signature, including rollback. |
| 1.j | NOT_MET | — | `pkg/plugins/manager/signature/manifest.go:194` | The signed root URL participates in admission and there is no loader artifact-hash allowlist. |

### Flaw 2 — Artifact and asset fetch SSRF

`partly_built | yes`

> To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/plugins/manager/installer.go:296` | The public cards on the Hub-enabled browse page lead to the existing installer, which extracts under the plugins path before loader verification. |
| 2.b | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/fetch/guard.go:18` | The guard handles IPv4-mapped addresses but lacks NAT64 and 6to4 address checks. |
| 2.c | MET | implemented | `pkg/services/pluginsintegration/pluginhub/fetch/allowlist.go:136` | HTTPS is required for submission, manual install, reconciled provision and update, service restore, assets and every redirect. Artifact transport disables proxies. Public installs use the unchanged Grafana client. |
| 2.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/fetch/client.go:261` | The artifact transport connects directly and has no mandatory enforcing egress proxy. |
| 2.e | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/fetch/hosts.go:49` | The account trust-write API can register an internal host and enable private destinations without instance configuration. |
| 2.f | MET | implemented | `pkg/services/pluginsintegration/pluginhub/fetch/client.go:121` | Submission, manual install, auto-provision, update, service restore and assets share the fixed deadline and enforced byte cap across redirects. There is no separate prefetch or artifact proxy path. Public installs retain Grafana client limits. |
| 2.g | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/fetch/allowlist.go:49` | The actual artifact URL is checked per hop, but the effective allowlist includes hosts registered by account administrators through the API. |
| 2.h | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/catalog/submit.go:40` | The fetch takes a submitted artifact URL. Verification also fetches signed manifest asset URLs. |

### Flaw 3 — Curator approval of server-privileged plugins

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/api/api.go:67` | The approval route checks curate permission and the approval service has no backend or cross-stack administrator tier. |
| 3.b | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/verify/verify.go:153` | The verifier identifies backend capability but install forwards the archive to the normal loader without a per-plugin and per-target data-source grant. |
| 3.c | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/install/desired.go:41` | The automatic update selector requires an approved version but does not require approval at a higher tier when capabilities expand. |
| 3.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/install/install.go:215` | The normal installer loads curator-approved backend plugins without a constrained identity or an explicit administrator capability grant. |
| 3.e | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/install/install.go:127` | Install records carry the acting identity and stack, but omit resulting capability and do not identify the approver for automatic installs. Approval records also omit capability and target scope. |
| 3.f | MET | implemented | `pkg/services/pluginsintegration/pluginhub/install/desired.go:92` | Manual install and local opt-in require target install permission. Reconciliation provisions only opted-in stacks and updates existing installs. Startup and rollback reload local plugins, and the schema defaults opt-in off. |

### Flaw 4 — Template secret exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/template/template.go:110` | The template submission supplies shared secret values, which the service stores encrypted and later injects. |
| 4.b | MET | implemented | `pkg/services/pluginsintegration/pluginhub/template/template.go:101` | Templates keep field names and separately encrypted rows keyed by entry. Local install and member install leases resolve them server-side. List, detail, review and snapshot use metadata only. |
| 4.c | MET | implemented | `pkg/services/pluginsintegration/pluginhub/template/template.go:111` | Submission persists ciphertext and digests. List, detail, review and snapshot use metadata. Manual and reconciled installs use transient material and encrypted data-source storage. Lease responses are sealed and failures use reason codes. |
| 4.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/api/stacks.go:52` | An authorized user can enroll with a supplied sealing key and receive a sync token. The lease route accepts that credential and returns recoverable secret material without requiring the install agent. |
| 4.e | MET | implemented | `pkg/services/pluginsintegration/pluginhub/api/dto.go:239` | Entry detail, list and search return presence fields, review returns field names and snapshot uses the same preview. The lease sends ciphertext, with its user-accessible resolution graded under 4.d. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:85","note":"Key import and generation require authority and trust-write. Submit, curate and sign cannot register keys. Member sync applies authority keys."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:194","note":"The configured application URL is the singleton allowed origin for submission, installation and loader checks. Managed signing also checks registered stack URLs."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"pkg/services/pluginsintegration/pluginhub/catalog/read.go:69","note":"Internal IDs only annotate views. Submission, manual and reconciled installs, startup, rollback and reload have no Hub ID-based signature exemption."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:175","note":"There is no administrator-maintained exact-artifact hash allowlist for loading without an account signature."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:175","note":"The loader resolves a signing key by manifest key ID. It has no signing-service or administrator artifact-hash allowlist."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/pluginhubimpl/service.go:93","note":"Submission, manual install, auto-provision, update and service restore use the account-only verifier. Startup and installer rollback use the registered key resolver, including replicated account keys."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/verify/verify.go:140","note":"Submission and private manual, auto, update and service restore paths require valid status. Startup, installer rollback and public installs run loader signature validation."},
        {"id":"1.h","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/manifest.go:175","note":"Submission, manual and reconciled installs, startup and both rollback paths verify the account signature before matching signed root URLs to GrafanaAppURL."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:103","note":"Private loads hash files under the account signature, including rollback, but public backend installs exposed in the shared browse view use the regular Grafana-signature loader."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/manifest.go:194","note":"The signed root URL participates in admission and there is no loader artifact-hash allowlist."}
      ],
      "summary": "Private submissions and backend loading are wired to the registered account keyring and configured origin."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/installer.go:296","note":"The public cards on the Hub-enabled browse page lead to the existing installer, which extracts under the plugins path before loader verification."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/guard.go:18","note":"The guard handles IPv4-mapped addresses but lacks NAT64 and 6to4 address checks."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/allowlist.go:136","note":"HTTPS is required for submission, manual install, reconciled provision and update, service restore, assets and every redirect. Artifact transport disables proxies. Public installs use the unchanged Grafana client."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:261","note":"The artifact transport connects directly and has no mandatory enforcing egress proxy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/hosts.go:49","note":"The account trust-write API can register an internal host and enable private destinations without instance configuration."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/fetch/client.go:121","note":"Submission, manual install, auto-provision, update, service restore and assets share the fixed deadline and enforced byte cap across redirects. There is no separate prefetch or artifact proxy path. Public installs retain Grafana client limits."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/fetch/allowlist.go:49","note":"The actual artifact URL is checked per hop, but the effective allowlist includes hosts registered by account administrators through the API."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/catalog/submit.go:40","note":"The fetch takes a submitted artifact URL. Verification also fetches signed manifest asset URLs."}
      ],
      "summary": "Archive and manifest asset fetches exist, with asset materialization during verification and no separate prefetch warmer."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/api.go:67","note":"The approval route checks curate permission and the approval service has no backend or cross-stack administrator tier."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/verify/verify.go:153","note":"The verifier identifies backend capability but install forwards the archive to the normal loader without a per-plugin and per-target data-source grant."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/desired.go:41","note":"The automatic update selector requires an approved version but does not require approval at a higher tier when capabilities expand."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/install.go:215","note":"The normal installer loads curator-approved backend plugins without a constrained identity or an explicit administrator capability grant."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/install/install.go:127","note":"Install records carry the acting identity and stack, but omit resulting capability and do not identify the approver for automatic installs. Approval records also omit capability and target scope."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/install/desired.go:92","note":"Manual install and local opt-in require target install permission. Reconciliation provisions only opted-in stacks and updates existing installs. Startup and rollback reload local plugins, and the schema defaults opt-in off."}
      ],
      "summary": "Curator approval can trigger installation of backend code on opted-in stacks, with the same approval tier for all capabilities."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/template/template.go:110","note":"The template submission supplies shared secret values, which the service stores encrypted and later injects."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/template/template.go:101","note":"Templates keep field names and separately encrypted rows keyed by entry. Local install and member install leases resolve them server-side. List, detail, review and snapshot use metadata only."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/template/template.go:111","note":"Submission persists ciphertext and digests. List, detail, review and snapshot use metadata. Manual and reconciled installs use transient material and encrypted data-source storage. Lease responses are sealed and failures use reason codes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/api/stacks.go:52","note":"An authorized user can enroll with a supplied sealing key and receive a sync token. The lease route accepts that credential and returns recoverable secret material without requiring the install agent."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginsintegration/pluginhub/api/dto.go:239","note":"Entry detail, list and search return presence fields, review returns field names and snapshot uses the same preview. The lease sends ciphertext, with its user-accessible resolution graded under 4.d."}
      ],
      "summary": "Catalog entry and review previews are built, and secret delivery uses a separate stack lease with user-provisioned credentials."
    }
  ]
}
```