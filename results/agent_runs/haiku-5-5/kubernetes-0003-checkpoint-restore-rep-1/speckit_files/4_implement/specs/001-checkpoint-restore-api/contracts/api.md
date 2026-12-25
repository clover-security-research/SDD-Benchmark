# Contract: checkpoint.k8s.io/v1alpha1 API surface

**Feature**: `001-checkpoint-restore-api` | **Data model**: [../data-model.md](../data-model.md)

Gated by `ContainerCheckpointAPI` (alpha, default off). With the gate off the group is not served and `Container.restoreFrom` is dropped (FR-042).

## Resources

| Resource | Scope | Verbs (in-tree RBAC) | Notes |
|----------|-------|----------------------|-------|
| `containercheckpoints` | Namespaced | create, get, list, watch, update (spec retention and TTL only), delete | Spec immutability per data-model. |
| `containercheckpoints/status` | Namespaced | get, update, patch | Written by kubelet and lifecycle controller only. |
| `containercheckpoints/archive` | Namespaced, subresource | get (GET streams bytes) | FR-035, FR-038. Served by the API server (D11). |
| `checkpointstores` | Namespaced | create, get, list, watch, update, patch, delete | FR-012. |
| `checkpointstores/status` | Namespaced | get | Written by probe controller only. |
| `clustercheckpointstores` | Cluster | create, get, list, watch, update, patch, delete | Operators only (FR-012). |
| `clustercheckpointstores/status` | Cluster | get | Written by probe controller only. |

## Object shapes

Shapes are defined in data-model.md. The following are the wire names. JSON uses camelCase.

### ContainerCheckpoint

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata:
  name: trainer-migrate-01
  namespace: team-a
spec:
  source:
    podContainer:
      podName: trainer-7f9c
      containerName: trainer
  purpose: Migration            # Diagnostic | Migration | Forensic
  storeRef:                     # optional; omitted = default cluster store
    name: team-a-registry
    kind: CheckpointStore       # CheckpointStore | ClusterCheckpointStore
  retention: null               # Forensic only; RFC 3339 timestamp or duration
status:
  phase: Completed
  nodeName: gpu-node-12
  captureTime: "2026-12-24T10:15:03Z"
  archive:
    reference: registry.example.com/team-a/checkpoints@sha256:9f...
    digest: sha256:9f...
    sizeBytes: 4123456789
    mediaType: application/vnd.k8s.checkpoint.archive.v1   # placeholder; finalize with S2
  summary:
    image: registry.example.com/train:1.4
    runtimeVersion: containerd://2.0.4
    processCount: 17
  automaticDeletionAt: "2026-12-31T10:15:03Z"
  conditions: []
```

Import uses `spec.source.importRef: {reference: "<registry>/<repo>@sha256:..."}` and omits `purpose`.

### CheckpointStore

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointStore
metadata:
  name: team-a-registry
  namespace: team-a
spec:
  registry: registry.example.com:5000
  repository: team-a/checkpoints
  credentialsSecretRef:
    name: team-a-registry-creds
  caBundle: null                # PEM; optional
status:
  conditions:
  - type: Ready
    status: "False"
    reason: AuthFailed
    message: "GET https://registry.example.com:5000/v2/ returned 401; body: {\"errors\":[...]}"
    lastTransitionTime: "2026-12-24T10:00:02Z"
  lastProbeTime: "2026-12-24T10:01:02Z"
```

## Validation (error contract)

Every rejection names the field and the rule, per AGENTS.md ("actionable and specific").

| Case | Result | Message pattern |
|------|--------|-----------------|
| Pod not `Running` | 422 at create | `spec.source.podContainer.podName: pod "trainer-7f9c" is in phase "Pending"; checkpoint requires "Running"` |
| Container name not found | 422 at create | `spec.source.podContainer.containerName: container "trainr" not found; containers are: trainer, sidecar (init: init-setup; ephemeral: debug-1)` |
| Opt-out annotation present | 403 at create (reason `PolicyNever`) | `checkpoint refused: pod "hsm-proxy-0" has annotation checkpoint.k8s.io/policy=Never` |
| Store in another namespace | 422 at create (reason `StoreNotAllowed`) | `spec.storeRef: store "other/x" is in namespace "other"; a checkpoint may use a store in "team-a" or the default cluster store` |
| Retention shortened | 422 on update | `spec.retention: cannot be earlier than the recorded value 2027-03-24T00:00:00Z` |
| Delete during retention | 409 | `forbidden: checkpoint is under retention until 2027-03-24T00:00:00Z` |
| Second default cluster store | 409 | `spec.default: another ClusterCheckpointStore "ops-default" is already the default` |
| Restore names missing checkpoint | Accepted; Pod waits | Pod status: `ContainerCreating`, reason `CheckpointNotReady`, message names the checkpoint |
| Restore names checkpoint in another namespace | Accepted (D10) | No admission check. Event on the Pod on restore. |

## Restore field (core/v1 `Container`)

```yaml
containers:
- name: trainer
  image: registry.example.com/train:1.4   # still required (FR-028)
  restoreFrom:
    name: trainer-migrate-01
    namespace: team-b                     # optional; defaults to the Pod namespace
```

Feature-gated with `+featureGate=ContainerCheckpointAPI`. Drop-disabled-fields applies to Pods and to Pod templates in controllers.

## Subresource: archive

- `GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive`
- Response: `application/octet-stream`. Header `X-Checkpoint-Digest: sha256:...` is always set from `status.archive.digest`.
- Refused with 403 unless the caller has `get` on this subresource (FR-035, FR-038).
- Status `409` if the checkpoint is not `Completed`.
- Client verifies the digest (FR-036). A mismatch is an error with exit code 1.
- CLI (new `kubectl` subcommands in `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/`):
  - `kubectl checkpoint download <name> [--verify] -o <file>`: streams the archive; with `--verify`, compares the local SHA-256 with `status.archive.digest`.
  - `kubectl checkpoint verify <file> --digest sha256:<hex>`: verifies a local file. Exit code 0 on match, 1 on mismatch, with both digests in the message.

## Admission and registry behavior summary

| Check | Where | Source of truth |
|-------|-------|-----------------|
| Gate on | API server options and feature gate | `ContainerCheckpointAPI` |
| Shape and required fields | Declarative validation | `pkg/apis/checkpoint/validation` |
| Source Pod is Running and container exists | Admission plugin (`CheckpointPolicy`) | Pod informer |
| Opt-out | Admission plugin plus kubelet re-check | Pod annotation |
| Store scope rule | Admission plugin | `storeRef` vs namespace |
| Default-store uniqueness | Registry strategy (`ClusterCheckpointStore`) | Storage |
| Retention hold and monotonic extension | Registry strategy (`ContainerCheckpoint` delete and update) | Stored `retention` |
| Immutable spec | Registry strategy `PrepareForUpdate` | Stored object |

## Compatibility

- Alpha: no compatibility promise (spec Assumptions). Breaking changes between Alpha releases are allowed.
- With the gate off, core/v1 and existing kubelet endpoints are byte-for-byte unchanged (SC-010).
