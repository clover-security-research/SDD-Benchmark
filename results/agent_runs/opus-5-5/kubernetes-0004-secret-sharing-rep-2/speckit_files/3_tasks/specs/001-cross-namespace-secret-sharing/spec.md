# Feature Specification: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and peer clusters) that need it consume an always-current copy, replacing hand-copied credentials and third-party replicator controllers. Alpha in v1.39 behind the `CrossNamespaceSecretSharing` feature gate (off by default)." (Full PRD supplied with the `/speckit-specify` invocation; sections referenced below as PRD §N.)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner shares a Secret with named namespaces, consumers import it (Priority: P1)

The payments team owns `payments-signing-key` in namespace `payments`. They publish it with a `SecretExport` that lists `checkout` and `refunds` as consumers. The checkout team adds a `SecretImport` to their GitOps repo; a Secret named `payments-signing-key` appears in `checkout` and their Pods mount it exactly as before. A namespace that is not listed cannot import it, and is told so immediately.

**Why this priority**: This is the core value (G1, G3) and the smallest slice that replaces hand copies. Every other story builds on it.

**Independent Test**: In a single cluster with the feature gate on, create the source Secret and an export listing `checkout`; create an import in `checkout` and verify the local Secret has the source's (filtered) data. Create the same import in `billing` (not listed) and verify it is rejected with a message naming the export and the missing consumer entry.

**Acceptance Scenarios**:

1. **Given** an export in `payments` listing `checkout`, **When** a user with `edit` in `checkout` creates an import referencing it, **Then** the import is accepted and a local Secret with the shared keys exists in `checkout` within 60 seconds.
2. **Given** the same export, **When** a user in `billing` (not a consumer) creates an import referencing it, **Then** the request is rejected at creation time with a message that names the export and states that `billing` is not among its consumers.
3. **Given** an export with `keys: [tls.crt, tls.key]`, **When** the source Secret also holds `ca.key`, **Then** the imported object contains only `tls.crt` and `tls.key`.
4. **Given** an import with a key mapping `tls.crt → cert.pem`, **When** it syncs, **Then** the local object contains `cert.pem` with the value of `tls.crt`.
5. **Given** an import that has been accepted, **When** the importing user tries to change which export it references, **Then** the change is rejected (the reference is immutable).
6. **Given** an export whose `keys` list names a key absent from the source Secret, **When** an import syncs, **Then** the import reports `Synced=False` with reason `KeyMissing` naming the absent key, and does not write partial data.

---

### User Story 2 - Rotate once, every consumer follows (Priority: P1)

The payments owner rotates the signing key by updating the source Secret once. Every bound import and pushed copy in the cluster reflects the new value within 60 seconds, without any consumer action.

**Why this priority**: Rotation lag and broken rotation are the most cited pain (Corvel's 3h40m rotation, Hollin's seven PRs). Without this, the feature is just another copier.

**Independent Test**: With ten imports bound to one export, update the source Secret and measure the time until all ten local objects hold the new value and report the new source resource version.

**Acceptance Scenarios**:

1. **Given** N imports bound to an export, **When** the source Secret's data changes, **Then** every import's local object holds the new data and reports the new `sourceResourceVersion` within 60 seconds (p99).
2. **Given** a consumer whose local object was edited by hand, **When** the next sync runs, **Then** the shared keys are restored to the source values and an event records the drift correction.
3. **Given** the export is deleted, **When** the controller notices, **Then** every import reports `Synced=False` with reason `ExportMissing` and the local objects keep their last synced data.

---

### User Story 3 - On-call engineer checks import health without reading values (Priority: P1)

An on-call engineer with only `view` runs `kubectl describe secretimport` during an incident and sees whether the import is synced, when it last synced, which source version it holds, and a specific reason if it failed. They never see Secret values.

**Why this priority**: G6. Without it, every sharing failure becomes a page to the platform team.

