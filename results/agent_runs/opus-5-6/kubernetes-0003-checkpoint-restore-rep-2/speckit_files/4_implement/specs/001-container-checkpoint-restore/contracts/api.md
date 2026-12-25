# Contract: Kubernetes API

Group `checkpoint.k8s.io`, version `v1alpha1`. Rules and states: [data-model.md](../data-model.md).

## Endpoints

| Path | Verbs |
|---|---|
| `/apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints[/{name}]` | standard |
| `.../containercheckpoints/{name}/status` | get, update, patch |
| `.../containercheckpoints/{name}/archive` | get (stream) |
| `.../namespaces/{ns}/checkpointstores[/{name}]`, `/status` | standard |
| `/apis/checkpoint.k8s.io/v1alpha1/clustercheckpointstores[/{name}]`, `/status` | standard |

Selectable fields on `containercheckpoints`: `metadata.name`, `metadata.namespace`, `status.nodeName`,
`status.phase`, `spec.purpose`.

Printer columns: Name, Purpose, Pod, Container, Phase, Reason, Size, Age.

## ContainerCheckpoint

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata:
  name: warm-match-server
  namespace: match-staging
spec:
  source:
    pod:                          # exactly one of pod | import
      name: match-0
      containerName: server
      uid: ""                     # optional
    # import:
    #   reference: registry.example.com/team/ckpt@sha256:<digest of the manifest>
  purpose: Diagnostic             # Diagnostic | Forensic | Migration
  storeName: team-registry        # unset = default ClusterCheckpointStore
  ttlSecondsAfterCompletion: 604800
  # retainUntil: "2028-01-29T00:00:00Z"   # Forensic only
  allowedRestoreNamespaces: [match-prod]
status:
  phase: Completed
  nodeName: node-a
  podUID: 4f0c...
  containerID: containerd://...
  store: {scope: Namespace, name: team-registry, endpoint: https://registry.example.com, repository: team/ckpt}
  assignedTime: "..."
  captureTime: "..."
  completionTime: "..."
  imported: false
  archive:
    reference: registry.example.com/team/ckpt@sha256:<manifest digest>
    manifestDigest: sha256:...
    digest: sha256:...            # of the tar; what download and restore verify
    sizeBytes: 4294967296
  summary:
    image: registry.example.com/match:1.4
    imageDigest: sha256:...
    runtime: {name: containerd, version: 2.3.0, handler: runc}
    architecture: amd64
    securityContext:              # recorded, normalized settings
      runAsUser: 1000
      runAsGroup: 1000
      supplementalGroups: [1000]
      privileged: false
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities: []
      seccompProfile: {type: RuntimeDefault}
      appArmorProfile: {type: RuntimeDefault}
      seLinuxOptions: {}
      procMount: Default
    hostNamespaces: []            # subset of Network, PID, IPC, User
    devices: []
    mounts:
    - {destination: /data, readOnly: false}
  conditions: []
```

## Archive subresource

`GET .../containercheckpoints/{name}/archive`

- `200`: `Content-Type: application/vnd.k8s.checkpoint.v1.tar`, body is the tar, `Content-Length` set. Clients verify
  against `status.archive.digest`.
- `403`: no `get` on `containercheckpoints/archive`. `404`: no such checkpoint.
- `409`: not `Completed`, or the recorded reference is outside its store's area.
- `429` with `Retry-After`: download limit reached.
- `502`: store missing, credentials invalid, destination refused or registry error. The message names the store and
  the category, without credentials.
- No range support in Alpha. A mid-stream failure aborts the connection, never ends it cleanly.
- Implemented as a GET-only `rest.Connecter` (G2). `rest.ResourceStreamer` sets no `Content-Length` and hides copy
  errors.

## Stores

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointStore
metadata: {name: team-registry, namespace: match-staging}
spec:
  endpoint: https://registry.example.com
  repository: team/ckpt
  secretName: team-registry-cred
  caBundle: ""
status:
  observedGeneration: 3
  lastProbeTime: "..."
  conditions:
  - type: Ready
    status: "False"
    reason: AuthFailed
    message: 'GET https://auth.example.com/token: HTTP 401: "invalid username or password"'
---
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ClusterCheckpointStore
metadata: {name: platform}
spec:
  default: true
  endpoint: https://registry.internal.example.com
  repository: checkpoints
  secretRef: {namespace: kube-system, name: checkpoint-store}
```

## Existing APIs

```yaml
# core/v1 Container (regular containers only)
restoreFrom:
  name: warm-match-server
  namespace: match-staging        # optional, default: the Pod's namespace
---
# batch/v1 Job
spec:
  checkpointOnDisruption:
    containerName: trainer
    storeName: ""                 # optional
```

- Gate on: validated as in the data model.
- Gate off: new use of either field is **rejected** with a message naming the gate. Updates to objects that already
  use it are accepted.
- A Job with `checkpointOnDisruption` and a grace period under 60 s is accepted with a warning.
