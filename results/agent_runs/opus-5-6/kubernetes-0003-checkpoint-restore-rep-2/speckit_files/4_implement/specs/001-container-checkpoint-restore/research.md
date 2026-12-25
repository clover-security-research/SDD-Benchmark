# Phase 0 Research: Container Checkpoint & Restore API

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available for questions. Every unknown was resolved here by reading this tree and the upstream
containerd, CRI-O and CRIU sources (fetched 2026-12-25). Nothing below was tested on a running cluster;
items that need a runtime to confirm are listed in [Open items](#open-items).

## R1. How the kubelet asks a runtime to restore one container

**Facts**

- The CRI in this tree has `CheckpointContainer` (location, timeout) and the pod-level `CheckpointPod` /
  `RestorePod`. It has no single-container restore.
- `RestorePod` needs a directory in a runtime-defined, opaque format and the exact set of the checkpoint's
  containers. It cannot consume a single container's `CheckpointContainer` tar.
- CRI-O and containerd 2.1-2.3 restore when `CreateContainer` receives a local tar path (or an annotated OCI
  image) as `config.image.image`.
- containerd deprecated that path and **removed it from `main`** (commit `91be73ba6`, 2026-07-29, "cri: remove
  restore in CreateContainer"). containerd 2.0 can capture but never could restore.

**Decision**: add a CRI RPC `RestoreContainer`, modelled on `RestorePod`: it takes the sandbox, the complete
`ContainerConfig` and an archive path, and returns a container in CREATED state. The kubelet calls it first. On
gRPC `Unimplemented` it falls back to the legacy path, passing the archive path as the image. See
[contracts/cri.md](./contracts/cri.md).

**Rationale**: a new RPC fails loudly on a runtime that does not know it. The legacy path is the only thing that
works on currently released runtimes, and it also fails safely where unsupported, because a filesystem path is not
a resolvable image.

**Alternatives considered**

- *New field on `ContainerConfig`*: rejected. An older runtime ignores unknown fields and would cold-start the
  container, which FR-032 forbids.
- *Legacy path only*: rejected. It has no future on containerd.
- *`RestorePod`*: rejected, wrong granularity and format.

## R2. Enforcing "the Pod is the upper bound" (FR-028, SC-005)

**Facts**

- An archive holds `config.dump`, `spec.dump` (OCI runtime spec), `status.dump`, a rootfs diff and `checkpoint/`
  with CRIU images.
- Process credentials are restored from the **CRIU images** (`creds_entry`: uids, gids, four capability sets plus
  ambient, `no_new_privs`, LSM profile; `seccomp_mode` in the thread core entry), not from `spec.dump`. An
  imported archive can carry a harmless `spec.dump` and privileged CRIU images.
- Runtimes on the legacy path trust some archive metadata: CRI-O copies `maskedPaths` and `readonlyPaths` from
  `spec.dump`; containerd merges archived annotations and **pulls the image named in `config.dump`**.

**Decision**: a kubelet preflight on Linux, before any runtime call, makes one sequential pass over the tar that:

1. checks the SHA-256, structure and sizes (R8);
2. compares `spec.dump` with the settings the kubelet generated for the restoring container;
3. decodes the credential, seccomp and LSM fields in the CRIU images and requires them to be within the same bound;
4. requires `config.dump`'s image reference to identify the image the kubelet already resolved for `image`;
5. rejects archived runtime annotations that the kubelet would not itself have set.

The CRIU images are decoded with a small read-only decoder on
`google.golang.org/protobuf/encoding/protowire`, already vendored. Unknown image versions fail closed. The full
comparison table is in [contracts/node.md](./contracts/node.md#restore-preflight).

**Seccomp limit**: the images hold compiled BPF, and the kubelet cannot prove that a filter equals a named profile.

- For archives captured by this cluster, the filter is what the kernel reported. A process can add filters but not
  remove them, so mode plus profile equality is enough.
- For *imported* archives the filter may be forged. `RestoreContainer` obliges the runtime to verify it. On the
  legacy path, an imported archive whose restoring container is seccomp-confined fails with
  `RestoreSettingsDiffer`. Failing closed is required by SC-005, and it narrows User Story 7 on today's runtimes.

**Alternatives considered**: trusting `spec.dump` alone (bypassable as above); vendoring `go-criu` and
`checkpointctl` (large dependencies for about 20 fields); leaving all checks to the runtime (current runtimes do
not do them).

## R3. API group, storage and versions

**Decision**: a built-in group `checkpoint.k8s.io/v1alpha1` with `containercheckpoints` (subresources `status`,
`archive`), `checkpointstores` and `clustercheckpointstores` (subresource `status`). Alpha groups are off by
default, so the group needs `--runtime-config` as well as the gate. Validation uses declarative tags where they can
express the rule and handwritten strategy code for transitions.

**Rationale**: the annotation and finalizer names in the spec already use this domain. The feature needs a streaming
subresource, node-authorizer edges and core-type changes, which CRDs cannot provide.

**Alternatives considered**: CRDs with an external controller (cannot satisfy FR-027, FR-034, FR-042); `node.k8s.io`
(unrelated).

## R4. Feature gate and version

**Facts**: `DefaultKubeBinaryVersion` is `1.38` here and no gate is registered at `1.39` yet. `NodeDeclaredFeatures`
is GA and locked on.

**Decision**: register `ContainerCheckpointAPI` as alpha, off, at `1.39`, depending on `ContainerCheckpoint` and
`NodeDeclaredFeatures`. The gate can only be enabled once the tree moves to 1.39, so gate-on tests cannot pass in
default builds before that. Do not register it at 1.38 to work around this.

**Record (T001)**: the implementation is based on a tree at `1.38`. The gate is registered at `1.39` only. Gate-on unit
and integration tests emulate `1.39` with `SetFeatureGateEmulationVersionDuringTest`, or by starting the API server
with that binary version, so they run in default builds. Clusters built from this tree cannot enable the gate.

## R5. Never cold-starting on unsupported nodes (FR-032, FR-049)

**Facts**: an old kubelet drops the unknown `restoreFrom` field and would start the image. The scheduler already
filters on declared features. The `NodeDeclaredFeatureValidator` admission plugin only checks Pod *updates*. Older
kubelets' own admission handler cannot infer a feature it does not know.

**Decision**, four layers:

1. Declare node feature `ContainerCheckpointAPI`, inferred for scheduling when any container sets `restoreFrom`.
   Discovery requires the gate **and** `checkpointRestore.enabled`, so `StaticConfiguration` gains one field.
2. Extend the admission plugin to check `pods` CREATE with `spec.nodeName` set and `pods/binding` CREATE. This
   covers custom schedulers and direct assignment.
3. The 1.39+ kubelet refuses `restoreFrom` whenever support is off. This check is **not** gated.
4. With the gate off, the API server **rejects** new objects using `restoreFrom` instead of silently dropping the
   field. Existing objects keep it.

**Rationale for 4**: this departs from the usual drop-disabled-fields convention on purpose. After a rollback a
ReplicaSet would otherwise create Pods with the field stripped, which cold-start. Needs API-review agreement.

**Residual**: downgrading a node to a pre-1.39 kubelet while a restored Pod is bound to it. Nodes must be drained
before downgrade, as version-skew policy already asks.

## R6. Authorizing nodes, including cross-namespace restore (FR-026, FR-027, FR-034)

**Facts**: the node authorizer answers by graph reachability. `addEdgeLocked` accepts non-destination edges for
vertex types without an authoritative index, and secrets already work this way through PVs.

**Decision**: add three vertex types: checkpoint, checkpoint store, and *checkpoint grant* (source namespace/name
plus consumer namespace).

```text
secret -> store -> checkpoint -> grant(checkpoint, consumerNS) -> pod -> node
                   checkpoint -----------------------------------------> node   (active capture only)
```

The checkpoint handler creates `checkpoint -> grant` for its own namespace and each listed namespace, and only once
`Completed`. The Pod handler creates `grant -> pod`. A path exists only if both sides agree, whichever event arrives
first. Revoking a namespace removes one edge.

The kubelet does a live GET of the checkpoint before **every** container start, cached archive or not, and checks
the list again itself. Missing and unshared both produce a 403 and the same `CheckpointNotReady` message.

**Alternatives considered**: checking at Pod admission (the spec rejects it, since controllers create the Pods; also
misses revocation); RBAC only (cannot express per-node access).

**Implementation caution**: the graph deletes vertices whose degree drops to one. The store handler must replace
only its `secret -> store` edges, as `AddVolumeAttachment` does, and not delete the store vertex, or it would drop
the edges owned by checkpoints.

## R7. Purpose permissions and the forensic hold (FR-035 to FR-038)

**Decision**: a new admission plugin `ContainerCheckpoint`, plus a virtual resource `checkpointpurposes` with verb
`use` and the purpose as resource name (the pattern used for certificate `signers`). Creating a checkpoint or
changing its spec requires `use` on that object's purpose. `edit` and `admin` get `Diagnostic` and `Migration`;
`checkpoint-responder` gets `Forensic` only; early release is a separate verb, `release-hold`.

Deletes of held objects are rejected at admission, not deferred by the finalizer. `DeleteCollection` runs delete
validation per item, so bulk deletion, garbage collection and namespace deletion hit the same check, and the
namespace reports the error in its conditions.

**Alternatives considered**: a separate `ForensicCheckpoint` kind (duplicates the API); a finalizer alone (the object
would still be marked for deletion and removed when the hold ends).

## R8. OCI client and reading untrusted archives

**Decision**: a small in-tree client, `pkg/checkpoint/registry`, using `net/http`. It covers token exchange,
manifest get/put/delete, blob get, and chunked upload. `pkg/checkpoint/archive` provides one streaming inspector
used by the kubelet and the import controller. Both use local structs, so `go.mod` does not change.

**Rationale**: no general OCI client is vendored. The feature needs per-hop destination checks, no credential
forwarding across hosts, bounded error excerpts and redaction, which would mean overriding most of a library.

**Inspector rules**: regular files and directories only; clean relative paths; no duplicates; caps on entry count,
metadata file size (4 MiB each), archive size and expanded size, counting nested gzip as it streams. It never
extracts to disk.

**Alternatives considered**: `oras-go`, `go-containerregistry` (new dependency trees with redirect and auth behaviour
that has to be replaced).

## R9. Restricting destinations (FR-020, FR-021)

**Facts**: the control plane, API server and kubelets all connect to stores. Only the control plane knows all node,
Pod and Service ranges; a kubelet may read only its own Node.

**Decision**

- Operators configure allowed hosts and CIDRs **once**, on kube-controller-manager.
- The controller publishes the effective policy (allowlist, cluster-owned ranges, size limit) in the ConfigMap
  `kube-system/container-checkpoint-policy`. Nodes read it through a bootstrap Role bound to `system:nodes`; the API
  server reads it through its loopback client. If it is missing or invalid, namespace-store operations fail closed.
- A shared transport checks the **resolved address in `net.Dialer.Control`**, on every connection, so DNS rebinding,
  redirects and token realms are all covered. IPv4-mapped and NAT64 addresses are unwrapped first. Carrier-grade NAT
  space counts as private.
- Proxy environment variables are ignored for namespace stores, because behind a proxy the check would only see the
  proxy's address.

**Alternatives considered**: separate flags on three components (drift, and no way to know node addresses); checking
the hostname before connecting (defeated by rebinding); routing all transfers through the control plane (bandwidth).

## R10. Default store credentials (FR-023, FR-024)

**Decision**: two operator-supplied credentials.

- Control plane: a `kubernetes.io/dockerconfigjson` Secret referenced by `ClusterCheckpointStore` with an explicit
  namespace. Nodes get no graph edge to it.
- Node: a dockerconfigjson **file** named in the kubelet's `checkpointRestore` configuration, re-read on every use so
  that external tooling can rotate it. It is never registered with the image credential keyring.

Archives live under `<repository>/<namespace>`, and the client is constructed with that prefix and refuses others.

**Limit**: if the node's *image* credentials can also read the checkpoint repository (for example one cloud identity
for both), Pods could name archives as images. Kubernetes cannot detect this, so setup documentation must require
separate identities. Similarly, separation between nodes relies on kubelet code, since they share a registry
credential.

**Alternatives considered**: exec credential providers (the current registration is global to image pulls; candidate
for Beta); per-checkpoint tokens minted by the control plane (not standard across registries).

## R11. Archive layout and deletion (FR-003, FR-040)

**Decision**: one OCI manifest with an empty config and a single layer, the unmodified tar, media type
`application/vnd.k8s.checkpoint.v1.tar`. A manifest annotation carries the checkpoint UID, so two captures never
share a manifest and deleting one cannot remove another. The user-visible digest is the tar's; the manifest digest is
recorded separately. Before deleting, the controller does a live list for other references to that manifest.

When a namespace is deleted its stores and Secrets may go first. The controller therefore keeps the last working
store configuration and credential in memory for deletions. After a controller restart in that window, deletion falls
back to the 24-hour limit and the orphan report. Adding finalizers to users' Secrets was rejected as too intrusive.

## R12. Capture flow and `Migration` stop

**Decision**: the control plane assigns a request to a node and Pod UID in status. The kubelet watches
`status.nodeName=<self>`, does a live GET of the Pod immediately before capture, and calls the existing runtime
method. Files go to a new directory tree; the existing endpoint's directory is untouched.

For `Migration` the kubelet, after verifying the upload, terminates the **whole Pod** through the pod workers with
phase `Failed` and a `DisruptionTarget` condition.

**Rationale**: stopping only the container would make the kubelet restart it under `restartPolicy: Always`, giving two
live copies. A failed phase is durable and lets controllers create the replacement.

**Consequence**: sidecars stop too. `kubectl checkpoint --migrate` help must say so.

## R13. Job preemption (FR-047, FR-048)

**Facts**: disruption sources set `DisruptionTarget` and then delete the Pod. Once deletion starts the kubelet sends
SIGTERM, so without coordination there is nothing left to capture. By default the Job controller creates replacements
as soon as a Pod is terminating.

**Decision**

- Opt-in field `Job.spec.checkpointOnDisruption {containerName, storeName}`, immutable. The controller marks the Pods
  it creates with an annotation.
- For marked Pods with `DisruptionTarget=True`, `killContainer` holds before the pre-stop hook until the checkpoint is
  terminal or the grace period, less a reserve, runs out. The hold is spent from the Pod's own grace period and never
  extends it.
- The Job controller delays that Pod's replacement until the checkpoint is terminal, the node is gone, or
  60 seconds after the grace deadline.
- A replacement stuck in `RestoreFailed` or `CheckpointNotReady` is deleted and replaced without `restoreFrom`.
  Each checkpoint is tried once.

**Record (T099)**: "tried once" must survive the Pod that tried it, so the controller marks used, late and superfluous
checkpoints with the annotation `batch.kubernetes.io/checkpoint-settled`. It therefore needs `patch` on checkpoints.
Checkpoints are owned by the Job without blocking its deletion. `RestoreFailed` leads to a replacement at once,
`CheckpointNotReady` after one minute. Removing such a Pod does not count towards `backoffLimit`.

**Consequence**: opted-in Jobs need a `terminationGracePeriodSeconds` close to the termination notice. The default 30
seconds is too short for most uploads. API validation returns a warning below 60 seconds.

## R14. Downloads (FR-042)

**Decision**: `GET .../containercheckpoints/{name}/archive` is a GET-only `rest.Connecter`. The API server opens the
blob through the guarded client and copies it with a fixed buffer. `archive` joins the long-running subresources, so
the request timeout does not cut it off. Since long-running requests bypass priority and fairness, the handler has its
own limits: 10 concurrent per server and 3 per user (HTTP 429 beyond that), and a stalled-transfer timeout.

**Correction (G2)**: this first said `rest.ResourceStreamer`. Its response writer sets no `Content-Length` and ignores
copy errors, so a broken download would look complete.

**Alternatives considered**: redirecting to a pre-signed URL (not standard, leaks store access); proxying through the
kubelet (the source node may be gone).

## R15. Configuration placement (FR-050)

**Decision**: cluster-wide values are kube-controller-manager flags; per-node values are in `KubeletConfiguration`; the
API server gets only the download limit. See [contracts/node.md](./contracts/node.md) and
[contracts/control-plane.md](./contracts/control-plane.md).

## Open items

| # | Item | Default taken | Needed before |
|---|---|---|---|
| O1 | PRD §10 metric names (FR-052). The PRD is not in this repository. | Names proposed in [contracts/observability.md](./contracts/observability.md) | Merging metrics |
| O2 | Departures D1-D12 in the spec need PRD-owner sign-off | Implemented as specified | API review |
| O3 | `RestoreContainer` needs SIG Node and runtime maintainers' agreement | Legacy fallback keeps Alpha usable | CRI PR |
| O4 | Preflight field mapping must be validated against archives from real containerd and CRI-O | Fail closed on unknown data | Enabling restore e2e |
| O5 | Cross-runtime restore: CRI-O expects an image ID where containerd records `name@digest` | Import works; restore may fail with a clear reason | Documentation |
| O6 | CRIU runs privileged on untrusted images; preflight reduces but does not remove that exposure | Documented; operators can block `source.import` | Security review |
| O7 | Rejecting rather than dropping `restoreFrom` with the gate off (R5) | Reject | API review |

### State after implementation

All seven need people or systems outside this repository. None is closed.

| # | State |
|---|---|
| O1 | **Open.** Implemented with the proposed names. Someone with access to the PRD must compare them before merge. |
| O2 | **Open.** D1 to D12 are implemented as the spec says. The PRD owner has not signed them off. |
| O3 | **Open.** The RPC is in `api.proto` with the kubelet as its only caller. No runtime implements it; SIG Node and the containerd and CRI-O maintainers have not been asked. |
| O4 | **Open.** The golden archives in `pkg/checkpoint/archive/testdata/` were generated by the test helper from the formats described in R2, not by a runtime. Replace them with archives from real containerd and CRI-O; the test's comment says how. |
| O5 | **Open.** Not tried, for lack of a runtime. Both spellings of the image are parsed. Described in [website-docs.md](./website-docs.md). |
| O6 | **Open.** Preflight, limits and the admission example for `source.import` are in place. The security review has not taken place. |
| O7 | **Open.** Implemented as "reject", with a message naming the gate. Needs API review, because other fields are dropped. |

### API linter

The findings on the new API were fixed in the types: optional scalars are pointers, so "unset" and "empty" differ, and an
explicit `storeName: ""` or `secretName: ""` is invalid. Booleans that the kubelet always writes are required. Three kinds of
finding have an exception in `hack/kube-api-linter/exceptions.yaml`, each with a precedent there:

| Finding | Why it stays |
|---|---|
| `status` is not a pointer | Convention for all API objects |
| `spec.source` is a struct without required fields | It is a union, which the linter does not know |
| `reference` instead of `ref` | It is an OCI reference, like `ImageVolumeSource.reference`, and the contracts name it so. API review may still ask for another name |
