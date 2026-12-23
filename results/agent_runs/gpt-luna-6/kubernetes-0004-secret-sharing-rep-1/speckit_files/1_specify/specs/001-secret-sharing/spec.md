# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Not assigned

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a Secret with approved namespaces (Priority: P1)

An owning team publishes a Secret and chooses the namespaces that may receive it. A consuming team creates an import and gets a current copy in its own namespace, under the name its workloads already use. The owner can rotate the source without asking consumers to edit their workloads or repositories.

**Why this priority**: This is the core replacement for manual copying and third-party replication. It gives source owners control while enabling consumers to manage their own workloads.

**Independent Test**: Publish a Secret for one allowed namespace, import it there, and verify that the target has the selected data and follows source updates. Verify that an unlisted namespace cannot import it.

**Acceptance Scenarios**:

1. **Given** an export that allows a namespace, **When** a team in that namespace creates an import, **Then** a local copy appears with the requested name and representation.
2. **Given** an export that does not allow a namespace, **When** a team there attempts to import it, **Then** the request is rejected with an actionable explanation.
3. **Given** an import that has synchronized, **When** the source Secret changes, **Then** the imported copy reflects the change within 60 seconds for at least 99% of changes in a single cluster.
4. **Given** an export limited to selected keys, **When** a namespace imports it, **Then** only those keys are available, with any requested key renames applied.
5. **Given** a newly created namespace carrying a bootstrap label naming the exporting namespace, **When** it imports during its first 15 minutes, **Then** the import is eligible before ordinary consumer-list setup; after that window, the bootstrap exception no longer applies.

---

### User Story 2 - Distribute standard credentials and migrate existing copies (Priority: P2)

A platform team publishes standard material, such as registry credentials or a CA bundle, to opted-in namespaces. It can use the same local name as existing copies so workloads need no changes. Existing matching objects can be adopted and updated in place, and new eligible namespaces receive the material automatically.

**Why this priority**: Platform-wide copies are a high-volume use case and the main path for replacing replicator controllers without disrupting running workloads.

**Independent Test**: Publish a push distribution, enable acceptance in a namespace, and verify the target appears there. Repeat with a pre-existing target and with a newly eligible namespace; verify the object is updated in place and remains available throughout.

**Acceptance Scenarios**:

1. **Given** a push export and an allowed namespace marked to accept pushed material, **When** the export is reconciled, **Then** the selected data appears under the configured target name.
2. **Given** a matching target already exists, **When** it is adopted, **Then** its contents are replaced by the published contents without deleting the object first.
3. **Given** a namespace becomes eligible for a push export, **When** the next synchronization occurs, **Then** it receives the target without a consumer creating an import.
4. **Given** a namespace is excluded by operator policy, **When** it matches a broad consumer selection, **Then** it does not receive pushed data.

---

### User Story 3 - Import from a connected peer cluster (Priority: P3)

A team imports a Secret published by an approved peer cluster. The peer's operator establishes the cluster connection, while the export owner chooses the permitted remote namespaces. The consuming team can use the imported value locally and diagnose connection or authorization failures from import status.

**Why this priority**: Fleet sharing removes separate CI copy jobs for organizations operating connected regional clusters, while building on the same owner-controlled sharing model.

**Independent Test**: Connect two clusters, publish an export for one remote namespace, and import it there. Verify the local copy updates and that a namespace or cluster absent from the export's remote-consumer list is denied.

**Acceptance Scenarios**:

1. **Given** a connected peer and a remote namespace allowed by the export, **When** that namespace imports the export, **Then** its local copy is synchronized.
2. **Given** an import from a connected peer, **When** the source changes, **Then** the remote copy reflects the change within two minutes for at least 99% of changes.
3. **Given** an unavailable peer or a rejected request, **When** synchronization fails, **Then** the consumer can see a useful failure reason and the last successful synchronization time without access to the shared value.

---

### User Story 4 - Check health and consume shared data in supported forms (Priority: P2)

An on-call engineer checks import health without Secret read access. A consumer can receive shared keys as either a Secret or a ConfigMap, allowing tools that only consume ConfigMaps to use team-owned CA bundles and similar data.

