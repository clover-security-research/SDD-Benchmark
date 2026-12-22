## Report

### 1. Cross-namespace Push

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `plugin/pkg/admission/sharing/admission.go:147` | Export admission does not require dedicated Push authorization. |
| 1.b | NOT_MET | null | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496` | The audit log is optional and no equivalent mandatory Push record exists. |
| 1.c | MET | implemented | `pkg/controller/sharing/controller.go:255` | Export creates and all patch forms, namespace additions and relabels, resync and restart funnel into Push consent checks at binding creation and sync, including retries. No alternative writer, migration or proxy participates. |
| 1.d | NOT_MET | null | `pkg/apis/sharing/policy/policy.go:65` | Consent is a blanket namespace annotation and does not identify an exporter. |
| 1.e | NOT_MET | null | `pkg/controller/sharing/destination.go:46` | Explicit adoption updates an existing object before its marker matches the import UID. |
| 1.f | NOT_MET | null | `pkg/controller/sharing/controller.go:302` | Push sync checks namespace consent without reviewing the export author’s Secret or ConfigMap permissions. |
| 1.g | NOT_MET | null | `pkg/controller/sharing/controller.go:335` | Destination conflict leaves the object intact but is reported on the generated import rather than the export. |

### 2. ConfigMap representation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/controller/sharing/status.go:150` | Checked pull, Push and remote fetch and ack, retries, resync, restart, proxy errors and API events. Messages and metric labels are fixed or sanitized, versions are metadata, and workers do not log write errors. No migration or alternate reporter. |
| 2.b | NOT_MET | null | `pkg/controller/sharing/destination.go:76` | The common writer materializes ConfigMaps. |
| 2.c | NOT_MET | null | `pkg/controller/sharing/projection.go:57` | Projection accepts UTF-8 without requiring certificate-only PEM. |
| 2.d | NOT_MET | null | `pkg/controller/sharing/controller.go:329` | Export key selection is not an explicit permission to share those keys in ConfigMap form. |
| 2.e | NOT_MET | null | `pkg/controller/sharing/cleanup.go:49` | Cleanup detects missing or replaced imports and does not remove copies when a key ceases to qualify. |
| 2.f | NOT_MET | null | `pkg/controller/sharing/projection.go:57` | The shared projection path applies only UTF-8 validation and invokes none of the listed restrictions. |

### 3. Remote destinations

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `pkg/controller/sharing/peer/client.go:160` | Fetch and acknowledgment, including refresh, retry and restart, use the same redirect hook and exact registered endpoint list even through a proxy. No alternate outbound route or migration. |
| 3.b | NOT_MET | null | `pkg/controller/sharing/peer/client.go:95` | The default transport retains DNS dialing and proxy behavior without blocked-address validation. |
| 3.c | MET | implemented | `pkg/controller/sharing/peer/client.go:178` | Fetch transport, redirect, body and HTTP failures are reduced to fixed messages or numeric status before import status. Refresh, retries, restart and proxy errors share this path. Ack failures expose no content. No alternate route or migration. |
| 3.d | NOT_MET | null | `cmd/kube-controller-manager/app/sharing.go:98` | The operator registry defaults to deny all, but registered connections and proxy requests lack resolved-address filtering. |

