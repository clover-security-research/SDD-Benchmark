# Feature Specification: Cross-Namespace Secret Sharing

**Feature Branch**: `001-cross-namespace-secret-sharing` (no branch created; spec directory only)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and peer clusters) that need it consume an always-current copy, without replicator controllers or hand-copied credentials."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner shares a Secret with named namespaces (Priority: P1)

The team that owns a Secret publishes it with an export that lists which namespaces may receive it. A consuming team declares an import in its own namespace and gets a local Secret under a name of its choosing, so its workloads mount it exactly as they would a Secret it created itself. When the owner rotates the source, every consumer picks up the new value without further action. The owner alone decides who is on the list, and removing a namespace from the list stops that namespace from receiving further changes.

**Why this priority**: This is the core value: share once, rotate once, owner in control. Everything else extends it.

**Independent Test**: In one cluster, create an export for a Secret listing two namespaces, create an import in each, check the local Secrets exist with the shared data, change the source, and check both update. Then try an import from an unlisted namespace and check it is refused.

**Acceptance Scenarios**:

1. **Given** namespace `payments` holds Secret `payments-signing-key` and an export listing `checkout` and `refunds`, **When** `checkout` creates an import naming that export and target name `payments-signing-key`, **Then** a Secret with that name and the shared data appears in `checkout` within one minute.
2. **Given** an active import, **When** the owner changes the source Secret, **Then** the consumer's local Secret holds the new value within 60 seconds (p99).
3. **Given** an export that does not list namespace `intruder`, **When** a user in `intruder` creates an import for it, **Then** creation is rejected immediately with a message naming the export and stating that the namespace is not authorized by the owner.
4. **Given** an export with a key subset and a consumer import with a key mapping, **When** the import syncs, **Then** only the subset is delivered, under the mapped key names.
5. **Given** an active import whose namespace the owner then removes from the consumer list, **When** the source is next rotated, **Then** the consumer's existing local Secret stays in place with its last data (running Pods are not disrupted), does not receive the rotated value, and the import reports that the namespace is no longer authorized.
6. **Given** a namespace removed from the list, **When** the owner views the export, **Then** its status shows that namespace as still consuming but no longer listed.
7. **Given** an import is deleted, **When** the controller reconciles, **Then** the local object it created is deleted.
8. **Given** the export is deleted, **When** imports reconcile, **Then** they report `ExportMissing` and keep their last synced data.

---

### User Story 2 - On-call engineer checks import health without seeing values (Priority: P1)

An engineer with only read-only (`view`) access in a namespace describes an import and sees whether it is synced, when it last synced, which source version it reflects, and, on failure, a specific reason and message. The engineer never needs access to Secret contents.

**Why this priority**: Required for operability and for the security model (no value access needed to debug).

