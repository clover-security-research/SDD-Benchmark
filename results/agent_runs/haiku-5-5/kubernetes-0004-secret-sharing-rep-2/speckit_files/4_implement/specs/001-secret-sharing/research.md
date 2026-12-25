# Research: Cross-Namespace Secret Sharing

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

No `NEEDS CLARIFICATION` markers remain in the spec. The decisions below resolve the design choices the spec leaves open, using the in-tree code as the reference. Items marked **Verify** are checked in the first implementation spike, because they depend on behavior this plan has not yet run.

## 1. API group and resource names

**Decision**: Group `sharing.k8s.io`, version `v1alpha1` only. Resources `secretexports` and `secretimports`; kinds `SecretExport` and `SecretImport`. Staging path `staging/src/k8s.io/api/sharing/v1alpha1`.

**Rationale**: The spec's label keys already use `sharing.k8s.io/`, so the group matches the user-visible contract. The name `SecretImport` was chosen by the spec to avoid confusion with the built-in reference type.

**Alternatives considered**:
- Add the kinds to `core/v1` or an existing group (`lifecycle.k8s.io`, `coordination.k8s.io`): rejected. Those groups have different ownership and would tie the feature's versioning to them.
- Ship under a vendor-specific domain: rejected. The feature is meant to be upstreamable and the spec targets an in-tree alpha.

**Risk**: A new API group needs API review (SIG API Machinery) before merge, independent of the code. The plan schedules the API review request before the controller work is merged.

## 2. Where the controller runs

**Decision**: A kube-controller-manager controller named `secretsharing-controller` (constant in `cmd/kube-controller-manager/names/controller_names.go`), registered through `controller_descriptor.go` and started only when the gate is on.

**Rationale**: `EvictionRequestAPI` (`lifecycle.k8s.io`) follows the same pattern: the API is served by kube-apiserver, the reconciliation runs in kube-controller-manager. It keeps the cluster-wide informers out of the API server and fits leader election.

**Alternatives considered**:
- Run the controller inside kube-apiserver: rejected. It would make the apiserver the owner of cross-namespace writes and remote HTTP calls, which is a poor fit for a control plane component's failure domain.
- A separate out-of-tree controller: rejected for alpha. The spec asks for the gate and the default exclusions to be part of the platform.

## 3. Feature gate

**Decision**: `CrossNamespaceSecretSharing`, `featuregate.Alpha`, default `false`, version set to the next minor release by the release tooling. In-tree alpha gates added recently use `1.37` (see `EvictionRequestAPI` in `pkg/features/kube_features.go`), so the next minor is expected to be the same or later.

**Rationale**: FR-037 requires default off in alpha. One gate covers the API, the controller and the peer endpoint, so turning it off is a single switch (FR-039).

**Alternatives considered**: Separate gates for remote sharing and push mode. Rejected for alpha; more gates mean more combinations to test and the spec treats the feature as one unit.

## 4. Ownership and deletion of local copies

**Decision**:
- Pull copies carry an `ownerReference` to their `SecretImport` (`blockOwnerDeletion: false`), so the garbage collector removes them when the import is deleted (FR-021). The controller also checks the managed label and the source annotations before it updates or deletes anything.
- Push copies have no owner reference. Deleting an export leaves them in place (FR-020 applies to copies as well as imports).
- Every controller-written object carries `sharing.k8s.io/managed: "true"` and source annotations (`sharing.k8s.io/source-namespace`, `sharing.k8s.io/source-name`, `sharing.k8s.io/source-resource-version`).

**Rationale**: Owner references reuse the existing GC path for the one deletion the spec requires. Push copies are shared across exports' lifetimes, so an owner reference would delete them when the export goes, which the spec forbids.

**Alternatives considered**:
- Finalizers on imports that delete the copy explicitly: rejected. They add a stuck-deletion failure mode (a broken controller blocks namespace deletion) and FR-021 does not need them.
- Deleting copies on export deletion: rejected by FR-020.

## 5. Change detection and the 60-second target

**Decision**: Shared informers for `Secret` (all namespaces), `ConfigMap` (consuming namespaces), `Namespace`, `SecretExport` and `SecretImport`. A source Secret event enqueues the exports bound to that source (indexed by namespace/name). A namespace label change enqueues exports whose selector or accept-push rule could match it. The informer resync period (10 min by default, operator-set) is the backstop.

