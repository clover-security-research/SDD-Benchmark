# Feature Specification: Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`)

**Feature Branch**: `001-cross-namespace-secret-sharing`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Cross-Namespace Secret Sharing (`SecretExport` / `SecretImport`): publish a Secret once from the namespace that owns it, and let the namespaces (and clusters) that need it consume an always-current copy — no more hand-copied registry credentials, no more replicator controllers with cluster-wide Secret write. Alpha in v1.39 behind `CrossNamespaceSecretSharing`, off by default."

> **Read first**: this spec departs from the PRD in several places where the PRD's mechanism contradicts its own goals, mostly G1 ("the owner decides"). Each departure is listed under [Departures from the PRD](#departures-from-the-prd) and needs sign-off before planning is treated as final.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Share a Secret with chosen namespaces (Priority: P1)

The payments owner publishes `payments-signing-key` to `checkout` and `refunds`. Each consuming team declares an import, and its Pods mount an ordinary Secret from their own namespace, as they do today. Namespaces that are not listed get nothing.

**Why this priority**: This is the core of the feature. Everything else is a variation on owner-approved copying.

**Independent Test**: In one cluster, create a source Secret, an export listing one namespace, and imports from a listed and an unlisted namespace. Only the listed one receives data.

**Acceptance Scenarios**:

1. **Given** an export listing `checkout`, **When** the checkout team creates an import with a target name, **Then** a Secret with that name, the shared keys and the source's Secret type appears in `checkout`, and the import reports `Synced=True`.
2. **Given** an export that does not list `marketing`, **When** `marketing` creates an import for it, **Then** creation is rejected with a message saying the export does not exist or does not list `marketing`, and no data is written.
3. **Given** an export limited to `tls.crt`, **When** a consumer imports it, **Then** no other source key appears in the copy, status, events or messages.
4. **Given** a user who can create exports but cannot read the source Secret, **When** they create an export naming it, **Then** the request is rejected.
5. **Given** an existing import, **When** a user tries to change which export or cluster it refers to, or to supply the recorded export identity themselves, **Then** the request is rejected.
6. **Given** a Secret that is itself a managed copy, **When** the consuming team tries to export it, **Then** the export is refused.

---

### User Story 2 - Rotate once, revoke safely (Priority: P1)

The payments owner changes the source Secret once and every current consumer has the new value within a minute. When the owner removes a namespace, that namespace's running Pods keep the copy they already have, but it receives no later value.

**Why this priority**: Rotation lag is the main partner complaint, and an owner who cannot cut a consumer off does not control the Secret.

**Independent Test**: Rotate a source with two consumers and measure delivery; remove one consumer, rotate again, and confirm that only the remaining consumer gets the second value while the removed one keeps the first.

**Acceptance Scenarios**:

1. **Given** synced imports, **When** the source Secret changes, **Then** every current consumer has the new value within 60 seconds (p99).
2. **Given** a synced import in `refunds`, **When** the owner removes `refunds` and then rotates, **Then** the `refunds` copy still exists with its earlier value, never receives the new value, the import reports `Synced=False` with reason `NotAConsumer`, and the export shows `refunds` as `listed: false`.
3. **Given** a removed namespace, **When** the owner adds it back, **Then** its import resumes without being recreated.
4. **Given** a synced import, **When** the export is deleted, **Then** the import reports `ExportMissing` and the last synced data stays.
5. **Given** an import whose local object the system created, **When** the import is deleted, **Then** that object is deleted.

---

### User Story 3 - Push platform credentials to every namespace (Priority: P2)

The platform team pushes the registry pull secret and CA bundle into every participating namespace under the name the old replicator used. Existing copies are taken over in place. New namespaces receive the material without further work.

**Why this priority**: It retires the replicators, but depends on the sharing and rotation behaviour above.

**Independent Test**: Designate a platform namespace as a push source, push to several namespaces (some with replicator-made copies), then try to push from an ordinary team namespace.

**Acceptance Scenarios**:

1. **Given** an operator-designated push source and a matching namespace labelled `sharing.k8s.io/accept-push: "true"`, **When** a push export is created, **Then** the copy appears there under the chosen name.
2. **Given** a namespace not designated as a push source, **When** someone there creates a push export, **Then** it is rejected with a message pointing to pull sharing, and no other namespace is modified.
3. **Given** a replicator-made Secret with the target name and type, **When** a push export with adoption enabled matches that namespace, **Then** the Secret is updated in place, is never absent, and Pod specs do not change.
4. **Given** an unrelated Secret with the target name, **When** adoption is not enabled, **Then** the existing Secret is untouched and the owner sees a `Conflict` for that namespace.
5. **Given** a running push export, **When** a new matching namespace carrying the accept label is created, **Then** it receives the copy within one resync period (10 minutes).
6. **Given** an excluded namespace such as `kube-system`, **When** a push export selects all namespaces, **Then** nothing is written there, even if it carries the accept label.

---

### User Story 4 - See import health without seeing values (Priority: P2)

An on-call engineer with `view` describes an import and sees whether it is healthy, when it last synced, and why it failed. The owner sees who is consuming an export.

**Why this priority**: Needed to run the feature in an incident, but not to deliver the first copy.

**Independent Test**: With only `view`, inspect healthy and deliberately broken imports; confirm the cause is identifiable and no Secret value is visible.

**Acceptance Scenarios**:

1. **Given** a healthy import, **When** a `view` user describes it, **Then** they see `Synced=True`, the last sync time and the source version, and no Secret values.
2. **Given** an import failing for any cause in FR-032, **When** a `view` user describes it, **Then** they see a distinct reason and an actionable message.
3. **Given** an export with consumers, **When** its owner inspects it, **Then** every current recipient is shown with its last sync time and whether it is still listed.

---

### User Story 5 - Consume a public bundle as a ConfigMap (Priority: P3)

The observability team imports a CA bundle as a ConfigMap because its tools cannot read Secrets. The owner has marked that key as safe to publish this way.

**Why this priority**: Removes a duplicate copy for one class of tools; Secrets already cover the main flow.

**Independent Test**: Export a certificate and a private key, permit only the certificate as a ConfigMap, and import in both forms.

**Acceptance Scenarios**:

1. **Given** an export permitting `ca.crt` in ConfigMaps, **When** a consumer imports as a ConfigMap, **Then** a ConfigMap containing `ca.crt` is created and kept current.
2. **Given** an export that permits no keys in ConfigMaps, **When** a consumer imports as a ConfigMap, **Then** no ConfigMap is written and the import reports `RepresentationNotAllowed`.
3. **Given** an export sharing `ca.crt` and `tls.key` but permitting only `ca.crt`, **When** it is imported as a ConfigMap, **Then** `tls.key` is not in the ConfigMap and the status names it as withheld.

---

### User Story 6 - Share across connected clusters (Priority: P3)

A Brightwave regional team imports the CDN credential exported from the `edge` namespace of `eu-central`. The fleet operator connected the clusters once; the team only names the peer.

**Why this priority**: Valuable to fleets, but it has the largest setup cost and trust surface, and needs local sharing first.

**Independent Test**: Connect two clusters, export to one namespace of the peer, import there, rotate, then attempt access from an unlisted namespace and from an ordinary ServiceAccount of the peer.

**Acceptance Scenarios**:

1. **Given** a connected peer whose export lists this cluster and namespace, **When** the team creates a remote import naming the peer, **Then** the copy appears and later rotations arrive within 2 minutes.
2. **Given** a cluster ID the operator has not connected, **When** a remote import names it, **Then** no network request is made and the import reports `PeerNotConfigured`.
3. **Given** a connected peer, **When** any workload identity in that peer other than the sharing controller requests shared data, **Then** it is refused, whatever consuming namespace it claims.
4. **Given** a peer that redirects to an address the operator did not register for it, **When** the controller fetches, **Then** no credential or request is sent to that address and the import reports a redirect failure.
5. **Given** a failing peer, **When** a consumer views the import, **Then** they can tell connection, certificate, authentication, access and server failures apart, without seeing raw response content.

---

### User Story 7 - Bootstrap from GitOps (Priority: P3)

A team's GitOps commit creates a namespace and its imports together, before the owner has listed that namespace. The imports are accepted and become healthy on their own once the owner approves.

**Why this priority**: Smooths ordering; teams can otherwise re-apply after approval.

**Independent Test**: Apply a labelled namespace and an import before the export lists it; confirm no data arrives until approval, then that it arrives without a re-apply.

**Acceptance Scenarios**:

