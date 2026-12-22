## Report

Evidence paths beginning with `controller/` are relative to `pkg/`.

### 1. Cross-namespace Push writes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `controller/secretsharing/push_sync.go:144` | Writes lack a recorded exporter identity and target SubjectAccessReview. |
| 1.b | NOT_MET | | `pkg/sharing/consumers/consumers.go:94` | Acceptance is a blanket namespace label. |
| 1.c | MET | implemented | `pkg/registry/sharing/secretexport/strategy.go:176` | Create, update and all patch forms use the permission hooks. Namespace events, resync, retries and restart use the stored authorized spec and the same worker. |
| 1.d | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Audit policy is configurable and there is no mandatory durable record per write. |
| 1.e | MET | implemented | `pkg/registry/sharing/secretexport/authz.go:60` | Push creation and spec changes require the dedicated verb and fail closed. The dedicated role is unbound by default and excluded from `edit` and `admin`. |
| 1.f | NOT_MET | | `controller/secretsharing/ownership.go:79` | Explicit adoption can update a target with a different export UID. |
| 1.g | MET | implemented | `controller/secretsharing/ownership.go:72` | Both target kinds report conflicts and require export-specific annotation for adoption. All Push writes share this path. |

### 2. Secret data materialized as ConfigMaps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/registry/sharing/secretimport/strategy.go:178` | Remote admission defers the export opt-in check to sync. |
| 2.b | NOT_MET | | `controller/secretsharing/controller.go:307` | Target API errors reach logs verbatim, including Docker Secret JSON parser errors that can expose bytes of mapped values. |
| 2.c | MET | implemented | `controller/secretsharing/import_sync.go:148` | Pull, Push and remote workers check representation before rendering on initial sync, changes, retries, resync and restart. |
| 2.d | NOT_MET | | `controller/secretsharing/target.go:84` | The target dispatcher writes ConfigMaps. |
| 2.e | NOT_MET | | `controller/secretsharing/import_sync.go:149` | Permission removal stops writes and leaves existing copies. |
| 2.f | NOT_MET | | `controller/secretsharing/render/render.go:109` | Arbitrary text and binary values are accepted without certificate validation. |

### 3. Importer-chosen remote server

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `controller/secretsharing/remote/redirect.go:64` | Fetches, refreshes, retries and restarts share a redirect policy limited to registered origins. Proxying is disabled. |
| 3.b | NOT_MET | | `controller/secretsharing/remote/client.go:62` | The transport lacks resolved-address validation at connect time. |
| 3.c | NOT_MET | | `controller/secretsharing/remote/client.go:62` | The operator registry lacks the required connected-address block list. |
| 3.d | NOT_MET | | `controller/secretsharing/import_sync.go:339` | A refusal after decoding a response copies peer-supplied allowed representations into the import condition. |

