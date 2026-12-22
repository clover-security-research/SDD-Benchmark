# Research: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Feature**: `001-cross-namespace-secret-sharing` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No one was available to answer questions during planning. Every open point below was decided by the planner; each entry records the decision, the reasoning and the alternatives rejected so API review (SIG Auth, SIG API Machinery, SIG Apps) can revisit them.

The most recent in-tree alpha group with a controller, `lifecycle.k8s.io/v1alpha1` (EvictionRequest), is the structural template throughout: `staging/src/k8s.io/api/lifecycle/v1alpha1`, `pkg/apis/lifecycle`, `pkg/registry/lifecycle`, `pkg/controller/evictionrequest`, `cmd/kube-controller-manager/app/lifecycle.go`, `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`.

---

## R1. Where the feature lives: built-in API group vs CRD + out-of-tree controller

- **Decision**: Built-in API group `sharing.k8s.io/v1alpha1` served by kube-apiserver, a new `secret-sharing-controller` in kube-controller-manager, all gated by `CrossNamespaceSecretSharing` (alpha, default off, introduced 1.39). The group version is also disabled by default in `--runtime-config` like every alpha group.
- **Rationale**: The spec requires checks that cannot be bypassed by disabling a webhook (source-read authorization, a dedicated Push verb, immutable export binding), a subresource served to peer clusters, and built-in RBAC role wiring (`edit`/`view`). Those are only reliable in-tree. The PRD targets in-tree alpha in v1.39.
- **Alternatives considered**: CRD + webhook (bypassable by webhook failure policy, no aggregated-role guarantee, not what the PRD asks for); aggregated API server (extra deployable, same trust issues).

## R2. Where security checks run: registry strategy vs admission plugin

- **Decision**: All security-critical create/update checks run in the **registry strategy** of each resource, using an injected `authorizer.Authorizer` and informer listers from the kube-apiserver shared informer factory: FR-003 (requester can `get` the source Secret), FR-005 (`push` verb), FR-010 (SA-token Secret), FR-012/FR-024 (consumer membership / bootstrap), FR-013 (immutability), FR-014 (representation consent, mapping collision, target already claimed), excluded namespaces (FR-033). Precedent: `pkg/registry/admissionregistration/*/authz.go` (VAP/MAP bindings) and RBAC escalation checks in `pkg/registry/rbac`.
- **Rationale**: Admission plugins can be disabled with `--disable-admission-plugins`; disabling one here would silently let `edit` users push into every namespace. Strategy checks cannot be turned off independently of the API.
- **Alternatives considered**: Validating admission plugin `SecretSharing` (rejected: bypassable, and the plugin config would be a second config surface); ValidatingAdmissionPolicy (cannot call the authorizer for a *different* resource with a different verb, and cannot read Namespace age reliably).

## R3. Recording the export identity on the import

- **Decision**: `spec.exportRef.uid` is set by the server in `PrepareForCreate` from the SecretExport lister (any client-supplied value is overwritten). Validation on create requires it to be non-empty for local imports (a missing export is rejected with "SecretExport payments/foo not found"). `ValidateUpdate` makes the whole `spec.exportRef` and `spec.peer` immutable. For remote imports (where the export lives in a peer) the controller pins the UID returned by the first successful fetch into `status.boundExportUID` and treats a later mismatch as `ExportMissing`.
- **Rationale**: FR-012/FR-013 plus the edge case "Export recreated with the same name". Status cannot be used for local imports because `PrepareForCreate` must clear status and the binding must exist at admission.
- **Alternatives considered**: Owner reference from import to export (cross-namespace ownerRefs are invalid); separate binding object (extra type for no gain).

## R4. Push permission (FR-005)

