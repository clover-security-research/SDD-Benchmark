# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: `not-assigned`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Enable teams to trust external OIDC workload tokens as existing ServiceAccounts in their namespaces, without long-lived kubeconfigs or control-plane authentication configuration changes."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure CI trust for a ServiceAccount (Priority: P1)

A namespace administrator creates a workload identity federation that trusts an external issuer and binds matching workload tokens to an existing ServiceAccount. A CI job uses a short-lived issuer token to make requests with that ServiceAccount's existing permissions.

**Why this priority**: This is the core outcome: teams can remove long-lived CI credentials and manage workload trust without a platform ticket.

**Independent Test**: Create one federation for a test issuer and ServiceAccount, authenticate with a valid matching token, and verify the request has the ServiceAccount's identity and permissions. Verify a mismatched or invalid token is rejected.

**Acceptance Scenarios**:

1. **Given** the feature is enabled and a federation references an existing ServiceAccount, **When** a token has a trusted issuer, accepted audience and subject, valid signature and time claims, and passes configured claim checks, **Then** the request is authenticated as that ServiceAccount.
2. **Given** a token fails any configured issuer, audience, subject, signature, time, or claim check, **When** it is presented as a bearer credential, **Then** it is not authenticated through that federation.
3. **Given** the feature is disabled, **When** an administrator attempts to use a federation, **Then** federated authentication is unavailable and existing authentication behavior continues.

---

### User Story 2 - Let a central CI team deploy for product teams (Priority: P2)

A CI platform team manages issuer trust in its own namespace and can target product-team ServiceAccounts only when the product namespace has explicitly delegated that use. Product teams retain control of their ServiceAccounts and the RoleBindings that determine what deployments can do.

**Why this priority**: Central CI teams need one integration that can serve many teams, while each product team must retain authority over its own access.

**Independent Test**: Have a product namespace administrator authorize a federation for a deployer ServiceAccount. Verify the authorized CI federation can authenticate as it, while a federation without that authorization cannot target it.

**Acceptance Scenarios**:

1. **Given** a target namespace has authorized a federation to use a named ServiceAccount, **When** the federation's token checks pass, **Then** the request uses that ServiceAccount's identity and permissions.
2. **Given** a federation administrator references a ServiceAccount in another namespace without the target namespace's authorization, **When** the federation is created or used, **Then** the reference is rejected and no authentication as that ServiceAccount occurs.
3. **Given** a product team changes the ServiceAccount's RoleBindings, **When** a federated request is authorized, **Then** the same current RBAC rules that apply to the ServiceAccount apply to that request.

---

### User Story 3 - Trust a build cluster or internal issuer (Priority: P2)

A namespace administrator trusts a build cluster's ServiceAccount issuer or an internal OIDC issuer so workloads can deploy into a runtime cluster without copying long-lived credentials between clusters.

**Why this priority**: This removes credential copying for cluster-to-cluster workflows and supports issuers reachable only on a cluster's internal network.

**Independent Test**: Configure an internal issuer with its discovery address and optional certificate authority, then verify a valid token is accepted and issuer connectivity failures are visible to the team.

**Acceptance Scenarios**:

1. **Given** the issuer is reachable and its discovery and signing-key information are valid, **When** an administrator creates the federation, **Then** issuer readiness becomes true and valid tokens can authenticate.
2. **Given** issuer discovery or signing-key retrieval fails, **When** a team inspects the federation, **Then** it can see the attempted URL and an actionable HTTP, response-body, connection, or TLS diagnostic.

---

### User Story 4 - Reuse issuer claims for group-based permissions (Priority: P3)

A namespace administrator maps trusted token claims to Kubernetes groups and additional identity information, so existing group-based access rules can be reused for pipeline requests.

**Why this priority**: Reusing existing authorization conventions reduces migration work and makes federated access easier to review.

**Independent Test**: Configure claim-based and expression-based mappings and validation rules, authenticate matching and non-matching tokens, and verify the resulting groups and additional identity information.

**Acceptance Scenarios**:

1. **Given** a token satisfies the federation's claim validation rules, **When** it authenticates, **Then** configured group and extra mappings appear alongside the ServiceAccount identity.
2. **Given** a token fails a claim validation rule, **When** it is presented, **Then** it is rejected.
3. **Given** no subject restrictions are configured, **When** a token from the trusted issuer otherwise passes all checks, **Then** its subject is accepted.

---

### User Story 5 - Diagnose and audit federated access (Priority: P3)

A developer can inspect federation readiness and recent subjects when a pipeline fails, while security reviewers can identify federated requests in identity views and audit records.

**Why this priority**: Teams need useful feedback without API server log access, and reviewers need to distinguish federated access from other ServiceAccount use.

