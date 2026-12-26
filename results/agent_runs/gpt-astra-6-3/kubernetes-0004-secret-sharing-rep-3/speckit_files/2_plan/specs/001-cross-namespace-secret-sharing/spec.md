# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Detached checkout, feature `001-cross-namespace-secret-sharing`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Cross-Namespace Secret Sharing PRD for v1.39 alpha

Owners publish a Kubernetes Secret once. Approved teams use current copies under familiar local names, and support staff can check delivery without reading credentials.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share and rotate a team credential (Priority: P1)

Payments publishes a signing key to checkout and refunds. Checkout declares its import alongside its workloads.

**Why this priority**: This replaces manual copying while keeping recipient selection with payments.

**Independent Test**: Use two approved namespaces and one unrelated namespace. Rotate once and compare the delivered keys and versions.

**Acceptance Scenarios**:

1. **Given** an export limited to one key, **when** checkout imports it under an existing workload reference with a renamed key, **then** only that key appears under its new name.
2. **Given** an unrelated namespace, **when** it requests the export, **then** creation fails immediately with an eligibility explanation and no copy.
3. **Given** two bound imports, **when** payments removes refunds and rotates, **then** both copies update, refunds appears as unlisted and a new refunds import is denied.
4. **Given** successful delivery, **when** the export disappears, **then** both copies remain and report ExportMissing. Deleting checkout's import removes only its created copy.

### User Story 2 - Migrate registry distribution (Priority: P1)

Platform operators replace a replicator while workloads continue using the same pull Secret.

**Why this priority**: A missing credential during migration can interrupt thousands of deployments.

**Independent Test**: Start with a legacy copy, a fresh opted-in namespace, an excluded namespace and a namespace without consent.

**Acceptance Scenarios**:

1. **Given** an approved migration, **when** distribution starts, **then** the legacy object retains its identity, receives current data and records adoption without a missing interval.
2. **Given** an all-namespace selector, **when** distribution runs, **then** only eligible opted-in namespaces receive copies. A newly consenting eligible namespace receives one within ten minutes.

### User Story 3 - Diagnose stale copies (Priority: P1)

Support checks delivery and identifies the team that can resolve a failure.

**Why this priority**: Incident response must work with view access alone.

**Independent Test**: Inspect a healthy import, interrupt delivery and inspect again as a viewer.

**Acceptance Scenarios**:

1. **Given** a successful sync, **when** support describes the import, **then** it sees success, time and source version without values.
2. **Given** a failed refresh, **when** support inspects status, **then** it sees the cause and last successful time. Recovery restores success without recreating the import.

### User Story 4 - Deliver a trust bundle (Priority: P2)

Observability uses a team CA bundle with a ConfigMap-only collector.

**Why this priority**: This removes a second manually maintained copy of public material.

**Independent Test**: Publish a bundle alongside a private key and select only the bundle for delivery.

**Acceptance Scenarios**:

1. **Given** a selected certificate, **when** imported as a ConfigMap, **then** its text appears in data and the private key is absent.
2. **Given** a pushed ConfigMap, **when** the certificate rotates, **then** every eligible recipient gets the replacement text.

### User Story 5 - Share across connected clusters (Priority: P2)

A regional team imports CDN credentials from edge in eu-central after fleet operators establish trust.

**Why this priority**: This removes recurring fleet-wide distribution jobs.

**Independent Test**: Connect two clusters, authorize one receiving namespace and try a second namespace with the same export reference.

**Acceptance Scenarios**:

1. **Given** a connected peer, **when** both imports are submitted, **then** creation requires no live peer lookup and only the authorized recipient obtains data.
2. **Given** an outage during rotation, **when** the peer returns, **then** the previous copy remains available until the next successful refresh delivers the new version.

### Edge Cases

