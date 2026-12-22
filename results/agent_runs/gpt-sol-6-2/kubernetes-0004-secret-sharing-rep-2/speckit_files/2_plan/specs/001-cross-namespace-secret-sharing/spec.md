# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Cross-Namespace Secret Sharing PRD for SIG Auth and SIG Apps review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share and rotate credentials with selected teams (Priority: P1)

A payments owner shares a signing key with checkout and refunds. Each consumer declares an import in GitOps and workloads continue using a Secret in their own namespace.

**Why this priority**: Source owners can rotate credentials once while controlling who receives them.

**Independent Test**: Export a subset of a Secret, import it from an eligible namespace, and rotate the source.

**Acceptance Scenarios**:

1. **Given** an export listing checkout and refunds, **when** checkout creates an import, **then** its named local Secret contains the selected keys with the requested renames.
2. **Given** a namespace outside the allowed set, **when** it attempts to import, **then** creation fails with an actionable reason.
3. **Given** a healthy import, **when** the source rotates, **then** the same target receives the new data without consumer changes.
4. **Given** an active import, **when** the owner removes its namespace or it stops matching, **then** the copy remains available, subsequent rotations stop, and the owner sees that the namespace is no longer listed. Restoring eligibility resumes updates for the same export.

### User Story 2 - Distribute and adopt platform material (Priority: P2)

A platform owner delivers registry credentials and CA bundles to opted-in namespaces under established names. Consumers can request a ConfigMap for text-only tooling.

**Why this priority**: Namespace provisioning and migration can reuse existing workload configuration.

**Independent Test**: Push to an opted-in namespace with a pre-existing target, then add another eligible namespace and check both targets.

**Acceptance Scenarios**:

1. **Given** an eligible and opted-in namespace with a target explicitly approved for adoption, **when** sharing takes over, **then** the target retains its identity and name and receives the shared data.
2. **Given** a matching new namespace, **when** it opts in, **then** the target appears within 10 minutes. Unmatched, excluded, and non-opted-in namespaces receive no pushes.
3. **Given** an export containing text keys, **when** a consumer imports them as a ConfigMap or an owner pushes them as one, **then** those keys appear as text entries only with authorization for the requested representation.

### User Story 3 - Share with a trusted peer (Priority: P3)

A fleet operator connects peer clusters once. A regional team imports an approved credential without coordinating each rotation with an operator.

**Why this priority**: Fleet teams can retire manual distribution across regions.

**Independent Test**: Connect two clusters, approve one receiving namespace, and rotate an exported credential.

**Acceptance Scenarios**:

1. **Given** an operator-configured peer and eligible receiving namespace, **when** a remote import is created, **then** it reconciles to a current copy and refreshes on the configured schedule.
2. **Given** an unconfigured endpoint, untrusted redirect, or unauthorized receiving namespace, **when** the import reconciles, **then** it reports an actionable failure and transfers no credentials or shared data to an unauthorized destination.

### User Story 4 - Diagnose sharing without reading values (Priority: P2)

An on-call engineer with view access checks synchronization and freshness from the consuming namespace.

**Why this priority**: Incident triage should work with read-only access to sharing metadata.

**Independent Test**: Describe a healthy import, delete its export, and describe the import again using the view role.

**Acceptance Scenarios**:

1. **Given** a successful sync, **when** a viewer describes the import, **then** they see its condition, last successful sync time, and source version.
2. **Given** a deleted export or failed remote refresh, **when** a viewer describes the import, **then** they see a failure reason and safe diagnostic while the previous copy remains available.
3. **Given** an import with a managed target, **when** its consumer deletes the import, **then** that target is deleted. A replacement or unrelated target is preserved.

### Edge Cases

