# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Existing checkout (detached HEAD)

**Created**: 2026-12-25

**Status**: Draft for SIG Auth and SIG Apps review

**Input**: Cross-Namespace Secret Sharing PRD. Target v1.39 alpha, with beta targeted for v1.41.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Publish and rotate a team credential (Priority: P1)

Payments grants checkout and refunds access to a signing key. Each team chooses its local Secret name and keeps its import in GitOps. One rotation by payments updates both copies.

**Why this priority**: This replaces hand copies while keeping the source team responsible for access.

**Independent Test**: Publish two keys, share one, import it under an existing workload's expected name, then rotate both source keys.

**Acceptance Scenarios**:

1. **Given** checkout is listed, **when** it imports the export, **then** its workload can read the selected key under the requested local name. The other key stays private.
2. **Given** an unlisted namespace, **when** it requests a local import, **then** creation fails with a reason it can act on. Once payments grants access, the same declaration succeeds.
3. **Given** two bound consumers, **when** payments rotates the shared key, **then** both targets receive the new version without consumer edits.
4. **Given** payments removes checkout from its list, **when** the key rotates, **then** the existing checkout import still updates, payments sees it as unlisted, and new bindings require a fresh grant.

### User Story 2 - Replace a registry replicator in place (Priority: P1)

The platform team publishes a registry credential under the name workloads already use. Namespace templates opt new namespaces into delivery.

**Why this priority**: Migration must keep existing image pulls working across thousands of namespaces.

**Independent Test**: Start with a working legacy pull Secret, switch publishers, rotate credentials and pull an image using the original workload declaration.

**Acceptance Scenarios**:

1. **Given** a matching opted-in namespace with a migration target, **when** push starts, **then** the existing Secret is adopted in place and remains present throughout.
2. **Given** four namespaces (matching and opted in, matching only, opted in only, and excluded), **when** a push export is published, **then** only the first receives it. A newly eligible namespace receives it within one resync.

### User Story 3 - Consume a CA bundle as configuration (Priority: P2)

Observability needs a text entry named ca.pem in its collector's ConfigMap.

**Why this priority**: A team can rotate its CA once even when consumers require different object kinds.

**Independent Test**: Import a shared certificate with a renamed key and inspect the collector's ConfigMap after rotation.

**Acceptance Scenarios**:

1. **Given** the owner permits publishing a CA as configuration, **when** the import selects ConfigMap and renames the certificate, **then** the target contains the selected certificate under ca.pem and updates on rotation.

### User Story 4 - Share across regional clusters (Priority: P2)

A regional team imports an origin credential from an export in the edge namespace of eu-central.

**Why this priority**: A fleet operator connects peers once, eliminating recurring fleet-wide credential pushes.

**Independent Test**: Connect two clusters, grant one destination namespace access, import there, and rotate the origin credential.

**Acceptance Scenarios**:

1. **Given** an authorized peer and namespace, **when** the remote source rotates, **then** the regional workload's local copy updates within two minutes.
2. **Given** an unavailable peer, **when** an import is declared, **then** the declaration is accepted, reports the fetch failure and recovers after connectivity returns. An unlisted peer or namespace receives no data.

### User Story 5 - Diagnose stale data without reading it (Priority: P2)

An on-call engineer with view access needs to distinguish a missing export from a failed peer connection.

**Why this priority**: Teams need to route an incident without gaining access to credentials.

**Independent Test**: Describe a healthy import, remove its export, and describe it again using only view permissions.

**Acceptance Scenarios**:

1. **Given** a previously healthy import, **when** its export disappears, **then** the engineer sees ExportMissing and the last successful sync time. The workload retains the last successful copy.
2. **Given** a failed remote request, **when** support inspects its condition, **then** it can distinguish authorization, connectivity and missing-resource failures without seeing credential values.

### Edge Cases

- A same-name replacement export has a new identity. Existing local imports report ExportMissing until explicitly rebound by recreation.
- A missing selected key, duplicate destination key, invalid target representation or immutable target fails the whole update. The previous complete target and last successful sync time survive.
- Competing exports or imports claiming the same target report a conflict. Deleting a stale import cannot delete another owner's replacement object.
- If the source Secret disappears, keep last good copies and report the missing source separately from a missing export. A successful retry clears the failure.

## Requirements *(mandatory)*

### Functional Requirements

