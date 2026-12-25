# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Detached checkout (feature directory `001-share-secrets`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Cross-Namespace Secret Sharing PRD for the Kubernetes v1.39 alpha

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share and rotate a team credential (Priority: P1)

Payments publishes selected keys once. Checkout and Refunds declare local copies under names their workloads already use.

**Why this priority**: This gives the owner control over distribution and removes manual rotation work.

**Independent Test**: Publish two of three keys to two teams, rename one key locally, rotate the source and check both copies and a third team's denied request.

**Acceptance Scenarios**:

1. **Given** a matching namespace, **When** it imports the export, **Then** its workload can use exactly the published keys under the requested names.
2. **Given** an unlisted namespace without a bootstrap grant, **When** it requests an import, **Then** creation fails with an actionable explanation and no copy.
3. **Given** two active imports, **When** the owner removes Checkout and rotates the credential, **Then** both copies update, Checkout appears as unlisted and a new Checkout import is denied.
4. **Given** a successful sync, **When** the export disappears, **Then** the last copy remains available and reports ExportMissing. **When** the consumer deletes the import, **Then** its newly created copy is removed.

### User Story 2 - Replace a fleet replicator (Priority: P1)

The platform team distributes registry credentials to consenting namespaces without changing workloads.

**Why this priority**: Migration must preserve image pulls during cutover and future rotations.

**Independent Test**: Push to an existing replicator destination, a new consenting namespace, an excluded namespace and a namespace without consent.

**Acceptance Scenarios**:

1. **Given** an approved existing destination, **When** sharing takes over, **Then** the same object remains continuously available and records adoption.
2. **Given** matching namespaces, **When** push consent is added, **Then** eligible destinations receive the credential within ten minutes and excluded namespaces remain untouched.
3. **Given** a namespace without consent, **When** the source rotates, **Then** no push writes occur there.

### User Story 3 - Supply a trust bundle (Priority: P2)

Observability needs a team-owned public CA bundle in a ConfigMap.

**Why this priority**: This removes a second manually maintained bundle.

**Independent Test**: Share only the public certificate from a certificate and key pair and check the resulting ConfigMap after renewal.

**Acceptance Scenarios**:

1. **Given** a certificate-only export, **When** a consumer chooses ConfigMap, **Then** the renewed certificate appears as text and the private key is absent.
2. **Given** a valid bundle, **When** a replacement contains invalid text, **Then** the previous bundle remains intact and the failure is visible.

### User Story 4 - Import from a peer cluster (Priority: P2)

A regional team consumes the CDN credential published by Edge in eu-central.

**Why this priority**: Connected regions can retire manual distribution jobs.

**Independent Test**: Connect two clusters, authorize one destination, rotate the credential and interrupt and restore connectivity.

**Acceptance Scenarios**:

1. **Given** an authorized cluster and namespace, **When** the owner rotates, **Then** the destination updates within two minutes under healthy conditions.
2. **Given** either identity is unauthorized, **When** the peer processes the request, **Then** it releases no data and the import reports NotAConsumer.
3. **Given** an unreachable peer, **When** an import is submitted, **Then** it is accepted and reports RemoteUnavailable until recovery, after which it syncs without resubmission.

### User Story 5 - Diagnose a stale copy (Priority: P1)

Support engineers with view access determine whether an import is current and who needs to act.

**Why this priority**: Rotation incidents require diagnosis without disclosing credentials.

**Independent Test**: Describe healthy, missing and unreachable sources as a viewer who cannot read Secrets.

**Acceptance Scenarios**:

1. **Given** a successful import, **When** support describes it, **Then** the result shows Synced=True, the source version and last successful sync time.
2. **Given** a later failure, **When** support checks again, **Then** Synced=False includes the cause and corrective action while the successful time and version remain unchanged.

### Edge Cases