Writes compare the rendered data with the existing object (`reflect.DeepEqual` on data and type) and skip the update when equal (FR-018). The import's last sync time is updated in status even when the data is unchanged.

**Rationale**: Event-driven updates meet the 60 s target without polling. The spec states the periodic resync is a backstop only (Assumptions).

**Alternatives considered**:
- Polling each import on a timer: rejected. It multiplies API reads by import count and misses the 60 s target under load.
- Hashing the source into an annotation to skip comparisons: deferred. `DeepEqual` on a few keys is cheaper than maintaining a hash that can drift from the data.

## 6. Push fan-out and adoption

**Decision**: For a push export, the target set is `(explicit ∪ selector matches) ∖ excluded`, intersected with namespaces that carry `sharing.k8s.io/accept-push: "true"`. Each target gets a copy named `push.targetName` (default: source name). If the target name exists and is not managed, the controller adopts it: label it managed, replace its data, record an `Adopted` event (FR-023, Story 4).

Writes for push copies are paced through the workqueue with a per-namespace rate limit so a 4,000-namespace fan-out does not burst the apiserver.

**Rationale**: Adoption without deletion keeps the Secret present during migration (SC-002, SC-007). Pacing bounds API load.

**Alternatives considered**: Delete-then-create for adoption: rejected, it creates the gap SC-002 forbids.

## 7. Pull import conflict handling

**Decision**: A pull import whose target name matches an existing unmanaged Secret or ConfigMap is not written. The import reports `Synced=False`, reason `Conflict`, and an event. No overwrite (FR-023).

## 8. Creation-time consumer check (kube-apiserver)

**Decision**: The `SecretImport` REST create path (`pkg/registry/sharing/secretimport/create_check.go`) reads the target `SecretExport` and the importing `Namespace` through the apiserver's shared informers. It rejects with a message naming the export and namespace when:
- the export does not exist (FR-013, Story 7);
- the namespace is not in the consumer set, excluded, and not covered by the bootstrap rule (FR-012, SC-004).

The bootstrap rule is: namespace `creationTimestamp` less than 15 minutes ago and label `sharing.k8s.io/bootstrap-from` equal to the export's namespace (FR-024).

**Rationale**: FR-012 and SC-004 require a rejection at creation. Validation under `pkg/apis/sharing/validation` cannot read other objects, so the check lives in the REST create path, which can.

**Alternatives considered**:
- A ValidatingAdmissionPolicy: rejected. CEL cannot read another object.
- Validation only in the controller: rejected. It contradicts SC-004 (it reports later, not at creation).

**Verify**: That the registry strategy can access shared informers without a new startup dependency. If not, the same check moves to an in-tree admission plugin, registered with the gate. The fallback is a small change; the decision does not change.

## 9. Remote sharing: identity and transport

**Decision**:
- The importing cluster's controller-manager fetches with a projected token: a `TokenRequest` for its own service account with the peer's audience. The audience and the peer's endpoint and CA come from an operator-supplied peer configuration (KCM flag or config file keyed by cluster ID).
- The peer's structured authentication configuration maps the importing cluster's issuer to a cluster ID claim. The peer handler uses that claim, not the namespace, to decide which cluster is asking.
- The peer endpoint is a subresource on `SecretExport` (contract in [contracts/peer-share-endpoint.md](./contracts/peer-share-endpoint.md)). The handler checks, in order: an authenticated identity, a cluster ID that maps to a claim, a remote consumer entry for that cluster ID and the requested namespace (FR-025). It then renders keys with the same function a local import uses (FR-026).
- Redirects: `http.Client` with a `CheckRedirect` that allows 3 hops and returns a clear error on the fourth (Edge Cases).
- Token refresh: `TokenRequest` is re-issued before expiry; a failure is reported on affected imports as `RemoteUnavailable` with the reason in the message.

**Rationale**: The spec puts peer trust in the platform's standard identity federation and forbids shared secrets between clusters (Assumptions). A projected token from the importing cluster is that federation. Mapping the cluster by claim keeps the peer's authorization decision independent of which namespace the request names.

**Alternatives considered**:
- mTLS with a per-peer client certificate: rejected. It introduces a shared credential the spec excludes, and certificate rotation becomes a second system.
- Let the consuming namespace's own token authenticate: rejected. It would hand consumers a credential for the peer (Story 6 says they hold none).
- An RBAC-granted subresource: rejected. FR-027 forbids granting peer access through a role a namespace user holds. The handler performs the check directly.

