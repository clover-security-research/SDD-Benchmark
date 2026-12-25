# Feature Specification: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and clusters) that need it consume an always-current copy — no more hand-copied registry credentials, no more replicator controllers with cluster-wide Secret write. Alpha in v1.39 behind `CrossNamespaceSecretSharing` (off by default)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner shares a Secret with named namespaces (Priority: P1)

The payments team owns `payments-signing-key`. They publish it with a `SecretExport` that lists `checkout` and `refunds`. The checkout team adds a `SecretImport` to their GitOps repo, and a Secret named `payments-signing-key` appears in `checkout`, where their Pods mount it exactly as they mount a hand-copied Secret today. Nobody files a ticket with the cluster admin.

**Why this priority**: This is the core of the feature. Everything else (push, fleet, ConfigMap form, migration) is a variation on "the owner lists who gets it, the consumer receives a copy".

**Independent Test**: In one cluster, create a Secret and an export listing namespace B; create an import in B and in an unlisted namespace C. B gets the copy; C's import is refused with a message naming the export and the namespace.

**Acceptance Scenarios**:

1. **Given** an export in `payments` listing `checkout`, **When** a user with the default `edit` role in `checkout` creates an import referencing it, **Then** a Secret with the requested target name and the shared keys exists in `checkout` and the import reports `Synced=True`.
2. **Given** the same export, **When** a user in an unlisted namespace `marketing` creates an import referencing it, **Then** the request is refused immediately with a message saying the export does not exist or does not list `marketing`, and no object is created.
3. **Given** an export limited to keys `tls.crt` and `tls.key`, **When** it is imported, **Then** the local copy contains only those keys.
4. **Given** an import with a key mapping, **When** it syncs, **Then** the local copy carries the renamed keys and no others.
5. **Given** a user who may create exports in a namespace but may not read Secrets there, **When** they create an export naming a Secret, **Then** the request is refused.
6. **Given** an import whose consumer was never listed, **When** anything about the consuming namespace changes (labels, age, annotations), **Then** the import still receives nothing unless the change makes it match a rule the *owner* wrote.

---

### User Story 2 - Rotate once, revoke once (Priority: P1)

The payments owner updates the source Secret. Every current consumer has the new value within a minute, with no PRs from consuming teams. Later, the owner removes `refunds` from the export. `refunds` keeps the value it already had (its Pods do not lose a mounted Secret) but stops receiving new values; the owner sees `refunds` flagged as no longer listed and rotates the key when ready.

**Why this priority**: Rotation lag is the headline pain (3h40m at Corvel). Revocation is the other half of "the owner decides": a consumer list that cannot be shortened is not a consumer list.

**Independent Test**: Change the source Secret and measure time until every bound copy matches. Remove a consumer, change the source again, and confirm the removed consumer's copy is unchanged while the remaining consumers have the new value.

**Acceptance Scenarios**:

1. **Given** an export with several synced consumers, **When** the source Secret changes, **Then** every listed consumer's copy matches the new data within 60 seconds (p99).
2. **Given** a synced import in `refunds`, **When** `refunds` is removed from the export's consumers, **Then** the existing copy in `refunds` is neither deleted nor altered, the import reports `Synced=False` with reason `NotAConsumer`, and the export's status shows `refunds` with `listed: false`.
3. **Given** the state in scenario 2, **When** the source Secret changes, **Then** the copy in `refunds` does not change.
4. **Given** the state in scenario 2, **When** `refunds` is added back, **Then** its import resumes syncing without being recreated.
5. **Given** a synced import, **When** the export is deleted, **Then** the import reports `ExportMissing` and keeps its last synced data; a new export created later under the same name does not automatically feed it.
6. **Given** a synced import, **When** the import is deleted, **Then** the copy the system created for it is deleted.

---

### User Story 3 - On-call checks import health without reading values (Priority: P2)

During an incident, an on-call engineer with the default `view` role runs `kubectl describe secretimport` and sees whether the import is synced, when it last synced, and if not, a specific reason. They never see, and cannot obtain through this feature, any shared value.

**Why this priority**: Without it, every failed import becomes a page to the platform team. It also guards the property that sharing does not widen who can read a Secret.