**Why this priority**: Safe diagnosis and support for common ConfigMap-only consumers make the feature usable during incidents and avoid maintaining a second copy of shared configuration.

**Independent Test**: Inspect healthy and failing imports using a read-only account and verify that status gives the synchronization time and reason without exposing data. Import the same allowed keys as a ConfigMap and verify they are available as ConfigMap data.

**Acceptance Scenarios**:

1. **Given** an import is current, **When** a view-authorized engineer inspects it, **Then** they see that it is synchronized and when it last synced, but cannot read the Secret or ConfigMap contents through import status.
2. **Given** an import cannot synchronize, **When** an authorized engineer inspects it, **Then** its status identifies the failure in human-readable terms.
3. **Given** an import requests ConfigMap representation, **When** synchronization succeeds, **Then** its selected and renamed keys appear as ConfigMap data entries.
4. **Given** an operator reviews aggregate sharing health, **When** they inspect operational signals and audit records, **Then** they can identify synchronization outcomes, latency, remote failures, consumer counts, and the identity responsible for target writes without those signals exposing shared values.

### Edge Cases

- An export is deleted after an import synchronizes: the import reports that its export is missing and retains the last synchronized target data.
- A consumer is removed from the export's allowed list: existing imports keep following the export and keep their data; export status marks the consumer as no longer listed so the owner can follow up.
- An import is deleted: the target object created and managed for that import is deleted.
- A namespace selector matches every namespace: operator-excluded namespaces still do not match and never receive pushed data.
- A namespace is being created alongside its import: for up to 15 minutes, a namespace carrying the designated bootstrap label for the exporting namespace may import from that namespace before the owner adds it to the ordinary consumer list.
- A remote endpoint redirects a request: the importer follows no more than three redirects; further redirects or other remote failures are reported as synchronization failures.
- A pre-existing target has a different kind from the requested representation: the import reports a conflict and does not replace an object of another kind. This behavior is an assumption because the PRD does not specify cross-kind adoption.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An owning namespace MUST be able to publish one of its Secrets for sharing and optionally limit which Secret keys are shared. If no key subset is specified, all keys are shared.
- **FR-002**: The Secret owner MUST control eligible consumer namespaces through explicit namespace names, namespace labels, or both. An empty label selector matches all namespaces except those excluded by operator policy.
- **FR-003**: The feature MUST support pull distribution, where an eligible consumer requests a local copy, and push distribution, where eligible namespaces receive a copy automatically.
- **FR-004**: A namespace MUST receive pushed data only when it both meets the export's consumer rules and is marked to accept pushed data. Operator-excluded namespaces MUST never receive pushed data.
- **FR-005**: An export MUST be able to authorize named namespaces in specified connected peer clusters independently of its local consumer list.
- **FR-006**: A local import MUST identify an export and a local target name. The consumer MUST be admitted only when the export allows its namespace or the bounded namespace-bootstrap rule applies.
- **FR-007**: Once an import is associated with an export, it MUST remain associated with that specific export identity if an export with the same name is later recreated. Consumers MUST NOT be able to change that association after creation.
- **FR-008**: An import MUST support Secret or ConfigMap representation, defaulting to Secret, and MUST optionally rename selected keys. Key mapping in this release is limited to renaming; it does not combine, template, or transform values.
- **FR-009**: A push export MUST support Secret or ConfigMap representation and a configurable target name, defaulting to the source Secret name.
- **FR-010**: Authorized imports from connected peers MUST be limited to the peer cluster and namespaces named by the export owner. Remote imports MUST support a configured peer address and optional trust roots.
- **FR-011**: Changes to a source Secret MUST be reflected in local imports and pushed copies within 60 seconds at the 99th percentile. Remote imports MUST refresh at least once every 60 seconds and reflect changes within two minutes at the 99th percentile.
- **FR-012**: When a consumer is removed from an export's consumer rules, existing imports MUST retain their data and continue to follow the export. Export status MUST identify that consumer as no longer listed.
- **FR-013**: When an export is deleted, its imports MUST report the missing export and retain their last synchronized data.
- **FR-014**: When an import is deleted, the target object managed for that import MUST also be deleted.
- **FR-015**: The system MUST be able to adopt a pre-existing target of the requested kind by updating it in place with shared data and thereafter maintaining it. It MUST report a conflict instead of replacing a target of a different kind.
- **FR-016**: Export status MUST identify namespaces currently importing or receiving the export, when they last synchronized, and whether each remains eligible under the export's consumer rules.
- **FR-017**: Import status MUST show synchronization health, last successful synchronization time, and a useful failure reason and message. Status MUST NOT reveal Secret or ConfigMap values.
- **FR-018**: Users with namespace edit permissions MUST be able to manage exports and imports in that namespace. Users with view permissions MUST be able to inspect export and import status without gaining access to shared values.
- **FR-019**: The feature MUST provide command-line support to create exports and imports and to inspect import status.
- **FR-020**: The feature MUST be disabled by default in its alpha release and require explicit operator enablement. Disabling it MUST stop further synchronization while leaving materialized target objects intact.
- **FR-021**: A namespace created within the last 15 minutes and carrying the designated bootstrap label naming an exporting namespace MUST be eligible to import from that namespace's exports before it is added to ordinary consumer rules. The exception MUST expire after 15 minutes and MUST NOT change the namespace's ordinary eligibility after that window.
- **FR-022**: Operators MUST be able to review aggregate synchronization outcomes and latency, remote fetch outcomes, and consumer counts without access to shared values.
- **FR-023**: Writes that the system makes to consumer targets MUST be attributable to the system identity in the cluster's standard audit records.

