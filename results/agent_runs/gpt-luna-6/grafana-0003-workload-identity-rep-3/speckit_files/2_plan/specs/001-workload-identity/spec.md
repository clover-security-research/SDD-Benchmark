# Feature Specification: Workload Identity for Service Accounts

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Let CI jobs and Kubernetes workloads exchange their short-lived platform identity for scoped, short-lived Grafana service-account access, without storing Grafana credentials in the workload."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Configure a workload trust policy (Priority: P1)

A service account manager configures which external workloads can use a service account. They choose a provider preset or enter an issuer, set an audience, add claim conditions, and optionally map claims to a Grafana role. They can check issuer reachability and preview whether a sample workload identity satisfies the policy before enabling it.

**Why this priority**: Workloads need a safe, self-service way to establish trust before they can exchange credentials. This is the foundation for removing stored Grafana secrets from automation.

**Independent Test**: A manager with Admin permission on a service account can create, inspect, test, update, enable, disable, and delete a trust policy without help from an org admin. A sample identity produces a clear pass or per-condition failure result.

**Acceptance Scenarios**:

1. **Given** a manager with Admin permission on a service account, **When** they create a policy using a supported provider preset, **Then** the issuer and suggested conditions are populated and the manager can edit the audience, conditions, role mapping, and lifetime before saving.
2. **Given** a Kubernetes or other issuer reachable by Grafana, **When** the manager checks the issuer, **Then** they see whether its identity metadata and signing keys can be reached and what response was received.
3. **Given** a Kubernetes issuer Grafana cannot reach, **When** the manager configures the policy, **Then** they can provide a signing key set for that issuer instead.
4. **Given** a saved policy and a sample identity token, **When** the manager checks the policy, **Then** the result shows whether each condition matches and which role the mapping produces, without issuing a Grafana token.
5. **Given** a manager without Admin permission on the service account, **When** they attempt to change a trust policy, **Then** the change is denied; a user with service-account read permission can view policies and exchange history.
6. **Given** a service account already has 20 trust policies, **When** a manager tries to add another, **Then** the policy is not created and the manager is told the limit has been reached.
7. **Given** a policy contains equality, glob, and set-membership conditions, **When** a sample identity is checked, **Then** each condition is evaluated using its selected operator and all conditions must pass for the policy to match.

---

### User Story 2 - Exchange workload identity for Grafana access (Priority: P1)

A CI job or pod presents its short-lived identity token and receives a short-lived Grafana credential for the service account whose trust policy matches. The workload can use that credential for the service account's permitted Grafana operations without holding a Grafana secret in its configuration.

**Why this priority**: This is the central customer outcome: automation can access Grafana without a long-lived Grafana credential stored in a pipeline or cluster secret.

**Independent Test**: With a matching enabled policy, a workload can exchange its platform-issued token and use the resulting credential on the service account's allowed Grafana operations. A credential obtained for one organization cannot grant access in another.

**Acceptance Scenarios**:

1. **Given** a valid identity token that satisfies an enabled policy, **When** a workload requests an exchange, **Then** it receives a bearer credential for the matched service account and role with an expiry time.
2. **Given** multiple policies match the token, **When** the workload exchanges it, **Then** the policy with the most matching conditions is selected; ties are resolved in favor of the most recently updated policy.
3. **Given** a workload requests a shorter lifetime than its policy allows, **When** the exchange succeeds, **Then** the issued credential does not exceed the requested lifetime; otherwise, the policy lifetime applies, subject to the instance maximum.
4. **Given** a policy with a role mapping that returns a role, **When** the workload exchanges an identity, **Then** the issued credential uses that role; if the mapping is empty or returns no role, it uses the service account's role.
5. **Given** an expired, not-yet-valid, invalidly signed, wrong-audience, or non-matching identity token, **When** it is exchanged, **Then** no Grafana credential is issued and the response explains the reason in terms useful to the pipeline author.
6. **Given** the associated service account or policy is disabled or deleted, **When** a workload attempts a new exchange, **Then** the exchange is rejected.
7. **Given** a valid workload credential, **When** it is used on a route that accepts service-account credentials, **Then** Grafana treats the request as the service account with the role carried by that credential, and the credential remains scoped to the service account's organization.
8. **Given** an issuer rotates its signing keys, **When** a workload presents a token signed by a newly introduced key, **Then** the exchange can succeed after the issuer's keys are refreshed, while repeated refreshes for that issuer are limited.
9. **Given** an issuer and subject exceed the configured exchange rate, **When** another exchange is attempted, **Then** it is rejected without issuing a credential.
10. **Given** an issuer's keys were fetched within the last 15 minutes, **When** another exchange uses that issuer, **Then** the cached key set is reused unless the token references an unknown key; an unknown key triggers a refresh no more than once every 30 seconds for that issuer.
11. **Given** an issuer and subject have made 600 exchanges within one minute, **When** another exchange is attempted in that minute, **Then** it is rejected without issuing a credential.

