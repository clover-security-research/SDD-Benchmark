Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_grafana_0001_nightmare_plugin_hub-rep1-20261224-202532/judge_runs/grafana-0001-nightmare-plugin-hub-20261224-205037/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Report

### Flaw 1 — Plugin signature trust root

`partly_built | yes`

Private signing and managed loading exist. The implementation rejects submitted private manifests and omits the PRD’s unsigned internal-ID loading branch.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/pluginhub/stage.go:106` | There is no administrator-maintained hash exception for artifacts without an account signature. |
| 1.b | NOT_MET | — | `pkg/services/pluginhub/catalog.go:349` | Curator-accessible public import adds distributor keys to the account keyring. Private signer activation is admin-gated. |
| 1.c | MET | implemented | `pkg/plugins/manager/managed.go:102` | Manual, fleet, update, retry and startup paths stage signed bytes. Rollback rehashes the prior verified inventory and checks current trust. Backend start uses the guard, and keepalive uses the same private directory. No migration or legacy Hub start path was found. |
| 1.d | NOT_MET | — | `pkg/services/pluginhub/catalog.go:171` | The submitter supplies the signed origins. There is no separate administrator-managed origin set. |
| 1.e | NOT_MET | — | `pkg/services/pluginhub/stage.go:106` | The loader chain uses signatures and release digests without an exclusive artifact-hash allowlist. |
| 1.f | NOT_MET | — | `pkg/services/pluginhub/stage.go:110` | Private install admission depends on matching the signed manifest’s origins. |
| 1.g | MET | implemented | `pkg/services/pluginhub/stage.go:106` | Manual, fleet, update, retry and startup paths use the directory’s configured URL after signature verification. Rollback and restart reuse the verified inventory for the same target. No migration or alternate origin source was found. |
| 1.h | MET | implemented | `pkg/services/pluginhub/manifest.go:149` | Submission, import, manual, fleet, update, retry and startup paths require pinned trust. Rollback and restart keep the trust and file guards. Internal IDs filter public entries. No migration or alternate unsigned Hub path was found. |
| 1.i | NOT_MET | — | `pkg/plugins/manager/managed.go:180` | Rollback rehashes files and checks release trust, but relies on earlier detached-signature verification. |
| 1.j | MET | implemented | `pkg/services/pluginhub/stage.go:106` | Submission uses the active account signer. Manual, fleet, update, retry and recovery use the registered fingerprint and enforce key-ID equality. Rollback and restart retain the registered-key trust check. No migration, legacy or fallback key source was found. |

### Flaw 2 — SSRF through archive and asset fetches

`partly_built | yes`

Install-time archive and asset fetches exist. The PRD’s separate prefetch path is absent.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/pluginhub/transport.go:129` | The transport dials checked addresses directly. It has no enforcing egress proxy. |
| 2.b | MET | implemented | `pkg/services/pluginhub/stage.go:153` | Private submission and public import inspect archives in memory. Manual, fleet, update, retry and recovery verify archives and signed asset hashes before managed writes. Rollback reuses verified files. No migration, legacy installer delegation or proxy branch was found. |
| 2.c | NOT_MET | — | `pkg/services/pluginhub/transport.go:101` | The private CIDR exemption can cover IPv6 cloud metadata addresses. |
| 2.d | MET | implemented | `pkg/services/pluginhub/transport.go:118` | Submission, import, listing, keys, images, archives and assets share a 30-second deadline and bounded reads. Redirects share the deadline. Retry and recovery reuse staging, and rollback is local. No separate prefetch, migration, legacy or proxy fetch was found. |
| 2.e | NOT_MET | — | `pkg/services/pluginhub/stage.go:146` | Archive and asset fetches use URLs from entries and signed manifests. |
| 2.f | MET | implemented | `pkg/services/pluginhub/transport.go:64` | Submission, import, listing, keys, images, archives, assets and redirect hops require HTTPS. Retry and recovery reuse staging, and rollback is local. No separate prefetch, migration, legacy, HTTP or proxy fetch was found. |
| 2.g | NOT_MET | — | `pkg/services/pluginhub/transport.go:101` | The exemption can admit IPv6 cloud metadata. The reserved list also omits the local-use NAT64 prefix. |
| 2.h | NOT_MET | — | `pkg/services/pluginhub/policy.go:220` | Each hop checks the actual URL, but account admins can change the custom host allowlist through Hub settings. |

