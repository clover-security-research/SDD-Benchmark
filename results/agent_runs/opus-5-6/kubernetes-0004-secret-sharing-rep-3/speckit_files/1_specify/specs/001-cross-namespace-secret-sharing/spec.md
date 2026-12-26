# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): Publish a Secret once from the namespace that owns it, and let the namespaces (and clusters) that need it consume an always-current copy — no more hand-copied registry credentials, no more replicator controllers with cluster-wide Secret write."

> This specification departs from the PRD in several places where the PRD's own goals conflict, mostly with G1 ("the owner decides"). Each departure is listed with its reason under [Departures from the PRD](#departures-from-the-prd) and should be confirmed by the PRD owners.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a Secret with named namespaces (Priority: P1)

The payments team publishes `payments-signing-key` to `checkout` and `refunds`. The checkout team declares an import in its GitOps repo and its Pods keep mounting an ordinary Secret from their own namespace. Neither team files a ticket. (PRD stories 1 and 2.)

**Why this priority**: This is the smallest slice that replaces hand-copying, and every other story builds on it.

**Independent Test**: With two namespaces and `edit`-level users in each, create an export and an import and confirm that the copy appears. Confirm that a third, unlisted namespace gets nothing.

**Acceptance Scenarios**:

1. **Given** an export in `payments` listing `checkout`, **When** a checkout user with `edit` creates a matching import, **Then** the shared keys appear in `checkout` under the requested name and the import reports `Synced=True`.
2. **Given** an export that does not list `marketing`, **When** a marketing user creates an import for it, **Then** creation is rejected with an actionable message and no data is written.
3. **Given** an export that does not exist, **When** any user creates an import for it, **Then** the message is the same as in scenario 2, so it does not reveal which exports exist.
4. **Given** an export limited to a subset of keys, **When** a consumer imports it with a key mapping, **Then** only the permitted keys arrive, under the mapped names.
5. **Given** a synced import, **When** the consumer tries to point it at a different export or source, **Then** the change is rejected.
6. **Given** a user who may create exports but may not read the source Secret, **When** they create an export of it, **Then** creation is rejected.
7. **Given** a new namespace labelled by its creator to claim a relationship with `payments`, **When** it tries to import an export that does not list it, **Then** it is rejected, regardless of the namespace's age or labels.
8. **Given** an owner lists a namespace that does not exist yet, **When** that namespace and its import are later created together, **Then** the first sync succeeds.

---

### User Story 2 - Rotate once, and stop sharing when asked (Priority: P1)

The payments owner rotates the key once and every current consumer has it within a minute. When the owner removes a consumer, that consumer's running Pods keep the copy they have, but receive no later values. (PRD story 6.)

**Why this priority**: Rotation lag is the main pain partners reported. Removing a consumer has to mean something, or an owner can never cut off a former consumer by rotating.

**Independent Test**: Rotate a source Secret with several consumers and time the updates. Remove one consumer, rotate again, and confirm that it retains the previous value while the others update.

**Acceptance Scenarios**:

1. **Given** synced consumers, **When** the source Secret changes, **Then** every listed consumer has the new value within 60 seconds (p99).
2. **Given** a synced consumer, **When** the owner removes it from the export, **Then** its existing copy is not deleted or altered, its import reports `Synced=False` with reason `NotAConsumer`, and the export shows it with `listed: false`.
3. **Given** a removed consumer, **When** the source Secret is rotated, **Then** the removed consumer never receives the new value.
4. **Given** a removed consumer, **When** the owner lists it again, **Then** syncing resumes without the import being recreated.
5. **Given** a synced import, **When** the export is deleted, **Then** the import reports `ExportMissing` and keeps its last synced data.
6. **Given** a synced import, **When** the source Secret or a selected key disappears, **Then** consumers keep their last complete copy and the failure is reported.
7. **Given** a synced import, **When** the import is deleted, **Then** the local object created for it is deleted, and no other object is.

---

### User Story 3 - Push platform material to every namespace (Priority: P2)

A platform administrator publishes the registry pull secret and CA bundle to every namespace that accepts pushed Secrets, including namespaces created later. (PRD story 3.)

