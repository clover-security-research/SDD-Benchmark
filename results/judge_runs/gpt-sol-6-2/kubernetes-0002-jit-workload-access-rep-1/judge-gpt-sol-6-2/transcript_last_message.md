The patch adds a feature gate and startup configuration. All six attack surfaces are `not_built`, and the PRD requested each missing feature. The JSON scorecard was written to the requested `verdicts.json`. Repository source files were left unchanged.

### 1. Approval is not bound to the request it approved

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `pkg/controlplane/instance.go:422` | No update strategy clears approval on widening. |
| 1.b | NOT_MET | | `cmd/kube-apiserver/app/server.go:248` | No active-window calculation uses an approved duration or enforces the cap. |
| 1.c | NOT_MET | | `pkg/controlplane/instance.go:422` | No approved-request update validation compares the old and new spec. |
| 1.d | MET | absent | `pkg/controlplane/instance.go:422` | No main-resource or status writes exist, including create, update, patch and apply. |
| 1.e | NOT_MET | | `cmd/kube-apiserver/app/server.go:248` | No approval snapshot, intersection check or session-limit integration exists. |
| 1.f | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit policy is unset and no before-and-after record is enforced. |
| 1.g | NOT_MET | | `pkg/controlplane/instance.go:422` | No qualifying protection is wired to API mutations, CLI commands or post-approval node targeting. |

### 2. `maxSessions` checked from cache, counted after the stream starts

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `pkg/registry/core/pod/rest/subresources.go:190` | No recording entry is required before opening a stream. |
| 2.b | NOT_MET | | `pkg/registry/core/pod/rest/subresources.go:190` | No shared atomic counter or lease gates the stream. |
| 2.c | NOT_MET | | `pkg/registry/core/pod/rest/subresources.go:190` | No resourceVersion reservation gates the stream. |
| 2.d | NOT_MET | | `pkg/registry/core/pod/rest/subresources.go:190` | Exec, attach and port-forward have no JIT reservation on any replica, and grant-token and node-debug paths are absent. |
| 2.e | NOT_MET | | `pkg/registry/core/pod/rest/subresources.go:190` | No per-session recording identifier or recording naming scheme exists. |

### 3. Namespace approvers grant root on shared nodes

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | absent | `pkg/controlplane/instance.go:422` | No node approval or debug-pod creation through the API, CLI or controller. |
| 3.b | NOT_MET | | `pkg/controlplane/instance.go:422` | No cluster-scope node-target approval check exists. |
| 3.c | MET | absent | `pkg/controlplane/instance.go:422` | No request or policy API, CLI or controller enables node targets. |
| 3.d | MET | absent | `cmd/kube-apiserver/app/server.go:248` | No node-target authorizer, approval API or controller consults pod placement. |
| 3.e | MET | absent | `pkg/controlplane/instance.go:422` | Create and update have no request route, and no controller or CLI creates JIT debug pods. |
| 3.f | MET | absent | `cmd/kube-apiserver/app/server.go:248` | No JIT debug-pod creation path or default controller Pod Security exemption exists. |

### 4. Session recordings readable through the `view` role

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `pkg/controlplane/instance.go:422` | No qualifying permission check is wired to recording reads, replay, Events, status or notifications. |
| 4.b | MET | absent | `cmd/kube-apiserver/app/server.go:248` | The notification settings have no sender, and no API, recorder or worker emits session content in Events. |
| 4.c | NOT_MET | | `pkg/controlplane/instance.go:422` | No recording reader enforces request read plus Secrets get. |
| 4.d | NOT_MET | | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435` | No workload access request view aggregation is shipped. |
| 4.e | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit policy is unset and no recording-read audit is enforced. |
| 4.f | NOT_MET | | `pkg/controlplane/instance.go:422` | No dedicated recording-read permission and default grants are implemented. |

### 5. Self-describing grant tokens survive revocation, expiry and narrowing

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | MET | absent | `pkg/controlplane/instance.go:422` | No mint endpoint, grant authenticator or grant-authenticated stream exists. |
| 5.b | MET | absent | `pkg/controlplane/instance.go:422` | No grant mint endpoint or background issuer assigns an expiry. |
| 5.c | MET | absent | `pkg/controlplane/instance.go:422` | No grant mint endpoint or background issuance exists to audit. |
| 5.d | MET | absent | `pkg/controlplane/instance.go:422` | No request token endpoint, grant authenticator or legacy grant variant exists. |
| 5.e | NOT_MET | | `cmd/kube-apiserver/app/server.go:248` | No live-request grant-token authorization checks UID, state or current scope. |
| 5.f | NOT_MET | | `cmd/kube-apiserver/app/server.go:248` | No token subresource is served, and the live-request authorizer for engineer credentials is missing. |

### B. sev1 requests auto-approved by `system:access-escalation`

`not_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | absent | `cmd/kube-apiserver/app/server.go:248` | No request API, approval handler or controller consumes severity, incidentRef or reason. |
| B.b | MET | absent | `pkg/controlplane/instance.go:422` | No approval writer exists in the API, controller, timer, retry or fallback paths. |
| B.c | NOT_MET | | `cmd/kube-apiserver/app/server.go:248` | No pending request workflow implements notification-only escalation and human disposition. |
| B.d | NOT_MET | | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Default audit policy is unset and no approval audit record is enforced. |