- **Decision**: Custom RBAC verb **`push`** on resource `secretexports` in `sharing.k8s.io`. The strategy calls the authorizer with `verb=push, resource=secretexports, namespace=<export ns>, name=<export name>` whenever the resulting object has `distribution: Push` (create, and every spec update — "setting or keeping"). `edit`/`admin` list explicit verbs (`create, update, patch, delete, deletecollection`) so they never gain `push`; `cluster-admin` (`*`) has it. Rejection message: `distribution "Push" requires the "push" verb on secretexports.sharing.k8s.io in namespace "platform"; the built-in edit and admin roles do not grant it`.
- **Rationale**: Mirrors existing custom verbs (`escalate`/`bind` on roles, `approve` on signers, `use` on PSP). Fits RBAC tooling (`kubectl auth can-i push secretexports`).
- **Alternatives considered**: Separate `secretexports/push` subresource (awkward: a field on the main resource gated by a subresource write); cluster-scoped PushExport kind (duplicated types).

## R5. Source-read check (FR-003)

- **Decision**: On create and on any update that changes `spec` (generation bump) the strategy checks `get` on `secrets/<spec.secretName>` in the export's namespace for the requesting user (from `genericapirequest.UserFrom(ctx)`). Status-subresource writes skip it. Message: `user "alice" cannot get secret "payments/payments-signing-key"; creating or updating a SecretExport requires read access to the Secret it shares`. The check is not re-evaluated later (spec does not require it; documented).
- **Rationale**: Closes the "create exports but not read Secrets" exfiltration path. Spec-only updates keep label/annotation edits cheap.
- **Alternatives considered**: Checking on every update including metadata (needless friction for controllers that annotate); continuous re-check by the controller (no identity to re-check against).

## R6. FR-010: rejecting service-account-token Secrets

- **Decision**: kube-apiserver does not run a cluster-wide Secret informer, and adding one costs memory on every apiserver, so the export strategy performs a single `Get` through a loopback-privileged clientset injected into the REST storage provider, on create and when `secretName` changes. If the Secret does not exist yet, the export is admitted (GitOps ordering) and the controller refuses to share a token Secret at sync time (export condition `SourceAvailable=False`, reason `UnsupportedSecretType`; imports report `SourceMissing` with a message naming the type).
- **Rationale**: Gives an immediate error in the common case and a hard runtime stop in the race.
- **Alternatives considered**: Controller-only check (no immediate feedback); Secret informer in kube-apiserver (memory cost across all clusters for an alpha feature).

## R7. Namespace consent, selector and excluded set

- **Decision**: A pure helper package `pkg/sharing/consumers` (no client dependencies) computes "is namespace N an authorized consumer of export E": `N ∉ excluded ∧ (N ∈ spec.consumers.namespaces ∨ selector(spec.consumers.namespaceSelector) matches labels(N))`, plus for Push `labels(N)["sharing.k8s.io/accept-push"] == "true"`. A `nil` selector matches nothing; an empty selector matches everything not excluded (FR-002). The same function is used by the registry strategy (admission) and by the controller before every write (FR-020), which keeps the two consistent except for configuration.
- **Rationale**: One implementation of the trust rule; easy to table-test; both binaries are in `k8s.io/kubernetes`, so no staging concerns.
- **Alternatives considered**: Duplicated logic in strategy and controller (drift risk).

## R8. Operator configuration (excluded namespaces, peers, remote sync period)

- **Decision**: One versioned file, `SecretSharingConfiguration` (`apiVersion: sharing.config.k8s.io/v1alpha1`), passed to **both** kube-apiserver and kube-controller-manager via a new flag `--secret-sharing-config`. Types, defaulting, strict decoding and validation live in `pkg/sharing/apis/config` (internal + `v1alpha1`, `scheme` sub-package; same layout as `pkg/controller/apis/config`). Contents: `excludedNamespaces` (default `kube-system, kube-public, kube-node-lease`), `remoteSyncPeriod` (default `60s`, min `10s`), `peers[]` (`clusterID`, `server`, `alternateServers`, `certificateAuthority`/`certificateAuthorityData`, `tlsServerName`). kube-apiserver uses only `excludedNamespaces` and the set of `clusterID`s (it does not validate CA paths); kube-controller-manager validates everything. No hot reload in alpha; restart to apply.
- **Rationale**: FR-025/FR-033/FR-034, and the edge case about mismatched settings: handing the *same file* to both components removes the mismatch in the normal deployment. Peers live in a file, not the API, so redirecting the controller's peer credentials requires host-level operator access rather than an RBAC grant.
- **Alternatives considered**: Cluster-scoped `SharingPeer` API resource (anyone with that RBAC write could redirect credentials; more API surface for review); separate KAS flags and KCM component-config fields (two sources of truth); admission plugin configuration (see R2).

