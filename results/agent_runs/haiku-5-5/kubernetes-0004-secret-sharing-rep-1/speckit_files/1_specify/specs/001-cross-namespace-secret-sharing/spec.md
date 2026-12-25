# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-cross-namespace-secret-sharing` (directory name; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner publishes a Secret to chosen namespaces and they import it (Priority: P1)

A team that owns a Secret in its namespace publishes it with an export that names the namespaces allowed to receive it. A consuming team in one of those namespaces creates an import that refers to the export; the local copy appears under a name the consuming team chooses, so its Pods keep mounting it exactly as they do today. When the owner changes the source Secret, every consumer gets the new value without anyone editing a copy.

**Why this priority**: This is the core value of the feature. It replaces hand-copied Secrets and replicator controllers for the most common case (service credentials shared with a handful of callers) and is the minimum needed to deliver the owner-controlled model.

**Independent Test**: In one cluster, create a Secret in namespace A, an export in A that lists namespace B, and an import in B. Confirm the import materializes a Secret in B with the same data. Change the source value and confirm B's copy changes without any action in B.

**Acceptance Scenarios**:

1. **Given** a Secret `payments-signing-key` in namespace `payments` and an export listing namespace `checkout`, **When** a user with edit rights in `checkout` creates an import referencing that export, **Then** a Secret named as the import's target name exists in `checkout` with the same keys and values as the source.
2. **Given** an existing import in `checkout`, **When** the owner updates the source Secret's values, **Then** the local copy in `checkout` shows the new values within 60 seconds.
3. **Given** an export that lists only `checkout`, **When** a user in namespace `unlisted` tries to create an import referencing that export, **Then** the creation is rejected immediately with a message that names the export and states that the namespace is not a consumer.
4. **Given** an export with `keys` set to a subset, **When** an import is created, **Then** only the listed keys appear in the local copy.
5. **Given** an import with `keyMapping` renaming `tls.key` to `private-key`, **When** the import syncs, **Then** the local copy contains `private-key` and not `tls.key`.

---

### User Story 2 - Consumer namespaces are selected by label, and owners keep control of the list (Priority: P1)

The owner can grant access to a set of namespaces by label selector as well as by name. Namespaces that match receive the same rights as explicitly listed ones. A consuming team cannot add itself to the list, and removing a namespace from the list does not remove copies that already exist there.

**Why this priority**: Owner control (G1) is the reason this feature exists instead of replicators. Selector-based grants are needed for fleets of self-service namespaces.

**Independent Test**: Create an export whose selector matches namespaces labelled `team=checkout`. Create a matching namespace and confirm an import succeeds there, then create a non-matching namespace and confirm the import is rejected. Remove the namespace from the export and confirm the existing copy stays in place.

**Acceptance Scenarios**:

1. **Given** an export with a selector matching `team=checkout`, **When** a namespace labelled `team=checkout` creates an import, **Then** the import is accepted.
2. **Given** an export with an empty selector, **When** any namespace outside the excluded set creates an import, **Then** the import is accepted.
3. **Given** a namespace in the excluded set (default `kube-system`, `kube-public`, `kube-node-lease`), **When** it creates an import even though the export's empty selector would match it, **Then** the import is rejected.
4. **Given** a consuming namespace with a working import, **When** the owner removes that namespace from the export's list, **Then** the existing local copy keeps its last values and continues to receive rotations, and the export's status shows that namespace with `listed: false`.
5. **Given** a consuming team that attempts to edit the export so it lists its own namespace, **When** the team has edit rights only in its own namespace, **Then** the change is refused, because the export lives in the owner's namespace.

---

### User Story 3 - Platform team pushes registry and CA material to every namespace that opts in (Priority: P2)

The platform team publishes a Secret once with `Push` distribution. Every namespace that carries the accept-push label receives a copy under the chosen target name, without a per-namespace import. New namespaces created from a template that carries the label receive the copy on day one. Replicator-era Secrets already sitting under that name are taken over without a gap.

