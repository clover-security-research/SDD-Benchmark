# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`) as specified in the supplied PRD.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Import an owner-approved Secret (Priority: P1)

A Secret owner publishes selected Secret data for named consumer namespaces or namespaces matching an owner-selected label rule. A consuming team creates an import under the desired local name and representation. Its workloads continue to read a Secret or ConfigMap in their own namespace, with no workload reference to another namespace.

**Why this priority**: This is the core sharing journey and removes hand-copied credentials while keeping the source owner's authority over who may import them.

**Independent Test**: Publish a Secret to one consumer namespace, import it there, and verify that only selected keys appear under the requested local name and that an unapproved namespace cannot create an import.

**Acceptance Scenarios**:

1. **Given** an export allows a consumer namespace, **When** a team there creates an import, **Then** the selected source data appears under the import's target name in that namespace.
2. **Given** the export selects only some source keys and the import renames one of them, **When** the import syncs, **Then** only the selected, mapped keys are present.
3. **Given** an export is not available to a namespace, **When** that namespace creates an import for it, **Then** creation is rejected with an actionable explanation.
4. **Given** a consumer requests a ConfigMap representation, **When** the import syncs, **Then** the shared keys appear as ConfigMap data entries.

---

### User Story 2 - Publish material automatically to namespaces (Priority: P2)

A platform team publishes shared material, such as registry credentials or a CA bundle, to every eligible namespace that accepts automatic delivery. The resulting object uses the established local name so existing workloads need no changes.

**Why this priority**: Automatic delivery eliminates repeated setup across large namespace fleets and supports the most common platform-wide use case.

**Independent Test**: Configure an automatic-delivery export and create or label a matching namespace; verify that the expected local object appears and is refreshed when its source changes.

**Acceptance Scenarios**:

1. **Given** a namespace is selected by an automatic-delivery export and accepts pushed data, **When** the export is reconciled, **Then** the configured target object is created there using the requested representation.
2. **Given** a new namespace is created with the acceptance label and matches an export's consumer rule, **When** it becomes eligible, **Then** it receives the shared object without a consumer-created import.
3. **Given** an object with the target name already exists, **When** automatic delivery adopts it, **Then** its contents are replaced by the shared data and it is thereafter kept current without a gap in object availability.

---

### User Story 3 - Share material between connected clusters (Priority: P3)

A team in one cluster grants a connected peer cluster access for named namespaces. A team in that peer cluster imports the data using its local object name and can diagnose whether synchronization is current without reading the shared values.

**Why this priority**: Fleet sharing removes manual credential distribution across regional clusters, while relying on cluster-operator trust setup performed once.

**Independent Test**: With two clusters configured as peers, authorize a namespace in one cluster, import from the other, then verify an authorized fetch succeeds and an unauthorized cluster or namespace is denied.

**Acceptance Scenarios**:

1. **Given** a peer cluster and consumer namespace are authorized by the source owner, **When** a remote import is created, **Then** the shared data is available under the target name in the importing namespace.
2. **Given** a peer endpoint redirects to a regional endpoint no more than three times, **When** a remote import is refreshed, **Then** it follows the redirects and synchronizes from the peer.
3. **Given** the peer is unavailable or rejects a fetch, **When** the import refresh fails, **Then** the import remains marked unsynchronized with a useful failure reason, and its last successful data remains available.

---

### User Story 4 - Diagnose sharing without reading values (Priority: P3)

An on-call engineer with view access checks an import's status and can determine whether it is synchronized, when it last updated, and why it failed, without access to Secret or ConfigMap contents.

**Why this priority**: Read-only operational visibility shortens incident response without expanding access to sensitive values.

**Independent Test**: Use a view-only identity to inspect a healthy import and an import with a controlled failure; verify the status fields explain both outcomes while denying access to the materialized values.

**Acceptance Scenarios**:

1. **Given** an import has synchronized successfully, **When** a view-authorized engineer inspects it, **Then** they see healthy status, last synchronization time, and source revision information.
2. **Given** an import cannot synchronize, **When** a view-authorized engineer inspects it, **Then** they see a failure reason and human-readable details without seeing shared values.
3. **Given** a source export is deleted, **When** a consumer inspects its import, **Then** it reports that the export is missing and retains the last synchronized data.

### Edge Cases

- If a selector matches every namespace, operator-excluded namespaces remain outside selector-based consumption; excluded namespaces never receive automatic-delivery objects.
- If a consumer is removed from an export's allow-list or no longer matches its selector, existing imports continue synchronizing and existing data remains in place. An automatic-delivery copy remains in place but stops receiving updates once the namespace is no longer selected. The export reports that consumer as no longer listed so the owner can follow up.
- If an export is deleted, existing imports retain their last synchronized data and report the missing export. Recreating an export with the same name does not silently replace the identity recorded by an existing import.
- If an import is deleted, only the local object created and managed for that import is removed.
- If a remote refresh fails, the last known good local object remains available and the failure is visible in status.
- If an import is created before the owner adds its namespace to the export, it is rejected unless the namespace qualifies for the time-limited bootstrap rule.
- A namespace less than 15 minutes old with the bootstrap label naming the exporting namespace may import from that namespace's exports during the bootstrap window; this does not make other exporting namespaces eligible.
- Selection of no source keys, invalid key mapping, or an unavailable source must produce a clear failure and must not publish unintended keys.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A Secret owner MUST be able to publish a Secret from the same namespace and optionally limit the shared data to a named subset of its keys. When no subset is specified, all keys are shared.
- **FR-002**: The owner MUST be able to authorize consumers by explicit namespace names, namespace label selection, or both. An empty label selector MUST include all namespaces except operator-excluded namespaces.
- **FR-003**: A consumer MUST be able to request an authorized export using a local target name, optional key renaming, and either Secret or ConfigMap representation. The default representation MUST be Secret.
- **FR-004**: A consumer's import request MUST be rejected with a clear reason when it is not authorized by the export or by the defined bootstrap rule. A consumer MUST NOT be able to widen the export's authorized consumer set.
- **FR-005**: A Secret owner MUST be able to choose pull delivery, where consumers request imports, or push delivery, where the shared object is placed automatically in eligible namespaces. Pull delivery MUST be the default.
- **FR-006**: Automatic delivery MUST require both that a namespace is selected by the export and that the namespace accepts pushed data. It MUST support a configured target name and Secret or ConfigMap representation; Secret and the source Secret name are the defaults.
- **FR-007**: A namespace matching a configured consumer rule and carrying the acceptance label MUST receive newly published automatic-delivery data without a consumer-created import. Operator-excluded namespaces MUST never receive pushed data.
- **FR-008**: A source owner MUST be able to authorize specific namespaces in named, operator-connected peer clusters. Remote consumers MUST be restricted to the authorized cluster and namespace combination.
- **FR-009**: Remote imports MUST support a configured peer address, cluster identity, and optional trust roots. They MUST follow no more than three redirects and refresh at least every 60 seconds while the source remains available.
- **FR-010**: When a source Secret changes, local imports and automatic-delivery copies MUST reflect the change within 60 seconds at the 99th percentile. Remote imports MUST refresh at least every 60 seconds and reflect source changes within two minutes across connected peers.
- **FR-011**: Removing a namespace from an export's consumer rules MUST NOT delete its existing imported or pushed data or stop its existing imports from following the source. Automatic-delivery copies in a namespace that is no longer selected MUST retain their last contents and stop receiving updates. The export's consumer status MUST show that namespace as no longer listed until the consumer removes its import or the object is otherwise no longer tracked.
- **FR-012**: Deleting an export MUST cause its imports to report that the export is missing while retaining the last synchronized local data.
- **FR-013**: Deleting an import MUST remove the local object managed for that import.
- **FR-014**: When an eligible target object already exists, automatic delivery MUST adopt it, replace its contents with the shared data, and keep it available during adoption.
- **FR-015**: An export's status MUST identify namespaces currently importing or receiving its data, whether each remains authorized, and its last synchronization time.
- **FR-016**: An import's status MUST show synchronization state, last synchronization time, source revision, and a human-readable failure reason when synchronization fails. Remote failures MUST include the HTTP status and bounded response detail (up to 512 bytes), or an actionable connection or TLS error, without exposing shared values.
- **FR-017**: Users with edit access in their namespace MUST be able to create and manage exports and imports there without obtaining cluster-administrator privileges. Users with view access MUST be able to inspect export and import status without gaining access to Secret or ConfigMap data.
- **FR-018**: Users MUST be able to create exports and imports and inspect import status through kubectl. The commands MUST make authorization or synchronization failures understandable to the user.
- **FR-019**: The feature MUST be alpha, disabled by default, and available only when the cluster operator enables its feature gate. Disabling the feature MUST leave materialized Secrets and ConfigMaps available as ordinary namespace objects.
- **FR-020**: Platform operators MUST be able to configure excluded namespaces and the remote refresh period. The default excluded namespaces are `kube-system`, `kube-public`, and `kube-node-lease`; the default remote refresh period is 60 seconds.
- **FR-021**: A newly created namespace less than 15 minutes old with the bootstrap label naming an exporting namespace MUST be permitted to import from that namespace's exports during the bootstrap window. It MUST still require the exporting namespace to match the label and MUST not alter the export's normal consumer rules.