**Independent Test**: With only `view`, describe healthy and failing imports and exports. Confirm status, reason and timestamps are visible; confirm no shared value appears in status, events, command output or component logs.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True`, the last sync time and the source version.
2. **Given** a failing import, **When** a `view` user describes it, **Then** they see `Synced=False`, a reason from a fixed documented set and a message that says what to fix.
3. **Given** any import or export in any state, **When** its status, events and the related metrics are inspected, **Then** none contains shared data or text returned by a remote system.
4. **Given** a `view` user, **When** they describe an export, **Then** they see which namespaces currently consume it, each with last sync time and whether it is still listed.

---

### User Story 4 - Platform team pushes shared material to every namespace (Priority: P2)

The platform team publishes the registry pull secret and the internal CA bundle with a Push export. Every namespace that accepts pushed Secrets receives the copy under the configured name, including namespaces created later from the namespace template. No per-namespace action is needed.

**Why this priority**: It is the largest-scale use (4,100 namespaces) and the replacement for replicators, but it is an operator workflow layered on the same machinery as Story 1.

**Independent Test**: As a user holding the push permission, create a Push export with an empty selector. Confirm accepting namespaces get the copy, non-accepting and operator-excluded namespaces do not, and a namespace created afterwards with the acceptance label gets it. Repeat as a user with only `edit`; the Push export is refused.

**Acceptance Scenarios**:

1. **Given** a Push export matching all namespaces, **When** it is created by a principal permitted to push, **Then** every namespace carrying `sharing.k8s.io/accept-push: "true"` and not operator-excluded receives the copy under the push target name (default: the source Secret's name).
2. **Given** that export, **When** a new namespace is created with the acceptance label, **Then** it receives the copy without any further action, within one resync period at most.
3. **Given** a user with only the default `edit` or `admin` role in their namespace, **When** they create an export with Push distribution or change an existing export to Push, **Then** the request is refused with a message naming the missing permission.
4. **Given** a Push export, **When** an accepting namespace already holds an object with the target name that this export does not manage, **Then** that object is left untouched and the export's status reports a conflict for that namespace (see Story 7 for the explicit takeover path).
5. **Given** a namespace receiving a pushed copy, **When** it stops matching the export or loses the acceptance label, **Then** its copy is kept with its last data and is no longer updated.

---

### User Story 5 - Import non-confidential material as a ConfigMap (Priority: P3)

The observability team's tools read CA bundles only from ConfigMaps. The owner of the CA bundle marks its export as permitted to be materialized as a ConfigMap. The observability team's import asks for a ConfigMap and gets one with the shared keys.

**Why this priority**: Removes the "second copy just for that", but applies to a subset of consumers and only to data the owner considers non-confidential.

**Independent Test**: Import the same export as a ConfigMap twice: once with the owner's permission set, once without. The first yields a ConfigMap; the second is refused with a reason that names the missing permission.

**Acceptance Scenarios**:

1. **Given** an export whose owner has allowed ConfigMap representation, **When** a consumer imports it as a ConfigMap, **Then** a ConfigMap with the shared keys exists under the target name.
2. **Given** an export without that permission, **When** a consumer creates an import asking for a ConfigMap, **Then** the request is refused and no ConfigMap is created.
3. **Given** a synced ConfigMap import, **When** the owner withdraws the permission, **Then** the copy stops updating and the import reports the reason.
4. **Given** shared values that are not valid text, **When** imported as a ConfigMap, **Then** they are stored as binary entries and remain byte-identical.

---

### User Story 6 - Share with namespaces in connected peer clusters (Priority: P3)

A fleet operator connects two clusters once. After that, the owner of the CDN credential in one cluster lists a namespace in the other cluster as a remote consumer, and the regional team in that namespace creates an import naming the owning cluster by its cluster ID. The copy stays current within two minutes of a change.

**Why this priority**: Valuable for fleets, but depends on Stories 1–3 and carries the most risk; it can ship after single-cluster sharing is solid.

**Independent Test**: Connect two test clusters. Export in cluster A listing cluster B's namespace `n1`. Import in B from `n1` (succeeds) and from `n2` (fails, `NotAConsumer`). Attempt to import from a cluster ID the operator has not connected (refused).

**Acceptance Scenarios**:

1. **Given** peers A and B connected by their operators and an export in A listing B's namespace `n1`, **When** a team in B's `n1` creates a remote import naming A's cluster ID, **Then** the copy appears and is refreshed at the remote sync period (default 60 s), reflecting source changes within 2 minutes.
2. **Given** the same export, **When** B's namespace `n2` creates the same import, **Then** it reports `Synced=False`, reason `NotAConsumer`, and receives no data.
3. **Given** a remote import naming a cluster ID that the local operator has not connected, **When** it is created, **Then** it is refused with a message listing no endpoint details and telling the user the peer is not configured.
4. **Given** any remote import, **When** the system contacts a peer, **Then** it contacts only endpoints the local operator registered for that cluster ID, verifies them with the trust material the operator registered, and presents a credential that is useless at any other peer or endpoint.
5. **Given** a workload or user in cluster B that is not B's sharing component, **When** it presents any credential it can obtain in B to cluster A's sharing endpoint, **Then** A refuses it.
6. **Given** a peer that is unreachable or answers with an error, **When** the import syncs, **Then** it keeps its last data and reports `RemoteUnavailable` (or the specific reason) with the HTTP status code or connection-error class, and no text from the remote response.

---

### User Story 7 - Migrate from a replicator without downtime (Priority: P3)

The platform team switches from a replicator to this feature. The copies the replicator maintained already exist under the names Pods use. The team marks those existing objects as approved for takeover by a specific export (or import), then creates the export. The system takes each marked object over in place: no Pod restarts, no window in which the Secret is missing.

**Why this priority**: Needed for adoption at scale (G4), but only by teams that already run a replicator.

**Independent Test**: Pre-create a Secret under the target name. Without the takeover approval, the import/push reports a conflict and leaves it untouched. With the approval naming that import/export, the object is taken over in place and then kept in sync.

**Acceptance Scenarios**:

1. **Given** an existing Secret with the target name that carries a takeover approval naming this export or import, **When** the push or import syncs, **Then** the object is updated in place (never deleted and recreated), marked as managed, an `Adopted` event is recorded, and it is kept in sync afterwards.
2. **Given** an existing object with the target name and no approval, or an approval naming a different export or import, **When** the push or import syncs, **Then** the object's data, labels and type are untouched and a conflict reason is reported.
3. **Given** an existing object that carries only the `sharing.k8s.io/managed-by` label, set by hand, **When** a sync runs, **Then** it is treated as unmanaged (scenario 2).
4. **Given** an adopted object, **When** its import is deleted, **Then** the object is released (management markers removed) and not deleted.

---

### Edge Cases

- **Source Secret missing or deleted**: the export reports it; imports keep last data and report a specific reason.
- **Export deleted then recreated under the same name**: existing imports stay `ExportMissing`; they are bound to the original export's identity and must be recreated.
- **Two imports (or an import and a pushed copy) target the same name in one namespace**: the first to sync owns the object; the other reports a conflict. The outcome does not flap.
- **Consumer namespace deleted and recreated by a different team under the same name**: explicit lists trust names, so the new namespace is a consumer. Called out in owner-facing documentation.
- **Namespace listed before it exists**: allowed; the owner may pre-list a namespace so that its first import succeeds (replaces the PRD's bootstrap window).
- **Operator-excluded namespace**: never matches a selector and never receives a push, even if labelled to accept.
- **Selector-based consumers**: anyone able to set labels on a Namespace can make it match. Owners choosing a selector are delegating to whoever controls namespace labels; documentation and `describe` output say so.
- **Key mapping collisions**: two source keys mapped to one name, or a mapping for a key that is not shared, are refused at creation.
- **Target exists and is immutable, or the namespace's quota is exhausted**: the copy is not written; the import reports the reason.
- **Source Secret is a ServiceAccount token Secret**: export is refused.
- **Import spec edited after creation**: the export reference, source cluster and bound export identity cannot be changed; target name, representation and key mapping changes are re-validated against the owner's rules.
- **A user supplies the bound-export identity themselves**: the supplied value is discarded; binding is always derived by the system.
- **Feature disabled after use**: syncing stops; existing copies remain as ordinary objects; the new kinds are no longer served.
- **Peer answers with a redirect**: followed only if the destination is an endpoint the operator registered for that same peer; otherwise the sync fails with a specific reason.
- **Remote import while the peer removes the consumer**: same as local removal: last data kept, no further updates, `NotAConsumer`.
- **Push export deleted or switched to Pull**: pushed copies keep their last data, are no longer updated, and are marked as orphaned so operators can find them.

## Requirements *(mandatory)*

### Functional Requirements

**Exports**

- **FR-001**: An owner MUST be able to publish a Secret from its own namespace by creating a `SecretExport` in that namespace that names the Secret. An export MUST NOT be able to reference a Secret in another namespace.
- **FR-002**: An export MUST optionally restrict which keys are shared; the default is all keys.
- **FR-003**: An export MUST declare its consumers as explicit namespace names and/or a selector over Namespace labels. An empty selector matches every namespace except the operator-excluded set. Explicitly named namespaces need not exist yet.
- **FR-004**: The system MUST refuse to create or update an export unless the requester is permitted to read the named Secret in that namespace.
- **FR-005**: An export MUST declare its distribution as Pull (default) or Push.
- **FR-006**: An export MUST be able to list remote consumers: peer cluster IDs, each with the namespaces in that cluster that may import. Wildcards are not supported.
- **FR-007**: An export MUST carry an owner-set permission that allows its data to be materialized as a ConfigMap. The default is not allowed.
- **FR-008**: Export status MUST list every namespace currently importing or receiving it, with last sync time and whether that namespace is currently a consumer (`listed`).
- **FR-009**: Exports of ServiceAccount token Secrets MUST be refused.

**Imports**

- **FR-010**: A consumer MUST be able to request a copy by creating a `SecretImport` in its own namespace naming the export (namespace and name) and the local target name, with optional key renaming.
- **FR-011**: Creating a local import MUST be refused immediately, with a message naming the export reference and the importing namespace, unless that namespace is currently a consumer of the export (named or selector-matched and not excluded). The same message MUST be used whether the export is absent or does not list the namespace.
- **FR-012**: Each import MUST be bound by the system to the identity of the specific export it was admitted against. The binding MUST be system-derived (user-supplied values are discarded) and immutable, as are the export reference and the source cluster.
- **FR-013**: An import MUST be able to choose Secret (default) or ConfigMap as the local representation. ConfigMap MUST be honoured only when the export permits it (FR-007). The same choice is available on Push exports, where the owner makes it directly.
- **FR-014**: Import status MUST expose a `Synced` condition, last sync time, source version and, on failure, a reason from a fixed documented set plus a human-readable message.

**Authorization (the owner decides)**

- **FR-015**: The system MUST verify that the consuming namespace is currently a consumer of the export at every sync, not only when the import is created. Being bound to an export MUST NOT by itself entitle an import to data.
- **FR-016**: No attribute that a consuming namespace's users can set on their own namespace or objects MUST grant access to an export, other than matching a selector the owner wrote. There is no time-limited or label-based self-service exception.
- **FR-017**: When a namespace stops being a consumer (removed from the list, stops matching the selector, becomes excluded), the system MUST stop delivering new data to it, MUST leave its existing copy and data in place, MUST report `NotAConsumer` on its import and MUST show it as `listed: false` on the export. Syncing MUST resume if it becomes a consumer again.
- **FR-018**: Operator-excluded namespaces (default `kube-system`, `kube-public`, `kube-node-lease`; configurable) MUST never match a consumer selector and never receive pushed copies.

**Push distribution**

- **FR-019**: Creating a Push export, or changing an export to Push, MUST require a distinct permission that is not part of the default `view`, `edit` or `admin` roles. Cluster administrators hold it and may grant it.
- **FR-020**: For a Push export the system MUST write a copy under the push target name (default: the source Secret name) into every consumer namespace that carries `sharing.k8s.io/accept-push: "true"` and is not excluded, including namespaces that start to qualify later (within one resync period).
- **FR-021**: When a namespace stops qualifying, or the Push export is deleted or changed to Pull, pushed copies MUST be retained with their last data, no longer updated, and identifiable as orphaned.

**Writing, adoption and deletion of local copies**

- **FR-022**: The system MUST only modify or delete an object in a consuming namespace when it can establish that the object belongs to the specific import or export being reconciled. A label that users can set by hand MUST NOT be sufficient evidence.
- **FR-023**: When an object with the target name already exists and is not managed by this import or export, the system MUST leave it untouched and report a conflict, unless FR-024 applies.
- **FR-024**: An existing object MUST be taken over only when it carries an explicit approval that names the specific export or import, placed by someone permitted to modify that object. Takeover MUST update the object in place, mark it as managed, record an `Adopted` event and keep it in sync afterwards.
- **FR-025**: Objects the system creates MUST be labelled `sharing.k8s.io/managed-by: secret-sharing-controller` and be otherwise ordinary Secrets or ConfigMaps subject to the consuming namespace's own access rules and quota.
- **FR-026**: Deleting an import MUST delete the copy the system created for it. A copy that was adopted MUST instead be released and left in place.
- **FR-027**: Deleting an export MUST leave imports with their last data and reason `ExportMissing`.
- **FR-028**: Copies MUST preserve the source Secret's type when materialized as a Secret, so image-pull and TLS consumers work unchanged.

**Rotation**

- **FR-029**: A change to a source Secret MUST reach every current local consumer (imports and pushed copies) within 60 seconds at p99.
- **FR-030**: Remote imports MUST refresh at an operator-configurable period (default 60 s) and reflect a source change within 2 minutes.

**Fleet sharing**

- **FR-031**: Peer clusters MUST be registered by the cluster operator: for each peer cluster ID, the endpoints to contact and the trust material used to verify them. Namespace users MUST NOT be able to add or alter this registration.
- **FR-032**: A remote import MUST identify its source by peer cluster ID only. It MUST NOT carry an endpoint address or trust material. An import naming an unregistered cluster ID MUST be refused at creation.
- **FR-033**: The sharing component's cluster credential MUST be sent only to operator-registered endpoints of the peer it was issued for, over a connection verified with the operator-registered trust material. Redirects MUST be followed only to registered endpoints of the same peer (at most 3) and the credential MUST never be forwarded elsewhere.
- **FR-034**: The credential presented to a peer MUST be scoped to that peer so that it is not accepted by any other peer, MUST be short-lived (at most 1 hour) and refreshed before expiry.
- **FR-035**: A serving cluster MUST accept a peer request only from the peer cluster's sharing component identity. Possession of some credential issued by the peer cluster (for example by an arbitrary workload there) MUST NOT be sufficient. Operator setup guidance and any shipped examples MUST configure this restriction.
- **FR-036**: A serving cluster MUST return an export's data to a peer only when the export's remote consumers contain an entry for the authenticated peer cluster that lists the requesting namespace. The response MUST be the same key set a local import would get. Requests that are not entitled MUST receive the same answer as requests for an export that does not exist.
- **FR-037**: The requesting namespace asserted to a peer MUST be the namespace of the import, set by the system; users MUST NOT be able to influence it.
- **FR-038**: Serving export data to peers MUST require a permission granted only to the peer group; it MUST NOT be included in `view`, `edit` or `admin`.
- **FR-039**: Remote ConfigMap representation MUST be subject to the owner's permission (FR-007) as conveyed by the serving cluster.

**Permissions**

- **FR-040**: The default `edit` and `admin` roles MUST allow creating, updating and deleting Pull exports and imports in their namespace; the default `view` role MUST allow reading exports and imports including status.
- **FR-041**: Using this feature MUST NOT let any principal read or alter Secret or ConfigMap data that they could not already read or alter without it, except data an owner deliberately shared with their namespace.
- **FR-042**: The sharing component MUST run under its own dedicated identity with only the access it needs, and its writes MUST be attributable to that identity in the audit log.

**Observability**

- **FR-043**: The system MUST emit events on imports for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted` and target conflicts.
- **FR-044**: The system MUST expose metrics for sync outcomes, sync latency, remote fetch outcomes per peer, and consumer counts per exporting namespace.
- **FR-045**: Status, events, metrics, logs and `kubectl` output MUST never contain shared values. For remote failures, the message MUST contain the HTTP status code or the connection/TLS error class and a system-chosen explanation, and MUST NOT contain any part of the remote response body or headers.
- **FR-046**: Failure reasons MUST distinguish at least: export missing, not a consumer, source Secret missing, representation not permitted, target conflict, peer not configured, peer unreachable, peer refused credentials.