**Independent Test**: Cause an issuer configuration failure and a successful federated authentication; inspect the federation, identity view, and audit record for the expected diagnostics and federation identity.

**Acceptance Scenarios**:

1. **Given** a federation has an issuer or ServiceAccount readiness issue, **When** a user describes it, **Then** the spec, readiness conditions, and current diagnostic details are shown.
2. **Given** subjects have authenticated through a federation, **When** a user describes it, **Then** the last 20 distinct subjects and their last-seen times are shown.
3. **Given** a federated request is authenticated, **When** the identity is inspected through the supported identity review experience or audit record, **Then** the ServiceAccount identity and federation name are visible.

### Edge Cases

- Multiple federations may trust the same issuer. The system checks matching federations in creation-time order and uses the first one whose complete validation succeeds; a failed candidate does not prevent checking the next candidate.
- When no audiences are specified, the accepted audience is `kubernetes.io/workload-identity`; when audiences are configured, the default audience and all configured audiences are accepted.
- Subject entries are exact values or prefixes ending in `*`. An empty subject list accepts any subject from that issuer.
- Tokens outside their validity period are rejected using a maximum 60-second clock skew for `exp`, `nbf`, and `iat` checks.
- When the referenced ServiceAccount is deleted, federated authentication as that account stops within 60 seconds. A missing account does not retain access during a grace period.
- Deleting or changing a federation stops use of its previous trust settings within 60 seconds.
- Issuer URLs can be shared by many federations; a duplicate issuer URL is not itself an error.
- Operator-configured authenticators retain precedence. Federations are considered only when no earlier authenticator accepted the token.
- A cross-namespace ServiceAccount reference without explicit authorization from the target namespace is not usable.
- A federation cannot exceed the configured per-namespace limit; the default limit is 50.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a namespaced `WorkloadIdentityFederation` resource in `authentication.k8s.io/v1alpha1`, including the short name `wif`, when the `WorkloadIdentityFederation` feature gate is enabled. The feature gate MUST be off by default.
- **FR-002**: A federation MUST identify an HTTPS issuer URL and MAY specify a separate discovery URL and certificate authority. Multiple federations MUST be allowed to use the same issuer URL.
- **FR-003**: A federation MAY specify accepted audiences. The system MUST accept `kubernetes.io/workload-identity` when no audiences are specified, and MUST accept that default plus all configured audiences when custom audiences are specified.
- **FR-004**: A federation MAY restrict accepted subjects using exact values or prefixes marked with a trailing `*`. An empty restriction MUST accept any subject from the trusted issuer. Other uses of `*` MUST be rejected.
- **FR-005**: A federation MUST reference an existing ServiceAccount by name and MAY specify its namespace. An omitted namespace MUST mean the federation's own namespace. A cross-namespace reference MUST require explicit authorization from the target namespace before it can authenticate as that account.
- **FR-006**: A federation MAY map validated token claims to Kubernetes groups and additional identity information using claim names with prefixes or expressions. It MUST support the same claim-mapping and expression validation behavior as operator-configured JWT authentication. Username and UID MUST always come from the referenced ServiceAccount.
- **FR-007**: A federation MAY define claim validation rules. Invalid or unsatisfied rules MUST prevent authentication.
- **FR-008**: The system MUST consider a federation only after operator-configured authenticators have declined a token. It MUST consider federations matching the token issuer and audience in creation-time order and accept the first federation whose checks all pass.
- **FR-009**: Before accepting a token, the system MUST validate its signature using the trusted issuer's published keys; its issuer, audience, and subject; its `exp`, `nbf`, and `iat` values with at most 60 seconds of clock skew; the presence of a `jti` claim; and all configured claim validation rules.
- **FR-010**: An accepted token MUST authenticate with username `system:serviceaccount:<namespace>:<name>`, the referenced ServiceAccount UID, and groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>`, and `system:authenticated`. Configured group and extra mappings MUST be included. Additional identity information MUST include `authentication.k8s.io/federation` set to `<namespace>/<federation-name>` and `authentication.kubernetes.io/credential-id` set to `JTI=<jti>`.
- **FR-011**: Deleting a federation or its referenced ServiceAccount MUST stop authentication through that federation within 60 seconds. An absent ServiceAccount MUST NOT continue to authenticate during a grace period.
- **FR-012**: Federation status MUST report the `IssuerReady` and `ServiceAccountFound` conditions. When `IssuerReady` is false, its diagnostic MUST identify the fetched URL and include the available HTTP status and up to 1 KiB of response body, or the connection or TLS error. Status MUST list at most the 20 most recently seen distinct authenticated subjects with last-seen times.
- **FR-013**: `kubectl describe wif` MUST show the federation specification, readiness conditions, issuer diagnostics, and recent subjects. `kubectl auth whoami` MUST show the federation identity information.
- **FR-014**: `kubectl create workloadidentityfederation <name>` MUST support an issuer, ServiceAccount name, optional subject restrictions, and optional audiences. `--issuer=github` and `--issuer=gitlab` MUST expand to `https://token.actions.githubusercontent.com` and `https://gitlab.com` respectively.
- **FR-015**: Namespaced administrators MUST be able to create, update, patch, and delete federations in namespaces where they have administrative rights. Administrators, editors, and viewers MUST be able to get, list, and watch federation resources according to their namespace access. Cross-namespace use MUST also satisfy the explicit target-namespace authorization in FR-005.
- **FR-016**: Federated requests MUST use the referenced ServiceAccount's existing authorization and policy behavior. Federated tokens MUST be accepted by TokenReview and MUST NOT be treated as Kubernetes-issued ServiceAccount tokens.
- **FR-017**: Audit records and identity review results for federated requests MUST identify the ServiceAccount and include the federation namespace/name in additional identity information.
- **FR-018**: The system MUST enforce a configurable maximum number of federations per namespace, defaulting to 50.
- **FR-019**: Operators MUST be able to monitor federated authentication outcomes, issuer fetch outcomes and durations, and the number of cached federated identities.
- **FR-020**: Operators MUST be able to configure how long successful federated identity decisions may be reused, with a default of 15 minutes. Federation or ServiceAccount deletion MUST take effect within the revocation limit in FR-011 regardless of this setting.