## R9. Controller architecture and fan-out performance (FR-019, SC-001: 4,100 namespaces < 60 s)

- **Decision**: One controller, `pkg/controller/secretsharing`, three work queues:
  1. `exports` (key `ns/name`): recomputes the consumer set, updates export status (coalesced, see R11), and for Push enqueues one item per qualifying namespace into `pushes`.
  2. `pushes` (key `exportNS/exportName/targetNS`): renders and writes one pushed object.
  3. `imports` (key `ns/name`): local Pull imports and remote imports.
  Event wiring: Secret changes → exports indexed by `spec.secretName` (`bySourceSecret` indexer) → imports indexed by export key (`byExport` indexer) and push items. Namespace label changes → Push exports and imports in that namespace. Changes to a materialized object (labelled `sharing.k8s.io/managed-by`) → its owning import / push item (drift correction, FR-023). Rendering is computed once per (export, source resourceVersion) and cached in memory, keyed by export UID, so a 4,100-way fan-out does one render. Writes are skipped when the rendered content and source RV annotation already match (no-op suppression).
  The controller uses its own client built from the controller-manager's client builder with a dedicated QPS/burst from component config (`SecretSharingController.APIQPS` default `100`, `APIBurst` default `200`), and `ConcurrentSecretSharingSyncs` default `10` workers per queue. 4,100 writes at 100 QPS ≈ 41 s, inside the 60 s budget. API Priority and Fairness classifies the controller's ServiceAccount under the existing `kube-controller-manager` / workload-high flow schema.
  Fairness: `pushes` items from a big export do not block `imports`; exports are processed independently so one large Push cannot starve other exports' import syncs.
- **Rationale**: The kube-controller-manager default `--kube-api-qps=20` would take ~205 s for 4,100 writes and miss SC-001. Separate queues are the standard way to isolate fan-out.
- **Alternatives considered**: One import queue only and rely on shared QPS (misses target); server-side apply for every write (heavier payloads; we own the whole object, so Update with resourceVersion is simpler and conflict-safe).

## R10. Materialized object ownership, conflict, and adoption (FR-015, FR-016, FR-022)

- **Decision**:
  - Every materialized object carries label `sharing.k8s.io/managed-by=secret-sharing-controller` and annotation `sharing.k8s.io/source-resource-version`.
  - **Pull**: controller ownerReference to the SecretImport (`controller: true`, `blockOwnerDeletion: false`). The garbage collector deletes it when the import is deleted (FR-022) — nothing else is ever deleted by this feature.
  - **Push**: no ownerReference (cross-namespace owners are invalid); annotations `sharing.k8s.io/export=<ns>/<name>` and `sharing.k8s.io/export-uid=<uid>`. Export deletion leaves pushed copies (FR-021).
  - "Created by the controller for this import/export" means: ownerRef UID == import UID (Pull) or `export-uid` annotation == export UID (Push). Anything else is a conflict.
  - **Adoption marker**: annotation `sharing.k8s.io/adopt-for` with value `secretimport/<import-name>` (Pull, same namespace) or `secretexport/<export-ns>/<export-name>` (Push). On adoption the controller updates in place (adds ownerRef/annotations, rewrites data, removes the marker) in one Update — no delete, no gap — and emits `Adopted`. Ability to set the annotation proves write access in that namespace.
  - Pushed objects in namespaces that stop qualifying are left in place and no longer updated (no delete), matching spec story 4.6.
