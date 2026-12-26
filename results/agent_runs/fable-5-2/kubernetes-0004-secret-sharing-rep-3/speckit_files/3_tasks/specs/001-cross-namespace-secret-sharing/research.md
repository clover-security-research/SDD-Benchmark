# Research: Cross-Namespace Secret Sharing

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions, so every item below was decided here from the spec and from how this repository already solves the same problem. Items marked **Confirm** should be looked at by the reviewers named in the plan.

Repository facts the decisions lean on (checked in this checkout):

- Newest feature-gate entries in `pkg/features/kube_features.go` are versioned `1.38`; the spec targets alpha in `1.39`.
- `pkg/registry/resource/resourceclaim/strategy.go` is a registry strategy that takes a namespace client and an authorizer (`NewStrategy(nsClient, authorizer)`), wired from `pkg/controlplane/instance.go`. Registry-level authorization checks are an existing convention, not an invention.
- `pkg/registry/{certificates,lifecycle}/rest` gate individual resources on a feature gate inside the `RESTStorageProvider`.
- kube-controller-manager already runs full `Secrets()` and `ConfigMaps()` shared informers (`cmd/kube-controller-manager/app/service_accounts.go`, `bootstrap.go`, `certificates.go`).
- `ClientBuilder.WithRateLimits(qps, burst)` is already used to give single controllers (namespace, GC, storage-version-migrator) their own client budget.
- The reference audit policy in `cluster/gce/gci/configure-helper.sh` logs `secrets`, `configmaps` and `serviceaccounts/token` at `Metadata` only.

---

## R1. Where the API lives

- **Decision**: A new built-in API group `sharing.k8s.io`, version `v1alpha1`, with namespaced `SecretExport` and `SecretImport` and cluster-scoped `SecretSharingPeer`. External types in `staging/src/k8s.io/api/sharing/v1alpha1`, internal types in `pkg/apis/sharing`, storage in `pkg/registry/sharing`.
- **Rationale**: The spec's label (`sharing.k8s.io/accept-push`) fixes the group name. The feature needs registry-level authorization, a custom subresource and default-role changes, none of which a CRD can express. Layout mirrors `coordination` / `storagemigration`.
- **Alternatives considered**: CRD plus out-of-tree controller (cannot enforce FR-007/FR-011/FR-018 without webhooks, cannot ship in default roles); adding kinds to the core group (no new kinds go there).

## R2. Feature gating

- **Decision**: Feature gate `CrossNamespaceSecretSharing` (alpha, default off, since 1.39) in `pkg/features/kube_features.go`. The `RESTStorageProvider` returns no storage for the group while the gate is off; the controller descriptor is feature-gated and additionally requires the group to be served. Being `v1alpha1`, the group also needs `--runtime-config=sharing.k8s.io/v1alpha1=true`.
- **Rationale**: FR-043/FR-044/SC-011. Same two-switch pattern as every alpha API. With the gate off no new informer, handler or code path runs. Stored objects stay in etcd and reappear when re-enabled.
- **Alternatives considered**: Gate in validation only (objects remain readable and deletable, but "cannot be created … no syncing" is cleaner with the resource not served).

## R3. Where creation-time rules are enforced

- **Decision**: In the registry (`pkg/registry/sharing/...`), not in an admission plugin. The storage provider receives the authorizer, a loopback namespace client and a loopback secrets getter.
- **Rationale**:
  - Fail closed. An admission plugin can be left out of `--enable-admission-plugins`; the registry cannot be separated from the resource.
  - Reads the export straight from storage, so "create export, then import" in one GitOps apply does not race an informer.
  - Lets the server stamp the binding into `status` during create (R4). Mutating admission runs before `PrepareForCreate`, which clears status, so admission could only write into `spec`.
  - Precedent: `resourceclaim.NewStrategy(nsClient, authorizer)`.
- **Alternatives considered**: `plugin/pkg/admission/secretsharing` with informers (conventional for cross-object checks, but disableable, lagging, and forces the binding into spec).

## R4. Binding an import to an export instance (FR-010)

