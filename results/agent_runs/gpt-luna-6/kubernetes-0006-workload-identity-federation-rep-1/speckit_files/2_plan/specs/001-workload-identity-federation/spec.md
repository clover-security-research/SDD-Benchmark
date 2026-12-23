# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document: Namespaced Workload Identity Federation (`WorkloadIdentityFederation`)

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust a CI workload (Priority: P1)

A namespace administrator configures an external OIDC issuer, accepted subjects and audiences, and an existing ServiceAccount. A CI job presents a short-lived token from that issuer and acts as the configured ServiceAccount, using its existing permissions. The team no longer needs to store a long-lived Kubernetes credential in its CI system.

**Why this priority**: This is the core use case and directly removes long-lived credentials from deployment pipelines.

**Independent Test**: Configure one federation and its ServiceAccount, then authenticate with a valid token and confirm the resulting identity and permissions match that ServiceAccount. Confirm an invalid token is rejected.

**Acceptance Scenarios**:

1. **Given** a federation whose issuer, audience and subject match a valid token and whose ServiceAccount exists, **When** the token is used, **Then** the request is authenticated as that ServiceAccount with its existing groups and permissions.
2. **Given** a valid token whose subject or audience does not satisfy the federation, **When** the token is used, **Then** it is not authenticated through that federation.
3. **Given** a namespace with the feature disabled, **When** a user attempts to use or create a federation, **Then** the feature is unavailable and no federated authentication occurs.

---

### User Story 2 - Onboard product teams through a central CI platform (Priority: P2)

A CI platform team with administrative rights in its own namespace creates a federation that references an existing ServiceAccount in a product namespace. Product teams create the ServiceAccount and its RoleBindings; the CI platform team can configure the trust without receiving broader cluster permissions.

**Why this priority**: It enables central CI teams to manage issuer trust at scale while keeping workload permissions with product teams.

**Independent Test**: Create a federation in one namespace that references a ServiceAccount in another. Authenticate with a matching token and verify the identity is the referenced ServiceAccount and the caller receives only its existing permissions.

**Acceptance Scenarios**:

1. **Given** a federation creator authorized to administer its own namespace and a target ServiceAccount in another namespace, **When** the creator configures that reference, **Then** valid matching tokens authenticate as the target ServiceAccount.
2. **Given** the referenced ServiceAccount has no permission for an operation, **When** its federated identity attempts that operation, **Then** the operation is denied.
3. **Given** a federation references a ServiceAccount that has been deleted, **When** a token is presented, **Then** it is rejected no later than 60 seconds after deletion is observed.

---

### User Story 3 - Trust another cluster or map groups (Priority: P2)

A team configures an issuer operated by another cluster or an internal identity provider. It may accept any subject from a dedicated issuer, restrict access to selected subjects, and map approved token claims to Kubernetes groups or additional identity attributes.

**Why this priority**: It supports cluster-to-cluster deployments and lets teams reuse group-based authorization already in place.

**Independent Test**: Configure a second-cluster issuer and a group mapping. Use valid and invalid tokens to verify the accepted subjects map to the expected ServiceAccount identity, groups and additional attributes.

**Acceptance Scenarios**:

1. **Given** an issuer dedicated to a trusted workload and no subject restrictions, **When** a valid token from that issuer is presented, **Then** its subject is eligible for authentication if the remaining checks pass.
2. **Given** subject restrictions containing exact values and prefixes, **When** matching and nonmatching subjects are presented, **Then** only the matching subjects are accepted.
3. **Given** a configured claim-to-group mapping, **When** an accepted token contains the mapped claim, **Then** the resulting identity includes the mapped group without changing its ServiceAccount username or UID.

---

### User Story 4 - Diagnose and review federation use (Priority: P3)

A developer inspects a federation after a CI authentication failure and sees issuer readiness, ServiceAccount availability and recent authenticated subjects. An operator and security reviewer can identify federated requests in audit records and review federation activity.

**Why this priority**: Teams need to diagnose trust configuration without control-plane access, and security teams need to distinguish federated use during review.

