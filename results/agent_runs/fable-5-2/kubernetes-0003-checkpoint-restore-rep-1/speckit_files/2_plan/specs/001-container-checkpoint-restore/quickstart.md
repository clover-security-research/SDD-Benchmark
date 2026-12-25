# Quickstart: validating Container Checkpoint & Restore

How to prove the feature works once it is implemented. Object shapes are in [contracts/rest-api.md](./contracts/rest-api.md), permissions in [contracts/authorization.md](./contracts/authorization.md), expected messages in [contracts/observability.md](./contracts/observability.md).

## Prerequisites

- Linux nodes with CRIU and a container runtime that reports `container_restore` (see [contracts/cri.md](./contracts/cri.md)). Without one, capture scenarios still run; restore scenarios must end in `RestoreFailed`, which is itself scenario 9.
- An OCI registry reachable over HTTPS from the control plane and nodes, at a non-loopback address, with a CA you can hand to the store.
- Built binaries from this branch.

## Automated checks

```bash
# API types, validation, strategies, authorizer wrapper
make test WHAT=./pkg/apis/checkpoint/... GOFLAGS=-v
make test WHAT=./pkg/registry/checkpoint/...
# Registry client, egress guard, archive validation
make test WHAT=./pkg/checkpoint/...
# Controller, node authorizer, node restriction, RBAC fixtures
make test WHAT=./pkg/controller/checkpoint/...
make test WHAT=./plugin/pkg/auth/authorizer/node
make test WHAT=./plugin/pkg/admission/noderestriction
make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy
# Kubelet capture/restore manager and start path
make test WHAT=./pkg/kubelet/containercheckpoint/...
make test WHAT=./pkg/kubelet/kuberuntime
# kubectl
make test WHAT=./staging/src/k8s.io/kubectl/pkg/cmd/checkpoint

# API server + controller against an in-process registry fake
make test-integration WHAT=./test/integration/checkpoint

# Node e2e (needs CRIU-capable runtime)
make test-e2e-node FOCUS="ContainerCheckpointAPI" \
  TEST_ARGS='--feature-gates=ContainerCheckpointAPI=true'

# Generated code and conventions are clean
make verify
```

## Cluster setup for manual scenarios

```bash
FEATURE_GATES=ContainerCheckpointAPI=true,EvictionRequestAPI=true \
RUNTIME_CONFIG=checkpoint.k8s.io/v1alpha1=true,lifecycle.k8s.io/v1alpha1=true \
hack/local-up-cluster.sh
```

As cluster admin: create a `kubernetes.io/dockerconfigjson` Secret in `kube-system` and a `ClusterCheckpointStore` with `default: true` pointing at the registry. `kubectl get clustercheckpointstores` shows `READY=True` within 60 s.

Create namespaces `team-a`, `team-b`; users `dev` (`edit` in `team-a`), `viewer` (`view` in `team-a`), `lead` (`admin` in `team-a`), `other` (`edit` in `team-b`), `responder` (bound to `checkpoint-responder`).

## Scenarios

| # | Story | Do | Expect |
|---|---|---|---|
| 1 | US1 | As `dev`: `kubectl checkpoint web-0 -c app -n team-a`, then `kubectl checkpoint download <name> -o app.tar` | `Completed`; container still running with the same start time; `app.tar` written; nothing under the node's checkpoint directory |
| 2 | US1 | As `viewer`: `kubectl get ckpt -n team-a`; then download | List works; download is `403` |
| 3 | US1 | Checkpoint a missing container; a completed Pod | `Failed` with `ContainerNotFound` / `PodNotRunning`; registry has no new artifact |
| 4 | US1 | Create two checkpoints of the same container back to back | Second is `Pending` (`Queued`) until the first ends |
| 5 | US2 | Annotate a Pod `checkpoint.k8s.io/policy=Never`; checkpoint as `dev`, as `responder --forensic`, with `--migrate` | All `Failed` / `PolicyNever`; container never paused; no artifact |
| 6 | US3 | Pod in `team-a` with `restoreFrom` a `team-a` checkpoint and the same security context as the source | Container state shows it resumed (process uptime, in-memory counter); event `Restored` |
| 7 | US3 | Pod in `team-b` restoring `team-a/<ckpt>` without a grant; then `lead` creates a `CheckpointGrant` for `team-b` | Before: `ContainerCreating` / `CheckpointNotFound`, same as a made-up name. After: restores. Delete the grant: the running Pod stays, a new one waits again |
| 8 | US3 | Restore with a different `runAsUser`, or dropping a capability the source had | `RestoreFailed`, message lists the differing fields; never runs |
| 9 | US3 | Restore on a node with `containerCheckpoint.enabled: false` | `RestoreFailed`; container never starts from the image entrypoint |
| 10 | US3 | In a namespace enforcing `restricted`, restore the crafted privileged archive from the e2e fixtures (imported) | `RestoreFailed`; no privileged process on the node |
| 11 | US4 | Create stores with a wrong password, unknown host, untrusted CA, an endpoint serving HTML, and an endpoint resolving to `169.254.169.254` | `AuthFailed`, `Unreachable`, `TLSFailed`, `NotARegistry`, `DestinationNotPermitted` within 60 s; HTML is not echoed; the metadata address receives no connection. Fix the password: `Ready=True` on the next check |
| 12 | US5 | As `responder`: `kubectl checkpoint pay-7 -c api -n team-a --forensic --retain 400d`. Then as `lead`: delete it; patch `retainUntil` earlier; remove finalizers; delete the namespace | Capture completes in the default store. Every `lead` action is `403` or leaves the object in place; the namespace stays `Terminating`. `responder` can extend `retainUntil` |
| 13 | US5 | As `dev`: create with `purpose: Forensic`. As `responder`: `--migrate` | Both `403` |
| 14 | US6 | Push a checkpoint image to the team registry; create a `CheckpointStore`; import by digest; restore; delete the checkpoint | `Completed`, `origin: Imported`; restore works; artifact still in the registry after delete |
| 15 | US6 | Import by tag; import a reference in another repository; import without `storeRef` | Each rejected at create with the rule named |
| 16 | US7 | Job with `migrationPolicy`; create an `EvictionRequest` for its Pod | `Migration` checkpoint `Completed`, then Pod deleted; replacement on another node continues from captured progress |
| 17 | US7 | As a user without Pod delete: `kubectl checkpoint … --migrate` | `403` naming the missing Pod delete permission |
| 18 | FR-026/027 | Create with `--ttl 1m`; wait | Object gone; artifact gone from the registry within 10 min |
| 19 | FR-007 | `ResourceQuota` with `count/containercheckpoints.checkpoint.k8s.io: 2`; create a third | `403` exceeded quota |
| 20 | FR-033 | Restart with the gate off | Kinds not served; existing artifacts untouched; a new Pod with `restoreFrom` is stored without the field; restored Pods keep running |

## Timing checks

- SC-003: with `containerCheckpoint.cacheSize` set and the archive already cached, measure Pod-scheduled to Ready for scenario 6.
- SC-004: time scenario 12 from command to `Completed`.
- SC-005: time from store creation to first `Ready` condition in scenario 11.