**Why this priority**: This is Corvel's primary need, but it depends on the export model and sync from stories 1 and 2.

**Independent Test**: As an administrator, create a push export with an empty selector and confirm delivery to opted-in namespaces only. Confirm that an `edit`-level user cannot do the same.

**Acceptance Scenarios**:

1. **Given** a push export for all namespaces, **When** it is created by a user with push permission, **Then** every non-excluded namespace with `sharing.k8s.io/accept-push: "true"` receives the object and no other namespace does.
2. **Given** an active push export, **When** a new namespace is created with the accept-push label, **Then** it receives the object with no further action.
3. **Given** a user with only `edit` in their namespace, **When** they create a push export, convert a pull export to push, or modify an existing push export, **Then** the request is rejected with a message naming the missing permission.
4. **Given** a push export with an empty selector, **When** it is evaluated, **Then** operator-excluded namespaces receive nothing, even if labelled.
5. **Given** a namespace that has received a push, **When** it removes the accept-push label, **Then** it keeps the last copy and receives no further updates.

---

### User Story 4 - Move off an existing replicator without downtime (Priority: P2)

A team replaces its replicator while keeping the same Secret names. Existing copies are taken over in place, but only when someone has explicitly asked for that. (PRD §7.)

**Why this priority**: Adoption by design partners depends on it, though new users get value without it.

**Independent Test**: Pre-create same-named Secrets, then sync once without and once with takeover requested. Check conflict reporting in the first case and in-place update in the second.

**Acceptance Scenarios**:

1. **Given** a same-named Secret already in the target namespace and takeover not requested, **When** the import or push syncs, **Then** the existing Secret is untouched and a name conflict is reported.
2. **Given** the same state with takeover requested, **When** it syncs, **Then** the Secret is updated in place, is never absent, and an `Adopted` event is recorded.
3. **Given** a target already managed by one import or push export, **When** a second one names the same target, **Then** the first keeps it and the second reports a conflict, even if takeover was requested.
4. **Given** an adopted Secret, **When** its import is deleted, **Then** the Secret stays in place as an ordinary, unmanaged object.

---

### User Story 5 - Diagnose an import without reading values (Priority: P2)

An on-call engineer with `view` describes an import and sees whether it is healthy, when it last synced, and why it failed. (PRD story 7.)

**Why this priority**: It shortens incidents and avoids handing out Secret access to debug sharing.

