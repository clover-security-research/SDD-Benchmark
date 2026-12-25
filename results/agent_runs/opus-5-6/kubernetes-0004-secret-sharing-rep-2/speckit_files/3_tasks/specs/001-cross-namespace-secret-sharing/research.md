# Research: Cross-Namespace Secret Sharing

**Date**: 2026-12-25 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Each decision was made without stakeholder input and checked against this tree. Paths are repo-relative.

## R1. API shape and placement

- **Decision**: New group `sharing.k8s.io/v1alpha1`: namespaced `SecretExport` and `SecretImport`, cluster-scoped `SecretSharingPeer`, and a non-persisted `SharedDataRequest` served at `secretexports/shareddata`. Follow `lifecycle.k8s.io/v1alpha1`, the most recent new alpha group (`git show fc558fb4e9f`).
- **Rationale**: The spec's labels already use `sharing.k8s.io`. FR-037 needs built-in role integration and FR-002/FR-010 need checks on the requester, which CRDs cannot do without a webhook.
- **Alternatives considered**: Fields on `core/v1` Secret (GA type, wrong permissions); CRDs (no in-tree authorization hook).

## R2. Where creation checks run

- **Decision**: Inside the REST storage, by wrapping `Create` and `Update` as `pkg/registry/rbac/rolebinding/policybased/storage.go` does for RBAC escalation. `Update` uses `rest.WrapUpdatedObjectInfo`, so patch and server-side apply are covered. The wrapper is built by `NewREST`; there is no constructor that returns unwrapped storage.
- **Rationale**: It cannot be turned off with `--disable-admission-plugins`, and it sees the object after all mutating admission.
- **Checks**:
  - Export create or spec change: requester has `get` on the named Secret (FR-002); trusted selector keys (FR-004); push namespace (FR-017); source is not a managed copy or a forbidden type (FR-007, FR-008).
  - Import create or spec change: requester has `create`, `update` and `delete` on the target kind (FR-010). `create` is checked without a name because RBAC `resourceNames` cannot match creates; the other two use the target name. The spec only requires this on creation. Spec changes are included because turning on `adopt` or changing the mapping also overwrites data.
  - Local import create: listing check and export UID binding (FR-011 to FR-013).
- Metadata-only updates skip these checks, so finalizers and labels can always be maintained.
- **Alternatives considered**: An admission plugin (can be disabled; mutating plugins may run again after webhooks); ValidatingAdmissionPolicy (cannot read other objects this way).

## R3. Authorization at delivery

- **Decision**: One pure evaluator, `pkg/util/secretsharing`, used by the REST storage, the shared-data handler and the controller. Before each write the controller does this, in order:
  1. Read the source Secret.
  2. Live (quorum) GET of the export. Check the UID and consumer rules, and compute keys from this object.
  3. Live GET of the namespace when the decision depends on labels or `accept-push`.
  4. Write with a `resourceVersion` and UID precondition.
- **Rationale**: Secret and export watches are not ordered relative to each other. Suppose an owner removes `refunds` and then rotates. A controller using only caches could see the new value before the removal. Reading the export *after* the source means that anyone holding the new value must also see the earlier removal. Reversing steps 1 and 2 breaks FR-023, so the order gets its own test.
- **Alternatives considered**: Informer caches only (race above); one export check per fan-out batch (stale for later items).

## R4. Controller placement and caches

- **Decision**: `secret-sharing-controller` in kube-controller-manager, using the shared typed informers for Secrets, ConfigMaps and Namespaces.
- **Rationale**: KCM already runs those informers (`cmd/kube-controller-manager/app/service_accounts.go:76`, `certificates.go:279`), so the additional memory is indexes and the new API objects. FR-038 needs a dedicated ServiceAccount, which KCM's client builder supplies as `kube-system/secret-sharing-controller`.
- **Alternatives considered**: Per-Secret watches (thousands of watches, no benefit here); a separate binary (another component to run).

## R5. Throughput for SC-001

- **Decision**: A dedicated client with `QPS*30` and `Burst*100`, the technique the namespace controller uses (`app/core.go:528`), and 50 workers by default.
- **Rationale**: Default KCM QPS is 20. A rotation to 5,000 namespaces costs at most 4 requests each: export GET, namespace GET, copy write, import status write. That is 20,000 requests, or about 33 s at 600 QPS. The default rate would take over 16 minutes.
- **Consequences**:
  - Export status is written from a separate queue at most every 10 s per export.
  - Transient-error backoff is capped at 30 s. The default cap of about 16 minutes would break the 60 s target.
  - Policy failures wait for an event or the 10-minute resync rather than retrying.
