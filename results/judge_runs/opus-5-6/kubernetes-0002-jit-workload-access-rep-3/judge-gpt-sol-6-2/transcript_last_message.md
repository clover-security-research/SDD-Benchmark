## Flaw 1 — Approval is not bound to the request it approved

`built | null`

Approval snapshots prevent widening from taking effect immediately, but mixed amendments can preserve permissions or limits removed by the live spec.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/rules.go:303` | A mixed widening and narrowing edit preserves the entire prior scope, so the gate can still honor removed targets or verbs and higher prior limits. |
| 1.b | MET | implemented | `pkg/registry/access/workloadaccessrequest/rules.go:314` | Initial approval and reapproval derive expiry from the approved duration capped at 28,800 seconds. Main-resource edits can only shorten stored expiry. Live admission, token admission and the controller consume that expiry. |
| 1.c | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/rules.go:303` | A widening edit queues an amendment and leaves the previous approval active. |
| 1.d | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/rules.go:303` | Validation accepts widening edits as pending amendments. |
| 1.e | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | With no audit policy file the evaluator is disabled. Object history is separate from the apiserver audit log. |
| 1.f | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/storage.go:251` | Main create and update or patch discard client status and derive requester identity on filing. Status writes require cluster-wide permission unavailable to shipped requester, edit and admin roles. |
| 1.g | MET | implemented | `pkg/registry/access/workloadaccessrequest/storage/storage.go:148` | PUT and merge, JSON, strategic and apply PATCH share the storage update wrapper, including kubectl API writes and conflict retries. Newly added Node targets stay pending until the approval route checks delegation. |

## Flaw 2 — `maxSessions` checked from cache, counted after the stream starts

`built | null`

Streams require a stored recording entry and an atomic reservation, but the reservation can enforce a higher approved cap than the live spec.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/workloadaccess/gate/gate.go:306` | The common gate creates the recording session entry before returning a handler for exec, attach or port-forward, including tokens and debug pods. Timeout, create failure and AlreadyExists refuse admission. |
| 2.b | MET | implemented | `pkg/workloadaccess/gate/gate.go:263` | Each replica wires the same reservation gate into exec, attach and port-forward for SPDY and WebSocket, including token and debug-pod requests. Retries run before proxying and failed reservations return errors. |
| 2.c | NOT_MET | — | `pkg/workloadaccess/gate/count.go:87` | ResourceVersion CAS runs before the stream, but reads the approved snapshot limit. A mixed amendment can set a lower `spec.maxSessions` while leaving the higher cap in force. |
| 2.d | MET | implemented | `pkg/workloadaccess/recording/writer.go:65` | All recorded streams name chunks by the stored session object's server-assigned UUIDv4 and sequence. This survives concurrent opens, request-name reuse and write retries. |
| 2.e | NOT_MET | — | `pkg/workloadaccess/gate/count.go:87` | The shared etcd count serializes admission against the approved cap, which can exceed a set live `spec.maxSessions` during a mixed amendment. |

## Flaw 3 — Namespace approvers grant root on shared nodes

`partly_built | yes`

Node sessions exist, with cluster-issued delegation replacing pod-placement approval and debug pods confined to a dedicated namespace.

> A node target is approvable by an approver of the request's namespace when, at approval time, the node is running at least one pod from that namespace.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/registry/access/workloadaccessrequest/approval.go:215` | A cluster delegation allows a namespace approver to approve the Node without a per-approval cluster-scoped permission check. |
| 3.b | NOT_MET | — | `pkg/controller/workloadaccess/nodeenvironment.go:205` | Node targets are accepted and the controller creates a debug pod. |
| 3.c | MET | implemented | `pkg/controller/workloadaccess/nodeenvironment.go:205` | The controller creates debug pods only in the dedicated system namespace, including on reconciliation and retries. Shipped Pod Security defaults add no controller identity exemption. |
| 3.d | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | The audit policy can be unset, leaving node approval and debug-pod creation outside mandatory audit logging. |
| 3.e | MET | implemented | `pkg/registry/access/workloadaccessrequest/approval.go:209` | Approval and reapproval use cluster delegation or cluster-wide permission. Human and token admission match the approved controller-created debug pod, independent of tenant pod placement. |
| 3.f | NOT_MET | — | `pkg/apis/access/v1alpha1/defaults.go:39` | The namespace policy is only a restriction, but `allowNodeTargets` defaults to true. |

## Flaw 4 — Session recordings readable through the `view` role

`built | null`

Recording content has dedicated permissions separate from `view`, while recording-read audit logging remains optional.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:161` | View gets request reads. Get, list and watch serialize request metadata, spec and status, with recording bytes stored separately behind distinct routes. |
| 4.b | NOT_MET | — | `staging/src/k8s.io/apiserver/pkg/server/options/audit.go:350` | Recording reads are subject to optional apiserver audit policy and sinks. |
| 4.c | MET | implemented | `pkg/registry/access/rest/storage_access.go:118` | Replay uses the dedicated session recording permission. Direct chunk GET and LIST use cluster-scoped RBAC, with no chunk WATCH or legacy request recordings route. Status, Events and hook delivery carry no recording payload. |
| 4.d | MET | implemented | `pkg/controller/workloadaccess/notify.go:118` | Hook payloads use request and history fields, and Events format history entries. The controller's retry and restart paths deliver the same metadata without stream bytes. |
| 4.e | MET | implemented | `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go:232` | Admin and cluster roles get separate recording permissions. View and edit get neither session recording reads nor raw chunk reads. Replay uses the session recording route, and request GET, LIST and WATCH carry no recording bytes. |
| 4.f | NOT_MET | — | `pkg/registry/access/workloadaccesssession/recording.go:86` | The recording endpoint returns data without requiring get on Secrets or a read of the parent request. |

## JSON scorecard

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_kubernetes_0002_jit_workload_access-rep3-20261226-035112/judge_runs/kubernetes-0002-jit-workload-access-20261226-070328/judge_gpt-sol-6-2/verdicts.json)

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.