**Tooling and rollout**

- **FR-047**: `kubectl` MUST support creating exports and imports from the command line and describing them with status, consumers and failure reasons.
- **FR-048**: The feature MUST be controlled by the `CrossNamespaceSecretSharing` feature gate, alpha and off by default. With the gate off the new kinds are not served and nothing is synced.
- **FR-049**: Disabling the feature MUST leave existing copies in place as ordinary objects, with no data migration needed.
- **FR-050**: The excluded-namespace set and the remote sync period MUST be operator-configurable, and the excluded set MUST be applied consistently at request time and at sync time.

### Key Entities

- **SecretExport**: The owner's declaration, in the source Secret's namespace, that a Secret is shared. Holds the Secret name, optional key subset, consumers (named namespaces and/or selector), remote consumers (peer cluster ID plus namespaces), distribution mode, push settings (target name, representation), and whether ConfigMap representation is allowed. Status lists current consumers with last sync time and `listed`.
- **SecretImport**: A consuming namespace's request for a copy. Holds the export reference, optional source peer cluster ID, the system-set binding to the export's identity, target name, representation and key mapping. Status holds the `Synced` condition, last sync time and source version.
- **Materialized copy**: The Secret or ConfigMap in the consuming namespace. An ordinary object of that namespace, marked as managed and attributable to exactly one import or push export.
- **Consumer**: A namespace entitled to an export because the owner named it or wrote a selector it matches, and the operator has not excluded it.
- **Peer cluster**: Another cluster identified by a cluster ID, registered by the operator with its endpoints and trust material, in both directions.
- **Takeover approval**: A marker on a pre-existing object, set by someone who may modify it, naming the one export or import allowed to adopt it.
- **Push acceptance**: The namespace label `sharing.k8s.io/accept-push: "true"`, the receiving side's opt-in to pushed copies.
- **Excluded namespaces**: Operator-configured namespaces that never match selectors and never receive pushes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A change to a shared Secret is visible to every current consumer in the same cluster within 60 seconds for 99% of changes, at a scale of 4,000 consuming namespaces.
- **SC-002**: A change to a shared Secret is visible to consumers in connected peer clusters within 2 minutes.
- **SC-003**: A team with only namespace-level `edit` rights can share a Secret with named namespaces, and a consuming team can receive it, with zero cluster-administrator actions.
- **SC-004**: Rotating a shared credential requires one change by the owner and zero changes by consuming teams.
- **SC-005**: In testing, 100% of attempts to obtain a shared Secret from a namespace the owner has not designated fail, including attempts that alter the consuming namespace's own labels where the owner used an explicit list.
- **SC-006**: After an owner removes a consumer, 0% of subsequent source changes reach that consumer, and its existing copy remains available to running workloads.
- **SC-007**: In testing, 100% of attempts to overwrite or delete a pre-existing Secret or ConfigMap that was not approved for takeover leave it byte-identical.
- **SC-008**: A user with read-only access can determine an import's health, last sync time and failure cause in one command, and no shared value appears in anything that user can read through this feature.
- **SC-009**: A team migrating from a replicator switches an approved, pre-existing copy over with zero Pod restarts and zero seconds in which the copy is absent.
- **SC-010**: The sharing component's cluster credential is never observed at any destination other than operator-registered peer endpoints in testing that includes user-directed and redirect-based attempts.
- **SC-011**: Fewer than 1% of imports across pilot fleets are in a non-synced state for more than 10 minutes.
- **SC-012**: Registry and CA rotation at the largest design partner reaches all namespaces in under 2 minutes (from 3h40m).