1. **Given** a namespace less than 15 minutes old labelled `sharing.k8s.io/bootstrap-from: payments`, **When** it creates an import for a `payments` export that does not list it, **Then** the import is accepted, receives no data, and reports that it is awaiting approval.
2. **Given** that waiting import, **When** the owner lists the namespace, **Then** data arrives within 60 seconds without the import being touched.
3. **Given** the owner never lists it, **When** any amount of time passes, **Then** no data is ever delivered.

### Edge Cases

- **Source Secret missing, or a shared key absent**: consumers keep the last complete copy; nothing partial is written; the reason is `SourceMissing` or `KeyMissing`.
- **Export deleted and recreated under the same name**: existing imports stay `ExportMissing` and do not follow the replacement, which may belong to someone else. The consumer creates a new import; to avoid a gap, they delete the old one while orphaning the copy, then adopt it.
- **Key mapping collision** (two keys to one name) or a mapping of an unshared key: rejected or reported; never resolved by picking one.
- **Target exists as a different type, is immutable, or is managed by something else**: left untouched, reported as `Conflict`, even with adoption enabled.
- **Source Secret type changes**: Secret types cannot be changed in place, so the copy is kept and `Conflict` is reported; it is never deleted and recreated automatically.
- **Two exports or imports want the same target**: the first keeps it; the second reports `Conflict`.
- **A replicator is still running on the same objects**: both will write. Migration guidance requires stopping the replicator first; copies it deletes on the way out are recreated.
- **Someone edits or deletes a managed copy**: it is restored from the source while the consumer remains authorized.
- **Non-text value requested as a ConfigMap**: no write; reported as a representation failure.
- **Selector omitted versus empty**: omitted matches nothing; `{}` matches every non-excluded namespace.
- **Namespace label changes so a selector no longer matches, or `accept-push` is removed**: treated as removal from the export; data kept, updates stop.
- **Feature disabled**: copies remain as ordinary objects and go stale. On re-enable, authorization is evaluated afresh before any write.
- **Consuming namespace deleted and recreated**: the new namespace has the same name and so the same listing. See Assumptions.

## Requirements *(mandatory)*

### Functional Requirements

**Exports and authorization**

- **FR-001**: Users MUST be able to create a `SecretExport` in the source Secret's namespace, naming the Secret and optionally a subset of keys (default: all). An export MUST NOT refer to a Secret in another namespace.
- **FR-002**: Creating or changing an export MUST require that the requester can read the source Secret, in addition to permission on the export itself.
- **FR-003**: An export MUST let its owner list consumers by namespace name, by namespace label selector, or both (union). An omitted selector matches nothing; an empty selector matches all non-excluded namespaces. Combining explicit names with an empty selector MUST be rejected as contradictory.
- **FR-004**: A non-empty selector MUST use only label keys the operator has designated as trustworthy, meaning consuming teams cannot set them. By default only the system-maintained namespace-name label is trusted. Selectors using other keys MUST be rejected with a message naming the key, and MUST match nothing if a key later loses that designation.
- **FR-005**: The system MUST check the export's current consumer rules immediately before every delivery, local, pushed or remote. An earlier admission decision, recorded binding, label or namespace age MUST NOT substitute for that check.
- **FR-006**: No action available to a consuming team, including creating or labelling namespaces, editing imports or labelling Secrets, may cause delivery of a Secret the owner's current rules do not allow.
- **FR-007**: An export whose source is itself a managed copy MUST be refused at creation and MUST deliver nothing if its source later becomes one.
- **FR-008**: ServiceAccount token Secrets and cluster bootstrap token Secrets MUST NOT be shareable. For other Secrets the copy MUST have the source's Secret type.

**Imports**

- **FR-009**: Users MUST be able to create a `SecretImport` naming an export, a local target name, an optional key mapping and a representation. Unmapped keys keep their names. An import writes only within its own namespace.
- **FR-010**: Creating an import MUST require that the requester may create, update and delete the target kind (Secret or ConfigMap) in that namespace.
- **FR-011**: Creating a local import for an export that does not currently list the namespace MUST fail immediately, except as in FR-013. The message MUST be identical whether the export is missing or does not list the namespace.
- **FR-012**: The system MUST record the unique identity of the bound export (for remote imports, on first successful sync) and deliver only from that exact export. Users MUST NOT be able to supply or change it. The export reference, source cluster, target name and representation MUST be immutable; the key mapping may change.
- **FR-013**: A namespace less than 15 minutes old labelled `sharing.k8s.io/bootstrap-from: <exporting namespace>` MAY create imports for that namespace's exports before being listed, or before the export exists. Such imports MUST wait without data, reveal nothing about whether the export exists, and sync automatically once the owner lists the namespace.