**Why this priority**: Registry pull secrets and CA bundles are the highest-volume case (Corvel: 4,100 namespaces) and the migration path away from replicators depends on it, but the pull model already delivers the core value.

**Independent Test**: Create a push export with an empty selector and target name `regcred`. Create three namespaces, two with the accept-push label and one without. Confirm `regcred` appears in the two labelled namespaces only. Pre-create a `regcred` Secret with different data in one labelled namespace, then confirm it is taken over and its data matches the source.

**Acceptance Scenarios**:

1. **Given** a push export whose consumers match namespaces `a`, `b`, `c`, and only `a` and `b` carry the accept-push label, **When** the export is applied, **Then** `regcred` appears in `a` and `b` and not in `c`.
2. **Given** a namespace `d` that matches the export and is labelled accept-push later, **When** the label is added, **Then** the copy appears in `d` within one resync period (10 minutes at most; the target is well under that).
3. **Given** a pre-existing unmanaged Secret named `regcred` in namespace `a`, **When** the push export starts managing it, **Then** the Secret is taken over, its data is replaced by the shared data, it is marked as managed, and it never disappears in between.
4. **Given** a push export whose `push.as` is `ConfigMap`, **When** the export is applied, **Then** the target object in each namespace is a ConfigMap whose entries hold the shared keys.
5. **Given** a push copy in namespace `a`, **When** the accept-push label is removed from `a`, **Then** the existing copy is kept and is not deleted.

---

### User Story 4 - Rotation reaches all consumers once (Priority: P1)

The owner changes the source Secret once, and every import and push copy bound to it reflects the change within a minute. Consuming teams do nothing.

**Why this priority**: This is the headline promise (G2) and the reason to prefer this over copying. It is part of the core pull flow, so it is P1, but it is listed separately because it is the measurable acceptance point for rotation.

**Independent Test**: With five consumers across two namespaces, change one key in the source Secret and time how long each consumer's copy takes to show the new value.

**Acceptance Scenarios**:

1. **Given** five imports bound to one export, **When** the source Secret is updated, **Then** all five local copies show the new values within 60 seconds.
2. **Given** an import whose export was deleted, **When** the owner deletes the export, **Then** the import reports `ExportMissing` and keeps its last synced values.
3. **Given** a source Secret that is deleted but whose export still exists, **When** the source is missing, **Then** consumers keep their last synced values and their status reports that the source is missing.

---

### User Story 5 - ConfigMap-shaped consumers read shared trust bundles (Priority: P2)

A platform team with a team-owned CA bundle shares it as a ConfigMap-shaped object, so tools that read only ConfigMaps (proxy bootstrap, telemetry collectors, truststore init containers) get the same bundle without a second copy maintained by hand.

**Why this priority**: Real and frequently requested, but it is a representation choice on top of the pull and push flows.

**Independent Test**: Create an import with `as: ConfigMap` for a Secret holding a PEM bundle under key `ca.crt`. Confirm the ConfigMap contains `ca.crt` as text entry with identical PEM contents.

**Acceptance Scenarios**:

1. **Given** an export of a Secret with key `ca.crt` (text), **When** an import is created with `as: ConfigMap`, **Then** a ConfigMap is created whose data holds `ca.crt` with identical contents.
2. **Given** a shared key whose value is not valid text, **When** an import with `as: ConfigMap` syncs, **Then** the import reports `Synced=False` with a reason that names the offending key, and no partial ConfigMap is written.

---

### User Story 6 - On-call engineer diagnoses an import without reading values (Priority: P2)

An engineer with view rights in a consuming namespace checks an import during an incident: whether it is synced, when it last synced, and if not, why. The engineer cannot see Secret values.

**Why this priority**: Important for operating the feature safely and a stated goal (G6), but it does not change what gets shared.

