# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for SIG Auth and SIG Apps review  
**Input**: Publish a Kubernetes Secret once and keep authorized copies current across namespaces and connected clusters.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Rotate a team credential once (Priority: P1)

Payments shares a signing key with checkout and refunds. Each team declares its own import and keeps its existing workload references.

**Why this priority**: This removes the coordinated consumer changes required for each rotation.

**Independent Test**: Publish a two-key Secret, share one key, import it under a local name and rotate the source.

**Acceptance Scenarios**:

1. **Given** checkout is listed, **when** it imports the export, **then** its local Secret contains exactly the selected key under the requested name and follows rotation.
2. **Given** an established import, **when** payments removes checkout from the list, **then** its binding continues syncing, the owner sees it marked unlisted, and a new import requires fresh authorization.
3. **Given** the export is deleted, **when** checkout inspects its import, **then** it sees ExportMissing and retains the last copy until it deletes the import.

### User Story 2 - Migrate a registry credential in place (Priority: P1)

The platform team uses push distribution to keep the existing pull-secret name across thousands of namespaces.

**Why this priority**: A missing or incompatible credential can prevent workloads from starting across the fleet.

**Independent Test**: Switch a pilot namespace from a replicator, exercise an image pull during handover, then create a second eligible namespace.

**Acceptance Scenarios**:

1. **Given** an eligible, opted-in namespace with the designated migration target, **when** push begins, **then** the existing object acquires shared data and stays continuously available under its original name and identity.
2. **Given** a new matching namespace, **when** its template enables push, **then** it receives the credential within one ten-minute resync period. Excluded namespaces receive no push.

### User Story 3 - Use a team CA bundle (Priority: P2)

Observability needs a team-owned CA bundle in the format its collector reads.

**Why this priority**: One published bundle replaces two independently maintained copies.

**Independent Test**: Request an exported certificate under the collector's expected ConfigMap key.

**Acceptance Scenarios**:

1. **Given** the owner has approved ConfigMap distribution of a public bundle, **when** the consumer renames the certificate key, **then** the collector's ConfigMap contains the current certificate under that name after each rotation.

### User Story 4 - Share a regional credential (Priority: P2)

A regional team imports a CDN credential after the fleet operator connects its cluster to the publisher.

**Why this priority**: This replaces repeated credential pushes to individual clusters.

**Independent Test**: Import from a connected peer, rotate the credential, then interrupt and restore connectivity.

**Acceptance Scenarios**:

1. **Given** the owner lists the consuming cluster and namespace, **when** the regional team creates its import, **then** it receives the selected keys and subsequent rotations.
2. **Given** the peer is unavailable, **when** a refresh fails, **then** the local copy remains usable and the import reports the failure until a successful refresh.

### User Story 5 - Diagnose a stale copy (Priority: P2)

Support checks freshness without access to the shared credential.

**Why this priority**: Teams can distinguish authorization, connectivity and missing-source problems without escalating routine incidents.

**Independent Test**: Inspect a healthy import and a failed import using the view role.

**Acceptance Scenarios**:

1. **Given** a view-only user, **when** they describe either import, **then** they see the last successful sync and current condition, including an actionable failure reason where applicable, without gaining access to Secret data.

### Edge Cases

