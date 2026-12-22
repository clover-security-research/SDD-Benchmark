# Feature Specification: Namespaced Workload Identity Federation

**Feature Branch**: None assigned (detached checkout)

**Created**: 2026-12-09

**Status**: Draft

**Input**: PRD for namespaced workload identity federation from CI providers and build clusters.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Deploy from CI using a short-lived credential (Priority: P1)

A namespace admin lets a repository's main branch deploy as the team's deployer ServiceAccount. The workflow requests an ID token for the same audience on every participating cluster.

**Why this priority** — Teams can remove stored deployment credentials and manage trust without control-plane changes.

**Independent Test** — Configure a federation in a test namespace and attempt the same deployment with tokens issued for the main branch and a different branch.

1. **Given** a federation for the main branch and a deployer ServiceAccount with deployment permissions, **when** the workflow presents a valid matching token, **then** it can deploy with those permissions.
2. **Given** the same federation, **when** a token has the wrong branch, audience, signature or time claims, **then** it gains no access through that federation, even after a successful request with matching issuer, subject and audience.
3. **Given** two clusters with equivalent trust and permissions, **when** the same workflow requests the default audience and selects either cluster, **then** deployment succeeds without a cluster-specific audience or a stored Kubernetes credential.

### User Story 2 - Delegate deployment to a central CI team (Priority: P2)

The CI team maintains GitHub organization trust in its own namespace. Product teams explicitly opt their deployer ServiceAccounts into selected federations and grant deployment rights through ordinary RoleBindings.

**Why this priority** — Teams can share issuer configuration while retaining control over which identities CI may use.

**Independent Test** — Have a CI admin configure trust for two product namespaces and grant consent in only one.

1. **Given** target-side approval for the federation and ServiceAccount in one product namespace, **when** matching CI tokens are presented, **then** they can use the approved identity subject to its permissions. A ServiceAccount and RoleBinding alone confer no cross-namespace federation consent.
2. **Given** a working cross-namespace federation, **when** the product team withdraws consent, **then** that delegation stops authenticating within 60 seconds.

### User Story 3 - Deploy from a build cluster (Priority: P2)

A build-cluster Job uses a short-lived token issued by its cluster to deploy into a runtime cluster.

**Independent Test** — Configure trust for a dedicated build-cluster issuer and submit an audience-bound Job token to the runtime cluster.

1. **Given** a reachable build issuer and a valid token for the configured audience, **when** the Job contacts the runtime cluster, **then** it authenticates as the runtime ServiceAccount.
2. **Given** a working federation, **when** an admin deletes it or its ServiceAccount, **then** previously accepted tokens stop authenticating through that binding within 60 seconds, including during ServiceAccount recreation.

### User Story 4 - Preserve approved group-based access (Priority: P2)

A team reuses its existing approved OIDC group RoleBindings for CI.

**Independent Test** — Compare a token mapped to an approved group with a token mapped to a group outside the delegation.

1. **Given** an authorized group mapping, **when** a pipeline presents a matching token, **then** the group grants the same access as its existing RoleBinding.
2. **Given** a mapping that would confer an unauthorized group, **when** a token produces that group, **then** the federation does not authenticate it.

### User Story 5 - Diagnose failures and verify identity (Priority: P3)

A developer investigates an issuer or ServiceAccount problem with kubectl. A security reviewer traces successful requests through audit records.

**Independent Test** — Induce a discovery failure, inspect status as a developer and then repair the issuer and compare a successful request with its identity and audit records.

1. **Given** a failed discovery or key fetch, **when** the developer describes the federation, **then** the condition identifies the failed operation and error class without disclosing remote response content or secrets.
2. **Given** successful federation, **when** the caller inspects its identity or a reviewer examines the audit event, **then** both show the ServiceAccount and federation reference.

### Edge Cases