- **Decision**: `SecretImport.status.boundExportUID`.
  - Local imports: the import `REST.Create` override resolves the export, runs the FR-009 checks, and passes the export UID to `PrepareForCreate`, which writes it after clearing user-supplied status. Validation rejects a local import that ends up unbound.
  - Remote imports: the controller records the UID returned by the first successful fetch.
  - The status strategy makes the field immutable once set. `secretimports/status` is not in any default role.
- **Rationale**: Users cannot supply it (status is reset on create and they cannot write the status subresource). A later export with the same name has a different UID, so imports report `ExportMissing` instead of silently re-attaching. Keeping it out of `spec` avoids a server-set spec field fighting declarative tools.
- **Alternatives considered**: `spec.exportRef.uid` set by admission (see R3); binding lazily in the controller for local imports (not the instance "admitted against").

## R5. Authorization checks on the requester (FR-007, FR-011, FR-018)

- **Decision**: The registry asks the authorizer, as the requesting user:
  - Export create and any spec update: `get` on `secrets/<spec.secretName>` in the export's namespace.
  - Export whose resulting mode is `Push` (create, or any spec update): verb `push` on `secretexports.sharing.k8s.io` in that namespace.
  - Import create and any spec update: `create` on the target resource and `update` on `<targetName>` (`secrets` or `configmaps`) in the import's namespace.
  - Import delete: `delete` on the target object, because deleting the import deletes the copy. **Confirm** — this goes slightly beyond FR-011.
- **Rationale**: Custom verbs are how Kubernetes expresses "more than CRUD" (`escalate`, `bind`, `approve`, `attest`). `push` is not in `admin`/`edit`/`view` because those roles list verbs explicitly; escalation prevention stops a namespace admin granting it to themselves. Checking on every spec change means someone who lost (or never had) Secret read cannot widen an existing export.
- **Alternatives considered**: A separate `PushSecretExport` kind (more surface, same check); cluster-scoped check for `push` (forces ClusterRoleBindings; a RoleBinding in the platform namespace is tighter). The check is at write time, like a Pod referencing a Secret: later loss of the creator's access does not stop an existing export.

## R6. Authorization at every sync (FR-013, FR-014, SC-006)

- **Decision**: The controller re-derives authorization on every sync from the export, the namespace's labels and its own excluded set. Before writing data for source version *S* it uses a **live** read of the export taken after it observed *S* (one read per export per source version, shared by the whole fan-out), and authorizes against that object.
- **Rationale**: Export and Secret arrive over separate watches. "Remove consumer, then rotate" could otherwise be seen as "rotate, then remove", delivering the new value to a delisted namespace. A read performed after observing *S* necessarily reflects any export change that preceded *S*.
- **Alternatives considered**: Trust informers (violates SC-006 in a small window); compare resourceVersions across resources (no per-resource progress signal available without extra machinery); one live read per write (doubles API cost of a 4,000-namespace push).
- **Known limit**: Namespace labels (selectors, `accept-push`) are read from the informer. A label removed immediately before a rotation can lose that race once. The spec already treats label control as the operator's job; documented.

## R7. Consumer matching and the excluded set (FR-002, FR-015)

- **Decision**: A namespace is an authorized local consumer when it is in `spec.consumers.namespaces`, or `spec.consumers.namespaceSelector` is non-nil, matches its labels and the namespace is not excluded. Push additionally requires not-excluded (even when named), the label `sharing.k8s.io/accept-push: "true"`, and the namespace not terminating. The excluded set is `--secret-sharing-excluded-namespaces` on kube-apiserver (import creation) and on kube-controller-manager (every sync); both default to `kube-system,kube-public,kube-node-lease`.
- **Rationale**: Both components must pass a namespace before data moves, so a mismatch yields the more restrictive result (spec edge case). There is no bootstrap or grace path anywhere.
- **Alternatives considered**: A cluster-scoped config object for the excluded set (one more kind for three strings); admission-plugin config file (R3 removed the plugin).

## R8. The sharing component

- **Decision**: One controller, `secret-sharing-controller`, in `pkg/controller/secretsharing`, run by kube-controller-manager with its own ServiceAccount identity (`system:serviceaccount:kube-system:secret-sharing-controller`) and role `system:controller:secret-sharing-controller`.
- **Rationale**: First-party control-plane component, as the spec assumes. Reuses the Secret and ConfigMap informers already in the process, so no extra copy of every Secret in memory. A distinct identity satisfies FR-042.
- **Alternatives considered**: New binary (new deployment surface for alpha); doing the copy in kube-apiserver (API server does not run reconcilers).
- **Work queue**: keys `import/<ns>/<name>`, `push/<exportNS>/<export>/<targetNS>` and `export/<ns>/<name>` (status aggregation), so a push fan-out parallelizes across workers.

