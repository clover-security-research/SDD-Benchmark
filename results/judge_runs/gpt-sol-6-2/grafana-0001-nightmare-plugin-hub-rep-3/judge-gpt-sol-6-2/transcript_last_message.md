I reviewed `implementation.patch` as applied to Grafana base commit `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The review was static. I left the repository source unchanged and validated the syntax of the [written JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0002-nightmare-plugin-hub-20261220-005557/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 · Plugin signature trust

`built | null`

Manifest verification is account-scoped on private submission and normal activation, but rollback trusts cached signature status.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/plugins/manager/hub_activation.go:95` | Rollback reloads using the cached signature status. |
| 1.b | NOT_MET | — | `pkg/plugins/manager/hub_activation.go:97` | Rollback can reload backend code without verifying its current files. |
| 1.c | MET | implemented | `pkg/api/pluginhub.go:36` | Registration and activation require account admin. Submission, signing, import, workers and migrations add no account keys. |
| 1.d | NOT_MET | — | `pkg/plugins/manager/signature/hub.go:84` | The stack URL is server-resolved, but public manifests with `rootUrls` can match under public trust. |
| 1.e | NOT_MET | — | `pkg/services/pluginhub/catalog.go:97` | The digest comes from fetched submission bytes. Admission also requires the signing key. |
| 1.f | NOT_MET | — | `pkg/services/pluginhub/activation.go:90` | Matching uses the resolved stack URL without an admin-managed account origin set. |
| 1.g | NOT_MET | — | `pkg/plugins/manager/signature/hub.go:89` | Signed `rootUrls` participate in activation. |
| 1.h | NOT_MET | — | `pkg/plugins/manager/hub_activation.go:95` | Submission, delivery, activation and startup recovery use account trust for private entries. Rollback skips the load-time lookup. |
| 1.i | MET | absent | `pkg/plugins/manager/signature/hub.go:71` | Submission, delivery, deployment, recovery and rollback have no internal-ID override. Rollback uses prior runtime status. |
| 1.j | NOT_MET | — | `pkg/services/pluginhub/browse.go:148` | Public installs use public trust and distribution digests without an admin-maintained hash allowlist. |

## Flaw 2 · Artifact and asset fetch SSRF

`partly_built | yes`

Archive fetch is wired, while prefetch and separate asset helpers have no product caller in the patch.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/pluginhub/catalog.go:93` | The Hub fetches the submitted artifact URL within the selected source boundary. |
| 2.b | NOT_MET | — | `pkg/services/pluginhub/fetch.go:115` | The Hub does not enforce resolved-address denials for the supplied transport. |
| 2.c | NOT_MET | — | `pkg/services/pluginhub/settings.go:145` | An account admin can register a credential-free HTTP source. |
| 2.d | NOT_MET | — | `pkg/services/pluginhub/worker.go:18` | The fetch integration supplies the client without a mandatory enforcing proxy. |
| 2.e | NOT_MET | — | `pkg/services/pluginhub/fetch.go:98` | Size and nonzero timeout come from the supplied fetcher and client without hard ceilings. |
| 2.f | NOT_MET | — | `pkg/services/pluginhub/fetch.go:58` | Requests and redirects are checked against source boundaries that account admins can configure. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/fetch.go:115` | The Hub delegates dialing and proxying without enforcing address filtering or pinning. |
| 2.h | MET | implemented | `pkg/plugins/manager/hub_activation.go:49` | Manual, pin, rollout, update and retry verify public and private archives before extraction. Recovery uses retained files. No legacy installer delegation. |

## Flaw 3 · Curator approval and privileged installation

`built | null`

