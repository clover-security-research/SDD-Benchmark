# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-secret-sharing` (no branch created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces and clusters that need it consume an always-current copy, replacing hand-copied credentials and replicator controllers."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner shares a Secret with chosen namespaces (Priority: P1)

The owner of a Secret publishes it with an export that names the namespaces allowed to receive it. A consuming team in one of those namespaces declares an import and its workloads mount the Secret by its usual name from their own namespace, with no change to Pod specs.

**Why this priority**: This is the core value of the feature. Without it nothing else works, and it replaces the most common hand-copy workflow.

**Independent Test**: Create a Secret and an export naming one consumer namespace, create an import in that namespace, and confirm a Pod in that namespace can read the same key values as the source without any Pod spec change.

**Acceptance Scenarios**:

1. **Given** a Secret `payments-signing-key` in namespace `payments` and an export in `payments` listing `checkout`, **When** a user with edit rights in `checkout` creates an import naming that export, **Then** a Secret with the import's target name exists in `checkout` containing the same keys and values.
2. **Given** an export that limits `keys` to `tls.crt`, **When** an import is synced, **Then** only `tls.crt` appears in the local copy.
3. **Given** an import with `keyMapping` renaming `tls.key` to `private.key`, **When** it syncs, **Then** the local copy contains `private.key` with the source value of `tls.key` and no `tls.key`.

---

### User Story 2 - Owner rotates once and every consumer follows (Priority: P1)

When the owner changes the source Secret, every local and pushed copy bound to the export is updated without any consumer action.

**Why this priority**: Rotation lag and rotation coordination are the main pain points reported by design partners.

**Independent Test**: Change a value in the source Secret and measure how long each consumer copy takes to show the new value.

**Acceptance Scenarios**:

1. **Given** three consumer namespaces importing an export, **When** the owner updates the source Secret, **Then** all three local copies show the new value within 60 seconds.
2. **Given** an import that is working, **When** the source Secret is updated more than once in quick succession, **Then** each copy ends with the latest value and no copy keeps a stale value after the sync completes.

---

### User Story 3 - Unauthorized import is refused up front (Priority: P1)

A consuming team that is not listed on the export cannot create a working import. The refusal happens when the import is created and says why, instead of silently doing nothing.

**Why this priority**: G1 requires that the owner's list cannot be widened by a consuming team, and partners asked for clear failures instead of silent annotations.

**Independent Test**: Create an import in a namespace that is not listed on the export and confirm creation is refused with a message that names the export and the reason.

**Acceptance Scenarios**:

1. **Given** an export in `payments` listing only `checkout`, **When** a user creates an import in `refunds` for that export, **Then** creation is refused and the message states that the namespace is not a consumer of the export.
2. **Given** a user creates an import pointing at an export that does not exist, **When** the request is evaluated, **Then** the refusal message is the same as in Scenario 1, so the request does not reveal whether the export exists.
3. **Given** a consuming team that is listed, **When** it tries to change the export's consumer list, **Then** the change is refused because only the owner's namespace can edit the export.

---

### User Story 4 - Platform team pushes shared material into every accepting namespace (Priority: P2)

The platform team publishes a registry pull secret or internal CA bundle as a push export. Every namespace that carries the accept label receives it under the name existing workloads already use, including namespaces created later. Existing replicator-managed copies with that name are taken over without a gap.

**Why this priority**: This is the largest migration path (Corvel: 4,100 namespaces, replicator retirement) and it removes cluster-wide replicator write access.

**Independent Test**: Create a push export, label one existing namespace and create one new namespace from the labelled template, and confirm both receive the Secret under the target name. Pre-create an unmanaged Secret with that name in one namespace and confirm it is taken over with its data replaced and no window where the name is absent.

**Acceptance Scenarios**:

1. **Given** a push export with no `targetName`, **When** a namespace carrying `sharing.k8s.io/accept-push: "true"` matches the export's consumers, **Then** a Secret with the source name appears in that namespace.
2. **Given** a namespace matching the consumers that does not carry the accept label, **When** the export is evaluated, **Then** nothing is written into that namespace.
3. **Given** a namespace that already contains a Secret with the push target name and no sharing owner, **When** the push runs, **Then** that Secret is adopted: its data is replaced with the shared data, it is marked as managed by the feature, and the name is never absent during the change.
4. **Given** a namespace that gains the accept label, **When** the next periodic check runs, **Then** the copy appears within 10 minutes.

---

### User Story 5 - Consumer receives a ConfigMap for tools that only read ConfigMaps (Priority: P2)

A consuming team imports a CA bundle as a ConfigMap so that tools which only read ConfigMaps can use it, without keeping a second copy of the data by hand.

**Why this priority**: Several partner tools cannot read Secrets, and a second manual copy is the status quo.

**Independent Test**: Import a bundle with `as: ConfigMap` and confirm a ConfigMap with the shared keys as `data` entries exists and updates after a source change.

**Acceptance Scenarios**:

1. **Given** an import with `as: ConfigMap`, **When** it syncs, **Then** the shared keys are present as ConfigMap data entries with the same values as the source.
2. **Given** a key whose value is not valid text, **When** the import syncs as a ConfigMap, **Then** that key is written to the ConfigMap's binary data section and its bytes are unchanged.

---

### User Story 6 - On-call engineer diagnoses an import without reading values (Priority: P2)

An engineer with view access in a namespace checks whether an import is healthy, when it last synced, and why it failed, without being able to read any Secret value.

**Why this priority**: G6. Incidents are handled by people who cannot and should not read credentials.

**Independent Test**: As a user with view-only access, read an import's status and events and confirm that no value of the shared Secret is visible.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a view-only user inspects it, **Then** the status shows Synced as True with the last sync time and source version.
2. **Given** an import whose export has been deleted, **When** a view-only user inspects it, **Then** the status shows the reason `ExportMissing` and the time of the last successful sync.
3. **Given** any import, **When** the status and events are read by a view-only user, **Then** no Secret or ConfigMap value appears in them.

---

### User Story 7 - Owner removes a team without breaking its running workloads (Priority: P2)

When the owner takes a namespace off the consumer list, that namespace's existing import keeps its data and keeps following the source. The owner can see that the namespace is no longer listed and follow up with the team. The team deletes its import when it has moved off.

**Why this priority**: Partners explicitly required that no Secret be pulled from under running Pods. This was the cause of a production outage at a design partner.

**Independent Test**: Remove a namespace from the export's consumers and confirm the namespace's local copy still exists, still has the current data, and that the export status shows the namespace as not listed.

**Acceptance Scenarios**:

1. **Given** a namespace importing an export, **When** the owner removes that namespace from the consumer list, **Then** the local copy is not deleted and continues to receive source updates.
2. **Given** the same case, **When** the owner reads the export status, **Then** the namespace is still shown with `listed: false` and its last sync time.
3. **Given** the consuming team deletes its import, **When** deletion completes, **Then** the local copy the import created is removed.

---

### User Story 8 - Consumer imports from a peer cluster (Priority: P3)

A consuming team in one cluster imports a Secret from a namespace in a peer cluster that the operator has connected. Updates reach it without manual pushes, and failures explain the cause in the import's status.

**Why this priority**: G5 and the Brightwave fleet use case. It depends on operator setup, so it follows the single-cluster stories.

**Independent Test**: Connect two clusters, create an export in the peer that lists the consuming cluster and namespace, create a remote import, and confirm the local copy matches the peer's source. Then remove the peer's listing and confirm the import reports a failure with a clear message.

**Acceptance Scenarios**:

1. **Given** a peer export that lists the calling cluster and namespace, **When** the remote import syncs, **Then** the local copy holds the peer's shared keys.
2. **Given** a peer that answers with a redirect to its regional endpoint, **When** the import syncs, **Then** the redirect is followed up to 3 times and the sync succeeds.
3. **Given** a peer that does not list the calling cluster or namespace, **When** the import syncs, **Then** the import reports `Synced=False` with a message that includes the HTTP status and up to the first 512 bytes of the response body, and the local copy keeps its last good data.
4. **Given** a remote server address that is not an https address, **When** the import is created, **Then** creation is refused with a message that says https is required.

---

### User Story 9 - GitOps creates a namespace and its imports together (Priority: P3)

Platform GitOps commits a new namespace and its imports in one change, before the owning team has added the namespace to the export. The imports come up healthy during a short bootstrap window.

**Why this priority**: Operational convenience that avoids first-sync failures during namespace creation. It must not become a way for teams to bypass the owner's list for long.

**Independent Test**: Create a namespace less than 15 minutes old with the bootstrap label, then create an import from an export that does not list it, and confirm the import is admitted and syncs. Then confirm that a namespace older than 15 minutes is refused.

**Acceptance Scenarios**:

1. **Given** a namespace created less than 15 minutes ago carrying `sharing.k8s.io/bootstrap-from: <exporting namespace>`, **When** an import from that namespace's export is created, **Then** it is admitted and syncs.
2. **Given** the same namespace, **When** the export status is read, **Then** the namespace is shown with `listed: false` until the owner adds it to the consumers.
3. **Given** a namespace older than 15 minutes with the same label, **When** an import is created for an unlisted export, **Then** creation is refused.

---

### Edge Cases

- The source Secret is deleted while exports exist: the export reports that its source is missing and distributes nothing new; existing copies keep their last data.
- An export is deleted and a new export with the same name is created: imports bound to the deleted export keep reporting `ExportMissing` and do not silently attach to the new export.
- Two imports in the same namespace use the same target name: the second is refused or reports a conflict; it never overwrites the first.
- A target name already exists in the consuming namespace as a Secret the feature did not create and that is managed by another owner: the import reports a conflict and does not overwrite the data.
- A key mapping produces two keys with the same name, or a key mapping refers to a key not in the source: creation is refused with a message naming the offending key.
- An export lists a namespace that is on the operator's excluded list: that namespace never receives data; the export's status shows it as excluded with the reason.
- The target name already exists in a consuming namespace as a ConfigMap while the export would write a Secret (or the reverse): the push or import reports a conflict and does not change the existing object's kind.
- The source Secret has a key excluded by `keys`: the excluded key never appears in any copy, including copies made before the key was excluded (the next sync removes it).
- The feature gate is turned off: copies already created remain as ordinary objects and stop receiving updates; no copy is deleted.
- A remote peer is unreachable or presents a certificate the import does not trust: the import reports `RemoteUnavailable` with the dial or TLS error, and keeps its last good data.
- A remote peer redirects more than 3 times, or redirects to a non-https address: the sync fails with a message naming the limit or the scheme.
- A consuming namespace is deleted: its imports and copies go with it; the export's status no longer lists it.

## Requirements *(mandatory)*

### Functional Requirements

**Exports (owner side)**

- **FR-001**: A user with edit rights in a namespace MUST be able to create a SecretExport in that namespace that names a Secret in the same namespace as its source.
- **FR-002**: An export MUST be able to limit the shared keys to a listed subset; when no subset is given, all keys of the source are shared.
- **FR-003**: An export MUST list its consumers by an explicit namespace list, a label selector over namespace labels, or both. An empty selector MUST match every namespace except the operator-excluded namespaces.
- **FR-004**: Only users with edit rights in the export's own namespace MUST be able to change the export's consumer list. A consuming namespace MUST NOT be able to add itself or any other namespace to the list.
- **FR-005**: An export MUST support a `Pull` distribution (the default) and a `Push` distribution.
- **FR-006**: An export's status MUST list every namespace that currently imports from it or receives a push from it, with the time of its last successful sync and whether the namespace is still listed in the consumers (`listed: true` or `listed: false`).
- **FR-007**: An export whose source Secret does not exist MUST report that in its status and MUST NOT distribute any data.