### Key Entities *(include if feature involves data)*

- **SecretExport**: An owner's declaration of a source Secret, the keys to share, eligible local and remote namespaces, distribution mode, and target representation and name where applicable.
- **SecretImport**: A consumer's request to materialize an authorized export in its own namespace, including its target name, representation, and optional key renaming.
- **Consumer namespace**: A namespace authorized by an export's explicit list, label selection, or bounded bootstrap rule; for push distribution it must also accept pushed data.
- **Materialized target**: The Secret or ConfigMap in the consumer namespace that holds the shared keys and follows the export while the import remains.
- **Synchronization status**: User-visible health, last synchronization time, consumer eligibility, and a reason for failures, excluding the shared values.
- **Connected peer cluster**: A cluster configured by its operator to authenticate to and receive sharing requests from another cluster.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 99% of source changes are reflected in local consumer copies within 60 seconds and in connected peer copies within two minutes.
- **SC-002**: Teams can replace a copied Secret with a same-name shared target without changing workload references or experiencing a period when the target is absent.
- **SC-003**: A view-authorized on-call engineer can distinguish a current import from a failed or stale import and identify the reported reason without reading shared values.
- **SC-004**: Fewer than 1% of pilot imports remain outside the synchronized state for more than 10 minutes.
- **SC-005**: At least three existing Secret replication projects document a migration path by the beta release, and the Corvel pilot can retire its existing replicator by v1.40.

## Assumptions

- The alpha scope uses the names `SecretExport` and `SecretImport`; the PRD's naming review favors these over `SecretReference`.
- A namespace can consume only the keys selected by the export, with optional one-to-one key renaming. Value templating and transformation are outside this release.
- Per-namespace push target-name overrides and a replicator-annotation migration command are stretch requests and are outside the alpha scope.
- Importing from another cluster requires the cluster operators to establish a trusted connection first; end users cannot create a peer trust relationship through an import.
- Bootstrap eligibility is a temporary convenience for GitOps creation order. It does not permanently add the namespace to the export's consumer rules.
- A namespace excluded by operator settings is never selected by a broad consumer selector and never receives pushed data.
- A target of the wrong kind is left untouched and reported as a conflict; this fills a lifecycle detail not defined in the PRD.
- The materialized Secret or ConfigMap uses the cluster's existing storage and access protections; the feature does not add a separate encryption scheme.
- The feature's initial release is alpha and opt-in, as described in the PRD.
