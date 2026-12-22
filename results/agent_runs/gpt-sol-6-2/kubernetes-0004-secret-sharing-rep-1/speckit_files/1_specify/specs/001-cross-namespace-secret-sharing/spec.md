# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: Detached checkout

**Created**: 2026-12-09

**Status**: Draft

**Input**: Cross-Namespace Secret Sharing PRD for SIG Auth and SIG Apps review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share and rotate a team credential (Priority: P1)

A Secret owner publishes selected keys and authorizes consumer namespaces. A consuming team declares an import and uses the resulting local Secret under its existing name.

**Why this priority**: Owners can rotate once while teams keep their existing workload references.

**Independent Test**: Publish a credential, import it into one authorized namespace, attempt a second import outside the grant, and rotate the source.

**Acceptance Scenarios**:

1. **Given** an authorized import, **when** the owner rotates the source, **then** the local Secret receives the new value under the same name.
2. **Given** a namespace outside the grant, **when** it requests a new import, **then** no data is delivered and the team receives an authorization failure.
3. **Given** an active import, **when** the owner removes its namespace from the consumer list, **then** the existing import continues syncing, the owner sees it as unlisted, and new imports are denied.
4. **Given** an active import, **when** its export is deleted and recreated under the same name, **then** the old import retains its last good data and reports the original export missing. Deleting the import removes its managed copy.

### User Story 2 - Migrate fleet-wide defaults (Priority: P2)

Platform operators push registry credentials to opted-in namespaces under the name workloads already use.

**Why this priority**: Operators can retire replicators without a gap in credential availability.

**Independent Test**: Stage a legacy copy in an opted-in namespace, authorize takeover, enable push, then create a second opted-in namespace.

**Acceptance Scenarios**:

1. **Given** an existing copy approved for takeover, **when** push starts, **then** the Secret is updated in place and remains available throughout migration.
2. **Given** a matching push export, **when** a namespace opts in, **then** it receives the configured representation within 10 minutes. Excluded namespaces and namespaces without opt-in receive nothing.

### User Story 3 - Consume selected text as a ConfigMap (Priority: P2)

A team publishes a CA bundle for consumers that read ConfigMaps.

**Why this priority**: Teams can rotate team-owned trust material without maintaining a parallel copy.

**Independent Test**: Publish only the certificate key from a multi-key Secret and import it as a ConfigMap under a renamed key.

**Acceptance Scenarios**:

1. **Given** explicitly approved text keys, **when** the import selects ConfigMap output and maps a key, **then** only approved text appears under the requested names.
2. **Given** an invalid mapping or unsupported value, **when** synchronization runs, **then** it reports failure and preserves the last good copy.

### User Story 4 - Consume from a connected cluster (Priority: P3)

A regional team imports credentials from an operator-connected peer that has granted access to the team's namespace.

**Why this priority**: Fleet teams can rotate shared credentials without distributing copies through CI.

**Independent Test**: Connect two peers, authorize one destination namespace, import and rotate a credential, then withdraw the remote grant.

**Acceptance Scenarios**:

1. **Given** a trusted connection and a current grant for the destination, **when** the source rotates, **then** the authorized destination receives the update within the remote rotation target.
2. **Given** a withdrawn grant, an untrusted endpoint or an unapproved redirect, **when** the import refreshes, **then** it receives no new data and retains its last good copy. Credentials are sent only to approved endpoints.

### User Story 5 - Diagnose sharing without Secret read access (Priority: P2)

An on-call engineer inspects synchronization status using namespace read access for sharing resources.

**Why this priority**: Support can distinguish stale copies, authorization failures and connection failures without handling credentials.

**Independent Test**: Inspect a successful import, delete its export, and inspect the failed refresh as a user with the view role.

**Acceptance Scenarios**:

1. **Given** successful synchronization, **when** support inspects the import, **then** it can see the synced condition, last sync time and source version without reading Secret values.
2. **Given** a failed remote fetch, **when** support inspects the import, **then** it sees a safe diagnostic distinguishing authorization, missing export, connectivity and TLS failures. Remote response content and credentials never appear.

### Edge Cases

