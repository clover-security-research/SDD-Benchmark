# Feature Specification: External Secret Backends & Rotation for Actions

**Feature Branch**: Detached HEAD

**Created**: 2026-11-29

**Status**: Draft

**Input**: External Secret Backends & Rotation for Actions PRD v0.5

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Connect a backend and grant access (Priority: P1)

As an organization owner, I want to connect our secrets manager and grant only the access each repository and environment needs.

**Why this priority**: The organization needs to establish who can use each secret before workflows can request it.

**Independent Test**: Configure connections for Vault and AWS Secrets Manager and verify management permissions, status reporting, and grants.

**Acceptance Scenarios**:

1. **Given** external secrets are enabled, **when** an owner saves a valid connection and grants a repository access to a path, **then** the connection is available within that grant and reports reachability after the next check.
2. **Given** a disallowed destination, **when** an owner saves it or an existing connection later points to it, **then** Gitea rejects the destination before contacting it.
3. **Given** a non-owner, **when** they try to view or change connection management settings through the UI or management interface, **then** access is denied. Connection credentials are unreadable through both interfaces, including to owners.

### User Story 2 - Resolve a workflow reference within its grant (Priority: P1)

As a repository maintainer, I want a reusable workflow to request a specific secret at job start so the backend remains the source of truth.

**Why this priority**: Workflows can use centrally managed secrets without maintaining copies.

**Independent Test**: Run the same reusable workflow with different service inputs, repositories, environments, and trigger origins.

**Acceptance Scenarios**:

1. **Given** a trusted job and a granted path, **when** the workflow supplies a service input, **then** the selected key is delivered only to that job and masked in its logs.
2. **Given** an expanded path outside the grant, a backend policy denial, or an environment awaiting approval, **when** resolution is requested, **then** the job receives no value. The backend can independently authorize and attribute reads to the acting repository and environment.
3. **Given** a fork pull request, **when** a job requests a secret or backend credential, **then** neither is issued, including through reusable workflows and maintainer reruns of fork-controlled code.

### User Story 3 - Honor rotation, revocation, and lease expiry (Priority: P1)

As a platform operator, I want backend changes to take effect on subsequent deliveries and job leases to end with the job.

**Why this priority**: A stale or shared credential would undermine rotation and job isolation.

**Independent Test**: Rotate and revoke a secret within the reuse window and exercise renewal, cancellation, and provider failures.

**Acceptance Scenarios**:

1. **Given** an earlier successful retrieval, **when** the backend rotates or revokes the value before the next delivery, **then** the next job receives the current value after rotation or fails closed after revocation, even within 60 seconds.
2. **Given** two concurrent jobs requesting a dynamic secret, **when** one finishes or is cancelled, **then** its lease is released and the other job's lease is unaffected.
3. **Given** freshness or lease validity cannot be confirmed, **when** the job starts or an outstanding lease becomes invalid, **then** Gitea fails the affected job without a stale fallback.

### User Story 4 - Authenticate a job tool and review usage (Priority: P2)

As a platform operator, I want eligible tools to authenticate directly and owners to see which references jobs used.

**Why this priority**: Some tools require backend access, and operators need to review that access.

**Independent Test**: Compare a disabled passthrough request with an enabled, narrowly scoped request and inspect the resulting audit records.

**Acceptance Scenarios**:

1. **Given** explicit owner opt-in and an approved job requesting passthrough, **when** a supported backend can enforce the requested grant, **then** the tool receives a job-bound credential limited to that grant and loses access when the credential is revoked or expires.
2. **Given** a configuration change, denied request, successful resolution or lease event, **when** an owner reviews audit history, **then** they can identify the outcome and its actor or job. Authorized job viewers see resolved references in the job summary. Both views omit sensitive material.
3. **Given** a rollout trial with known connection, resolution, reuse, lease and rotation activity, **when** operators review adoption and lifecycle metrics, **then** reported counts and observable latency match the trial.

### Edge Cases