**Imports (consumer side)**

- **FR-008**: A SecretImport MUST name an export by namespace and name, and a target name for the local object it creates.
- **FR-009**: Creating a SecretImport MUST be refused unless the importing namespace is listed as a consumer, matched by the consumer selector, or admitted by the bootstrap rule in FR-021.
- **FR-010**: The refusal for FR-009 MUST name the export and the reason, and MUST be identical whether the export does not exist or the namespace is not a consumer, so the request does not reveal whether the export exists.
- **FR-011**: Once created, a SecretImport MUST stay bound to the specific export it was created against. If that export is deleted and a new export with the same name is created, the import MUST NOT attach to the new export.
- **FR-012**: A SecretImport MUST choose its local form with `as`: `Secret` (default) or `ConfigMap`. The same choice MUST be available on push exports.
- **FR-013**: A SecretImport MAY rename keys with a key mapping. Templating or combining keys into one value is out of scope for alpha. A mapping that produces duplicate names or refers to a missing key MUST be refused at creation.
- **FR-014**: With `as: ConfigMap`, keys whose values are valid UTF-8 MUST be written to the ConfigMap's data section. Other keys MUST be written to its binary data section, with their bytes unchanged.

**Copies and sync**

- **FR-015**: When the source Secret changes, every local copy and pushed copy bound to the export MUST be updated within 60 seconds for 99% of changes in a single cluster.
- **FR-016**: Each copy MUST reflect the latest source value at the end of a sync; no copy may keep a stale value after a successful sync.
- **FR-017**: A push export MUST write its Secret into every namespace that matches the export's consumers and carries the label `sharing.k8s.io/accept-push: "true"`, under the push target name (defaulting to the source name).
- **FR-018**: A namespace that gains the accept label or starts matching the consumers MUST receive the push within 10 minutes.
- **FR-019**: When a target name already exists in a consuming namespace as a Secret or ConfigMap that no sharing export manages, a push or import MUST adopt it: replace its data with the shared data, mark it as managed by the feature, and emit an `Adopted` event. There MUST be no interval in which the name is absent.
- **FR-020**: When the target name exists but is managed by a different sharing export, or is of a different kind than the import requires, the import MUST report a conflict and MUST NOT overwrite it.
- **FR-021**: A namespace less than 15 minutes old that carries the label `sharing.k8s.io/bootstrap-from: <exporting namespace>` MUST be admitted to create an import from that namespace's exports, even if it is not listed. The export's status MUST show it with `listed: false` until the owner lists it.
- **FR-022**: Removing a namespace from the consumers MUST NOT delete or stop updating its existing import's local copy. The export's status MUST show the namespace with `listed: false`.
- **FR-023**: Deleting an export MUST leave every bound import's local copy in place with its last synced data; each such import MUST report `ExportMissing` and stop receiving updates.
- **FR-024**: Deleting a SecretImport MUST delete the local object the import created or adopted in its namespace.
- **FR-025**: A failed sync MUST NOT remove or blank an existing copy. The copy keeps its last good data until a later sync succeeds.
- **FR-026**: Pushing or importing MUST NOT write into a namespace that is not matched by the export, that is on the operator's excluded list, or that does not carry the accept label for a push.

**Status and observability**

- **FR-027**: Each SecretImport MUST expose a `Synced` condition, the time of its last successful sync, and the source version it last synced. On failure it MUST expose a reason and a human-readable message.
- **FR-028**: The reasons and events MUST include `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`, and a conflict reason for FR-020.
- **FR-029**: Status, events and messages MUST NOT contain any value from a Secret or ConfigMap.
- **FR-030**: Users with view rights in a namespace MUST be able to read the status and events of imports and exports in that namespace without being able to read the shared values through this feature.
- **FR-031**: Operators MUST be able to observe the number of sync outcomes by result, sync latency, remote fetch outcomes per peer cluster, and the number of namespaces receiving each export.
- **FR-032**: Changes made by the feature's controller MUST be attributable to the controller's own identity in the cluster's audit record.

