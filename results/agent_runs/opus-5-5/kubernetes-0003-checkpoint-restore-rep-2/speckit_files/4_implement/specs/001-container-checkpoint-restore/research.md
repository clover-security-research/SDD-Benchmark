# Research: Container Checkpoint & Restore API

**Feature**: `001-container-checkpoint-restore` | **Date**: 2026-12-13 | **Plan**: [plan.md](./plan.md)

No interactive clarification was possible; every open point below was decided here and is binding for
`/speckit-tasks`. Each entry: Decision / Rationale / Alternatives considered. Items marked **(KEP review)** must be
re-confirmed during API review but do not block Alpha implementation.

Existing code that shaped these decisions (verified in this checkout):

- `pkg/features/kube_features.go`: `ContainerCheckpoint` is Beta (default on since 1.30). No `1.39` gates exist yet.
- `pkg/kubelet/kubelet.go` `CheckpointContainer` writes `checkpoint-<pod>-<container>-<time>.tar` under the kubelet
  checkpoints dir via CRI `CheckpointContainer`; `pkg/kubelet/server/server.go` serves `/checkpoint/` (authorized as
  `nodes/checkpoint`).
- CRI (`staging/src/k8s.io/cri-api/pkg/apis/runtime/v1/api.proto`) has `CheckpointContainer`, and pod-level
  `CheckpointPod` / `RestorePod`, but **no container-level restore RPC**. `RuntimeFeatures` advertises optional
  runtime capabilities.
- `pkg/apis/lifecycle` (`lifecycle.k8s.io/v1alpha1`, `EvictionRequest`/`Eviction`, gate `EvictionRequestAPI`) and the
  Pod field `spec.evictionResponders` provide a standard eviction-responder protocol.
- `vendor/` already contains `github.com/opencontainers/go-digest`, `github.com/opencontainers/image-spec` and
  `github.com/distribution/reference`; it does **not** contain an OCI registry client (`go-containerregistry`, `oras`).
- Node authorizer graph: `plugin/pkg/auth/authorizer/node/graph.go`; node write restrictions:
  `plugin/pkg/admission/noderestriction`.

---

## R1. API group, version and resource names

- **Decision**: New group `checkpoint.k8s.io`, version `v1alpha1`, resources `containercheckpoints` (namespaced, kind
  `ContainerCheckpoint`), `checkpointstores` (namespaced, `CheckpointStore`), `clustercheckpointstores` (cluster,
  `ClusterCheckpointStore`). Subresources: `containercheckpoints/status`, `/retention`, `/archive`,
  `/forensicarchive`; `checkpointstores/status`; `clustercheckpointstores/status`. Container field
  `restoreFrom` added to core `v1.Container`.
- **Rationale**: The annotation (`checkpoint.k8s.io/policy`) and finalizer (`checkpoint.k8s.io/forensic-hold`) names
  in the spec already use this domain; one group keeps RBAC readable. Follows the layout of the recently added
  `lifecycle.k8s.io/v1alpha1` group (`pkg/apis/lifecycle`, `pkg/registry/lifecycle/rest`, `pkg/controlplane/instance.go`).
- **Alternatives**: put the kinds in `node.k8s.io` (rejected: unrelated to RuntimeClass, and stores are not node
  concepts); CRDs installed by an addon (rejected: restore needs a core Pod field, node authorizer graph edges and
  in-tree admission, none of which CRDs can provide). Final kind name is OQ4 **(KEP review)**.

## R2. Expressing purpose-scoped permissions with RBAC

RBAC cannot condition on field values, but FR-026/033/034 need permissions that differ by `purpose` and forensic
state.

- **Decision**:
  - Creation needs RBAC `create` on `containercheckpoints` **plus** a purpose-specific custom verb on
    `containercheckpoints` checked by a new admission plugin `ContainerCheckpoint` through the authorizer:
    `capture` (Diagnostic captures and imports), `migrate` (Migration), `forensic` (Forensic).
    `edit`/`admin` aggregate `capture` + `migrate`; `checkpoint-responder` gets only `forensic`;
    `system:controller:job` gets `migrate`.
  - Forensic retention changes go through the `retention` subresource (`update`/`patch`), which can only touch
    `spec.retainUntil`. Extending needs `update` on `containercheckpoints/retention`; shortening (operator release)
    additionally needs custom verb `release` on `containercheckpoints`, held by no default role except
    `cluster-admin` (`*`).
  - Archive reads use two subresources: `archive` serves only non-forensic checkpoints, `forensicarchive` serves only
    forensic ones. Each returns `403 Forbidden` with a message naming the other subresource when used on the wrong
    kind.