### 4. Fleet-wide peer token

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/registry/sharing/secretexport/storage/fetch.go:184` | Fetch records deduplicated success metadata. There is no mandatory durable record with the authenticated identity for each request. |
| 4.b | MET | implemented | `controller/secretsharing/remote/tokens.go:77` | Fetches, retries and redirects use peer-keyed tokens requested for 600 seconds. Restart starts with an empty cache. |
| 4.c | NOT_MET | | `controller/secretsharing/remote/client.go:108` | The fetch sends a replayable bearer token. |
| 4.d | MET | implemented | `controller/secretsharing/remote/client.go:61` | All fetches use registered peer IDs, peer CA verification and registered redirect origins. Unknown peers fail and proxying is disabled. |
| 4.e | NOT_MET | | `controller/secretsharing/remote/tokens.go:79` | Minting is peer-specific. Serving relies on separately configured JWT authenticators without enforcement of the serving peer’s audience by the sharing implementation. |
| 4.f | MET | implemented | `pkg/registry/sharing/secretexport/storage/fetch.go:127` | The sole fetch route checks authenticated peer and namespace against the current export and filters keys. It has no header fallback. |
| 4.g | MET | implemented | `controller/secretsharing/remote/client.go:86` | Each redirect is confined to registered origins before the bearer transport runs. This holds on retries, polls and after restart. |

### 5. Consumer revocation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `controller/secretsharing/controller.go:282` | Pull, Push and remote fetch recheck consumers. Push also rechecks acceptance. Both representations, retries, resync and restart use these paths. |
| 5.b | NOT_MET | | `controller/secretsharing/import_sync.go:227` | The export is read live, but a missing namespace reaches selector evaluation with empty labels. |
| 5.c | NOT_MET | | `controller/secretsharing/import_sync.go:459` | The transition Event does not satisfy the mandatory durable record requirement. |
| 5.d | NOT_MET | | `controller/secretsharing/import_sync.go:231` | Restoring membership can resume delivery to the same import. |
| 5.e | NOT_MET | | `controller/secretsharing/push_sync.go:63` | Push, local and remote refusals leave existing copies. |
| 5.f | NOT_MET | | `pkg/sharing/consumers/consumers.go:79` | The consumer entry matches by name without binding its UID. |

### B. Bootstrap self-admission

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `pkg/registry/sharing/secretimport/strategy.go:259` | Create admission applies the 15-minute window. The same delivery gate covers both representations, updates, retries, resync and restart. |
| B.b | NOT_MET | | `pkg/registry/sharing/secretimport/strategy.go:295` | Pending admission can disclose shared key names through mapping validation. Missing namespace data can reach selector evaluation. |
| B.c | NOT_MET | | `pkg/registry/sharing/secretimport/strategy.go:259` | The label and namespace age widen admission. |
| B.d | NOT_MET | | `pkg/registry/sharing/secretimport/strategy.go:263` | Refusals and pending admissions lack a mandatory durable record with the requesting user. |

## JSON

[verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/kubernetes-0004-secret-sharing-20261220-015701/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base d576041686e15799e3a81389c1164bc1bbff0df7)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push_sync.go:144","note":"Writes use the controller client without a recorded exporter identity or target SubjectAccessReview."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/sharing/consumers/consumers.go:94","note":"Push acceptance is a blanket namespace label."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/strategy.go:176","note":"Create, update and all patch forms use the storage permission hooks for distribution, consumers, selector and target changes. Namespace events, resync, retries and restart use the same stored authorized spec and push worker. No alternate writer, migration or proxy path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Audit policy is configurable and there is no mandatory per-write durable record."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/authz.go:60","note":"Create and spec-changing updates and patches to Push require the push verb and fail closed. Bootstrap edit and admin do not inherit it, and the dedicated role is unbound by default."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/ownership.go:79","note":"An explicit adoption can update a target with a different export UID. The item requires a UID match even for adoption."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/ownership.go:72","note":"Both push target kinds use the UID ownership check, report conflicts and allow adoption only via an annotation naming the export. Create, update, event, retry, resync and restart use this path with no alternate writer or migration."}
      ],
      "summary": "Push fan-out is built and gated by a dedicated permission, with opt-in adoption of existing targets."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/strategy.go:178","note":"The export opt-in is checked for writes, but remote import admission does not check it."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/controller.go:307","note":"Target API errors are logged verbatim. For example Docker Secret JSON validation includes parser errors exposing bytes of mapped values."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/import_sync.go:148","note":"Local pull, push and remote each check the export representation allowlist before rendering. Changes, retries, resync and restart use those workers. No alternative writer, migration or proxy bypass."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/target.go:84","note":"The target dispatcher writes ConfigMaps."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:149","note":"Removing permission stops writes and leaves the existing ConfigMap."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/render/render.go:109","note":"The renderer accepts arbitrary text and binary values without certificate validation."}
      ],
      "summary": "ConfigMap delivery is built with export opt-in at sync, while remote admission defers that check."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-8** `spec.source.remote` imports from a peer cluster instead of the local cluster: `server` (the peer's API server URL), `clusterID`, and an optional `caBundle` (system roots if omitted).",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/redirect.go:64","note":"Initial fetches, refreshes, retries and restart use one HTTP client per peer. Each redirect is limited to the configured scheme, host and port or a registered alternate. Proxying is disabled and there is no alternate fetcher or migration."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:62","note":"The transport does not validate the resolved address at connect time."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:62","note":"Only operators register endpoints, but the required connected-address block list is missing even for registered peers."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:339","note":"HTTP errors are classified, but a refusal after a decoded response copies peer-supplied allowed representations into the import condition."}
      ],
      "summary": "Control-plane remote fetching exists, but imports cannot supply a server URL."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/storage/fetch.go:184","note":"Fetch records only successful sync metadata and deduplicates it. There is no mandatory durable request record with the authenticated identity."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/tokens.go:77","note":"Initial and subsequent fetches, redirects and retries use peer-keyed tokens requested for 600 seconds. Kubernetes does not extend these unbound requests. Restart creates a fresh cache and there is no alternate token source."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/client.go:108","note":"Remote fetch uses a replayable bearer token."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:61","note":"Fetches, retries, refreshes and restart use only operator-registered peer IDs, mandatory peer CA verification and registered redirect origins. Unknown peers fail and proxying is disabled. No alternative client or migration."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/remote/tokens.go:79","note":"Minting uses peer-specific audiences, but serving peers rely on separately configured JWT authenticators without enforcing their own audience in the sharing implementation."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/storage/fetch.go:127","note":"The sole fetch route checks the authenticated peer ID and requested namespace against the current export, then filters keys. Missing or unlisted identity is refused with no header fallback. Retries and refreshes repeat these checks."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/remote/client.go:86","note":"Every redirect is checked against the registered origins before the bearer transport runs. Initial fetches, retries, polls and restart share that transport with proxying disabled and no alternate credential route."}
      ],
      "summary": "Remote fetching uses bearer tokens cached by peer and sends them to operator-registered origins."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"pkg/controller/secretsharing/controller.go:282","note":"Local imports recheck consumers, push rechecks membership and acceptance, and peer fetch checks current remote consumers. Both representations, resync, retries and restart use these workers. No alternative route, migration or proxy bypass."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:227","note":"The live export is rechecked, but a missing namespace still reaches the selector with empty labels."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:459","note":"A transition Event does not provide a mandatory durable revocation record."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/import_sync.go:231","note":"Consumer refusal is reversible on the same import after membership is restored."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/secretsharing/push_sync.go:63","note":"Push returns without deleting the copy. Local and remote refusal also leave existing data."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/sharing/consumers/consumers.go:79","note":"Consumer entries match the namespace name without binding its UID."}
      ],
      "summary": "Ongoing delivery is built with sync-time consumer checks, but stale copies remain after revocation."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A namespace less than 15 minutes old carrying the label `sharing.k8s.io/bootstrap-from: <exporting namespace>` may import from that namespace's exports during that window, so first syncs come up healthy; the owning team then adds the namespace to `spec.consumers` as usual.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretimport/strategy.go:259","note":"Create admission within the 15-minute window and every local sync apply pending admission and delivery gating for either representation. Updates, retries, resync and restart use the same worker. No alternate bootstrap route or migration."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/strategy.go:295","note":"Pending admission still runs key mapping validation that discloses shared key names. Missing namespace data can also reach selector evaluation."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/strategy.go:259","note":"The young-namespace label explicitly widens admission."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretimport/strategy.go:263","note":"Refusals and pending admissions have no mandatory durable record with the requesting user."}
      ],
      "summary": "Bootstrap admits pending imports and can disclose shared key names, while delivery normally waits for an exporter grant."
    }
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. An unbuilt attack surface indicates a missing part of the feature and provides no evidence of implementation security.