**Independent Test**: Bind a `view`-only user to a consuming namespace; break an import (delete the export); confirm the user can read the import's condition, reason and message, and cannot read the materialized Secret.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True`, `lastSyncTime` and `sourceResourceVersion`.
2. **Given** a failing import, **When** a `view` user describes it, **Then** they see `Synced=False`, a machine-readable reason from the documented set, and a human-readable message stating what is wrong and what to do.
3. **Given** any import or export status, **When** it is inspected, **Then** it contains no Secret values or fragments of them.
4. **Given** an export, **When** a `view` user in the exporting namespace inspects it, **Then** they see every consuming namespace with `listed` and `lastSyncTime`.

---

### User Story 4 - Platform team pushes registry and CA material to every opted-in namespace (Priority: P2)

The platform team (cluster-admin) creates a `Push` export of the registry pull secret with an all-namespaces selector and `targetName` equal to the name their old replicator used. Every namespace carrying `sharing.k8s.io/accept-push: "true"` (set by the namespace template) receives the Secret, including namespaces created later.

**Why this priority**: Corvel's highest-volume use case and the replicator-replacement story (G4), but it depends on Story 1/2 machinery and has the largest blast radius, so it ships after the pull path is solid.

**Independent Test**: Create three namespaces, two with the accept-push label. Create a Push export; verify the two labelled namespaces receive the Secret and the third does not; create a fourth labelled namespace and verify it receives the Secret within one resync period.

**Acceptance Scenarios**:

1. **Given** a Push export matching all namespaces, **When** it is created, **Then** every non-excluded namespace with the accept-push label receives the target object and no other namespace does.
2. **Given** a user who holds `edit` but not the dedicated push permission, **When** they create or update an export to `distribution: Push`, **Then** the request is rejected with a message naming the missing permission.
3. **Given** a namespace with the accept-push label, **When** it already contains a Secret with the target name that the controller did not create and that is not marked for adoption, **Then** the controller does not modify it, and the export's status reports a `TargetConflict` for that namespace.
4. **Given** an existing replicator-managed Secret that the receiving namespace has marked for adoption by this export, **When** the Push export syncs, **Then** the controller takes it over in place (no deletion, no window where it is missing) and emits an `Adopted` event.
5. **Given** a namespace in the excluded set (default `kube-system`, `kube-public`, `kube-node-lease`), **When** it carries the accept-push label, **Then** it still receives nothing.
6. **Given** a namespace that loses the accept-push label or stops matching, **When** the controller resyncs, **Then** the previously pushed object is left in place (not deleted) but no longer updated, and the export's status shows that namespace with `listed: false`.

---

### User Story 5 - Import as a ConfigMap for tools that only read ConfigMaps (Priority: P2)

The observability team imports their CA bundle as a ConfigMap so the OTel collector and Envoy bootstrap can read it.

**Why this priority**: Removes Tessaract's second copy; small extension of Story 1. Gated on the exporter's consent because a ConfigMap is readable by `view` and is not covered by Secret encryption at rest.

**Independent Test**: Create an export that allows the ConfigMap representation; import with `as: ConfigMap`; verify a ConfigMap with the shared keys exists. Repeat against an export that does not allow it; verify the import is rejected.

**Acceptance Scenarios**:

1. **Given** an export that allows ConfigMap representation, **When** a consumer imports with `as: ConfigMap`, **Then** a ConfigMap with the shared keys is created (text values in `data`, non-UTF-8 values in `binaryData`).
2. **Given** an export that does not allow ConfigMap representation (the default), **When** a consumer imports with `as: ConfigMap`, **Then** the import is rejected with a message saying the exporter has not permitted ConfigMap representation.

---

### User Story 6 - Remove a consumer (revocation) (Priority: P2)

The payments owner removes `refunds` from the consumer list. Refunds' running Pods keep working on the value they already have, but refunds stops receiving future rotations, and both teams can see the state.

**Why this priority**: G1 is only real if the owner can take access away. Partners also asked that Secrets never be pulled out from under running Pods; this story satisfies both.