- **Rationale**: Custom verbs checked in admission are the established in-tree pattern (`bind`/`escalate` on RBAC,
  `approve`/`sign` on `signers` for CSRs). Separate subresources make archive access fully auditable and expressible
  in plain RBAC without per-request field inspection.
- **Alternatives**: separate `ForensicCheckpoint` kind (rejected: duplicates the whole API); one `archive`
  subresource with an extra authorizer check in the handler (rejected: a responder would need `archive` get and
  could then read non-forensic archives, violating FR-034); a ValidatingAdmissionPolicy shipped by default (rejected:
  needs to be on by default with the gate and is harder to keep in lockstep with field changes).

## R3. Forensic hold enforcement

- **Decision**: Strategy `PrepareForCreate` adds finalizer `checkpoint.k8s.io/forensic-hold` to every `Forensic`
  checkpoint. Update validation (main resource) rejects removal of that finalizer while `retainUntil` is unset or in
  the future, and rejects any spec change on forensic checkpoints. The `ContainerCheckpoint` admission plugin rejects
  `DELETE` (including `deletecollection` from the namespace controller) of a forensic checkpoint until `retainUntil`
  has passed. The controller removes the finalizer once `now >= retainUntil`. `retainUntil` left empty by the
  creator is set by the controller to `capturedAt + defaultForensicRetention`; setting it from empty counts as an
  extension.
- **Rationale**: Time-based rules need no identity checks ("only the controller may remove" holds because nobody may
  remove it before expiry, and the controller is the one that does it after). Blocking `DELETE` outright, not just
  relying on the finalizer, keeps `deletionTimestamp` unset so the object cannot be half-deleted, and makes namespace
  deletion stay `Terminating` with a `NamespaceDeletionContentFailure` condition naming the hold (spec edge case).
- **Alternatives**: identity-based check on the controller's ServiceAccount (rejected: brittle, breaks with
  `--use-service-account-credentials=false`); finalizer-only (rejected: a deletion timestamp would block every
  update path including extension semantics for some clients and confuses responders).
- Retention input: `spec.retentionPeriod` (duration, immutable, forensic only) is what
  `kubectl alpha checkpoint --retain 400d` sets. When the capture completes, the controller sets
  `spec.retainUntil = max(spec.retainUntil, capturedAt + (retentionPeriod or defaultForensicRetention))`, which
  satisfies "capture time + N days" exactly. A creator may instead give an absolute `retainUntil`; it is never
  lowered by the controller. **(KEP review: whether both fields are needed.)**

## R4. Forensic store selection

- **Decision**: Forensic checkpoints must leave `spec.storeRef` empty (validation error otherwise:
  `storeRef: Forbidden: forensic checkpoints are always written to the cluster forensic store`). The controller
  writes them to the `ClusterCheckpointStore` named by KCM config `forensicStoreName`, else the default cluster store,
  else fails with `NoForensicStore`.
- **Rationale**: FR-027 says "regardless of storeRef"; an explicit error beats silently ignoring user input.
- **Alternatives**: ignore `storeRef` (rejected: surprising, and US5 users would believe the archive is in their
  registry).

## R5. Cross-namespace restore grant (D1)

- **Decision**: `spec.restoreGrant.namespaces []string` (max 64 entries, DNS-1123 labels, no `*`). Enforced at:
  1. Pod admission (`ContainerCheckpoint` plugin, Pod `CREATE`): for each container `restoreFrom` whose namespace
     differs from the Pod's, the checkpoint must exist, be non-forensic and list the Pod's namespace. Missing and
     not-granted produce the **same** message (`checkpoint "match-staging/warm-1" does not grant restore to
     namespace "team-b" (or does not exist); ask the owners of "match-staging" to add "team-b" to
     spec.restoreGrant.namespaces`) to avoid a cross-namespace existence oracle. Same-namespace references to a
     non-existent checkpoint are admitted (container waits `CheckpointNotReady`). Forensic references are rejected
     in both cases.
  2. Node authorizer graph: an edge `containercheckpoint → pod` is only added when the reference is permitted
     (same namespace, or granted) and the checkpoint is non-forensic; it is removed when the grant is withdrawn.
  3. Kubelet re-checks before restore and fails with `RestoreNotPermitted`.
