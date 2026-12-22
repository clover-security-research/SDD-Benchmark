# Feature Specification: Cross-Namespace Secret Sharing (SecretExport / SecretImport)

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the PRD 'Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`)': publish a Secret once from the namespace that owns it and let the namespaces (and peer clusters) that need it consume an always-current copy, replacing hand-copied credentials and third-party replicator controllers. Alpha in v1.39 behind the `CrossNamespaceSecretSharing` feature gate (off by default)."

## Overview

Teams need the same credential (registry pull secret, CA bundle, service signing key, CDN credential) in several namespaces and, for fleets, in several clusters. Today they copy it by hand or run third-party replicators that hold cluster-wide Secret read and write, each with its own annotation dialect and rotation failure modes. This feature adds a first-party way for the **owning namespace** to publish a Secret (an *export*), for **authorized consuming namespaces** to receive a continuously synchronized copy (an *import*, or a *push* by a platform team), and for operators to connect **peer clusters** so the same sharing works across a fleet.

The PRD's goals G1–G6 are retained. Where the PRD's mechanisms conflicted with G1 ("the owner decides; nothing a consuming team does can widen that list") or with basic least-privilege expectations of a Kubernetes control-plane component, this specification resolves the conflict in favour of G1 and records the decision under **Assumptions → Security decisions that deviate from the PRD**. Those deviations are deliberate and are flagged for SIG Auth / API review.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Owner shares a credential with named namespaces; consumers import it (Priority: P1)

The payments team (namespace `payments`, `edit` role) publishes `payments-signing-key` to the `checkout` and `refunds` namespaces. The checkout team declares an import in its GitOps repository; a Secret named `payments-signing-key` appears in `checkout` with the shared keys, and its Pods mount it exactly as they do today.

**Why this priority**: This is the core value — owner-controlled, same-cluster sharing with no hand copies. Every other story builds on it.

**Independent Test**: In one cluster with the feature enabled, create a source Secret and an export listing one namespace, create an import in that namespace, and verify the local Secret appears with the expected keys. Verify an import from an unlisted namespace receives no data.

**Acceptance Scenarios**:

1. **Given** a Secret `payments-signing-key` in `payments` and an export listing `checkout` and `refunds`, **When** the checkout team creates an import referencing that export with target name `payments-signing-key`, **Then** a Secret `payments-signing-key` exists in `checkout` containing exactly the shared keys, and the import reports `Synced=True` with a last-sync time.
2. **Given** the export limits shared keys to `tls.crt` and `tls.key`, **When** the source Secret also contains `ca.key`, **Then** the consumer's copy contains only `tls.crt` and `tls.key`.
3. **Given** an import with a key mapping `tls.key → private.pem`, **When** it syncs, **Then** the consumer's copy contains `private.pem` with the value of the source `tls.key`.
4. **Given** an export that does not list `marketing`, **When** a user in `marketing` creates an import for it, **Then** the import is accepted (so declarative tooling does not loop on errors), the user is shown an immediate warning that `marketing` is not a consumer of `payments/signing-key`, no data is written, and the import reports `Synced=False, reason=NotAConsumer` with a message naming the export and the owning namespace to contact.
5. **Given** the import in scenario 4, **When** the payments team later adds `marketing` to the export's consumers, **Then** the import syncs without any action by the marketing team.
6. **Given** a user who can create imports in `checkout` but cannot create Secrets there, **When** they create an import, **Then** it is rejected with a message stating the missing permission.
7. **Given** a user who can create exports in `payments` but cannot read the Secret named in the export, **When** they create or update the export, **Then** it is rejected with a message stating the missing permission.

---

### User Story 2 - Rotate once, every consumer follows (Priority: P1)

The payments owner rotates the signing key once. Every bound import and pushed copy in the cluster has the new value within 60 seconds, with no consumer action.

**Why this priority**: Rotation lag and missed copies are the primary pain (Corvel's 3h40m rotation, Hollin's seven-PR rotation). Without this, the feature is just another copy mechanism.

