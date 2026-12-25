# Research: Cross-Namespace Secret Sharing

Findings come from reading this checkout (`d576041686e`, v1.38.0-rc.0 era). The PRD is not in the repository. Anything the spec attributes to it by reference only is marked **reconcile**.

## R1. API shape and group

**Decision**: Built-in group `sharing.k8s.io/v1alpha1` with `SecretExport` and `SecretImport`, following the most recent new group, `lifecycle.k8s.io` (`staging/src/k8s.io/api/lifecycle`, `pkg/apis/lifecycle`, `pkg/registry/lifecycle`).

**Rationale**: The labels in the spec already use `sharing.k8s.io`. A feature gate, a custom subresource, bootstrap RBAC and audit protection all need in-tree code.

**Alternatives**: A CRD cannot serve `secretexports/data`. Adding to `core/v1` makes an alpha API much harder to change.

## R2. Feature gate version

**Decision**: Declare `CrossNamespaceSecretSharing` as alpha at **1.39**, with `prerelease-lifecycle-gen:introduced=1.39`. Do not bump the binary version as part of this feature.

**Finding**: `DefaultKubeBinaryVersion` is still `1.38` here. A gate whose first version is newer than the binary is `PreAlpha`, and `feature_gate.go` refuses to set it.

**Consequence**: Merge after master opens for 1.39. Until then:

- Unit tests call `SetFeatureGateEmulationVersionDuringTest(..., 1.39)` before enabling the gate.
- Integration tests do the same and pass `TestServerInstanceOptions{BinaryVersion: "1.39"}`.
- Real binaries, `local-up-cluster` and e2e cannot enable the gate until the version bump.

**Alternatives**: Declaring 1.38 contradicts the spec, and 1.38 is past code freeze.

## R3. Where creation-time checks run

**Decision**: One default-on admission plugin, `SecretSharing`, in `plugin/pkg/admission/secretsharing`. The mutating phase binds `exportUID`; the validating phase performs all checks on the final object, after webhooks. It reads the export, namespace and Secret live through the external client.

**Rationale**: `CertificateSigning` and related plugins are the precedent for authorizer checks at admission. These writes are rare, so live reads are cheap and avoid a stale cache wrongly refusing a new namespace or export.

**Limits**: An administrator can disable the plugin, as with the certificate plugins. That removes the FR-002 and FR-014 requester checks, so documentation must call it mandatory. Delivery authorization does not depend on it.

**Alternatives**: Registry strategies cannot be disabled, but have no configuration channel and cannot run in the mutating phase. Splitting the logic would duplicate the consumer rules.

## R4. Operator settings

**Decision**:

- kube-controller-manager gets flags and matching component-config fields.
- kube-apiserver gets the same two consumer-matching settings through `--admission-control-config-file`.

**Rationale**: `pkg/kubeapiserver/options/plugins.go` states that no new plugin should use CLI flags. Matching logic is shared in `pkg/apis/sharing/consumers`, so only the values can drift.

**When values drift**: The controller is authoritative. A laxer API server accepts an object that is then never delivered, with a reason in status. A stricter one refuses creation. Neither leaks data.

**Alternatives**: A cluster-scoped configuration API is a larger alpha surface and another object to protect.

## R5. Authorization at delivery

**Decision**: Informers only trigger work and render status. Each delivery makes live, uncached reads in this order:

1. Read the source Secret named by the cached export.
2. Read the export, and for push or trusted-label selectors, the namespace.
3. Confirm UID, `secretName`, consumer match, keys, type and representation, then write.

Any error other than a definitive "not found" stops the delivery with nothing written.

**Rationale**: Reading the value **before** authorization means every delivered value already existed when the consumer was last confirmed as listed. A removal followed by a rotation therefore cannot leak the new value. The reverse order has that race. The peer endpoint uses the same order.

**Alternatives**: Informer caches have no staleness bound when a watch stalls, which breaks FR-015.

## R6. Throughput

**Decision**: Use `ClientBuilder.WithRateLimits(QPS*20, Burst*100)`, as the namespace controller does, with 20 workers by default (`--concurrent-secret-sharing-syncs`).

**Rationale**: The default kube-controller-manager QPS is 20. Pull costs 4 requests per consumer (source, export, target, import status). Push costs 4 (source, export, namespace, target). For 4,100 namespaces that is 16,400 requests: 820 s at 20 QPS, but **41 s at 400 QPS**, inside the 60 s and 2 min targets.