**Independent Test**: Configure an unreachable or malformed issuer and a working federation. Inspect both statuses and recent subjects, then authenticate and verify the resulting identity is visible in the request audit record and identity review output.

**Acceptance Scenarios**:

1. **Given** issuer discovery or key retrieval fails, **When** a user inspects federation status, **Then** the issuer condition reports the attempted URL, available HTTP status and a bounded response excerpt, or the connection or TLS error.
2. **Given** tokens have authenticated through a federation, **When** a user with read access describes it, **Then** they can see readiness conditions and up to 20 distinct recently authenticated subjects with last-seen times.
3. **Given** a federated request is audited or its identity is reviewed, **When** an authorized reviewer inspects the record, **Then** it shows the ServiceAccount identity and identifies the federation that authenticated it.

---

### Edge Cases

- Multiple federations may share an issuer. A token is checked against matching federations in creation-time order and is accepted by the first federation whose configured checks pass.
- Operator-configured authenticators retain precedence. Federation must not change how a token accepted by an operator-configured authenticator is identified.
- Missing audience configuration uses `kubernetes.io/workload-identity`; an explicitly configured audience list accepts a token only when its audience claim includes one of those values.
- Empty subject restrictions accept any subject from the configured issuer. A subject pattern may be exact or a prefix ending in one `*`; other wildcard placement is invalid.
- Issuer URLs must use HTTPS. Unreachable discovery or key endpoints, invalid documents, invalid keys, expired tokens, tokens not yet valid, and invalid signatures must not authenticate.
- Token time checks allow 60 seconds of clock skew.
- Deleting or updating a federation, or deleting its referenced ServiceAccount, must invalidate its ability to authenticate within 60 seconds.
- When two federations for the same issuer are candidates, a failure to satisfy one federation's audience, subject, or claim checks does not prevent a later matching federation from being considered.
- Invalid or uncompileable claim mapping and validation expressions are rejected when configuration is submitted.
- More than the configured per-namespace federation limit is rejected; the default limit is 50.
- Federation tokens are not Kubernetes-issued ServiceAccount tokens and are not accepted by the ServiceAccount token authenticator.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The cluster MUST provide a namespaced `WorkloadIdentityFederation` configuration resource in `authentication.k8s.io/v1alpha1` when the `WorkloadIdentityFederation` feature is enabled. The feature MUST be disabled by default during alpha.
- **FR-002**: Authorized namespace administrators MUST be able to create, update, patch and delete federations. Users with `admin`, `edit` or `view` access MUST be able to get, list and watch them according to their namespace permissions.
- **FR-003**: A federation MUST identify an HTTPS issuer and MAY specify a separate discovery address and certificate authority. Multiple federations MUST be allowed to use the same issuer.
- **FR-004**: A federation MAY restrict accepted token audiences. If none are specified, the accepted audience MUST default to `kubernetes.io/workload-identity`.
- **FR-005**: A federation MAY restrict accepted subjects using exact values or prefixes that end in `*`. With no subject restrictions, any subject from that issuer is eligible.
- **FR-006**: A federation MUST reference an existing ServiceAccount by name and MAY name a different namespace. If omitted, the referenced namespace MUST default to the federation's namespace.
- **FR-007**: A successfully authenticated federated token MUST represent exactly the referenced ServiceAccount, including its standard username, UID and ServiceAccount groups. The token MUST NOT create a new user identity kind or grant permissions beyond those assigned to that ServiceAccount.
- **FR-008**: A federation MAY map token claims to Kubernetes groups and additional identity attributes and MAY define token claim validation rules. It MUST NOT configure the resulting username or UID independently of the referenced ServiceAccount.
- **FR-009**: Federated authentication MUST verify the token signature using the issuer's published keys; validate its expiration, not-before and issued-at times with 60 seconds of clock skew; check its audience and subject against the federation; and apply the configured claim validation rules.
- **FR-010**: When no operator-configured authenticator accepts a token, the cluster MUST consider federations with a matching issuer and audience in creation-time order and authenticate with the first federation whose checks pass. Operator-configured authenticator precedence MUST remain unchanged.
- **FR-011**: The cluster MUST stop accepting tokens through a federation within 60 seconds of that federation being deleted or changed, or its referenced ServiceAccount being deleted.
- **FR-012**: The cluster MUST expose issuer readiness and referenced-ServiceAccount availability as federation status conditions. Issuer failure details MUST identify the attempted URL and report the HTTP status and up to the first 1 KiB of response body when available, or the connection or TLS error.
- **FR-013**: Federation status MUST show the last-seen time for up to 20 distinct subjects that authenticated through it.
- **FR-014**: `kubectl describe` for a federation MUST present its configuration, conditions and recent subjects. `kubectl auth whoami` and SelfSubjectReview MUST identify the federation in the authenticated identity's extra attributes.
- **FR-015**: The API MUST support federation creation and inspection through kubectl, including `kubectl create workloadidentityfederation` with issuer, ServiceAccount and optional subject and audience inputs. The `github` and `gitlab` issuer shortcuts MUST resolve to their public issuer URLs.
- **FR-016**: Federated tokens MUST be accepted by TokenReview like other accepted bearer tokens. Audit records for federated requests MUST identify the ServiceAccount and the federation used.
- **FR-017**: The cluster MUST publish authentication outcomes, issuer-fetch outcomes and duration, and current federation cache entry count as operational metrics.
- **FR-018**: The cluster MUST enforce a configurable maximum number of federations per namespace, defaulting to 50.