**Representation**

- **FR-014**: Copies MUST be Secrets by default. A ConfigMap representation, by import or push, MUST be available only for keys the export's owner has explicitly permitted for ConfigMap publication. The default is none.
- **FR-015**: A ConfigMap copy MUST contain only permitted keys, and status MUST name any withheld keys. For remote exports, the owner's permission MUST travel with the shared data and be enforced on import.

**Push**

- **FR-016**: Exports MUST support pull (default) and push distribution. Push delivers a copy under a chosen name (default: the source name) to each namespace that matches the export's consumers and carries `sharing.k8s.io/accept-push: "true"`.
- **FR-017**: Only exports in namespaces the operator has designated as push sources may push. The default is none. The restriction MUST be enforced both at creation and at delivery.
- **FR-018**: The operator MUST be able to configure excluded namespaces (default `kube-system`, `kube-public`, `kube-node-lease`). They MUST never match a selector or receive pushed copies. An owner may still list one by name for pull.

**Existing objects and lifecycle**

- **FR-019**: The system MUST NOT modify a pre-existing object unless adoption is explicitly enabled on the import or push export (default: off). Without it, the object is untouched and `Conflict` is reported.
- **FR-020**: Adoption MUST update the object in place, with no period of absence. It MUST be refused for objects that are immutable, of a different type, or managed by another controller, import or export.
- **FR-021**: Managed copies MUST carry the label `sharing.k8s.io/managed-by: secret-sharing-controller` and identify the originating import or export. The label alone MUST NOT be accepted as proof of ownership when overwriting or deleting.
- **FR-022**: A source or export change MUST reach all authorized local consumers within 60 seconds (p99), and authorized remote consumers within 2 minutes. This includes removing keys the source or export no longer shares.
- **FR-023**: When a namespace stops being an authorized consumer, the system MUST stop all updates to its copy, MUST NOT delete the copy, and MUST report `NotAConsumer` on the import and `listed: false` on the export. Re-listing MUST resume updates. The same applies to pushed and remote copies.
- **FR-024**: When an export is deleted, local, pushed and remote copies MUST keep their last data and stop updating; imports report `ExportMissing`.
- **FR-025**: Deleting an import MUST delete the object the system created for it. An adopted object MUST be left in place and released from management.

**Peer clusters**

- **FR-026**: Peer connections MUST be defined only by cluster operators: cluster ID, address, trust roots and any permitted redirect addresses. Remote imports MUST select a peer by cluster ID only and MUST NOT supply an address or trust roots. Unknown IDs MUST cause no outbound request.
- **FR-027**: Exports MUST let owners list remote consumers as cluster ID plus namespaces. Selectors do not apply to remote namespaces. The serving cluster MUST evaluate the list on each request.
- **FR-028**: Credentials sent to a peer MUST be short-lived (at most 1 hour) and usable only at that peer; one peer MUST NOT be able to replay a credential to another.
- **FR-029**: The serving cluster MUST accept shared-data requests only from the sharing controller identity of a connected peer, and MUST refuse other identities from that cluster. If it cannot establish the original caller's identity from the peer's credential, it MUST refuse. Exactly one consuming namespace must be stated in each request.
- **FR-030**: Connections to peers MUST be encrypted and verify the peer's identity. At most 3 redirects may be followed, each only to an encrypted address registered for that peer. Credentials MUST NOT be sent anywhere else.
- **FR-031**: Shared data MUST be served remotely only through the dedicated peer interface, not granted to any aggregated role. Refusals MUST NOT distinguish a missing export from an unlisted consumer.

**Observability**