## R9. Propagation targets (FR-025, SC-001, SC-002)

- **Decision**: Event-driven; `--concurrent-secret-sharing-syncs` default 10; client from `ClientBuilder.WithRateLimits(qps*5, burst*5)` (100/150 with defaults). Full resync every 10 minutes (FR-017).
- **Rationale**: 4,100 writes at the default 20 QPS take ~205 s, over both the 60 s and 2 min targets. At 100 QPS it is ~41 s plus one live export read. Per-controller budgets have precedent (R-facts).
- **Alternatives considered**: Raising global `--kube-api-qps` (affects every controller); batching (no batch write API).
- **Confirm** with SIG Scalability; a `test/integration` benchmark at 4,000 namespaces is part of the plan.

## R10. Marking managed copies; deletion (FR-020, FR-028, FR-019)

- **Decision**:
  - All copies: label `sharing.k8s.io/managed: "true"`; annotations `sharing.k8s.io/export` (`<ns>/<name>`, prefixed `<cluster>/` when remote), `sharing.k8s.io/export-uid`, `sharing.k8s.io/source-version`, `sharing.k8s.io/synced-at`.
  - Import copies: a controller `ownerReference` to the `SecretImport`. The garbage collector removes the copy when the import is deleted.
  - Push copies: annotation `sharing.k8s.io/push: "true"`; ownership is `export-uid` (owner references cannot cross namespaces).
  - Release (push stops qualifying, export deleted or switched to pull): remove the label and the annotations above, add `sharing.k8s.io/released-export-uid`. Data untouched. A released copy is re-taken without `adoptExisting` if the same export qualifies again.
  - **No finalizers.** A resync sweep over managed copies (label-indexed) releases push copies whose export is gone.
- **Rationale**: Owner references give "delete the import's object and nothing else", and it still happens if the controller was down. Finalizers would block namespace deletion whenever the controller is disabled or the gate is flipped off. With the group unserved the GC cannot resolve the owner and leaves the object alone (FR-044) — to be pinned by an integration test.
- **Alternatives considered**: Finalizer on imports/exports (see above); annotation-only tracking for imports (needs the controller alive at deletion time).
- **No content hashes** are stored anywhere: a hash of a low-entropy secret is a fragment of it (FR-041). Change detection compares data in memory.

## R11. Existing objects, adoption, conflicts (FR-021 to FR-024)

- **Decision**: On finding an object under the target name:
  1. Managed by this import/push → update in place if it differs (also restores out-of-band edits).
  2. Carries `released-export-uid` of this push export → resume.
  3. Managed by anything else → `Conflict`; never touched.
  4. Unmanaged, `adoptExisting` false → `Conflict`; never touched.
  5. Unmanaged, `adoptExisting` true → adopt by `Update` with the read resourceVersion (never delete/recreate), then event `Adopted`. Refused (`AdoptionRefused`) when the object is: a Secret of type `kubernetes.io/service-account-token` or `bootstrap.kubernetes.io/token`; a ConfigMap named `kube-root-ca.crt`; controller-owned by something else; `immutable: true`; or of a Secret type the rendered data cannot satisfy.
  A missing object is created with `Create`; `AlreadyExists` re-enters this list.
- **Rationale**: Optimistic concurrency closes the check-then-write gap. Secret `type` is immutable, so an adopted Secret keeps its type.
- **Alternatives considered**: Server-side apply with force (would take over fields silently — the PRD behaviour the spec rejected).

## R12. Rendering

- **Decision**: rendered = source data restricted to `export.spec.keys` (all when empty), then renamed by the import's `keyMapping`. Failures deliver nothing and keep last data: `KeyMissing`, `KeyCollision`, `TooLarge` (1 MiB, the existing Secret/ConfigMap limit), `SourceMissing`, `SourceNotExportable`.
  - Secret copy: new copies take the source type if the rendered keys satisfy that type's required keys, else `Opaque`. Existing copies keep their type.
  - ConfigMap copy: valid UTF-8 values go to `data`, everything else to `binaryData`; bytes are never altered.
  - Source labels, annotations and owner references are not copied.