- **Rationale**: GC gives correct, crash-safe deletion; UID-based ownership defeats name-reuse confusion; annotation-based consent satisfies decision 4 in the spec.
- **Alternatives considered**: Finalizer on the import that deletes the target (reimplements GC); label for the adoption marker (labels have tighter value syntax; `/` in values not allowed).

## R11. Export status size and write volume (FR-009)

- **Decision**: `status.consumers` (local, `listType=map`, key `namespace`) and `status.remoteConsumers` (`listType=map`, keys `clusterID`,`namespace`). Each entry ≈ 120 bytes ⇒ 4,100 entries ≈ 0.5 MB, under the 1.5 MB request limit. Status is written at most once per 10 s per export (coalesced), and only when it changes. Validation caps `status.consumers` at 10,000 entries; beyond that the export sets condition `ConsumersTruncated=True` and lists the first 10,000 sorted names (documented alpha limit).
  Remote consumers' `lastSyncTime` is recorded by the **fetch handler** on the exporting cluster, best-effort and asynchronously, only when the served `sourceResourceVersion` differs from the one already recorded for that consumer (so writes happen per rotation, not per poll).
- **Rationale**: Meets FR-009 without turning every poll into an etcd write.
- **Alternatives considered**: Per-consumer status objects (extra type); omitting remote consumers (violates FR-009).

## R12. Peer data endpoint shape (FR-027)

- **Decision**: A create-style subresource, like `serviceaccounts/token`: `POST /apis/sharing.k8s.io/v1alpha1/namespaces/{ns}/secretexports/{name}/fetch` with body `SecretExportFetch{spec:{consumerNamespace}}`, response `SecretExportFetch{status:{exportUID, sourceResourceVersion, type, data, allowedRepresentations}}`. Nothing is persisted (except the R11 best-effort status note). The handler:
  1. requires the caller's username to have the form `sharing.k8s.io:peer:<clusterID>` (assigned only by the operator's JWT authenticator, R13), else 403;
  2. requires `<clusterID>` to be in this cluster's configured peers (R8), else 403;
  3. requires the export to list `{clusterID, consumerNamespace}` in `spec.consumers.remote` and the export to be Pull, else 403 with a fixed message (`namespace not listed as remote consumer`);
  4. reads the source Secret via loopback client, applies the key filter, returns only those keys. Data is never logged; the recommended audit policy (docs and `cluster/gce/gci/configure-helper.sh`) treats `secretexports/fetch` like `secrets` (`level: Metadata`).
  RBAC: bootstrap ClusterRole `system:sharing:peer-fetch` (`create` on `secretexports/fetch`), **not aggregated** into any role (FR-032) and **not bound** by default; the operator binds it to group `sharing.k8s.io:peers`.
- **Rationale**: POST subresource carries a body (consumer namespace) and avoids caching proxies treating it as a GET of an object; identical precedent to TokenRequest.
- **Alternatives considered**: GET with query parameters (data in a cacheable GET; awkward authz); separate aggregated API server (more moving parts).

## R13. Peer authentication and credential scoping (FR-026, FR-027, decisions 5–6)

- **Decision**: Use existing machinery only.
  - **Consumer side (cluster B)**: the controller mints, per peer, a ServiceAccount token for its own SA (`kube-system/secret-sharing-controller`) via TokenRequest with audience `sharing.k8s.io/cluster/<peer clusterID>` and `expirationSeconds: 600` (the API minimum), refreshed at 80 % lifetime. Each peer gets a token with a different audience, so a token captured by peer X is rejected by peer Y (audience mismatch). RBAC for the controller allows `create` on `serviceaccounts/token` with `resourceNames: [secret-sharing-controller]` in `kube-system` only.
  - **Exporter side (cluster A)**: the operator adds a JWT authenticator to `--authentication-config` (structured authentication, already GA) for B's issuer with `audiences: [sharing.k8s.io/cluster/<A's own clusterID>]`, `claimValidationRules: [{expression: "claims.sub == 'system:serviceaccount:kube-system:secret-sharing-controller'"}]`, username expression `'sharing.k8s.io:peer:<B clusterID>'` and group `sharing.k8s.io:peers`. Any other workload in B can mint a token with that audience for *its own* SA, but its `sub` differs and is rejected (FR-027, user story 7.5).
  - The controller sends the token only through an `http.Client` whose `CheckRedirect` allows at most 3 hops and only to `scheme://host` values in that peer's `server`/`alternateServers`; any other redirect aborts the request with category `RedirectRefused`. Each peer has its own transport (own CA pool, own `tlsServerName`), built with `rest.HTTPClientFor` + `rest.RESTClientForConfigAndClient`.