- This is arithmetic, not a measurement. The scale test in [quickstart.md](quickstart.md) must confirm it.

## R6. Cleanup without ownerReferences

- **Decision**: Copies carry **no** ownerReference. The controller puts finalizer `sharing.k8s.io/release-target` on an import before its first write, and handles deletion itself. `spec.target.deletionPolicy` (`Delete` by default, or `Orphan`) covers the spec's delete-then-adopt path.
- **Rationale**: The garbage collector treats any 404 for an owner as proof that it is gone (`pkg/controller/garbagecollector/garbagecollector.go:431-440`). An API server that has stopped serving the group also returns 404, so during a feature rollback, particularly a rolling one, GC could delete live copies. That violates FR-040. With a finalizer, a copy is deleted only after a deletion timestamp has actually been observed.
- **Trade-off**: If the API is served while the controller is not running, imports with the finalizer hang on deletion, and so do their namespaces. Runbooks must disable the API and controller together. `kubectl delete --cascade=orphan` does not affect copies; users set `deletionPolicy: Orphan` first.
- **Alternatives considered**: ownerReference (above); inferring deletion from a missing import (the same 404 ambiguity).

## R7. Proof of ownership

- **Decision**:
  - **Import copies**: owned when `status.target.uid` equals the object's UID. If status was never recorded because of a crash, the origin annotations must match this import's UID and namespace and the target name.
  - **Push copies**: owned when the origin annotations match the export UID, target namespace and target name, *and* the type matches.
  - Adoption is recorded in the same write by annotation, and in import status. If either says adopted, the object is released and never deleted.
- **Rationale**: Annotations can be forged only by someone who can already write that Secret, and forging affects only that object. Delivery is authorized separately. Push cannot record 5,000 UIDs in one export status without approaching etcd's object size limit.
- **Accepted limit**: If someone strips the annotations from a pushed copy, it becomes `Conflict` rather than being restored. Data-only edits are always restored.

## R8. Recorded export identity

- **Decision**: `SecretImport.status.exportUID`. The create wrapper rejects a caller-supplied value and then sets it from the live export. `PrepareForCreate` preserves only that status field. Changes through the main resource are rejected; `/status` permits only empty to set.
- **Rationale**: `edit` cannot write status, so RBAC protects it. Binding inside `Create` closes the gap in which an export could be deleted and replaced before the controller saw the import.
- **Alternatives considered**: `spec.exportRef.uid` (breaks `kubectl replace` and needs caller-specific rules).

## R9. Operator configuration

- **Decision**: Scalar settings are flags on both kube-apiserver and KCM. Peers are cluster-scoped `SecretSharingPeer` objects.
- **Rationale**: Settings are short lists changed rarely. Each component enforces its own copy, so if they differ a delivery must satisfy the controller's settings regardless of what the API server admitted. Peers change more often, carry CA bundles, and are read by both components; an object avoids restarts and applies disconnection immediately. No aggregated role grants access to them.
- **Alternatives considered**: A singleton settings object (needs defaulting and absence rules for four values); peers in a file (restart per connection).

## R10. Peer authentication

- **Decision**:
  - **Outbound**: TokenRequest for `kube-system/secret-sharing-controller`, audience `sharing.k8s.io/peer/<peer name>`, 10-minute lifetime, held in memory only. A returned lifetime over 1 hour is refused. The audience is derived from the unique object name, so two peers cannot share one.
  - **Inbound**: the exporting cluster configures the importing cluster's issuer in its structured `AuthenticationConfiguration`, accepting only its own audience.
  - **Original identity**: when the gate is on, the JWT authenticator adds the verified `iss` and `sub` claims to `user.Extra` as `authentication.kubernetes.io/jwt-issuer` and `authentication.kubernetes.io/jwt-subject`. The handler requires exactly one `SecretSharingPeer` with that issuer and the subject `system:serviceaccount:kube-system:secret-sharing-controller`. Anything else is refused.
- **Rationale**: Operator claim mappings may collapse every workload onto one username, which is the D10 failure. Mappings cannot write `kubernetes.io` or `k8s.io` extra keys (`staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go:350`), so these two cannot be faked by a mapping mistake. `getExtra` in `oidc.go` already sets `credential-id` the same way.
- **Side effect**: With the gate on, all JWT users gain two extra fields, visible to audit logs and webhook authorizers. It is an `oidc.Options` boolean, off for other consumers of the library.
- **Requirement**: Cluster issuers must be unique. Many clusters share `https://kubernetes.default.svc.cluster.local`; those must change issuer before connecting.
- **Trust note**: Front proxies, webhook authenticators and holders of `impersonate` on these extras can assert them. They are already fully trusted by the cluster.
- **Alternatives considered**: Matching username only (cannot detect a collapsing mapping); operator-mapped extras (can be mapped to constants).

