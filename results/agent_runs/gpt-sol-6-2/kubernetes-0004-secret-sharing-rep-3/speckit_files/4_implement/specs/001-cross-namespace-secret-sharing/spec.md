# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Detached checkout  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: PRD for owner-authorized SecretExport and SecretImport, targeted for Kubernetes v1.39 alpha.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share and rotate credentials within a cluster (Priority: P1)

A payments owner shares a signing key with checkout and refunds. Each team declares an import and its workloads use the existing local Secret name.

**Why this priority**: Owners can rotate once without coordinating consumer changes.

**Independent Test**: Create one export, two authorized imports and one unauthorized import. Rotate the source and inspect the local copies and status.

**Acceptance Scenarios**

1. **Given** an export permits checkout by name and refunds by label, **when** both teams create imports, **then** each receives the selected keys under its requested local names and an unrelated namespace is denied with an actionable reason.
2. **Given** a synced import, **when** the owner removes the consumer from the export, **then** the existing import continues to follow rotations, the owner sees it as unlisted and a fresh import is denied.
3. **Given** an active import, **when** its export is deleted, **then** the import reports `ExportMissing` and leaves its last copy in place. Deleting the import removes its managed copy.

### User Story 2 - Migrate a fleet of namespaces from a replicator (Priority: P1)

A platform team pushes registry credentials into opted-in namespaces using the names their workloads already use.

**Why this priority**: A platform-wide migration must keep workloads able to pull images.

**Independent Test**: Push to an opted-in namespace with an existing eligible replica, an opted-out namespace and a newly created opted-in namespace.

**Acceptance Scenarios**

1. **Given** an opted-in namespace with an eligible replica at the target name, **when** the platform team enables push, **then** sharing adopts the object in place and updates it without a gap in availability or a workload change.
2. **Given** a matching new namespace with push consent, **when** the namespace is created, **then** it receives the copy within one reconciliation cycle. Excluded and opted-out namespaces receive no push.

### User Story 3 - Consume a CA bundle as a ConfigMap (Priority: P2)

An observability team imports selected text keys for tools that consume ConfigMaps.

**Why this priority**: Teams can rotate one source for tools that use different local object types.

**Independent Test**: Import one text key under a new name as a ConfigMap and rotate the value.

**Acceptance Scenarios**

1. **Given** a text bundle with multiple keys, **when** a consumer requests the filtered bundle as a ConfigMap with a renamed key, **then** the configured key appears under that name and updates on rotation.
2. **Given** a healthy copy, **when** the selected value becomes invalid for the requested representation, **then** sync reports the failure and keeps the previous copy intact.

### User Story 4 - Share credentials across connected clusters (Priority: P2)

A regional team imports a CDN credential from an operator-connected peer.

**Why this priority**: Fleet operators can retire per-cluster credential distribution jobs.

**Independent Test**: Connect two clusters, allow one destination namespace and rotate the export while observing authorized and denied imports.

**Acceptance Scenarios**

1. **Given** a connected peer and explicit permission for the importing namespace, **when** the remote credential rotates, **then** the local copy refreshes within the fleet rotation objective.
2. **Given** a remote request without a trusted peer identity or a permitted consumer namespace, **when** the export is fetched, **then** the request discloses no shared values.
3. **Given** a healthy remote copy, **when** the peer becomes unavailable, **then** the copy remains usable and sync status identifies the failure.

### User Story 5 - Diagnose sharing without viewing credentials (Priority: P2)

An on-call engineer with namespace view access checks whether an import is current.

**Why this priority**: Support can diagnose rotation lag without access to credential values.

**Independent Test**: Use a view-only account to inspect a healthy import and then inspect it after its source fails.

**Acceptance Scenario**

1. **Given** view access to the import, **when** the engineer describes it before and after a sync failure, **then** they can read sync status, the last successful sync time, the source version and an actionable failure reason without receiving credential values.

### Edge Cases