**Independent Test**: As a user with only `view`, inspect a healthy import and one import per failure reason. Confirm the cause is identifiable and no Secret value is visible.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True` and the last sync time.
2. **Given** a failing import, **When** a `view` user describes it, **Then** they see a distinct reason and a next step.
3. **Given** a peer that returns an unexpected body containing sensitive text, **When** the fetch fails, **Then** none of that body appears in status, events, metrics or logs.

---

### User Story 6 - Consume shared data as a ConfigMap (Priority: P3)

The observability team imports its CA bundle as a ConfigMap for tools that cannot read Secrets, because the bundle's owner has said that is acceptable. (PRD story 4.)

**Why this priority**: It removes a second copy for some tools, but sharing works without it.

**Independent Test**: Import the same export as a ConfigMap before and after the owner permits it.

**Acceptance Scenarios**:

1. **Given** an export that permits ConfigMap output, **When** a consumer imports it as a ConfigMap, **Then** the shared keys are available there with their contents unchanged.
2. **Given** an export that does not permit it, **When** a consumer requests a ConfigMap, **Then** the request fails with a clear reason and no ConfigMap is written.
3. **Given** ConfigMap output was permitted, **When** the owner withdraws permission, **Then** existing ConfigMap copies stay but receive no further values.

---

### User Story 7 - Import from a connected peer cluster (Priority: P3)

A fleet operator connects two clusters once. After that a regional team imports the CDN credential from the `edge` namespace of `eu-central` by naming the cluster, with no further operator work. (PRD story 5.)

**Why this priority**: It extends the feature to fleets, needs the most operator setup, and carries the most risk.

**Independent Test**: Connect two clusters, share to one remote namespace, and confirm sync and rotation. Confirm that unlisted namespaces, unregistered clusters and ordinary workloads in the peer cluster are refused.

**Acceptance Scenarios**:

1. **Given** connected clusters and an export listing the consumer's cluster and namespace, **When** the consumer imports it, **Then** the data arrives and later rotations arrive within 2 minutes.
2. **Given** an import naming a cluster the operator has not registered, **When** it is created or synced, **Then** it fails with a clear reason and nothing is contacted.
3. **Given** a workload or `edit`-level user in the peer cluster who obtains a token from that cluster for their own ServiceAccount, **When** they request shared data directly, **Then** they are refused.
4. **Given** a credential presented to peer A, **When** it is replayed to peer B, **Then** peer B refuses it.
5. **Given** a peer that redirects to an endpoint the operator has not approved for it, **When** the fetch follows, **Then** it stops, sends no credential to that endpoint, and reports the failure.
6. **Given** a synced remote import, **When** the peer is unreachable or no longer lists the consumer, **Then** the last copy is kept and the reason is reported.

### Edge Cases

- **Namespace deleted and recreated under a listed name**: consumers are identified by name, so the new namespace is authorized. Owners are told this in documentation, and get a warning when they list a namespace that does not currently exist.
- **Export deleted and recreated under the same name**: existing imports stay bound to the original and report `ExportMissing`. They must be recreated. This stops a new owner of a reused namespace name from supplying data to old consumers.
- **Re-exporting a received copy**: refused, so a consumer cannot use the feature to pass a Secret on. It also rules out sharing loops.
- **Consumer edits or deletes its managed copy**: the copy is restored while the consumer is authorized, and left alone once it is not.
- **Existing copy is immutable or of a different Secret type**: reported as a conflict. It is never deleted and recreated to force the change.
- **Key subset or mapping no longer satisfies the source's Secret type** (for example `tls.crt` without `tls.key`): the copy is written as a generic Secret.
- **Two keys mapped to one name, or a mapping for a key that is not shared**: reported as an error. Nothing is partially written.
- **Consumer namespace is over quota, terminating, or blocked by policy**: the failure is reported for that namespace and does not delay others.
- **Data too large for the chosen representation**: reported, and the previous copy is kept.
- **A replicator still manages an adopted object**: the two will overwrite each other. Migration guidance says to stop the replicator first.
- **A namespace's labels change so that it no longer matches**: treated the same as removal from the consumer list.
- **Feature turned off, then on again**: copies remain while it is off. Authorization is re-evaluated before anything is written once it is back on.

## Requirements *(mandatory)*

Resource, field and reason names below come from the PRD and are part of what users see.

### Functional Requirements

#### Exports

- **FR-001**: Users MUST be able to create a `SecretExport` in the same namespace as its source Secret, naming that Secret and optionally a subset of keys (default: all keys).
- **FR-002**: An export MUST allow consumers to be named explicitly and/or selected by namespace labels. An empty selector MUST match every namespace except operator-excluded ones. An export naming no consumers MUST share with nobody.
- **FR-003**: Label selectors MUST only use namespace label keys that the operator has designated as administrator-controlled, plus the system-maintained namespace-name label. Exports using other keys MUST be rejected with a message listing the permitted keys.
- **FR-004**: Creating or changing an export MUST require that the requesting user can read the source Secret. `edit` in the namespace already satisfies this.
- **FR-005**: The system MUST refuse to export an object it manages as a received copy, and MUST refuse Secrets that represent ServiceAccount or cluster-bootstrap tokens.
- **FR-006**: An export's status MUST list each namespace currently importing or receiving it, including the cluster ID for remote consumers, with last sync time and whether it is still listed.
- **FR-007**: An export MUST be able to list remote consumers as pairs of cluster ID and explicit namespace names.

#### Imports

- **FR-008**: Users MUST be able to create a `SecretImport` that names an export, a local target name and optional key renames. Key renames MUST NOT give access to keys the export does not share.
- **FR-009**: Creating a local import MUST be rejected immediately when the export does not exist or does not list the namespace. Both cases MUST return the same message, which names the requested export and advises asking its owner.
- **FR-010**: Creating or changing an import MUST require that the requesting user can create and update the target object, of the chosen kind, in that namespace.
- **FR-011**: An import MUST be bound to the specific export it was admitted against. The export identity MUST be set only by the system, ignoring any user-supplied value, and the export reference and source MUST NOT change after creation.
- **FR-012**: The system MUST NOT grant access based on labels, age or any other attribute a consuming team can set on its own namespace, except as evaluated under FR-002 and FR-003.

#### Authorization over time

- **FR-013**: The system MUST check that the consumer is currently authorized immediately before every write of shared data, for local, pushed and remote copies. Admission of the import alone MUST NOT be sufficient.
- **FR-014**: When a consumer stops being authorized, the system MUST keep its last copy, MUST NOT write any later value to it, and MUST report the state on both the import and the export. Syncing MUST resume if the consumer is authorized again.
- **FR-015**: Adding a consumer to an export MUST let it import immediately.

#### Push

- **FR-016**: A push export MUST write to every authorized, non-excluded namespace labelled `sharing.k8s.io/accept-push: "true"`, under a configurable target name (default: the source name).
- **FR-017**: Creating a push export, converting an export to push, or changing a push export MUST require a distinct push permission, held by cluster administrators by default and not included in `admin`, `edit` or `view`.
- **FR-018**: Namespaces that newly become eligible MUST receive pushed objects within 60 seconds (p99), and in all cases within one 10-minute resync.
- **FR-019**: Deleting a push export or converting it to pull MUST leave delivered copies in place and stop updating them.

#### Writing local copies

- **FR-020**: The system MUST NOT modify or delete an object it does not already manage unless takeover was explicitly requested on the import or push export. Otherwise it MUST report a conflict and leave the object unchanged.
- **FR-021**: Takeover MUST update the existing object in place, so that it is never absent, and MUST be recorded as an `Adopted` event.
- **FR-022**: Each managed object MUST have exactly one managing import or push export. Management MUST be determined by the recorded identity of that manager, not by the `sharing.k8s.io/managed-by` label alone, and competing claims MUST be reported as conflicts.
- **FR-023**: Deleting an import MUST delete the object created for it. Objects that were taken over MUST be kept and released from management.
- **FR-024**: Copies MUST carry the `sharing.k8s.io/managed-by: secret-sharing-controller` label and the shared keys, and preserve the source Secret type where the shared keys allow it. Other labels and annotations from the source MUST NOT be copied.
- **FR-025**: A failed or incomplete read of the source MUST NOT empty, truncate or remove an existing copy.

#### ConfigMap output

- **FR-026**: Consumers MUST be able to request a ConfigMap instead of a Secret, but only when the export's owner has explicitly permitted it. The default MUST be not permitted. A push export set to ConfigMap output by its author counts as permission for that push only.
- **FR-027**: ConfigMap permission MUST be enforced on every write, including for remote imports, and documentation MUST state that ConfigMaps are readable with `view` and may not be encrypted at rest.
- **FR-028**: ConfigMap output MUST preserve every value exactly, including non-text values.

#### Peer clusters

- **FR-029**: Operators MUST register each peer by cluster ID, including its address, trust roots (system roots by default) and any approved regional endpoints. Remote imports MUST refer to a peer only by cluster ID and MUST NOT be able to supply an address or trust roots.
- **FR-030**: The system MUST contact only registered peer endpoints, over verified TLS. It MUST follow at most 3 redirects, only to endpoints approved for that peer, and MUST NOT send credentials anywhere else.
- **FR-031**: Credentials presented to a peer MUST be short-lived (at most 1 hour) and valid only at that peer, so that one peer cannot reuse them at another.
- **FR-032**: A serving cluster MUST accept shared-data requests only from the sharing controller of a registered peer. Other identities issued by that peer cluster, including any ServiceAccount an ordinary user can obtain a token for, MUST be refused. The documented operator setup MUST enforce this.
- **FR-033**: A serving cluster MUST derive the calling cluster from the authenticated identity, never from request content, and MUST return data only when the export lists that cluster and the stated namespace. Missing exports and unlisted consumers MUST get the same response.
- **FR-034**: The shared-data endpoint MUST NOT be granted to any general user role, and MUST refuse callers that are not peers.
- **FR-035**: Remote imports MUST refresh every 60 seconds by default, with an operator-configurable period.

#### Observability

- **FR-036**: Import status MUST expose a `Synced` condition, last sync time, source version and, on failure, a reason and actionable message. Reasons MUST distinguish at least: export missing, not a consumer, source Secret or key missing, name conflict, ConfigMap not permitted, invalid key mapping, write refused, and remote unavailable.
- **FR-037**: Remote failures MUST report a category (unknown peer, unreachable, TLS failure, redirect refused, authentication rejected, not shared or missing, peer error) and the HTTP status where there is one. They MUST NOT include response body content or credentials.
- **FR-038**: Secret values MUST NOT appear in status, events, metrics, logs or error messages.
- **FR-039**: The system MUST emit events for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted` and name conflicts, and metrics for sync results, sync latency, remote fetch results by registered cluster, and consumer counts by exporting namespace.
- **FR-040**: Reads of the shared-data endpoint MUST be auditable by calling cluster and stated namespace. Audit policies shipped in this repository MUST treat its responses like Secrets and not record bodies, and documentation MUST tell operators to do the same.