- An absent source key, duplicate mapped key or non-UTF-8 ConfigMap value fails the entire update. The previous complete target and last successful sync time survive.
- Recreating an export under the same name never silently rebinds an existing local import. Recreating a consumer namespace starts a new authorization decision.
- A target claimed by another active binding reports a conflict. Deleting a losing import cannot delete the winner's target.
- Removing push opt-in or eligibility stops future push writes and retains the last copy. Local pull bindings have the explicit continuity rule below.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** A namespaced SecretExport names a Secret in the same namespace via spec.secretName. An omitted spec.keys publishes all keys. A supplied list shares only those keys.
- **FR-002** Local eligibility is the union of explicit namespace names and a namespaceSelector supporting label matches and expressions. An omitted selector matches nothing by itself. An empty selector matches all except operator exclusions. Eligibility labels used as evidence of owner consent must be controlled by a trusted administrator.
- **FR-003** Pull is the default. A local SecretImport names the export namespace and name, local targetName and optional keyMapping. At creation it must resolve an eligible export and bind its immutable UID. A missing export or unauthorized request receives an actionable rejection and creates no target. Changing a binding's source or recipient requires new authorization.
- **FR-004** For GitOps setup, a namespace younger than 15 minutes with sharing.k8s.io/bootstrap-from naming the exporting namespace may bind during that window under an owner-authorized bootstrap grant. At 15 minutes normal eligibility applies. A namespace template may preconfigure push acceptance.
- **FR-005** In Push mode each eligible namespace labelled sharing.k8s.io/accept-push=true receives a target without creating an import. The push target name defaults to the source name. Operator exclusions override explicit push destinations and opt-in.
- **FR-006** Imports and push exports support Secret (default) and ConfigMap representations. Preserve Secret type for existing workload compatibility. Apply key filtering before renaming and store ConfigMap text under data. ConfigMap publication requires owner consent because target namespace ConfigMap readers can read the values.
- **FR-007** Source changes update every bound copy. Adding an eligible namespace permits immediate local admission. Previously admitted local imports keep their data and receive rotations after removal from the consumer list. Export status lists each current recipient, lastSyncTime and listed flag, distinguishing peer clusters where applicable.
- **FR-008** Export deletion retains materialized data and sets affected imports to ExportMissing. Import deletion removes the target it owns, including an adopted target. Managed targets carry sharing.k8s.io/managed-by with value secret-sharing-controller.
- **FR-009** A team migrating a same-name Secret can authorize adoption in place. Adoption replaces data, records an Adopted event and preserves workload references and target identity. An unrelated or incompatible existing object is preserved and the conflict reported.
- **FR-010** A remote import identifies a peer by clusterID, HTTPS server and optional caBundle (system roots by default). Admission requires no live peer lookup. Fetches refresh every 60 seconds by default. Up to three redirects to operator-approved endpoints of the same peer are supported.
- **FR-011** Only an operator-connected, authenticated peer may read secretexports/data. Each fetch must match the authenticated cluster and its asserted consuming namespace to one remoteConsumers entry. Return only published keys. Credentials and trust settings must be confined to the intended peer. An import author cannot register a trusted endpoint or change peer identity.
- **FR-012** Namespace edit permissions include create, update, patch and delete for exports and imports. View permissions include get, list and watch, including status. Neither aggregate role grants access to the peer data operation. Materialized objects follow normal namespace RBAC and storage policy.
- **FR-013** kubectl supports create secretexport, create secretimport and describe secretimport. Import status exposes Synced, lastSyncTime, sourceResourceVersion and an actionable reason and message. A failed refresh preserves the last successful version. Report Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted events as applicable. Remote diagnostics distinguish HTTP status, connection and TLS failures and expose only safe diagnostic text up to 512 bytes.
- **FR-014** Operators can measure sync counts by result, sync latency, remote fetches by cluster and status code, and consumer counts by exporting namespace. Audit records identify sharing-controller writes. Status, events, logs and metrics must omit credentials and shared values.
- **FR-015** CrossNamespaceSecretSharing is alpha, off by default on the API server and controller manager. With the gate enabled the controller runs by default and may be disabled separately. Operators can configure remote refresh and namespace exclusions (default kube-system, kube-public and kube-node-lease). Disabling the gate stops synchronization and leaves ordinary local objects available. Alpha serves sharing.k8s.io/v1alpha1 with no storage migration.

### Key Entities

- **SecretExport** represents the owner's publication, allowed recipients, distribution mode and recipient history for active bindings.
- **SecretImport** represents a consumer's request for one named target from a local or remote publication and records its freshness.
- **Materialized target** is the ordinary Secret or ConfigMap workloads read in their own namespace.
- **Peer cluster** is an operator-established trust relationship with a stable cluster identity and approved endpoints.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** From source update to readable target, local rotation takes at most 60 seconds at p99. Healthy connected peers receive rotations within two minutes at the default refresh period.
- **SC-002** Corvel rotates registry and CA material across its 4,100 pilot namespaces in under two minutes and retires its replicator by v1.40. Migration requires zero workload reference changes, restarts or intervals with a missing credential.
- **SC-003** Hollin rotates the payments credential with zero consumer pull requests.
- **SC-004** Fewer than 1% of pilot imports spend more than ten consecutive minutes unsynced. A support engineer can identify the reason and last successful sync for each exercised failure using view access alone.
- **SC-005** At least three replicator projects document a migration path by beta.

## Assumptions

- Owner consent governs ambiguous PRD cases. Bootstrap requires an owner's prior grant for the recipient, adoption requires target-side consent, and ConfigMap conversion requires the owner's approval for the selected keys. The PRD's continuity exception applies only to an existing local import bound to the same identities.
- Operator-managed peer configuration constrains import-specified servers, redirects and trust roots. Peer credentials are scoped to their destination. Remote diagnostics summarize recognized errors and discard untrusted response text that might contain values. These decisions narrow the PRD's proposed token reuse and raw error previews.
- A missing local export causes GitOps to retry admission after publication. Exclusions apply to selectors and all push delivery; explicitly named local pull recipients remain eligible.
- Alpha uses SecretImport, literal key renaming, status.consumers for usage discovery and one push target name per export. Templating, per-namespace push names, a dedicated usage command, automatic reflector conversion and ServiceAccount-scoped recipients are outside alpha.
- Sources are Kubernetes Secrets. Existing cluster storage, namespace permissions, operator-configured peer authentication and kubectl are dependencies. External secret managers, a UI and new encryption are outside scope.
- Release targets are v1.39 alpha and v1.41 beta. The January 14, 2027 design-partner review precedes the February 5 enhancements freeze, March 19 code freeze and April 21 release target.