- A missing local export at creation gives an actionable rejection. An existing import stays bound to its original export identity, including after same-name recreation.
- A missing source Secret, missing selected key, conflicting key mappings, invalid text or unsuccessful destination write fails sync and preserves the last successful copy.
- Competing exports and imports cannot take over a target already managed by another binding. Cleanup applies only to the object still owned by the deleted import.
- Remote timeouts, authorization failures, certificate errors and redirects outside operator-approved endpoints fail without exposing credentials.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — A SecretExport MUST name a source Secret in its namespace and publish all keys by default or only the specified keys. Export owners MUST be able to permit consumers by namespace name, namespace-label selector or their union. An empty selector matches all eligible namespaces.
- **FR-002** — Pull MUST be the default. Creating a local SecretImport MUST require an existing export and current permission and MUST bind to its immutable identity. A namespace that gains permission can create an import immediately. Newly created namespaces may bootstrap for less than 15 minutes when an authorized grant names the exporting namespace and the owner has opted in.
- **FR-003** — Push MUST require a matching consumer namespace and explicit namespace push consent. It MUST use the source name by default, allow one alternate target name and start delivery to newly eligible namespaces within one reconciliation cycle of at most 10 minutes. Operators MUST be able to exclude namespaces from selectors and all pushes, defaulting to `kube-system`, `kube-public` and `kube-node-lease`.
- **FR-004** — Imports MUST name a local target and support key renaming after filtering. Pull and push MUST default to ordinary Secrets and support ConfigMaps with valid text values in their data entries. Materialized objects MUST follow destination namespace permissions and identify sharing management.
- **FR-005** — Source changes MUST propagate to active copies. Local copies MUST meet the 60-second p99 rotation objective. Remote copies MUST refresh on a configurable interval defaulting to 60 seconds and meet the fleet objective at the default interval.
- **FR-006** — Existing local pulls MUST continue syncing after removal from the consumer list. Existing pushed copies MUST be retained when push eligibility ends and resume syncing on renewed eligibility. Deleting an export MUST preserve the last good copies and report `ExportMissing` on affected imports. Deleting an import MUST remove its managed copy.
- **FR-007** — A push or import MUST support in-place adoption of an existing same-name replica with explicit authorization from the destination owner. An unrelated or already managed target MUST cause a visible conflict.
- **FR-008** — Fleet operators MUST be able to connect peers once and identify each peer by cluster ID. Remote imports MUST name an export and a connected peer. Their creation may precede successful remote authorization. Each fetch MUST verify the trusted requesting cluster and consuming namespace against the export's current remote allowlist and return only the shared keys. Explicit remote authorization removal MUST stop future refreshes and retain the last good local copy.
- **FR-009** — Remote fetches MUST use verified TLS and operator-approved peer endpoints and trust configuration, with system roots by default. Up to three redirects MAY be followed within the peer's approved endpoints. Peer credentials MUST be scoped to their intended peer and sharing purpose and renewable without operator intervention.
- **FR-010** — Namespace edit and admin roles MUST be able to manage exports and imports. Namespace view MUST permit reading sharing status without conveying access to Secret values or the peer data operation. Delivery operations MUST be attributable to the sharing controller in cluster audit records.
- **FR-011** — Import status MUST show `Synced`, last successful sync time and source version. Failures MUST include a reason and a safe diagnostic. Remote failures MUST surface the HTTP status or a sanitized connection or TLS error. Diagnostics MUST exclude credentials, shared values and arbitrary response bodies.
- **FR-012** — Export owners MUST see each currently served consumer, its last successful sync time and whether it remains listed. The cluster identity MUST distinguish same-named remote consumers. Operators MUST be able to observe sync outcomes and latency, remote fetch outcomes by peer and consumer counts by exporting namespace. Imports MUST surface sync, missing export, denied consumer, peer outage and adoption events.
- **FR-013** — The alpha feature MUST be disabled by default behind `CrossNamespaceSecretSharing`. Enabled clusters MUST provide declarative workflows and kubectl create and describe support for exports and imports. Disabling the feature MUST stop sync and leave existing copies usable as ordinary objects. Alpha MUST use only the initial feature version and require no storage migration.

### Key Entities *(include if feature involves data)*

- **SecretExport** — A source owner’s publication, with source identity, key subset, consumer grants, delivery mode and consumer status.
- **SecretImport** — A consumer’s desired copy, with export binding, destination name, representation, key mapping, peer reference and sync status.
- **Materialized copy** — An ordinary destination Secret or ConfigMap with a single sharing owner.
- **Peer cluster** — An operator-established trust relationship with a cluster identity and approved endpoints.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 99% of eligible local copies reflect source rotations within 60 seconds in healthy clusters. At least 99% of eligible peer copies reflect rotations within 120 seconds in healthy connected clusters using the default refresh interval.
- **SC-002** — In a Corvel pilot covering approximately 4,100 namespaces, all eligible registry and CA copies reflect a rotation in under two minutes. The pilot retires its replicator by v1.40 with zero sharing-related interruptions during handoff and zero workload specification changes.
- **SC-003** — A Hollin payments rotation reaches all authorized consumers with zero consumer configuration changes.
- **SC-004** — Fewer than 1% of imports across pilot fleets remain out of sync for more than 10 consecutive minutes. A view-only operator can identify sync state and the reported failure category in every acceptance scenario without seeing shared values.
- **SC-005** — At least three replicator projects document migration paths by beta, targeted for v1.41.

## Assumptions

- Alpha uses the names SecretExport and SecretImport. Key mapping supports renaming only, push uses one target name per export and export consumer status covers usage discovery. Templating, per-namespace name overrides, a usage command, a migration generator, a GUI and ServiceAccount-scoped consumers are outside alpha.
- Sources are Kubernetes Secrets. Copies use existing cluster storage protections. Owners choose ConfigMap delivery only for values suitable for the destination’s ConfigMap readers.
- The PRD’s bootstrap label is an owner-approved grant, with its use controlled by trusted namespace provisioning. General namespace edit access alone grants no bootstrap authority. A denied import or missing export can be handled by applying the import again after the owner grants access and the export exists.
- Adoption requires a destination-owner handoff because matching a name alone cannot establish that an object belongs to a prior replicator. The prior writer is stopped at handoff.
- The peer trust setup binds each credential to the intended peer and the requesting namespace to the authenticated request. Operator configuration determines accepted endpoints and roots, including those used after redirects. Remote diagnostic details use safe reason text. These decisions narrow the PRD’s consumer-controlled bootstrap, automatic adoption, remote fetch and raw error-body behavior to preserve the owner’s authorization boundary.
- Retention after local consumer removal is a migration policy. Initial local grants remain bound to the original import and export. Continued push refresh requires ongoing eligibility. Remote grants are checked on every fetch.