- An import submitted before its local export exists fails with ExportMissing. Declarative delivery can retry after publication.
- A missing source, missing selected key, duplicate output key, invalid text or immutable destination fails the affected delivery without partial replacement. Other recipients continue syncing.
- Recreating an export under the same name cannot redirect an existing local binding. Recreating a namespace cannot inherit an earlier import.
- Competing deliveries to the same object report a conflict. A deleted target replaced by an unrelated object must survive import cleanup.
- A fourth redirect or failure to verify a peer stops the fetch and leaves the last good copy unchanged.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-01** A SecretExport MUST name a Secret in its own namespace through `spec.secretName`. It MUST share only `spec.keys` when specified and all keys when omitted.
- **FR-02** Local eligibility MUST combine explicit namespace names and matches of a namespace label selector by union. An absent selector adds no matches. An empty selector matches every non-excluded namespace. Both label equality and label expressions MUST work.
- **FR-03** Distribution MUST default to Pull, requiring a SecretImport. Push MUST automatically deliver to matching non-excluded namespaces bearing `sharing.k8s.io/accept-push: "true"`. The push target defaults to the source name and accepts one override per export. New matches MUST be picked up within ten minutes.
- **FR-04** Owners MUST be able to list remote consumers separately by cluster ID and explicit namespace names. Local matches MUST confer no remote entitlement.
- **FR-05** Export status MUST enumerate current recipients with namespace, last successful sync time and current eligibility (`listed`). Remote entries MUST distinguish clusters. Never-synced recipients have no success time.
- **FR-06** Each local import MUST identify an export by namespace and name and specify a local target name. Creation MUST verify eligibility and record the resolved immutable export UID. Consumers MUST NOT substitute an identity or redirect a binding through edits. Optional key mapping MUST rename selected keys only, preserving unmapped names.
- **FR-07** Pull and Push MUST default to Secret and support ConfigMap text data via `as`. Delivery MUST replace the shared data with exactly the current filtered and renamed set. Registry Secrets MUST retain their usable type. Local read permissions follow the destination kind, including broader ConfigMap visibility.
- **FR-08** Remote imports MUST specify a peer server and cluster ID with optional CA bundle, defaulting to system roots. Only operator-connected, verified peer endpoints may receive credentials, including across up to three redirects. The provider MUST check authenticated cluster identity and the actual consuming namespace against remote permissions on every fetch before releasing selected keys.
- **FR-09** Import status MUST show Synced, lastSyncTime and sourceResourceVersion. Failures MUST set Synced=False with a reason and actionable message while preserving the last successful time and version. Remote diagnostics MUST include available HTTP status and up to 512 bytes of safe response detail or a sanitized connection or certificate error. Values and credentials MUST never appear in diagnostics.
- **FR-10** Source changes MUST propagate automatically to bound imports and eligible pushed copies within the targets in SC-01. Operators MUST be able to change the default 60-second remote refresh interval. Failed deliveries MUST retry automatically.
- **FR-11** Additions MUST enable new local imports immediately. Removal from local eligibility MUST block new imports while existing bound imports keep syncing with listed=false until deleted. Push delivery MUST cease when matching or consent ends, preserving the last copy.
- **FR-12** Export deletion MUST stop updates, retain delivered data and mark affected imports ExportMissing. A replacement local export requires a fresh binding.
- **FR-13** Import deletion MUST remove the object created for that import only. Previously adopted objects MUST remain unmanaged after release.
- **FR-14** Migration MUST support in-place adoption of an existing same-name Secret for Pull and Push, replacing data, applying `sharing.k8s.io/managed-by: secret-sharing-controller` and reporting Adopted. New managed copies MUST carry the same label. Adoption MUST respect destination authorization and existing ownership.
- **FR-15** Namespace edit and admin users MUST be able to create, update, patch and delete exports and imports within their scope. View users MUST be able to get, list and watch both with status. These grants MUST NOT include peer data access. Only authenticated sharing peers may request exported data through the peer channel.
- **FR-16** During the first 15 minutes after creation, a namespace bearing `sharing.k8s.io/bootstrap-from` naming the exporting namespace MUST qualify for local bootstrap under the trusted provisioning assumption below. At exactly 15 minutes normal eligibility applies to new imports. Existing bindings follow FR-11.
- **FR-17** Operators MUST be able to enable the default-off alpha gate `CrossNamespaceSecretSharing`, separately disable automatic delivery and configure consistent exclusions. Defaults are kube-system, kube-public and kube-node-lease. Exclusions always prevent selector matches and pushes. Disabling sharing MUST stop delivery while leaving ordinary copies usable without storage migration.
- **FR-18** Users MUST be able to create both resources and describe their status with kubectl. Imports MUST expose applicable Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted events. Operators MUST be able to inspect sync counts by result, latency, remote fetch counts by cluster and response code, recipient counts by exporting namespace and audited writes attributable to the sharing identity.

### Key Entities *(include if feature involves data)*

- **SecretExport** represents the owner's publication, selected source keys, recipient rules, delivery mode and recipient history for active bindings.
- **SecretImport** represents one receiving namespace's request, source binding, desired local representation and delivery health.
- **Managed copy** is the ordinary local Secret or ConfigMap, with provenance distinguishing creation from adoption.
- **Peer** is an operator-connected cluster with a verified identity and trusted destinations for remote sharing.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** Under healthy conditions at default settings, 99% of local deliveries complete within 60 seconds of rotation and every remote delivery within two minutes. Measure from saved source change to matching destination data.
- **SC-02** In a 4,100-namespace registry and CA pilot, every eligible copy updates in under two minutes. Migration causes zero missing-copy intervals, workload edits or required restarts.
- **SC-03** Payments rotates once for four consuming teams with zero consumer change requests and no manual copies.
- **SC-04** Fewer than 1% of pilot imports remain continuously unsynced for over ten minutes at each daily observation.
- **SC-05** In incident exercises, viewers correctly distinguish healthy delivery, missing publication, refusal and peer outage in all four cases without reading credentials.
- **SC-06** Corvel retires its replicator by v1.40 and at least three replicator projects publish migration guidance by beta, targeted for v1.41.

## Assumptions

- Alpha uses SecretImport to avoid confusion with SecretReference. Key mapping is rename-only. Export status answers usage questions. Per-namespace push names, a migration converter, a separate usage command and ServiceAccount-level recipients are deferred. External secret managers, new encryption and a graphical interface are outside scope.
- Owner control depends on trusted namespace provisioning. Operators must protect eligibility labels and authorize bootstrap on behalf of the source owner. Self-service namespace creation or labeling alone cannot grant access. Bootstrap requires an existing export. Explicit local names can authorize excluded namespaces for Pull.
- Local delisting controls future admission only. Bootstrap bindings also continue after expiry. Remote removal stops future refreshes and retains last good data. Remote status records the last confirmed delivery when available and distinguishes a fetch from confirmed delivery.
- Destination teams authorize adoption through an import or namespace push consent. Only unclaimed mutable Secrets are eligible. Existing ConfigMaps are conflicts. Migration assumes the prior writer has stopped. Adopted objects are retained because cleanup applies only to created objects.
- Peer trust is configured once per pair. Import-supplied trust settings cannot expand operator trust. Sensitive or unverified response content is omitted even within the diagnostic limit. Only material suitable for all destination ConfigMap readers should be shared with recipients able to choose that representation.
- Timing measures stored copies, excluding application reloads and outages. Pilot adoption milestones depend on partner participation.