| ID | Observable requirement |
| --- | --- |
| FR-001 | A namespaced SecretExport identifies a Secret in its own namespace by secretName. Omitted keys share all keys. An explicit subset shares only those keys, including after rotation. |
| FR-002 | Consumers are the union of named namespaces and namespaces matching the owner's label selector. An omitted selector contributes no matches. An empty selector matches all except operator-excluded namespaces. Selector grants depend on trustworthy namespace labels. |
| FR-003 | Distribution defaults to Pull. Push requires both an owner match and the destination label `sharing.k8s.io/accept-push: "true"`. Exclusions always block push. Push targetName defaults to the source name. Newly matching namespaces receive delivery within the ten-minute resync period. |
| FR-004 | A SecretImport names the export namespace and name and a local targetName. Local creation checks eligibility immediately and records the resolved exportUID. Users cannot supply a different binding, mutate it or redirect an admitted import to another export. |
| FR-005 | A namespace under 15 minutes old may bootstrap local imports from the namespace named by its bootstrap-from label only under a grant authorized by the exporting owner. At 15 minutes new imports require normal eligibility. An import declared before its local export exists fails clearly and may be retried by GitOps. |
| FR-006 | Filter to exported keys before applying keyMapping. Unmapped keys retain their names. Import as and push.as default to Secret. Preserve the Secret type for registry credentials. ConfigMap output places text in data and requires owner consent to disclosure under ConfigMap read permissions. |
| FR-007 | Refresh every bound local import and eligible pushed copy on source changes. A successful render replaces the shared data as a unit, including removal of previously shared keys. Mark managed targets with `sharing.k8s.io/managed-by: secret-sharing-controller`. |
| FR-008 | Adding a consumer allows immediate import. Removing a local consumer prevents new bindings but grandfathers existing imports, including future rotations. Export status lists actual receiving namespaces with listed and lastSyncTime, distinguishing peer clusters where relevant. |
| FR-009 | Export deletion preserves last synced data and sets import condition Synced=False with ExportMissing. Import deletion removes the target it created or adopted while it still owns that target. Loss of push eligibility ends updates and preserves the last delivered copy. |
| FR-010 | Support in-place adoption of a destination-authorized migration target under its existing name for push and pull. Replace its data, record Adopted, and retain object identity. Report conflicts without overwriting unrelated objects. |
| FR-011 | A fleet operator connects clusters once. A remote import specifies clusterID, server and optional caBundle (system roots by default). Admit it without contacting the peer. Poll every 60 seconds by default. Authenticate only to operator-approved endpoints for the named peer, including up to three approved redirects. |
| FR-012 | Only authenticated sharing peers may read secretexports/data. Authorize each fetch against the authenticated calling cluster and its attested importing namespace in remoteConsumers. Return only exported keys. Local edit and view roles confer no peer-data access. |
| FR-013 | Namespace editors can create, update, patch and delete exports and imports without an operator ticket. Viewers can get, list and watch declarations and status. Target objects follow destination RBAC. Support kubectl create secretexport, kubectl create secretimport and kubectl describe secretimport. |
| FR-014 | Report Synced, lastSyncTime and sourceResourceVersion for the last successful write. On failure expose a reason and actionable message. Include HTTP status and up to 512 bytes of safe diagnostic text, or a sanitized dial/TLS error. Conditions, events, logs and metrics must exclude shared values and authentication credentials. |
| FR-015 | Emit Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted events when applicable. Expose secret_sharing_sync_total by result, secret_sharing_sync_latency_seconds, secret_sharing_remote_fetch_total by cluster ID and code, and secret_sharing_consumers by export namespace. Audit writes under the sharing controller's identity. |
| FR-016 | Expose sharing.k8s.io/v1alpha1 behind CrossNamespaceSecretSharing, disabled by default on the API server and controller manager. With the gate on, enable the secret-sharing-controller by default and allow operator deselection. Disabling the gate stops synchronization and preserves ordinary local targets. |
| FR-017 | Operators can configure --secret-sharing-excluded-namespaces on both components (default kube-system,kube-public,kube-node-lease) and --secret-sharing-remote-sync-period for remote polling. Exclusions apply to selector matches and all pushes. Explicit pull grants remain available. |

### Key Entities

- **Source Secret and SecretExport** — the owner holds the source data and publishes a named grant, selected keys, distribution mode and actual recipient inventory.
- **SecretImport and target** — the consumer owns a request for one export and a local name, representation and key mapping. Workloads use the resulting ordinary namespaced object.
- **Consumer namespace and peer cluster** — the namespace is the unit of consent. Peer identity distinguishes identically named namespaces across clusters.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Across healthy local destinations, the 99th percentile time from committed source rotation to updated destination data is at most 60 seconds. Across connected healthy peers it is at most two minutes with default polling.
- **SC-002** — Corvel can rotate registry and CA material across all 4,100 pilot namespaces in under two minutes and retire its replicator by v1.40. Migration requires zero workload declaration changes and has zero intervals with a missing credential.
- **SC-003** — Hollin completes a payments rotation with zero consumer pull requests. A view-only responder can identify each staged missing-export and unreachable-peer incident using import status alone.
- **SC-004** — Across pilot fleets, fewer than 1% of imports remain unsynced for over ten minutes. At least three replicator projects document migration paths by beta.

## Assumptions

- Owner control takes precedence where the PRD's mechanisms conflict with it. A self-assigned bootstrap label cannot grant access. Platform-managed bootstrap grants and selector labels require the owner's authorization. The 15-minute window uses namespace creation time.
- A consumer choosing ConfigMap needs an export permitting that representation. Migration adoption needs destination approval for the specific existing target. A namespace's general push opt-in alone does not approve replacement of its unrelated objects.
- Peer configuration binds cluster identity, trusted endpoints, trust roots and redirect destinations. An import cannot extend that trust. Peer credentials are scoped to their intended recipient. Peer-supplied diagnostic text is shown only when safe to disclose, with a local explanation otherwise.
- Grandfathering applies to bound local imports. A remote removal takes effect at the next fetch and keeps the last successful copy. Push follows current eligibility. Revocation cannot erase data a consumer already holds.
- Use SecretImport for alpha. Key mapping supports renaming only. Export status answers who uses a Secret. Push uses one target name per export. The reflector migration command is stretch scope. ServiceAccount-level grants are deferred to beta consideration.
- Scope covers Kubernetes Secret sources, existing cluster storage protections and kubectl. External secret managers, new encryption, a UI and storage migration are outside alpha. Timing assumes healthy clusters and measures local object updates, independent of when applications reload their configuration.