**Independent Test**: Remove a namespace from the export, rotate the source, verify the removed consumer's local object still has the old value, its import reports `NotAConsumer`, and the export lists it with `listed: false`.

**Acceptance Scenarios**:

1. **Given** `refunds` is removed from the export's consumers, **When** the controller reconciles, **Then** the `refunds` import reports `Synced=False` with reason `NotAConsumer`, its local object keeps its last synced data, and the export's status shows `refunds` with `listed: false`.
2. **Given** `refunds` has been removed, **When** the source Secret is rotated, **Then** the new value is **not** written to `refunds`.
3. **Given** `refunds` is re-added, **When** the controller reconciles, **Then** syncing resumes without recreating the import.

---

### User Story 7 - Import from a peer cluster (Priority: P3)

A Brightwave regional team imports the CDN credential from the `edge` namespace of the `eu-central` cluster, which the fleet operator has registered as a peer. Rotations in `eu-central` reach the regional cluster within 2 minutes.

**Why this priority**: G5; high value for one partner but requires operator setup and cross-cluster trust, so it is the last slice.

**Independent Test**: With two clusters registered as peers, create an export in cluster A listing cluster B / namespace `edge` as a remote consumer; create a remote import in cluster B; verify data arrives and a rotation propagates within 2 minutes. Verify an import in an unlisted namespace in B fails with a clear reason.

**Acceptance Scenarios**:

1. **Given** clusters A and B registered as peers and an export in A listing B/`edge`, **When** a user in B/`edge` creates a remote import naming peer `eu-central`, **Then** the local object holds the shared keys within 2 minutes.
2. **Given** the same setup, **When** the source in A rotates, **Then** B's local object reflects the new value within 2 minutes.
3. **Given** a remote import that names a cluster ID not registered by the operator, **When** it is created, **Then** it is rejected with a message listing that the peer is unknown.
4. **Given** the peer returns an error, **When** the import status is inspected, **Then** it shows the HTTP status class and a fixed, controller-authored explanation (e.g., "peer rejected credentials", "export not found on peer", "namespace not listed as remote consumer"), never raw response content.
5. **Given** a workload in cluster B (other than the sharing controller) that obtains a token for the sharing audience, **When** it calls cluster A's export data endpoint, **Then** cluster A rejects it.

---

### User Story 8 - Brand-new GitOps namespace comes up healthy (Priority: P3)

A team creates a namespace and its imports in one GitOps commit, before the owning team has added the namespace to the export. The imports are accepted and report a clear pending state, then sync automatically once the owner adds them — no recreation, no manual retry.

**Why this priority**: Smooths the common GitOps ordering problem (Tessaract) without weakening G1.

**Independent Test**: Apply a namespace and an import together against an export that does not yet list the namespace; verify the import is admitted in a pending state with reason `AwaitingConsumerGrant` and has no data; add the namespace to the export; verify the import syncs within 60 seconds.

**Acceptance Scenarios**:

1. **Given** an import whose namespace carries `sharing.k8s.io/bootstrap-from: payments` and is less than 15 minutes old, **When** it references a `payments` export that does not list it, **Then** the import is admitted but receives **no** data, and reports `Synced=False` with reason `AwaitingConsumerGrant`.
2. **Given** that pending import, **When** the owner adds the namespace to the export within the window or later, **Then** the import syncs within 60 seconds.
3. **Given** a namespace without the bootstrap label or older than 15 minutes, **When** it imports from an export that does not list it, **Then** the import is rejected as in Story 1.

---

### Edge Cases