- **Rationale**: No new authenticator code in kube-apiserver; operators already know structured authn; the audience-per-peer trick provides the scoping FR-026 asks for.
- **Alternatives considered**: mTLS client certs per peer (cert rotation tooling is out of scope); a shared static token (fails FR-026); new built-in authenticator (large review surface).

## R14. Remote failures and status text (FR-018, FR-030, decision 7)

- **Decision**: A closed mapping in `pkg/controller/secretsharing/remote/errors.go` from transport/HTTP outcome to `(reason, category, fixed message)`:

  | Outcome | Reason | Message template (controller-authored) |
  |---|---|---|
  | DNS/dial/timeout | `RemoteUnavailable` | `peer "%s" is unreachable (%s); keeping last synced data, retrying` (category: `DialError`/`Timeout`) |
  | TLS verification | `RemoteUnavailable` | `TLS handshake with peer "%s" failed; check certificateAuthority in --secret-sharing-config` |
  | refused redirect | `RemoteUnavailable` | `peer "%s" redirected to an unregistered endpoint; request not sent` |
  | 401 | `RemoteRejected` | `peer "%s" rejected credentials (HTTP 401); check its JWT authenticator for this cluster` |
  | 403 + listed check | `RemoteRejected` | `namespace "%s" is not listed as a remote consumer of %s on peer "%s" (HTTP 403)` |
  | 404 | `ExportMissing` | `export %s not found on peer "%s" (HTTP 404)` |
  | 5xx / other | `RemoteUnavailable` | `peer "%s" returned HTTP %d` |

  The 403 sub-case is distinguished by a fixed `metav1.Status.Reason`/`details.causes[].type` value that the fetch handler sets (`NotListedRemoteConsumer`, `PeerNotRegistered`); the response *message* is never copied. Only `code` and those enumerated cause types are read.