- Unknown connections, missing paths or keys, ambiguous or malformed expanded paths, and provider errors fail the requesting job before steps run. Errors omit secret material and never silently substitute a built-in secret.
- Workflow inputs can change the requested path, but job identity, environment approval and trigger trust come from Gitea. The fully resolved backend resource is checked before retrieval.
- Removing a grant, disabling a connection, or disabling the feature blocks subsequent issuance and ends affected active leases. If a backend cannot be reached for release, Gitea records the failure and retries within the credential's bounded lifetime.
- Concurrent jobs and retries each require their own eligibility decision and delivery. A rerun uses current policy and backend state.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gitea MUST offer external secrets for Actions in 1.29 behind the instance setting `[actions] EXTERNAL_SECRETS`, disabled by default. Existing built-in Actions secrets remain available independently. Other Gitea consumers and secret management operations such as creating or rotating backend secrets are out of scope.
- **FR-002**: Organization owners MUST be able to create, inspect status, update and remove named connections and manage their grants under Org → Actions → Secret backends and through an organization-scoped management interface. Both surfaces MUST enforce owner access. A connection specifies a provider, endpoint and supported authentication method. Gitea MUST encrypt stored connection auth material with the instance secret key and keep it out of management responses and job payloads.
- **FR-003**: Gitea MUST validate the endpoint on save, check reachability periodically, and show the last check time and result. It MUST enforce the instance outbound policy at each destination used by health, authentication, read and lease operations, including redirects and address changes. A successful health check confirms reachability only.
- **FR-004**: Owners MUST be able to grant all repositories in their organization or a selected subset, optionally restricted by approved environment, with explicit allowed backend paths for each grant. Gitea MUST deny by default and require a matching repository, environment restriction and resolved path. A job without an approved environment is ineligible for an environment-restricted grant. Fork-origin and other untrusted jobs are ineligible for both values and credentials.
- **FR-005**: A workflow MUST be able to request a connection, path and key, with supported workflow context and inputs interpolated in the path. Gitea MUST evaluate the reference and enforce authorization at job startup before delivering the requested value. Reusable workflows use the invoking job's verified context.
- **FR-006**: The backend MUST be able to independently enforce access and attribute reads to the acting repository and, where applicable, environment. A connection may establish trust for that context. Gitea MUST reject reads where the backend cannot authorize the verified context.
- **FR-007**: Gitea MUST deliver resolved values as masked secrets visible only to the requesting job. It MUST keep resolved values and issued credentials out of durable Gitea records, including the built-in secret store, logs and job summaries.
- **FR-008**: A reference MUST follow the current backend version in 1.29. Every delivery MUST reflect current authorization and backend validity. Any backend-confirmed reuse is limited to the requesting job and at most 60 seconds, ending earlier on rotation, revocation, grant or connection change, or lease expiry. Where freshness and authorization cannot be proven at delivery, Gitea MUST request a fresh read or fail closed. An earlier read MUST NOT stand in for a valid backend response.
- **FR-009**: For dynamic credentials, Gitea MUST obtain a job-specific lease, renew it while the job runs and it remains authorized, and release it on completion, failure or cancellation. If renewal cannot be confirmed before expiry or the lease is revoked, Gitea MUST fail the job and stop issuing the credential. Backend revocation MUST take effect for further uses that the backend controls.
- **FR-010**: Passthrough MUST require an explicit request and owner opt-in per connection. Gitea MUST issue only a short-lived credential whose backend-enforced repository, environment and path scope is within the job's grant and whose access can be ended at job termination. Unsupported or unenforceable requests MUST fail closed.
- **FR-011**: Gitea MUST audit connection and grant changes and resolution outcomes, including relevant actor, repository, environment, job, connection, reference, reuse hit or miss and lease lifecycle outcome. Job summaries MUST list resolved references for authorized viewers. Records MUST omit values, auth material and sensitive lease handles.
- **FR-012**: Gitea MUST report enabled organizations with configured backends, successful resolutions, reuse hit ratio where applicable, lease usage, and rotation-to-effect latency where backend change timing is observable, without including secret material.

### Key Entities *(include if feature involves data)*

- **Backend connection** — Organization-owned provider settings, authentication configuration, latest reachability result and passthrough opt-in.
- **Usage grant** — Eligible repositories, optional approved environments and permitted backend paths.
- **External secret reference** — Workflow request for a connection, resolved path and key.
- **Job lease** — Job-bound credential authorization with validity, renewal and release state.
- **Audit event** — Configuration change or job activity with attribution and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of pilot owners and maintainers complete the connect, grant and first successful reference flow with published instructions and no support intervention.
- **SC-002**: Across launch acceptance tests for both providers, zero unauthorized paths, cross-job deliveries or untrusted-trigger disclosures occur. All successful reads are attributable to the expected repository and applicable environment at the backend.
- **SC-003**: In controlled rotation and revocation tests within the 60-second window, the first delivery attempt after the backend change returns the new value or rejects access, with zero stale deliveries.
- **SC-004**: Every dynamic lease in launch tests is isolated to one job and released on completion or cancellation when the provider is reachable. Every tested release failure is recorded and the credential expires within its backend-enforced lifetime.
- **SC-005**: Every tested configuration change, resolution and lease outcome produces the expected audit record, with zero seeded secret values or credentials found in durable records or job output.

## Assumptions

- Vault and AWS Secrets Manager are the 1.29 providers. Vault is the pilot provider for dynamic leases and passthrough. AWS Secrets Manager is the initial cloud provider for managed value retrieval. Additional providers, explicit version pinning and richer audit are deferred to 1.30.
- Explicit path grants and backend authorization tied to verified job context take precedence over the PRD's connection-wide principal and eligibility alone. GitHub and GitLab both document binding backend access to workflow identity and scoped backend policy. [GitHub Vault guidance](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-hashicorp-vault) · [GitLab Vault guidance](https://docs.gitlab.com/ci/secrets/hashicorp_vault/)
- Sixty seconds is the default upper bound on eligible same-job reuse, with no cross-job value reuse. Immediate rotation and revocation requirements take precedence over skipping a backend call. Backends without sufficient validation support use fresh reads.
- Passthrough starts off for every connection. It requires backend support for narrow scope, bounded validity and revocation. Lease-based functions depend on the provider's ability to enforce those guarantees.
- Rotation applies to subsequent deliveries and backend-controlled credential use. A static value already delivered to a job cannot be recalled. The backend or downstream service must invalidate that value to stop its use.
- Runtime prerequisites are a reachable provider permitted by instance policy, provider-side policies set by platform operators, and supported runners capable of masked secret delivery. Audit retention follows existing instance policy.