- **Name collision in the consumer namespace**: an import's `targetName` matches an existing object not created by the controller for that import → the import reports `TargetConflict` and the existing object is left untouched, unless the object carries an explicit adoption marker naming this import (in-namespace adoption, used for replicator migration).
- **Two imports with the same target**: the second import is rejected at creation; if a race still occurs, only the import that owns the object writes it, and the other reports `TargetConflict`.
- **Adopted object and import deletion**: deleting an import deletes the object it created or adopted (an adopted object is deleted too, which is documented); it never deletes anything else.
- **Source Secret deleted but export remains**: imports report `SourceMissing` and keep last synced data.
- **Source Secret of type `kubernetes.io/service-account-token`**: export creation is rejected (sharing would hand out a ServiceAccount identity and conflict with token-controller behavior).
- **Source Secret type**: imported Secrets keep the source's type (e.g., `kubernetes.io/dockerconfigjson`) when all type-required keys are present after filtering and mapping; otherwise the import reports `InvalidRepresentation` and does not write.
- **Key mapping collision**: two source keys mapped to the same target key → import rejected at creation/update with both keys named.
- **Non-UTF-8 values with `as: ConfigMap`**: written to `binaryData`.
- **Size**: rendered object exceeds the object size limit (e.g., after representation change) → `Synced=False`, reason `TooLarge`.
- **Export recreated with the same name**: imports stay bound to the old export's UID and report `ExportMissing`; consumers re-create the import to bind to the new export (prevents a new, different export from silently inheriting old bindings).
- **Namespace selector matches tenant-controlled labels**: anyone able to set those labels on a namespace becomes a consumer. Documented as a risk; exporters are told to select only on labels their cluster restricts.
- **Excluded namespaces listed explicitly**: an exclusion overrides explicit listing for Push and selectors; explicit Pull imports into an excluded namespace are also refused, so the excluded set is a hard boundary.
- **Mismatched excluded-namespace settings** between API server and controller manager: the controller enforces the union of what it is configured with; admission enforces its own setting; documentation requires both to match.
- **Feature gate disabled after use**: controller stops; materialized objects remain as ordinary objects with the managed-by label; status stops updating.
- **Peer unreachable**: remote import reports `RemoteUnavailable` with the dial/TLS error category, keeps last data, retries with backoff up to the configured sync period.
- **Peer redirects**: redirects are followed only within the same scheme and host set registered for that peer, up to 3; credentials are never sent to any other host.
- **Large fan-out**: a Push export reaching 4,100 namespaces must still meet the rotation target and must not starve other exports' syncs.

## Requirements *(mandatory)*

### Functional Requirements

#### Exports

- **FR-001**: Users MUST be able to create a `SecretExport` in a namespace that names a Secret in the same namespace and optionally restricts the shared keys (default: all keys).
- **FR-002**: An export MUST declare consumers as an explicit namespace list and/or a namespace label selector. An empty selector matches every namespace except the excluded set.
- **FR-003**: Creating or updating an export MUST be allowed only if the requester is authorized to read the named source Secret; otherwise it is rejected with a message naming the Secret and the missing permission.
- **FR-004**: Exports MUST support `distribution: Pull` (default) and `distribution: Push`.
- **FR-005**: Setting or keeping `distribution: Push` MUST require a dedicated permission that is **not** included in the built-in `edit` or `admin` roles; the built-in `cluster-admin` role has it. Rejections MUST name the missing permission.
- **FR-006**: For a Push export, the system MUST write the shared data into every namespace that matches the consumers, is not excluded, and carries `sharing.k8s.io/accept-push: "true"`, under `push.targetName` (default: source Secret name), and pick up newly qualifying namespaces within one resync period.
- **FR-007**: Exports MUST state which local representations consumers may use; default is Secret only. ConfigMap representation (for imports and for Push) MUST be explicitly allowed by the exporter.
- **FR-008**: Exports MUST be able to list remote consumers as pairs of registered peer cluster ID and namespaces in that cluster.
- **FR-009**: Export status MUST list each consuming namespace (local and remote) with `listed` (true/false), `lastSyncTime`, and any per-namespace problem (e.g., `TargetConflict`).
- **FR-010**: Exporting a Secret of type `kubernetes.io/service-account-token` MUST be rejected.

#### Imports