**Independent Test**: Using an account with view rights but no Secret read rights, run the describe command on a healthy import and on a broken one (wrong export name, unlisted namespace, missing key). Confirm the healthy one shows `Synced=True` with a last sync time, and each broken one shows a specific reason.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a view-only user describes it, **Then** the output shows `Synced=True`, the last sync time and the source resource version, and no Secret values.
2. **Given** an import whose source key is missing, **When** a view-only user describes it, **Then** the output shows `Synced=False` with reason `KeyMissing` and names the key.
3. **Given** a sync state change (first success, failure, adoption), **When** it happens, **Then** an event is recorded on the import with the matching reason (`Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`).
4. **Given** an export, **When** the owner lists its status, **Then** each consuming namespace appears with its last sync time and `listed: true|false`.

---

### User Story 7 - Fleet-wide sharing with peer clusters (Priority: P3)

A regional cluster imports a Secret from a namespace in a connected peer cluster. The peer owner has granted that cluster and namespace access. The import stays current within two minutes, and when the peer is unreachable or misconfigured the consuming team can see why from the import's status.

**Why this priority**: Valuable for multi-cluster fleets (Brightwave), but it depends on cross-cluster trust setup by a fleet operator and on the single-cluster flows above.

**Independent Test**: Connect two clusters per the operator setup. In cluster A, create an export listing cluster B and namespace `edge`. In cluster B, create a remote import. Change the source in A and confirm B's copy updates within two minutes. Then break the trust relationship and confirm B reports `RemoteUnavailable` with an HTTP status or connection error in the message.

**Acceptance Scenarios**:

1. **Given** an export in cluster A that lists cluster B and namespace `edge`, **When** a remote import in `edge` on cluster B is created, **Then** the local copy appears and follows changes in A within 2 minutes.
2. **Given** a remote import from a namespace that the peer has not listed for that cluster, **When** it syncs, **Then** it fails with `RemoteUnavailable` and the message says access was denied for that namespace.
3. **Given** a remote peer that returns an error response, **When** the import syncs, **Then** the `Synced=False` condition's message includes the HTTP status and the first 512 bytes of the response body.
4. **Given** a remote peer that redirects to a regional endpoint, **When** the import syncs, **Then** the redirect is followed for up to three hops and the import syncs.
5. **Given** a peer that cannot be reached at all, **When** the import syncs, **Then** the message names the connection or TLS error, and the last synced values remain in place.

---

### User Story 8 - Teams migrate from replicators without Pod restarts (Priority: P2)

A platform team switches existing replicator-managed Secrets to an export by using the same name the replicator used. Pods keep running, no Secret disappears during the switch, and the replicator can then be removed.

**Why this priority**: The migration path (G4) decides whether teams adopt the feature, but it reuses the push and pull flows above.

**Independent Test**: In a namespace holding a replicator-made Secret `regcred` with old values, create a push export targeting `regcred`. Confirm the Secret's values now match the source, that it is marked managed, and that it was never absent during the change.

**Acceptance Scenarios**:

1. **Given** an unmanaged Secret with the target name already in a consuming namespace, **When** an import with that target name is created, **Then** the Secret is taken over, its data is replaced, and an `Adopted` event is recorded.
2. **Given** a Secret that is already managed by a different export, **When** another export or import targets the same name in that namespace, **Then** the second one is refused with `Conflict` and the first keeps its data.

---

### User Story 9 - GitOps applies a namespace and its imports before the owner lists it (Priority: P2)

A team's GitOps commit creates a new namespace together with its imports. The owning team has not yet added the new namespace to the export. The imports must come up healthy on first sync, and the owner can then add the namespace to the list as usual. The window is short, and an owner can switch it off for an export that must stay strict.

**Why this priority**: Without it, first syncs fail in every GitOps-first namespace, but it is an ordering convenience on top of the owner-controlled list, and it carries a conflict with the owner-controlled goal that the owner must be able to opt out of.

**Independent Test**: Create a namespace labelled `sharing.k8s.io/bootstrap-from: payments` and create an import in it for an export in `payments` that does not list it. Confirm creation succeeds and the import syncs. Repeat against an export that has opted out and confirm creation is rejected. With a namespace older than 15 minutes, confirm a new import is rejected while an import created earlier keeps syncing.