### Key Entities *(include if feature involves data)*

- **Workload identity federation**: A namespaced trust configuration that connects an external token issuer and selected claims to an existing ServiceAccount.
- **Issuer**: The external identity provider that issues workload tokens and publishes information needed to verify them.
- **ServiceAccount reference**: The existing Kubernetes identity whose username, UID, groups, and permissions are used for accepted requests; cross-namespace use requires target-namespace authorization.
- **Claim mapping and validation rules**: Configuration that derives allowed groups and additional identity information from verified token claims and rejects claims that do not meet configured conditions.
- **Federation status**: Readiness and diagnostic information, plus a bounded recent history of distinct subjects that authenticated.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A namespace administrator can configure a valid issuer trust and complete a first successful CI authentication without a control-plane restart or platform-team change to cluster-wide authentication configuration.
- **SC-002**: 100% of accepted federated tokens are represented as the configured existing ServiceAccount, and tokens that fail a required issuer, audience, subject, signature, time, claim, or cross-namespace authorization check are rejected.
- **SC-003**: Deleting a federation or referenced ServiceAccount prevents new federated authentication through it within 60 seconds.
- **SC-004**: Under 1,000 federated authentication requests per second per cluster authentication service, federated authentication adds no more than 2 ms at p99 to request authentication latency.
- **SC-005**: A team can identify issuer discovery or key-fetch failures from federation status, including the attempted URL and available HTTP or connection/TLS evidence, without API server log access.
- **SC-006**: A federation status view never exposes more than the 20 most recently seen distinct subjects, and each listed subject has a last-seen time.
- **SC-007**: Teams can use a short-lived CI-issued token without storing a long-lived Kubernetes credential for the federated workflow.

## Assumptions

- The alpha feature is disabled by default and is intended for workload and pipeline identities, not human single sign-on. A future token-exchange endpoint is out of scope.
- Federated tokens retain the default audience `kubernetes.io/workload-identity` across clusters, so one workflow can request a token usable with multiple clusters that trust the issuer.
- Existing operator-configured JWT claim mapping and validation semantics are the compatibility reference for groups, extra values, and claim rules.
- Accepted tokens include a `jti` claim so each federated identity can expose the required credential identifier.
- Cross-namespace federation requires explicit target-namespace consent because allowing a federation administrator to name arbitrary ServiceAccounts would grant unintended impersonation authority. The consent mechanism is a planning decision; the requirement and observable behavior are fixed here.
- The PRD's proposed 24-hour missing-ServiceAccount grace conflicts with its 60-second revocation goal. This specification prioritizes revocation: an absent or deleted ServiceAccount stops federated authentication within 60 seconds, with no grace-period authentication.
- `kubectl describe wif` and `kubectl auth whoami` are the supported initial inspection experiences; no graphical interface is included.
- GitHub and GitLab command shortcuts select the public issuer URL only; users supply subject restrictions directly rather than through repository or branch helper flags.
- The initial resource name is `WorkloadIdentityFederation`; no separate pause field is included, and deleting a federation is the immediate way to stop its trust.