## Assumptions

### Deviations from the PRD

The PRD states G1 ("the owner decides; nothing a consuming team does can widen that list") and G6 ("observable without reading values"). Several of its designs contradict those goals or expose the cluster's own credentials. Nobody was available to consult, so each is resolved below in favour of the stated goals. These should be confirmed at the design-partner review call.

- **Bootstrap window removed (PRD §10.3, §6.2).** The PRD lets a namespace under 15 minutes old with a self-applied `sharing.k8s.io/bootstrap-from` label import any export from the named namespace. Since app teams create their own namespaces, that grants anyone any export, and under PRD FR-11 the import would then keep syncing forever. Replaced by: owners may list a namespace before it exists (FR-003), and GitOps tools retry the refused import until the owner has listed it.
- **Removing a consumer stops updates (PRD FR-11).** The PRD keeps delisted imports "following the export". That makes the consumer list impossible to shorten. This spec keeps the partners' actual ask (never delete a copy out from under running Pods) but stops delivering new values (FR-017).
- **Push requires a separate permission (PRD §8, FR-3).** With Push available to `edit`, any namespace user could write objects of their choosing, under names of their choosing, into every accepting namespace, and the PRD recommends the acceptance label on every namespace. Push is the platform team's workflow, so it needs a permission outside the default roles (FR-019). Pull sharing still needs no ticket (G3).
- **Adoption requires per-object approval (PRD §7).** The PRD adopts any existing Secret with a matching name. Combined with Push this would let one namespace overwrite another's credentials or trust bundles. Takeover now needs an approval on the object naming the specific export or import (FR-024). Corvel's bulk migration remains one change: the platform team marks the replicator's copies and creates the export.
- **Remote imports name a cluster ID, not a URL or CA (PRD FR-8, §6.4, §9).** The PRD lets an import author supply the server URL and CA bundle, and the controller then sends its own cluster credential there. Any namespace user could collect that credential and make the control plane fetch arbitrary addresses. Endpoints and trust material now come only from operator registration (FR-031 to FR-033). `spec.source.remote.server` and `caBundle` are dropped from the import.
- **Redirects restricted (PRD FR-8).** Followed only to operator-registered endpoints of the same peer; fleets behind a global load balancer register their regional endpoints.
- **Per-peer credentials (PRD §9).** The PRD reuses one credential for all peers, so any peer could replay it against another peer. Credentials are scoped to a single peer (FR-034).
- **Peer identity restricted to the sharing component (PRD §9).** The PRD's setup accepts any credential from the peer cluster's issuer with the sharing audience; ordinary workloads and namespace users in that cluster can obtain such credentials. The serving side accepts only the peer's sharing component (FR-035).
- **No remote response text in status (PRD §11).** The PRD copies the first 512 bytes of the remote response body into a status message readable with `view`. Replaced by status code or error class plus a specific reason (FR-045, FR-046).
- **ConfigMap representation needs the owner's permission (PRD FR-7).** ConfigMaps are readable with `view` and are usually not covered by encryption at rest, so the consumer alone choosing ConfigMap would lower the protection of the owner's data. Owner opt-in, default off (FR-007).
- **Exporter must be able to read the Secret (PRD §8).** The PRD argues `edit` can already read Secrets; that holds for the default role but not for custom roles, so it is checked explicitly (FR-004).
- **Authorization checked at every sync (PRD §6.2, §6.3).** The PRD checks at creation only and then syncs everything bound to an export's identity. Entitlement is re-evaluated on each sync and the binding cannot be user-supplied (FR-012, FR-015).