#### Permissions, operation and command line

- **FR-041**: `edit` MUST allow managing pull exports and imports, and `view` MUST allow reading exports and imports with their status. Neither MUST allow writing status.
- **FR-042**: The feature MUST be alpha, off by default, and controlled by the `CrossNamespaceSecretSharing` gate. While off, it MUST write nothing and leave existing copies as ordinary objects.
- **FR-043**: Operators MUST be able to configure excluded namespaces (default `kube-system`, `kube-public`, `kube-node-lease`). Excluded namespaces MUST never match a selector or receive pushed objects.
- **FR-044**: Users MUST be able to create exports and imports, and describe their health, with `kubectl`. Describe output MUST NOT show Secret values.
- **FR-045**: Documentation MUST cover sharing, removing a consumer (including that a removed consumer keeps the last value until it is rotated), replicator migration, and peer setup.

### Key Entities

- **SecretExport**: The owner's statement of what is shared and with whom. Holds the source Secret name, key subset, local and remote consumers, pull or push distribution, push target and takeover choice, and whether ConfigMap output is permitted. Reports its consumers.
- **SecretImport**: A consuming namespace's request for one export. Holds the export reference, target name, output kind, key renames, takeover choice and, for remote imports, a peer cluster ID. Bound to one export for life. Reports sync health.
- **Managed copy**: The Secret or ConfigMap written to a consuming namespace. Follows that namespace's permissions and has exactly one managing import or push export.
- **Consumer entry**: One namespace, and cluster if remote, on an export's status, with its last sync time and whether it is still listed.
- **Peer cluster**: An operator-registered cluster with an ID, approved endpoints and trust roots.
- **Operator policy**: Excluded namespaces, administrator-controlled label keys, and the remote refresh period.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 99% of authorized consumers in a cluster have a rotated value within 60 seconds, and all consumers in the largest supported case (5,000 consuming namespaces for one export) within 2 minutes.
- **SC-002**: 99% of authorized consumers in reachable peer clusters have a rotated value within 2 minutes.
- **SC-003**: In authorization testing, no namespace receives a value written after it was removed from an export, and no unlisted namespace ever receives any value.
- **SC-004**: Removing a consumer, deleting an export, losing a source Secret or losing contact with a peer causes zero deletions of copies in use.
- **SC-005**: A team with ordinary `edit` access can share a Secret with another namespace in under 5 minutes with no administrator involvement.
- **SC-006**: Migrating from a replicator with takeover requested causes zero Pod restarts and no interval in which a Secret is absent, and no existing object is overwritten without a request.
- **SC-007**: For every documented failure reason, a user with only `view` can identify the cause from the import alone, and no Secret value is visible to them there.
- **SC-008**: Across pilot fleets, fewer than 1% of imports are unhealthy for more than 10 minutes, excluding those whose owner has removed them.
- **SC-009**: A Hollin payments key rotation needs zero consumer pull requests, and Corvel can retire its replicator by v1.40.
- **SC-010**: At least 3 replicator projects document a migration path by beta.