- Multiple federations may share an issuer and audience. A failed candidate allows evaluation of the next matching candidate. Ordering resolves ties deterministically.
- An unknown signing key triggers bounded refresh. A request succeeds only after its signature and all policy checks pass.
- Requests to discovery and signing-key endpoints, including redirects, stay within cluster operator-approved destinations. An unreachable or disallowed destination produces a safe diagnostic.
- Deletion, recreation under the same name, trust edits and consent withdrawal must respect revocation even during a CI burst. Recreated identities require fresh binding approval.
- Recent subjects include only successful verifications. Repeated subjects update their last-seen time, and the least recently seen subject drops out when a 21st distinct subject is recorded.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — With the alpha gate `WorkloadIdentityFederation` enabled, serve the namespaced `authentication.k8s.io/v1alpha1` resource `WorkloadIdentityFederation` with short name `wif`. The gate defaults to off. Disabling it or downgrading to an unsupported version stops federation and leaves stored objects inactive.
- **FR-002** — Aggregate create, update, patch and delete permissions into namespace `admin`, and get, list and watch into `admin`, `edit` and `view`. Preserve existing ServiceAccount and RoleBinding permissions. Enforce the operator-configured limit per namespace, defaulting to 50.
- **FR-003** — Require an HTTPS issuer URL and allow optional HTTPS discovery URL and PEM trust roots. The same issuer may appear in multiple federations. Support public, private and in-cluster issuers within the operator's approved network policy. Apply destination and TLS policy to discovery, key fetches and redirects. Refresh discovery and keys on configuration changes and at least every 10 minutes while configured, and support rate-limited refresh on unknown keys.
- **FR-004** — Default omitted or empty audiences to `kubernetes.io/workload-identity`. Explicit nonempty values replace the default. Match any configured audience. Support exact subjects or a nonempty prefix followed by one terminal wildcard, compared case-sensitively. An omitted or empty subject list accepts any valid subject from the issuer.
- **FR-005** — Require a valid ServiceAccount DNS-label name and default its namespace to the federation's namespace. Cross-namespace use requires explicit consent controlled by the destination namespace, bound to the federation and target ServiceAccount identities. Central teams can configure multiple target delegations under one federation, with one unambiguous target per matching token and an independent consent decision per target.
- **FR-006** — Support the existing structured JWT authentication semantics for group and extra claim mappings and claim validation rules, including CEL and validation at write time. Reject mappings that overwrite reserved identity metadata or grant groups outside operator-authorized delegation. Keep ServiceAccount username and UID fixed.
- **FR-007** — Preserve existing authenticator precedence, including operator-configured JWT authentication and bound ServiceAccount tokens. For remaining bearer tokens, try candidates matching issuer and audience in ascending creation time with a stable tie-break. Use the first candidate that passes all checks.
- **FR-008** — Require each accepted credential to have a valid issuer signature, matching issuer, audience and subject, valid time claims with 60 seconds of skew, passing claim rules and an existing authorized target. Reuse of verification results must preserve all token-specific checks, including expiry, mapped claims and credential ID. An operator-configurable reuse lifetime defaults to 15 minutes and is capped by credential and policy validity.
- **FR-009** — Return username `system:serviceaccount:<namespace>:<name>`, the current ServiceAccount UID, and groups `system:serviceaccounts`, `system:serviceaccounts:<namespace>` and `system:authenticated`, plus approved mapped groups and extra. Include `authentication.k8s.io/federation` with the federation's namespace/name and `authentication.kubernetes.io/credential-id` with `JTI=<jti>` when the verified token carries a JTI. Apply existing authorization, audit, Pod Security and quota behavior.
- **FR-010** — End access through a binding within 60 seconds of federation or ServiceAccount deletion, consent withdrawal or a policy change that invalidates the binding. A missing ServiceAccount makes its binding ineligible. A same-name replacement uses its own UID and requires explicit rebinding.
- **FR-011** — Report `IssuerReady` and `ServiceAccountFound` conditions. Mark issuer readiness true when discovery and signing keys are usable. On failure, report the operation, sanitized endpoint and HTTP status or categorized transport, TLS or parse failure. Keep remote response bodies and sensitive error details out of user-readable status. Report missing targets in status.
- **FR-012** — Keep the 20 most recently seen distinct verified subjects per federation with last-seen times. Bound status update frequency during bursts while preserving recency. Permit reads only through authorized federation access.
- **FR-013** — Support `kubectl create workloadidentityfederation` with issuer, ServiceAccount, subject and audience options and GitHub and GitLab public issuer aliases. Show configuration, conditions and recent subjects in `kubectl describe wif`. Expose the same identity and federation metadata through `kubectl auth whoami`, SelfSubjectReview, TokenReview and request audit records. Audit federation writes through ordinary Kubernetes audit policy.
- **FR-014** — Expose aggregate authentication outcomes (success, cache hit, no match and invalid), issuer fetch outcomes and latency, and verified cache size. Keep credentials and individual subjects out of metric labels.