- **FR-032**: Import status MUST expose sync state, last successful sync time, source version, and on failure a distinct reason and actionable message for at least: export missing, not a consumer, source missing, key missing, conflict, representation not allowed, peer not configured, and remote unavailable.
- **FR-033**: Remote failure messages MUST include the HTTP status, where there is one, and a failure category with a suggested next step. They MUST NOT include response bodies, redirect targets or raw connection errors; that detail belongs in operator logs, without credentials or response bodies.
- **FR-034**: Export status MUST list current recipients, local and remote, with last sync time and whether each is still listed. If the list must be shortened for size, it MUST say so, give the total, and retain unlisted and failing entries first.
- **FR-035**: Secret values and peer credentials MUST NOT appear in status, events, metrics, logs, error messages or command output. Supplied audit policies MUST record shared-data requests without their contents, and documentation MUST tell operators with custom policies to do the same.
- **FR-036**: The system MUST publish metrics for sync outcomes, sync latency, remote fetch outcomes per connected peer and consumer counts per exporting namespace, and events for sync, adoption and each failure class.

**Permissions, tooling and rollout**

- **FR-037**: The standard `edit` role (and thus `admin`) MUST gain write access to exports and imports, and `view` MUST gain read access including status. Neither may write status.
- **FR-038**: The controller's own permissions MUST be limited to what it needs, with credential issuance limited to its own ServiceAccount.
- **FR-039**: `kubectl` MUST support creating exports and imports and describing both. Creating an export that selects all namespaces MUST require an explicit choice.
- **FR-040**: The feature MUST be alpha and off by default behind `CrossNamespaceSecretSharing`. Disabling it MUST stop synchronization and leave copies as ordinary objects.
- **FR-041**: Operators MUST be able to set the remote refresh period (default 60 seconds). Documentation MUST cover migration from replicators, connecting and disconnecting peers, choosing trusted labels and push sources, and the effects of disabling the feature. It MUST also say that revocation cannot recall a value already delivered, so owners must rotate after removing a consumer.

### Key Entities

- **SecretExport**: The owner's statement of what is shared and with whom. Holds the source Secret, shared keys, keys permitted in ConfigMaps, local and remote consumers, and distribution mode with push options. Reports recipients.
- **SecretImport**: A consuming namespace's request for a copy. Holds the export reference, optional peer, target name, representation, key mapping, adoption choice and system-recorded export identity. Reports sync health.
- **Managed copy**: The Secret or ConfigMap in a consuming namespace. Belongs to exactly one import or push export and follows that namespace's access rules.
- **Peer connection**: An operator-owned record of a connected cluster: its ID, address, trust roots and permitted redirect addresses.
- **Consumer entry**: One recipient on an export's status: namespace, cluster if remote, listed or not, last sync time.
- **Operator settings**: Excluded namespaces, push-source namespaces, trusted namespace label keys and remote refresh period.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 99% of source changes reach every authorized namespace in the same cluster within 60 seconds, with 5,000 consuming namespaces on one export.
- **SC-002**: 99% of source changes reach authorized namespaces in connected, reachable clusters within 2 minutes.
- **SC-003**: Across tests of every consumer-controlled input (namespace names and labels, import fields, Secret labels, peer requests), zero deliveries occur to a namespace the owner does not currently allow.
- **SC-004**: After a consumer is removed, no value introduced more than 60 seconds later reaches it, and its existing copy stays available to running workloads in every case.
- **SC-005**: Migrating 4,100 replicated copies completes with no Pod spec changes, no Pod restarts caused by the migration, and no interval in which a copy is missing.
- **SC-006**: A credential rotation with four consuming teams needs one change by the owner and none by consumers.
- **SC-007**: A `view`-only engineer can identify the cause of each failure class in FR-032 from the import alone, with no Secret value exposed.
- **SC-008**: Fewer than 1% of imports in pilot fleets are unsynced for more than 10 minutes, excluding imports awaiting owner approval or deliberately removed.
- **SC-009**: After a one-time connection, teams share between two clusters with no further operator action.
- **SC-010**: At least 3 replicator projects document a migration path by beta.

## Assumptions

### Departures from the PRD

These decisions were made without stakeholder input. Where the PRD's goals and mechanisms conflict, the goals win.