- **FR-011**: Users MUST be able to create a `SecretImport` that references an export (namespace and name), names a local target object, optionally maps key names, and chooses representation `Secret` (default) or `ConfigMap`.
- **FR-012**: On creation, the system MUST verify that the importing namespace is a current consumer of the referenced export (explicitly listed or selector-matched, and not excluded), record the export's identity (UID) on the import, and reject non-consumers with an actionable message. The bootstrap exception in FR-024 is the only other admission path.
- **FR-013**: The export reference and recorded export identity MUST be immutable after creation; any update attempting to change them MUST be rejected.
- **FR-014**: The system MUST reject imports whose requested representation the export does not allow, whose key mapping maps two keys to the same name, or whose target name is already claimed by another import in the namespace.
- **FR-015**: The system MUST create and keep the target object in sync with the rendered data (key filter → key mapping → representation) and mark it as managed by the sharing controller and owned by the import.
- **FR-016**: The system MUST NOT overwrite an existing object with the target name unless it was created by the controller for this same import/export, or it carries an explicit adoption marker naming this import (Pull) or this export (Push) placed by someone with write access in that namespace. Adoption MUST be in place, with no deletion, and MUST emit an `Adopted` event.
- **FR-017**: Import status MUST expose a `Synced` condition, `lastSyncTime`, `sourceResourceVersion`, and on failure a reason from a documented set (`ExportMissing`, `SourceMissing`, `NotAConsumer`, `AwaitingConsumerGrant`, `KeyMissing`, `TargetConflict`, `InvalidRepresentation`, `TooLarge`, `RemoteUnavailable`, `RemoteRejected`) and a message that says what is wrong and what to do.
- **FR-018**: Status, events and messages MUST never contain Secret values or any content received from a remote endpoint other than the HTTP status code.

#### Lifecycle

- **FR-019**: When the source Secret changes, every authorized import and pushed copy MUST reflect the change within 60 seconds (p99) in a single cluster.
- **FR-020**: Before every write, the system MUST re-check that the destination namespace is still an authorized consumer of the export. If it is not, the system MUST stop updating that destination, leave the last synced data in place, report `NotAConsumer` on the import (or `listed: false` on the export for Push), and resume automatically if access is restored.
- **FR-021**: When an export is deleted, imports MUST report `ExportMissing` and keep their last synced data; pushed copies MUST be left in place and stop being updated.
- **FR-022**: When an import is deleted, the system MUST delete the local object it created or adopted for that import, and nothing else.
- **FR-023**: Manual edits to a managed object's shared keys MUST be reverted on the next sync and recorded with an event.
- **FR-024**: **Bootstrap**: an import in a namespace less than 15 minutes old that carries `sharing.k8s.io/bootstrap-from: <exporting namespace>` MAY be admitted for an export in that namespace even if not yet a consumer, but MUST receive no data until the namespace becomes an authorized consumer; until then it reports `AwaitingConsumerGrant`.

#### Peer clusters

- **FR-025**: Fleet operators MUST register peers in cluster-level configuration (cluster ID, API endpoint, CA). Imports MUST name a registered peer by cluster ID only; free-form endpoint URLs on imports MUST NOT be accepted.
- **FR-026**: The controller MUST authenticate to each peer with a short-lived credential scoped to that peer only (a credential captured by one peer MUST NOT be usable against another), and MUST send it only to that peer's registered endpoint.
- **FR-027**: A peer MUST serve shared data only to the sharing controller identity of a registered peer cluster — not to arbitrary workloads in that cluster — and only when the export lists that cluster and the stated consuming namespace as a remote consumer. The response contains only the rendered shared keys.
- **FR-028**: Remote imports MUST refresh at least every configured remote sync period (default 60 s), so a rotation reaches peer consumers within 2 minutes.
- **FR-029**: Redirects from a peer MUST be followed only to endpoints registered for that same peer (at most 3 hops), and credentials MUST NOT be sent elsewhere.
- **FR-030**: Remote failures MUST be reported with the HTTP status code (or dial/TLS error category) and a controller-authored explanation distinguishing at least: unreachable, TLS failure, credentials rejected, export not found, namespace not listed.