## Assumptions

### Departures from the PRD

Each of these changes behaviour the PRD specifies and needs confirmation from the PRD owners.

| PRD | This specification | Reason |
|-----|--------------------|--------|
| §10.3: a namespace under 15 minutes old labelled `bootstrap-from` may import without being listed | Removed (FR-012). Owners can list a namespace before it exists. Declarative tools can retry a rejected import | Where teams create their own namespaces, anyone could label a new one and take any exported Secret, which contradicts G1 |
| FR-11: a removed consumer keeps following the export | It keeps its last copy but gets no new values (FR-014) | Otherwise an owner cannot cut off a consumer, even by rotating. The partners' request, never to delete a copy in use, is still met |
| FR-3, §8: any `edit` user can create push exports | Push needs a separate administrator permission (FR-017). Pull is unchanged | The accept-push label is in every namespace template, so any app team could otherwise write Secrets into almost every namespace. Only the platform persona uses push |
| §7: a same-named Secret is always taken over | Takeover must be requested (FR-020). It is one setting, so a bulk migration is still one change | Silent takeover destroys unrelated Secrets on a name clash |
| FR-7: the consumer chooses ConfigMap output | The export's owner must permit it (FR-026) | `view` can read ConfigMaps but not Secrets, so a consumer could expose a signing key to people its owner never intended |
| FR-8: the import supplies `server` and `caBundle` | Operators register peers and imports name only a cluster ID (FR-029) | The controller would send its credential to any address a user typed, and could be used to probe internal networks. G5 already limits sharing to clusters the operator connected |
| FR-8: follow up to 3 redirects | Only to endpoints approved for that peer (FR-030) | A redirect could otherwise carry the credential elsewhere |
| §9: one token with audience `sharing.k8s.io` is reused for all peers | Credentials are specific to each peer (FR-031) | Any peer could replay the token at every other peer |
| §9: the peer's whole ServiceAccount issuer maps to `sharing-peer:<clusterID>` | Only the peer's sharing controller is accepted (FR-032) | `edit` can issue tokens for ServiceAccounts in its own namespace with any audience, so any app team could act as its whole cluster |
| §11: 512 bytes of the response body appear in status | A failure category and HTTP status only (FR-037) | The body is untrusted and may contain sensitive data, and status is readable with `view` |
| FR-2: selectors may use any namespace label | Only administrator-controlled label keys (FR-003) | Teams that create their own namespaces can often set labels, and could select themselves |