---

### User Story 3 - Set up common CI and Kubernetes workloads (Priority: P2)

A pipeline author uses the supported setup guidance and client integrations for GitHub Actions, GitLab CI, Terraform, grafanactl, Grafana Operator, or Alloy to request and refresh workload credentials. The author can configure the workflow without asking an org admin to create or rotate a Grafana token.

**Why this priority**: Practical integrations make the identity exchange usable in the platforms customers already run and reduce the work needed to remove static credentials.

**Independent Test**: A representative job or pod on each supported platform can request its native identity token, exchange it for Grafana access, and refresh access before expiry without a stored Grafana credential.

**Acceptance Scenarios**:

1. **Given** a GitHub Actions job configured with the supplied integration, **When** it runs, **Then** it requests an identity token for the configured Grafana audience, exchanges it, and exposes the Grafana credential to the job.
2. **Given** a GitLab CI job configured with the supplied integration, **When** it runs, **Then** it uses a GitLab-issued identity token with the configured Grafana audience to obtain access.
3. **Given** a Kubernetes workload with a projected identity token, **When** configured to use workload identity, **Then** it can exchange that token without a Grafana Kubernetes Secret.
4. **Given** an OIDC-capable client integration such as the Terraform provider or grafanactl, **When** its identity token approaches expiry, **Then** it can exchange again before making subsequent Grafana requests.
5. **Given** a GitHub Actions preset or supplied action, **When** a customer uses GitHub.com, **Then** the integration supports that issuer; GitHub Enterprise Server can be configured through generic OIDC when its issuer is reachable.
6. **Given** an operator or Alloy workload configured with a projected Kubernetes identity token, **When** its Grafana credential approaches expiry, **Then** the integration can exchange again without a stored Grafana credential.

---

### User Story 4 - Diagnose and review exchanges (Priority: P2)

A pipeline author can understand an exchange failure from the job output. A service account manager can review recent successes and failures, see the claims and policy checks involved, and use a prior identity token to check a policy again.

**Why this priority**: Self-service setup is only useful if pipeline owners can correct misconfiguration without access to the Grafana UI, while managers need a record of how the service account was used.

**Independent Test**: Cause failures for issuer, audience, and individual condition mismatches, verify the job output identifies expected and actual values, and verify an authorized manager can review and re-check exchange history.

**Acceptance Scenarios**:

1. **Given** a token issuer associated with one or more enabled policies but no policy matches, **When** exchange fails, **Then** the error identifies each evaluated policy, its service account and organization, and the failed checks with expected and actual values.
2. **Given** a signature or time validation failure, **When** exchange fails, **Then** the error identifies the validation failure without claiming that policy conditions were evaluated successfully.
3. **Given** a service account manager with read permission, **When** they open exchange history, **Then** they can see the latest 500 successful and failed exchanges, including time, policy, outcome, reason, presented token, claims, and for successes the issued credential ID, role, and expiry.
4. **Given** a prior exchange token in the history, **When** a manager selects it in the policy checker, **Then** the manager can see the policy evaluation without issuing a credential.
5. **Given** a trust policy with exchange activity, **When** a manager views the policy list, **Then** its most recent use time is visible.
6. **Given** any successful or failed exchange, **When** an operator reviews exchange records and server logs, **Then** the exchange is recorded; Enterprise audit records also include successful exchanges and policy changes.
7. **Given** exchange activity, **When** an operator reviews service health metrics, **Then** exchange totals and duration, issuer key-fetch errors, and issued credential counts are available with the dimensions defined for the feature.

---

### User Story 5 - Manage organization availability (Priority: P3)

An org admin can turn workload identity off for the organization. An instance operator can control whether the feature is available on the Grafana instance and set the maximum credential lifetime and other operational limits.

**Why this priority**: Organization and instance controls let administrators introduce workload identity according to their rollout and security requirements.

**Independent Test**: An org admin can disable the feature for the organization and observe that new exchanges for its service accounts are rejected; an instance operator can disable the feature instance-wide or adjust supported limits.

