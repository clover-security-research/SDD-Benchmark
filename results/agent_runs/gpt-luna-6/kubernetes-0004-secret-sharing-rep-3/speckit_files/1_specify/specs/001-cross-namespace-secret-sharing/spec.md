# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `not-created (no branch hook configured)`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner shares a Secret with approved namespaces (Priority: P1)

A Secret owner publishes all or selected keys and names the namespaces that may consume them. A consuming team declares an import and receives a local copy under the requested name and representation. The owner remains in control of who can start importing.

**Why this priority**: This is the core replacement for manual copies and third-party replicators. It provides value within one cluster and supports the common service credential use case.

**Independent Test**: Publish a Secret for one approved namespace, import it there, and verify the selected data is available locally. Try importing from an unapproved namespace and verify that it receives a clear denial.

**Acceptance Scenarios**:

1. **Given** an export names a consumer namespace, **When** an authorized user there creates an import, **Then** the requested local object is created with the selected keys and requested key names.
2. **Given** an export limits the shared keys, **When** a consumer imports it, **Then** keys outside that selection are not present in the local object.
3. **Given** a namespace is not an eligible consumer, **When** a user there creates an import, **Then** the import is rejected with a reason that identifies the authorization problem and no shared data is created.
4. **Given** the export's source Secret changes, **When** the change is processed, **Then** each active import receives the updated data without requiring a consumer change.
5. **Given** a consumer requests a ConfigMap representation, **When** the import synchronizes, **Then** the shared values are available as ConfigMap data entries.
6. **Given** a namespace is less than 15 minutes old and identifies the exporting namespace for bootstrap, **When** it creates an import before being added to the owner's consumer policy, **Then** the import is accepted during that window; a later new import is denied unless the owner has added the namespace.
7. **Given** an owner removes a namespace from the current consumer policy, **When** the existing import is inspected, **Then** it continues to receive updates and the owner can see it marked as no longer listed.
8. **Given** an export is deleted or an import is deleted, **When** the relevant object is reconciled, **Then** existing imported data is retained for export deletion, while import deletion removes only the local object managed for that import.

---

### User Story 2 - Platform team distributes standard material automatically (Priority: P2)

A platform team publishes registry credentials or CA material for namespaces that match its consumer policy and have opted in to receiving pushed material. New matching namespaces receive the material under a stable local name, so workloads can keep using their existing references.

**Why this priority**: This removes repetitive distribution work at fleet scale and supports migration from replicators without requiring workload changes.

**Independent Test**: Configure a push distribution for an eligible namespace, confirm the local object appears under the requested name, then create another eligible namespace and confirm it receives the object. Repeat with an existing target object to confirm migration does not create a period where the object is absent.

**Acceptance Scenarios**:

1. **Given** a namespace matches the export's consumer policy and accepts pushed material, **When** the export is published or updated, **Then** the namespace receives the selected data under the configured name and representation.
2. **Given** a namespace does not accept pushed material or is excluded by operator policy, **When** it otherwise matches a selector, **Then** it does not receive a pushed object.
3. **Given** a matching local Secret or ConfigMap already exists, **When** distribution begins, **Then** it is adopted and updated in place, and is not removed as part of the handoff.
4. **Given** a namespace becomes eligible after an export exists, **When** eligibility is observed, **Then** it receives the pushed material without requiring the export to be recreated.
5. **Given** an owner inspects an export, **When** namespaces have received or imported it, **Then** the owner can see each namespace's last synchronization time and whether it remains listed by current policy.

---

### User Story 3 - Teams share material across connected clusters (Priority: P3)

A consumer imports a Secret from an explicitly connected peer cluster. The source owner identifies which peer cluster and namespaces may consume it, and the consuming team can see when the peer cannot be reached or has denied access.

**Why this priority**: Regional fleets need shared credentials without a separate job that copies values to each cluster. This extends the same owner-controlled workflow across clusters.

**Independent Test**: Configure two connected clusters, allow one remote namespace on an export, and import from it. Confirm an allowed import synchronizes and an unlisted cluster or namespace does not receive data.

**Acceptance Scenarios**:

1. **Given** a peer cluster and namespace are listed for an export, **When** that namespace imports the export, **Then** it receives the same selected data and representation as a local consumer.
2. **Given** a peer cluster or namespace is not listed, **When** it requests the export, **Then** no shared data is returned and the consumer sees an authorization failure.
3. **Given** a peer is temporarily unavailable or rejects the request, **When** a remote import is refreshed, **Then** the last successfully synchronized local data remains available and status reports a useful failure reason.
4. **Given** a peer export changes, **When** remote refresh occurs, **Then** the import receives the updated data within the cross-cluster freshness target.
5. **Given** a peer redirects a request, **When** the import follows the redirect chain, **Then** it follows at most three redirects and reports a clear failure if the peer still cannot be reached.