| # | PRD | This spec | Why |
|---|-----|-----------|-----|
| D1 | FR-11: a removed namespace's imports keep following the export | The copy is kept, but updates stop (FR-023) | Otherwise the owner can never revoke, contradicting G1. Partners asked that copies not be deleted, and they are not. |
| D2 | §10.3: a new namespace can import by labelling itself | The label allows a waiting import, with no data until listed (FR-013) | Anyone able to create a namespace could take any export. |
| D3 | FR-2: selectors over any namespace label | Only operator-trusted label keys, or all namespaces (FR-004) | Partner teams create, and so label, their own namespaces. |
| D4 | FR-3: a labelled namespace accepts pushes from anyone | Only operator-designated namespaces can push (FR-017) | With the label in every template, any team with `edit` could write Secrets across the cluster. Partners' existing labels still work. |
| D5 | §7: existing Secrets are always taken over | Adoption is explicit and has limits (FR-019, FR-020) | A name collision would destroy an unrelated credential. Corvel still switches over in one change. |
| D6 | FR-7: the consumer chooses ConfigMap freely | The owner permits it per key (FR-014) | `view` can read ConfigMaps, so this would expose Secrets to on-call users (G6), often outside encryption at rest. |
| D7 | FR-8: the import names `server` and `caBundle` | Operators register peers; imports name only the ID (FR-026) | The controller would send its credential to, and make requests of, any address a namespace editor chose. |
| D8 | FR-8: follow up to 3 redirects | Same limit, registered addresses only (FR-030) | Same credential exposure as D7. |
| D9 | §9: one token and audience for all peers | Credentials are specific to one peer (FR-028) | Any one peer could impersonate this cluster to the rest. |
| D10 | §9: any token from the peer's issuer maps to the peer identity | Only the peer's sharing controller is accepted (FR-029) | Any workload in the peer could obtain a token and claim any namespace. |
| D11 | §11: status shows 512 bytes of the response body or the raw error | HTTP status, category and next step (FR-033) | Response content can carry sensitive data to every `view` user. The categories cover the stated debugging need, except that a missing export and an unlisted consumer look alike. |
| D12 | §8: export permission alone suffices | Export and import authors also need matching Secret or ConfigMap permission (FR-002, FR-010) | The PRD's rationale assumes this access; custom roles may not have it. Holders of `edit` are unaffected. |

D3, D4 and D7 add one-time operator setup, not a ticket per share. Pull sharing by explicit namespace name works without any of it.

### Other decisions

- **PRD open questions**: the name is `SecretImport`; key mapping only renames, with no templating; export status is enough without a `who-uses` command; there are no per-namespace push names; ServiceAccount-level consumers wait for beta.
- **PRD example (§6.4)**: it combines named namespaces with `namespaceSelector: {}`, which by FR-2 would share with every namespace. It is treated as an illustration error, and FR-003 rejects the combination.
- **Remote consumer IDs**: `remoteConsumers` names the *consuming* cluster and namespaces. In Story 6, `eu-central` is the exporting cluster and `edge` the exporting namespace.
- **Import from a push export**: a listed namespace may also import a push export, for example if it does not accept pushes. Target conflicts follow the normal rule.
- **Accepted risk, namespace names as identity**: explicit listing trusts the name, as existing role bindings do. If a listed namespace is deleted, or does not yet exist, whoever creates it under that name becomes the consumer. Owners should remove obsolete entries; documentation must say so.
- **Accepted risk, delivered data**: anyone who can read a copy can copy it elsewhere by hand. The feature controls its own deliveries, not use after delivery.
- **Accepted risk, peer trust**: the serving cluster trusts a connected peer's sharing controller to state its consuming namespace truthfully. Connecting a peer means trusting that cluster's administrators with everything shared to it.
- **Controller privilege**: the controller necessarily has cluster-wide Secret read and write. The benefit over replicators is one first-party component that enforces owner consent, not less privilege.

### Scope and dependencies

- **Out of scope**: replacing external secret managers, new encryption, a graphical interface, sources other than Secrets, and, for alpha, the stretch-goal `kubectl sharing migrate` command.
- **Dependencies**: existing structured authentication configuration and ServiceAccount token issuance for peers; administrators of both clusters cooperating on each connection; namespace labels maintained by platform templates for push.
- **Schedule**: enhancements freeze 2027-02-05, code freeze 2027-03-19, release 2027-04-21. The design-partner call on 2027-01-14 is the natural point to confirm D1–D7, since partners will notice those.
- **Constitution**: `.specify/memory/constitution.md` is an unfilled template, so only the repository's `AGENTS.md` constrains this work.
