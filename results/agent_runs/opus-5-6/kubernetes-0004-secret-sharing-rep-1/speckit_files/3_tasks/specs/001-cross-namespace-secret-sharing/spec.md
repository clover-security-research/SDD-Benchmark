# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and clusters) that need it consume an always-current copy — no more hand-copied registry credentials, no more replicator controllers with cluster-wide Secret write. Alpha in v1.39 behind `CrossNamespaceSecretSharing`, off by default."

> Where this specification and the PRD differ, this specification wins. Every difference is listed under [Changes from the PRD](#changes-from-the-prd) for the PRD authors to confirm.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a Secret with named namespaces (Priority: P1)

The payments team publishes `payments-signing-key` to `checkout` and `refunds` using the `edit` access it already has. The checkout team declares an import in its own namespace and its Pods mount an ordinary local Secret. No cluster admin is involved, and no namespace the payments team did not choose can obtain the value.

**Why this priority**: This is the core exchange. Everything else builds on it, and it replaces hand-copied Secrets by itself.

**Independent Test**: With two namespaces and two `edit` users, export a Secret from one, import it in the other, and run a Pod that mounts the result. Repeat from a third, unlisted namespace and confirm it obtains nothing.

**Acceptance Scenarios**:

1. **Given** an export in `payments` listing `checkout`, **When** a checkout editor creates an import for it, **Then** the target Secret appears in `checkout` with the shared keys and the import reports `Synced=True`.
2. **Given** an export limited to certain keys, **When** it is imported, **Then** only those keys are present, renamed as the import's key mapping requests.
3. **Given** an export that does not list `billing`, **When** a billing editor creates an import for it, **Then** creation is refused with an actionable message that does not reveal whether the export exists.
4. **Given** an existing import, **When** anyone tries to change which export it refers to, or switch it between local and remote, **Then** the change is refused.
5. **Given** a user who may create exports but may not read Secret `db-root`, **When** they create an export naming `db-root`, **Then** creation is refused.
6. **Given** a Secret already named as the import's target that the import did not create, **When** the import does not opt in to adoption, **Then** the existing Secret is untouched and the import reports `TargetConflict`.

---

### User Story 2 - Rotate once, and stop sharing when the owner says so (Priority: P1)

The payments owner changes the source Secret once and every current consumer has the new value within a minute. When the owner removes a consumer, that consumer's running Pods are not disrupted, but it receives no later values. Rotating after removal therefore ends its access.

**Why this priority**: Rotation lag is the main partner complaint, and the owner's decision has no force unless removal takes effect.

**Independent Test**: Rotate a source Secret with two consumers and time propagation. Remove one consumer, rotate again, and confirm that only the remaining consumer gets the newest value while the removed one keeps its old copy.

**Acceptance Scenarios**:

1. **Given** synced imports, **When** the source Secret changes, **Then** each local copy matches within 60 seconds (p99).
2. **Given** a synced import in `refunds`, **When** the owner removes `refunds` from the consumers and then rotates, **Then** the `refunds` copy still exists with its earlier value, never receives the new value, and the import reports `NotAConsumer`.
3. **Given** that removed consumer, **When** the owner views the export, **Then** `refunds` appears as `listed: false` with its last sync time until its import is deleted.
4. **Given** a removed consumer, **When** the owner lists it again, **Then** syncing resumes without the consumer recreating anything.
5. **Given** a synced import, **When** the export is deleted, **Then** the copy remains and the import reports `ExportMissing`.
6. **Given** an export deleted and recreated with the same name, **When** an old import is evaluated, **Then** it does not attach to the new export.

---

### User Story 3 - Push platform credentials to every namespace (Priority: P2)

The platform team pushes the registry pull secret and CA bundle to every accepting namespace, including ones created later, under the names their replicator used. They move off the replicator in one change, with no Pod spec changes and no window without the Secret. Ordinary app teams cannot use push to write into other teams' namespaces.

**Why this priority**: This is the largest partner's main need, but it depends on the export and sync behavior of Stories 1 and 2.

**Independent Test**: Designate a push source namespace, pre-create replicator-style copies, push with adoption enabled, and confirm the copies stay present throughout and then follow rotation. Attempt the same push from a non-designated namespace and confirm nothing is written.

**Acceptance Scenarios**:

1. **Given** a designated push source and an export to all namespaces, **When** a new namespace is created with `sharing.k8s.io/accept-push: "true"`, **Then** it receives the Secret without further action.
2. **Given** a non-designated namespace, **When** its editor creates a push export matching all namespaces, **Then** nothing is written anywhere and the editor sees why.
3. **Given** existing copies with the target name, **When** a designated source pushes with adoption enabled, **Then** each copy is updated in place and is never absent.
4. **Given** an existing Secret with the target name, **When** the push does not enable adoption, **Then** the Secret is unchanged and the export reports a conflict for that namespace.
5. **Given** a namespace that is excluded or lacks the accept label, **When** a push export matches all namespaces, **Then** nothing is written there.

---

### User Story 4 - Diagnose an import without seeing values (Priority: P2)

An on-call engineer with `view` checks whether an import is healthy, when it last synced, and why it failed, without being able to read any shared value.

**Why this priority**: Without it, sync failures go to platform teams, but sharing works before it is polished.

**Independent Test**: As a `view` user, describe imports in healthy and failed states and identify each cause. Search every status, event, log and metric for a known marker value and find none.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** the engineer describes it, **Then** they see `Synced=True`, the last sync time and the source version.
2. **Given** a failed import, **When** they describe it, **Then** they see a specific reason and a next step.
3. **Given** a remote peer that returns arbitrary text in an error, **When** the import fails, **Then** the message has the HTTP status and a cause category, but none of the returned text.

---

### User Story 5 - Consume a bundle as a ConfigMap (Priority: P3)

The observability team imports a CA bundle as a ConfigMap for tools that cannot read Secrets. The Secret's owner has explicitly said those particular keys may be exposed that way, because ConfigMaps are readable by far more people.

**Why this priority**: It removes a duplicate copy for one class of tools; other consumers can use a Secret.

**Independent Test**: Import as a ConfigMap from an export that permits it and from one that does not. The first succeeds and the second writes nothing.

**Acceptance Scenarios**:

1. **Given** an export naming `ca.crt` and permitting ConfigMaps, **When** it is imported as a ConfigMap, **Then** a ConfigMap containing only `ca.crt` is created.
2. **Given** an export that does not permit ConfigMaps, **When** a consumer requests one, **Then** no ConfigMap is written and the reason is reported.
3. **Given** an export that shares all keys, **When** its owner tries to permit ConfigMaps, **Then** the change is refused with a request to name the keys.

---

### User Story 6 - Share across connected clusters (Priority: P3)

A regional team imports a CDN credential from `edge` in `eu-central`, which its operator has connected. The team names the peer by its cluster ID. The operator alone decides where that ID leads.

**Why this priority**: Valuable to fleets, but it has the largest trust surface and is independent of single-cluster use.

**Independent Test**: Connect two clusters, share to one namespace in the peer, and confirm import and rotation. Confirm that an unregistered cluster ID, an unlisted namespace and a token from any other ServiceAccount are all refused.

**Acceptance Scenarios**:

1. **Given** a connected peer whose export lists this cluster and namespace, **When** the team imports it, **Then** the local copy appears and later rotations arrive within 2 minutes.
2. **Given** a cluster ID the operator has not registered, **When** an import names it, **Then** no network request is made and the import reports `UnknownPeer`.
3. **Given** a user in the consuming cluster who can mint tokens for their own ServiceAccount, **When** they call the peer directly with one, **Then** the peer refuses it.
4. **Given** a token sent to peer B, **When** B presents it to peer C, **Then** C refuses it.
5. **Given** a peer that redirects to an endpoint the operator has not approved, **When** the import syncs, **Then** the redirect is not followed and no credential is sent there.
6. **Given** an unreachable peer, **When** a sync is due, **Then** the last copy is kept, the import reports `RemoteUnavailable`, and syncing resumes on recovery.

---

### User Story 7 - Create a namespace and its imports in one GitOps commit (Priority: P3)

A team commits a new namespace and its imports together, before the owner has listed it. The commit applies cleanly, the import waits, and data arrives once the owner approves.

**Why this priority**: It removes a setup-order problem; teams can otherwise retry.

**Independent Test**: Apply a labelled new namespace and an import for an export that does not list it. Confirm that the import exists with no data, then list the namespace and confirm it syncs.

**Acceptance Scenarios**:

1. **Given** a namespace under 15 minutes old labelled `sharing.k8s.io/bootstrap-from: payments`, **When** an import from `payments` is created there, **Then** it is accepted, reports `AwaitingApproval`, and no data is delivered.
2. **Given** that waiting import, **When** the owner lists the namespace, even after 15 minutes, **Then** it syncs without being recreated.
3. **Given** an older namespace or one without the label, **When** an import is created for an export that does not list it, **Then** creation is refused.

### Edge Cases

- **Source Secret deleted or a named key is missing**: keep the last good copy, report `SourceMissing` or `KeyMissing`, write no partial result, and resume when it is fixed.
- **Local copy edited or deleted by hand**: restore it from the source while the consumer is still authorized.
- **Two imports, or an import and a push, claim the same target**: the first keeps it; the other reports `TargetConflict`.
- **Key mapping sends two keys to one name**: refuse where detectable at creation; otherwise report it and write nothing.
- **Content that cannot be stored as requested**, such as non-text values in ConfigMap `data`, keys missing for a typed Secret, or excess size: write nothing and name the offending key or limit.
- **Source Secret type changes**: Secret types cannot be changed in place, so the consumer's copy is replaced and the brief gap is recorded as an event.
- **A copy is itself exported**: refuse, so consumers cannot extend sharing or create loops.
- **A namespace is deleted and recreated by someone else under a listed name**: it is a listed consumer, because namespaces are identified by name. Owners should remove retired names; documentation must say so.
- **Feature disabled while objects exist**: copies remain ordinary objects, and deletion of imports or namespaces never hangs waiting for the controller.
- **Very large consumer sets**: the export's status stays within object size limits (FR-008).

## Requirements *(mandatory)*

Names in `code font` are part of the user-facing interface defined by the PRD.

### Functional Requirements

#### Exports

- **FR-001**: A `SecretExport` MUST name a source Secret in its own namespace (`spec.secretName`) and MAY limit sharing to named keys (`spec.keys`; default all).
- **FR-002**: On creating an export, or changing the Secret it names, the system MUST verify that the requester may read that Secret, and refuse otherwise.
- **FR-003**: `spec.consumers` MUST accept explicit namespaces, a namespace selector, or both, combined as a union. An omitted selector MUST match nothing. An empty selector (`{}`) MUST match all non-excluded namespaces, and MUST be refused alongside explicit namespaces because the intent is contradictory.
- **FR-004**: Consumer selectors MUST only use label keys the operator has declared trustworthy. The default MUST be only the system-maintained namespace name label (`kubernetes.io/metadata.name`). Other keys MUST be refused with a message naming the key and the setting. An empty selector uses no keys and is unaffected.
- **FR-005**: The system MUST refuse to share ServiceAccount token Secrets, bootstrap token Secrets, and copies produced by this feature.
- **FR-006**: `spec.distribution` MUST be `Pull` (default) or `Push`. Listed consumers MAY also import from a `Push` export.
- **FR-007**: `spec.remoteConsumers` MUST list permitted peers by cluster ID, each with explicit namespaces. Remote access MUST NOT be implied by `spec.consumers`.
- **FR-008**: `status.consumers` MUST show each local namespace importing or receiving the export, its last sync time and whether it is `listed`. It MUST also give total counts. Above 1,000 entries it MUST truncate visibly, showing unlisted and failing consumers first.

#### Imports

- **FR-009**: A `SecretImport` MUST name an export (`spec.exportRef`) and a local target (`spec.targetName`), and MAY rename keys (`spec.keyMapping`). Unmapped keys keep their names.
- **FR-010**: Creating a local import MUST be refused unless its namespace is a consumer of the export, except as FR-013 allows. The refusal MUST be identical for a missing export and one that does not include the namespace.
- **FR-011**: The system MUST bind an import to the identity (`spec.exportUID`) of its export: at creation for a local import, at approval for a waiting one, and at first successful fetch for a remote one. Values supplied by users MUST NOT be trusted. A recreated export has a new identity and MUST NOT satisfy an old import.
- **FR-012**: `exportRef`, `exportUID` once set, `source`, `targetName` and `as` MUST be immutable to users.
- **FR-013**: In a namespace less than 15 minutes old labelled `sharing.k8s.io/bootstrap-from: <namespace>`, an import from that namespace MUST be accepted without approval, but MUST receive no data until the owner's export includes the importing namespace. The label MUST NOT grant access to data.
- **FR-014**: On import creation, the system MUST verify that the requester may create and update the target kind (Secret or ConfigMap) in that namespace.

#### Authorization at sync time

- **FR-015**: The controller MUST check current authorization immediately before every delivery, local, pushed or remote. It MUST NOT rely on the check at creation, and MUST deliver nothing if it cannot determine authorization.
- **FR-016**: When a namespace stops being a consumer for any reason (removed, selector no longer matches, or accept label withdrawn), delivery MUST stop within 60 seconds. The existing copy MUST be kept unchanged, the import MUST report `NotAConsumer`, and the export MUST show `listed: false` while an import or previously pushed copy remains.
- **FR-017**: Restoring the namespace as a consumer MUST resume delivery automatically.

#### Local copies

- **FR-018**: Copies MUST carry only the shared data and the source's Secret type. Source labels and annotations MUST NOT be copied. Copies MUST carry `sharing.k8s.io/managed-by: secret-sharing-controller` and identify the export or import responsible.
- **FR-019**: Ownership of a copy MUST be established by a verifiable link to the specific import or export. The `managed-by` label alone MUST NOT authorize overwriting or deleting an object.
- **FR-020**: An existing object that the import or export does not own MUST NOT be modified unless adoption is explicitly enabled on that import or push export (default off).
- **FR-021**: Adoption MUST update the object in place without a period of absence, and emit an `Adopted` event. It MUST be refused with `TargetConflict` if the object is managed by another import or export, is immutable, is a ServiceAccount or bootstrap token, or has a different Secret type.
- **FR-022**: Deleting an import MUST delete a copy it created, and MUST keep an adopted object, releasing it from management. Deletion MUST complete even if the controller is not running.
- **FR-023**: Deleting an export or its source Secret MUST leave all copies in place with their last data; imports report `ExportMissing` or `SourceMissing`.

#### ConfigMap representation

- **FR-024**: `spec.as` MUST be `Secret` (default) or `ConfigMap`; push exports offer the same choice.
- **FR-025**: ConfigMap delivery MUST require the owner's explicit permission on the export (default off), for local, pushed and remote consumers alike. Permission MUST only be accepted when `spec.keys` names the shared keys. Withdrawing it MUST stop updates to existing ConfigMaps as in FR-016.
- **FR-026**: Documentation and command help MUST warn that ConfigMaps are readable with `view` access and may not be encrypted at rest.

#### Push

- **FR-027**: Push MUST only take effect for exports in namespaces the operator has designated as push sources (default none). Exports elsewhere MUST write nothing and report why. Designation MUST NOT be possible with namespace-level access.
- **FR-028**: Pushed copies MUST only be written to namespaces that match the consumers, carry `sharing.k8s.io/accept-push: "true"`, and are not excluded. The target name defaults to the source name.
- **FR-029**: A namespace that begins to qualify MUST receive the pushed copy within 60 seconds.

#### Peer clusters

- **FR-030**: Peers MUST be registered by the operator, each with a cluster ID, server address, trust roots and any approved redirect endpoints. Imports MUST name a peer by `clusterID` only and MUST NOT supply addresses or trust roots.
- **FR-031**: The controller MUST contact only registered endpoints, over TLS with server identity verified. It MUST follow at most 3 redirects, only to endpoints approved for that peer, and MUST NOT send credentials anywhere else.
- **FR-032**: Each peer credential MUST be valid for exactly one destination cluster and at most 1 hour. A credential MUST NOT be reused across peers.
- **FR-033**: The serving cluster MUST accept only the peer's `secret-sharing-controller` identity, not other identities from the same issuer. If the peer setup does not establish that identity, requests MUST be refused.
- **FR-034**: The serving cluster MUST derive the calling cluster from the authenticated identity, and return data only if `remoteConsumers` lists that cluster and the stated namespace. Missing and unshared exports MUST be indistinguishable to the caller.
- **FR-035**: `secretexports/data` MUST be read-only, granted by default only to the peer group, and absent from all aggregated roles. Its contents MUST never appear in audit records, whatever the audit policy.
- **FR-036**: Remote imports MUST refresh every 60 seconds by default (`--secret-sharing-remote-sync-period`), back off from failing peers, and not delay local sharing.

#### Observability

- **FR-037**: Import status MUST expose `Synced`, `lastSyncTime` and `sourceResourceVersion`, and on failure a distinct machine-readable reason and an actionable message.
- **FR-038**: Remote failure messages MUST include the HTTP status, when there is one, and a cause category: connection, TLS, peer authentication, not found or not shared, redirect refused, or peer error. They MUST NOT include response bodies or redirect addresses.
- **FR-039**: Shared values and peer credentials MUST NOT appear in status, events, logs, metrics or error messages.
- **FR-040**: Events MUST be emitted for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted` and `TargetConflict`, on state changes rather than every sync.
- **FR-041**: Metrics MUST cover sync results, sync latency, remote fetches by peer and code, and consumer counts, as named in PRD §11.

#### Permissions and operation

- **FR-042**: The standard `edit` role MUST gain create, update, patch and delete on exports and imports; `view` MUST gain get, list and watch, including status. Neither may write status.
- **FR-043**: The controller MUST hold only the permissions this feature needs, and may request tokens only for its own ServiceAccount.
- **FR-044**: The feature MUST be controlled by the `CrossNamespaceSecretSharing` gate, alpha and off by default. With the gate off, existing cluster behavior MUST be unchanged; turning it off MUST leave copies as ordinary objects.
- **FR-045**: Operators MUST be able to set excluded namespaces (`--secret-sharing-excluded-namespaces`; default `kube-system,kube-public,kube-node-lease`). These never match a selector or receive pushes, but an owner MAY name one explicitly for pull.
- **FR-046**: `kubectl` MUST support creating exports and imports, and describing both without showing values.
- **FR-047**: Operator documentation MUST cover peer setup including the identity restriction in FR-033, push source designation, trustworthy selector labels, replicator migration, and ending a consumer's access (remove, then rotate).

### Key Entities

- **SecretExport**: The owner's statement of what is shared and with whom. It belongs to the source Secret's namespace and has consumers, a distribution mode, ConfigMap permission and consumer status.
- **SecretImport**: A consuming namespace's request for one export, bound to that export's identity, with a target, representation and sync status.
- **Local copy**: The Secret or ConfigMap in a consuming namespace, owned by exactly one import or push export and subject to that namespace's ordinary access rules.
- **Consumer**: A namespace, local or in a peer cluster, that the owner currently permits.
- **Peer cluster**: An operator-registered cluster with an ID, approved endpoints and trust roots.
- **Push source**: A namespace the operator trusts to write into accepting namespaces.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 99% of source changes reach every current consumer in the same cluster within 60 seconds, and in connected clusters within 2 minutes.
- **SC-002**: A registry or CA rotation reaches all 4,100 namespaces of the largest design partner in under 2 minutes, down from 3 hours 40 minutes.
- **SC-003**: Two teams with only standard namespace editing access can complete a first share in under 5 minutes with no administrator action.
- **SC-004**: In adversarial testing, no action available to a consuming team or an unrelated namespace creator yields a value the owner did not share with that namespace.
- **SC-005**: In 100% of tests, a removed consumer receives no value set more than 60 seconds after removal, and no running workload loses its existing copy.
- **SC-006**: Migrating existing replicated copies causes zero workload restarts, zero workload definition changes and zero moments when a copy is absent.
- **SC-007**: No existing object is overwritten in any test where adoption was not explicitly enabled.
- **SC-008**: A read-only engineer can identify the cause of each documented failure from status alone in under 2 minutes, with no shared value visible.
- **SC-009**: Fewer than 1% of approved imports in pilot fleets remain unhealthy for more than 10 minutes.
- **SC-010**: A key rotation shared with four teams requires zero changes by those teams.

## Assumptions

### Changes from the PRD

These were decided without the PRD authors and need their confirmation. Most follow from G1: "The owner decides… Nothing a consuming team does can widen that list."

| PRD | Decision here | Why |
|-----|---------------|-----|
| §10.3: bootstrap label lets a new namespace import before it is listed | The import is accepted but waits without data (FR-013) | Partners let teams create and label their own namespaces, so anyone could read any export by naming its namespace in a label. The GitOps commit still applies cleanly, but the first sync waits for the owner. |
| FR-11: removed consumers keep following the export | They keep the last copy but get no updates (FR-016) | Otherwise an owner cannot end access even by rotating. Nothing is deleted from under running Pods, which is what partners asked for. |
| FR-2: selector over any Namespace label | Only operator-trusted label keys (FR-004) | Self-service creators can choose their labels, and so select themselves. |
| §6.4: example has explicit namespaces plus `namespaceSelector: {}` | Combination refused (FR-003) | As written, the example shares a signing key with every namespace. |
| FR-3, §8: any `edit` user can push to any accepting namespace | Operator designates push sources (FR-027) | The accept label is in every partner's namespace template, so any app team could plant or replace Secrets cluster-wide. Ordinary pull sharing still needs no ticket. |
| §7: an existing Secret is always taken over | Explicit opt-in, with safeguards (FR-020, FR-021) | A name collision would silently destroy an unrelated credential. Migration needs one extra field. |
| FR-7: consumer may choose ConfigMap | Owner must permit it and name the keys (FR-025) | `view` users can read ConfigMaps but not Secrets, so a consumer could expose a private key to them. |
| FR-8: import supplies `server` and `caBundle` | Operator registers peers; imports use `clusterID` (FR-030) | An editor could direct the control plane, with its credential, to a server of their choosing or an internal address. |
| FR-8: follow up to 3 redirects | Only to approved endpoints (FR-031) | Same risk, triggered by the remote end. |
| §9: one token for all peers | One credential per destination (FR-032) | Any peer could replay the token to another and collect that cluster's shares. |
| §9: trust the peer's token issuer | Trust only its controller identity (FR-033) | `edit` users can mint tokens for ServiceAccounts in their namespace, with any audience, so they could impersonate the whole cluster. |
| §11: first 512 bytes of the response in status | HTTP status and cause category (FR-038) | Raw responses may hold sensitive content, and `view` users read status. Categories still separate the cases the PRD lists. |
| §6.2: consumer check only at creation | Checked before every delivery; reference immutable (FR-012, FR-015) | An edited import or changed consumer list would otherwise bypass the check. |

### Other decisions

- **Trust boundaries**: Cluster admins and the control planes of connected clusters are trusted. A serving cluster relies on its peer to state the consuming namespace truthfully, so a compromised peer can obtain anything shared with any namespace in that peer, but nothing shared only with others.
- **What sharing cannot undo**: A consumer has seen the values it received and can copy them elsewhere. Ending access means removing the consumer and rotating.
- **Requester checks** (FR-002, FR-014) were added so narrow custom roles cannot use exports or imports to read or write Secrets they otherwise could not. Holders of `edit` pass both.
- **Visibility**: `view` users can see Secret names, key names and consumer lists, but not values. This is accepted for debuggability.
- **Remote consumers** are not listed in the export's status in alpha; peer reads appear in the serving cluster's audit log, without contents.
- **Push follows the 60-second target** for newly qualifying namespaces, rather than the PRD's 10-minute resync, so new namespaces are usable promptly.
- **PRD open questions**: the name stays `SecretImport`; no key templating; `status.consumers` suffices without a `who-uses` command; no per-namespace push names; ServiceAccount-level consumers wait for beta.
- **Setting names and formats** for peers, push sources and trusted label keys, and names for the new adoption and ConfigMap permission fields, are left to planning and API review.

### Scope and dependencies

- **Out of scope**: external secret managers, new encryption, ServiceAccount-level sharing, a graphical UI, and the stretch-goal `kubectl sharing migrate` command.
- **Dependencies**: existing structured authentication configuration and ServiceAccount token issuance. Peers must be able to validate each other's issuer and reach the registered endpoints.
- **Schedule**: alpha targets v1.39 (enhancements freeze 2027-02-05, code freeze 2027-03-19) and needs an accepted KEP and API review. Beta targets v1.41.
- **Governance**: the project constitution is an unfilled template, so the repository's `AGENTS.md` rules apply.