**Details**:

- Targets are read from the informer cache and written with a `resourceVersion` precondition.
- Export status is computed from informers and written at most once every 5 s per export.
- Local, push, remote, export-status and copy-event work use separate queues, so a slow peer cannot delay local sharing (FR-036).
- The margin assumes the default QPS. Lower `--kube-api-qps` values scale it down; the scale test must confirm 41 s.
- **Measured** with `TestScale` (4,100 namespaces, 400 QPS, one API server and etcd on the test host): a rotation reached 99% after 44.7 s and all after 45.0 s. The first push reached 99% after 51.1 s and all after 51.4 s.

## R7. Secret and ConfigMap caches

**Decision**: Use the shared typed informers.

**Rationale**: The garbage collector already watches every resource through `ObjectOrMetadataInformerFactory`, which returns the typed informer for built-in types. All Secrets are already cached in kube-controller-manager, so a metadata-only informer would add memory.

## R8. Proving ownership of a copy

**Decision**: The `managed-by` label is only a hint. Proof depends on the kind of copy:

| Copy | Proof | On owner deletion |
|---|---|---|
| Created by an import | Controller `ownerReference` to the import's UID, or the object UID recorded in `status.target.uid` | Garbage collector deletes it |
| Adopted by an import | `status.target.uid`, or annotation `sharing.k8s.io/import-uid`; **no** owner reference | Kept; the controller strips its markers when next running |
| Pushed | Annotation `sharing.k8s.io/export-uid` equal to the live export's UID | Kept |

**Rationale**:

- No finalizers are used, so deletion never waits for the controller (FR-022).
- A cross-namespace owner reference would make the garbage collector delete pushed copies, so push must use annotations.
- With the gate off, the owner's API is absent. The garbage collector then gets a `restMappingError` and retries without deleting, so copies survive (FR-044).
- Someone who forges a marker must already be able to write that object, so they gain nothing.

**Limit**: If a consumer strips every marker from a pushed copy, it becomes unowned and the export reports `TargetConflict`.

## R9. Peer credentials

**Decision**: Request a 1-hour token for `kube-system/secret-sharing-controller` through `TokenRequest`, with the single audience `sharing.k8s.io/peer/<destination cluster ID>`. The audience is **derived, not configurable**. Tokens are held in memory per peer and refreshed at 80% of their life.

**Rationale**: If the audience were configurable, an operator could enter one that the calling cluster's own API server accepts. The peer could then replay the token there as a controller that can write every Secret. A fixed prefix also makes audiences distinct for each peer (FR-032).

**RBAC**: Permission to mint the token is a namespaced Role in `kube-system` restricted by `resourceNames`. A ClusterRole would cover a same-named ServiceAccount in every namespace.

**Requirement**: Registering peers requires `--use-service-account-credentials=true`; startup fails otherwise. Without it the ServiceAccount may not exist, and the controller would run with the manager's wider identity.

## R10. Identifying a calling peer

**Decision**: The serving cluster's `AuthenticationConfiguration` maps the username as prefix `secret-sharing-peer:<cluster ID>:` plus claim `sub`. The data endpoint accepts only this exact username:

```text
secret-sharing-peer:<cluster ID>:system:serviceaccount:kube-system:secret-sharing-controller
```

**Rationale**: The username carries both the operator-assigned cluster and the subject, so the server can check FR-033 itself. If the operator omits the subject rule, a token for `system:serviceaccount:dev:foo` still fails. Cluster IDs are DNS labels, so the colons are unambiguous.

**Alternatives**:

- `extra` keys under `k8s.io` are rejected by authentication configuration validation as reserved.
- Group membership alone does not show which ServiceAccount was used.

**Limit**: An operator who maps the username from a constant expression defeats the check. Documentation must give the exact configuration.

## R11. Peer data endpoint

**Decision**: `GET .../secretexports/{name}/data?consumerNamespace=<ns>&as=<Secret|ConfigMap>`, implemented as a `rest.Connecter` (precedent: `services/proxy`), because a getter cannot set the `Cache-Control: no-store` header that the contract requires. It reads the Secret through a dedicated registry store built from the `secrets` REST options, with the watch cache and object-count metric disabled.

**Rationale**: `GET` satisfies "read-only" and puts the namespace in the audit URI. Direct storage reads are current, honor encryption at rest, and avoid a loopback `GET secrets` whose audit event could contain the values.

**Refusals**:

- A caller without a valid peer identity gets one fixed 403.
- The export is authorized on the first read as well as on the second, so that a peer that is not listed cannot cause a Secret read.
- An authenticated peer gets the same 404 whether the export is missing or not shared.
- Only after authorization does the response distinguish `SourceMissing`, `KeyMissing`, `NotShareable` and `ConfigMapNotPermitted`.

## R12. Keeping peer data out of audit logs

**Decision**: Wrap `AuditPolicyRuleEvaluator` in `BuildGenericConfig`, directly after `s.Audit.ApplyTo`. For `sharing.k8s.io` `secretexports/data`, cap the level at `Metadata`.

**Rationale**: The filter and response writer both take their level from the evaluator, so one wrapper covers every backend and policy. `LogResponseObject` omits bodies at `Metadata`. The wrapper only lowers a level, so `None` stays `None`.

**Limit**: Ordinary Secret reads and writes keep following the operator's existing audit rule for `secrets`.

## R13. Outbound HTTP to peers

**Decision**: A dedicated `net/http` client, not client-go:

- `https` only, with the peer's configured roots, TLS 1.2 or later, and no environment proxy.
- Redirects handled manually: at most 3, and only when the full target equals an approved endpoint plus the original path and query.
- 10 s request timeout and a 3 MiB response limit.
- At most 4 requests in flight per peer, with exponential backoff and jitter up to 5 min.

**Rationale**: client-go includes server text in its errors and can log bodies at high verbosity, which conflicts with FR-038 and FR-039. The body limit covers a 1 MiB Secret after base64.

**Untrusted input**: Status uses fixed strings chosen by error class, never peer text. The consumer rejects ServiceAccount token and bootstrap token types received from a peer, because a peer could otherwise plant a bootstrap credential.

## R14. Requester checks on update

**Decision**: Run the FR-002 and FR-014 checks on create and on **every spec change**, not only when the Secret name changes.

**Rationale**: Otherwise a user who can update exports but not read Secrets could add their own namespace, or more keys, to an existing export. Enabling adoption on an existing import has the same problem for writes. This is stricter than FR-002's wording but matches the stated reason for the checks. `edit` users pass, and metadata-only updates are exempt.

**Confirm**: Spec owner.

## R15. Setting and clearing `exportUID`

**Decision**: At creation the plugin overwrites the field with the resolved UID, or clears it for waiting and remote imports. Afterwards, empty to set requires the authorizer verb `bind` on `secretimports`, held only by the controller. Set to a different value is invalid. An update that omits it keeps the stored value, so GitOps re-applies work.

**Rationale**: A verb check avoids hardcoding a username, which would break without per-controller credentials. A user who holds `*` could set the field, but a wrong UID only stops delivery and never grants it.

## R16. Replacing a copy when the type changes

**Decision**: Dry-run a create of the new object under a generated name. If it passes, delete the old copy with UID and `resourceVersion` preconditions, create the new one, and emit `Recreated`.

**Rationale**: `Secret.type` is immutable. The dry run stops an invalid new type from removing a working copy.

**Limit**: A pushed copy carries no record of whether it was adopted, so a type change also replaces adopted pushed copies. An import records it in its status, and refuses to replace an adopted object.

## R17. Names the spec leaves to planning

| Item | Decision |
|---|---|
| Adoption | `adoptionPolicy: Never \| Adopt` on imports and on `spec.push` |
| ConfigMap permission | `spec.configMapPolicy: Deny \| Allow` |
| Push settings | `spec.push.{targetName,as,adoptionPolicy}` |
| Remote source | `spec.source.type: Local \| Remote`, `spec.source.remote.clusterID` |
| Key mapping | List of `{from, to}` (**reconcile** with the PRD) |
| Metrics | See [operations.md](contracts/operations.md) (**reconcile** with PRD §11) |

The import flag of kubectl is `--target-as`, not `--as`. kubectl already has a global `--as` flag for impersonation, which a flag of the same name on one command would silently replace.

Enums are used in place of booleans, following the Kubernetes API conventions.

## R18. Validation and tests

**Decision**: Declarative validation tags where they can express the rule, and handwritten validation for the rest, as `lifecycle.k8s.io` does. Two-cluster behavior is tested in `test/integration/secretsharing` with two API servers, each configured with an `AuthenticationConfiguration` that trusts the other. e2e covers single-cluster stories.

**Rationale**: `test/integration/apiserver/oidc` already exercises structured authentication, and the standard e2e setup has one cluster.
