# Phase 0 Research: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-api` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every open point below was decided here. Each entry is
written as Decision / Rationale / Alternatives considered. Items marked **(API review)** should be raised
explicitly in the KEP-2008 follow-up update.

---

## R1. Where the new API lives

**Decision**: New built-in API group `checkpoint.k8s.io`, version `v1alpha1`, implemented in-tree:

- External types: `staging/src/k8s.io/api/checkpoint/v1alpha1/`
- Internal types, defaults, validation, install: `pkg/apis/checkpoint/`
- Registry/strategies: `pkg/registry/checkpoint/{containercheckpoint,checkpointstore,clustercheckpointstore,checkpointshare}/`
  and `pkg/registry/checkpoint/rest/storage_checkpoint.go`
- Wiring: `pkg/controlplane/instance.go`, `pkg/controlplane/apiserver/aggregator.go` (priority entry for the new
  group/version), `pkg/api/testing` round-trip fixtures, `hack/lib/init.sh` group list, generated clients,
  listers, informers and applyconfigurations under `staging/src/k8s.io/client-go/`.

**Rationale**: The `restoreFrom` field lives on `core/v1 Container`, the node authorizer needs typed access to the
objects (it cannot see CRDs), and the kubelet, kube-controller-manager and API server all need the types. That
rules out a CRD/out-of-tree controller. `storagemigration.k8s.io` and `coordination.k8s.io/v1alpha2` are recent
precedents for a new group/version in this layout. Alpha groups are disabled by default via `--runtime-config`,
which matches FR-040.

**Alternatives considered**:
- *CRDs + out-of-tree controller*: cannot add a core Pod field, cannot be authorized by the node authorizer, and the
  PRD targets in-tree Alpha.
- *Put the types in `core/v1`*: core is closed to new top-level kinds of this sort; a dedicated group can graduate
  independently.

---

## R2. Feature gates

**Decision**: Add `ContainerCheckpointAPI` to `pkg/features/kube_features.go` (Alpha, default false, `1.39`), with a
dependency on `ContainerCheckpoint` declared in the gate-dependency map (the same file already declares dependencies;
see `ContainerCheckpoint: {}` at the bottom of the file). The gate guards:

- API server: registration of `checkpoint.k8s.io/v1alpha1` storage, the `archive` subresource, the
  `ContainerCheckpoint` admission plugin, and `restoreFrom` via the usual `dropDisabledPodFields` pattern in
  `pkg/api/pod/util.go` (field dropped on create when disabled, kept on update if already in use).
- kube-controller-manager: the `checkpoint-controller`, `checkpoint-store-controller` and the Job controller's
  migration path.
- kubelet: the capture worker, the restore path, the archive cache.

When the gate is disabled on a kubelet that sees a Pod with `restoreFrom`, the container stays waiting with
`RestoreDisabled` (spec edge case) instead of starting cold.

**Rationale**: Standard alpha gating; matches FR-040 and the "feature gate disabled after objects exist" edge case.

**Alternatives considered**: Reusing `ContainerCheckpoint` (already Beta, on by default) — would ship new API surface
on by default, which is not allowed for an Alpha.

---

## R3. Capture mechanism on the node

**Decision**: Reuse the existing `Kubelet.CheckpointContainer` → `kubeContainerRuntime.CheckpointContainer` →
CRI `CheckpointContainer` path (`pkg/kubelet/kubelet.go`, `pkg/kubelet/kuberuntime/kuberuntime_manager.go`). Refactor
`Kubelet.CheckpointContainer` so the output location is a parameter; the HTTP handler in
`pkg/kubelet/server/server.go` keeps calling it with today's `checkpoints` directory and file name, so the
`nodes/checkpoint` endpoint is byte-for-byte unchanged (FR-039). The new capture worker writes to a separate
kubelet-owned directory `<root-dir>/checkpoint-api/` (mode 0700), which the kubelet empties on startup (orphan
cleanup after restart).

The CRI `CheckpointPod`/`RestorePod` RPCs already in `api.proto` are pod-level and tied to a different KEP; they are
not used.

**Rationale**: No CRI change keeps FR-010 (containerd ≥ 2.0, CRI-O ≥ 1.25) achievable. A separate directory keeps
the existing endpoint's semantics and avoids deleting files an operator created by hand.

**Alternatives considered**: A new CRI RPC that streams the archive directly to a registry — cleaner, but requires
runtime changes and would break FR-010.

