# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Detached checkout, feature 001-cross-namespace-secret-sharing
**Created**: 2026-12-24
**Status**: Draft for SIG Auth and SIG Apps review
**Input**: Cross-Namespace Secret Sharing PRD, targeting v1.39 alpha and v1.41 beta

Owners publish selected Secret values once. Consumers use ordinary local objects under existing names. Rotation should require no consumer edits, including across connected clusters.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share and rotate a signing key (Priority: P1)

Payments grants checkout and refunds access. Each team declares its own import alongside its workload.

**Why this priority**: This replaces manual copies while keeping the owner in control of new recipients.

**Independent Test**: Publish two of three keys, import from checkout, try from an unlisted namespace, then rotate and compare local copies.

**Acceptance Scenarios**:

1. **Given** checkout is listed, **when** it imports under its existing Secret name with one key renamed, **then** its Pod can use exactly the two approved keys.
2. **Given** an absent export or unauthorized namespace, **when** a local import is submitted, **then** creation fails with a reason and leaves no copy. Retrying after publication and approval succeeds.
3. **Given** checkout already imports, **when** payments removes checkout and rotates, **then** the existing import updates, the owner sees `listed: false`, and a second import is denied.
4. **Given** a synced copy, **when** the export is deleted, **then** the copy remains with an ExportMissing import condition. Deleting the import removes its managed copy.

### User Story 2 - Replace a registry replicator (Priority: P1)

The platform team distributes registry credentials under the name workloads already use.

**Why this priority**: A missing credential during migration can interrupt image pulls across thousands of namespaces.

**Independent Test**: Push to an opted-in namespace with an existing migration target, a new opted-in namespace, an excluded namespace and one without consent.

**Acceptance Scenarios**:

1. **Given** an approved migration target, **when** distribution starts, **then** the same object receives the new data and an Adopted event without a gap or restart.
2. **Given** a matching namespace, **when** it opts in, **then** it receives the copy within ten minutes. Excluded and unlabelled namespaces receive nothing.

### User Story 3 - Deliver a team trust bundle (Priority: P2)

Observability needs a readable ConfigMap for its collector.

**Why this priority**: This eliminates a separately maintained bundle.

**Independent Test**: Deliver a certificate from a Secret that also contains a private key.

**Acceptance Scenarios**:

1. **Given** only the certificate is exported for public reading, **when** imported or pushed as a ConfigMap, **then** the collector reads the current certificate as text and the private key is absent.

### User Story 4 - Share across regions (Priority: P2)

A regional team imports CDN credentials from the edge namespace in eu-central after operators connect the clusters.

**Why this priority**: A single rotation replaces repeated fleet deployments.

**Independent Test**: Connect two clusters, rotate a shared credential, interrupt connectivity and restore it.

**Acceptance Scenarios**:

1. **Given** an approved cluster and namespace, **when** the owner rotates, **then** the regional copy updates within two minutes under healthy conditions.
2. **Given** an unavailable peer, **when** refresh fails, **then** the last copy remains and the import reports RemoteUnavailable. Refresh resumes automatically on recovery.
3. **Given** an unlisted cluster or namespace, **when** it requests data, **then** it receives no values and the import reports NotAConsumer.

### User Story 5 - Diagnose a stale copy (Priority: P1)

Support checks freshness without permission to read Secrets.

**Why this priority**: Teams need to distinguish failed delivery from a workload still using an old value.

**Independent Test**: With view access alone, describe a healthy import and one with a failed peer connection.

**Acceptance Scenarios**:

1. **Given** both imports, **when** support inspects them, **then** it can identify the last successful sync, source version and failure category without seeing credentials or accessing control-plane logs.

### Edge Cases