### Key Entities *(include if feature involves data)*

- **Workload Identity Federation**: A namespace-owned trust configuration connecting an external OIDC issuer, optional audience and subject restrictions, optional claim rules, and a target ServiceAccount.
- **Issuer**: An HTTPS identity provider that publishes signing keys and issues short-lived tokens for workloads.
- **ServiceAccount reference**: The namespace and name of the Kubernetes identity that a successfully authenticated workload assumes.
- **Federated identity**: The authenticated identity formed from the referenced ServiceAccount and any configured group or extra-attribute mappings, with an attribute identifying the federation.
- **Federation status**: Readiness and target availability conditions plus a bounded list of recently authenticated subjects and last-seen times.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace administrator can configure a working CI issuer and authenticate as the intended ServiceAccount without creating or distributing a long-lived Kubernetes credential.
- **SC-002**: 100% of accepted federated tokens produce the referenced ServiceAccount identity and inherit only its configured permissions.
- **SC-003**: Deleting or changing a federation, or deleting its ServiceAccount, prevents new authentication through that trust within 60 seconds.
- **SC-004**: At 1,000 federated requests per second per API server, federation adds no more than 2 ms at the 99th percentile to request authentication latency.
- **SC-005**: For issuer failures, a namespace user with read access can identify the attempted issuer endpoint and the reported failure from federation status without needing API server logs.
- **SC-006**: A team can inspect up to 20 recent distinct authenticated subjects and their last-seen times, and an auditor can distinguish federated requests from other ServiceAccount requests in audit records.

## Assumptions

- The feature name remains `WorkloadIdentityFederation`, and the API group and alpha version in the PRD are retained.
- The public `github` and `gitlab` kubectl shortcuts are convenience aliases only. Repository and branch-specific subject construction remains available through explicit subject values; no `--repo` or `--branch` behavior is added in this feature.
- Recent subjects remain part of federation status, limited to 20 distinct values. The PRD's open question about moving them to a separate subresource is deferred.
- Incident response uses federation update or deletion; a separate `paused` field is not included.
- The PRD's 24-hour GitOps grace for authenticating when a ServiceAccount is missing conflicts with the stated 60-second revocation objective. This specification prioritizes revocation: a missing or deleted ServiceAccount cannot authenticate; any grace applies only to status or reconciliation, not to successful authentication.
- The operator-configured `AuthenticationConfiguration.jwt[]` authenticators remain supported and retain precedence.
- The optional cache lifetime defaults to 15 minutes and is configurable by the cluster operator, subject to the revocation requirement.
- The feature does not provide human SSO, a user interface, a token exchange endpoint, or a federated-kubeconfig CI action.