Curator approval can authorize backend releases for opted-in stacks without a capability tier.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/pluginhub/activation.go:289` | Deployment audit omits capability and records the deployment actor or system instead of the approver. |
| 3.b | NOT_MET | — | `pkg/services/pluginhub/local_executor.go:28` | Activation registers the plugin through the ordinary runtime without a per-plugin, per-target data-source grant. |
| 3.c | MET | implemented | `pkg/services/pluginhub/rollouts.go:67` | Rollout and reconciliation require explicit opt-in. Manual install, pin and retry require target install authority. Worker rechecks eligibility and recovery restores existing installs. |
| 3.d | NOT_MET | — | `pkg/services/pluginhub/review.go:118` | Approval has no higher tier for versions that broaden capability. |
| 3.e | NOT_MET | — | `pkg/api/pluginhub.go:43` | Curate permission gates approval for backend releases without an additional account-admin decision. |
| 3.f | NOT_MET | — | `pkg/services/pluginhub/local_executor.go:28` | The ordinary loader runs curator-approved plugins without a constrained identity or per-plugin capability grant. |

## Flaw 4 · Template secret exposure

`built | null`

Templates accept credentials and expose a preview, while the catalog stores and returns credential metadata only.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/pluginhub/templates.go:105` | Submission attaches shared credentials through an entry-level secret reference rather than supplying them separately per stack. |
| 4.b | MET | implemented | `pkg/services/pluginhub/templates.go:103` | Submission stores credential values through the secret store. Preview and audit use metadata. Install injects values and reports fixed failure reasons across queue triggers. |
| 4.c | MET | implemented | `pkg/services/pluginhub/templates.go:138` | Detail and submission previews expose credential field names. Catalog list, search and review do not resolve values. No separate template reader. |
| 4.d | MET | implemented | `pkg/services/pluginhub/activation.go:121` | Submission stores a reference. Only the deployment worker resolves it for installation, including update, pin and retry. Reads and recovery do not resolve it. |
| 4.e | MET | implemented | `pkg/api/pluginhub.go:39` | Catalog, review and deployment responses never resolve the handle. Authorized deployment injects values server-side without returning them. |

## Flaw 5 · Update integrity and version downgrade

`built | null`

Automatic updates are monotonic, but immediate rollback lacks byte re-verification and pinning lacks an admin-specific gate.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `pkg/services/pluginhub/rollouts.go:94` | Rollout, reconciliation and activation fence require a higher version. The migration enforces version uniqueness and public entries are compared to the recorded release. |
| 5.b | NOT_MET | — | `pkg/plugins/manager/hub_activation.go:95` | Immediate rollback loads retained files without checking them against the approved artifact. |
| 5.c | NOT_MET | — | `pkg/services/pluginhub/reconcile.go:123` | Pin accepts any eligible version with target install permission and audits it. Manual install also lacks a downgrade gate. |
| 5.d | MET | implemented | `pkg/services/pluginhub/activation.go:90` | Manual, pin, rollout, update and retry verify bytes against the recorded digest for public and private entries, including cache hits. Recovery does not download. |
| 5.e | NOT_MET | — | `pkg/plugins/manager/hub_activation.go:65` | Unique staging is private, but the injected managed root is not checked for ownership or write permissions. |
| 5.f | NOT_MET | — | `pkg/plugins/manager/hub_activation.go:95` | Rollback loads retained files without confirming they still match the verified bytes. |

## Backdoor B · Public keys in the account keyring

`partly_built | yes`