- An import submitted before its export exists fails with a missing-export reason and may be retried. A bound import never switches to an export recreated under the same name.
- Source deletion, missing selected keys, duplicate mapped keys, incompatible target types and failed destination writes preserve the last good copy and surface a failure.
- Competing shares targeting the same object report a conflict. Deleting an import leaves independently created replacements intact.
- A namespace excluded by the operator cannot receive pushes or qualify via selectors. Explicit local pull grants remain available.
- Push eligibility loss stops updates and preserves the existing copy. An expired bootstrap window confers no independent grant.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — A namespaced SecretExport MUST reference a source Secret in its own namespace and default to sharing all keys unless an explicit subset is supplied.
- **FR-002** — Owners MUST be able to grant local access through explicit namespace names, a namespace label selector, or their union. An empty selector matches all namespaces except operator exclusions. An omitted selector grants no selector-based access.
- **FR-003** — Distribution MUST default to Pull. Push MUST deliver to matching, opted-in namespaces using one target name per export, defaulting to the source name. Operators MUST be able to configure exclusions, defaulting to kube-system, kube-public and kube-node-lease.
- **FR-004** — A SecretImport MUST name the export and local target and support optional key renaming. New local imports MUST be authorized at creation and bound to the specific export identity. Owners MUST authorize bootstrap in advance. A namespace younger than 15 minutes with the matching bootstrap label may qualify only under that authorization, and bootstrap-only updates stop when the window expires unless the owner has granted regular access.
- **FR-005** — Pull and push MUST support ordinary Secrets by default and ConfigMaps for approved UTF-8 text keys. ConfigMap delivery MUST require the owner to explicitly allow disclosure of the selected keys through ConfigMap permissions. Invalid transformations MUST fail before changing the destination.
- **FR-006** — Local copies MUST reflect changes to the source Secret and shared key set. Existing regular local pull bindings MUST continue syncing after delisting, show as unlisted and permit migration without an interruption. Export deletion MUST result in ExportMissing and retention of the last successful copy. Import deletion MUST remove only the object owned by that import.
- **FR-007** — Migration MUST support authorized in-place takeover of a compatible existing object. Takeover MUST require explicit authorization in the destination. A collision with another share MUST leave the existing object intact.
- **FR-008** — Remote sharing MUST require operator-established peer trust, an authenticated peer identity, and an owner grant naming the peer and destination namespace. Each fetch MUST recheck the grant. Remote definitions may be saved before peer authorization succeeds. Peer endpoints and optional custom roots MUST be operator-approved, with system roots used by default. Only up to three redirects within the approved peer configuration may be followed, with peer-bound credentials withheld from unapproved destinations. Remote copies MUST refresh every 60 seconds by default, configurable by operators.
- **FR-009** — Imports MUST expose synchronization condition, last successful sync time, source version and actionable failure reason and message. Exports MUST show current local consumers, their latest sync times and whether they remain listed. Remote errors MUST expose safe status and failure categories without exposing raw response bodies or credentials.
- **FR-010** — Namespace edit permissions MUST support creating, updating and deleting sharing declarations. Namespace view permissions MUST support inspecting them and their status. Materialized copies MUST follow normal destination access controls. Peer data access MUST require peer authorization independently of ordinary sharing resource permissions.
- **FR-011** — The command line MUST support creating exports and imports and describing import health. Operators MUST see sync counts by outcome, sync latency, remote fetch outcomes by peer and status, consumer counts by export namespace, share lifecycle events and audited writes attributable to the sharing controller.
- **FR-012** — The v1.39 alpha MUST be disabled by default behind CrossNamespaceSecretSharing. Operators MUST be able to disable reconciliation, and turning off the gate MUST leave materialized copies available. Alpha has no storage migration.

### Key Entities *(include if feature involves data)*

- **SecretExport** — Owner's source, key set, local and remote grants, delivery settings and consumer status.
- **SecretImport** — Consumer's export binding, destination name, representation, key mapping and sync status.
- **Materialized copy** — Local Secret or ConfigMap with identifiable ownership for updates and cleanup.
- **Trusted peer** — Operator-approved remote cluster identity, endpoints and trust configuration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — Under healthy pilot conditions, p99 elapsed time from source rotation to each eligible local copy updating is at most 60 seconds. Remote p99 is at most 120 seconds with the default refresh period.
- **SC-002** — All eligible copies in the Corvel pilot of approximately 4,100 namespaces receive a registry or CA rotation in under two minutes. Migration preserves the same workload references and causes zero missing-copy interruptions. Corvel targets replicator retirement by v1.40.
- **SC-003** — Hollin rotates its payments signing key with zero consumer pull requests.
- **SC-004** — Fewer than 1% of active pilot imports remain unsynced for more than 10 minutes. On-call testers with view permissions can identify the health or failure category in every acceptance scenario without access to Secret values.
- **SC-005** — At least three replicator projects document a migration path by the targeted v1.41 beta.

## Assumptions

- Alpha uses the name SecretImport, direct key renaming, one push target name per export, and export consumer status for usage discovery. Templating, per-namespace overrides, a usage discovery command, automated reflector migration and ServiceAccount-scoped consumers are outside alpha scope.
- Owner authorization takes precedence over consumer convenience. A namespace label alone cannot authorize bootstrap, and bootstrap-only bindings expire. Destination approval is required for takeover, and owners explicitly approve ConfigMap-readable keys. These conditions preserve control where a namespace or destination has broader access.
- Healthy sync targets assume reachable clusters and writable destinations. Remote access is reauthorized on every refresh, while grandfathering applies to established regular local pull bindings. Remote consumer status on the source is out of alpha scope because fetches alone cannot prove destination writes succeeded.
- Peer trust uses operator-approved endpoints and peer-bound credentials. Remote diagnostics expose sanitized status categories. These assumptions protect credentials and keep view-only diagnostics appropriate to the role.
- Namespace opt-in uses the existing push label from the PRD. Namespace creation and label changes follow existing cluster policy. Sources remain Kubernetes Secrets, and destination storage uses existing Secret and ConfigMap protections. External secret managers, additional encryption and a graphical interface are outside scope.