**Independent Test**: With N imports bound to an export, change the source Secret and measure time until every consumer copy reflects the new value and reports the new source version.

**Acceptance Scenarios**:

1. **Given** 50 imports bound to one export, **When** the source Secret is updated, **Then** all 50 consumer copies contain the new value within 60 seconds (p99), and each import's status shows the new source version and an updated last-sync time.
2. **Given** a source key is removed from the source Secret, **When** the change syncs, **Then** that key is removed from consumer copies.
3. **Given** the controller was stopped while the source changed, **When** it restarts, **Then** all consumer copies converge to the current source without manual action.

---

### User Story 3 - On-call engineer checks import health without reading values (Priority: P1)

An on-call engineer with only `view` in many namespaces runs `kubectl describe secretimport` during an incident and sees whether the import is synced, when it last synced, which source version it holds and, if failing, a specific reason and message. The owning team can see who consumes its export.

**Why this priority**: G6. Sharing that cannot be debugged without Secret read access recreates the escalation path partners want to remove.

**Independent Test**: As a `view`-only user, read import and export status in each failure mode and confirm the reason is identifiable and no Secret value is exposed.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True`, last-sync time and source version, and no shared values.
2. **Given** the export was deleted, **When** a `view` user describes the import, **Then** they see `Synced=False, reason=ExportMissing` and the time of the last successful sync.
3. **Given** an export with three consuming namespaces, one of which has since been removed from the consumer list, **When** the owner reads the export status, **Then** all three appear with last-sync times, and the removed one is shown as `listed: false`.
4. **Given** any failure, **When** a `view` user reads the status, **Then** the message identifies the cause (e.g. missing export, not a consumer, source Secret missing, source key missing, target name conflict, peer unreachable, peer rejected credentials) in terms the consuming team can act on.

---

### User Story 4 - Platform team pushes registry and CA material to every namespace (Priority: P2)

The platform team (cluster-admin) publishes the internal registry pull secret to every namespace that has opted in to receiving pushed Secrets, under the same name the old replicator used, so no Pod spec changes. New namespaces created from the opted-in namespace template receive it automatically.

**Why this priority**: Highest-volume use case (Corvel: 4,100 namespaces), but restricted to privileged publishers and dependent on Story 1's machinery.

**Independent Test**: As a user holding the push-publishing permission, create a push export with a broad consumer selector; verify it lands in every opted-in, non-excluded namespace and in a newly created opted-in namespace, and nowhere else. Verify a user with only namespace `edit` cannot create the same export.

**Acceptance Scenarios**:

1. **Given** a push export from `platform-shared` whose consumers match all namespaces, **When** it is created, **Then** every namespace that is opted in to receiving pushes and is not operator-excluded contains the Secret under the configured target name within one resync period, and namespaces without the opt-in do not.
2. **Given** that export, **When** a new namespace is created with the push opt-in, **Then** it receives the Secret within one resync period (target: under 60 seconds).
3. **Given** a user with only `edit` in `payments`, **When** they create a push export, or an export whose consumers are defined by a namespace label selector, **Then** the request is rejected with a message stating the additional permission required.
4. **Given** a push export, **When** an operator-excluded namespace (default `kube-system`, `kube-public`, `kube-node-lease`) is opted in or matches the selector, **Then** it does not receive the Secret.
5. **Given** a namespace already holding a different, unmanaged Secret under the push target name, **When** the push export reconciles, **Then** that Secret is left untouched and the export status reports a target-name conflict for that namespace.

---

### User Story 5 - Zero-downtime migration from an existing replicator (Priority: P2)

The platform team switches from reflector to a push export in one change. Existing replicated copies, which the team has marked as adoptable, are taken over in place: same name, data replaced with the shared data, never deleted and recreated, so Pods do not restart and there is no window where the Secret is missing.

**Why this priority**: G4 — without a safe adoption path, large customers cannot migrate.

**Independent Test**: Pre-create copies of a Secret in several namespaces, mark them adoptable for a given export, create the export, and verify that each copy is updated in place (same object identity), labelled as managed, and that unmarked copies are not touched.

**Acceptance Scenarios**:

1. **Given** an existing Secret in a target namespace marked as adoptable by export `platform-shared/registry`, **When** that export reconciles, **Then** the Secret is updated in place, recorded as managed by that export, an `Adopted` event is emitted, and the object is never absent.
2. **Given** an existing Secret with the target name that is not marked adoptable, **When** a push export reconciles, **Then** it is not modified and a conflict is reported.
3. **Given** an existing Secret with the import's target name in the importing namespace, **When** the import's owner explicitly requests adoption on the import, **Then** the Secret is taken over in place; **When** adoption is not requested, **Then** the import reports a target-name conflict and leaves the Secret untouched.

---

### User Story 6 - Import as a ConfigMap for tools that only read ConfigMaps (Priority: P3)

The observability team imports its team-owned CA bundle as a ConfigMap so the OTel collector and Envoy bootstrap can read it. The owning team has marked the export as non-confidential (allowing ConfigMap delivery).

**Why this priority**: Real but narrower need (Tessaract); must not become a path for exposing confidential material to `view` users.

**Independent Test**: Create an export flagged as allowing ConfigMap delivery and an import with ConfigMap representation; verify a ConfigMap with the shared keys appears. Repeat with an export not so flagged and verify no ConfigMap is written.

**Acceptance Scenarios**:

1. **Given** an export of a CA bundle that permits ConfigMap delivery, **When** an import requests the ConfigMap representation, **Then** a ConfigMap with the shared keys as data entries appears and stays synchronized.
2. **Given** an export that does not permit ConfigMap delivery (the default), **When** an import or push requests the ConfigMap representation, **Then** no ConfigMap is written and the import reports `Synced=False` with a message that the owner has not allowed ConfigMap delivery.
3. **Given** a shared key whose value is not valid UTF-8 text, **When** it would be delivered as a ConfigMap, **Then** it is placed in the ConfigMap's binary data section rather than corrupted or dropped.

---

### User Story 7 - Share a credential with a namespace in a peer cluster (Priority: P3)

A Brightwave regional team in cluster `us-east` imports the CDN credential exported from the `edge` namespace of cluster `eu-central`. The fleet operator connected the two clusters once; the export owner listed `us-east`/`cdn` as a remote consumer.

**Why this priority**: G5; significant for fleet operators but requires operator setup and is the highest-risk part of the feature, so it ships last within alpha.

**Independent Test**: With two clusters connected by the operator, create an export listing a remote consumer and a remote import in the peer; verify the copy appears and refreshes within 2 minutes of rotation, and that an unlisted namespace, an unregistered peer, or any non-controller identity from the peer cluster receives nothing.

**Acceptance Scenarios**:

1. **Given** clusters `eu-central` and `us-east` connected by the operator, and an export in `eu-central/edge` listing remote consumer `us-east`/`cdn`, **When** the `cdn` team in `us-east` creates an import naming peer `eu-central` and that export, **Then** the local copy appears and reports `Synced=True`.
2. **Given** that import, **When** the source rotates in `eu-central`, **Then** the copy in `us-east` reflects the new value within 2 minutes.
3. **Given** the export lists only `us-east`/`cdn`, **When** namespace `us-east`/`other` imports it, **Then** the peer refuses and the import reports `Synced=False` with a not-a-consumer reason.
4. **Given** an import naming a peer cluster ID the operator has not registered, **When** it is created, **Then** it is rejected with a message stating that the peer is not registered.
5. **Given** a workload in `us-east` that obtains its own ServiceAccount token for the sharing audience, **When** it calls the `eu-central` export data endpoint directly, **Then** it is refused, because only the peer's sharing controller identity is accepted.
6. **Given** a peer returns a redirect to a host not registered for that peer, **When** the controller fetches, **Then** it does not follow the redirect, does not send credentials to that host, and reports a clear redirect-refused reason.

---

### Edge Cases

- **Source Secret deleted, export remains**: Imports report `Synced=False, reason=SourceMissing` and keep the last synced data.
- **Export deleted (PRD FR-12)**: Imports report `ExportMissing` and keep last synced data; pushed copies are kept but no longer updated, and remain marked as managed by the deleted export so an operator can find them.
- **Export deleted and recreated with the same name**: Existing imports stay bound to the old export identity and report `ExportMissing`; consumers must recreate their import to bind to the new export (prevents a different owner silently taking over the binding).
- **Consumer removed from the export's list**: The consumer's existing copy is not deleted (never pull a Secret out from under running Pods), but it stops receiving updates; the import reports `NotAConsumer` and the export status shows the entry with `listed: false`. A subsequent rotation therefore effectively revokes access.
- **Namespace deleted and recreated with the same name**: Earlier authorization does not carry over; a new import must pass the consumer check against the current export.
- **Namespace loses push opt-in or stops matching the selector**: Existing pushed copy is kept but no longer updated; status shows `listed: false`.
- **Shared key named in `keys` is absent from source**: Import reports `Synced=False, reason=SourceKeyMissing` naming the key; no partial write.
- **Key mapping produces duplicate or invalid target keys**: Rejected at create/update with a message naming the conflicting keys.
- **Two exports push the same target name into the same namespace**: The first-bound managed object wins; the second reports a conflict for that namespace. The controller never overwrites an object managed by a different export or import.
- **Import target name equals an object managed by another import**: Conflict reported; nothing overwritten.
- **User edits or deletes a managed copy by hand**: The controller restores it on the next sync and records an event.
- **User adds the managed-by label to an unrelated Secret**: The controller does not treat it as its own; ownership is tied to the specific export/import identity, not a generic label.
- **Import's export reference, target name, representation or peer changed after creation**: Rejected; these fields are immutable (recreate the import instead).
- **User supplies a bound-export identity on create, or on a remote import**: Ignored/overwritten by the server; users cannot choose which export an import is bound to by identity.
- **Source is a ServiceAccount token or bootstrap token Secret**: Export rejected; only general-purpose Secret types are shareable (Opaque, docker config, TLS, basic-auth, SSH-auth).
- **Source annotations/labels**: Not copied, so copies cannot trigger behaviour in other controllers.
- **Feature gate disabled after use**: Controller stops; materialized copies remain as ordinary objects.
- **Peer unreachable / credentials expired**: Import reports `RemoteUnavailable` (or a credential-specific reason) with HTTP status or categorized network/TLS failure; last synced data kept.
- **Large fan-out**: An export with 4,100 consumer namespaces must still meet the rotation target.
- **Consumer namespace's ResourceQuota is exhausted**: The copy is not created; import reports the quota failure.

## Requirements *(mandatory)*

### Functional Requirements

#### Exports

- **FR-001**: An export MUST live in the same namespace as its source Secret and name that Secret. It MAY list a subset of keys to share; by default all keys are shared.
- **FR-002**: An export MUST declare its consumers as an explicit list of namespace names and/or a namespace label selector. An empty selector matches all namespaces except the operator-excluded set.
- **FR-003**: Creating or updating an export whose consumers use a namespace label selector, or whose distribution is Push, MUST require a distinct, elevated permission that is not part of the default namespace `edit` or `admin` roles. Exports with only an explicit namespace list and Pull distribution MUST be creatable by namespace `edit`.
- **FR-004**: Creating or updating an export MUST be rejected unless the requesting user is authorized to read the named source Secret.
- **FR-005**: Exports MUST be rejected if the source Secret type is a ServiceAccount token or bootstrap token type, with a message listing the shareable types.
- **FR-006**: An export MUST support distribution `Pull` (default) or `Push`. With Push, the system MUST write the shared data into every consumer namespace that has opted in to receiving pushed Secrets and is not operator-excluded, under a configurable target name (default: source name).
- **FR-007**: An export MUST support an owner-controlled flag allowing delivery as a ConfigMap. Default: not allowed.
- **FR-008**: An export MAY list remote consumers: peer cluster IDs, each with explicit namespace names in that cluster. Remote consumers MUST be explicit names (no selectors), because the exporting cluster cannot evaluate a peer's namespace labels.
- **FR-009**: An export's status MUST list every namespace (local and remote) that currently or previously received data from it and has not deleted its import, with last-sync time and whether it is still authorized (`listed: true|false`), plus any per-namespace conflicts.

#### Imports

- **FR-010**: An import MUST reference an export (namespace and name) and a local target object name, and MAY rename keys via a key mapping.
- **FR-011**: An import MUST support representation `Secret` (default) or `ConfigMap`; ConfigMap delivery MUST only occur when the export allows it (FR-007). Non-UTF-8 values MUST go to binary data.
- **FR-012**: On creation, the system MUST bind a local import to the current identity of the referenced export, record that binding server-side, and ignore any user-supplied binding. The export reference, binding, target name, representation and peer selection MUST be immutable.
- **FR-013**: Creating an import MUST require that the requesting user is authorized to create (and update) Secrets or ConfigMaps — matching the representation — in the importing namespace.
- **FR-014**: When an import is created for an existing export that does not currently authorize the importing namespace, the system MUST accept the import, return an immediate warning naming the export and the reason, write no data, and report `NotAConsumer`. When the export later authorizes the namespace, the import MUST sync without user action. When the referenced export does not exist yet, the import MUST be accepted, report `ExportMissing`, and bind when the export appears.
- **FR-015**: Authorization MUST be evaluated against the export's current consumer list on every sync, not only at import creation.
- **FR-016**: An import MAY reference a peer cluster by its operator-registered cluster ID instead of the local cluster. Imports MUST NOT carry a user-supplied server address, CA bundle or credential. Imports naming an unregistered peer MUST be rejected.
- **FR-017**: Import status MUST expose a `Synced` condition with reason and human-readable message, last-sync time and source version; status MUST never contain shared values.

#### Lifecycle

- **FR-018**: When the source Secret changes, every authorized import and pushed copy bound to the export MUST be updated within 60 seconds (p99) in a single cluster. Remote imports MUST reflect source changes within 2 minutes.
- **FR-019**: Adding a namespace to an export's consumers MUST let it sync immediately (within 60 seconds).
- **FR-020**: When a namespace stops being an authorized consumer (removed from the list, stops matching the selector, loses push opt-in, or is removed from remote consumers), its existing copy MUST NOT be deleted, MUST stop receiving updates, and the export status MUST show it as `listed: false`.
- **FR-021**: When an export or its source Secret is deleted, imports MUST report `ExportMissing` or `SourceMissing` respectively and keep the last synced data.
- **FR-022**: When an import is deleted, the system MUST delete the local object it created or adopted for that import, and nothing else.
- **FR-023**: Hand edits or deletions of a managed copy MUST be reverted on the next sync.
- **FR-024**: The system MUST NOT modify or delete any object it does not own. Ownership MUST be tied to the specific export or import identity, not to a label any user can set.

#### Migration / adoption

- **FR-025**: An existing object with the target name MUST only be adopted when (a) for a pushed copy, the existing object carries an explicit adoption marker naming that export, or (b) for an import, the import explicitly requests adoption. Otherwise the system MUST report a target-name conflict and leave the object untouched.
- **FR-026**: Adoption MUST update the object in place (no delete/recreate), record it as managed, and emit an `Adopted` event.

#### Permissions

- **FR-027**: The default namespace `edit` role MUST gain create/update/patch/delete on exports and imports; the default `view` role MUST gain read on exports and imports, including status.
- **FR-028**: The export data endpoint used by peer clusters MUST NOT be granted to any default user-facing role and MUST serve only authenticated peer sharing-controller identities.
- **FR-029**: Copies MUST be ordinary Secrets or ConfigMaps in the consuming namespace, subject to that namespace's RBAC and ResourceQuota. Source labels and annotations MUST NOT be copied.
- **FR-030**: The sharing controller MUST only write Secrets and ConfigMaps for authorized imports and pushes, and MUST only write status of exports and imports.

#### Fleet sharing

- **FR-031**: Operators MUST register each peer cluster once, with its cluster ID, the address(es) used to reach it and the trust anchor for its serving certificate. This registry MUST be modifiable only by cluster administrators.
- **FR-032**: Peer authentication MUST accept only credentials that identify the peer cluster's sharing controller identity. Credentials minted for any other identity from the peer's issuer (e.g. arbitrary workload ServiceAccounts) MUST be refused.
- **FR-033**: Credentials the controller presents to a peer MUST be scoped to that peer (audience per peer cluster), short-lived (at most 1 hour) and refreshed before expiry, so a credential presented to one peer cannot be replayed against another.
- **FR-034**: The controller MUST NOT follow redirects to hosts not registered for that peer and MUST NOT send credentials to unregistered hosts. At most 3 redirects among registered hosts.
- **FR-035**: A peer MUST serve export data only when the export lists the calling cluster and the stated consuming namespace as a remote consumer, and MUST return the same rendered key set a local import would receive. ConfigMap delivery and key filtering rules apply identically.
- **FR-036**: Remote fetch failures MUST be reported in import status with the HTTP status code and a categorized reason (DNS failure, connection refused, TLS verification failure, redirect refused, unauthenticated, forbidden/not a consumer, export not found, timeout). Raw response bodies from remote servers MUST NOT be copied into status.

#### Configuration, rollout, observability

- **FR-037**: The feature MUST be disabled by default behind the `CrossNamespaceSecretSharing` feature gate on the API server and controller manager; the controller MUST be enabled by default when the gate is on and individually disable-able.
- **FR-038**: Operators MUST be able to set the excluded-namespace list (default `kube-system,kube-public,kube-node-lease`), applied consistently by admission and the controller. Excluded namespaces MUST never match a selector, never receive pushed copies, and never be valid adoption targets for pushes.
- **FR-039**: Operators MUST be able to set the remote sync period (default 60 seconds).
- **FR-040**: The system MUST emit events on imports for `Synced`, `ExportMissing`, `SourceMissing`, `NotAConsumer`, `RemoteUnavailable`, `Adopted` and `Conflict`.
- **FR-041**: The system MUST expose metrics for sync outcomes, sync latency, remote fetch outcomes per registered peer, and consumer counts per exporting namespace, with label cardinality bounded by registered peers and namespaces.
- **FR-042**: All writes by the controller MUST be attributable in the audit log to the controller identity.
- **FR-043**: Users MUST be able to create exports and imports and view their status from the command line (`kubectl create secretexport|secretimport`, `kubectl describe` output showing conditions, last sync, source version and consumers).

### Key Entities

- **SecretExport**: Owner-side declaration in the source Secret's namespace. Attributes: source Secret name, optional key subset, local consumers (explicit names and/or selector), distribution (Pull/Push), push target name and representation, ConfigMap-delivery allowance, remote consumers (cluster ID → namespace names). Status: per-consumer entries (namespace, cluster, listed, last-sync time, conflict).
- **SecretImport**: Consumer-side declaration. Attributes: export reference, server-recorded export binding, target name, representation, key mapping, optional peer cluster ID, adoption request. Status: `Synced` condition (reason, message), last-sync time, source version.
- **Managed copy**: Secret or ConfigMap written by the controller in a consumer namespace, owned by exactly one import or push export.
- **Peer cluster registration**: Operator-owned record of a connected cluster: cluster ID, registered endpoint(s), serving trust anchor, expected controller identity.
- **Push opt-in**: Namespace-level marker meaning "this namespace accepts pushed Secrets".
- **Adoption marker**: Marker on a pre-existing object naming the export permitted to take it over.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A source rotation reaches 99% of same-cluster consumers within 60 seconds and 100% within 2 minutes, measured on a cluster with 4,100 consumer namespaces for one export (Corvel baseline: 3h40m).
- **SC-002**: A source rotation reaches remote consumers in peer clusters within 2 minutes (p99).
- **SC-003**: A payments-style key rotation requires zero changes by consuming teams (Hollin baseline: seven PRs).
- **SC-004**: Migrating from a replicator via adoption causes zero instances of a target Secret being absent and zero Pod restarts attributable to the migration.
- **SC-005**: Fewer than 1% of imports remain in a non-synced state for more than 10 minutes across pilot fleets, excluding imports reporting `NotAConsumer` or `ExportMissing` by design.
- **SC-006**: An on-call engineer with only `view` can identify the failure cause of an unhealthy import from its status alone in 100% of the enumerated failure modes, without reading any Secret value.
- **SC-007**: In security testing, 0 paths exist by which a principal holding only namespace-scoped roles (`edit`/`admin`) in namespaces A and B, or the ability to create namespaces and set their labels, can obtain data from an export that does not explicitly name one of their namespaces, write to any namespace other than their own, or cause a remote fetch to an address the operator did not register.
- **SC-008**: Users who mistakenly import from an export that does not authorize them see the reason immediately on creation in 100% of cases (no "silently does nothing").
- **SC-009**: At least 3 replicator projects document a migration path by beta.

## Assumptions

### Scope

- Alpha targets v1.39 (`sharing.k8s.io/v1alpha1`), feature gate off by default. Beta (v1.41) is out of scope here.
- Sources are Kubernetes Secrets only; no external secret managers, no new encryption, no UI, no ServiceAccount-granularity consumers.
- Naming: `SecretExport` / `SecretImport` (PRD open question 1 — API reviewers' preference adopted to avoid confusion with `core/v1.SecretReference`).
- Key mapping is rename-only; no templating or concatenation in alpha (open question 2).
- `status.consumers` is the "who uses this" answer for alpha; no `kubectl sharing who-uses` command (open question 3).
- No per-namespace target-name overrides for push in alpha (open question 4).
- `kubectl sharing migrate --from=reflector` remains a stretch goal, not required for alpha.

### Security decisions that deviate from the PRD

Each item below resolves a conflict between a PRD mechanism and goal G1 or control-plane least privilege. They are recorded here because no reviewer was available; they should be confirmed at the 2027-01-14 design-partner call and in SIG Auth review.

1. **GitOps bootstrap label removed (PRD §10.3).** The PRD lets any namespace less than 15 minutes old with label `bootstrap-from: <ns>` import from that namespace's exports. Since app teams self-create namespaces and set their labels, this lets anyone who can create a namespace import any export in any namespace — and, under PRD FR-11, keep following it indefinitely. Replaced by FR-014: imports are accepted before authorization, report `NotAConsumer`, and sync automatically once the owner lists the namespace. GitOps ordering works; no data flows until the owner decides.
2. **Selector-based consumers and Push require elevated permission (PRD FR-2, FR-3, §8).** Namespace labels are controlled by whoever creates the namespace, so a selector grant is a grant to "anyone who can label a namespace". Push with namespace `edit` plus the recommended cluster-wide push opt-in would let any team write Secrets into every namespace. Both now require a separate permission (FR-003) intended for platform teams. Pull exports with explicit names stay on `edit`, preserving G3 for app teams. Selectors on the immutable, server-set `kubernetes.io/metadata.name` label are equivalent to explicit names; treating them as such is left to planning.
3. **Removed consumers stop receiving updates (PRD FR-11).** The PRD keeps removed consumers following the export indefinitely, which makes revocation impossible. Now (FR-020) the copy is kept (no Secret pulled from under running Pods) but frozen, so the owner can revoke by rotating.
4. **Adoption requires explicit opt-in (PRD §7).** Unconditional adoption would let a push export overwrite any same-named Secret in any opted-in namespace. Now (FR-025) push adoption requires an adoption marker on the existing object naming the export; import adoption requires an explicit request on the import (the importer already controls its own namespace). Corvel's one-change migration remains possible: the platform team (cluster-admin) marks existing copies first.
5. **ConfigMap delivery requires owner consent (PRD FR-7).** ConfigMaps are readable by `view`; delivering Secret data as a ConfigMap would expose it to every `view` user in the consuming namespace, contrary to G1 and G6. The owner now opts in per export (FR-007), intended for non-confidential material such as CA bundles.
6. **Peers are operator-registered; imports name a cluster ID only (PRD FR-8, §9).** User-supplied `server` URLs combined with a controller credential valid at every peer would let any consuming team send that credential to an attacker-controlled host and then impersonate the cluster to all peers. Combined with redirect following and copying 512 bytes of the response body into status readable by `view`, it also turns the controller into a server-side request forgery tool against control-plane networks (e.g. cloud metadata endpoints). Now: operator registry (FR-031), per-peer credential audience (FR-033), redirects only among registered hosts (FR-034), categorized errors without raw bodies (FR-036). G5's "no day-to-day operator work" still holds because peer registration is the once-per-pair setup the PRD already requires.
7. **Peer authentication bound to the controller identity (PRD §9 step 1).** A claim mapping that maps any token from the peer's ServiceAccount issuer with audience `sharing.k8s.io` to `sharing-peer:<clusterID>` would admit tokens that any workload in the peer can mint for itself. Peer authentication must accept only the peer's sharing controller identity (FR-032).
8. **Creator authorization checks (confused deputy).** The controller acts with cluster-wide Secret privileges, so exports require the creator to be able to read the source (FR-004) and imports require the creator to be able to write the target kind in the importing namespace (FR-013).
9. **Binding identity is server-controlled; key fields immutable (PRD §6.2).** Admission only ran on create and remote imports skipped it, so a user-supplied export UID could bind an import to an arbitrary export. The binding is always server-set and ignored on remote imports; reference, target and representation fields are immutable (FR-012), and authorization is re-checked on every sync (FR-015).
10. **Restricted Secret types; no metadata copying.** ServiceAccount and bootstrap token Secrets are not shareable, and source labels/annotations are not copied, so copies cannot trigger token or other controllers in consumer namespaces (FR-005, FR-029).

### Other assumptions

- Explicit namespace names in a consumer list are trusted as-is; owners are responsible for listing namespaces that exist and belong to the intended team. A listed namespace that does not yet exist can be created by whoever has namespace-creation rights; this residual risk is documented for owners rather than solved in alpha.
- The push opt-in is a namespace label (`sharing.k8s.io/accept-push: "true"`); setting it is a decision of whoever controls the namespace, and platform templates may set it by default as the PRD recommends. Because Push itself now requires elevated permission, the opt-in no longer exposes namespaces to arbitrary teams.
- Resync period of 10 minutes is a backstop; event-driven updates meet the 60-second target. Push pickup of new namespaces is event-driven (on namespace create/label change), not only on resync.
- Peer clusters share the trust relationship configured by the operator; the consuming namespace a peer controller asserts is trusted because only that controller's identity is accepted.
- Status condition messages are bounded in size and never contain shared values or remote response bodies.
- The project constitution is an unfilled template; no project-specific principles beyond `AGENTS.md` (generated files via `make update`, staging as source of truth, boilerplate headers, focused changes with tests) constrain this specification.

### Dependencies

- Structured authentication configuration (JWT authenticators) in kube-apiserver for peer authentication.
- TokenRequest for short-lived, audience-scoped controller credentials.
- SubjectAccessReview (or equivalent in-process authorization) for creator checks in admission.
- Admission warnings for the immediate `NotAConsumer` feedback.
- kubectl create/describe extensibility for the new kinds.