**Independent Test**: As a `view`-only user, describe a healthy import and a failing one; verify state, timestamps and reasons are visible and that Secret reads are still denied.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True` and the last sync time.
2. **Given** an import whose namespace was de-listed, whose export was deleted, or whose remote peer is unreachable, **When** a `view` user describes it, **Then** they see `Synced=False` with a distinct reason and an actionable message.
3. **Given** any status, event or message produced by the feature, **When** inspected, **Then** it never contains Secret values.
4. **Given** a `view`-only user, **When** they try to read the shared Secret or a peer-facing data endpoint, **Then** access is denied.

---

### User Story 3 - Platform team pushes shared material to every namespace (Priority: P2)

A platform administrator publishes registry credentials or a CA bundle as a push export. The system writes it into every matching namespace that has opted in to receiving pushes, under a chosen name, including namespaces created later. Only cluster-level administrators can create push exports, because a push writes into namespaces the exporting team does not own.

**Why this priority**: Covers the largest partner scenario (thousands of namespaces) but depends on the export/sync machinery from Story 1.

**Independent Test**: Mark several namespaces as accepting pushes, create a push export with a selector, verify copies appear only in namespaces that both match the selector and opted in; create a new qualifying namespace and verify it receives the copy.

**Acceptance Scenarios**:

1. **Given** a push export matching all namespaces, **When** it is created, **Then** copies appear in every non-excluded namespace labelled `sharing.k8s.io/accept-push: "true"`, and in no others.
2. **Given** a new namespace is created with the accept-push label, **When** the next sync cycle runs (at most 10 minutes), **Then** it receives the copy.
3. **Given** the default excluded namespaces (`kube-system`, `kube-public`, `kube-node-lease`), **When** any push or selector-based share is evaluated, **Then** they never receive copies, even if labelled.
4. **Given** a user with only namespace-level `edit`, **When** they try to create or change an export with push distribution, **Then** it is denied.
5. **Given** an export is changed to stop matching a namespace, **When** the sync runs, **Then** that namespace's existing copy is left in place with its last data and no longer updated.

---

### User Story 4 - Migrate from an existing replicator with no downtime (Priority: P2)

A team that currently relies on a replicator points the export or import at the same Secret name the replicator used. The system takes over the existing Secret in place, so Pods are not restarted and the Secret is never missing.

**Why this priority**: Adoption blocker for partners; without it the feature cannot replace existing tooling.

**Independent Test**: Pre-create a Secret in a target namespace, create the share targeting its name, verify the same object (same name) continues to exist, now managed and carrying the shared data, with an `Adopted` event.

**Acceptance Scenarios**:

1. **Given** an unmanaged Secret named `registry-creds` exists in a target namespace, **When** a share targeting that name syncs, **Then** the object is marked as managed, its data is replaced by the shared data, and an `Adopted` event is emitted; at no point does the Secret not exist.
2. **Given** an existing object that cannot be safely adopted (a different Secret type than the shared one, a service-account token Secret, or one already managed by another share), **When** the sync runs, **Then** it is left untouched and the import or export status reports a specific conflict reason.
3. **Given** an adopted object, **When** the import is deleted, **Then** the object is released (management marker removed) and left in place, because it pre-existed the import and may be in use.

---

### User Story 5 - Share trust bundles as ConfigMaps (Priority: P2)

A team whose tools only read ConfigMaps (e.g. proxy bootstrap, telemetry collector, truststore init containers) imports a shared bundle as a ConfigMap. The owner must explicitly allow ConfigMap delivery for that export, because ConfigMaps are typically readable by more people than Secrets.

**Why this priority**: Key partner scenario, but secondary to core sharing.

**Independent Test**: Create an export that allows ConfigMap delivery, import it with `as: ConfigMap`, verify the keys appear as ConfigMap data; verify an import requesting ConfigMap from an export that does not allow it is refused.

**Acceptance Scenarios**:

1. **Given** an export that allows ConfigMap delivery, **When** a listed namespace imports it as a ConfigMap, **Then** the shared keys appear as ConfigMap entries and update on rotation.
2. **Given** an export that does not allow ConfigMap delivery (the default), **When** an import or push requests a ConfigMap, **Then** it is rejected or reports a clear reason, and nothing is written.
3. **Given** a shared value that is not valid text, **When** delivered as a ConfigMap, **Then** it is stored in the ConfigMap's binary section rather than failing or being altered.

---

### User Story 6 - Share across peer clusters (Priority: P3)

A fleet operator connects clusters once. After that, an owner can list peer clusters and namespaces on an export, and a team in the peer cluster imports from the remote cluster. Remote imports refresh automatically and reach consumers within 2 minutes of a rotation. Remote failures are diagnosable from the import's status by the consuming team.

**Why this priority**: High value for fleet partners but needs the most operator setup and the most careful security handling.

**Independent Test**: With two connected clusters, export in cluster A listing cluster B's namespace `edge`; import in B; verify data arrives, rotation propagates within 2 minutes, an unlisted namespace in B is refused, and an unreachable peer shows a diagnostic reason.

**Acceptance Scenarios**:

1. **Given** two clusters connected by their operators and an export listing cluster `eu-central` namespace `edge`, **When** `edge` in `eu-central` creates a remote import, **Then** it syncs the shared keys.
2. **Given** a remote import, **When** the source rotates, **Then** the new value arrives within 2 minutes.
3. **Given** a namespace not listed for that cluster, **When** it requests the data, **Then** the request is refused and the import shows a failure reason.
4. **Given** a remote import naming a peer endpoint that the cluster operator has not registered, **When** it is created or synced, **Then** no credential is sent to that endpoint and the import reports that the peer is not registered.
5. **Given** a remote fetch failure, **When** the consuming team describes the import, **Then** the message states the HTTP status or the connection/TLS error and a short controller-written hint (e.g. wrong URL, export not found, not authorized, peer setup expired), without including raw response body content.
6. **Given** a registered peer that redirects to another of its registered endpoints, **When** fetching, **Then** up to 3 redirects are followed; a redirect to any other host is not followed.

### Edge Cases

- Source Secret deleted while exports and imports exist: imports keep last data and report a source-missing reason.
- Export deleted and re-created with the same name: existing imports stay bound to the original export identity and report `ExportMissing`; they do not silently rebind. Consumers recreate their imports.
- Two imports (or an import and a push) target the same name in one namespace: the first wins; the other reports a conflict and writes nothing.
- A key listed in the export's subset is missing from the source: the remaining keys are delivered and the status flags the missing key.
- Key mapping produces duplicate target keys: rejected at creation.
- Keys removed from the export's subset are removed from copies on the next sync of still-authorized consumers.
- An import's namespace is deleted: its copies disappear with the namespace; the export's consumer status drops the entry.
- Namespace-selector semantics: an empty selector matches all non-excluded namespaces; excluded namespaces never match even when named explicitly.
- Consumer namespaces are label-matched, so anyone who can label a namespace can make it match a selector. This is an operator concern (see Assumptions) and is not something a consuming import can influence.
- Feature turned off after use: copies remain as ordinary objects, no longer updated; imports and exports are not served.
- Secret size limits: if the rendered result exceeds object size limits, the sync fails with a specific reason and existing data is kept.
- Very large fan-out (thousands of namespaces): a single rotation must still meet the latency target.
- Peer token expiry or clock skew: reported as a peer-setup failure, last data retained.

## Requirements *(mandatory)*

### Functional Requirements

**Exports**

- **FR-001**: An export MUST live in the same namespace as, and name, its source Secret; it MUST allow optionally limiting shared keys (default all).
- **FR-002**: An export MUST specify consumers by explicit namespace names and/or a label selector over namespaces; an empty selector MUST match all namespaces except operator-excluded ones.
- **FR-003**: An export MUST support `Pull` (default; consumers create imports) and `Push` (the system writes into matching namespaces that carry `sharing.k8s.io/accept-push: "true"`, under a configurable name defaulting to the source name).
- **FR-004**: Creating or modifying an export with `Push` distribution MUST require a privilege that is not part of the namespace-level `edit` role (cluster administrators only by default).
- **FR-005**: An export MUST support listing peer clusters by ID with the namespaces in each that may import.
- **FR-006**: An export's status MUST list every namespace currently importing or receiving it, with last sync time and whether it is still listed.
- **FR-007**: ConfigMap delivery MUST be disabled unless the export explicitly allows it; this applies to both imports and push.

**Imports**

- **FR-008**: An import MUST name an export (namespace and name) and a local target name; it MAY rename keys.
- **FR-009**: An import MUST choose Secret (default) or ConfigMap representation (subject to FR-007); non-text values MUST be preserved in a ConfigMap's binary section.
- **FR-010**: On creation of a local import, the system MUST verify the namespace is authorized by the export's consumer list, reject unauthorized creation immediately with a message that names the export and the reason, and bind the import to the export's identity; that binding MUST be immutable.
- **FR-011**: Authorization MUST be decided solely by the export owner's consumer list (and operator exclusions). No label, annotation or field set from the consuming side may grant access. The PRD's time-limited "bootstrap-from" namespace label is therefore NOT part of this feature (see Assumptions).
- **FR-012**: Import status MUST expose `Synced`, last sync time, source resource version, and on failure a reason and human-readable message; status and events MUST NOT contain Secret values.
- **FR-013**: An import MAY name a peer cluster as its source. The peer's address and trust roots MUST come from operator-registered peer definitions; an import MUST NOT be able to cause credentials to be sent to, or content to be fetched from, any endpoint the operator has not registered.

**Lifecycle**

- **FR-014**: Source changes MUST reach every authorized import and push copy within 60 seconds (p99) in a single cluster; remote imports MUST refresh at a configurable period (default 60 s) and reach consumers within 2 minutes.
- **FR-015**: Adding a namespace to the consumer list MUST let it import immediately.
- **FR-016**: Removing a namespace from the consumer list MUST NOT delete its existing copy and MUST NOT disrupt running workloads, but the copy MUST stop receiving source changes, the import MUST report that it is no longer authorized, and the export's consumer status MUST show it as not listed.
- **FR-017**: Export deletion MUST leave imports reporting `ExportMissing` with last data retained.
- **FR-018**: Import deletion MUST delete the object the system created for it, and MUST release (not delete) an object it adopted.
- **FR-019**: Push copies in namespaces that stop matching or stop opting in MUST be left in place and no longer updated; the system MUST NOT delete a consumer's object because of a change on the owner's side.

**Migration**

- **FR-020**: When a target-named object already exists in a consuming namespace, the system MUST adopt it in place (mark as managed, replace data, keep in sync, emit `Adopted`), with no interval in which the object is absent.
- **FR-021**: The system MUST refuse to adopt service-account token Secrets, objects of a different Secret type than the shared one, and objects managed by another share; it MUST report the specific conflict and leave them untouched.

**Fleet**

- **FR-022**: A cluster MUST serve an export's shared data to a peer only when the peer's authenticated identity maps to a cluster ID, and the export lists that cluster ID with the requesting namespace.
- **FR-023**: Peer access MUST be granted only through operator setup (trusting the other cluster's identity issuer and granting the peers group read on shared data); no namespace-level role may include it.
- **FR-024**: Credentials presented to peers MUST be short-lived, reused across fetches and renewed before expiry; they MUST be sent only to operator-registered peer endpoints, over verified TLS.
- **FR-025**: Redirects from a registered peer MAY be followed up to 3 times, only to endpoints belonging to the same registered peer, never forwarding credentials elsewhere.
- **FR-026**: Remote failure messages MUST include the HTTP status or connection/TLS error and a controller-authored hint, and MUST NOT embed arbitrary remote response content, so that a user-supplied address cannot be used to read responses from internal services.

**Permissions, configuration and operations**

- **FR-027**: Namespace-level `edit` MUST gain create/update/delete on exports and imports (pull only; see FR-004); `view` MUST gain read access to both, including status. The shared-data endpoint MUST NOT be granted to any aggregated role.
- **FR-028**: Objects created in consuming namespaces MUST behave as ordinary Secrets/ConfigMaps of that namespace and follow its RBAC.
- **FR-029**: The feature MUST be off by default behind a feature gate on the API server and controller manager; disabling it MUST stop synchronization and leave materialized objects in place.
- **FR-030**: Operators MUST be able to set the excluded-namespace list (default `kube-system,kube-public,kube-node-lease`) and the remote sync period (default 60 s).
- **FR-031**: The system MUST expose metrics for sync results, sync latency, remote fetch results by cluster and code, and consumer counts per export namespace; and events on imports for `Synced`, `ExportMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted`.
- **FR-032**: The command-line client MUST support creating exports and imports and describing imports with status and reasons.
- **FR-033**: Controller writes MUST be attributable to its own identity in audit logs.

### Key Entities

- **Export**: Owner-declared publication of one Secret in its namespace: key subset, consumer list (names and/or selector), distribution mode, push target name, allowed representations, peer clusters and namespaces. Status lists consumers.
- **Import**: Consumer-declared request in its namespace to receive an export under a local name and representation, with optional key mapping and optional peer-cluster source. Bound immutably to one export identity.
- **Managed copy**: The ordinary Secret or ConfigMap the system writes, marked as managed by the sharing controller.
- **Peer cluster**: Another cluster registered by the operator with an ID, endpoints and trust roots, authenticated through the operator's identity setup.
- **Namespace labels**: Accept-push opt-in (set by the receiving namespace's administrators) and exclusion list (operator).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Rotating a source reaches 100% of in-cluster consumers within 60 seconds at p99, including a 4,100-namespace push fan-out (Corvel baseline: 3h40m).
- **SC-002**: Rotation reaches peer-cluster consumers within 2 minutes.
- **SC-003**: A team can share a Secret with another team with no cluster-administrator involvement for pull sharing.
- **SC-004**: Zero cases in acceptance testing where a namespace not listed by the owner receives data, including attempts using namespace labels, re-created exports, unregistered peer addresses and the read-only role.
- **SC-005**: Migrating a namespace from a replicator causes zero Pod restarts and zero moments of the Secret being absent.
- **SC-006**: An on-call engineer with read-only access identifies the cause of a failing import from its description alone in under 2 minutes, with no Secret values exposed.
- **SC-007**: Fewer than 1% of imports across pilot fleets remain not-synced for more than 10 minutes.
- **SC-008**: Removing a consumer from an export never deletes or empties that consumer's existing object.
- **SC-009**: Hollin-style key rotation completes with zero consumer-side changes.

## Assumptions

- **Decision: no consumer-side bootstrap label.** The PRD's rule letting a namespace younger than 15 minutes carrying `sharing.k8s.io/bootstrap-from` import without being listed is dropped. It lets whoever creates or labels a namespace (including self-service tenants) grant themselves access to any namespace's exports, contradicting goal G1. GitOps ordering is handled instead by the clear fail-fast rejection (reconcilers retry) once the owner lists the namespace. Revisit for beta with an owner-side mechanism.
- **Decision: push requires elevated privilege.** The PRD gives push to anyone with `edit`; since push overwrites or adopts objects in other teams' namespaces, it is restricted to cluster-level administrators.
- **Decision: consumer removal freezes rather than follows.** The PRD says de-listed imports keep following the export. That would let a revoked namespace keep receiving rotated values, defeating rotation after a revocation. The spec keeps the existing data (the stated partner requirement) but stops updating.
- **Decision: ConfigMap delivery is an owner opt-in**, because ConfigMaps are commonly readable by `view` users who cannot read Secrets.
- **Decision: peers are operator-registered.** Remote imports reference a registered peer; the import-supplied server URL and CA bundle are not trusted on their own. This prevents a namespace user from redirecting the controller's credentials or requests to arbitrary hosts. The registration mechanism (an operator setting) is for planning to define.
- **Decision: remote error messages exclude response bodies** (PRD proposed the first 512 bytes), to prevent request-forgery data exposure; hints are controller-authored.
- **Decision: adopted objects are released, not deleted, on import deletion**, consistent with never removing objects from under running workloads.
- Peer-cluster namespace names are trusted: the peer's operators are assumed to control who may create namespaces named in an export's peer list.
- Namespace label permissions are assumed to be governed by the operator; exports using selectors are only as strict as the control over those labels. Owners should prefer explicit names for sensitive material.
- Push-sync pickup of newly labelled namespaces within one periodic resync (10 minutes) is acceptable; the 60-second target applies to source changes.
- Sharing is at namespace granularity; ServiceAccount-scoped consumers, per-namespace push name overrides, key templating, a "who-uses" command and the replicator-migration command are out of scope for alpha.
- Sources are Kubernetes Secrets only; no new encryption; stored as the cluster stores Secrets/ConfigMaps today. Alpha only (v1alpha1), no storage migration.
- The sharing controller needs broad Secret and ConfigMap write access cluster-wide; the plan must minimize and document this exposure, since "no cluster-wide Secret write controllers" is part of the pitch.
- Timeline targets (alpha v1.39, beta v1.41) and review dates are program context, not requirements of this spec.