---

### User Story 4 - On-call checks import health without reading values (Priority: P4)

An on-call engineer with read-only access checks whether an import is current, when it last synchronized, and why it is failing without access to the Secret contents.

**Why this priority**: Faster diagnosis reduces incident time while keeping secret values restricted to the teams that need them.

**Independent Test**: Use a read-only account without Secret access to inspect healthy, missing-export, unauthorized, and unavailable-peer imports. Confirm status provides a useful outcome and never contains shared values.

**Acceptance Scenarios**:

1. **Given** an import synchronized successfully, **When** an on-call engineer inspects it, **Then** they can see its healthy state, last synchronization time, and source revision identifier.
2. **Given** an import cannot synchronize, **When** an on-call engineer inspects it, **Then** they see a stable failure reason and actionable human-readable information without needing Secret read access.
3. **Given** status, events, or operational metrics are inspected, **When** the import contains sensitive values, **Then** those values are not disclosed there.

---

### User Story 5 - Operator enables the alpha feature (Priority: P5)

A cluster operator chooses whether to make the alpha sharing capability available. Once enabled, namespace owners and consumers can create the sharing declarations and inspect their status with familiar command-line workflows.

**Why this priority**: The first release is an opt-in alpha. Operators need a clear control over availability, while teams need a consistent way to manage and inspect sharing.

**Independent Test**: Confirm the feature is unavailable by default, enable it as a cluster operator, and use the command line to create an export and import and inspect import status.

**Acceptance Scenarios**:

1. **Given** the cluster has not enabled the alpha feature, **When** users attempt to use sharing resources, **Then** the sharing capability is unavailable.
2. **Given** the cluster operator enables the alpha feature, **When** an authorized owner or consumer uses the command line to create a sharing declaration or inspect an import, **Then** the operation is available and reports the expected result.

### Edge Cases

- An export exists before a consumer's import is created; the import must still be admitted and synchronized if the namespace is eligible.
- A namespace selector matches no namespaces, matches an excluded namespace, or begins matching a namespace after creation.
- A new namespace may use the documented bootstrap exception only during its first 15 minutes and only for exports from the named owner namespace; normal owner approval is still required after that window.
- The source Secret or export is missing, deleted, or recreated with a different identity. Existing local data is retained and status identifies the missing or changed source; an import bound to a deleted export does not silently bind to a different export with the same name.
- An export's consumer list is reduced. Existing imports continue receiving updates and retain their data, and the owner can identify that the namespace is no longer listed.
- An import is deleted. Only the local object managed for that import is removed; unrelated objects are unaffected.
- A source key selected for sharing is absent, or a key mapping is invalid. The consumer receives a clear synchronization failure and no partial or misleading healthy state.
- A remote endpoint redirects or is unreachable, its credentials or trust configuration are invalid, or it returns a denied or missing-export response. The import retains last known good data and reports a useful failure.
- A matching namespace is excluded from sharing by operator policy even though its labels or explicit name would otherwise make it eligible.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A Secret owner MUST be able to publish a Secret from its own namespace for sharing and optionally restrict sharing to a selected subset of its keys. When no subset is specified, all keys are shared.
- **FR-002**: An owner MUST be able to authorize consumers by explicit namespace names, namespace labels, or both. An empty label selector MUST mean all non-excluded namespaces.
- **FR-003**: A consumer MUST be able to request an owner-authorized export and choose the local object name and key renaming. Key renaming MUST support direct renames only; value templating or key concatenation is outside this release.
- **FR-004**: A consumer MUST be able to receive shared keys as either a Secret or a ConfigMap. A push distribution MUST support the same two local representations.
- **FR-005**: An owner MUST be able to choose pull distribution, where each consumer requests an import, or push distribution, where eligible namespaces receive the material automatically.
- **FR-006**: Push distribution MUST require the receiving namespace to opt in. It MUST honor the export's consumer policy and the operator's excluded-namespace policy.
- **FR-007**: A consumer import MUST be accepted only when the owner has authorized its namespace or a valid documented bootstrap exception applies. A consumer MUST NOT be able to broaden the export's authorized consumer set.
- **FR-008**: The bootstrap exception MUST apply only to a namespace younger than 15 minutes that identifies the exporting namespace, and it MUST expire automatically after that period.
- **FR-009**: An owner MUST be able to authorize named namespaces in specified peer clusters. A consumer MUST be able to request an export from a connected peer cluster, and the peer MUST return data only when both the cluster and consumer namespace are authorized.
- **FR-010**: Remote imports MUST refresh at least once per 60 seconds when the peer is available. Redirects MUST be followed no more than three times for a remote request.
- **FR-011**: A change to the source Secret MUST be reflected in local imports and pushed copies within 60 seconds at the 99th percentile, and in peer-cluster imports within two minutes at the 99th percentile under supported operating conditions.
- **FR-012**: When a namespace becomes eligible for a push export, it MUST receive the current material within one distribution cycle without requiring the export to be recreated.
- **FR-013**: An existing target object with the requested name MUST be adopted and updated in place during migration, preserving the object and its name so existing workloads can continue using it.
- **FR-014**: Removing a namespace from an export's consumer policy MUST NOT remove its existing imported data or stop its import from following the export. The export's consumer view MUST show that namespace as no longer listed.
- **FR-015**: When an export is deleted or unavailable, existing imports MUST retain their last synchronized data and report that the export is missing. A recreated export with a different identity MUST NOT silently take over an existing import.
- **FR-016**: Deleting an import MUST remove only the local object managed for that import.
- **FR-017**: Import status MUST show whether synchronization is healthy, the last successful synchronization time, the source revision, and a useful reason and message for failures.
- **FR-018**: Owners MUST be able to see which namespaces currently import or receive an export, when each last synchronized, and whether each is still authorized by the current consumer policy.
- **FR-019**: Users with read-only access to sharing status MUST be able to diagnose import health without permission to read Secret values. Status, events, and metrics MUST NOT expose shared values.
- **FR-020**: The feature MUST use namespace-level authorization consistent with existing Secret-management permissions: authorized Secret managers can create and manage exports and imports in namespaces where they have the corresponding management rights; consumers cannot grant themselves access to another namespace's export.
- **FR-021**: Failures MUST be reported with clear, actionable reasons, including whether the cause is missing source material, denied access, or peer connectivity. Remote failure details MUST be bounded and MUST NOT include shared secret values.
- **FR-022**: The alpha release MUST be disabled by default and operators MUST be able to exclude designated system namespaces from selectors and push distribution.
- **FR-023**: Users MUST be able to create SecretExports and SecretImports and inspect SecretImport status through the Kubernetes command-line interface.