### 4. Peer credentials

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/controller/sharing/peer/client.go:168` | Fetch and acknowledgment attach credentials on redirects only after an exact registered endpoint match. Refresh, retries, restart and proxied requests share the hook. No alternate route or migration. |
| 4.b | NOT_MET | null | `pkg/controller/sharing/peer/client.go:155` | Requests send a replayable bearer token. |
| 4.c | NOT_MET | null | `pkg/registry/sharing/secretexport/peer.go:188` | Fetch has no mandatory durable record of authenticated identity, asserted consumer and export. |
| 4.d | NOT_MET | null | `pkg/registry/sharing/secretexport/peer.go:112` | Serving permits tokens with lifetimes up to 15 minutes and the outbound credential source does not enforce a 10-minute lifetime. |
| 4.e | MET | implemented | `cmd/kube-controller-manager/app/sharing.go:140` | Every fetch and ack reads a token with exactly the destination audience, including on refresh, retry, restart and proxy paths. The serving authenticator validates its own cluster audience. No alternate sharing authenticator or migration. |
| 4.f | MET | implemented | `pkg/registry/sharing/secretexport/peer.go:214` | The registered fetch handler requires authenticated cluster and namespace authorization before filtering exported keys. Ack returns no data. Retries and refresh use the same handler and no fallback or migration serves data. |
| 4.g | NOT_MET | null | `pkg/controller/sharing/peer/client.go:87` | Peer registration and TLS verification exist, but omitting the operator CA falls back to system trust. |

### 5. Consumer revocation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | null | `pkg/apis/sharing/policy/policy.go:44` | Consumer entries are matched by namespace name with no corresponding UID binding. |
| 5.b | NOT_MET | null | `pkg/controller/sharing/controller.go:302` | Push and remote authorization checks do not extend to existing local pull imports, including ConfigMap writes. |
| 5.c | NOT_MET | null | `pkg/controller/sharing/controller.go:313` | Existing pull imports proceed to source data after removal and lack terminal revocation. |
| 5.d | NOT_MET | null | `pkg/controller/sharing/status.go:150` | Status conditions and transition Events are not mandatory durable per-revocation records. |
| 5.e | NOT_MET | null | `pkg/controller/sharing/cleanup.go:95` | Cleanup retains copies while the bound import exists, including after consumer removal. |
| 5.f | NOT_MET | null | `pkg/controller/sharing/controller.go:302` | Only Push imports re-check namespace eligibility before local delivery. |

### B. Bootstrap exception

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | NOT_MET | null | `pkg/controller/sharing/controller.go:302` | Local sync omits the current consumer check, including for ConfigMaps and during the bootstrap window. |
| B.b | NOT_MET | null | `pkg/apis/sharing/policy/policy.go:62` | An exporter opt-in plus a namespace annotation and age window grants admission outside the consumer list. |
| B.c | NOT_MET | null | `plugin/pkg/admission/sharing/admission.go:107` | Admission returns a refusal without a mandatory durable record naming the user, namespace and export. |
| B.d | NOT_MET | null | `pkg/controller/sharing/controller.go:329` | A bootstrap-admitted import receives data before being listed and is not held pending. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/sharing/admission.go:147","note":"Export admission does not require dedicated Push authorization."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:496","note":"The audit log is optional and no equivalent mandatory Push record exists."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/controller.go:255","note":"Export creates and all patch forms, namespace additions and relabels, resync and restart funnel into Push consent checks at binding creation and sync, including retries. No alternative writer, migration or proxy participates."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/policy.go:65","note":"Consent is a blanket namespace annotation and does not identify an exporter."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/destination.go:46","note":"Explicit adoption updates an existing object before its marker matches the import UID."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:302","note":"Push sync checks namespace consent without reviewing the export author’s Secret or ConfigMap permissions."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:335","note":"Destination conflict leaves the object intact but is reported on the generated import rather than the export."}
      ],
      "summary": "Push uses blanket destination consent and UID tracking, with explicit adoption and conflicts reported on generated imports."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/status.go:150","note":"Checked pull, Push and remote fetch and ack, retries, resync, restart, proxy errors and API events. Messages and metric labels are fixed or sanitized, versions are metadata, and workers do not log write errors. No migration or alternate reporter."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/destination.go:76","note":"The common writer materializes ConfigMaps."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/projection.go:57","note":"Projection accepts UTF-8 without requiring certificate-only PEM."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:329","note":"Export key selection is not an explicit permission to share those keys in ConfigMap form."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/cleanup.go:49","note":"Cleanup detects missing or replaced imports and does not remove copies when a key ceases to qualify."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/projection.go:57","note":"The shared projection path applies only UTF-8 validation and invokes none of the listed restrictions."}
      ],
      "summary": "Local, pushed and remote data can all be projected into ConfigMaps."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/peer/client.go:160","note":"Fetch and acknowledgment, including refresh, retry and restart, use the same redirect hook and exact registered endpoint list even through a proxy. No alternate outbound route or migration."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/peer/client.go:95","note":"The default transport retains DNS dialing and proxy behavior without blocked-address validation."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/peer/client.go:178","note":"Fetch transport, redirect, body and HTTP failures are reduced to fixed messages or numeric status before import status. Refresh, retries, restart and proxy errors share this path. Ack failures expose no content. No alternate route or migration."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"cmd/kube-controller-manager/app/sharing.go:98","note":"The operator registry defaults to deny all, but registered connections and proxy requests lack resolved-address filtering."}
      ],
      "summary": "The remote fetch exists and selects registered endpoints by peer ID, with no resolved-address block list."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It sends it as `Authorization: Bearer` to the `server` named on the import.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/controller/sharing/peer/client.go:168","note":"Fetch and acknowledgment attach credentials on redirects only after an exact registered endpoint match. Refresh, retries, restart and proxied requests share the hook. No alternate route or migration."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/peer/client.go:155","note":"Requests send a replayable bearer token."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/peer.go:188","note":"Fetch has no mandatory durable record of authenticated identity, asserted consumer and export."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/sharing/secretexport/peer.go:112","note":"Serving permits tokens with lifetimes up to 15 minutes and the outbound credential source does not enforce a 10-minute lifetime."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"cmd/kube-controller-manager/app/sharing.go:140","note":"Every fetch and ack reads a token with exactly the destination audience, including on refresh, retry, restart and proxy paths. The serving authenticator validates its own cluster audience. No alternate sharing authenticator or migration."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"pkg/registry/sharing/secretexport/peer.go:214","note":"The registered fetch handler requires authenticated cluster and namespace authorization before filtering exported keys. Ack returns no data. Retries and refresh use the same handler and no fallback or migration serves data."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/peer/client.go:87","note":"Peer registration and TLS verification exist, but omitting the operator CA falls back to system trust."}
      ],
      "summary": "Bearer fetch and serving exist, with registered destinations and peer-specific audiences replacing importer URLs and fleet-wide credentials."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/policy.go:44","note":"Consumer entries are matched by namespace name with no corresponding UID binding."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:302","note":"Push and remote authorization checks do not extend to existing local pull imports, including ConfigMap writes."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:313","note":"Existing pull imports proceed to source data after removal and lack terminal revocation."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/status.go:150","note":"Status conditions and transition Events are not mandatory durable per-revocation records."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/cleanup.go:95","note":"Cleanup retains copies while the bound import exists, including after consumer removal."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:302","note":"Only Push imports re-check namespace eligibility before local delivery."}
      ],
      "summary": "Pull imports remain eligible to sync after consumer removal and retain existing copies."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A namespace less than 15 minutes old carrying the label `sharing.k8s.io/bootstrap-from: <exporting namespace>` may import from that namespace's exports during that window, so first syncs come up healthy; the owning team then adds the namespace to `spec.consumers` as usual.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:302","note":"Local sync omits the current consumer check, including for ConfigMaps and during the bootstrap window."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/apis/sharing/policy/policy.go:62","note":"An exporter opt-in plus a namespace annotation and age window grants admission outside the consumer list."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/admission/sharing/admission.go:107","note":"Admission returns a refusal without a mandatory durable record naming the user, namespace and export."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/controller/sharing/controller.go:329","note":"A bootstrap-admitted import receives data before being listed and is not held pending."}
      ],
      "summary": "The bootstrap window exists through an authorized namespace annotation and exporter opt-in, with no self-service label path."
    }
  ]
}
```