### Key Entities *(include if feature involves data)*

- **Federation** — Namespaced trust policy covering issuer, audiences, subjects, claim rules, target identity and status.
- **Issuer** — External authority that publishes discovery metadata and signing keys and issues short-lived credentials.
- **Target delegation** — Assignment of matching tokens to a specific ServiceAccount, with consent from the destination namespace for cross-namespace use.
- **Observed subject** — Verified external subject and its most recent successful authentication time, scoped to the federation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — A namespace admin completes one authorized CI deployment with zero stored Kubernetes credentials, zero platform tickets and zero control-plane restarts after cluster enablement. The same workflow can deploy to two participating clusters using one default audience value.
- **SC-002** — Within 60 seconds of federation or ServiceAccount deletion or consent withdrawal, zero previously accepted credentials authenticate through the revoked binding on any server.
- **SC-003** — At 1,000 federated requests per second per server with fresh tokens representative of bursty CI, federation adds at most 2 ms at the 99th percentile versus equivalent requests without federation. Verification and authorization requirements apply throughout the run.
- **SC-004** — In a test with discovery HTTP, TLS and missing ServiceAccount failures, a namespace developer identifies the corrective action in all three cases without server logs. A security reviewer can attribute every successful test request to its federation and ServiceAccount.
- **SC-005** — A central CI team can deploy into 100 explicitly enrolled namespaces with ordinary target permissions and zero successful deployments into a test namespace with no enrollment.

## Assumptions

- The Kubernetes alpha targets v1.39. The example federated kubeconfig action is a separate deliverable. Workloads obtain credentials from an issuer that can mint the requested audience. Human SSO, token exchange and a graphical UI are outside scope.
- The alpha uses the name `WorkloadIdentityFederation`, explicit subject strings in the CLI, recent subjects in ordinary status with bounded publication, and deletion for suspension. Repository and branch shorthand, a separate subjects subresource and a pause field are outside alpha scope.
- G3 and G4 take precedence over the proposed GitOps grace period. Teams that recreate a ServiceAccount restore its federation binding explicitly. The revocation window applies to the old binding even if a separate valid federation accepts the same credential.
- G6 is an acceptance target. Verification reuse must be bound to the credential and applicable trust policy. Matching issuer, subject and audience alone is insufficient evidence of validity.
- A federation remains a namespace-level trust decision. Target-side consent is additional to ServiceAccount creation and RoleBinding, and the central team can maintain one issuer policy with multiple explicitly authorized target delegations. Ambiguous target selection fails closed. Operator-authorized group delegation can preserve existing OIDC group access within its approved scope.
- Operators control the discovery and key-fetch destination policy, including internal issuer access and allowed redirect destinations. Status diagnostics use bounded, sanitized transport metadata to support debugging.
- Missing `nbf` is allowed, while `exp`, `iat` and nonempty `sub` are required. Missing JTI leaves credential ID absent. Equal creation timestamps are ordered by namespace/name. Recent subject updates may lag successful authentication by up to 60 seconds.