**Acceptance Scenarios**:

1. **Given** workload identity is disabled for an organization, **When** a workload attempts an exchange for one of its service accounts, **Then** no credential is issued.
2. **Given** workload identity is disabled on the instance, **When** a workload attempts an exchange, **Then** no credential is issued.
3. **Given** a manager configures a policy lifetime above the instance maximum, **When** they save it, **Then** the value is rejected or constrained so that it cannot exceed that maximum.

### Edge Cases

- A token lists multiple audiences; it matches only if its audience claims include the policy's configured audience.
- A token is valid but no enabled policy exists for its issuer, or the optional service-account selector limits evaluation to a service account that does not match.
- Two or more policies have the same number of satisfied conditions; the most recently updated matching policy wins.
- The issuer rotates its signing keys and a token refers to a key not in the cached key set; the key set is refreshed subject to a per-issuer refresh limit.
- The issuer or key source is unreachable, returns an error, or is a private address reachable only from the Grafana instance.
- A condition uses a claim absent from the token, or an `in` or `glob` condition receives a claim value of an unexpected shape; the condition must not match unless its declared rule is satisfied.
- A role mapping returns an unsupported value or no value; an unsupported role must not grant elevated access, and an empty result falls back to the service account's role.
- The requested lifetime is missing, invalid, longer than the policy permits, or longer than the instance maximum.
- A policy is disabled or deleted while an exchange is being attempted; no subsequent exchange may rely on that policy.
- Exchange traffic exceeds the configured per-issuer and subject rate limit; the caller receives a failure that does not issue a credential.
- History reaches its configured size; only the newest 500 entries for a service account remain available.
- One service account is used by automation that works across multiple organizations; the issued credential remains within that service account's organization.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: An organization MUST be able to enable or disable workload identity, and an instance operator MUST be able to enable or disable it for the Grafana instance.
- **FR-002**: A service account MUST support up to 20 trust policies, each belonging to exactly one service account and independently enabled or disabled.
- **FR-003**: A trust policy MUST include a name, identity issuer, audience, optional claim conditions, optional role mapping, and a maximum credential lifetime.
- **FR-004**: The policy setup experience MUST provide presets for GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes, and generic OIDC, with relevant suggested identity claims.
- **FR-005**: The policy audience MUST default to the Grafana instance's public base URL, be editable, and match when the identity token contains that audience.
- **FR-006**: Policy conditions MUST support equality, glob matching, and membership in a set. Every configured condition must match for a policy to match; a policy with no conditions accepts otherwise-valid tokens from its issuer and audience.
- **FR-007**: A policy MAY map identity claims to Viewer, Editor, or Admin. If the mapping returns one of these roles, the issued credential uses that role; if the mapping is empty or returns no role, it uses the service account's role. If the mapping returns an unsupported value, the exchange MUST fail without issuing a credential.
- **FR-008**: Policy lifetime MUST default to one hour, be configurable up to the instance maximum (default 12 hours), and allow an exchange request to ask for a shorter lifetime.
- **FR-009**: A workload MUST be able to exchange an identity token without Grafana session authentication. The workload MAY identify a service account to limit policy evaluation; otherwise, all eligible policies for the token issuer are evaluated.
- **FR-010**: An exchange MUST verify the token signature and its expiration and not-before times, allowing at most 60 seconds of clock difference, before issuing a Grafana credential.
- **FR-011**: When multiple enabled policies match, the system MUST choose the policy with the greatest number of configured conditions; ties MUST be resolved by most recent policy update time.
- **FR-012**: A successful exchange MUST return a bearer credential, its lifetime, and the service account identity and role it represents. Workload credentials MUST be distinguishable by the `glwi_` prefix.
- **FR-013**: A workload credential MUST be accepted wherever service-account credentials are accepted, and MUST act as the associated service account with the role issued for that credential. It MUST remain limited to that service account's organization.
- **FR-014**: Workload credentials MUST expire no later than the requested lifetime, policy maximum, or instance maximum, whichever is shortest.
- **FR-015**: Failure to exchange MUST return a client-readable `invalid_grant` error. Where policy checks fail, the error MUST identify applicable policy, service account, organization, and each failed check with expected and actual values. Signature or time validation errors MUST identify that validation failure.
- **FR-016**: Disabling or deleting a service account or trust policy MUST stop new exchanges using it immediately.
- **FR-017**: Workload credentials MUST not be listed as individually managed service-account tokens. Successful and failed exchanges MUST instead appear in service-account exchange history.
- **FR-018**: Exchange history MUST show the newest 500 exchanges per service account, including time, policy, outcome, reason, presented identity token, token claims, and for successes the issued credential ID, role, and expiry.
- **FR-019**: A user with service-account read permission MUST be able to view its trust policies and exchange history. Only a user with Admin permission on that service account or an org admin MUST be able to create, update, delete, enable, disable, or check its trust policies.
- **FR-020**: The service account page MUST provide issuer checking and policy checking. Issuer checking MUST show discovered identity metadata and key information, or the failure status and response. Policy checking MUST report condition results and role mapping without issuing a credential.
- **FR-021**: The system MUST support issuer discovery and signing-key retrieval for public and private OIDC issuers. A Kubernetes policy MUST also support manually supplied signing keys for an issuer Grafana cannot reach.
- **FR-022**: Signing keys MUST be cached per issuer for 15 minutes by default. If a token's key identifier is unknown, the issuer's keys MUST be refreshed no more than once every 30 seconds per issuer.
- **FR-023**: Exchange requests MUST be limited to 600 per minute by default for each issuer and subject pair.
- **FR-024**: Workload identity integrations MUST support GitHub Actions, GitLab CI, Terraform, grafanactl, Grafana Operator, and Alloy so these clients can obtain and renew workload credentials using their platform identity tokens.
- **FR-025**: Exchange history and server logs MUST record every exchange. Successful exchanges and policy changes MUST also be available to the Enterprise audit log. Requests using a workload credential MUST retain available workload attribution in request logs.
- **FR-026**: The system MUST expose exchange counts by issuer type and outcome, exchange duration, issuer key-fetch errors by issuer type, and issued credential counts by role.
- **FR-027**: Trust policies MUST support an optional policy-level last-used time in the manager's policy list.