**Acceptance Scenarios**:

1. **Given** a namespace less than 15 minutes old with the bootstrap label naming an exporting namespace, **When** it creates an import for an export there that does not list it, **Then** the import is accepted and syncs.
2. **Given** the same namespace and export, but the owner has opted that export out of the bootstrap window, **When** the import is created, **Then** creation is rejected with `NotAConsumer`.
3. **Given** a namespace that is 15 minutes old or more and not listed, **When** it creates a new import, **Then** creation is rejected with `NotAConsumer`, and an import created earlier in the window keeps syncing.
4. **Given** an import created during the window, **When** a view-only user describes it, **Then** the status shows that it was created under the bootstrap window.

---

### Edge Cases

- What happens when an import is created in a namespace that is not listed, not matched by the selector, and not in the bootstrap window? Creation is rejected with `NotAConsumer` and the message names the export and the namespace.
- What happens when an import references an export that does not exist? Creation is rejected immediately with a message that names the missing export. GitOps ordering is covered by the bootstrap window (User Story 9) only when the export already exists; see Assumptions.
- What happens when the export is deleted and recreated with the same name? Existing imports rebind to the new export only if their namespace is still a consumer of it. Otherwise they report `NotAConsumer` and keep their last values.
- What happens when the source Secret is updated while an import is failing for another reason (for example, a missing key)? The import stays `Synced=False` until the failure clears; the last successful values remain in place.
- What happens when a shared key is missing from the source? The import reports `Synced=False` with reason `KeyMissing` naming the key; the other keys are not written from a partial state.
- What happens when two imports in one namespace target the same local name? The second is refused with `Conflict`.
- What happens when a local Secret with the target name exists and is not managed? It is adopted (User Story 8). Pods mounting it see the new values; processes that read environment variables from it need a restart, as they do today.
- What happens when a consumer deletes its import? The controller deletes the local object it created. An adopted object is not deleted; it is released (managed marker removed, data kept), so running Pods do not lose their Secret.
- What happens when a namespace is taken out of the list while its import is running? The import keeps its data and keeps following the export (User Story 2, scenario 4).
- What happens when the remote response body is larger than 512 bytes? Only the first 512 bytes appear in the message.
- What happens when a remote import's peer returns data for a different cluster identity than the one configured? The import fails with `RemoteUnavailable` and the message names the identity mismatch.
- What happens when the feature gate is turned off? Sync stops. Materialized Secrets and ConfigMaps remain as ordinary objects, and no new imports are reconciled.

## Requirements *(mandatory)*

### Functional Requirements

**Exports (owner side)**

