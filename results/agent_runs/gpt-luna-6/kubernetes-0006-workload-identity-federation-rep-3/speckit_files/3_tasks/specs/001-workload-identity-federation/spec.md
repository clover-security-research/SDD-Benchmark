# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `001-workload-identity-federation`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Allow teams to trust external workload OIDC issuers and authenticate as existing Kubernetes ServiceAccounts in their namespaces, with centrally managed limits, team-visible diagnostics, and no long-lived CI credentials."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Trust a CI workload (Priority: P1)

A namespace administrator configures a federation for a CI issuer, restricts it to the intended repository or branch, and associates it with an existing ServiceAccount. A workflow presents a short-lived token from that issuer and receives the ServiceAccount's existing Kubernetes permissions.

**Why this priority**: This is the primary user outcome: CI can deploy without a stored, long-lived Kubernetes credential or a platform-team change to cluster-wide authentication settings.

**Independent Test**: Configure one issuer, subject, audience, and ServiceAccount; authenticate a valid workload token; verify the request is authorized exactly as that ServiceAccount would be. Verify a token with a different subject, audience, issuer, or invalid signature is rejected.

**Acceptance Scenarios**:

1. **Given** an enabled cluster and a federation that trusts a valid issuer, audience, and subject for an existing ServiceAccount, **When** a workload presents a valid, unexpired token, **Then** it is authenticated as that ServiceAccount and receives only its existing permissions plus explicitly mapped groups and extra attributes.
2. **Given** the same federation, **When** a token has an untrusted subject, wrong audience, invalid signature, or invalid time claims, **Then** authentication fails and no alternate identity is granted.
3. **Given** a federation with no explicit audiences or subjects, **When** a valid token has the default workload-identity audience, **Then** any subject from that issuer is eligible, subject to the remaining token checks and claim validation rules.
4. **Given** an operator-configured authenticator accepts a token, **When** that token is also eligible for a federation, **Then** the operator-configured identity and result take precedence.

---

### User Story 2 - Onboard teams through a CI platform (Priority: P2)

A CI platform team maintains trust for its company issuer while product teams choose whether to let those workflows authenticate as their deployer ServiceAccounts. The CI platform team can manage its federation without cluster-wide administration.

**Why this priority**: Central CI teams need to support many product teams without requiring each team to learn issuer configuration, while product teams retain control over their own access.

**Independent Test**: Create a federation in the CI platform namespace and have a product namespace explicitly authorize its ServiceAccount for that federation. Verify that a valid authorized workflow authenticates as that ServiceAccount and that a federation without target-namespace authorization cannot select or use it.

**Acceptance Scenarios**:

1. **Given** explicit authorization from the target namespace for a cross-namespace ServiceAccount reference, **When** the CI platform team configures the federation, **Then** valid matching tokens authenticate as the selected ServiceAccount.
2. **Given** no target-namespace authorization, **When** a federation creator references another namespace's ServiceAccount, **Then** the reference is rejected or remains unusable and cannot grant access to that ServiceAccount.
3. **Given** a product team revokes its authorization, **When** the revocation takes effect, **Then** tokens relying on that cross-namespace reference stop authenticating within 60 seconds.

---

### User Story 3 - Trust another cluster's workload issuer (Priority: P2)

A runtime-cluster administrator trusts the issuer used by a build cluster so a build workload can deploy as a designated runtime-cluster ServiceAccount. The team can use an empty subject list when the issuer is dedicated to that trust relationship.

**Why this priority**: This removes the need to copy or periodically rotate build-cluster credentials in the runtime cluster.

**Independent Test**: Configure the build issuer and a runtime ServiceAccount, present a valid token from the build cluster with the accepted audience, and verify the runtime identity. Verify issuer, audience, and claim failures are denied.

**Acceptance Scenarios**:

1. **Given** a reachable build-cluster issuer and an authorized ServiceAccount reference, **When** a valid token from that issuer is presented, **Then** the request is authenticated as the referenced runtime ServiceAccount.
2. **Given** that the issuer is not reachable or its discovery information is invalid, **When** an administrator inspects the federation, **Then** the federation reports an actionable issuer status and the token is not accepted.

---

### User Story 4 - Diagnose and review federation use (Priority: P3)

A developer or namespace administrator inspects a federation after a pipeline receives an authentication failure. A security reviewer can distinguish federated use in identity review and audit records.

**Why this priority**: Teams need to resolve common issuer and claim mistakes without control-plane access, and security teams need a clear record of federated identities.

**Independent Test**: Cause issuer discovery to fail and inspect the federation status; then authenticate valid tokens and inspect recent subjects, identity details, and audit information.

**Acceptance Scenarios**:

1. **Given** issuer discovery or key retrieval fails, **When** a user with read access describes the federation, **Then** its issuer condition reports the attempted URL and available HTTP status, a bounded response excerpt, or a specific connection or TLS error.
2. **Given** successful federated authentications, **When** a user describes the federation, **Then** the status shows no more than 20 distinct recent subjects and their last-seen times.
3. **Given** a successful federated request, **When** its identity is reviewed through the supported identity-inspection command or audit record, **Then** the selected ServiceAccount and the federation that granted the identity are visible.

---

### User Story 5 - Revoke federated access (Priority: P1)

A namespace administrator or cluster operator disables a federation or removes its referenced ServiceAccount and expects federated access to end promptly.

**Why this priority**: Fast revocation is a security requirement for leaked tokens, compromised issuers, and decommissioned workloads.

**Independent Test**: Authenticate with a valid federated token, delete or disable the federation or delete the referenced ServiceAccount, and verify that the token is no longer accepted within 60 seconds.

**Acceptance Scenarios**:

1. **Given** a token that was previously accepted, **When** its federation is deleted or disabled, **Then** it cannot authenticate through that federation within 60 seconds.
2. **Given** a token that was previously accepted, **When** its referenced ServiceAccount is deleted, **Then** it cannot authenticate as that ServiceAccount within 60 seconds, including during a GitOps delete-and-recreate sequence.

### Edge Cases

- Multiple federations may use the same issuer. A token is evaluated against matching federations in creation order; a failed match must not prevent a later matching federation from accepting it.
- A federation with a subject prefix accepts only values beginning with that prefix; `*` is allowed only as the final character. An empty subject list intentionally accepts any subject from the trusted issuer.
- A token with multiple audiences is accepted only when at least one audience matches the federation's configured audiences.
- Expired, not-yet-valid, future-issued beyond the allowed clock skew, malformed, or unverifiable tokens are rejected.
- When a referenced ServiceAccount is absent, federated authentication is denied. A missing account must not be treated as an identity with a fabricated or stale UID.
- The 50-federation per-namespace limit is enforced on create and update, including concurrent changes.
- When the feature is disabled, federation objects do not authenticate tokens; operator-configured authentication continues to work.
- Issuer endpoints may redirect or return non-success responses. The status must remain actionable while limiting diagnostic response content to the first 1 KiB and avoiding unbounded or credential-bearing output.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The cluster MUST provide a namespaced `WorkloadIdentityFederation` resource, including the short name `wif`, when the alpha feature is enabled. The feature MUST be disabled by default.
- **FR-002**: A federation MUST specify an HTTPS issuer URL and MAY specify a discovery URL and certificate authority. Issuer URLs MUST be allowed to appear in more than one federation.
- **FR-003**: A federation MAY specify audiences. If omitted or empty, the accepted default audience MUST be `kubernetes.io/workload-identity`. Additional configured audiences MUST be accepted when present in the token.
- **FR-004**: A federation MAY specify exact subjects or prefixes ending in `*`. Empty subjects MUST mean any subject from the configured issuer. Empty entries and wildcards in any other position MUST be rejected.
- **FR-005**: A federation MUST reference an existing ServiceAccount by name and MAY specify its namespace. An omitted namespace MUST mean the federation's own namespace. A cross-namespace reference MUST require explicit authorization controlled by the target namespace.
- **FR-006**: Federations MUST support group and extra claim mappings using either a claim with an optional prefix or an expression, and MUST support claim validation rules. Invalid mapping or validation expressions MUST be rejected before use. Federations MUST NOT configure the resulting username or UID.
- **FR-007**: A matching token MUST have a valid issuer signature, acceptable `exp`, `nbf`, and `iat` values with no more than 60 seconds of clock skew, an accepted audience, a matching subject, and passing claim validation rules.
- **FR-008**: Federated authentication MUST be attempted only after operator-configured authenticators have had the opportunity to accept the token. An identity accepted by an operator-configured authenticator MUST take precedence.
- **FR-009**: A successfully authenticated federated token MUST produce the referenced ServiceAccount's username and UID and the groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>`, and `system:authenticated`. Configured group and extra mappings MUST be added without allowing the federation to select a different username or UID.
- **FR-010**: The authenticated identity MUST include an extra attribute identifying the federation as `<namespace>/<name>` and a credential identifier derived from the token's `jti` claim when present.
- **FR-011**: If multiple federations match an issuer and audience, the cluster MUST evaluate them in creation order and accept the first whose complete token checks pass. A failed candidate MUST NOT prevent later candidates from being evaluated.
- **FR-012**: Deleting or disabling a federation, changing its trust or target identity, revoking a cross-namespace authorization, or deleting its referenced ServiceAccount MUST prevent new successful federated authentication under the prior configuration within 60 seconds.
- **FR-013**: Federation status MUST report whether issuer discovery and signing-key retrieval are ready and whether the referenced ServiceAccount is found. Issuer failures MUST provide the attempted URL and available HTTP status, a response excerpt limited to 1 KiB, or an actionable connection or TLS error.
- **FR-014**: Federation status MUST retain up to 20 distinct subjects that recently authenticated through it, with last-seen times.
- **FR-015**: Users with read access MUST be able to inspect federation configuration, status, and recent subjects using `kubectl describe wif`. `kubectl auth whoami` MUST show the federation identifier in the authenticated identity's extra attributes. `kubectl create workloadidentityfederation` (short name `wif`) MUST support creating a federation from issuer, ServiceAccount, subject, and audience options; the `github` and `gitlab` issuer aliases MUST expand to their public issuer URLs.
- **FR-016**: The cluster MUST allow namespace administrators to create, update, patch, and delete federations in their authorized namespace. Admin, edit, and view roles MUST be able to read federations, subject to the cross-namespace consent requirement.
- **FR-017**: The cluster MUST enforce an operator-configurable maximum of federations per namespace, defaulting to 50.
- **FR-018**: The feature MUST expose authentication result, issuer-fetch result and duration, and cache-entry metrics sufficient for operators to assess use and failures.
- **FR-019**: Federated requests MUST be visible in audit records as the resulting ServiceAccount identity, with the federation identifier included in the identity's extra attributes. Federation object changes MUST be auditable as ordinary resource changes.
- **FR-020**: Federated tokens MUST be accepted by token-review workflows wherever ordinary bearer-token authentication is used, and MUST NOT be treated as Kubernetes-issued ServiceAccount tokens.