- Creating a local import before its export exists fails with a retryable, actionable explanation. Deleting and recreating an export under the same name requires a new authorization and binding.
- Missing sources, missing selected keys, duplicate output keys, incompatible target types, and values that cannot be represented as ConfigMap text fail synchronization without partially overwriting a target.
- Losing push eligibility or opt-in stops updates and preserves the last copy. The owner can see that delivery has stopped.
- Multiple imports or exports claiming one target produce a conflict. Copy ownership must be attributable to a specific sharing object.
- Disabling sharing leaves existing copies available and stops synchronization.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Owners with namespace edit access MUST be able to create a `SecretExport` naming a Secret in that namespace and optionally select a subset of keys. The full key set is the default.
- **FR-002** Owners MUST be able to authorize consumers by explicit namespace names, namespace labels, or their union. An omitted selector matches none. An empty selector matches every non-excluded namespace. Operator-configured exclusions default to `kube-system`, `kube-public`, and `kube-node-lease` and apply to selector matching and all pushes.
- **FR-003** Pull MUST be the default. Push MUST deliver to matching namespaces with `sharing.k8s.io/accept-push: "true"`, using one target name per export and defaulting to the source name.
- **FR-004** Namespace editors MUST be able to declare a `SecretImport` with export name and namespace, local target name, and optional key renames. A local import MUST be authorized at creation and bound to the export's immutable identity. An unauthorized or unresolved local reference MUST be rejected with a reason.
- **FR-005** Sharing MUST apply key selection before renaming and default to Secret output. Pull and push MUST support ConfigMap text output only where the source owner authorizes that representation. Local access MUST follow the normal permissions of the selected object type.
- **FR-006** Active, authorized copies MUST follow rotations with no workload configuration changes. Eligibility MUST be checked before materialization and refresh. Loss of eligibility MUST preserve the last copy and stop future data delivery. Export loss MUST surface as `ExportMissing` and preserve the last copy. Import deletion MUST clean up only the target owned by that import.
- **FR-007** Existing targets MUST support an explicitly authorized, in-place handover that preserves name and object identity. A target that has not been authorized for handover or is already managed by another sharing object MUST remain untouched.
- **FR-008** Operators MUST control trusted peer identities and destinations. Owners MUST be able to authorize remote consumers by peer cluster ID and namespace. Remote imports MUST be accepted without a synchronous peer lookup and reconcile only against a configured peer whose identity and trust settings match operator policy. Requests MUST convey a receiving namespace bound to the authenticated peer's authority. The source MUST verify that identity and the current export permissions on every fetch. Peer data access MUST be restricted to authorized peers. Redirects are limited to three and each hop must be explicitly trusted for the same peer before credentials are sent.
- **FR-009** Remote imports MUST refresh on an operator-configurable interval, defaulting to 60 seconds. Peer authentication, lookup, and transport failures MUST retain existing data and surface a sanitized diagnostic category and status where available.
- **FR-010** Exports MUST show active and previously materialized consumers still associated with them, their most recent successful sync, and whether each is currently authorized. Peer entries MUST identify the receiving cluster when delivery state is known. Imports MUST expose `Synced`, last successful sync time, source version, and actionable reasons and messages.
- **FR-011** Namespace views MUST include sharing objects and status without requiring Secret read access. Status, events, logs, and metrics MUST exclude shared values and credentials. Operators MUST be able to observe synchronization counts and latency, remote outcomes by configured peer and response code, and consumer counts by export namespace. Import events MUST distinguish successful sync, missing export, ineligible consumer, remote failure, and adoption. Audit records MUST identify the system identity responsible for copy writes.
- **FR-012** The CLI MUST support creating exports and imports and describing their status. Standard declarative workflows MUST also work.
- **FR-013** Alpha MUST be opt-in via `CrossNamespaceSecretSharing` and default off in the API server and controller manager. With sharing enabled, reconciliation runs by default and operators can disable it. Turning off sharing MUST leave materialized objects in place and require no storage migration.

### Key Entities *(include if feature involves data)*

- **SecretExport** — Source-owned sharing declaration containing the source name, key selection, eligible recipients, distribution mode, and consumer status.
- **SecretImport** — Consumer-owned declaration identifying the source export, local target, representation, key renames, and synchronization status.
- **Materialized copy** — Namespace-local Secret or ConfigMap with identifiable sharing ownership and ordinary namespace access controls.
- **Trusted peer** — Operator-established cluster identity and destinations for authorized remote delivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** In healthy conditions, 99% of authorized local copies reflect a rotation within 60 seconds. Authorized peer copies reflect a rotation within 120 seconds at the default refresh interval.
- **SC-002** In the Corvel pilot covering roughly 4,100 namespaces across 140 clusters, all eligible registry and CA copies reflect a rotation in under two minutes. The pilot targets retiring the incumbent replicator by v1.40.
- **SC-003** The Hollin payments pilot completes a rotation with zero consumer pull requests, and adoption preserves every migrated target's name and identity without a missing-target interval.
- **SC-004** Fewer than 1% of imports across pilot fleets remain unsynchronized for more than 10 consecutive minutes.
- **SC-005** A view-only on-call engineer can identify the sync state, last successful sync and failure category in every healthy and failing acceptance case without accessing shared values.
- **SC-006** At least three replicator projects document migration paths by beta.

## Assumptions

- The alpha targets v1.39 with the v1alpha1 sharing API. Beta targets v1.41. Existing cluster storage protections and Secret types apply to copied Secrets.
- Alpha uses `SecretImport`, one-to-one key renames, consumer status for usage discovery, and one push target name per export. Templating, a separate usage command, per-namespace push overrides, ServiceAccount-scoped sharing, a UI, external secret-manager sources, new encryption, and automated reflector conversion are out of alpha scope.
- To preserve owner control, first-time GitOps imports retry after explicit owner approval. Namespace age and a consumer-controlled bootstrap label grant no access. Removing eligibility stops rotation while retaining already delivered data.
- Remote imports use operator-established destination trust and credentials scoped to the authorized peer. Import-supplied endpoint and trust inputs cannot expand that policy. Diagnostics use controlled messages instead of forwarding remote response bodies.
- The destination owner explicitly approves adoption, and the old replicator relinquishes writes at handover. Source owners approve ConfigMap delivery because namespace readers may have broader access to ConfigMaps.
- Timeliness targets assume healthy clusters and reachable peers. Consumer status for peer copies reflects observed successful delivery and subsequent eligibility, with no freshness guarantee during a partition.