- **FR-001**: An export MUST live in the same namespace as the Secret it shares and name that Secret. Only Secrets in the export's own namespace can be shared through it.
- **FR-002**: An export MUST allow the owner to limit the shared keys. When no key list is given, all keys are shared.
- **FR-003**: An export MUST allow the owner to name consuming namespaces explicitly, by label selector, or both. An empty selector matches every namespace outside the excluded set.
- **FR-004**: The excluded set MUST be configurable by the cluster operator, defaulting to `kube-system`, `kube-public` and `kube-node-lease`. Excluded namespaces MUST never match a consumer selector and MUST never receive pushed copies.
- **FR-005**: An export MUST support `Pull` distribution (default) and `Push` distribution.
- **FR-006**: A `Push` export MUST write its Secret into every namespace that both matches its consumer list and carries the label `sharing.k8s.io/accept-push: "true"`, under the push target name (default: the source Secret's name).
- **FR-007**: A `Push` export MUST allow choosing `Secret` or `ConfigMap` as the local representation.
- **FR-008**: An export MUST allow the owner to list peer clusters by cluster ID, each with the namespaces in that cluster that may import.
- **FR-009**: The export's status MUST list every namespace currently importing or receiving the export, with the time of its last successful sync and whether it is still listed in the owner's consumer list (`listed: true|false`).

**Imports (consumer side)**

- **FR-010**: An import MUST name the export it reads (namespace and name) and the local object it creates (target name).
- **FR-011**: An import MUST allow the consumer to rename keys. Renaming is applied after the owner's key filter.
- **FR-012**: An import MUST allow choosing `Secret` (default) or `ConfigMap` as the local representation. A `ConfigMap` representation MUST hold each shared key as a text entry.
- **FR-013**: Creating an import MUST be rejected immediately, with a message that names the export and the reason, when the export does not exist or the importing namespace is not allowed to consume it.
- **FR-014**: An import MUST report `Synced` status with `lastSyncTime`, the source resource version observed, and, on failure, a reason and a human-readable message.
- **FR-015**: An import that names a peer cluster MUST read from that cluster instead of the local one. The peer's address, cluster identity, and an optional certificate authority bundle MUST be configurable. When no bundle is given, the system's trusted roots MUST be used.
- **FR-016**: Remote reads MUST follow up to three redirects.
- **FR-017**: Remote reads MUST use encrypted, verified connections. Certificate verification MUST NOT be skippable by the consumer.

**Lifecycle and synchronization**

- **FR-018**: When the source Secret changes, every import and push copy bound to the export MUST be updated within 60 seconds (99th percentile) in a single cluster.
- **FR-019**: Remote imports MUST refresh at least once every 60 seconds by default, and the period MUST be configurable by the cluster operator.
- **FR-020**: Adding a namespace to an export's consumer list MUST allow that namespace to import immediately.
- **FR-021**: Removing a namespace from an export's consumer list MUST NOT delete or stop updating existing imports or push copies in that namespace. The removal MUST be visible in the export's status as `listed: false`.
- **FR-022**: When an export is deleted, its imports MUST report `ExportMissing` and keep their last synced values. Push copies MUST also be kept.
- **FR-023**: When an import is deleted, the controller MUST delete the local object it created for that import. An object adopted from a pre-existing unmanaged Secret MUST NOT be deleted; it MUST be released, meaning the managed marker is removed and its data is kept.
- **FR-024**: When a Secret with the target name already exists in a consuming namespace and is not managed by another export or import, the controller MUST take it over, replace its data with the shared data, mark it as managed, and record an `Adopted` event.
- **FR-025**: When the target name in a namespace is already managed by a different export or import, the new one MUST be refused with `Conflict`, and the existing one MUST keep its data.
- **FR-026**: A namespace that gains the accept-push label, or starts matching a push export's selector, MUST receive the push copy within one resync period (10 minutes at most; the target is within 60 seconds).
- **FR-027**: Removing the accept-push label from a namespace MUST NOT delete the existing push copy.
- **FR-028**: If an export is deleted and recreated with the same name, existing imports MUST rebind to it only when their namespace is still allowed to consume it. Otherwise they MUST report `NotAConsumer` and keep their last values.
- **FR-029**: When a shared key listed by an import is missing from the source, the import MUST report `Synced=False` with reason `KeyMissing` naming the key, and MUST NOT write a partial copy.
- **FR-030**: When a `ConfigMap` representation holds a value that is not valid text, the import MUST report `Synced=False` naming the key, and MUST NOT write a partial ConfigMap.

**Remote fetch and peer trust**

- **FR-031**: A peer MUST serve a remote read only when the calling cluster identity is listed for that export, and the requested consuming namespace is listed for that cluster. Any other request MUST be denied without revealing values.
- **FR-032**: The calling cluster's identity MUST be established by the operator-configured trust between clusters, not by a value the caller supplies in the request.
- **FR-033**: When a remote read fails, the import's `Synced=False` condition message MUST include the HTTP status and the first 512 bytes of the response body, or the connection or TLS error, so the consuming team can distinguish a wrong address, a missing export, and an expired or missing peer setup.
- **FR-034**: Remote reads MUST return the same rendered key set a local import in that namespace would receive.

**Permissions and visibility**

- **FR-035**: The edit role in a namespace MUST be able to create, update, and delete exports and imports in that namespace.
- **FR-036**: The view role in a namespace MUST be able to read exports and imports and their status in that namespace. It MUST NOT grant read access to Secret values.
- **FR-037**: Local objects created by sharing MUST be ordinary Secrets or ConfigMaps in the consuming namespace and MUST follow that namespace's existing access rules.
- **FR-038**: The remote-read capability MUST NOT be granted to any user-facing role.

**Operations and observability**

- **FR-039**: The feature MUST be gated and off by default in the first release. Enabling it is a cluster operator action.
- **FR-040**: Disabling the feature MUST stop all sync. Materialized copies MUST remain as ordinary objects.
- **FR-041**: Operators MUST be able to see sync outcome counts, sync latency, remote read outcomes by cluster and HTTP status, and the number of consumers per export.
- **FR-042**: Sync state changes MUST be recorded as events on the affected import, using the reasons `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Conflict`, `KeyMissing` and `Adopted`.
- **FR-043**: Shared values MUST be stored exactly as the cluster stores Secrets and ConfigMaps today. The feature MUST NOT add a new encryption layer or change storage format.
- **FR-044**: The feature MUST be a first release at an alpha maturity level: a single version of its objects, with no storage migration path.

**Bootstrap window (GitOps ordering)**

- **FR-045**: A namespace less than 15 minutes old that carries the label `sharing.k8s.io/bootstrap-from: <exporting namespace>` MUST be allowed to create imports from that namespace's existing exports during that window, even when it is not yet listed.
- **FR-046**: The owner of an export MUST be able to opt that export out of the bootstrap window. An opted-out export MUST NOT accept bootstrap imports.
- **FR-047**: Imports created under the bootstrap window MUST be reported with a status that shows the window was used. The window governs creation only: once an import exists, it keeps syncing after the window closes, consistent with FR-021, so running Pods are never cut off.

### Key Entities

- **Export**: An owner-side declaration in the owner's namespace. It names the source Secret, the keys to share, who may consume it (by name, by selector and by peer cluster), and how it is distributed (pull or push). Its status lists every consuming namespace.
- **Import**: A consumer-side declaration in a consuming namespace. It names an export, the local target name, the local representation and any key renames. It carries the sync status for that consumer.
- **Local copy**: The Secret or ConfigMap that an import or push creates in a consuming namespace. It is an ordinary object in that namespace and is marked as managed by sharing.
- **Consumer entry**: One row in an export's status, identifying a consuming namespace (local or remote), its last sync time and whether it is still on the owner's list.
- **Peer cluster**: A connected cluster identified by cluster ID, with the namespaces it may read from a given export.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After the owner changes a shared value, 99% of local consumers show the new value within 60 seconds.
- **SC-002**: After the owner changes a shared value, consumers in connected peer clusters show the new value within 2 minutes.
- **SC-003**: 100% of attempts by a namespace that is not allowed to consume an export are rejected at creation, and the rejection message names the export and the reason.
- **SC-004**: When an owner removes a namespace from its list, 100% of that namespace's existing copies remain in place with their last values, and the removal is visible in the export's status.
- **SC-005**: A consuming team that has only edit rights in its own namespace cannot widen the set of namespaces an export is shared with.
- **SC-006**: An engineer with view rights but no Secret read rights can determine whether an import is synced, its last sync time, and the reason for any failure, in one command and without seeing Secret values.
- **SC-007**: When a remote read fails, the failure reason on the import is specific enough (status, error type, or access denial) that the consuming team can identify the cause without contacting the owning platform team, in 100% of tested failure classes.
- **SC-008**: Switching an existing replicator-managed Secret to an export causes no period in which the Secret is absent and no Pod restarts, in every tested case.
- **SC-009**: Across a pilot fleet, fewer than 1% of imports are in a non-synced state for more than 10 minutes.
- **SC-010**: Removing a namespace from an export never causes a running Pod to lose access to a Secret it already had, in every tested case.

## Assumptions

Decisions taken without a clarification round, recorded so reviewers can overrule them:

- **Scope of this specification.** The feature is alpha in the first release, gated and off by default. Beta items from the PRD (ServiceAccount-scoped consumers, per-namespace target-name overrides for push exports, templating in key mapping, a who-uses command and a migration helper for reflector) are out of scope.
- **Naming (PRD open question 1).** The import object is named `SecretImport`, as the API reviewers leaned, to avoid collision with the existing core reference type.
- **Key mapping templating (PRD open question 2).** Not supported. Key mapping is rename-only.
- **Who-uses command (PRD open question 3).** Not added. The export's status list is the supported way to see consumers.
- **Push target overrides (PRD open question 4).** Not added. Push uses one target name per export.
- **Bootstrap window conflicts with the owner-decides goal (decision, needs SIG Auth review).** The PRD's bootstrap window lets a namespace under 15 minutes old import from an export it is not listed on. Any party that can create namespaces (for example, self-service tenants) could use this to bypass the owner's list, which conflicts with G1. Decision: keep the window because the PRD makes it a requirement for GitOps ordering, but make it opt-out per export (FR-046), limit it to 15 minutes (FR-045, FR-047), and make it visible in status (FR-047). Owners who need a strict list set the opt-out.
- **Export must exist at import creation (decision).** The PRD says creation fails fast for a non-listing namespace; it is silent on an export that does not exist. Decision: reject with a clear "export not found" message. GitOps commits that create an import before its export are expected to order the export first. The bootstrap window does not cover a missing export.
- **Export recreation (decision).** The PRD records the export's UID on the import and makes it immutable. Decision: the UID is kept for detection, but an import follows the export by namespace and name, rebinding only if its namespace is still allowed (FR-028). This avoids silently pulling data from a replacement export the namespace was never granted, and avoids an outage when a GitOps re-apply recreates an export.
- **Adoption and release (decision).** The PRD says the controller deletes "the local object it created". Adopted objects were not created by it, so deletion of an import releases an adopted object rather than deleting it (FR-023). Adoption applies only to unmanaged Secrets; a Secret managed by another export or import is refused with `Conflict` (FR-025), to prevent two owners fighting over one name.
- **Push copies are not removed on membership change (decision).** Removing a namespace from a push list, or removing the accept-push label, keeps the copy (FR-027), consistent with the rule against pulling Secrets out from under running Pods.
- **Consumer selector labels.** Selectors match Namespace labels, and changing those labels is a namespace-admin action outside the edit role. A consuming team cannot grant itself access through a label.
- **Type of the local Secret.** The local Secret keeps the source Secret's type. If a filtered key set no longer satisfies that type's required keys, the import reports a failure condition rather than writing an invalid object. The type check is performed by the platform's normal validation.
- **ConfigMap representation is text only.** The PRD says shared keys are written as ConfigMap `data` entries. Non-text values cannot be represented and are rejected (FR-030) rather than silently base64-encoded.
- **Freshness numbers.** The 60-second local and 2-minute peer targets, the 60-second remote refresh, the 10-minute resync period, and the 512-byte error excerpt are taken directly from the PRD.
- **Peer trust is operator-configured.** Cross-cluster identity is set up once per pair of clusters by the fleet operator, using the platform's existing identity federation. This specification does not define the trust mechanism, only the outcome (FR-031, FR-032).
- **Remote error bodies.** The 512-byte excerpt can be seen by anyone with view rights on the import. Peers are expected to answer errors without including secret values. This is a trust assumption to be checked in review.
- **Environment-variable consumers.** Pods that read values from environment variables do not see rotated values until restarted, as today. Volume-mounted consumers see updates without restart.
- **Rollout.** The PRD's Corvel and Hollin pilots run on namespace templates that already carry the accept-push label, so no template change is needed for this specification.
- **Dependencies.** The feature depends on the existing Secret and ConfigMap behavior of the cluster, namespace labels, and the platform's existing role model (edit and view roles).