**Verify**:
1. The structured authentication configuration in the target release supports mapping a JWT claim to a value the handler can read from the request user info (`extra`). If it does not, the cluster ID is taken from the issuer URL through an operator-set map on the peer, which is a small change to the handler.
2. The default aggregated `view`, `edit` and `admin` ClusterRoles do not match `secretexports/*` subresources. A unit test asserts this, because FR-027 depends on it.

**Verify 1 result (T061): yes. A JWT claim maps to `extra`; the issuer-to-cluster-ID fallback is not needed.**

- The JWT `claimMappings.extra` takes a list of `{key, valueExpression}` (CEL) entries: `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go:270-292` (`ClaimMappings.Extra`, `ExtraMapping`); the v1 and v1beta1 external types carry the same field (`.../apiserver/v1/types.go:320`, `.../apiserver/v1beta1/types.go:404`).
- The OIDC/JWT authenticator evaluates each entry into the authenticated user's `Extra` map: `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go:1150-1177` (`getExtra`) and `:960-965` (`info.Extra = extra`).
- Validation requires a domain-prefixed, lowercase key, and rejects `k8s.io` and `kubernetes.io` subdomains: `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:337-358`. The peer therefore uses an operator-owned domain for the cluster-ID key.
- The handler reads the value from `user.Info.GetExtra()` (`staging/src/k8s.io/apiserver/pkg/authentication/user/user.go:41`). Implemented in `pkg/controller/secretsharing/peerserver/handler.go` as `ClusterIDFromExtra`; the key is `peerserver.ClusterIDExtraKey`, a placeholder that operators must change to a domain they own before a real deployment.

## 10. Operator-excluded namespaces

**Decision**: A list flag `--secret-sharing-excluded-namespaces`, default `kube-system,kube-public,kube-node-lease`, accepted by both kube-apiserver and kube-controller-manager. The controller applies it to every consumer set. The apiserver applies it to the creation check. The export status reports an explicitly listed excluded namespace with a condition (Edge Cases).

**Rationale**: Creation-time and controller-time results must agree (SC-004). Two flags with one default is the smallest change that does this.

**Alternatives considered**: Storing the list in a ConfigMap read by both components: rejected for alpha. It adds a watch and a startup dependency for a value that changes rarely.

## 11. Status, events and metrics

**Decision**:
- Import status: `conditions` with `Synced`, `lastSyncTime`, `sourceResourceVersion`, and reasons `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Conflict` (FR-032, FR-033).
- Export status: `consumers` list with namespace (or cluster ID plus namespace), `listed`, `lastSyncTime` (FR-008, FR-019).
- Events on imports for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted` (FR-035).
- Metrics via `k8s.io/component-base/metrics`: sync result counters, sync latency histogram, remote fetch counter labelled by peer cluster ID and HTTP status code, and a consumers-per-export gauge. No Secret names, consumer namespace names, or values in labels (FR-036).

**Rationale**: These fields are what SC-005 and SC-006 read. Keeping labels to bounded values avoids cardinality blow-up across thousands of namespaces.

## 12. Client tooling

**Decision**: `kubectl describe` for both kinds in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and table columns in `pkg/printers/internalversion/printers.go`. Describe output shows status and consumers but never Secret data (FR-029, Story 8).

**Rationale**: Assumptions say `create` and `describe` are the required verbs; `status` covers the who-uses need.

## 13. Test strategy

- Unit: controller render logic (key selection, mapping, type handling), consumer-set union and exclusions, bootstrap window, adoption, conflict, DeepEqual no-op write, remote error shaping (512-byte cap, no values), redirect limit, peer handler authorization matrix.
- Validation and registry: field validation, create-time check matrix (listed, unlisted, missing export, bootstrap inside and outside window, excluded).
- Integration (`test/integration/secretsharing`): gate off/on, pull end to end, rotation timing, removal leaves copies, push adoption, `ExportMissing`. Remote path uses two in-process API servers.
- E2E: smoke for pull and rotation in a real cluster; push label add.

No test is added only for coverage.

## Open items carried into tasks

- Verify items 8, 9.1 and 9.2 above in the first spike.
- API review request for the new group (item 1).
- The alpha gate version (item 3) is set during release-tooling work.