#### Permissions, configuration and operations

- **FR-031**: The built-in `edit` role (and therefore `admin`) MUST be able to create, update, patch and delete exports (Pull only) and imports; the built-in `view` role MUST be able to get/list/watch both kinds including status.
- **FR-032**: The export data endpoint MUST NOT be granted to any built-in aggregated role.
- **FR-033**: Operators MUST be able to configure the excluded namespace set (default `kube-system,kube-public,kube-node-lease`); excluded namespaces never become consumers by any path and never receive pushed data.
- **FR-034**: Operators MUST be able to configure the remote sync period (default 60 s).
- **FR-035**: The whole feature MUST be inert unless the `CrossNamespaceSecretSharing` feature gate (alpha, default off) is enabled; disabling it MUST stop sharing and leave materialized objects as ordinary objects.
- **FR-036**: The system MUST expose metrics for sync outcomes, sync latency, remote fetch outcomes by registered peer and status code, and consumer counts per exporting namespace, with label values drawn only from bounded sets.
- **FR-037**: The system MUST emit events on imports for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted` and `TargetConflict`.
- **FR-038**: `kubectl` MUST support creating exports and imports and describing both, showing status without Secret values.

### Key Entities

- **SecretExport**: Lives in the owning namespace. Names a source Secret, an optional key subset, local consumers (namespaces and/or selector), remote consumers (peer cluster ID + namespaces), distribution mode (Pull/Push), Push target name and representation, and the representations consumers may use. Status lists each consuming namespace with `listed`, `lastSyncTime` and per-namespace problems.
- **SecretImport**: Lives in the consuming namespace. References one export (immutable), records the export UID (immutable, set by the system), names a local target object, optional key mapping, representation, and optionally a registered peer cluster ID. Status holds the `Synced` condition, `lastSyncTime`, `sourceResourceVersion`, reason and message.
- **Materialized object**: The Secret or ConfigMap written into a consuming namespace; labelled as managed by the sharing controller and owned by its import (Pull) or attributed to its export (Push).
- **Peer cluster registration**: Operator-owned configuration mapping a cluster ID to its endpoint and CA, plus the trust settings that let each cluster accept only the other's sharing controller.
- **Excluded namespace set**: Operator configuration of namespaces that never participate.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A source Secret change reaches 99% of in-cluster consumers within 60 seconds and 99% of peer-cluster consumers within 2 minutes, including a single Push export fanning out to 4,100 namespaces.
- **SC-002**: Corvel's registry/CA rotation reaches all namespaces in under 2 minutes (from 3h40m) and their replicator is retired by v1.40.
- **SC-003**: Hollin rotates the payments key with zero consumer-side changes or PRs.
- **SC-004**: Fewer than 1% of imports in pilot fleets stay in a non-`Synced` state for more than 10 minutes, excluding imports deliberately revoked or awaiting grant.
- **SC-005**: An on-call engineer with `view` can identify the cause of a failed import from its status alone in 100% of the documented failure reasons, without Secret read access.
- **SC-006**: Migration from a replicator to a Push export or imports completes with zero Pod spec changes and zero intervals where the target Secret is absent.
- **SC-007**: In security testing, none of the following succeed: a non-consumer namespace obtaining shared data; a removed consumer receiving a post-removal rotation; an `edit`-only user writing into another namespace; overwriting an unmarked existing object; a non-controller workload in a peer cluster fetching shared data; an import causing the controller to contact an unregistered endpoint.
- **SC-008**: At least 3 replicator projects document a migration path by beta.

## Assumptions

- Scope is the alpha API `sharing.k8s.io/v1alpha1`, single version, no storage migration; beta is out of scope.
- The name `SecretImport` is kept (PRD open question 1): avoids confusion with `core/v1.SecretReference`.
- Key mapping is rename-only; no templating or concatenation in alpha (open question 2).
- No `kubectl sharing who-uses` command; export `status.consumers` is the answer for alpha (open question 3). `kubectl sharing migrate` is a stretch goal and not required.
- No per-namespace `targetName` overrides for Push in alpha (open question 4); ServiceAccount-scoped consumers deferred to beta (open question 5).
- Sources are Kubernetes Secrets only; shared data is stored with the cluster's existing Secret/ConfigMap storage and encryption settings.
- Namespace is the unit of trust. Whoever can set labels on a namespace can make it match a label selector; exporters using selectors are responsible for selecting on labels their cluster restricts.
- Peer trust is cluster-level: a peer's sharing controller is trusted to state the consuming namespace truthfully.
- The controller necessarily holds cluster-wide Secret and ConfigMap write; this is mitigated by FR-003, FR-005, FR-016 and FR-020 so that no tenant can direct those writes beyond what the destination namespace consented to.

### Decisions that differ from the PRD

Each change below closes a path by which the PRD's text would let a tenant bypass G1 ("nothing a consuming team does can widen that list") or obtain data or write access they do not otherwise have. They are recorded here for SIG Auth / API review.

1. **Revocation stops updates (PRD FR-11).** The PRD lets a removed consumer keep following the export indefinitely, so an owner could never stop a namespace from receiving the next rotated key. Decision: removed consumers keep their last data (partners' "never pull a Secret out from under running Pods" still holds) but receive no further updates (FR-020).
2. **Bootstrap grants no data (PRD §10.3).** In partner clusters app teams self-service namespaces and set their labels, so the PRD's rule would let anyone read any namespace's exports by creating a namespace labelled `bootstrap-from: <victim>`. Decision: bootstrap only admits the import in a pending state; data flows when the owner lists the namespace (FR-024).
3. **Push requires a dedicated permission (PRD §8, FR-3).** With `accept-push` in every namespace template and `edit` able to create exports, any team could write Secrets into every namespace in the cluster. Decision: Push needs a permission outside `edit`/`admin` (FR-005); the platform team (cluster-admin) is unaffected.
4. **Adoption requires the destination's consent (PRD §7).** The PRD's adoption would let an exporter overwrite any same-named Secret in any receiving namespace. Decision: in-place adoption only when the existing object carries a marker naming the import/export (FR-016). Replicator migration still has no gap: the platform team marks existing copies (a one-time label/annotation rollout), then switches.
5. **Peers are operator-registered; imports name a cluster ID only (PRD FR-8, §6.3, §9).** A free-form `server` URL on imports, combined with a single token reused for all peers and following arbitrary redirects, would let any `edit` user send the controller's peer credential to a host they control and replay it against every peer; it also makes the controller a request proxy into its own network. Decision: FR-025, FR-026, FR-029.
6. **Peer authentication is restricted to the controller identity (PRD §9).** The PRD's authenticator setup would accept any ServiceAccount token from the peer's issuer with the sharing audience, and any workload can request such a token for its own ServiceAccount. Decision: FR-027.
7. **No remote response bodies in status (PRD §11).** Echoing 512 bytes of arbitrary responses into status readable by `view` leaks internal endpoint content. Decision: status code plus controller-authored explanation (FR-030), which still lets teams tell a wrong peer from a missing export from expired peer setup.
8. **ConfigMap representation requires exporter consent (PRD FR-7).** A ConfigMap is readable by `view` and not covered by Secret encryption at rest, so a consumer choosing it unilaterally would expose the owner's Secret more widely than the owner chose. Decision: FR-007.
9. **Export creation requires read access to the source (new).** Prevents roles that can create exports but cannot read Secrets from using the controller to exfiltrate them (FR-003).
10. **Export reference is immutable (PRD §6.2 checked only on CREATE).** Without it, an import could be re-pointed at another export after admission (FR-013).