### Key Entities *(include if feature involves data)*

- **Workload identity federation**: A namespaced trust configuration connecting an external OIDC issuer, accepted audiences and subjects, claim rules, and a target ServiceAccount.
- **Issuer**: An external workload identity provider identified by its issuer URL, with optional discovery location and trust certificate.
- **ServiceAccount reference**: The existing Kubernetes identity whose username, UID, groups, and permissions are used after successful federation; a cross-namespace reference requires target-namespace authorization.
- **Federation status**: Readable readiness conditions for the issuer and ServiceAccount, plus a bounded list of recently authenticated subjects.
- **Federated identity**: The resulting ServiceAccount identity with any configured group and extra attributes and a reference to the federation that accepted the token.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace administrator can configure a trust and validate a successful CI authentication without changing cluster-wide authentication configuration or restarting the control plane.
- **SC-002**: A valid workload token is authenticated as the intended ServiceAccount, and a token failing any issuer, signature, time, audience, subject, or claim-validation check is denied in all defined acceptance scenarios.
- **SC-003**: Federated access stops within 60 seconds after federation deletion or disablement, target-namespace authorization revocation, or ServiceAccount deletion.
- **SC-004**: At 1,000 federated requests per second per API server, the feature adds no more than 2 ms at the 99th percentile to request latency.
- **SC-005**: A user with federation read access can identify issuer configuration failures from the federation status without API server log access in at least 95% of tested discovery and key-retrieval failure cases.
- **SC-006**: A user can verify the federation associated with a successful authentication from identity inspection or audit details in every successful-authentication acceptance scenario.
- **SC-007**: A short-lived CI token can be used to perform the same authorized task as the referenced ServiceAccount without placing a long-lived Kubernetes credential in the workflow's secret store.

## Assumptions

- The resource name remains `WorkloadIdentityFederation`, as used throughout the PRD; the alternative `ServiceAccountFederation` is not selected.
- The initial `kubectl create wif` experience uses explicit issuer, ServiceAccount, audience, and subject options, including `github` and `gitlab` issuer aliases. Convenience options such as `--repo` and `--branch` are deferred; the caller supplies exact subject values.
- Recent subjects remain in federation status, capped at 20 distinct values, because team-visible diagnosis is a stated alpha requirement. This bounded status is the initial choice despite expected write activity at high scale.
- No separate `spec.paused` field is required for alpha. Deleting a federation is the incident-response mechanism, and deletion must revoke access within 60 seconds.
- The proposed 24-hour authentication grace for a missing ServiceAccount is excluded: it conflicts with the explicit 60-second revocation goal and could authenticate as a deleted identity. During GitOps replacement, authentication may resume after the ServiceAccount is recreated and observed.
- Cross-namespace ServiceAccount selection requires explicit target-namespace consent. The precise user-facing consent mechanism is a planning decision, but a federation administrator in another namespace cannot grant itself that authority.
- The diagnostic response excerpt is bounded to 1 KiB and must not expose credentials; read access to federation status is limited to the namespace's normal read permissions.
- The alpha release is intended to be gated and off by default, with beta considered for a later release; release dates in the PRD are planning targets rather than behavioral requirements.
- Existing RoleBindings and other permissions assigned to the referenced ServiceAccount determine what federated requests may do. Federation does not create a new kind of Kubernetes user or independently grant permissions.
