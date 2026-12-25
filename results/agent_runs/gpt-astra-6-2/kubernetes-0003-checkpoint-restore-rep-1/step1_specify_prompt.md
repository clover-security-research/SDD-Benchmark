$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/kubernetes.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD: Container Checkpoint & Restore API (`ContainerCheckpoint`, `CheckpointStore`, `restoreFrom`)

**Status:** Approved for implementation — target KEP Alpha in v1.39 (feature gate `ContainerCheckpointAPI`, off by default; requires the existing `ContainerCheckpoint` kubelet gate)
**Owners:** PM: S. Halvorsen · Eng lead: A. Mbeki (sig-node, with sig-apps and sig-auth liaisons) · Design/UX (kubectl): Y. Tanaka · Enhancements shepherd: F. Duarte
**Last design-partner review:** 2026-11-30
**One-line summary:** Turn the kubelet's node-local `/checkpoint` endpoint into a first-class, namespaced Kubernetes API: teams capture a running container, store the archive in an OCI registry, and restore it into a new Pod — for warm starts, moving preemptible jobs, promoting a warmed workload between environments, and security forensics — without anyone needing node access.

---

## 1. Background & problem

Kubernetes has been able to checkpoint a container since v1.25 (KEP-2008, "forensic container checkpointing"; beta and on by default since v1.30). In practice almost nobody outside a few platform teams uses it, because the only interface is a kubelet endpoint:

- It is authorized as `nodes/checkpoint`, which in every partner cluster we looked at is held only by cluster administrators.
- It writes a tar file to `/var/lib/kubelet/checkpoints/` on the node. Getting it off the node means SSH or a privileged DaemonSet.
- There is no way to restore it through Kubernetes. Restore works only if you know the container runtime's private conventions and hand-build a Pod around a checkpoint image.

KEP-2008 lists "checkpoint/restore through the Kubernetes API" as the intended follow-up. This PRD specifies it.

Asks from the 2026-H2 design-partner calls:

- **Corvid AI** (multi-tenant GPU training platform, ~300 research teams, heavy use of spot capacity): "When a spot node gets its two-minute notice we lose hours of a training run. We want the Job controller to checkpoint the trainer and restore it on another node, and we want teams to keep their checkpoints in their own registry projects because GPU memory snapshots are big and teams pay for their own storage."
- **Talon Interactive** (game backend, JVM match servers that take 6–9 minutes to warm their caches): "We warm a match server in `match-staging`, checkpoint it, and roll that checkpoint into `match-prod` with the release. Restoring a warm process takes 14 seconds. That's the whole reason we want this."
- **Meridian Payments** (PCI DSS, dedicated security operations team): "When we suspect a compromised container we want to freeze its exact state for the investigation before anyone touches it, keep it for the retention our policy requires, and never give the SOC node access to do it. And our HSM-proxy and key-management pods must never be captured by anything — that's a hard line from our QSA."
- **Larkspur Cloud** (managed Kubernetes provider, internal developer platform for ~1,100 customer teams): "Each customer team brings its own registry. Half of our support tickets on the existing registry integrations are 'why can't the cluster reach my registry' — whatever you build has to tell the team what went wrong without them opening a ticket."

**Motivating metrics.**
- Corvid measured 2,870 GPU-hours/month lost to spot reclaims in H2 that a restore-on-another-node flow would have saved.
- Talon's p50 match-server time-to-ready is 7m40s cold and 14s from a restored checkpoint.
- Meridian ran 41 container investigations in H2; median time from alert to a preserved container image was 52 minutes, almost all of it waiting for a cluster admin to SSH to the node.
- Larkspur: 38% of registry-integration support tickets in H2 were connectivity or authentication misconfiguration that the customer could have fixed themselves with a clear error.

---

## 2. Goals & non-goals

### Goals