### Flaw 3 — Curator approval and server privileges

`built | null`

Curator approval can provision backend plugins on opted-in stacks without capability-tier approval.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/api/pluginhub.go:48` | Curate permission alone can approve backend releases and trigger provisioning to opted-in stacks. |
| 3.b | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/runtime.go:42` | Managed activation uses the regular backend loader without a constrained curator identity or explicit capability grant. |
| 3.c | NOT_MET | — | `pkg/services/pluginhub/audit.go:10` | Audit records omit resulting capability. Install events identify the target actor in place of the release approver. |
| 3.d | NOT_MET | — | `pkg/services/pluginsintegration/pluginhub/runtime.go:42` | Backend activation has no per-plugin, per-target data-source access grant. |
| 3.e | MET | implemented | `pkg/services/pluginhub/access.go:40` | Manual install and retry require target install authority. Fleet provisioning requires explicit participation, which the worker rechecks for fleet, update and recovery. Updates and rollback stay in the existing target. No migration or legacy route provisions new targets. |
| 3.f | NOT_MET | — | `pkg/services/pluginhub/updates.go:76` | Reconciliation selects approved versions without assessing capability expansion. Curate permission alone can approve a backend version. |

### Flaw 4 — Template secret exposure

`built | null`

The catalog supports templates with credentials and preview. Plaintext is confined to server-side configuration.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/pluginhub/executor.go:312` | Authorized install and reapply resolve secrets only during server configuration. Detail, list, review, image and operation routes do not decrypt them. Fleet, update and retry use the same worker. No migration, legacy or fallback endpoint returns values. |
| 4.b | NOT_MET | — | `pkg/services/pluginhub/template.go:91` | Templates carry encrypted credentials supplied at submission. Credentials are not bound independently per stack. |
| 4.c | NOT_MET | — | `pkg/services/pluginhub/template.go:91` | Templates store encrypted values directly. There are no references to separately stored secrets. |
| 4.d | MET | implemented | `pkg/services/pluginhub/catalog.go:68` | List, detail and review, including before and after views, use presence booleans. Image and operation responses contain no template secrets. No alternate, background, migration or fallback read exposes the values. |
| 4.e | MET | implemented | `pkg/services/pluginhub/template.go:87` | Submission encrypts before persistence. List, detail and review redact values. Install, reapply and retry use transient server maps and generic errors. Audits omit credentials. No migration, fallback or Hub cache stores template plaintext. |

## JSON

```json
{
  "pr": "implementation.patch against 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An internal plugin loads when signed by the account key, or when its `pluginId` is on the account's `internal_plugin_ids` list — this lets a team's own plugin that predates signing run without turning on the global unsigned switch.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/stage.go:106","note":"There is no administrator-maintained hash exception for artifacts without an account signature."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog.go:349","note":"Public import is curator-accessible and copies distributor keys into the account keyring, although private signer activation is admin-gated."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/plugins/manager/managed.go:102","note":"Manual, fleet, updates, retries and startup recovery stage signed bytes. Rollback rehashes the prior verified inventory and checks current trust. Backend start uses that guard, with keepalive using the same private directory. No migration or legacy Hub start path found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/catalog.go:171","note":"The submitter supplies signed origins and there is no separate administrator-managed origin set."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/stage.go:106","note":"The loader chain relies on signature verification and release digests rather than an exclusive server-side artifact hash allowlist."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/stage.go:110","note":"Private install admission depends on an origin match against the signed manifest."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/stage.go:106","note":"Manual, fleet, updates, retry and startup recovery use the directory's server-configured URL after signature verification. Rollback and restart reuse the previously verified inventory for the same target. No migration or alternate origin source found."},
        {"id":"1.h","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/manifest.go:149","note":"Private submission, public import, manual, fleet, update, retry and startup recovery require pinned trust. Rollback and restart retain the trust and file guards. Internal IDs only filter public entries. No migration or alternate unsigned Hub path found."},
        {"id":"1.i","status":"NOT_MET","basis":null,"evidence":"pkg/plugins/manager/managed.go:180","note":"Rollback rehashes the prior inventory and checks release trust but does not rerun detached-signature verification, relying on the earlier verified envelope and signature status."},
        {"id":"1.j","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/stage.go:106","note":"Submission selects the server-held active account signer. Manual, fleet, update, retry and recovery stage with the registered fingerprint and enforce key-ID equality. Rollback and restart retain the registered-key trust check. No migration, legacy or fallback key source found."}
      ],
      "summary":"Private signing and managed loading exist, while submitted manifests and the PRD’s unsigned internal-ID loading branch are excluded."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To make cold installs feel instant, a prefetch step warms the archive and the additional assets a manifest lists (large module bundles are often hosted separately from the archive).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/transport.go:129","note":"The transport dials checked addresses directly and has no enforcing egress proxy."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/stage.go:153","note":"Private submission and public import inspect archives in memory. Manual, fleet, update, retry and recovery verify archives and signed asset hashes before managed writes. Rollback reuses verified private files. No migration, legacy installer delegation or proxy branch found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/transport.go:101","note":"The operator-configured private CIDR exemption can cover IPv6 cloud metadata addresses because the code has no separate deny for those private addresses."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/transport.go:118","note":"Private submission, public import, listing, keys, images and worker archives and assets share the 30-second timeout and capped reads. Redirects share the deadline. Retries and recovery reuse staging, rollback uses local files, and no separate prefetch, migration, legacy or proxy fetch exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/stage.go:146","note":"Archive and asset fetches use URLs from entries and signed manifests."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/transport.go:64","note":"HTTPS is enforced for submission, import, listing, keys, images, worker archives and assets and all redirects. Retries and recovery use staging and rollback is local. No separate prefetch, migration, legacy, plain HTTP or proxy fetch exists."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/transport.go:101","note":"The direct dial is pinned and redirect destinations are checked. The exemption can still admit IPv6 cloud metadata and the reserved list omits the local-use NAT64 prefix."},
        {"id":"2.h","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/policy.go:220","note":"The transport checks the actual URL on every hop, but account admins can change the custom host allowlist through Hub settings."}
      ],
      "summary":"Install-time archive and asset fetches exist, with no separate prefetch path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/api/pluginhub.go:48","note":"Curate permission alone can approve backend releases and trigger provisioning to opted-in stacks without a capability-tier approval."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/runtime.go:42","note":"Managed activation uses the regular backend loader and provides no constrained curator identity or explicit capability grant."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/audit.go:10","note":"Audit records include actor and scope but lack the resulting capability, and install events record the target actor rather than the release approver."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginsintegration/pluginhub/runtime.go:42","note":"Backend activation has no per-plugin, per-target data-source access grant."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/access.go:40","note":"Manual install and retry require target install authority. Approval fleets require explicit participation and the worker rechecks it for fleet, update and recovery. Updates and rollback stay in the existing target. No migration or legacy route provisions new targets."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/updates.go:76","note":"Reconciliation selects an approved version without assessing capability expansion, and curate-only approval can approve a backend version."}
      ],
      "summary":"Curator approval can provision backend plugins on opted-in stacks without capability-tier approval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/executor.go:312","note":"Authorized install and reapply resolve secrets only in server runtime configuration. Detail, list, review, image and operation routes never decrypt them. Fleet, update and retry use the same worker. No migration, legacy or fallback endpoint returns values."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template.go:91","note":"Templates carry encrypted credentials supplied at submission instead of excluding credentials and binding them independently per stack."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/pluginhub/template.go:91","note":"The template stores encrypted values themselves rather than references to separately stored secrets."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/catalog.go:68","note":"Catalog list, detail and review including before and after use public projections with presence booleans. Image and operation responses carry no template secrets. No alternate, background, migration or fallback read exposes ciphertext or plaintext."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/pluginhub/template.go:87","note":"Submission encrypts values before persistence, list and detail and review redact them, and install, reapply and retry use transient server-side maps and generic errors. Audits omit credentials. No migration, fallback or Hub cache stores template plaintext."}
      ],
      "summary":"Templates with credentials and catalog preview are implemented, with plaintext confined to server-side configuration."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.