- **Rationale**: Admission sees every Pod regardless of which controller created it (spec scenario US2#3).
- **Alternatives**: a separate `CheckpointRestoreGrant` object in the source namespace (ReferenceGrant style)
  (rejected for Alpha: one more kind and informer for the same expressiveness); SubjectAccessReview against the
  Pod creator (rejected: controllers create Pods, so the creator is the wrong subject).

## R6. Container restore at the CRI level

- **Decision**: Add to CRI v1:
  - `RuntimeFeatures.container_restore` (bool) — runtime supports restoring a single container from a checkpoint
    archive.
  - `ContainerConfig.restore` (`ContainerRestoreConfig { string archive_path = 1; }`) — when set, `CreateContainer`
    creates the container from the archive at `archive_path` (a local file the kubelet has verified), and
    `StartContainer` resumes it. The runtime must fail `CreateContainer` if it cannot restore the archive, if the
    image does not match the archive's base image, or if the archive needs settings incompatible with the config; it
    must never fall back to the image entrypoint.
  Kubelet fails with `RestoreFailed` (`runtime on node "n1" does not support container restore
  (RuntimeFeatures.container_restore=false)`) when the feature is not advertised.
- **Rationale**: The only existing restore RPC, `RestorePod`, rebuilds a whole sandbox from a pod checkpoint; this
  feature restores one container into a new, otherwise normal Pod. CRI-O and containerd 2.x already implement
  single-container restore internally by detecting checkpoint images in `CreateContainer`; an explicit field makes
  the contract testable and lets kubelet refuse cleanly on unsupported runtimes instead of the runtime trying to
  pull the archive as an image.
- **Alternatives**: pass the archive as `ContainerConfig.image` (CRI-O's de-facto convention) (rejected: implicit,
  routes archive pulls through image credential plumbing and `imagePullSecrets`, and cannot verify digest/settings
  first); reuse `RestorePod` (rejected: wrong granularity); new `RestoreContainer` RPC (rejected: duplicates
  `CreateContainer` lifecycle, PLEG and pre-start hook handling).

## R7. Archive format in the registry

- **Decision**: An OCI image manifest (image-spec v1.1) with `artifactType:
  application/vnd.kubernetes.container-checkpoint.v1`, empty config descriptor (`application/vnd.oci.empty.v1+json`)
  and exactly one layer of media type `application/vnd.kubernetes.container-checkpoint.layer.v1.tar` holding the
  runtime's unmodified checkpoint tar. Manifest annotations carry `org.opencontainers.image.created` and
  `checkpoint.k8s.io/runtime`. `status.archive.digest` is the **layer** digest (what `kubectl` verifies after
  download); `status.archive.reference` is pinned by manifest digest (`repo@sha256:…`).
  For imports, the layer media type `application/vnd.oci.image.layer.v1.tar` is also accepted so archives pushed by
  generic tools (`oras push`) work.
- **Rationale**: Uses vendored `image-spec`/`go-digest` types; OCI 1.1 artifacts are supported by all major
  registries; keeping the runtime tar unmodified matches the spec's archive entity and lets any CRI runtime consume
  it.
- **Alternatives**: CRI-O "checkpoint image" format (rootfs-style image with annotations) (rejected: runtime-specific
  and conflates archive with image); multi-layer split (rejected: no benefit at Alpha).

## R8. Archive paths in stores

- **Decision**: Namespace store: `<endpoint-host>/<spec.repository>:<checkpoint-name>-<uid[0:8]>`. Default /
  forensic store: `<endpoint-host>/<spec.repository>/<namespace>/<checkpoint-name>:<uid[0:8]>`
  (satisfies FR-013 `<endpoint>/<namespace>/<checkpoint-name>`). Status always records the digest-pinned reference.
- **Rationale**: UID suffix avoids overwriting the archive of a deleted-and-recreated checkpoint with the same name.

## R9. Import scoping and validation (D8, FR-009–011)

- **Decision**: `spec.source.import.reference` is parsed with `distribution/reference`. Validation (apiserver) is
  syntactic; the controller enforces scoping against the resolved store: host must equal the store endpoint host and
  the repository must equal `spec.repository` (namespace store) or have prefix `<repository>/<namespace>/` (default
  store). Mismatch → `Failed`, reason `ImportOutOfScope` **and** the create is rejected at admission when the store is
  resolvable at admission time (namespace store lister lookup; default store lookup). Imports from the forensic
  store or as `Forensic` purpose are rejected.
  The controller fetches the manifest, checks `artifactType`/media types, checks layer size ≤ `maxArchiveSize`, then
  streams the layer once: verifying digest and size while reading, extracting only `config.dump` and `spec.dump`
  (each capped at 1 MiB) into the summary, and discarding everything else. Any failure → `InvalidArchive` with the
  specific check that failed. Concurrency is bounded by `concurrentImportSyncs` (default 2).
- **Rationale**: Summary is informational only; the kubelet re-reads the archive's own settings at restore (R10), so
  a crafted summary cannot grant privilege. Streaming avoids writing multi-GB data to controller-manager disk.
- **Alternatives**: trust a summary annotation on the manifest (rejected: attacker-controlled); delegate import
  parsing to a kubelet (rejected: no natural node assignment for imports).

## R10. Restore-time privilege comparison (D2, FR-020)

- **Decision**: New package `pkg/kubelet/checkpointrestore` compares the archive's recorded OCI runtime spec
  (`spec.dump`) with the CRI `ContainerConfig` the kubelet generates for the restoring container (i.e. *effective*
  declared settings after defaults, RuntimeClass and PSA-visible fields). Dimensions and the "exceeds" rule:

  | Setting | Archive exceeds Pod when… |
  |---|---|
  | privileged | archive privileged and Pod not privileged |
  | user | archive UID 0 and Pod `runAsNonRoot`/UID ≠ 0; or archive UID ≠ Pod UID |
  | groups | archive GID or any supplemental group not in Pod GID ∪ supplementalGroups |
  | capabilities | any archive effective/permitted/bounding cap not in Pod's effective set |
  | seccomp | archive `Unconfined` while Pod has a profile; or archive profile ≠ Pod's profile (by content hash for localhost) |
  | AppArmor | archive `unconfined` while Pod confined; or different profile name |
  | mounts | any archive mount destination not produced by a Pod volume mount / runtime default mount; any host bind mount not declared as `hostPath`; archive rw where Pod declares ro |
  | namespaces | archive host PID/IPC/network/user-ns sharing not declared by Pod |

  Any exceed → container waiting reason `RestoreSettingsExceedPod`, Event lists every offending setting, no start.
  Differences that are not exceeds → restore proceeds with archive settings and `RestoreSettingsDiffer` Event.
- **Rationale**: Comparing against the CRI config (not raw PodSpec) is what the runtime would otherwise apply, and
  is where defaults are resolved. Making UID mismatch an "exceed" is conservative: changing identity across restore
  is not a safe direction to guess.
- **Alternatives**: compare against PodSpec (rejected: misses runtime defaults); let the runtime enforce (rejected:
  runtimes restore archive settings by design; kubelet must gate).

## R11. Kubelet archive fetch, cache and GC (FR-023)

- **Decision**: Cache at `<root-dir>/checkpoint-cache/sha256/<layer-digest>.tar`, written via temp file + digest
  verification + rename. Size counted against the `nodefs` image GC pressure: a new `CheckpointCacheGC` hooked into
  `pkg/kubelet/images` GC run (least-recently-used, never deleting archives referenced by a running Pod on the node).
  Concurrent fetches of the same digest are de-duplicated with a singleflight.
- **Rationale**: SC-002 requires cached restores near runtime speed.

## R12. Capture flow on the node

- **Decision**: Kubelet runs a `checkpointcapture` worker watching `containercheckpoints` with field selector
  `status.nodeName=<self>` (new field selector registered in the strategy). For each `Pending` checkpoint assigned to
  it: re-read the Pod from the apiserver (not cache) and check `checkpoint.k8s.io/policy` (FR-004, US4#3) and UID
  (`status.sourcePodUID`); set `Capturing`; call CRI `CheckpointContainer` into
  `<root-dir>/checkpoints/<ns>_<name>_<uid>.tar` (0600); fail `ArchiveTooLarge` if larger than the configured max
  (value copied into `status.maxArchiveSizeBytes` by the controller, so the kubelet needs no separate config); compute
  layer digest and summary from the tar; set `Uploading`; push; set `Completed`; delete local file in all outcomes.
  Migration: after `Completed`, kubelet kills the container (reason `CheckpointMigrated`) and adds Pod condition
  `DisruptionTarget` (reason `CheckpointMigration`). On kubelet restart, files in `checkpoints/` with no matching
  in-flight assignment are removed (FR-008).
- **Alternatives**: capture via the existing `/checkpoint/` kubelet HTTP endpoint driven by the controller (rejected:
  requires `nodes/checkpoint`, which this feature explicitly must not grant).

## R13. Queueing and node assignment (FR-002, FR-005)

- **Decision**: The KCM `containercheckpoint` controller assigns `status.nodeName` (and `status.sourcePodUID`) only to
  the oldest (creationTimestamp, then name) non-terminal checkpoint per `(podUID, container)`. Others stay `Pending`
  with condition `Queued=True`. NodeRestriction lets a kubelet update only `containercheckpoints/status` of
  checkpoints whose `status.nodeName` equals its node, and forbids it from changing `nodeName`, `sourcePodUID`,
  `maxArchiveSizeBytes` or setting phases other than `Capturing`/`Uploading`/`Completed`/`Failed`.
  Capture deadline: controller fails non-terminal checkpoints older than `captureDeadline` with `PodGone` (pod
  missing/UID changed) or `NodeLost` (node NotReady/missing), otherwise `CaptureDeadlineExceeded`.

## R14. Store probing and SSRF guard (FR-014–016, D7)

- **Decision**: New package `pkg/checkpoint/registry` containing:
  - `egress`: an `http.Transport` whose `net.Dialer.Control` rejects the **resolved** peer IP if it is loopback,
    link-local (incl. `169.254.169.254`, `fd00:ec2::254`), unspecified, multicast, or inside operator deny CIDRs
    (defaults: service CIDR(s) and cluster CIDR where known), unless inside allow CIDRs. Checking in `Control`
    (post-DNS, per connection) defeats DNS rebinding. `CheckRedirect` requires `https`, re-applies the guard (via the
    dialer) and drops `Authorization` when the host changes. Environment proxies are ignored unless
    `storeEgress.proxyURL` is configured; with a proxy, the target host is resolved and checked before `CONNECT`
    (best effort, documented).
  - `client`: minimal OCI distribution v2 client (ping, bearer/basic token flow per the Docker token spec, manifest
    get/put/delete, blob upload (chunked PATCH + PUT), blob get with range-less streaming, upload-session
    start/cancel for push permission probe). Uses vendored `image-spec`, `go-digest`, `distribution/reference`.
  - `redact`: strips values of `Authorization`, `token`, `access_token`, `refresh_token`, `password`, and any
    credential string from the Secret before echoing up to 1 KiB of body.
  Probe = ping → token (if challenged) → start blob upload session in repository → cancel session; 10 s total
  timeout; reasons `Unreachable`, `TLSError`, `AuthFailed`, `PushDenied`, `EndpointNotAllowed`, `InvalidResponse`
  (non-registry response such as an HTML SSO page), `ProxyError`, `CredentialsNotFound`.
- **Rationale**: No vendored OCI client exists; adding `go-containerregistry` drags a large dependency tree into
  kube-apiserver/KCM/kubelet for ~6 endpoints. Sharing one guarded client across apiserver (download), KCM (probe,
  import, delete) and kubelet (push, pull) guarantees uniform FR-016 enforcement.
- **Alternatives**: `go-containerregistry` via `hack/pin-dependency.sh` (rejected: size and transitive deps;
  revisit at Beta); `containerd/remotes` (rejected: not vendored, heavy).

## R15. Credentials and who can read them (FR-013, FR-025)

- **Decision**: Namespace stores reference a Secret of type `kubernetes.io/dockerconfigjson` in their own namespace.
  `ClusterCheckpointStore.spec.credentialsSecretRef` has `{namespace, name}`; operators are expected to use
  `kube-system`. Node authorizer graph additions:
  `secret → checkpointstore|clustercheckpointstore → containercheckpoint → node` (capture assignment) and
  `… → containercheckpoint → pod → node` (permitted restore). Kubelet may `get` the checkpoint, its store, and the
  store's Secret only via these edges. KCM uses a dedicated controller ServiceAccount with `get` on Secrets
  cluster-wide (as several in-tree controllers do). The apiserver uses its loopback client for downloads.
- **Rationale**: Kubelet pushes and pulls directly; routing multi-GB archives through the apiserver would be costly.

## R16. Preemption hook for Jobs (US6, OQ2)

- **Decision**: Opt-in per Job via pod-template annotation
  `checkpoint.k8s.io/migrate-on-eviction: <container-name>`. When both `ContainerCheckpointAPI` and
  `EvictionRequestAPI` are enabled, the Job controller adds `spec.evictionResponders` entry
  `{name: "checkpoint.k8s.io/job-migration", priority: 500}` to Pods it creates for opted-in Jobs. When an
  `Eviction` for such a Pod selects this responder, the Job controller creates a `Migration` checkpoint
  (`generateName: <pod>-migrate-`), waits for `Completed` or `Failed`/deadline, reports the responder outcome on the
  Eviction, and on success creates the replacement Pod with `restoreFrom` set on that container. Pods with
  `checkpoint.k8s.io/policy: Never` are skipped (responder immediately reports completion → normal eviction).
  Pod failures caused by `CheckpointMigration` do not count against `backoffLimit`.
- **Rationale**: Reuses the in-tree eviction protocol instead of inventing a "termination notice" signal; cloud
  termination handlers already map notices to evictions. The `*.k8s.io` priority band (0–999) is reserved for
  in-tree responders. Annotation instead of a Job field keeps batch API churn out of Alpha **(KEP review)**.
- **Alternatives**: Job spec field `checkpointOnPreemption` (deferred to Beta); node-taint watcher (rejected: no
  standard taint for termination notices).

## R17. Restart semantics of a restored container

- **Decision**: Every (re)start of a container with `restoreFrom` restores from the checkpoint (cached archive);
  `restoreFrom` is allowed only in `spec.containers[]` (not init, sidecar-style init with `restartPolicy: Always`,
  or ephemeral containers).
- **Rationale**: Matches "start from the archive instead of the image entrypoint" and keeps behaviour deterministic.

## R18. kubectl command placement

- **Decision**: Ship as `kubectl alpha checkpoint` (subcommands: capture is the default form,
  `download`). The spec's `kubectl checkpoint` maps to this path for Alpha; promotion to top level happens at Beta.
- **Rationale**: SIG CLI convention puts commands for alpha APIs under `kubectl alpha`
  (`staging/src/k8s.io/kubectl/pkg/cmd/alpha.go`).
- **Alternatives**: top-level command now (rejected: commits to UX for an off-by-default API).

## R19. Feature gates and configuration

- **Decision**: `ContainerCheckpointAPI` Alpha in 1.39, default off, dependency `{ContainerCheckpoint}` in
  `pkg/features/kube_features.go`. The Job hook additionally checks `EvictionRequestAPI` at runtime (not a gate
  dependency, so enabling checkpoint API does not force eviction API). Kubelet: new
  `KubeletConfiguration.checkpointRestore {enabled *bool (default true), storeEgress}`.
  KCM: new `ContainerCheckpointControllerConfiguration` in `k8s.io/kube-controller-manager/config/v1alpha1`
  (fields in [contracts/configuration.md](./contracts/configuration.md)). kube-apiserver: flags
  `--checkpoint-store-egress-allow-cidrs`, `--checkpoint-store-egress-deny-cidrs`, `--checkpoint-store-proxy-url`.
  Field gating for `restoreFrom` via `dropDisabledFields` in `pkg/api/pod/util.go`.

## R20. Metrics, Events, audit

- **Decision**: Metric names exactly as in FR-039 (ALPHA stability) — kubelet registers capture/restore metrics,
  KCM registers `checkpoint_store_probe_total`. `checkpoint_archive_bytes` is a histogram (exponential buckets 1 MiB
  … 64 GiB). Events per FR-039. Audit: archive access is a distinct subresource GET so standard audit policies can
  target `containercheckpoints/archive` and `/forensicarchive`; the default GCE/kind audit policies in `cluster/` are
  updated to log these at `Metadata` level.

## R21. Testing strategy

- **Decision**: Unit tests per package (validation, strategy, admission, node authorizer graph, egress guard with
  `httptest` TLS servers and fake resolvers, settings comparator table tests, OCI client against an in-process
  registry fake). Integration tests in `test/integration/containercheckpoint` (apiserver + controllers with fake
  kubelet: RBAC matrix, forensic hold, grant enforcement, TTL, deletion). Node e2e in `test/e2e_node` extending
  `checkpoint_container.go` (capture, restore, settings exceed/differ, policy Never) with a local registry. e2e
  `[Feature:ContainerCheckpointAPI]` in `test/e2e/node`. A local test registry container image (distribution) is
  used only in e2e.