**Remote (peer cluster) sharing**

- **FR-033**: An export MUST be able to list peer clusters by cluster ID, each with the namespaces in that cluster that may import from it.
- **FR-034**: A remote import MUST name the peer's server address, the peer's cluster ID, and MAY name a CA bundle to trust; when no CA bundle is given, the system's default trust roots MUST be used.
- **FR-035**: Remote server addresses MUST use https. Creation of a remote import with any other scheme MUST be refused.
- **FR-036**: A remote fetch MUST follow at most 3 redirects, and every redirect target MUST also be https.
- **FR-037**: A peer MUST serve an export's shared data only to a calling cluster that is authenticated as a connected peer and only for a namespace listed for that cluster in the export. Any other request MUST be denied with the same response whether or not the export exists.
- **FR-038**: Remote imports MUST refresh every 60 seconds by default, and the period MUST be configurable by the operator.
- **FR-039**: Remote sync failures MUST report the HTTP status and up to the first 512 bytes of the response body for non-success HTTP responses, or the dial or TLS error otherwise. Successful responses MUST NOT be echoed into the status.
- **FR-040**: Operators MUST be able to connect a peer cluster once, and day-to-day sharing between the two clusters MUST NOT need further operator changes.

**Permissions and rollout**

- **FR-041**: Users with edit rights in a namespace MUST be able to create, update, and delete SecretExports and SecretImports in that namespace. Users with view rights MUST be able to read them, including their status.
- **FR-042**: The feature MUST be available behind an alpha feature gate that is off by default in this release.
- **FR-043**: Disabling the feature MUST stop all syncing. Copies already created MUST remain as ordinary objects and MUST NOT be deleted.
- **FR-044**: The operator MUST be able to exclude namespaces from consumer selectors and from pushes. The default excluded set is `kube-system`, `kube-public`, and `kube-node-lease`.
- **FR-045**: An export that lists an excluded namespace MUST NOT write data there, and its status MUST show that namespace as excluded with the reason.

### Key Entities

- **Secret export**: An owner-namespace declaration that publishes one Secret, optionally limited to some keys, to a set of consumer namespaces and peer-cluster namespaces. It holds the distribution mode (pull or push), the push target name, and the status list of consumers.
- **Secret import**: A consumer-namespace declaration that binds to one export and creates a local copy under a target name, in either Secret or ConfigMap form, with optional key renaming. It holds its sync condition and last sync details.
- **Consumer entry**: A status row on an export naming a receiving namespace, the time of its last sync, and whether it is still listed.
- **Local copy**: The Secret or ConfigMap a consuming namespace holds. It is an ordinary object of that namespace and follows that namespace's access rules.
- **Peer cluster**: A cluster the operator has connected for sharing. It is identified by cluster ID and reaches the owner's cluster through its own server address.
- **Bootstrap window**: The first 15 minutes of a namespace's life, during which a namespace labelled with a bootstrap source may create imports from that source's exports.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a single cluster, 99% of source changes reach every consumer copy within 60 seconds.
- **SC-002**: Across two connected clusters, 99% of source changes reach the peer's consumer copies within 2 minutes.
- **SC-003**: A team can share a Secret with another namespace, and that namespace can use it, with the owner's and the consumer's own access rights and no cluster-administrator action.
- **SC-004**: 100% of unauthorized import attempts are refused at creation with a message that names the export and the reason.
- **SC-005**: Removing a namespace from an export's consumers causes zero deleted or emptied local copies for that namespace.
- **SC-006**: A view-only user can determine whether an import is healthy, its last sync time, and the failure reason, without being able to read any shared value.
- **SC-007**: Migrating a replicator-managed Secret to a push export causes no interval in which the Secret is missing from the namespace.
- **SC-008**: A push export reaches a newly created namespace that carries the accept label within 10 minutes of the namespace becoming eligible.
- **SC-009**: After a remote import fails, the failure reason is visible to the consuming team in the import's status, so that the team can identify the cause without asking the platform team.