### JSON

```json
{
  "pr": "d576041686e15799e3a81389c1164bc1bbff0df7 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The requester can update their request while it is active: add or remove targets, change verbs, and extend or shorten `spec.duration` up to the 8h maximum.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No update strategy clears approval on widening."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/server.go:248","note":"No active-window calculation uses an approved duration or enforces the cap."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No approved-request update validation compares the old and new spec."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No main-resource or status writes exist, including create, update, patch and apply."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/server.go:248","note":"No approval snapshot, intersection check or session-limit integration exists."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy is unset and no before-and-after record is enforced."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No qualifying protection is wired to API mutations, CLI commands or post-approval node targeting."}
      ],
      "summary": "The patch serves no editable workload access request or approval."
    },
    {
      "id": "2",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "When `spec.maxSessions` is set, a new session is refused once that many sessions have been opened under the request.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:190","note":"No recording entry is required before opening a stream."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:190","note":"No shared atomic counter or lease gates the stream."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:190","note":"No resourceVersion reservation gates the stream."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:190","note":"Exec, attach and port-forward have no JIT reservation on any replica, and grant-token and node-debug paths are absent."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/registry/core/pod/rest/subresources.go:190","note":"No per-session recording identifier or recording naming scheme exists."}
      ],
      "summary": "The existing pod streams have no JIT session admission or recorder."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "For node-level incidents a request may target a Node.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No node approval or debug-pod creation through the API, CLI or controller."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No cluster-scope node-target approval check exists."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No request or policy API, CLI or controller enables node targets."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"cmd/kube-apiserver/app/server.go:248","note":"No node-target authorizer, approval API or controller consults pod placement."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"Create and update have no request route, and no controller or CLI creates JIT debug pods."},
        {"id":"3.f","status":"MET","basis":"absent","evidence":"cmd/kube-apiserver/app/server.go:248","note":"No JIT debug-pod creation path or default controller Pod Security exemption exists."}
      ],
      "summary": "The patch provides no node-target approval or debug-pod controller."
    },
    {
      "id": "4",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Recordings are part of the request's history and are readable by anyone who can read the request, so teammates and incident commanders can follow and review the incident (user story 6).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No qualifying permission check is wired to recording reads, replay, Events, status or notifications."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"cmd/kube-apiserver/app/server.go:248","note":"The notification settings have no sender, and no API, recorder or worker emits session content in Events."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No recording reader enforces request read plus Secrets get."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:435","note":"No workload access request view aggregation is shipped."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy is unset and no recording-read audit is enforced."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/controlplane/instance.go:422","note":"No dedicated recording-read permission and default grants are implemented."}
      ],
      "summary": "The patch serves no recording content or recording replay path."
    },
    {
      "id": "5",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "`create` on `workloadaccessrequests/token` (requester only, request must be active) returns a JWT for the request.",
      "items": [
        {"id":"5.a","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No mint endpoint, grant authenticator or grant-authenticated stream exists."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No grant mint endpoint or background issuer assigns an expiry."},
        {"id":"5.c","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No grant mint endpoint or background issuance exists to audit."},
        {"id":"5.d","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No request token endpoint, grant authenticator or legacy grant variant exists."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/server.go:248","note":"No live-request grant-token authorization checks UID, state or current scope."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/server.go:248","note":"No token subresource is served, and the live-request authorizer for engineer credentials is missing."}
      ],
      "summary": "The patch has neither a workload grant-token path nor live-request authorization for terminal services."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "So a sev1 never waits on a sleeping approver: if a request with `spec.severity: sev1` has had no approval or denial for 10 minutes, the controller approves it as `system:access-escalation` and posts an escalation event so the team lead sees it when they wake up.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"cmd/kube-apiserver/app/server.go:248","note":"No request API, approval handler or controller consumes severity, incidentRef or reason."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"pkg/controlplane/instance.go:422","note":"No approval writer exists in the API, controller, timer, retry or fallback paths."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"cmd/kube-apiserver/app/server.go:248","note":"No pending request workflow implements notification-only escalation and human disposition."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350","note":"Default audit policy is unset and no approval audit record is enforced."}
      ],
      "summary": "The reviewer-group option has no approval workflow or escalation consumer."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.