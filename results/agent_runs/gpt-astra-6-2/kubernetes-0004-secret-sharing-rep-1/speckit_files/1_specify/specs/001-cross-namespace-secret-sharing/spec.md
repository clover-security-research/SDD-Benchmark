# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Detached checkout, no feature branch created  
**Created**: 2026-12-24  
**Status**: Draft for SIG Auth and SIG Apps review  
**Input**: Cross-Namespace Secret Sharing PRD for the v1.39 alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share and rotate a team credential (Priority: P1)

Payments publishes a signing key to checkout and refunds. Each team declares an import alongside its workload and keeps its existing local Secret name.

**Why this priority**: This removes hand copying while giving payments control over who can establish a subscription.

**Independent Test**: Publish two of three source keys, rename one in checkout, then rotate the source. Inspect the local object and the owner's consumer list.

**Acceptance Scenarios**:

1. **Given** checkout is listed, **when** checkout imports, **then** only the two selected keys appear under their requested names, and the export records checkout's last successful sync.
2. **Given** a third namespace lacks an owner grant, **when** it requests the same export, **then** creation fails with an actionable reason and no copy appears.
3. **Given** payments removes checkout after initial sync, **when** payments rotates, **then** checkout's existing import still updates and shows as unlisted to payments. A new checkout import is denied.
4. **Given** payments deletes the export, **when** checkout checks its import, **then** it sees ExportMissing and retains its last copy. Deleting the import then removes its managed target.

### User Story 2 - Replace a registry credential replicator (Priority: P1)

Platform operators publish the registry credential to opted-in namespaces, including namespaces created after publication.

**Why this priority**: Thousands of workloads already use a fixed pull Secret name. Losing that name even briefly can interrupt image pulls.

**Independent Test**: Start with a former replicator's pull Secret, switch writers and rotate while an unchanged workload pulls images.

**Acceptance Scenarios**:

1. **Given** an eligible namespace accepts pushes, **when** the export targets the existing pull Secret, **then** adoption updates it in place, preserves its identity and reports Adopted.
2. **Given** a matching namespace joins later, **when** it accepts pushes, **then** it receives the credential within one ten-minute resync. An excluded namespace receives no push even if explicitly named.

### User Story 3 - Consume a CA bundle as a ConfigMap (Priority: P2)

Observability needs a team-owned public CA bundle under the key its collector reads.

**Why this priority**: It eliminates the separately maintained ConfigMap copy.

**Independent Test**: Publish only the CA certificate from a multi-key Secret and read the destination with the collector's ordinary ConfigMap permissions.

**Acceptance Scenarios**:

1. **Given** an owner permits publication of the selected CA key as a ConfigMap, **when** a consumer requests that representation, **then** the ConfigMap contains the mapped text entry and no sibling source keys.
2. **Given** the owner permits only Secret delivery, **when** a consumer requests a ConfigMap, **then** the request cannot publish the values under ConfigMap read permissions.

### User Story 4 - Import from a connected cluster (Priority: P2)

A regional team subscribes to an edge credential after fleet operators connect the two clusters.

**Why this priority**: Regional teams can rotate centrally without a fleet-wide copying job.

**Independent Test**: Connect two clusters, grant one remote namespace, import from both an allowed and an unlisted namespace, then rotate.

**Acceptance Scenarios**:

1. **Given** the peer is connected and the importing namespace is granted, **when** the source rotates, **then** the target receives the selected keys within the fleet timing objective.
2. **Given** the peer is unavailable or denies the namespace, **when** refresh runs, **then** the last good copy remains and the import reports the corresponding failure.

### User Story 5 - Diagnose a stale import (Priority: P2)

Support engineers need to distinguish missing exports, denied consumers and unreachable peers without reading credentials.

**Why this priority**: The consuming team can route an incident to the right owner without controller log access.

**Independent Test**: Describe a healthy import and a failed import as a namespace viewer and compare their status.

**Acceptance Scenarios**:

