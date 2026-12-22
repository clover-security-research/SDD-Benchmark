# Feature Specification: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`)': publish a Secret once from the namespace that owns it and let the namespaces (and peer clusters) that need it consume an always-current copy, replacing hand-copied credentials and replicator controllers with cluster-wide Secret write. Alpha in v1.39 behind the `CrossNamespaceSecretSharing` feature gate (off by default)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner shares a Secret with named namespaces; consumers pull it (Priority: P1)

The payments team owns `payments-signing-key` in namespace `payments`. They publish it to `checkout` and `refunds` by creating a share declaration (an *export*) in their own namespace. The checkout team adds a matching *import* to their GitOps repository; a Secret named `payments-signing-key` appears in `checkout`, and their Pods mount it from their own namespace exactly as today.

**Why this priority**: This is the core value — owner-controlled sharing without copying — and every other story builds on it. On its own it removes hand-copied service-to-service credentials (Hollin).

**Independent Test**: In a single cluster with the feature enabled, create a Secret and an export listing namespace B; create an import in B; verify the local Secret appears with the shared keys, and that an import from an unlisted namespace C receives nothing.

**Acceptance Scenarios**:

1. **Given** an export in `payments` naming Secret `payments-signing-key` and listing consumers `checkout` and `refunds`, **When** a user with ordinary edit rights in `checkout` creates an import referencing that export with target name `payments-signing-key`, **Then** within 60 seconds a Secret `payments-signing-key` exists in `checkout` containing the shared keys, and the import reports `Synced=True`.
2. **Given** the same export, **When** a user in namespace `marketing` (not a consumer) creates an import referencing it, **Then** the request returns a clear, actionable warning naming the export and stating that `marketing` is not a listed consumer, the import reports `Synced=False` with reason `NotAConsumer`, and no data is written into `marketing`.
3. **Given** an export that limits shared keys to `tls.crt` and `tls.key`, **When** the source Secret also contains `ca.key`, **Then** the consumer's local copy contains only `tls.crt` and `tls.key`.
4. **Given** an import with a key mapping `tls.key → signing.key`, **When** it syncs, **Then** the local copy contains `signing.key` with the value of the source `tls.key`.
5. **Given** a user who can create exports in `payments` but is not permitted to read Secret `payments-signing-key`, **When** they create an export for it, **Then** the request is rejected with a message stating they lack read access to the source Secret.

---

### User Story 2 - Rotate once, every consumer updates (Priority: P1)

The payments owner rotates the key by updating the source Secret once. Every import and pushed copy bound to the export reflects the new value within a minute, with no PRs to consuming teams.

**Why this priority**: Rotation lag is the top complaint about replicators (Corvel: 3h40m, 212 pages; Hollin: seven PRs). Sharing without timely rotation does not solve the problem.

**Independent Test**: With an export and several imports in place, update the source Secret and measure time until every local copy matches.

**Acceptance Scenarios**:

1. **Given** an export with 50 bound imports in one cluster, **When** the source Secret's data changes, **Then** every local copy contains the new data within 60 seconds (p99), and each import's `lastSyncTime` and `sourceResourceVersion` are updated.
2. **Given** a source Secret whose change touches only a key not included in the export's key list, **When** the change occurs, **Then** local copies are left unchanged (no spurious writes).

---

### User Story 3 - On-call engineer diagnoses an import without reading values (Priority: P1)

An on-call engineer with only `view` rights runs `kubectl describe secretimport` during an incident and sees whether the import is synced, when it last synced, which source version it holds, and — on failure — a specific reason and message. They never see Secret values.

**Why this priority**: Observability without Secret read (G6) is required for operating the feature safely and is cheap to deliver with Story 1.