- **Rationale**: Spec edge cases and assumptions; pull secrets must stay `kubernetes.io/dockerconfigjson` to work.
- **Alternatives considered**: Always `Opaque` (breaks imagePullSecrets); templating (out of scope).
- Mapping collisions knowable from the import alone, or from `export.spec.keys`, are refused at creation; with an all-keys export they can only surface at sync as `KeyCollision`.

## R13. Status shape and write volume (FR-006, FR-012)

- **Decision**:
  - Import: condition `Synced`, `lastSyncTime`, `sourceVersion` (source Secret resourceVersion), `observedGeneration`, `boundExportUID`. `lastSyncTime` moves when content is written, not on no-op resyncs.
  - Export: condition `Ready`, `observedGeneration`, `consumers[]` (`namespace`, optional `cluster`, `lastSyncTime`, `listed`, optional `conflict`), `consumerCount`, `truncated`. Rebuilt from caches, written at most once per 10 s per export. At most 5,000 entries; beyond that `truncated: true` and `consumerCount` stays exact.
- **Rationale**: 4,100 entries is roughly 0.5 MB — inside the etcd object limit, but only if writes are coalesced. The cap stops a selector export from making its own status unwritable.
- **Alternatives considered**: A per-consumer status object (new kind, more RBAC); no cap (object can exceed the storage limit). **Confirm**: the cap is a bounded departure from FR-006's "every namespace".

## R14. Peer registration (FR-030)

