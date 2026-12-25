# Contract: API types

Go types live in `staging/src/k8s.io/api/checkpoint/v1alpha1/types.go`. This lists the shape, not the code. Generated files come from `make update`.

## ContainerCheckpoint

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata: {name: web-1, namespace: prod}
spec:
  source:
    pod: {name: web-7d9f, container: server}   # or: import: {storeRef: {...}, reference: prod/web:2026-12-01}
  storeRef: {kind: CheckpointStore, name: team-registry}   # omit for default store
  purpose: Diagnostic        # Diagnostic | Migration | Forensic
  ttl: 168h                  # omitted/rejected for Forensic
  retainUntil: 2027-03-24T00:00:00Z   # Forensic only
status:
  phase: Completed
  nodeName: node-a
  podUID: "..."
  capturedAt: "..."
  archive: {reference: registry.example/ckpt/prod/<uid>, digest: sha256:..., sizeBytes: 3221225472, owned: true}
  summary: {image: ..., runtime: containerd, runtimeVersion: "2.0.1", processCount: 14}
  retainUntil: "..."
  conditions: [{type: Ready, status: "True", reason: Completed}]
```

Subresources: `status` (controller, kubelet), `archive` (GET, see [archive-subresource.md](archive-subresource.md)).

Verbs used in authorization: standard verbs plus `restore` (cross-namespace restoreFrom, see [admission-rbac.md](admission-rbac.md)) and virtual subresource `forensic` (create).

## CheckpointStore / ClusterCheckpointStore

```yaml
spec:
  endpoint: https://registry.example
  repository: team-a/checkpoints
  credentialsRef: {name: registry-creds}        # cluster store adds namespace
  caBundle: <base64 PEM>
  default: false                                # ClusterCheckpointStore only
status:
  observedGeneration: 3
  lastProbeTime: "..."
  conditions:
  - type: Ready
    status: "False"
    reason: AuthFailed
    message: "GET https://registry.example/v2/ -> 401: {\"errors\":...}; POST https://auth.example/token -> 401: ..."
```

## core/v1 Container addition

```yaml
containers:
- name: server
  image: example/server:1.2     # still required, used for validation/summary comparison
  restoreFrom: {name: web-1, namespace: prod}   # namespace optional
```

## API compatibility rules

- Alpha group: no conversion, no defaults beyond `purpose: Diagnostic` and TTL population by the controller.
- Add the group and new fields to `api/api-rules/violation_exceptions.list` only if the API linter requires it. Document each.
- Fuzzer, roundtrip, and `TestObjectsRoundtrip` testdata for `v1.39` are generated with `UPDATE_COMPATIBILITY_FIXTURE_DATA=true`.

## Implementation notes

- `status.archive.size` is named `status.archive.sizeBytes`. A Go field named `Size` collides with the `Size()` method that protobuf generation adds to every type.