**Independent Test**: As a `view`-only user, describe a healthy import and a failing import; confirm status details are visible and that no Secret value is visible anywhere in the output, including events and conditions.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view`-only user describes it, **Then** they see `Synced=True`, `lastSyncTime`, and `sourceResourceVersion`.
2. **Given** an import whose export was deleted, **When** described, **Then** it shows `Synced=False`, reason `ExportMissing`, and a message naming the missing export.
3. **Given** any import or export, **When** a `view`-only user reads it, events about it, or its status, **Then** no Secret data value appears.
4. **Given** an export with consumers, **When** the owner describes it, **Then** its status lists each consuming namespace with `lastSyncTime` and `listed: true|false`.

---

### User Story 4 - Platform team pushes registry and CA material to every opted-in namespace (Priority: P2)

The platform team (cluster-admin) publishes the registry pull secret and internal CA bundle to every namespace that has opted into receiving pushed Secrets, under the name the old replicator used, so no Pod specs change and new namespaces receive it on day one.

**Why this priority**: Largest operational win for Corvel-scale fleets, but it requires a privileged distribution mode and additional safeguards, so it follows the pull model.

**Independent Test**: As a cluster-admin, create a push export with a namespace selector; create a new namespace carrying the accept-push label; verify the Secret appears there and does not appear in namespaces without the label or in excluded namespaces.

**Acceptance Scenarios**:

1. **Given** a push export authorized for push distribution with selector `{}` and target name `regcred`, **When** a new namespace is created with label `sharing.k8s.io/accept-push: "true"`, **Then** Secret `regcred` appears in it within one resync period (at most 10 minutes; typically seconds on namespace events).
2. **Given** the same push export, **When** a namespace lacks the accept-push label or is in the operator-excluded set, **Then** nothing is written into it.
3. **Given** a user with only ordinary namespace edit rights, **When** they create or change an export to use push distribution, **Then** the request is rejected with a message naming the permission required for push distribution.
4. **Given** a target namespace that already contains an unrelated Secret named `regcred` not marked for adoption, **When** the push export reconciles, **Then** the existing Secret is left untouched and the export status reports a `TargetConflict` for that namespace.

---

### User Story 5 - Migrate from a replicator without downtime (Priority: P2)

Corvel switches 4,100 namespaces from their replicator to push exports (and some teams to imports) in one change, with no Pod restarts and no window in which the Secret is missing.

**Why this priority**: Drop-in migration (G4) is what makes adoption feasible for the design partners that already run replicators.

**Independent Test**: Pre-create replicator-managed Secrets, mark them for adoption, create the export/imports, and verify the Secrets are taken over in place (same name, never deleted) and kept in sync afterwards.

**Acceptance Scenarios**:

1. **Given** an existing Secret `regcred` in namespace `team-a` carrying the adoption marker naming export `platform/regcred`, **When** that push export reconciles, **Then** the Secret is updated in place with the shared data, labelled as managed, an `Adopted` event is recorded, and the Secret object is never deleted or recreated.
2. **Given** a consumer creating an import whose target name matches an existing Secret in its own namespace, **When** the import declares adoption of the existing object, **Then** the existing object is taken over in place; **When** it does not, **Then** the import reports `TargetConflict` and the existing object is untouched.

---

### User Story 6 - Import a credential as a ConfigMap (Priority: P3)

The observability team imports a team-owned CA bundle as a ConfigMap so the OTel collector, Envoy bootstrap, or a Java truststore init container can read it.

**Why this priority**: Real but narrower need (Tessaract); it lowers the protection level of the data (ConfigMaps are readable by `view`), so it is gated on owner consent.

**Independent Test**: Create an export that permits ConfigMap representation; create an import with representation `ConfigMap`; verify a ConfigMap with the shared keys as data entries appears. Repeat with an export that does not permit it and verify rejection.

**Acceptance Scenarios**:

1. **Given** an export that explicitly permits ConfigMap representation, **When** a consumer imports it as a ConfigMap, **Then** a ConfigMap with the shared keys as `data` entries is created and kept in sync.
2. **Given** an export that does not permit ConfigMap representation (the default), **When** a consumer requests ConfigMap representation, **Then** the import reports `Synced=False` with reason `RepresentationNotAllowed` and nothing is written.
3. **Given** a shared value that is not valid UTF-8, **When** it is rendered as a ConfigMap, **Then** it is written as a `binaryData` entry rather than corrupted.

---

### User Story 7 - Import a credential from a peer cluster (Priority: P3)

A Brightwave regional team imports the CDN credential exported from the `edge` namespace of the `eu-central` cluster, which the fleet operator connected once.

**Why this priority**: Important for fleets (G5) but depends on operator setup and cross-cluster trust, and carries the highest security risk; it ships after single-cluster sharing is solid.

**Independent Test**: With two clusters connected by the operator, create an export in cluster A listing cluster B / namespace `edge-consumer` as a remote consumer; create a remote import in B referencing cluster A by its registered cluster ID; verify data arrives and refreshes; verify an unlisted namespace in B is refused.

**Acceptance Scenarios**:

1. **Given** cluster `eu-central` registered by the operator of the consuming cluster as a peer, and an export in `eu-central/edge` listing the consuming cluster and namespace, **When** the consuming team creates a remote import referencing peer `eu-central`, **Then** the local copy appears and later rotations arrive within 2 minutes.
2. **Given** a remote import referencing a cluster ID the operator has not registered, **When** it is created, **Then** it is rejected with a message stating the peer is not registered and naming who can register it.
3. **Given** a peer that returns an error (export missing, consumer not listed, authentication failed, unreachable), **When** the fetch fails, **Then** the import shows `Synced=False`, reason `RemoteUnavailable` (or a more specific reason), and a message containing the HTTP status and a peer-provided error reason sufficient to distinguish wrong peer configuration, missing export, unlisted consumer and expired peer trust, keeps its last synced data, and retries on the next remote sync period.

---

### Edge Cases

- **Consumer removed from the export.** The local copy is not deleted (never pull a Secret out from under running Pods), but it stops receiving updates; the import reports `Synced=False`/`NotAConsumer`, and the export status shows the namespace with `listed: false`. Rotating the source is therefore an effective revocation.
- **Export deleted.** Imports report `ExportMissing` and keep the last synced data.
- **Export deleted and recreated with the same name.** Imports stay bound to the original export's identity and report `ExportMissing`; they re-bind only after the import is recreated (or the binding is explicitly reset by the consumer), so a different object cannot silently take over an existing binding.
- **Source Secret deleted while the export remains.** Imports report `SourceMissing` and keep the last synced data.
- **Import deleted.** The local object created or adopted for that import is deleted only if it is still owned by that import; objects owned by something else are untouched.
- **Two imports or two push exports targeting the same name in one namespace.** The first owner keeps it; the other reports `TargetConflict`. No flapping.
- **Consumer deletes or edits the managed local copy.** The controller restores it on the next sync; edits are not preserved.
- **Excluded namespaces** (default `kube-system`, `kube-public`, `kube-node-lease`) never match a selector and never receive pushed Secrets; they can still be listed explicitly as pull consumers by name.
- **Import created before the export exists or before the namespace is listed** (GitOps ordering). The import is admitted with a warning, reports `ExportMissing` or `NotAConsumer`, and syncs automatically once the owner lists the namespace.
- **Selected keys missing from the source.** The import syncs the keys that exist and reports the missing keys by name in the condition message (names only, never values).
- **Key mapping produces duplicate or invalid key names.** Rejected at creation with a message naming the conflicting keys.
- **Source Secret of type `kubernetes.io/service-account-token`.** Not shareable; the export is rejected at creation.
- **Very large Secrets.** Rendering never produces an object exceeding the normal object size limit; if it would, the import reports a specific error.
- **Feature gate disabled.** The controller stops; materialized Secrets and ConfigMaps remain as ordinary objects.
- **Peer redirects.** The controller does not follow redirects to hosts other than the registered peer endpoint; a redirect is reported as a failure naming the redirect target host so the operator can register the correct endpoint.

## Requirements *(mandatory)*

### Functional Requirements

**Exports**

- **FR-001**: The system MUST provide a namespaced `SecretExport` resource that lives in the same namespace as its source Secret and names it; it MAY restrict the shared keys to a listed subset (default: all keys).
- **FR-002**: An export MUST declare its consumers as an explicit list of namespace names and/or a namespace label selector. An empty selector matches all namespaces except the operator-excluded set. Only the export (owned by the source namespace) can grant access; nothing set by or in a consuming namespace can widen the consumer list.
- **FR-003**: Creating or updating an export MUST be rejected unless the requesting user is authorized to read the referenced source Secret.
- **FR-004**: An export MUST support distribution `Pull` (default) and `Push`. Setting or keeping `Push` MUST require a dedicated authorization (a distinct permission not included in the built-in `edit`/`admin` aggregation) because it writes into other namespaces.
- **FR-005**: For `Push` exports, the system MUST write the shared data into every namespace that matches the consumers, carries label `sharing.k8s.io/accept-push: "true"`, and is not operator-excluded, under the configured target name (default: the source Secret's name) and representation (default: Secret). Namespaces that newly qualify MUST be served within one resync period.
- **FR-006**: An export MUST be able to list remote consumers as peer cluster IDs, each with the namespaces in that cluster allowed to import.
- **FR-007**: An export MUST state whether ConfigMap representation is permitted (default: not permitted). Push exports may use ConfigMap representation only when this is set.
- **FR-008**: An export's status MUST list every namespace currently importing or receiving it, with `lastSyncTime` and `listed: true|false`, plus per-namespace conflicts (`TargetConflict`).
- **FR-009**: Source Secrets of type `kubernetes.io/service-account-token` MUST NOT be exportable.

**Imports**

- **FR-010**: The system MUST provide a namespaced `SecretImport` resource that references an export (namespace and name), names the local target object, and optionally maps key names.
- **FR-011**: An import MUST support local representation `Secret` (default) or `ConfigMap`; with `ConfigMap`, shared keys become `data` entries (or `binaryData` for non-UTF-8 values). ConfigMap representation MUST only be rendered when the export permits it.
- **FR-012**: On creation of a local import, the system MUST resolve the export and, if the importing namespace is a current consumer, bind the import to the export's unique identity, which is immutable thereafter. If the export is missing or the namespace is not a consumer, the import MUST be admitted with an actionable warning naming the export and the reason, and remain unbound until it becomes a consumer.
- **FR-013**: Consumer membership MUST be re-evaluated on every sync, not only at creation. Data MUST only be written to an import while its namespace is a current consumer of the bound export.
- **FR-014**: Import status MUST expose a `Synced` condition, `lastSyncTime`, `sourceResourceVersion`, and on failure a specific `reason` and human-readable `message`. Reasons MUST include at least `Synced`, `ExportMissing`, `SourceMissing`, `NotAConsumer`, `RepresentationNotAllowed`, `TargetConflict`, and `RemoteUnavailable`.
- **FR-015**: Status, conditions, events, metrics and logs MUST never contain Secret values. Key names are allowed.

**Lifecycle**

- **FR-016**: When the source Secret changes, every bound import and pushed copy in the same cluster MUST reflect the change within 60 seconds (p99).
- **FR-017**: Adding a namespace to an export's consumers MUST allow it to sync without further action by the export owner (existing pending imports sync automatically).
- **FR-018**: Removing a namespace from the consumers MUST NOT delete its existing local copy, MUST stop further updates to it, MUST set its import to `NotAConsumer`, and MUST show the namespace in export status with `listed: false`. The same applies to pushed copies in namespaces that stop qualifying.
- **FR-019**: When an export is deleted, imports MUST report `ExportMissing` and keep their last synced data.
- **FR-020**: When an import is deleted, the system MUST delete the local object it created or adopted for that import, and only if that object is still owned by that import.
- **FR-021**: The system MUST only modify or delete Secrets and ConfigMaps that it owns, identified by an ownership record tied to the specific import or export identity — not by a generic label alone. Pre-existing objects MUST NOT be overwritten unless adopted per FR-022.

**Migration**

- **FR-022**: The system MUST support in-place adoption of an existing same-named object, without deletion or recreation, only when the adoption is explicitly authorized from within the target namespace: for imports, by the import declaring adoption (created by a user with rights in that namespace); for push, by the existing object carrying an adoption marker naming the specific export. Adoption MUST record an `Adopted` event.
- **FR-023**: Without authorized adoption, a name collision MUST result in `TargetConflict` and leave the existing object untouched.

**Fleet sharing**

- **FR-024**: Peer clusters MUST be registered by the cluster operator in a cluster-scoped configuration (cluster ID, server endpoint, CA bundle). Remote imports MUST reference a registered peer by cluster ID only and MUST NOT specify their own server URL or CA bundle. Remote imports referencing an unregistered peer MUST be rejected at creation.
- **FR-025**: Credentials presented to a peer MUST be short-lived, MUST be scoped (by audience) to that specific peer so they cannot be replayed against another peer, and MUST only be sent to the registered endpoint over verified TLS.
- **FR-026**: The serving cluster MUST accept peer credentials only for the exact identity of the peer cluster's sharing controller (not any workload identity from that cluster's issuer), derive the calling cluster ID from that authenticated identity, and return the rendered shared keys only when the export lists that cluster and the asserted consuming namespace as a remote consumer. The data endpoint MUST NOT be granted to any built-in user-facing role.
- **FR-027**: The fetching side MUST NOT follow redirects to any host other than the registered endpoint.
- **FR-028**: Remote failure messages MUST contain the HTTP status (or dial/TLS error) and the peer's structured error reason/message, truncated to 512 bytes; raw unstructured response bodies MUST NOT be copied into status.
- **FR-029**: Remote imports MUST refresh at the operator-configured remote sync period (default 60 seconds) and keep their last synced data on failure.

**Permissions & operations**

- **FR-030**: The built-in `edit` role MUST gain create/update/patch/delete on exports and imports (Pull distribution only, per FR-004); the built-in `view` role MUST gain get/list/watch on exports and imports including status.
- **FR-031**: The feature MUST be off by default behind feature gate `CrossNamespaceSecretSharing` on the API server and controller manager, and the controller MUST be individually disableable.
- **FR-032**: Operators MUST be able to configure the excluded-namespace set (default `kube-system,kube-public,kube-node-lease`) consistently for the API server and controller manager, and the remote sync period (default 60s).
- **FR-033**: The system MUST emit metrics for sync outcomes, sync latency, remote fetch outcomes per peer cluster and status code, and consumer counts per exporting namespace; and events on imports for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `TargetConflict`, and `Adopted`.
- **FR-034**: `kubectl` MUST support creating exports and imports and MUST print status (synced state, last sync, reason, consumers with `listed`) in `describe` output.
- **FR-035**: Disabling the feature MUST leave materialized Secrets and ConfigMaps in place as ordinary objects; no storage migration is required.

### Key Entities

- **SecretExport**: The owner's share declaration, in the source Secret's namespace. Attributes: source Secret name, optional key subset, consumers (namespace list and/or selector), distribution mode (Pull/Push) with push target name and representation, whether ConfigMap representation is permitted, remote consumers (cluster ID → namespaces). Status: consumers with `listed`, `lastSyncTime`, conflicts.
- **SecretImport**: A consumer's request, in the consuming namespace. Attributes: export reference, bound export identity (immutable once set), target name, representation, key mapping, adoption flag, optional remote peer cluster ID. Status: `Synced` condition with reason/message, `lastSyncTime`, `sourceResourceVersion`.
- **Materialized copy**: A Secret or ConfigMap in a consuming namespace owned by exactly one import or push export, carrying an ownership record. An ordinary object of that namespace for RBAC purposes.
- **Peer cluster registration**: Operator-managed, cluster-scoped record of a connected cluster: cluster ID, server endpoint, CA bundle.
- **Namespace opt-ins**: Namespace label `sharing.k8s.io/accept-push: "true"` (receive pushes); per-object adoption marker naming an export (allow push takeover).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A source Secret change reaches 99% of in-cluster consumers within 60 seconds and 99% of peer-cluster consumers within 2 minutes, measured in a cluster with at least 4,000 consuming namespaces.
- **SC-002**: Corvel's registry/CA rotation reaches all namespaces in under 2 minutes (from 3h40m) during the pilot.
- **SC-003**: Hollin rotates the payments signing key with zero changes required from consuming teams.
- **SC-004**: Migration from an existing replicator completes with zero Pod restarts and zero moments in which the consumed Secret is absent, verified across the pilot namespaces.
- **SC-005**: Fewer than 1% of imports remain in a non-`Synced` state for more than 10 minutes across pilot fleets, excluding imports whose namespace was intentionally de-listed.
- **SC-006**: An on-call engineer with `view` access can determine an import's health, last sync time and failure reason in a single command, without access to any Secret value, in 100% of tested failure modes.
- **SC-007**: In security testing, no actor without read access to a source Secret, and no actor in a non-consumer namespace, can obtain its value through any part of this feature; no actor with only ordinary namespace rights can cause the feature to write into a namespace where they lack write access, or to send credentials to an endpoint of their choosing.
- **SC-008**: At least 3 replicator projects document a migration path by beta.

## Assumptions

- **Scope.** Sources are Kubernetes Secrets only; no external secret managers, no new encryption, no UI, no ServiceAccount-granularity consumers (namespace is the unit). `kubectl sharing migrate` and `kubectl sharing who-uses` are out of scope for alpha; export status is the consumer inventory. Key mapping is rename-only (no templating). Per-namespace push target-name overrides are out of scope for alpha.
- **Naming.** `SecretImport` is used (not `SecretReference`) to avoid confusion with `core/v1.SecretReference`. API group `sharing.k8s.io/v1alpha1`.
- **Decision — GitOps bootstrap label dropped.** The PRD's `sharing.k8s.io/bootstrap-from` rule would let anyone able to create or label a namespace (self-service in most partner clusters) import any namespace's exports for 15 minutes, which violates G1. Instead, imports for which the namespace is not (yet) a consumer are admitted with a warning and stay pending until listed (FR-012, FR-013). GitOps flows converge without failures; the owner still decides.
- **Decision — admission warns rather than rejects for non-consumers.** This trades the PRD's "fail fast" for GitOps tolerance while keeping the clear message (a warning on create plus a `NotAConsumer` condition), which addresses the "annotations that silently do nothing" complaint.
- **Decision — de-listing stops updates.** The PRD had de-listed consumers keep following the export, which makes access unrevocable. The copy is kept (no outage), but updates stop, so rotation revokes access.
- **Decision — push requires dedicated permission.** Push writes into other namespaces; granting it via namespace `edit` would let any namespace editor write Secrets into every opted-in namespace. The platform team (the push persona) already has cluster-admin, so G3 is unaffected for the pull model.
- **Decision — adoption requires explicit opt-in from the target side.** Unconditional adoption combined with push would let an exporter overwrite arbitrary existing Secrets (e.g. TLS or credentials) in other namespaces. Corvel, as cluster-admin, can bulk-apply adoption markers in the same change as the export, preserving the zero-downtime migration.
- **Decision — ConfigMap representation requires owner consent.** ConfigMaps are readable by `view`; letting the consumer choose would let them lower the protection the owner relied on.
- **Decision — peers are operator-registered.** User-supplied server URLs and CA bundles, combined with a reused bearer token, redirect following and raw response bodies in status, would let any namespace user exfiltrate the controller's peer credential and probe internal endpoints. Peer endpoints are registered by the operator; tokens are audience-scoped per peer; redirects to other hosts are not followed; only structured peer error messages are surfaced. The "Fleet operator wires clusters once" persona already owns this step.
- **Decision — peer identity pinned to the controller.** The peer authenticator must match the remote cluster's sharing controller identity specifically; otherwise any workload able to mint a token with the sharing audience in the peer cluster could impersonate it. The consuming-namespace assertion from an authenticated peer controller is trusted: connecting a peer means trusting that cluster's control plane.
- **Decision — export creation checks source read access.** Prevents users with export rights but no Secret read from using the feature to exfiltrate Secrets.
- **Environment.** Clusters already support structured authentication configuration with JWT authenticators and the TokenRequest API. The resync period is 10 minutes; rotation latency targets are met by event-driven updates.
- **Timeline.** Alpha in v1.39 (enhancements freeze 2027-02-05, code freeze 2027-03-19, release 2027-04-21), beta target v1.41; a KEP is required before implementation merges.