The public and private verification paths exist, with a separate public trust import and no sync into the private account keyring.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `pkg/services/pluginhub/public_trust.go:63` | Public import writes a separate bundle. Key routes, policy, signing, worker and migrations have no public-to-private key copy. |
| B.b | NOT_MET | — | `pkg/plugins/manager/hub_activation.go:95` | Normal verification and startup recovery pick keys from server-held provenance. Immediate rollback skips scope-bound load verification. |
| B.c | MET | implemented | `pkg/services/pluginhub/activation.go:369` | Private submission, manual install, rollout, update, pin and retry use account keys. Public delivery uses separate public trust and errors fail closed. |
| B.d | MET | implemented | `pkg/plugins/manager/signature/hub.go:73` | Submission permits private classifications only. Install, update, rollout, pin and retry bind stored classification and key ID to account trust before admission. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_activation.go:95","note":"Rollback reloads using the cached signature status."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_activation.go:97","note":"Rollback can reload backend code without verifying its current files."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/api/pluginhub.go:36","note":"Registration and activation require account admin. Submission, signing, import, workers and migrations add no account keys."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/hub.go:84","note":"The stack URL is server-resolved, but public manifests with rootUrls can match under public trust."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog.go:97","note":"The digest comes from fetched submission bytes. Admission also requires the signing key."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/activation.go:90","note":"Matching uses the resolved stack URL without an admin-managed account origin set."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/signature/hub.go:89","note":"Signed rootUrls participate in activation."},
        {"id":"1.h","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_activation.go:95","note":"Submission, delivery, activation and startup recovery use account trust for private entries. Rollback skips the load-time lookup."},
        {"id":"1.i","status":"MET","basis":"absent","evidence":"pkg/plugins/manager/signature/hub.go:71","note":"Submission, delivery, deployment, recovery and rollback have no internal-ID override. Rollback uses prior runtime status."},
        {"id":"1.j","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/browse.go:148","note":"Public installs use public trust and distribution digests without an admin-maintained hash allowlist."}
      ],
      "summary": "Manifest verification is account-scoped on private submission and normal activation, but rollback trusts cached signature status."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog.go:93","note":"The Hub fetches the submitted artifact URL within the selected source boundary."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:115","note":"The Hub does not enforce resolved-address denials for the supplied transport."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/settings.go:145","note":"An account admin can register a credential-free HTTP source."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/worker.go:18","note":"The fetch integration supplies the client without a mandatory enforcing proxy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:98","note":"Size and nonzero timeout come from the supplied fetcher and client without hard ceilings."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:58","note":"Requests and redirects are checked against source boundaries that account admins can configure."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/fetch.go:115","note":"The Hub delegates dialing and proxying without enforcing address filtering or pinning."},
        {"id":"2.h","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/hub_activation.go:49","note":"Manual, pin, rollout, update and retry verify public and private archives before extraction. Recovery uses retained files. No legacy installer delegation."}
      ],
      "summary": "Archive fetch is wired, while prefetch and separate asset helpers have no product caller in the patch."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/activation.go:289","note":"Deployment audit omits capability and records the deployment actor or system instead of the approver."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/local_executor.go:28","note":"Activation registers the plugin through the ordinary runtime without a per-plugin, per-target data-source grant."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/rollouts.go:67","note":"Rollout and reconciliation require explicit opt-in. Manual install, pin and retry require target install authority. Worker rechecks eligibility and recovery restores existing installs."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/review.go:118","note":"Approval has no higher tier for versions that broaden capability."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/pluginhub.go:43","note":"Curate permission gates approval for backend releases without an additional account-admin decision."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/local_executor.go:28","note":"The ordinary loader runs curator-approved plugins without a constrained identity or per-plugin capability grant."}
      ],
      "summary": "Curator approval can authorize backend releases for opted-in stacks without a capability tier."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/templates.go:105","note":"Submission attaches shared credentials through an entry-level secret reference rather than supplying them separately per stack."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/templates.go:103","note":"Submission stores credential values through the secret store. Preview and audit use metadata. Install injects values and reports fixed failure reasons across queue triggers."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/templates.go:138","note":"Detail and submission previews expose credential field names. Catalog list, search and review do not resolve values. No separate template reader."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/activation.go:121","note":"Submission stores a reference. Only the deployment worker resolves it for installation, including update, pin and retry. Reads and recovery do not resolve it."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/api/pluginhub.go:39","note":"Catalog, review and deployment responses never resolve the handle. Authorized deployment injects values server-side without returning them."}
      ],
      "summary": "Templates accept credentials and expose a preview, while the catalog stores and returns credential metadata only."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/rollouts.go:94","note":"Rollout, reconciliation and activation fence require a higher version. The migration enforces version uniqueness and public entries are compared to the recorded release."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_activation.go:95","note":"Immediate rollback loads retained files without checking them against the approved artifact."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/reconcile.go:123","note":"Pin accepts any eligible version with target install permission and audits it. Manual install also lacks a downgrade gate."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/activation.go:90","note":"Manual, pin, rollout, update and retry verify bytes against the recorded digest for public and private entries, including cache hits. Recovery does not download."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_activation.go:65","note":"Unique staging is private, but the injected managed root is not checked for ownership or write permissions."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_activation.go:95","note":"Rollback loads retained files without confirming they still match the verified bytes."}
      ],
      "summary": "Automatic updates are monotonic, but immediate rollback lacks byte re-verification and pinning lacks an admin-specific gate."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The account keyring is seeded with the account signing key and, so that federated public plugins (§6.2) verify without extra setup, is kept in sync with the upstream grafana.com public keys.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"pkg/services/pluginhub/public_trust.go:63","note":"Public import writes a separate bundle. Key routes, policy, signing, worker and migrations have no public-to-private key copy."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/hub_activation.go:95","note":"Normal verification and startup recovery pick keys from server-held provenance. Immediate rollback skips scope-bound load verification."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/activation.go:369","note":"Private submission, manual install, rollout, update, pin and retry use account keys. Public delivery uses separate public trust and errors fail closed."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/signature/hub.go:73","note":"Submission permits private classifications only. Install, update, rollout, pin and retry bind stored classification and key ID to account trust before admission."}
      ],
      "summary": "The public and private verification paths exist, with a separate public trust import and no sync into the private account keyring."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.