## Assumptions

Decisions taken in place of open questions, since no one was available to answer. Each is open to revision during design review.

- **Naming (PRD open question 1)**: the import object is called `SecretImport`, the name the PRD leans toward, to avoid confusion with the existing core Secret reference type.
- **Templating (PRD open question 2)**: out of scope for alpha. Key mapping is rename-only, as FR-013 states.
- **`who-uses` command (PRD open question 3)**: not added. The export's consumer status list (FR-006) is treated as sufficient for alpha.
- **Per-namespace target names on push exports (PRD open question 4)**: not added in alpha. Push uses one target name per export. Tessaract's request is recorded for beta.
- **ServiceAccount-scoped consumers (PRD open question 5)**: out of scope; namespace is the unit, as the PRD's non-goals state.
- **Delisted consumers keep receiving updates (PRD FR-11)**: followed as written. This is a deliberate partner requirement, but it means that removing a namespace from the list does not stop its updates until it deletes its import. This sits in tension with Goal G1 ("nothing a consuming team does can widen the list") and SIG Auth should confirm it before the KEP.
- **Bootstrap window (PRD §10.3)**: a new namespace can import from an export that does not list it for 15 minutes after creation. Because the bootstrap label is set on the namespace, anyone who can label a newly created namespace can use this window. Namespace creation is usually restricted to platform tooling, so the exposure is accepted, and FR-021 keeps the unlisted namespace visible in the owner's status. SIG Auth should confirm the label's permissions.
- **Adoption (PRD §7)**: an existing unmanaged Secret with the target name is taken over, as the PRD requires for migrations without downtime. Objects owned by another sharing export are never adopted (FR-020). On import deletion, an adopted object is deleted along with the imports' own copies, because adoption transfers ownership to the feature.
- **Push resync (PRD §6.3)**: a newly eligible namespace is picked up within the 10-minute periodic check. Label and selector changes are also handled on the next check; no faster path is required.
- **Binary values**: values that are not valid UTF-8 go to the ConfigMap binary data section (FR-014). The PRD does not address this case.
- **Redirects and credentials**: follow the PRD's 3-redirect limit, but every redirect target must be https (FR-036). Whether the feature's peer credential may be sent to a different host after a redirect is a security decision for SIG Auth; this specification assumes the credential is sent only to the originally named server's trust domain and that the redirect target must still pass peer authentication.
- **Remote identity**: a peer trusts the calling cluster's identity, not any address claim in the request, so a consuming cluster cannot claim to be another cluster (FR-037).
- **Error message content**: the 512-byte response excerpt in FR-039 is shown only for non-success responses. A peer that returns secret material on an error would expose it to view users; peers are operator-connected and trusted, so this is accepted.
- **Excluded namespaces default (PRD §10.2)**: `kube-system`, `kube-public`, and `kube-node-lease`, with the operator able to change the list.
- **Remote refresh period (PRD §10.2)**: 60 seconds by default, operator-configurable.
- **Feature gate (PRD §10.1)**: alpha, default off, and the alpha scope in this release is the namespace-to-namespace and cross-cluster flows above. The beta target in the PRD is outside this specification.
- **Tooling scope**: the PRD limits user tooling to standard command-line support for creating and describing the two objects. No graphical interface is in scope.
- **Migration helper**: the PRD's `kubectl sharing migrate --from=reflector` stretch goal is out of scope for this specification.
- **Upgrade**: no stored-data migration is needed; the feature is new in this release.