1. **Given** a previous successful sync, **when** the next fetch fails, **then** the viewer sees the failure, the previous successful time and source version, and a message identifying the corrective action.
2. **Given** a remote service sends a diagnostic containing credential material, **when** support describes the import, **then** status and events identify the failure without revealing that material.

### Edge Cases

- Recreating a local export under the same name gives it a new identity. An old import retains its last data and requires recreation to subscribe again.
- Missing selected keys, colliding mapped names, invalid ConfigMap text, or an incompatible or immutable target produce a failed sync without a partial write. A successful retry clears the failure.
- A target already bound to a different live subscription, or the source Secret itself, cannot be adopted. Import deletion removes only the object still owned by that import.
- Losing push consent or eligibility stops future pushes and preserves the last copy. Removing a remote grant denies the next fetch and preserves the remote copy.
- A missing local export cannot be bound. GitOps can retry creation after publication and owner authorization.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** A namespaced SecretExport names a Secret in its own namespace through `spec.secretName`. It shares all keys by default or exactly those in `spec.keys`.
- **FR-002** Local consumers are the union of explicitly named namespaces and matches to the owner's namespace label selector. An omitted selector adds no matches. An empty selector matches all namespaces except operator exclusions. Selector eligibility must depend on labels under trusted administration.
- **FR-003** Distribution defaults to Pull. Local SecretImport creation resolves `spec.exportRef` (namespace and name), verifies owner authorization, and records the export's immutable UID. A consumer cannot supply another binding or retarget an existing binding to gain access.
- **FR-004** A local import names its target and may rename selected keys one to one through `keyMapping`. Unmapped keys retain their names. Secret is the default representation and preserves source type for existing clients such as registry pullers. ConfigMap delivery writes text to `data` and requires the owner's consent to that representation.
- **FR-005** Push requires both owner selection and destination consent through `sharing.k8s.io/accept-push: "true"`. It uses one target name per export (default source name) and the owner's chosen representation (default Secret). New matches receive a copy within ten minutes. Excluded namespaces never receive pushes.
- **FR-006** Source changes refresh every bound local import and eligible pushed copy to the current selected key set, including removal of obsolete target keys. Adding a consumer permits immediate admission. Removing one prevents new local bindings while preserving rotations for its existing local imports.
- **FR-007** Export deletion preserves materialized data and sets affected imports to ExportMissing. Import deletion removes its managed local object, including a successfully adopted target. A failed sync preserves the last successful data and sync metadata.
- **FR-008** Migration supports in-place adoption of an existing same-name Secret with destination authorization to replace it. Preserve the object's UID, replace its data, label it `sharing.k8s.io/managed-by: secret-sharing-controller`, and expose adoption to operators. New managed copies carry the same label.
- **FR-009** Remote imports specify a cluster ID, HTTPS server and optional CA bundle (system roots by default). Creation requires no live export lookup. Only operator-connected peer endpoints and their trusted regional redirects may receive peer credentials. Follow at most three redirects. An import cannot establish a new trust relationship.
- **FR-010** The exporting peer serves selected data through `secretexports/data` only to authenticated sharing peers. Each fetch must match the verified calling cluster and controller-attested importing namespace against one `remoteConsumers` entry. A tenant cannot assert another namespace or peer identity. Normal aggregated roles receive no data-subresource access.
- **FR-011** Remote refresh defaults to 60 seconds and is operator configurable. Peer trust uses the configured service account issuer and sharing audience. Fleet setup must restrict the peer identity to the designated controller. Expired credentials, failed identity verification and untrusted endpoints fail closed.
- **FR-012** Export status lists each receiving namespace, its cluster where applicable, last successful sync time and current grant membership (`listed`). Import status exposes Synced, lastSyncTime, sourceResourceVersion, reason and a human-readable message. Remote failures identify HTTP status or connection/TLS cause with a safe diagnostic of up to 512 bytes.
- **FR-013** Namespace editors can manage exports and imports within their existing Secret-management authority. Viewers can read declarations and status. Materialized objects follow the target namespace's ordinary permissions. Sharing must respect the submitter's authority over source data and existing targets.
- **FR-014** Users can create either declaration with kubectl, describe imports, and apply declarations through GitOps. Operations expose Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted events as applicable, sync results and latency, remote fetch counts by cluster and response code, and consumer counts by export namespace. Controller writes are attributable in the audit log.
- **FR-015** The v1.39 alpha serves `sharing.k8s.io/v1alpha1` under the default-off CrossNamespaceSecretSharing gate on the API server and controller manager. With the gate enabled the controller runs by default and operators can deselect it. Both components honor the same exclusion configuration (default kube-system, kube-public, kube-node-lease). Disabling the gate stops sharing activity and leaves materialized objects usable without storage migration.
- **FR-016** During the first 15 minutes of a namespace's life, a trusted provisioning workflow may use `sharing.k8s.io/bootstrap-from` to request early binding to an existing export in the named namespace. This requires prior authority from that export owner. Expiration ends new bootstrap admissions. Existing authorized bindings follow FR-006.