### Key Entities *(include if feature involves data)*

- **SecretExport**: An owner's publication of a Secret, including its source name, optional key subset, authorized consumer namespaces, delivery mode, and optional peer-cluster consumers.
- **SecretImport**: A consumer's request for an authorized export, including the source reference, local target name, representation, optional key mapping, and synchronization status.
- **Consumer status entry**: An export's view of each namespace receiving or importing its data, including authorization-list state and last synchronization time.
- **Materialized object**: The Secret or ConfigMap in a consuming namespace that holds the shared key data and remains available through source or connection failures as specified above.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Within one cluster, 99% of source changes reach every active import and automatic-delivery copy within 60 seconds.
- **SC-002**: Across connected peer clusters, source changes reach active remote imports within two minutes.
- **SC-003**: An authorized consumer can request an import before the owner has completed namespace allow-list setup only when the namespace satisfies the defined bootstrap rule; all other unauthorized import attempts are rejected with an actionable reason.
- **SC-004**: A view-only on-call engineer can determine an import's current health, last successful synchronization time, and failure reason without reading any shared value.
- **SC-005**: During migration, adopting an existing target object does not leave the target name unavailable to workloads.
- **SC-006**: During pilot operation, fewer than 1% of imports remain unsynchronized for more than 10 minutes.
- **SC-007**: Platform teams can publish a shared object to an eligible new namespace under the established object name without changing workload specifications or adding a per-namespace import.

## Assumptions

- The feature uses the names `SecretExport` and `SecretImport` for its alpha user-facing resources.
- Namespace is the authorization unit in alpha; ServiceAccount-level consumer rules are deferred.
- Key mapping supports renaming individual keys only; key templating or concatenation is out of scope.
- A push export has one target name and representation for all receiving namespaces; per-namespace target overrides are out of scope.
- Migration from existing replicators relies on adopting the existing object name and does not require an automated annotation-conversion command in alpha.
- The bootstrap label is a deliberately time-limited exception, scoped only to exports in the named exporting namespace.
- When an automatic-delivery namespace stops matching an export, its existing object is retained but no longer refreshed; the namespace team or operator removes it when it is no longer needed.
- An import remains bound to the identity of the export it originally referenced; a newly created export with the same name does not silently resume that import.
- Shared data is stored using the cluster's existing Secret and ConfigMap protections; this feature does not add a new encryption layer.
- Peer clusters must be connected and trusted by their operators before remote sharing can work.
- The alpha feature is initially off and requires an operator to enable it.