---

## R4. Archive format and storage in the registry

**Decision**: Store each archive as a single-layer OCI image in the "checkpoint image" format that both CRI-O and
containerd already restore from:

- Layer: the runtime's checkpoint tar, unchanged, media type `application/vnd.oci.image.layer.v1.tar`.
- Config: minimal OCI image config with `architecture`/`os` set from the node.
- Manifest annotations: `io.kubernetes.cri-o.annotations.checkpoint.name` (container name; required by CRI-O to
  recognise a checkpoint image), plus `checkpoint.k8s.io/runtime`, `checkpoint.k8s.io/runtime-version`,
  `checkpoint.k8s.io/image`, `checkpoint.k8s.io/source-pod-uid`.
- `status.archive.reference` = `<endpoint>/<repository>[/<namespace>/<name>]@sha256:<manifestDigest>`.
- `status.archive.digest` = `sha256:` digest of the **layer** (the tar the user downloads), so the CLI can verify
  the downloaded file directly (FR-035). The manifest digest is part of the reference.

Default-store layout: `<repository>/<namespace>/<checkpoint-name>` with tag `<checkpoint-uid>`. Namespace stores:
`<repository>` with tag `<namespace>-<checkpoint-name>-<uid-prefix>`.

**Rationale**: Restoring from a checkpoint image via the ordinary `PullImage` + `CreateContainer` CRI calls is the
documented KEP-2008 restore path for both supported runtimes, so no CRI change is needed for restore either. Pulling
by digest gives digest verification and per-node caching by digest for free (the runtime's image store), which
covers most of FR-021.

**Alternatives considered**: OCI artifact with a custom `artifactType` — not restorable by runtimes without
re-packing on the node; raw tar in blob storage (S3) — PRD fixes OCI registries.

---

## R5. OCI registry client

**Decision**: Write a small in-tree OCI distribution client in `pkg/checkpoint/registry/` using `net/http` and
`github.com/opencontainers/image-spec` (already in `go.mod` as indirect; becomes direct via
`hack/pin-dependency.sh` + `hack/update-vendor.sh`) and `github.com/distribution/reference` (already direct). Scope:
`/v2/` ping, Bearer/Basic token exchange (RFC 6750 `WWW-Authenticate` challenge), monolithic and chunked blob upload,
manifest PUT/GET/DELETE, blob GET as a stream, blob-mount check for refcounted deletes. It takes credentials as a
`docker-registry`/`dockerconfigjson` Secret (same format as image pull secrets, parsed with the existing
`pkg/credentialprovider` helpers) and an optional CA bundle.

Every `http.Client` it builds uses the egress guard from R6.

**Rationale**: No registry client is vendored today (`vendor/github.com` has no `go-containerregistry`, `oras`, or
`containers/image`). Those libraries pull in large dependency trees for ~600 lines of protocol the feature actually
needs, and dependency additions to k/k carry review cost. The needed subset of the distribution spec is stable.

**Alternatives considered**: `github.com/google/go-containerregistry` — best-in-class, but big transitive tree and
its own redirect/transport handling that would have to be wrapped anyway for R6. Kept as a fallback if API review
prefers it.

---

## R6. SSRF protection for probes, uploads, imports and downloads (FR-015, SC-010)

**Decision**: New package `pkg/checkpoint/egress/` providing a guarded `http.Transport`:

- `net.Dialer.Control` checks the **resolved** IP of every connection (defeats DNS rebinding and covers redirects
  and token-service URLs, because every hop must dial). Denied by default: loopback (`127.0.0.0/8`, `::1`),
  link-local (`169.254.0.0/16`, `fe80::/10`, which includes `169.254.169.254` and `fd00:ec2::254`), unspecified,
  multicast, plus operator `--checkpoint-store-denied-cidrs` (e.g. the cluster's Service and Pod CIDRs, or all of
  RFC 1918). Operator `--checkpoint-store-allowed-cidrs` carves exceptions out of the operator-denied ranges (e.g. an
  in-cluster registry's address); it can never re-allow loopback or link-local. The same flags exist on
  kube-apiserver, kube-controller-manager and the kubelet config, since all three make store requests.
- `http.Client.CheckRedirect` caps redirects (default 5) and refuses scheme downgrade https→http.
- Proxy from environment is disabled for this transport (`Proxy: nil`) so the check applies to the real destination.
- Blocked requests return a typed `*egress.DestinationNotAllowedError{Host}`; callers map it to
  `DestinationNotAllowed` and never attach response content.
- Response excerpt helper: reads ≤ 1 KiB, strips control characters, and redacts `Authorization`/token values before
  the message goes into status (FR-014).

Used in kube-controller-manager (probe, import verification, archive deletion), API server (download) and kubelet
(upload, restore inspection).

**Rationale**: The probe and download run in control-plane processes against tenant URLs; checking at dial time is
the only check that cannot be bypassed by DNS or redirects. There is no reusable helper for this in the tree (the
only link-local checks are in Service/Node IP validation).

**Alternatives considered**: Validating the endpoint URL only at admission — bypassed by DNS rebinding, redirects and
registry-supplied token realms. Egress selector (`konnectivity`) — not designed for per-request destination policy.

---

## R7. Authorization model for purposes, forensics and downloads (FR-027, FR-036, FR-037)

**Decision**: RBAC cannot discriminate on a spec field, so purpose is authorized through a virtual resource, following
the `certificates.k8s.io/signers` precedent:

- Virtual resource `checkpoint.k8s.io/containercheckpointpurposes`, resourceNames `Diagnostic`, `Migration`,
  `Forensic`, verbs:
  - `capture` — required (in addition to normal RBAC on `containercheckpoints`) to create, update or delete a
    checkpoint of that purpose.
  - `download` — required (in addition to `get` on `containercheckpoints/archive`) to download an archive of that
    purpose.
- Checked by a new admission plugin `ContainerCheckpoint` (`plugin/pkg/admission/checkpoint/`) for create/update/
  delete, and by the `archive` subresource handler for downloads.
- Aggregated roles (`plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`):
  - `view`: get/list/watch on `containercheckpoints`, `checkpointstores`, `checkpointshares`.
  - `edit`: all verbs on `containercheckpoints`, get on `containercheckpoints/archive`, `capture`+`download` on
    purposes `Diagnostic`, `Migration`; read on stores and shares.
  - `admin`: `edit` plus all verbs on `checkpointstores`, `checkpointshares`.
  - New ClusterRole `checkpoint-responder`: create/get/list/watch/update/patch/delete on `containercheckpoints`,
    get on `containercheckpoints/archive`, `capture`+`download` on purpose `Forensic`, get/list/watch on `pods`.
    Because `capture` is granted only for `Forensic`, the RBAC verbs on `containercheckpoints` cannot be used for
    other purposes; `delete` is only effective once the hold has expired (R8).
  - Controller role `system:controller:checkpoint-controller` and the Job controller get `capture` on `Migration`.

**Rationale**: Gives exactly the table in FR-036/FR-037 using standard authorizers (works with RBAC, webhook and
ABAC), visible in `kubectl auth can-i`, and auditable.

**Alternatives considered**: Separate kinds per purpose (`ForensicCheckpoint`) — duplicates the API; a field-level
ValidatingAdmissionPolicy shipped by default — VAP cannot do authorizer checks on custom verbs as cleanly, and
built-in invariants should not depend on removable policy objects.

---

## R8. Forensic hold and extend-only retention (FR-028, FR-029, FR-033)

**Decision**:
- The admission plugin adds finalizer `checkpoint.k8s.io/forensic-hold` on create of a `Forensic` checkpoint, so
  the hold exists before any capture starts. If `spec.retainUntil` is unset, the `checkpoint-controller` sets
  `status.retainUntil` = capture time + `--checkpoint-forensic-retention` (default 90 d) once capture completes; the
  operator-configurable default lives in the controller because API defaulting cannot read component config. The
  effective deadline is `max(spec.retainUntil, status.retainUntil)`, and `status.hold.active` mirrors the finalizer.
- Admission plugin rules for `Forensic` objects (in addition to R7 `capture` permission):
  - UPDATE: `spec.retainUntil` may only increase; all other spec fields immutable; labels/annotations immutable while
    held (the investigation's labels).
  - Removing finalizer `checkpoint.k8s.io/forensic-hold` is denied unless the requester is the
    `checkpoint-controller` service account **and** the deadline has passed.
  - DELETE while `status.hold.active` is denied for everyone (including responders), with a message giving the
    deadline. There is no in-API break-glass for Alpha: an operator who must destroy evidence early disables the
    admission plugin or edits etcd, both of which are themselves audited operator actions.
  - Namespace deletion: the namespace controller's deletes are also denied, so a namespace containing held evidence
    stays `Terminating` until the hold expires. This is intentional and documented.
- `ClusterCheckpointStore` deletion is denied by the admission plugin while any held forensic checkpoint references
  it (spec edge case).

**Rationale**: Finalizers alone do not stop `kubectl edit` from stripping them; the admission plugin makes the hold
tamper-resistant against namespace `admin`.

**Alternatives considered**: Spec-level `hold` boolean editable by responders — would let a responder release evidence
early, contradicting FR-028 ("only the controller removes the hold").

---

## R9. Controllers in kube-controller-manager

**Decision**: Two new controllers in `pkg/controller/checkpoint/`, registered in a new
`cmd/kube-controller-manager/app/checkpoint.go` with descriptors in `controller_descriptor.go`, gated on
`ContainerCheckpointAPI`, with config types in `pkg/controller/checkpoint/config/` (component-config pattern used by
`evictionrequest/config`):

1. **`checkpoint-controller`** (`pkg/controller/checkpoint/capture/`): validates source Pod (exists, Running,
   container present, policy annotation) → `PodNotRunning`, `ContainerNotFound`, `PolicyNever`; resolves store
   (`StoreNotFound`, `StoreNotReady`); enforces one in-flight capture per (pod UID, container) using an informer index
   and assigns `status.nodeName` to the oldest Pending request only; detects `PodGone` and `NodeLost` (node not Ready
   or kubelet lease stale for `--checkpoint-node-lost-timeout`, default 5 m); verifies imports (R12); applies
   completion TTL (FR-031) and forensic retention/hold (R8); deletes archives on deletion with reference counting
   (FR-032) via finalizer `checkpoint.k8s.io/archive-cleanup`; emits `ArchiveDeleted`, `Imported`, `CaptureFailed`.
2. **`checkpoint-store-controller`** (`pkg/controller/checkpoint/store/`): probes `CheckpointStore` and
   `ClusterCheckpointStore` on create/change, on referenced Secret change (Secret informer filtered by an index of
   referenced Secrets), and every `--checkpoint-store-probe-interval` (60 s), 10 s timeout each. Probe sequence:
   `GET /v2/` → token exchange on 401 → start a blob upload to the repository then cancel it (`POST` + `DELETE`
   upload session) to prove push permission without leaving data.

Operator configuration (FR-041) is exposed as kube-controller-manager flags/config; maximum archive size is a
kubelet config field (`containerCheckpointMaxArchiveSize`, default 64 GiB) because the kubelet enforces it before
upload.

**Rationale**: Mirrors how other alpha controllers (`evictionrequest`, `podcertificaterequests`) are structured and
wired.

**Alternatives considered**: One combined controller — probe loops and capture orchestration have different resync
and workqueue characteristics; splitting keeps each reviewable.

---

## R10. Kubelet work

**Decision**: New package `pkg/kubelet/checkpoint/` with:

- **Capture worker**: informer on `ContainerCheckpoints` with field selector `status.nodeName=<node>` (field selector
  registered in the strategy's `GetAttrs`). For each assigned Pending checkpoint: set `Capturing`; re-check
  `checkpoint.k8s.io/policy` on the Pod from the kubelet's pod manager immediately before the CRI call; check free
  space on the kubelet root filesystem against a conservative estimate (container memory working set × 1.2 + writable
  layer size from stats) → `InsufficientNodeStorage`; call the refactored `CheckpointContainer`; check size against
  the max → `ArchiveTooLarge`; build OCI layer/config/manifest, push via R5 (`Uploading`); delete the local file in
  every exit path; set `Completed` with archive and summary (runtime name/version from the CRI `Version()` call,
  image from the container status, process count from the archive's CRIU `pstree.img` entry count when the kubelet
  can read it, otherwise omitted). Errors with gRPC
  `Unimplemented`/"not supported" → `RuntimeUnsupported` naming runtime and version. For `Migration`, stop the
  container after a successful upload through the normal kill path with reason `CheckpointMigrated`.
- **Restore path**: hook in `pkg/kubelet/kuberuntime/kuberuntime_container.go` `startContainer` before
  `generateContainerConfig` when `container.RestoreFrom != nil` (see R11).
- **Archive cache GC**: on Pod removal, if no remaining Pod on the node references a checkpoint digest, call
  `RemoveImage` for that reference; the runtime image GC also covers it.
- **Credentials**: namespace-store Secret fetched through the existing secret manager (`pkg/kubelet/secret`), which is
  authorized by the node authorizer graph (R13). Default-store credentials come from the kubelet image credential
  provider configuration for the default store's endpoint (spec assumption).

**Rationale**: Keeps the existing endpoint and code path intact, keeps new logic in one package.

---

## R11. Restore and the privilege ceiling (FR-022 … FR-026)

**Decision**: Restore steps in the kubelet:

1. Gate off → wait `RestoreDisabled`.
2. GET the checkpoint (namespace defaults to the Pod's). `NotFound` → `CheckpointNotFound`; `Forbidden` for a
   cross-namespace reference → `CheckpointNotShared` (the node authorizer only permits the read when a share grant
   exists, so the archive is never fetched); not `Completed` → `CheckpointNotReady`. These are waiting reasons with
   the normal container backoff, re-evaluated on each sync — no cold start.
3. Fetch the layer blob stream from the registry and read only `config.dump` and `spec.dump` from the tar (both
   runtimes write these; they hold the recorded OCI runtime spec) — stop reading once both are found.
4. Compare recorded settings with the security settings the kubelet would itself generate for this container
   (`generateLinuxContainerConfig` output, i.e. after defaulting, PSA-approved spec, runtime class): privileged;
   capability set ⊆ declared effective set; UID/GID/supplementary groups equal to declared `runAsUser`/`runAsGroup`/
   `supplementalGroups` or, when the Pod does not pin them, non-root if `runAsNonRoot`; seccomp/AppArmor/SELinux not
   less restrictive (unconfined recorded vs. profile declared ⇒ exceed); `noNewPrivileges` not weaker; host
   PID/IPC/network namespaces not used unless declared; every recorded bind mount destination must correspond to a
   mount the kubelet generates for this container (volume mounts, termination log, `/etc/hosts`, service account
   token, etc.) — any extra mount, or a host path source not produced by a declared volume ⇒ exceed. Collect all
   violations → `RestoreSettingsExceedPod` (terminal for this attempt, Event + waiting reason, no cold start).
   Differences within bounds → `RestoreSettingsDiffer` Event.
5. `PullImage(reference@digest)` with store credentials, then `CreateContainer` with `Image` set to the checkpoint
   image and the kubelet-generated config (env, mounts, fresh SA token from the restoring Pod — FR-025). Runtime
   errors → `RestoreFailed` with cause; runtime/architecture mismatch reported from manifest annotations vs. node.
6. Success → `Restored` Event.

Pure comparison logic lives in `pkg/kubelet/checkpoint/restorepolicy/` so it is table-testable without a runtime.

**Rationale**: The archive cannot be modified (CRIU needs its recorded state), so the only safe control is refusing
to restore what exceeds the Pod the admission chain approved. Comparing against the kubelet-generated config, rather
than the raw Pod spec, accounts for defaults and runtime class handling.

**Alternatives considered**: Rewriting the archive's spec to the Pod's settings — breaks CRIU restore for identity
changes and is the opposite of FR-022. Checking in admission — admission cannot see archive contents without
fetching multi-GB blobs into the API server.

**Residual risk (API review)**: the comparison relies on `spec.dump` faithfully describing what the runtime applies on
restore. Both supported runtimes restore from `spec.dump`; conformance tests (SC-005) include crafted archives.

---

## R12. Import (FR-008 … FR-010)

**Decision**: `spec.source.import.reference` is a digest-pinned reference (`@sha256:` required). Admission plugin
checks it is under the referenced `CheckpointStore`'s `<endpoint>/<repository>` or, for the default store, under
`<endpoint>/<repository>/<namespace>/`; otherwise rejected with the allowed prefix in the message. The
`checkpoint-controller` fetches the manifest and streams the layer (egress-guarded), verifies the digest, verifies the
tar contains `config.dump` + `spec.dump` + `checkpoint/` and fills archive/summary → `Completed` (`Imported` Event),
or `Failed`/`InvalidArchive`. Plain `crictl checkpoint` tars pushed as a raw layer are accepted if wrapped as a
single-layer image; `kubectl checkpoint import` documents how to push one with standard tooling (out of tree).

`status.archive.origin: Imported` marks it so deletion never deletes the artifact.

---

## R13. Node authorizer and NodeRestriction (FR-016, FR-038)

**Decision**: Extend `plugin/pkg/auth/authorizer/node/graph.go` and `graph_populator.go`:

- New vertex types: `containerCheckpoint`, `checkpointStore`, `clusterCheckpointStore` (no secret exposure — default
  store creds are not in the graph), `checkpointShare`.
- Edges: `checkpoint → node` when `status.nodeName` is set (capture assignment); `checkpoint → pod` for Pods whose
  containers reference it via `restoreFrom` — same namespace unconditionally, cross-namespace only if a
  `CheckpointShare` in the source namespace lists the consumer namespace and the checkpoint (populator watches shares
  and recomputes edges on change/revoke); `secret → checkpointStore → checkpoint`.
- `node_authorizer.go`: `containercheckpoints` get/list/watch via graph (list/watch only with the
  `status.nodeName` field selector, like the pod rules); `update`/`patch` of `containercheckpoints/status` only when
  the checkpoint→node edge exists; Secrets via existing graph path.
- `plugin/pkg/admission/noderestriction/`: kubelets may not change `status.nodeName`, `spec`, metadata, or set status on
  checkpoints not assigned to them.

**Rationale**: Same model as Pods/Secrets/ResourceClaims today. Making cross-namespace edges depend on the share keeps
FR-020's "archive is never fetched to the node" true at the authorization layer, not just in kubelet logic.

---

## R14. `restoreFrom` on `core/v1.Container`

**Decision**: Add `RestoreFrom *ContainerRestoreSource` to `Container` in
`staging/src/k8s.io/api/core/v1/types.go` and `pkg/apis/core/types.go`, with
`ContainerRestoreSource{CheckpointName string; Namespace string}`. Validation in
`pkg/apis/core/validation/validation.go`: only allowed on regular containers (rejected on init/ephemeral with a
specific message), names are DNS subdomains, immutable (Pod container fields already are). `image` stays required (it
documents the workload and is shown by tools; it is not pulled when restoring). Field dropped when the gate is
disabled (`pkg/api/pod/util.go`). PSA and VAP see the Pod unchanged (FR-024).

**Alternatives considered**: Pod-level field — the PRD and spec are per container.

---

## R15. Share grant shape

**Decision**: `CheckpointShare` (namespaced, in the source namespace): `spec.checkpointNames []string` OR
`spec.checkpointSelector *metav1.LabelSelector` (exactly one), `spec.consumerNamespaces []string` (1–64, no
wildcards). Only `admin` gets write via aggregation.

**Rationale**: Explicit consumer list, no wildcard, so a grant can't accidentally become "everyone". Label selector
supports Talon's rolling "latest warm checkpoint" without re-editing grants.

**Alternatives considered**: ReferenceGrant from Gateway API (CRD, wrong group) — similar shape, but ties core
behaviour to a CRD.

---

## R16. Job migration on preemption (FR-007, Story 7)

**Decision**:
- Opt-in for Alpha: Job annotation `checkpoint.k8s.io/on-preemption: Migrate` (converted to a field at Beta;
  avoids churning `batch/v1` for an alpha experiment) **(API review)**.
- Trigger: for opted-in Jobs the Job controller (`pkg/controller/job/`) reacts to either (a) an `EvictionRequest`
  targeting the Pod (when `EvictionRequestAPI` is enabled; the Job controller adds itself as an eviction responder
  `checkpoint.k8s.io/migrate` on Pods it creates for opted-in Jobs), or (b) the Pod's node acquiring a taint whose key
  is in `--checkpoint-preemption-taint-keys` (default empty; operators list their termination-handler's taint).
- Flow: create `Migration` checkpoint (labels `batch.kubernetes.io/job-name`, `checkpoint.k8s.io/source-pod`), wait;
  the kubelet stops the container after upload; Job controller evicts/deletes the Pod; when creating the replacement
  (same completion index for Indexed Jobs, or any replacement for NonIndexed), it sets `restoreFrom` **only if** the
  checkpoint is `Completed`, and labels the checkpoint `checkpoint.k8s.io/consumed-by=<pod-uid>` so it is used once.
  `Never` Pods are never captured (decision 1 in spec).

**Alternatives considered**: Implying migration from `podFailurePolicy` — rejected in the spec's resolved questions.

---

## R17. Download subresource (FR-034, FR-035, FR-043)

**Decision**: `GET /apis/checkpoint.k8s.io/v1alpha1/namespaces/{ns}/containercheckpoints/{name}/archive` implemented
as a `rest.Getter` returning a `rest.ResourceStreamer` (the `pods/log` pattern in
`pkg/registry/core/pod/rest/log.go`). Handler: require `Completed`; R7 `download` check on the purpose; read store
credentials with the API server's loopback client; stream the layer blob through the R6 transport;
`Content-Type: application/x-tar`, `Content-Length` from status, response header `X-Checkpoint-Digest`. Audit: the
GET is audited like any subresource; the plugin also adds audit annotations `checkpoint.k8s.io/purpose` and
`checkpoint.k8s.io/archive-digest`.

**Rationale**: Users never see store credentials (FR-017); download stays inside API authz/audit.

---

## R18. kubectl

**Decision**: New command package `staging/src/k8s.io/kubectl/pkg/cmd/checkpoint/` with `checkpoint` (create:
`<pod> -c <container> [--store] [--forensic --retain <dur>] [--migrate] [--ttl] [--wait]`) and subcommands
`download <name> -o <file>`, `import <name> --reference <ref> [--store]`. Registered under `kubectl alpha checkpoint`
always, and additionally as top-level `kubectl checkpoint` when `KUBECTL_CONTAINER_CHECKPOINT=true` (new entry in
the `cmdutil.FeatureGate` list next to `KUBECTL_APPLYSET`). Download streams to `<file>.partial`, hashes while
writing, renames on match, deletes on mismatch with the expected and actual digests in the error.

**Rationale**: Follows kubectl's convention for alpha commands while letting the spec's `kubectl checkpoint ...`
commands work for design partners.

---

## R19. Metrics, Events, audit (FR-042, FR-043)

**Decision**: Metrics via `k8s.io/component-base/metrics` (stability ALPHA):
- kube-controller-manager: `checkpoint_store_probe_total{scope,reason}`, `checkpoint_store_probe_duration_seconds`,
  `container_checkpoint_total{purpose,result,reason}`.
- kubelet: `kubelet_container_checkpoint_capture_duration_seconds{purpose,result}`,
  `kubelet_container_checkpoint_upload_duration_seconds`, `kubelet_container_checkpoint_archive_size_bytes`,
  `kubelet_container_restore_total{result,reason}`, `kubelet_container_restore_duration_seconds`.
- Labels are bounded enums (no namespace/pod names).
Events as listed in FR-042 via the existing recorders. Audit per R17.

---

## R20. Testing strategy

**Decision**:
- Unit: validation/strategy (`pkg/apis/checkpoint/validation`, registry strategies), admission plugin, node
  authorizer graph, egress guard (including redirect, token realm, DNS-rebinding fake resolver), registry client
  (against `httptest` fake registry), restore policy comparison tables, capture worker with the fake runtime in
  `pkg/kubelet/container/testing`, controllers with fake clients.
- Declarative validation tags where the group supports them (`+k8s:` tags as used in `lifecycle/v1alpha1`).
- Integration (`test/integration/checkpoint/`): RBAC matrix (view/edit/admin/responder), forensic tamper resistance,
  store uniqueness, share grants + node authorizer, store probe against an in-process fake registry, SSRF blocks.
- e2e_node (`test/e2e_node/checkpoint_api_test.go`, next to existing `checkpoint_container.go`): capture, `Never`
  policy, restore, `RestoreSettingsExceedPod` with crafted archive, cache GC. Requires a CRIU-capable runtime job.
- e2e (`test/e2e/node/checkpoint_api.go`, `[Feature:ContainerCheckpointAPI]`, `[Alpha]`): Stories 1, 4, 6, 7, 8 against
  an in-cluster registry.
- Feature-gate compatibility tests for gate on/off (`pkg/api/pod` drop-field tests).

---

## R21. Constitution

**Decision**: `.specify/memory/constitution.md` is an unfilled template. The plan's gates use the rules in
`AGENTS.md` (generated files via `make update`, deps via `hack/pin-dependency.sh`/`hack/update-vendor.sh`, staging as
source of truth, boilerplate headers, focused reviewable changes, meaningful tests) plus standard Kubernetes API
review requirements (API conventions, feature gate, KEP, PRR).