- A missing local export prevents creation. A declarative deployment can retry once the export exists. Bootstrap only addresses missing membership.
- A same-name replacement export cannot inherit a local binding. The consumer must recreate the import.
- Missing selected keys, duplicate output names, incompatible Secret types and immutable destinations fail without partial writes. Retry after correction.
- A recreated namespace does not inherit the former namespace's bindings. Evaluate its eligibility afresh.
- An unavailable source preserves the last successful copy. A successful refresh removes keys no longer published.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Owners MUST publish a Secret from their own namespace through a SecretExport naming the source. Omitted key selection shares all keys. Explicit selection MUST be nonempty and limit every delivery before any renaming.
- **FR-002** Local eligibility MUST be the union of named namespaces and a namespace label selector. An omitted selector matches none. An empty selector matches all except operator exclusions, which default to kube-system, kube-public and kube-node-lease. Explicit names may authorize excluded namespaces for pull only.
- **FR-003** Pull MUST be the default. A SecretImport MUST identify the export namespace and name and a local target name. Creation MUST verify local eligibility and record the resolved export's immutable identity. Changes MUST never redirect that binding or bypass eligibility. Newly listed consumers can import immediately.
- **FR-004** A namespace younger than 15 minutes with trusted `sharing.k8s.io/bootstrap-from` naming the exporting namespace MUST qualify for local pull during that window. At exactly 15 minutes normal membership applies to new requests. Consumer-controlled labels alone MUST NOT confer access.
- **FR-005** Existing local pulls MUST continue syncing after membership loss, including selector loss or bootstrap expiry. Export owners MUST see each active destination, its last successful sync and current listed status, distinguishing peer clusters. Removed consumers appear with listed=false until their last import is deleted.
- **FR-006** Push MUST deliver without an import only to eligible, non-excluded namespaces carrying `sharing.k8s.io/accept-push: "true"`. Use one optional target name per export, defaulting to the source name. Reevaluate new matches within ten minutes. Loss of eligibility or consent MUST stop further pushes and retain the last copy.
- **FR-007** Both modes MUST default to an ordinary local Secret preserving the usable source type and support ConfigMap text entries. Imports MAY rename shared keys one-to-one. Unmapped keys retain their names. Local permissions apply, including broader ConfigMap readership.
- **FR-008** Rotation MUST update bound copies automatically. Export deletion MUST retain copies and report ExportMissing on imports. Import deletion MUST delete only the object created for that import, preserving unrelated replacements and pre-existing adopted objects.
- **FR-009** Migration MUST support in-place adoption of existing same-name Secrets, replacing their data, marking them `sharing.k8s.io/managed-by: secret-sharing-controller` and reporting Adopted. Newly created copies MUST carry the same label. Conflicting active owners MUST fail without overwriting each other.
- **FR-010** Operators MUST connect peers once per pair. Owners MUST explicitly list allowed destination namespaces per peer cluster ID. Remote imports MUST accept a peer server, cluster ID and optional certificate trust bundle, defaulting to system roots. Creation requires no live peer lookup.
- **FR-011** Each remote delivery MUST require an authenticated connected peer and an authorized consuming namespace verified at fetch time. Only peers may retrieve exported data. Remote refresh MUST default to every 60 seconds and be operator configurable. Allow at most three redirects within operator-approved peer destinations. Never send credentials outside that trust boundary.
- **FR-012** Namespace editors and administrators MUST be able to create, update, patch and delete both sharing resources within their authority. Viewers MUST be able to get, list and watch both with status, without gaining Secret or peer data access. Sharing writes MUST be attributable to the sharing service in audit records.
- **FR-013** Users MUST be able to create both resources declaratively and through `kubectl create secretexport` and `kubectl create secretimport`, and inspect them with `kubectl describe`. Import status MUST show Synced, lastSyncTime, sourceResourceVersion and a failure reason and message. Before first success the time and version MUST be absent.
- **FR-014** Events MUST distinguish Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted. Remote diagnostics MUST include the HTTP status and up to 512 bytes of safe response context or the connection or certificate error. Omit untrusted content when confidentiality cannot be established. Status, events, metrics and logs MUST exclude secret values and credentials.
- **FR-015** Operators MUST be able to measure sync counts by result, sync latency, remote attempts by cluster and response code, and consumer counts by exporting namespace.
- **FR-016** CrossNamespaceSecretSharing MUST default off for the v1.39 alpha. Enabling it on both the API server and controller manager enables sharing by default with an independent controller opt-out. Disabling the gate MUST stop sharing and leave ordinary destination objects intact without storage migration.

### Key Entities *(include if feature involves data)*

- **SecretExport** — An owner's publication connecting one source Secret and key selection to distribution rules and observed consumers.
- **SecretImport** — A consumer's request connecting one local or peer export to a named destination, key names, representation and sync history.
- **Destination** — A namespace-local Secret or ConfigMap with a distinct ownership history for creation, adoption and cleanup.
- **Peer** — An operator-connected cluster identified independently of namespace names and network location.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** At least 99% of local deliveries reflect a rotation within 60 seconds of the source change. Every healthy remote destination updates within 120 seconds at default settings.
- **SC-002** Across Corvel's approximately 4,100 namespaces, every eligible registry and CA copy updates in under two minutes. Cutover requires zero workload edits, forced restarts or missing-copy intervals and permits retirement of the old replicator by v1.40.
- **SC-003** Hollin rotates a signing key for four teams with zero consumer change requests and all four teams confirm successful use.
- **SC-004** Fewer than 1% of distinct pilot imports remain unsynced for more than ten consecutive minutes during a 30-day observation period.
- **SC-005** View-only support staff correctly distinguish healthy, missing, unauthorized and unreachable sources in all four exercises without reading credential values.
- **SC-006** At least three replicator projects publish migration guidance by the v1.41 beta target.

## Assumptions

- Alpha uses SecretImport to avoid confusion with SecretReference. Consumer status answers usage questions. Templating, per-namespace push names, a migration converter, a separate usage command and ServiceAccount-level grants are deferred. External secret stores, a graphical interface and new encryption are outside scope.
- Operators protect membership and bootstrap labels and issue bootstrap grants with source-owner approval. Self-service namespace creation alone conveys no grant. Existing local pulls retain future rotations by explicit continuity policy. Removing a listing cannot revoke an existing pull.
- Push has no consumer-owned import to delete, so ongoing consent governs updates. Remote grants are rechecked each refresh. Remote consumer status reflects the last observed fetch, with activity expiring after two missed refresh periods.
- A destination team approves adoption through its import or push consent for the named delivery. Teams retire the old writer at cutover. Existing ConfigMaps are treated as conflicts. Published keys must be suitable for the readership of any allowed representation.
- Peer operators control trusted endpoints and regional redirects. Confidentiality takes precedence over displaying raw peer errors. Performance measures use reachable, writable destinations and end when the local object changes, excluding application reload time. The pilot health measure includes outages and imports awaiting first success.