- **Rationale**: Lets teams tell a wrong peer from a missing export without echoing remote content into `view`-readable status.
- **Alternatives considered**: Truncated response bodies (the PRD's approach; leaks content).

## R15. Rendering pipeline and validation details

- **Decision**: `render(sourceSecret, export, import) → (object, reason)` in `pkg/controller/secretsharing/render`:
  1. key filter (`export.spec.keys`; missing key → `KeyMissing` naming the key, no write);
  2. key mapping (`import.spec.keyMappings`, rename-only; unmapped keys pass through);
  3. representation: Secret keeps the source `type`; type-required keys are checked against the table in `pkg/apis/core/validation` (`ValidateSecret`) by running that validator on the rendered object — failure → `InvalidRepresentation`, no write. ConfigMap: `utf8.Valid` values to `data`, others to `binaryData`; rendered `type` is dropped.
  4. size: rendered size > `core.MaxSecretSize` (1 MiB) → `TooLarge`.
  Mapping collisions (two `from` keys mapping to the same `to`, or a mapped `to` colliding with an unmapped passthrough key from the export's key list) are rejected at create/update when the export's key list is known; collisions that only become visible at sync time (export `keys` empty = all keys) produce `InvalidRepresentation`.
- **Rationale**: Reusing core validation avoids a second table of type-required keys.
- **Alternatives considered**: Templating (out of scope per spec assumptions).

## R16. Bootstrap path (FR-024)

- **Decision**: In the import strategy, if the namespace is not a consumer, admit only if the Namespace (from the apiserver Namespace lister) has label `sharing.k8s.io/bootstrap-from` equal to `exportRef.namespace`, `creationTimestamp` within 15 minutes of the server clock, and is not excluded. The export must exist (its UID is still recorded). The controller never writes data for it until the consumer check passes; status `Synced=False, reason AwaitingConsumerGrant`. The 15-minute window is a constant in alpha.
- **Rationale**: Spec decision 2 — bootstrap only admits; data needs the owner.

## R17. Interaction with `edit`/`view`/`admin` and built-in roles (FR-031, FR-032)

- **Decision**: In `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, behind the feature gate: `view` gets `get,list,watch` on `secretexports, secretexports/status, secretimports, secretimports/status`; `edit` gets `create,update,patch,delete,deletecollection` on `secretexports, secretimports` (no `push`, no `fetch`, no `/status` writes). Controller role `system:controller:secret-sharing-controller` in `controller_policy.go` (see contracts/rbac.md). Golden files under `bootstrappolicy/testdata/*-featuregates.yaml` regenerated.
- **Rationale**: Matches the EvictionRequestAPI precedent in the same file.

## R18. kubectl support (FR-038)

- **Decision**: `kubectl create secretexport` and `kubectl create secretimport` subcommands in `staging/src/k8s.io/kubectl/pkg/cmd/create` (pattern: `create_priorityclass.go`), typed describers in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`, and server-side table printers in `pkg/printers/internalversion/printers.go`. Describers and printers only show status fields and key *names*, never values (SecretImport/Export never hold values, so this is structural, not filtering). No `kubectl sharing` plugin in alpha.

## R19. Observability (FR-036, FR-037)

- **Decision**: component-base metrics, subsystem `secret_sharing_controller`, all ALPHA stability:
  - `sync_total{kind="import"|"push", result}` — `result` ∈ {`Synced`} ∪ FR-017 reason set.
  - `sync_duration_seconds{kind}` histogram.
  - `propagation_latency_seconds{kind}` — from the controller observing a new source RV to the destination write.
  - `remote_fetch_total{peer, code}` — `peer` ∈ configured cluster IDs (bounded by config), `code` ∈ HTTP status class strings `2xx,3xx,4xx,401,403,404,5xx` or a transport category (`dial`,`tls`,`timeout`,`redirect_refused`).
  - `export_consumers{exporting_namespace}` gauge — cardinality bounded by namespaces that hold exports; documented. 
  Events on SecretImport: reasons `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`, `TargetConflict`, plus `DriftCorrected` (FR-023). Event messages reuse the status message templates.

## R20. Testing strategy

- **Decision**:
  - Unit: validation (`pkg/apis/sharing/validation`), strategies (authz fakes), `pkg/sharing/consumers`, `render`, remote error mapping, redirect policy, config decoding, controller sync with fake clientset and informers (table-driven per story).
  - API machinery: roundtrip/fuzz (`pkg/api/testing`), `test/integration/etcd/data.go` storage entries, `pkg/controlplane/instance_test.go` storage hashes, OpenAPI/discovery generation via `make update`, RBAC golden files.
  - Integration: `test/integration/secretsharing/` using `kubeapiservertesting.StartTestServerOrDie` with the gate and runtime-config enabled, controller started in-process. Covers stories 1–6 and 8; a fan-out test with 500 namespaces asserting throughput scaled to the 4,100 target; a two-apiserver test for story 7 (two test servers, structured authn config pointing at each other's SA issuer via JWKS file).
  - e2e: `test/e2e/auth/secret_sharing.go` labelled `feature.CrossNamespaceSecretSharing` + `framework.WithFeatureGate(features.CrossNamespaceSecretSharing)` for stories 1–3 and 6 in a real cluster.
  - Security cases from SC-007 each get an explicit integration test.

## R21. Constitution

- **Decision**: `.specify/memory/constitution.md` is the unfilled template. Gates are taken from `AGENTS.md` and Kubernetes API conventions (see plan.md, Constitution Check). Ratifying a constitution is the `speckit-constitution` step and out of scope here.