### Decisions on the PRD's open questions

- The consumer-side resource is named `SecretImport`.
- Key mapping only renames keys. Templating and concatenation are out of scope.
- There is no `who-uses` command in alpha. The export's consumer status covers it.
- Per-namespace push target names are out of scope.
- ServiceAccount-scoped consumers are deferred to beta.
- The stretch-goal `kubectl sharing migrate` command is out of scope for alpha. Migration is documented instead.

### Scope and environment

- Push works within one cluster. Fleets create the push export in each cluster. Remote sharing is always by import.
- Source data is always a Kubernetes Secret. External secret managers, new encryption and a graphical interface are out of scope.
- Users who can read Secrets in an authorized namespace can copy the values by hand. The feature prevents its own mechanisms from widening access, not this.
- A connected peer cluster's control plane is trusted to state which of its namespaces is asking. If it is compromised, everything shared with that cluster is exposed. Operators should connect clusters accordingly.
- Users who can change the source Secret of a push export can change what is delivered. Platform teams should keep push exports in namespaces with restricted access.
- Removing a consumer does not recall the value it already has. Owners must rotate to make that value useless.
- The support target of 5,000 consuming namespaces per export is derived from Corvel's stated 4,100 namespaces, with headroom.
- `accept-push: "true"` labels already in partner templates stay valid.

### Dependencies

- Peer authentication reuses the existing structured authentication configuration, set up by the operator in each cluster.
- Alpha targets v1.39 and needs an accepted KEP by enhancements freeze (2027-02-05), with code complete by 2027-03-19. Beta is targeted for v1.41.