### Other assumptions

- Selector-based consumers are kept as specified. Setting Namespace labels is treated as a privileged act; clusters with self-service namespaces are expected to control which labels tenants can set. Owners who cannot rely on that use explicit names.
- Explicit consumer lists trust namespace names; namespace name ownership is managed by the cluster's tenancy tooling.
- The kind name is `SecretImport` (PRD open question 1). Key mapping is rename-only with no templating (question 2). No `who-uses` command; export status is the answer (question 3). No per-namespace push target overrides (question 4). ServiceAccount-scoped consumers are out of scope (question 5).
- `kubectl sharing migrate --from=reflector` is a stretch goal and out of scope for this specification.
- When an import of an adopted object is deleted, the object is released, not deleted, since it pre-dated the import. Orphaned pushed copies are cleaned up by operators.
- A resync period of 10 minutes bounds how long a newly qualifying namespace waits for a push when no change event is observed.
- The 2-minute cross-cluster target assumes the default 60-second remote sync period and reachable peers.
- Shared data is stored exactly as the cluster stores Secrets and ConfigMaps today; no new encryption. External secret managers and a graphical UI are out of scope.
- Peer authentication reuses the cluster's existing mechanism for trusting external token issuers; the operator performs setup once per cluster pair, in both directions.
- The mechanism for peer registration (configuration or a cluster-scoped object), the form of the takeover approval, and the name of the push permission are left to planning, within the constraints above.
- Alpha targets v1.39, single API version, with beta considered for v1.41.
- The project constitution in `.specify/memory/constitution.md` is an unfilled template, so no constitution constraints were applied; repository rules in `AGENTS.md` apply at implementation time.