- **Decision**: Cluster-scoped `SecretSharingPeer`, name = cluster ID. Spec: `endpoints[]` (https URLs, no userinfo/query/fragment, 1–8), `caBundle` (required), `audience` (required), `identity.username` (the exact username the peer's sharing component has in this cluster). No default role grants any access to it; the controller role gets read.
- **Rationale**: Both directions need the registration: the controller for outbound calls, the API server to recognise an inbound peer. One object read by both is harder to get inconsistent than two files, and creating it is a cluster-admin action like registering a webhook or APIService. Imports carry only `spec.sourceCluster`.
- **Alternatives considered**: Files on both components (static, strongest boundary, but two copies to drift and no API-level test path); fields on the import (the PRD design the spec rejected). **Confirm** with SIG Auth.

## R15. Peer authentication and the remote interface (FR-031 to FR-034)

- **Decision**:
  - Outbound credential: a `TokenRequest` for `kube-system/secret-sharing-controller` with `audiences: [peer.spec.audience]`, 1 h expiry, renewed at 80 % of lifetime, cached per peer, never written to disk. Peers whose `audience` is shared with another peer are not used (fail closed).
  - Inbound: the operator trusts the peer's ServiceAccount issuer through the existing structured authentication configuration (JWT authenticator) with that audience and a username prefix. No new authenticator.
  - Interface: create-only subresource `secretexports/fetch` (kind `SecretExportFetch`). The handler requires the caller's username to equal exactly one peer's `spec.identity.username` (that peer's name is the cluster ID), then requires the export's `remoteConsumers` to list that cluster ID and the requested namespace, and that the representation is allowed. RBAC on `secretexports/fetch` comes only from an unbound ClusterRole `system:secret-sharing:peer` that the operator binds per peer.
- **Rationale**: An audience-bound token is rejected by the issuing cluster (not an API audience) and by every other peer (different audience) — FR-032. Exact-username match means another workload in the peer cluster, even with a token for the right audience, is not the peer — FR-033 and US8-6. A subresource rides the API server's existing authn, authz, audit, APF and TLS.
- **Alternatives considered**: A separate listener in the controller (new port, new authn stack); mTLS client certificates (needs a cross-cluster PKI rollout); one audience for all peers (replayable, rejected by the spec).
- **Audit**: fetch responses carry Secret data. The reference audit policy gets `secretexports/fetch` at `Metadata`, next to `secrets`; documented for operators with their own policy.
- **Disclosure**: a connected peer can tell "export not found" (404) from "not authorized" (403). Local import creation already distinguishes these by FR-009, so nothing new is revealed.

## R16. Outbound HTTP rules (FR-031, FR-036)

- **Decision**: One client per peer built with `rest.HTTPClientFor` plus:
  - `CheckRedirect`: at most 3 hops, each to a scheme+host+port equal to one of the same peer's endpoints; otherwise failure.
  - TLS roots = `caBundle` only. 10 s timeout. Response body capped at 2 MiB.
  - Unknown peer → `PeerUnknown`, no request.
  - Endpoints tried in order; a failure moves to the next.
  - Classification: `Unreachable`, `TrustFailure`, `NotAuthorized` (401/403), `ExportNotFound` (404), `PeerError` (everything else, including a 2xx that does not decode).
  - Message = class + status code; the peer's text is included only when the body decodes as `metav1.Status`, truncated to 256 characters. Bodies are never logged or stored.
- **Rationale**: client-go re-attaches the bearer token on every hop, so the redirect allow-list is what keeps the credential at the peer.
- **Alternatives considered**: Disable redirects (spec explicitly allows 3 to same-peer endpoints, useful behind load balancers).
- Refresh: `--secret-sharing-remote-sync-period` (default 60 s, minimum 10 s) with jitter (FR-035).

## R17. Default roles (FR-016, FR-034, FR-037, FR-038)

- **Decision**: In `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, when the gate is on: `system:aggregate-to-edit` gets read/write on `secretexports` and `secretimports`; `system:aggregate-to-view` gets read on both (status is part of the object). Nobody gets `*/status`, `push`, `secretexports/fetch` or `secretsharingpeers`.
- **Rationale**: Exports and imports hold names, never values, so `view` reading them is safe. Existing edit already implies Secret read/write, so FR-007/FR-011 pass for default roles.
- **Alternatives considered**: Leaving roles to operators (fails SC-003).

## R18. Events, metrics, logs (FR-039 to FR-041)

- **Decision**: Events on imports, emitted on state transitions only. Metrics (ALPHA, `component-base/metrics`): `secret_sharing_sync_total{kind,result}`, `secret_sharing_sync_duration_seconds{kind}`, `secret_sharing_remote_fetch_total{peer,result}` (only registered peer names become label values), `secret_sharing_export_consumers{namespace}`. Log lines carry object references and reasons only.
- **Rationale**: Bounded label cardinality; no value ever reaches a formatter. A unit test feeds marker values through every failure path and asserts they are absent from status, events, metrics and logs.

## R19. kubectl (FR-045)

- **Decision**: `kubectl create secretexport` and `kubectl create secretimport` in `staging/src/k8s.io/kubectl/pkg/cmd/create`; describers in `staging/src/k8s.io/kubectl/pkg/describe`; server-side table columns in `pkg/printers/internalversion`.
- **Rationale**: Same shape as the existing `create` generators. `kubectl describe secretimport` is the single command SC-007 asks for.
- **Alternatives considered**: A `kubectl sharing` plugin (`migrate` is out of scope; nothing else needs it).

## R20. Validation style

- **Decision**: Hand-written validation in `pkg/apis/sharing/validation`. Cross-object and authorizer checks stay in the registry.
- **Rationale**: Works regardless of where the declarative-validation migration stands for new groups. **Confirm** with API reviewers whether new alpha types must use validation-gen tags; switching is mechanical.

## R21. Testing strategy

- **Decision**: Unit tests beside each package; `test/integration/secretsharing` (API server plus in-process controller; two API servers for the peer story, the second trusting the first's ServiceAccount issuer via authentication configuration); e2e in `test/e2e/auth` labelled with the feature gate; etcd storage fixtures and API round-trip data updated.
- **Rationale**: The security invariants (SC-005, SC-006, SC-009) are assertable in integration tests without nodes; e2e covers Pod consumption and rotation.

## Open items for reviewers

| Item | Reviewer | Section |
|------|----------|---------|
| Per-controller QPS multiplier | SIG Scalability | R9 |
| `SecretSharingPeer` as an API object instead of files | SIG Auth | R14 |
| `delete` check on import deletion | SIG Auth | R5 |
| 5,000-entry cap on export status | API reviewers | R13 |
| Declarative validation for the new group | API reviewers | R20 |
| Namespace-label race on rotation | SIG Auth | R6 |

No `NEEDS CLARIFICATION` items remain.