### Key Entities

- **Source Secret and SecretExport** — the owner's data and its publication policy. One export selects keys, destinations, distribution and permitted representation.
- **SecretImport and materialized target** — the consumer's subscription and the local Secret or ConfigMap its workloads read. The subscription records freshness independently of workload access.
- **Namespace and peer cluster** — the local authorization unit and the operator-established remote identity. Identical namespace names in different clusters are distinct destinations.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** From a successful source rotation to updated local copies, p99 elapsed time is at most 60 seconds. Across healthy connected peers, copies update within two minutes at the default refresh interval.
- **SC-002** In Corvel's roughly 4,100-namespace pilot, every eligible registry and CA copy updates in under two minutes. The transition requires zero workload edits, restarts or intervals with a missing credential, enabling retirement of the replicator by v1.40.
- **SC-003** Hollin rotates its payments key with zero consumer change requests and all authorized subscriptions receive the new value.
- **SC-004** Across pilot fleets, fewer than 1% of imports remain unsynced for more than ten continuous minutes. A viewer correctly distinguishes each failure in Story 5 without Secret read access.
- **SC-005** By beta, at least three replicator projects document a migration path.

## Assumptions

- The alpha name is SecretImport. Key mapping only renames keys. Export status answers “who uses this?” Alpha uses one push target name. ServiceAccount-scoped consumers, templating, a UI and the stretch migration command are outside alpha. External secret managers and changes to storage encryption are outside scope.
- Owner control governs establishment of subscriptions. The PRD explicitly grandfathers bound local imports when a namespace is delisted. Export deletion stops all future updates from that binding. Push eligibility and remote fetch authorization are checked continuously.
- To reconcile GitOps bootstrap with owner control, an owner must preauthorize the provisioning grant. Namespace youth and a tenant-set label alone grant no access. Operators control the labels used to convey trust.
- ConfigMap readers may have broader access than Secret readers. Pull conversion therefore requires affirmative owner consent for the published key set. On migration, a destination administrator can authorize adoption across a namespace template so individual workload owners need no changes. Push acceptance alone authorizes delivery of new objects.
- Peer URL, CA and redirect choices are constrained by operator trust. Remote errors use recognized, value-free diagnostics or a locally generated explanation when a response cannot be safely summarized. These decisions preserve the PRD's operator-connected fleet and value-free support goals.
- Rotation timing measures the availability of the updated destination object under healthy pilot conditions. Application reload behavior is outside that measurement. Migration assumes the previous writer has been quiesced before adoption.
- Delivery depends on namespace RBAC, consistent operator settings and mutual peer authentication for fleet use. The PRD targets design-partner review on 2027-01-14, enhancements freeze on 2027-02-05, code freeze on 2027-03-19, release on 2027-04-21 and beta in v1.41.