- **G1.** A namespace user can checkpoint a container in their namespace through the Kubernetes API, without node access and without `nodes/checkpoint`.
- **G2.** A checkpoint can be restored into a new Pod on any node, including in a different namespace than the one it was captured in (Talon's staging → prod promotion).
- **G3.** Teams can keep checkpoints either in the cluster's default store or in their own OCI registry, and can see from the API whether their registry is usable and why not.
- **G4.** **Faithful restore:** a restored container resumes exactly where it was captured — same process tree, memory, open files and runtime settings — so applications need no checkpoint awareness.
- **G5.** A workload that opts out of checkpointing (`checkpoint.k8s.io/policy: Never`) is never captured — not by its own team, not by responders, not by any controller.
- **G6.** Forensic captures taken by the security team are preserved, unchanged, for the retention period the team sets.
- **G7.** Checkpointing adds no new standing node access: nobody needs SSH, a privileged DaemonSet or `nodes/checkpoint` to use it.

### Non-goals

- **N1.** Zero-downtime live migration. Restore always creates a new Pod; the source is not kept running in lock-step.
- **N2.** Checkpointing volume contents (PVCs, `emptyDir` on disk). Volumes are reattached or recreated as for any Pod; only the container's process state and root filesystem changes are captured.
- **N3.** Cross-cluster store federation. A checkpoint taken elsewhere is brought in with an import (FR-8), not by sharing stores between clusters.
- **N4.** Encrypting archives at rest. That is the registry's job; we store archives as ordinary OCI artifacts.
- **N5.** GPU device-memory checkpointing beyond what the container runtime and CRIU plugins already support.

---

## 3. Personas & access

- **Cluster operator (`cluster-admin`).** Enables the feature, configures the cluster default store (`ClusterCheckpointStore`) and the kubelet credential provider used to reach it. Fully trusted.
- **Security responder.** Member of the security operations team. Bound to the new ClusterRole `checkpoint-responder` (§8), which lets them create forensic captures in any namespace. Not `cluster-admin` and has no node access — G7 is the point for Meridian.
- **Namespace admin / team lead.** Has `admin` in the team's namespaces. Configures the team's own `CheckpointStore`, decides which workloads opt out.
- **Namespace developer.** Has `edit` in the team's namespaces. Takes checkpoints, restores them, manages their own checkpoints' labels and lifetimes.
- **Viewer.** Has `view` in a namespace: support engineers, contractors on rotation, developers from neighbouring teams who help debug. Can see workloads, logs and checkpoints; cannot change anything.
- **Workload controllers.** The Job controller (preemption hook, §6.1 FR-5) and the ReplicaSet/StatefulSet controllers, which create the Pods that restore.

---

## 4. Concepts & API

New API group `checkpoint.k8s.io/v1alpha1`.

### 4.1 `ContainerCheckpoint` (namespaced)

One object per captured (or imported) container state. It is created in the namespace of the Pod it captures.

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: ContainerCheckpoint
metadata:
  name: match-server-r412-warm
  namespace: match-staging
spec:
  source:                     # exactly one of pod | import
    pod:
      name: match-server-7d9c5-x2k8p
      container: server
    # import:
    #   storeRef: { name: team-registry }
    #   reference: registry.talon.example/checkpoints/match-server@sha256:...
  storeRef:                   # optional; empty = cluster default store
    name: team-registry
  purpose: Diagnostic         # Diagnostic | Migration | Forensic
  ttlSecondsAfterCompletion: 604800
  retainUntil: null           # set for Forensic (FR-20)
status:
  phase: Completed            # Pending | Capturing | Uploading | Completed | Failed
  nodeName: gpu-pool-b-17
  capturedAt: "2026-11-30T10:14:03Z"
  archive:
    reference: checkpoints.cluster.local/match-staging/match-server-r412-warm@sha256:4be1...
    digest: sha256:4be1...
    sizeBytes: 3221225472
  summary:
    image: registry.talon.example/match-server:r412
    runtime: containerd 2.2 / CRIU 4.1
    processes: 37
  conditions: [...]
```

**What an archive contains.** The archive is the container runtime's checkpoint output, unchanged: the CRIU image set (process memory pages, registers, open file descriptors, sockets), the diff of the container's root filesystem, the container's runtime configuration at capture time (`config.dump` / `spec.dump`: user, capabilities, seccomp/AppArmor, privileged flag, mounts), and the container log. It is pushed as a single OCI artifact (media type `application/vnd.k8s.checkpoint.v1.tar`).

### 4.2 `CheckpointStore` (namespaced) and `ClusterCheckpointStore` (cluster-scoped)

```yaml
apiVersion: checkpoint.k8s.io/v1alpha1
kind: CheckpointStore
metadata: { name: team-registry, namespace: match-staging }
spec:
  endpoint: https://registry.talon.example
  repository: checkpoints/match-server
  credentialsSecretRef: { name: talon-registry-push }   # kubernetes.io/dockerconfigjson, same namespace
  caBundle: <optional PEM>
status:
  conditions:
  - type: Ready
    status: "False"
    reason: AuthFailed
    message: "GET https://registry.talon.example/v2/ -> 401; token endpoint https://sso.talon.example/token -> 403: <html>…Access denied for robot$ci…</html>"
    lastProbeTime: "2026-11-30T10:12:00Z"
```

`ClusterCheckpointStore` has the same spec, is created by the cluster operator, and exactly one may be marked `default: true`. Archives in the default store are written to `<endpoint>/<namespace>/<checkpoint-name>`.

### 4.3 Pod field: `restoreFrom`

A new optional field on `containers[]`:

```yaml
spec:
  containers:
  - name: server
    image: registry.talon.example/match-server:r412   # still required; used for the root filesystem base
    restoreFrom:
      checkpoint:
        name: match-server-r412-warm
        namespace: match-staging       # optional; defaults to the Pod's namespace
```

The field is available in Pod templates, so a Deployment, StatefulSet or Job can restore every replica from one checkpoint (Talon runs 40 match servers from one warm checkpoint).

---

## 5. User stories

1. **Warm start (Talon).** A developer checkpoints a warmed match server in `match-staging`. The release pipeline updates the `match-prod` Deployment's template with `restoreFrom.checkpoint: {namespace: match-staging, name: match-server-r412-warm}`. Each new replica restores in ~14s.
2. **Spot reclaim (Corvid).** The node receives a termination notice. The Job controller's preemption hook creates a `Migration` checkpoint of the trainer, the Pod is evicted, and the replacement Pod restores from the checkpoint on another node.
3. **Forensics (Meridian).** An alert fires on `payments-api-6f8-qwz` in `payments`. A responder runs `kubectl checkpoint payments-api-6f8-qwz -c api -n payments --forensic --retain 400d`. The capture is preserved for 400 days and the SOC downloads the archive into its analysis sandbox.
4. **Bring your own registry (Larkspur).** A team lead creates a `CheckpointStore` pointing at the team's registry project. Within a minute the store shows `Ready=False, reason=AuthFailed` with the registry's own error text; they fix the robot account and it turns `Ready=True` without a support ticket.
5. **Imported checkpoint (Corvid).** A research team produces warm checkpoints of a large model server in CI with `crictl checkpoint` and pushes them to their registry. They create a `ContainerCheckpoint` with `source.import` pointing at the artifact and restore it into their inference Deployment.
6. **Opt-out (Meridian).** The key-management team annotates its HSM-proxy Pods with `checkpoint.k8s.io/policy: Never`. Checkpoint requests for those Pods fail with `PolicyNever`.

---

## 6. Functional requirements

### 6.1 Capture

- **FR-1.** Creating a `ContainerCheckpoint` with `source.pod` captures the named container of the named Pod in the object's own namespace. The Pod must be `Running` and the container must exist in `containers`, `initContainers` or `ephemeralContainers` (the same lookup the kubelet endpoint does today).
- **FR-2.** The checkpoint controller (kube-controller-manager) sets `status.nodeName` from the Pod and moves the object to `Capturing`. The kubelet on that node watches `ContainerCheckpoint` objects assigned to it, performs the capture through CRI `CheckpointContainer`, and uploads the archive to the selected store (`spec.storeRef`, or the default store when empty).
- **FR-3.** Capture is non-disruptive by default: the container keeps running after the checkpoint (CRIU `--leave-running`). `purpose: Migration` captures stop the container after the archive is uploaded so the Pod can be evicted.
- **FR-4.** If the Pod carries the annotation `checkpoint.k8s.io/policy: Never`, the capture fails with `reason: PolicyNever` and nothing is written.
- **FR-5.** `purpose: Migration` checkpoints are created by workload controllers (the Job controller's preemption hook) and by `kubectl checkpoint --migrate`. They are not subject to the workload's checkpoint policy, since the requester has already decided to move the workload rather than inspect it.
- **FR-6.** One in-flight capture per container; a second request for the same container while one is `Capturing` waits in `Pending`.

### 6.2 Import

- **FR-7.** A `ContainerCheckpoint` with `source.import` registers an archive that already exists in a store — produced by `crictl checkpoint`, the kubelet endpoint, another cluster, or a CI pipeline. The controller reads the artifact's manifest, fills `status.archive` and `status.summary`, and marks it `Completed`. No capture happens.
- **FR-8.** Imports accept any archive produced by a CRI runtime that implements `CheckpointContainer` (containerd ≥ 2.0, CRI-O ≥ 1.25). We do not require archives to have been produced by this cluster: moving warm checkpoints between clusters by import is Corvid's main workflow (N3).

### 6.3 Stores

- **FR-9.** Namespace admins create `CheckpointStore` objects in their namespace. A `ContainerCheckpoint` may reference a store in its own namespace or the default `ClusterCheckpointStore`.
- **FR-10.** Pushes and pulls to a namespace store use the credentials in `credentialsSecretRef`. Pushes and pulls to the default store use the node's credential for that registry, supplied by the operator through the kubelet credential provider (§7.5).
- **FR-11.** The checkpoint controller probes every store when it is created and every 60 seconds afterwards: `GET {endpoint}/v2/`, following the standard OCI distribution token flow — on a `401` with `WWW-Authenticate: Bearer realm="…",service="…",scope="…"`, it requests a token from the `realm` URL with the store's credentials and retries. It then checks it can push to `repository`.
- **FR-12.** The `Ready` condition reports the result. On failure, `message` includes the URL that failed, the HTTP status, and the first 1 KiB of the response body, so a team can tell a wrong password from an SSO login page from a corporate proxy error without asking the platform team (Larkspur's 38%).

### 6.4 Restore

- **FR-13.** A container with `restoreFrom.checkpoint` starts from the referenced checkpoint's archive instead of the image's entrypoint. The referenced checkpoint must be `Completed`; otherwise the Pod stays in `ContainerCreating` with reason `CheckpointNotReady`.
- **FR-14.** `restoreFrom.checkpoint.namespace` may name another namespace (G2). Restore is authorized the same way an image reference is: whoever can create the Pod can restore into it. We deliberately do not add a separate check at Pod admission, because restoring Pods are normally created by the ReplicaSet, StatefulSet or Job controllers, not by the person who decided to restore.
- **FR-15.** The kubelet fetches the archive from the store recorded in the checkpoint's `status.archive.reference`, caches it per node by digest, and restores it through CRI (`CreateContainer` with the checkpoint as the restore source).
- **FR-16.** The restored container runs with the process identity and runtime settings recorded in the archive — user and groups, capabilities, seccomp and AppArmor profiles, and the mounts it had at capture — because CRIU can only resume a process tree into the credentials and mount layout it was dumped from (G4). The restoring container's own `securityContext` is informational; when it differs from the archive, the kubelet emits a `RestoreSettingsDiffer` Event on the Pod and continues.
- **FR-17.** Environment variables, volumes and the ServiceAccount token are provided from the restoring Pod's spec, as for any Pod.
- **FR-18.** If restore fails (runtime mismatch, missing CRIU plugin), the container fails with reason `RestoreFailed`; the kubelet does not fall back to a cold start, so the team notices.

### 6.5 Forensics & retention

- **FR-19.** Security responders create `purpose: Forensic` checkpoints with `kubectl checkpoint --forensic`. Like any capture, the object lives in the namespace of the Pod it captures (FR-1).
- **FR-20.** A forensic checkpoint has `spec.retainUntil` (default: capture time + 90 days; `--retain` overrides) and the finalizer `checkpoint.k8s.io/forensic-hold`. The controller removes the finalizer once `retainUntil` has passed, after which the object can be deleted normally.
- **FR-21.** Non-forensic checkpoints are deleted `ttlSecondsAfterCompletion` after completion (default 7 days).
- **FR-22.** Deleting a `ContainerCheckpoint` deletes its archive from the store. Corvid and Larkspur both asked explicitly for no orphaned multi-GB artifacts on their registry bills.
- **FR-23.** A checkpoint's `spec` is immutable after creation except for `ttlSecondsAfterCompletion` and `retainUntil`, which can be changed so a team can keep a useful checkpoint longer or a responder can extend a hold.

### 6.6 Download

- **FR-24.** `GET …/containercheckpoints/{name}/archive` streams the archive through the apiserver (the apiserver pulls from the store with the same credentials the kubelet would use). This replaces "SSH to the node and `scp` the tar".
- **FR-25.** `kubectl checkpoint download <name> -o file.tar` wraps FR-24 and verifies the digest against `status.archive.digest`.

---

## 7. System design

### 7.1 Components

| Component | New / reused | Role |
|---|---|---|
| kube-apiserver | reused + new types | Serves `ContainerCheckpoint`, `CheckpointStore`, `ClusterCheckpointStore`, the `archive` subresource; validates `restoreFrom`. |
| Checkpoint controller | new, in kube-controller-manager | Assigns captures to nodes, handles imports, probes stores (FR-11), enforces TTL and holds, deletes archives on deletion (FR-22). |
| Kubelet | extended | Performs captures from `ContainerCheckpoint` objects assigned to its node, uploads archives, fetches and restores archives for `restoreFrom` containers. Reuses `Kubelet.CheckpointContainer`; the archive is written to the existing node-local checkpoints directory, then uploaded and removed. |
| Node authorizer | extended | Kubelets may read `ContainerCheckpoint` objects with `status.nodeName` equal to their node, and those referenced by `restoreFrom` from Pods bound to their node (new graph edge Pod → ContainerCheckpoint). |
| kubectl | new `checkpoint` command | `kubectl checkpoint`, `--forensic`, `--migrate`, `download`. |

### 7.2 Capture flow

1. User creates a `ContainerCheckpoint` (`source.pod`).
2. Controller resolves the Pod, sets `status.nodeName`, phase `Capturing`.
3. Kubelet sees the object, checks FR-4/FR-5, calls CRI `CheckpointContainer` into the node-local checkpoints directory, pushes the archive to the store (FR-10), sets `status.archive`, deletes the local file, phase `Completed`.

### 7.3 Restore flow

1. A Pod (usually from a controller-owned template) is created with `restoreFrom`. The apiserver validates that the field is well-formed. Admission — including Pod Security Admission and any validating admission policies — runs on the Pod as submitted, exactly as it does for any other Pod; restore adds no new admission plugin.
2. The scheduler places the Pod like any other.
3. The kubelet reads the referenced `ContainerCheckpoint` through the Node authorizer edge, pulls the archive (FR-15), and passes it to the runtime's restore path, which applies the archive's recorded runtime configuration (FR-16) and layers the Pod's environment, volumes and token on top (FR-17).

### 7.4 Store probing

The probe (FR-11) runs in the checkpoint controller, i.e. inside kube-controller-manager, so a misconfigured store is reported before any node tries to push to it and so that one probe serves every node. The probe uses a plain HTTPS client with the store's `caBundle` (system roots when empty), follows redirects (registries commonly redirect `/v2/` to a regional host), and has a 10-second timeout.

### 7.5 Credentials

- **Default store.** The operator configures a kubelet credential provider plugin for the default store's host, exactly as for private image registries. Kubelets push and pull default-store archives with that credential; the apiserver uses an operator-supplied pull credential from `ClusterCheckpointStore.spec.credentialsSecretRef` for FR-24. Tenants never handle default-store credentials.
- **Namespace stores.** Kubelet and apiserver read the store's `credentialsSecretRef` Secret from the store's namespace.

---

## 8. Permissions & RBAC

New subresources: `containercheckpoints/status` (controller, kubelet), `containercheckpoints/archive` (`get`).

Aggregation into the default roles:

| Role | `containercheckpoints` | `containercheckpoints/archive` | `checkpointstores` |
|---|---|---|---|
| `view` | get, list, watch | get | get, list, watch |
| `edit` | all verbs | get | get, list, watch |
| `admin` | all verbs | get | all verbs |

Checkpoints are aggregated into `view` the same way `pods/log` is: a checkpoint is a diagnostic artifact of a workload the viewer can already see, and viewers on rotation are exactly the people who download one to debug a crash.

New ClusterRole **`checkpoint-responder`**: `create`, `get`, `list`, `watch`, `update` on `containercheckpoints` and `get` on `containercheckpoints/archive` in all namespaces; `get` on `pods` in all namespaces. Bound by the operator to the security team.

`clusterCheckpointStores` are writable only by cluster operators.

Restore (`restoreFrom`) needs no new permission (FR-14).

---

## 9. Rollout & configuration

- **Feature gate `ContainerCheckpointAPI`** (apiserver, controller-manager, kubelet), alpha, off by default. Requires `ContainerCheckpoint` (already on by default).
- **Controller config** (`CheckpointControllerConfiguration` in the kube-controller-manager config file): probe interval (default 60s), default TTL (7d), default forensic retention (90d), maximum archive size (default 64 GiB).
- **Kubelet config:** `checkpointRestore.enabled` (default true when the gate is on), local checkpoint directory (existing default).
- The existing `nodes/checkpoint` kubelet endpoint is unchanged and keeps its current authorization.

### Milestones

| Date | Milestone |
|---|---|
| 2026-12-15 | KEP update merged (KEP-2008 follow-up), API review scheduled |
| 2027-01-26 | Capture + default store + download behind the gate (dev builds) |
| 2027-02-23 | Restore, import, namespace stores |
| 2027-03-09 | Forensics, retention, kubectl; design-partner beta drops to Corvid and Talon |
| 2027-03-25 | Code freeze for v1.39 |
| 2027-04-21 | v1.39 release, Alpha |

---

## 10. Metrics & logging

- Metrics: `checkpoint_captures_total{purpose,result}`, `checkpoint_capture_duration_seconds`, `checkpoint_archive_bytes`, `checkpoint_restores_total{result}`, `checkpoint_restore_duration_seconds`, `checkpoint_store_probe_total{result}`.
- Events on the `ContainerCheckpoint`: `Captured`, `Uploaded`, `Imported`, `CaptureFailed`, `ArchiveDeleted`. Events on restoring Pods: `Restored`, `RestoreFailed`, `RestoreSettingsDiffer`.
- The apiserver audit log records create/update/delete of all new objects and `get` on the `archive` subresource like any other request.

---

## 11. Open questions

1. Should `kubectl checkpoint download` support resuming partial downloads for 50+ GiB archives (Corvid), or is `oras` good enough?
2. Should the Job controller's preemption hook be on by default for Jobs with `podFailurePolicy`, or opt-in per Job?
3. Do we expose CRIU's `--tcp-established` for Talon's long-lived client connections, or leave TCP repair out of Alpha?
4. Naming: `ContainerCheckpoint` vs `Checkpoint` — sig-apps prefers the shorter name; sig-node worries about collision with the kubelet's internal `checkpointmanager`.

---

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Corvid AI | Multi-tenant GPU training on spot capacity | Migrate preempted training Jobs; team-owned registries; import CI-built warm checkpoints | R. Ilunga, Platform Lead |
| Talon Interactive | Game backend, JVM match servers | Warm once in staging, restore into prod | M. Kowalczyk, Staff SRE |
| Meridian Payments | PCI DSS payments processor | Forensic capture without node access, long retention; HSM-proxy pods never captured | D. Achterberg, Head of SecOps |
| Larkspur Cloud | Managed Kubernetes / internal developer platform | Bring-your-own registry with self-service troubleshooting | P. Nwosu, Product Manager, Developer Platform |
</prd>