- At exactly 15 minutes a namespace loses bootstrap eligibility. Recreating a namespace under the same name cannot inherit an existing binding.
- A missing source, missing selected key, duplicate mapped name, invalid text or immutable destination must leave the last good copy intact and report the specific problem. Retry after correction.
- A same-name replacement export requires a new binding. A replacement destination owned by someone else must survive import deletion.
- If two deliveries claim one target, preserve the established owner and report the conflict. Never overwrite the source itself.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A SecretExport must name a Secret in its own namespace. Share all keys by default or exactly the selected subset. Successful refreshes must remove obsolete keys.
- **FR-002**: Local eligibility must be the union of named namespaces and a namespace label selector. An omitted selector matches none, an empty selector matches all eligible namespaces. Only owner or operator controlled labels may grant access. Exclusions override selector matches and all pushes.
- **FR-003**: Pull is the default. On local SecretImport creation, check the export namespace and name, distribution and current eligibility. Bind the approved export's unique identity immutably. Reject unauthorized requests immediately. Changes to source, destination or sharing mode require fresh approval.
- **FR-004**: For GitOps setup, allow a namespace younger than 15 minutes with `sharing.k8s.io/bootstrap-from` naming the owner to use an owner-approved bootstrap grant. Age and label alone confer no access. Record bootstrap recipients as unlisted until listed.
- **FR-005**: Imports must specify a local target name and may rename selected keys one to one after filtering. Both imports and pushes default to Secret, preserving compatible Secret types including registry credentials. ConfigMap delivery requires owner consent for text disclosure and writes text entries only.
- **FR-006**: Push must deliver automatically to matching namespaces carrying `sharing.k8s.io/accept-push: "true"`. Use one target name per export, defaulting to the source name. Pick up new matches within ten minutes. Stop updates on lost eligibility or consent and retain the last copy.
- **FR-007**: Mark managed copies with `sharing.k8s.io/managed-by: secret-sharing-controller`. Adopt approved existing Secrets in place, replace their data and maintain subsequent rotations. Verify ownership independently of the label before replacement or deletion.
- **FR-008**: Newly eligible namespaces may import immediately. Existing local imports continue receiving rotations after delisting until deleted. Show every active recipient, cluster where relevant, current listed state and last successful sync on the export. Distinguish retained unlisted recipients from new grants.
- **FR-009**: Export deletion must stop delivery, retain copies and report ExportMissing on imports. Import deletion must remove only its own managed target, including adopted targets.
- **FR-010**: Operators must connect trusted peers once per pair. Remote imports identify the peer by cluster ID, secure server address and optional trust bundle, defaulting to system roots. Admit without contacting the peer. Require operator-approved destinations and trust settings throughout up to three redirects. Never send credentials outside the approved peer.
- **FR-011**: Only authenticated sharing peers may retrieve export data. Verify calling cluster and consuming namespace against the owner's explicit remote cluster and namespace pairs on every fetch. Return only selected keys. Denial stops refresh while preserving prior data. Refresh every 60 seconds by default, configurable via `--secret-sharing-remote-sync-period`.
- **FR-012**: Namespace editors must be able to create, update, patch and delete exports and imports within their authority. Require source read authority for publication and destination write authority for imports. Viewers may get, list and watch both resources and status. Neither role gains peer data access. Local objects follow normal namespace permissions.
- **FR-013**: Support declarative management, `kubectl create secretexport`, `kubectl create secretimport` and describe output for both. Imports must show Synced, lastSyncTime, sourceResourceVersion and actionable failure reason and message. Failed attempts must not advance successful sync information.
- **FR-014**: Report Synced, ExportMissing, NotAConsumer, RemoteUnavailable and Adopted events on applicable sharing resources. Include remote HTTP status and up to 512 bytes of safe diagnostic text or a connection or trust failure description. Omit untrusted body content unless verified safe. Never expose values or tokens in diagnostics.
- **FR-015**: Operators must be able to measure sync counts by result, latency, peer fetches by cluster and response code, and consumer counts by exporting namespace. Sharing writes must be attributable to the sharing controller in audit records.
- **FR-016**: `CrossNamespaceSecretSharing` must default off. Enabling it on the API server and controller manager enables sharing by default with independent controller opt-out. Disabling stops synchronization and leaves ordinary copies intact without storage migration. Both components must honor `--secret-sharing-excluded-namespaces`, defaulting to kube-system, kube-public and kube-node-lease.

### Key Entities

- **SecretExport** represents an owner's publication, allowed keys, distribution mode, recipient policy and delivery history.
- **SecretImport** represents one consumer's binding to a local or peer publication, rendering choices and freshness record.
- **Managed copy** is a destination Secret or ConfigMap associated with one delivery and subject to local access rules.
- **Peer** is an operator-connected cluster whose identity distinguishes identically named namespaces across regions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Under healthy pilot conditions, 99% of local deliveries reflect a source rotation within 60 seconds. Every connected remote destination updates within 120 seconds at default settings.
- **SC-002**: Across Corvel's 4,100 namespaces, all eligible registry and CA copies rotate in under two minutes with zero missing-object intervals, workload edits or migration-induced restarts. Corvel retires its replicator by v1.40.
- **SC-003**: Hollin completes a payments rotation with zero consumer pull requests. At least three replicator projects publish migration guidance by beta.
- **SC-004**: Fewer than 1% of pilot imports remain unsynced continuously for over ten minutes in each daily observation period.
- **SC-005**: In pilot exercises, support correctly distinguishes missing publication, denied access and peer outage in all three cases without Secret access. No denied test recipient obtains values.

## Assumptions

- Alpha uses SecretImport to avoid confusion with SecretReference. Consumer status suffices for usage lookup. Templating, per-namespace push names, automatic reflector conversion, a UI and ServiceAccount-level grants are deferred. Existing storage protection and external secret managers remain unchanged.
- Owner control takes precedence over self-service bootstrap. Namespace provisioning must protect grant-bearing labels. GitOps retries missing exports. Explicitly named excluded namespaces may pull. Delisting is deliberately not revocation for existing local imports. Owners must delete the export to stop all such updates.
- Push consent covers new objects. In-place adoption additionally requires destination approval for that specific target and publication. ConfigMap readers may include viewers, so the owner must explicitly approve the exposed key set. These safeguards narrow the PRD's automatic adoption and representation choices.
- Fleet operators vouch for peer identity, destinations and namespace assertions. Remote status uses last successful delivery to the peer as its observable sync time. Remote diagnostics favor confidentiality over verbatim response excerpts.
- Timing runs from source change to local object availability, excluding application reload. Pilot measurements assume healthy connectivity unless testing failures. Daily reliability uses distinct imports observed that day and carries ongoing failures across midnight.