### Key Entities *(include if feature involves data)*

- **SecretExport**: An owner's sharing offer. It identifies the source Secret, optional key subset, authorized local consumers, optional authorized peer-cluster consumers, and pull or push distribution behavior.
- **SecretImport**: A consuming namespace's request for an authorized export. It identifies the export, local name, chosen representation, optional key renames, and optional peer-cluster source.
- **Shared object**: A Secret or ConfigMap materialized in a consumer namespace. It contains only the authorized keys and is maintained while its import or push distribution remains active.
- **Consumer authorization**: The owner-controlled relationship among an export, namespace, and, for remote sharing, peer cluster that permits data to be received.
- **Synchronization status**: Non-secret information about freshness and outcome, including last successful sync, source revision, and any failure reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a single cluster, 99% of source Secret changes reach all active local imports and pushed copies within 60 seconds.
- **SC-002**: Across connected peer clusters, 99% of source Secret changes reach active remote imports within two minutes when both clusters are available.
- **SC-003**: A platform team can distribute a registry or CA object to 4,100 eligible namespaces without changing workload references or removing a target object during adoption.
- **SC-004**: At least 99% of pilot imports remain out of a non-healthy state for more than 10 minutes.
- **SC-005**: An on-call user with sharing-status read access but no Secret read access can identify an import's health, last synchronization time, and failure reason for every supported failure category.
- **SC-006**: A consumer can add an approved import through its normal declarative workflow without a separate cluster-admin request.

## Assumptions

- The first release is alpha, is disabled by default, and targets namespace-level sharing; ServiceAccount-scoped authorization is outside this release.
- A SecretExport and its source Secret are owned within the same namespace.
- Remote sharing is pull-based in this release; cross-cluster push distribution and per-namespace target-name overrides are not included because the PRD defines no such behavior.
- Connected clusters have an operator-established trust relationship before remote imports are used. Remote consumers are authorized by both peer cluster identity and namespace name.
- If no key subset is provided, all source keys are included; key mapping renames keys without transforming their values.
- Removing a consumer from the current policy is advisory for existing imports: existing consumers retain data and continue receiving rotations until they delete their import.
- Excluded system namespaces are determined by operator policy; the default set is `kube-system`, `kube-public`, and `kube-node-lease`.
- New namespace bootstrap access is a narrow, temporary exception to the normal owner-managed allowlist, matching the PRD's GitOps setup flow.
- The local object is stored and protected according to the consuming cluster's normal Secret or ConfigMap behavior; this feature does not add encryption or replace external secret managers.
- The CLI has creation and inspection support only; a graphical interface and migration-conversion command are outside the committed alpha scope.