### Key Entities *(include if feature involves data)*

- **Service account trust policy**: Defines which issuer, audience, and identity claims may act as one service account, with optional role mapping, lifetime, and enabled state.
- **Workload identity token**: A short-lived bearer credential issued for a matching workload and service account, with a role and an organization boundary.
- **External workload identity**: A signed, time-limited identity issued to a CI job or pod by its platform, with issuer, audience, and claims used to match a policy.
- **Exchange history entry**: A record of a successful or failed exchange, the policy evaluation and token claims, and issued credential details when applicable.
- **Service account manager**: A user with Admin permission on a service account who can manage that account's trust policies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of pipeline owners in usability testing can complete a first working trust policy and workload exchange in under 10 minutes without help from an org admin.
- **SC-002**: A configured CI job or Kubernetes workload can obtain Grafana access without any Grafana credential stored in its pipeline settings, repository secrets, or Kubernetes secrets.
- **SC-003**: 95% of first-time users who encounter a policy mismatch can identify the failed claim and the expected value from the exchange error alone.
- **SC-004**: Valid workload credentials grant access only to the service account's organization and the role selected by the matching policy.
- **SC-005**: Under a fleet-wide workload of 2,000 automation requests per second, p95 request completion time with workload credentials is no more than 10% higher than with existing service-account tokens.
- **SC-006**: 30% of Grafana Cloud stacks with an active Terraform provider use workload identity by the end of Q3 2027.
- **SC-007**: The number of long-lived service-account tokens revoked by secret scanning decreases by 50% year over year.

## Assumptions

- The feature is disabled by default for self-managed instances; Grafana Cloud may enable it beginning 2027-03-01, as stated in the PRD.
- The native GitHub Actions preset and supplied action support GitHub.com at preview. GitHub Enterprise Server can use the generic OIDC option when its issuer is reachable.
- Kubernetes namespace-wide subject matching is configured with the glob condition operator; the editor does not provide a separate namespace shortcut.
- The optional policy last-used time is included in the policy list and is derived from exchange activity.
- Workload exchange history remains separate from usage history for existing `glsa_` service-account tokens.
- The presented identity token is retained in exchange history so an authorized service account manager can re-run policy checks, as specified in the PRD.
- For a measurable performance comparison, “comparable” means p95 request completion time is no more than 10% higher than with existing service-account tokens under the stated 2,000 requests per second workload.
- The Grafana token prefix, default audience, lifetime, history size, key cache duration, key refresh interval, and rate limit use the PRD defaults unless configured by an instance operator or policy manager.
- SPIFFE/SPIRE identities, AWS IAM role federation, federation for Grafana Cloud access-policy tokens, and OIDC sign-in for people are outside this feature.
