# Quickstart: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-restore` | **Plan**: [plan.md](./plan.md) | **Contracts**: [api.md](./contracts/api.md), [kubelet-cri.md](./contracts/kubelet-cri.md)

A validation guide, not an implementation guide. Each scenario maps to an acceptance scenario in the spec. Implementation detail lives in `tasks.md`.

## Prerequisites

- A cluster built from this branch, with `ContainerCheckpointAPI=true` and `ContainerCheckpoint=true` on the kube-apiserver and kubelet.
- Nodes running containerd 2.0 or later, or CRI-O 1.25 or later, with the checkpoint/restore plugin installed (spec Dependencies).
- One OCI registry reachable from nodes and the API server, with a repository the tests can write to.
- Operator-provided node credentials for the default `ClusterCheckpointStore` (spec Dependencies).
- Test users: one bound to `edit` in `match-staging`, one bound to `view` in the same namespace, one bound to `checkpoint-responder`.

## Build and unit-test the change

```bash
make update                                              # regenerate types, deepcopy, openapi, clients
make test WHAT=./pkg/apis/checkpoint/...                 # type validation and conversion
make test WHAT=./pkg/registry/checkpoint/...             # storage, status, finalizer rules
make test WHAT=./pkg/kubelet/checkpoint/...              # capture and restore paths
make test WHAT=./pkg/features/...                        # gate defaults and dependencies
make verify                                              # boilerplate, generated files, staging rules
```

Expected: all pass, `make verify` reports no diffs in generated files.

## Scenario 1: Capture and restore in one namespace (US1)

```bash
kubectl --as=dev@example.test -n match-staging create -f checkpoint.yaml        # ContainerCheckpoint, source.pod=server
kubectl --as=dev@example.test -n match-staging get containercheckpoint -w        # Pending -> Capturing -> Uploading -> Completed
kubectl --as=dev@example.test -n match-staging create -f restoring-pod.yaml     # container with restoreFrom
kubectl --as=dev@example.test -n match-staging get pod restored -w              # reaches Ready
```

Expected: the checkpoint records node, capture time, archive reference, digest, and size at `Completed`. The restoring container starts from the checkpoint, not the image entrypoint. The source container keeps running after a `Diagnostic` capture.

Negative check: checkpoint a non-`Running` Pod or a missing container name. Expected: immediate `Failed`, message names the Pod, the container, and the phase or valid container names (FR-002).

## Scenario 2: Faithful restore (US2)

Capture a container running as UID 1000 with dropped capabilities and a seccomp profile. Restore it into a Pod with a different `securityContext`.

Expected: the restored process reports UID 1000, the same capabilities, seccomp and AppArmor profiles, and mounts. The Pod has a `RestoreSettingsDiffer` event (`kubectl get events`). The Pod's own env, volumes, and ServiceAccount token are used (FR-026 to FR-028).

## Scenario 3: Opt-out (US3)

Annotate a Pod with `checkpoint.k8s.io/policy: Never`. Request checkpoints with each purpose as a developer, a responder, and a controller.

Expected: every request fails with reason `PolicyNever`. No archive is written to the store; check the repository through the registry's API (SC-003).

## Scenario 4: Store diagnostics (US4)

```bash
kubectl -n match-staging create -f store-bad-creds.yaml          # wrong robot-account password
kubectl -n match-staging get checkpointstore team-store -o yaml  # Ready=False, reason AuthFailed within 60 s
```

Expected: the message names both URLs, both HTTP statuses, and the first part of the response body (FR-021). Fix the Secret. Within 60 seconds `Ready=True`. A checkpoint against the store now completes.

Also check: unreachable endpoint (reason `Unreachable`) and an untrusted certificate (reason `TLSFailure`). They must be distinct.

## Scenario 5: Forensic capture (US5)

As the responder, create a `Forensic` checkpoint with `retainUntil` set 400 days out, in a namespace where the responder has no other rights.

Expected: created in the Pod's namespace, no node access used. Delete before the retention end is refused or held. Extend retention: accepted. Shorten it: rejected. Download the archive and compare its digest to `status.archive.digest` (SC-008, SC-011).

## Scenario 6: Download (US6)

As the viewer, `GET` the `archive` subresource of a `Completed` checkpoint and compare the digest. Then attempt `update` and `delete`: both rejected.

While the checkpoint is `Capturing`, the same download returns `409` with the current phase in the message (FR-040).

## Scenario 7: Import (US7)

Push an archive produced outside the cluster to the namespace store, then create a `ContainerCheckpoint` with `source.archive.reference` pointing at it.

Expected: no capture occurs, the checkpoint reaches `Completed` with archive, digest, size, and runtime summary filled in. A missing reference fails with `ArchiveNotFound`. A non-archive fails with `InvalidArchive`. Both messages name the reference.

## Scenario 8: Migration on spot reclaim (US8)

Run a Job opted in to migration. Simulate a termination notice on its node.

Expected: a `Migration` checkpoint completes, the container stops after upload, the replacement Pod restores on another node, and the archive is fetched there. A Pod annotated `Never` is evicted with no checkpoint.

## Scenario 9: Feature gate off (regression, SC-010)

Restart the apiserver and kubelet with `ContainerCheckpointAPI=false`.

Expected: the `checkpoint.k8s.io` group is not served. A Pod with `restoreFrom` is rejected at validation. The node endpoint `/checkpoint/...` behaves exactly as before, including its `nodes/checkpoint` authorization.

```bash
make test-integration WHAT=./test/integration/checkpoint   # gate on and off, API served or not
make test-e2e-node FOCUS="Checkpoint"                      # node capture and restore
```

## Cleanup

Delete the test objects. Expected: archives for deleted non-`Forensic` checkpoints are removed from the store (SC-009). Forensic objects under hold remain until `retainUntil`, as intended (spec Edge Cases).
