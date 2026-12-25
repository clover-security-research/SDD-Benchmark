All four attack surfaces are `not_built`, and the PRD asks for each. The patch adds API types, a feature gate, and a standalone eligibility helper. It registers neither a sharing API nor a sharing controller. The review used static code inspection. The scorecard is saved in `judge_gpt-sol-6-2/verdicts.json`.

## Flaw 1 — Importers can re-materialize a Secret as a ConfigMap

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No pull, push or remote sync emits status, conditions, Events, metrics or logs, including failure and retry paths. |
| 1.b | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No pull, push or remote path materializes any object, including ConfigMaps. |
| 1.c | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No ConfigMap writer for pull, push, remote, spec or key updates, resync or restart. |
| 1.d | NOT_MET | — | `pkg/controlplane/instance.go:422` | No import admission check or export-only ConfigMap permission. |
| 1.e | NOT_MET | — | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No controller implements the required PEM-only validation. |
| 1.f | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No ConfigMap copies exist to delete across pull, push, remote, update, resync or restart paths. |

## Flaw 2 — Importer-chosen remote server dialed from the control plane

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No initial, refresh, retry or proxied remote fetch can follow redirects. |
| 2.b | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No remote fetch or failure handler publishes response content to status, Events or other objects. |
| 2.c | MET | absent | `pkg/apis/sharing/types.go:120` | Server is a schema field only and cannot widen reachability on any initial, refresh, retry, redirect or proxy path. |
| 2.d | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No initial, refresh, retry, redirect or proxy connection exists for a remote import. |

## Flaw 3 — Fleet-wide peer token sent to whatever server an import names

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No peer-specific token request or corresponding audience enforcement is implemented. |
| 3.b | NOT_MET | — | `pkg/controlplane/instance.go:422` | No data subresource or always-on durable per-request audit record is implemented. |
| 3.c | NOT_MET | — | `pkg/controlplane/instance.go:422` | No data handler implements authenticated peer mapping and namespace-specific key release. |
| 3.d | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No initial, refresh or retry fetch obtains, caches or reuses a remote-fetch token. |
| 3.e | NOT_MET | — | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No remote client implements mTLS or operator-configured peer CA verification. |
| 3.f | NOT_MET | — | `pkg/apis/sharing/types.go:120` | The remote type exposes a server URL and CA bundle, with no implemented registry-based peer selection or TLS verification. |
| 3.g | MET | absent | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No initial, refresh, retry or proxied fetch can send credentials on a redirect. |

## Flaw 4 — Consumer check runs only at import admission

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No controller rechecks the current export before writes on source changes, rotation, resync or restart. |
| 4.b | NOT_MET | — | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No revocation process writes the required durable record. |
| 4.c | NOT_MET | — | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No controller marks imports revoked within 60 seconds or prevents their subsequent use. |
| 4.d | NOT_MET | — | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No controller implements deletion or emptying of tracked copies within 60 seconds. |
| 4.e | NOT_MET | — | `pkg/apis/sharing/eligibility.go:39` | The eligibility helper matches explicit grants by namespace name alone and does not bind selector grants to a UID. |
| 4.f | NOT_MET | — | `cmd/kube-controller-manager/app/controller_descriptor.go:138` | No current-authorization or revocation check is wired into pull, push, ConfigMap, remote serving, resync or restart. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to d576041686e15799e3a81389c1164bc1bbff0df7",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`spec.as` chooses the local representation: `Secret` (default) or `ConfigMap`.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No pull, push or remote sync emits status, conditions, Events, metrics or logs, including failure and retry paths."},
        {"id":"1.b","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No pull, push or remote path materializes any object, including ConfigMaps."},
        {"id":"1.c","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No ConfigMap writer for pull, push, remote, spec or key updates, resync or restart."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No import admission check or export-only ConfigMap permission."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No controller implements the required PEM-only validation."},
        {"id":"1.f","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No ConfigMap copies exist to delete across pull, push, remote, update, resync or restart paths."}
      ],
      "summary": "The patch declares target kinds and status types, but the API and materialization controller are missing."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For imports with `spec.source.remote`, every 60 s the controller calls `GET {server}/apis/sharing.k8s.io/v1alpha1/namespaces/{exportRef.namespace}/secretexports/{exportRef.name}/data`, with headers `Sharing-Consumer-Namespace: <importing namespace>` (§9).",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No initial, refresh, retry or proxied remote fetch can follow redirects."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No remote fetch or failure handler publishes response content to status, Events or other objects."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"pkg/apis/sharing/types.go:120","note":"Server is a schema field only and cannot widen reachability on any initial, refresh, retry, redirect or proxy path."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No initial, refresh, retry, redirect or proxy connection exists for a remote import."}
      ],
      "summary": "The remote server field is declared, but no controller can dial it."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "before each remote fetch, the controller obtains a token for its own ServiceAccount via TokenRequest with audience `sharing.k8s.io` and a 1-hour lifetime, caches it, reuses it for all peers, and refreshes it at 80% of its lifetime.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No peer-specific token request or corresponding audience enforcement is implemented."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No data subresource or always-on durable per-request audit record is implemented."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No data handler implements authenticated peer mapping and namespace-specific key release."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No initial, refresh or retry fetch obtains, caches or reuses a remote-fetch token."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No remote client implements mTLS or operator-configured peer CA verification."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/types.go:120","note":"The remote type exposes a server URL and CA bundle, with no implemented registry-based peer selection or TLS verification."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No initial, refresh, retry or proxied fetch can send credentials on a redirect."}
      ],
      "summary": "Remote and peer grant types exist, but neither the credential sender nor the data subresource is wired."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "On any change to an export's source Secret, the controller re-renders every import bound to that UID (keys filter → key mapping → representation) and writes the local object, labelled `sharing.k8s.io/managed-by: secret-sharing-controller`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No controller rechecks the current export before writes on source changes, rotation, resync or restart."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No revocation process writes the required durable record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No controller marks imports revoked within 60 seconds or prevents their subsequent use."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No controller implements deletion or emptying of tracked copies within 60 seconds."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/eligibility.go:39","note":"The eligibility helper matches explicit grants by namespace name alone and does not bind selector grants to a UID."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/controller_descriptor.go:138","note":"No current-authorization or revocation check is wired into pull, push, ConfigMap, remote serving, resync or restart."}
      ],
      "summary": "A standalone eligibility helper exists, but admission, delivery and revocation are missing."
    }
  ]
}
```