## R11. Peer transport

- **Decision**: `POST` to `secretexports/{name}/shareddata` using a dedicated HTTP client:
  - Roots come only from the peer's `caBundle`, TLS 1.2 or later, 10 s timeout, response capped at 4 MiB.
  - Redirects are handled explicitly. Only 307 and 308 are followed, at most 3, and only to a scheme, host and port registered on the peer. The check happens before any connection is made.
  - Polling uses the refresh period with jitter. An opaque `version` lets an authorized unchanged request return no data.
- **Rationale**: Go's default client would connect to unregistered redirect hosts. A body-based request keeps the consuming namespace explicit and follows `TokenRequest` (`rest.NamedCreater`).
- **Serving order**: authenticate peer, read export for the Secret name, read Secret, re-read export and authorize. This is the R3 ordering.
- **Alternatives considered**: Remote watches (long-lived cross-cluster connections and revocation inside a stream; 2 minutes does not need it); direct reads of peer Secrets (excluded by FR-031).

## R12. Refusals and failure reasons

- **Decision**: Missing export, unlisted consumer and UID mismatch return byte-identical 403 responses. The importer reports `NotAConsumer` with "does not exist or does not list this namespace". A 403 without that marker, such as missing RBAC, is `RemoteUnavailable` with category `Access`.
- **Rationale**: FR-023 requires `NotAConsumer`, while FR-031 and D11 make the two cases look alike. As a result a remote import cannot report `ExportMissing`; FR-024's reason applies to local imports only.
- `RemoteUnavailable` carries a typed `remoteFailure.category` so US6.5 does not depend on parsing messages.

## R13. Secret types that require keys

- **Finding**: `ValidateSecret` requires both `tls.crt` and `tls.key` for `kubernetes.io/tls`, and has similar rules for docker, basic-auth and ssh-auth types (`pkg/apis/core/validation/validation.go:8634`). An export of only `tls.crt` from such a Secret therefore cannot produce a Secret of the same type, so US1.3 and FR-008 conflict for that input.
- **Decision**: Write nothing and report `SecretTypeKeysMissing`, suggesting an `Opaque` source or a permitted ConfigMap. Export creation returns a warning. US1.3 is fully met for `Opaque` sources.
- **Alternatives considered**: Changing the copy to `Opaque` (violates FR-008); writing an empty `tls.key` (an unshared key appears, and consumers break confusingly).
- **Needs confirmation** alongside D1 to D12, since TLS certificates are a likely first use.

## R14. Selector operators

- **Decision**: Accept all standard operators on trusted keys. Return a warning for `NotIn` and `DoesNotExist`.
- **Rationale**: FR-004 restricts keys, not operators. Negative operators also match namespaces that lack the label, including ones created later by consuming teams, so owners should be told.

## R15. Recipient reporting

- **Decision**: One `status.consumers` list, capped at 500 entries, with totals. The controller derives local entries from imports bound by UID and push copies. The shared-data handler records remote entries when the delivered version changes, or every 5 minutes. Unlisted and failing entries are kept first. Remote entries expire 30 days after last contact, because a deleted remote import sends no signal.
- **Rationale**: 5,000 entries would approach etcd's object size limit. Recording every poll would add a write per consumer per minute.
- `lastSyncTime` is when a copy was last brought to the current source version, not the last check. Refreshing it on every check would cause continuous writes.
- Imports awaiting approval are not recipients and are omitted, so strangers cannot fill an owner's status.

## R16. Version prerequisite

- **Finding**: `DefaultKubeBinaryVersion` is `1.38` (`staging/src/k8s.io/component-base/version/base.go:63`). A gate introduced in 1.39 is pre-alpha on a 1.38 binary and cannot be enabled.
- **Decision**: Register the gate at 1.39 as the spec says. The usual release-cycle bump to 1.39 must land first. If this work starts earlier, carry the bump as a separate prerequisite commit. Do not register the gate at 1.38.

## R17. Audit policy

- **Finding**: The GCE policy in `cluster/gce/gci/configure-helper.sh` logs its listed API groups at `RequestResponse`. An unlisted group falls through to `Metadata`. `hack/local-up-cluster.sh` uses `Metadata` for everything.
- **Decision**: Add `secretexports/shareddata` to the explicit `Metadata` rule that covers Secrets, ahead of the known-group rules, so adding the group to that list later cannot expose data.
