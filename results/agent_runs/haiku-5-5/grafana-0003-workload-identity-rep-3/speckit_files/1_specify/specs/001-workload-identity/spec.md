# Feature Specification: Workload Identity for Service Accounts (Keyless CI)

**Feature Branch**: `001-workload-identity` (directory name only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Workload Identity for Service Accounts ("Keyless CI")' (rev 4, 2026-12-04). Feature toggle `workloadIdentity`; public preview 13.2, GA 13.4, Grafana Cloud from 2027-03-01."

## Summary

Today, every pipeline, Kubernetes operator, or release job that calls Grafana authenticates with a long-lived service-account token (`glsa_…`) stored as a CI or Kubernetes secret. These tokens are rarely rotated, leak often, and break pipelines when rotated. Workload Identity lets a Grafana service account trust the short-lived identity tokens that CI platforms and Kubernetes already issue to each job or pod. An administrator describes which workloads may act as a service account (a **trust policy**). A workload presents its own platform identity token, receives a short-lived Grafana access token, and no Grafana credential is stored in the pipeline.

## Scope

**In scope**

- Trust policies attached to a service account: create, edit, enable/disable, delete, with presets for GitHub Actions, GitLab.com, self-managed GitLab, Kubernetes, and generic OpenID Connect issuers.
- A public exchange that turns a platform identity token into a short-lived Grafana access token.
- Role mapping per policy, so one service account can serve read-only and read-write workloads.
- Use of the short-lived tokens on every API route that accepts service-account tokens.
- Admin tools to check an issuer and check a policy without issuing a token.
- An exchange history per service account, and the error messages shown to pipeline authors when an exchange fails.
- An organization-level switch and an instance-level configuration.

**Out of scope**

- Signing people in with OpenID Connect identity tokens (existing user login is unchanged).
- Removing or deprecating `glsa_` service-account tokens.
- Workload federation with SPIFFE/SPIRE identities and AWS IAM roles (planned for 2027 H2).
- Federation for Grafana Cloud access policies (`glc_` tokens), which the Cloud IAM team delivers separately.
- GitHub Enterprise Server issuers during the public preview (only github.com is supported).

## Clarifications

### Session 2026-12-24

No interactive clarification was possible. The open questions in the PRD (section 13) and other ambiguities were resolved as follows; each decision is also recorded in the Assumptions section.

- Q: Should the GitHub Action also support GitHub Enterprise Server issuers at preview? → A: No. Only github.com is supported during the public preview, as the PRD leans.
- Q: Should each trust policy show a "last used" timestamp in the list view? → A: Yes. It is the time of the most recent successful exchange for that policy, taken from the exchange history.
- Q: Should Kubernetes policies accept a namespace-wide `sub` shortcut (`system:serviceaccount:<ns>:*`) in the form? → A: No. Namespace-wide matching is done with a `glob` condition, so the wildcard is always visible in the condition list.
- Q: Should the exchange history UI be reused for `glsa_` token usage later? → A: Keep them separate for this feature. The exchange history is specific to workload identity; reuse for `glsa_` tokens is a later decision.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Pipeline owner lets a CI repository deploy dashboards without a stored token (Priority: P1)

A platform engineer who is an Editor and holds Admin on a service account opens that service account, adds a trust policy for GitHub Actions, and names the repository that may use it. The pipeline obtains its own platform identity token, exchanges it for a Grafana access token, and runs its tools. No Grafana credential is stored in the repository's secrets. The policy can also map the workload to a role based on the branch, so pull-request runs get read-only access and runs on `main` get write access.

**Why this priority**: This is the core value of the feature. It removes the most common static credential in CI and is the renewal condition of two design partners.

**Independent Test**: Create a service account, add a GitHub Actions trust policy for one repository with a role mapping, run a workflow from that repository on a branch and on `main`, and confirm each run gets the expected role and no Grafana secret is needed.

**Acceptance Scenarios**:

1. **Given** a service account and an Admin holder who is not an org admin, **When** that holder adds a GitHub Actions trust policy with the repository condition, **Then** the policy is saved and listed on the service account page without involving an org admin.
2. **Given** an enabled policy for repository `kestrel/observability-as-code` with a role mapping that returns `Viewer` for non-`main` refs and `Admin` for `main`, **When** a workflow from that repository runs on a pull-request ref, **Then** the exchange succeeds and the issued access token has the `Viewer` role.
3. **Given** the same policy, **When** the same repository runs on `main`, **Then** the issued access token has the `Admin` role.
4. **Given** a successful exchange, **When** the workflow log is read, **Then** it shows the service account name, the role, and the expiry time (for example "Viewer, expires in 60m").
5. **Given** a workflow that holds no Grafana secret, **When** it calls the Grafana API with the issued access token, **Then** requests are authorized as the service account with the issued role.

---

### User Story 2 - Pipeline author fixes a failed exchange from the pipeline log (Priority: P1)

A pipeline author copies a working workflow into a different repository. The exchange fails. The failure message in the pipeline log names the policy, the service account, the organization, and each condition that did not hold, with the expected and actual values. The author sends that message to the service account manager, who adds the new repository to the policy. The author re-runs the job and it succeeds. The author never opens the Grafana UI.

**Why this priority**: Clear failure messages are what make the feature self-serve (G5). Without them, every failed exchange becomes a support ticket.

**Independent Test**: Run a workflow from a repository not named in an existing policy and confirm the log message contains the policy name, service account name, organization ID and name, and the failed condition with expected and actual values. Add the repository and confirm the re-run succeeds.

**Acceptance Scenarios**:

1. **Given** an enabled policy requiring `repository = brightline/dashboards`, **When** a token from `brightline/dashboards-v2` is exchanged, **Then** the response is an invalid-grant failure whose description states the policy name, the service account name, the organization ID and name, and "repository: expected "brightline/dashboards", got "brightline/dashboards-v2"".
2. **Given** a failed exchange, **When** the service account manager adds the repository to the policy's condition, **Then** the same workflow's next exchange succeeds without any change in the pipeline.
3. **Given** a token whose signature cannot be verified or whose expiry has passed, **When** it is exchanged, **Then** the failure description says the signature or expiry check failed, instead of listing condition mismatches.
4. **Given** a token whose issuer has no enabled policy, **When** it is exchanged, **Then** the failure says that no enabled trust policy for that issuer exists on this Grafana instance, and does not reveal policies of other service accounts or organizations.

---

### User Story 3 - Platform team lets a Kubernetes operator on a private cluster authenticate (Priority: P2)

An organization admin adds a Kubernetes trust policy to a service account, using the cluster's service-account issuer address. Before saving, the admin uses "Check issuer" to confirm that Grafana can reach the cluster's discovery information and signing keys, or to see the HTTP status and response body if it cannot. The admin adds a condition that the subject equals the operator's service account. The operator then authenticates with its projected token and no stored Grafana token.

**Why this priority**: Self-hosted and private clusters are a large share of enterprise customers. Without this, they keep using static tokens.

**Independent Test**: Against a reachable test cluster issuer, run "Check issuer" and confirm the discovery document and keys are shown; then exchange a projected token for the matching subject and confirm success. Against an unreachable address, confirm the HTTP status and response body are displayed.

**Acceptance Scenarios**:

1. **Given** an issuer that is reachable from the Grafana instance, **When** the admin runs "Check issuer", **Then** the discovered metadata and the key set are displayed.
2. **Given** an issuer that cannot be reached or returns an error, **When** the admin runs "Check issuer", **Then** the HTTP status and response body are displayed so the admin can diagnose the problem.
3. **Given** a Kubernetes policy holding a pasted key set and no reachable issuer, **When** a token signed by that key set is exchanged, **Then** the exchange succeeds without contacting the issuer.
4. **Given** a key rotation at the issuer, **When** a token signed with a new key is presented, **Then** the exchange succeeds without any manual action by the admin.

---

### User Story 4 - Team trusts every pipeline on a self-managed GitLab (Priority: P2)

An admin adds a GitLab (self-managed) policy with no conditions, meaning every job from that GitLab instance may act as the service account. Jobs post annotations without any stored token.

**Why this priority**: It is the simplest path for an organization that owns all pipelines on its GitLab, and it shows that conditions are optional.

**Independent Test**: Add a policy with no conditions, run jobs from two different projects on the same GitLab, and confirm both succeed. Disable the policy and confirm both now fail.

**Acceptance Scenarios**:

1. **Given** an enabled policy for a GitLab issuer with no conditions, **When** jobs from any two projects on that GitLab are exchanged, **Then** both succeed.
2. **Given** that policy is disabled, **When** a job from the same GitLab is exchanged, **Then** the exchange fails and the failure message says the policy is disabled.

---

### User Story 5 - Admin controls, revokes and audits workload access (Priority: P2)

A service account manager reviews the exchange history on the service account's *Exchanges* tab, which lists the last 500 exchanges, successful and failed, with time, policy, outcome, reason, token claims, and for successes the issued token's identifier, role, and expiry. The manager can disable or delete a policy or the service account, and new exchanges stop immediately. An organization admin can turn Workload Identity off for the whole organization.

**Why this priority**: Security teams need visibility and a kill switch; this is also the answer to "which pipeline run deleted this dashboard?".

**Independent Test**: Perform several successful and failed exchanges, confirm they appear in the history in order with correct details, then disable the policy and confirm the next exchange fails immediately.

**Acceptance Scenarios**:

1. **Given** 510 exchanges have been made for a service account, **When** the Exchanges tab is viewed, **Then** it lists the 500 most recent and no older exchanges.
2. **Given** an enabled policy with recent exchanges, **When** the policy is disabled, **Then** the next exchange presenting a matching token fails at once.
3. **Given** a service account is disabled or deleted, **When** a matching token is exchanged, **Then** the exchange fails at once.
4. **Given** an organization admin turns Workload Identity off for their organization, **When** a token is exchanged for a service account in that organization, **Then** the exchange is refused and existing workload tokens are no longer accepted.
5. **Given** a workload token issued for a service account, **When** it is listed, **Then** it does not appear on the service account's *Tokens* tab but does appear in the Exchanges tab.

---

### User Story 6 - Admin tests a policy against a real token before relying on it (Priority: P3)

A service account manager pastes an identity token, or picks one from the exchange history, into "Check policy". The tool shows whether each condition holds, which role the role mapping returns, and whether the policy would match, without issuing any Grafana token.

**Why this priority**: It shortens the debug loop for policy authors and avoids creating history noise, but the feature works without it.

**Independent Test**: Paste a token from a known repository and confirm the displayed condition results match an actual exchange outcome, and confirm no new Grafana token or history entry for a successful exchange is produced.

**Acceptance Scenarios**:

1. **Given** a token whose repository matches and whose branch is `main`, **When** it is checked against a policy with role mapping, **Then** each condition shows as held and the displayed role is the mapped role.
2. **Given** the same token, **When** it is checked, **Then** no access token is issued.

---

### Edge Cases

- A token whose audience does not contain the policy's audience is rejected; the failure lists the audience as the failed check.
- A token from an issuer with several enabled policies is matched to the most specific policy (the one with the most conditions). When two policies have the same number of conditions, the most recently updated one wins.
- A workload passes a specific service account identifier: only that service account's policies are considered; if none match, the failure names only that service account.
- A role mapping that is empty, returns nothing, or returns an unknown role: the token carries the service account's own role for empty or no-result cases; an unknown value is treated as a failed exchange with a clear message.
- A requested lifetime longer than the policy's maximum is capped at the maximum; a shorter request is honored.
- A token presented to the exchange more than the allowed rate for its issuer and subject is refused with a rate-limit message that tells the pipeline when to retry.
- An issuer rotates its signing keys: a token with an unknown key identifier triggers at most one refresh of that issuer's keys in any 30-second window, so exchanges succeed after rotation without admin action.
- A policy's issuer fetch fails temporarily: the failure message says the issuer could not be reached and includes the HTTP status, and no token is issued.
- A service account reaches the maximum of 20 trust policies: creating another policy is refused with a clear message.
- Workload tokens sent to an API route that does not accept service-account tokens are refused exactly as a `glsa_` token would be.
- A workload token from organization A used with organization B's `X-Grafana-Org-Id` header is refused.
- The history is pruned to the newest 500 exchanges per service account; older exchanges are removed within 10 minutes of exceeding the limit.
- Deleting a policy keeps its exchange history, with the policy shown as deleted.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: Admins MUST be able to create, view, edit, enable, disable and delete trust policies on a service account; each policy belongs to exactly one service account.
- **FR-002**: A service account MUST be able to hold up to 20 trust policies; attempts beyond that are refused with a clear message.
- **FR-003**: Each trust policy MUST have a name, an issuer, an audience, zero or more conditions, an optional role mapping, and a maximum token lifetime.
- **FR-004**: The policy editor MUST offer presets for GitHub Actions, GitLab.com, GitLab (self-managed), Kubernetes, and a generic OpenID Connect issuer, each pre-filling the issuer and suggesting conditions as listed in the presets table in the PRD (section 5, FR-3). The editor MUST show a live preview of the conditions as they are being entered.
- **FR-005**: The audience MUST default to the instance's root URL and MUST be editable.
- **FR-006**: Conditions MUST be a list of claim, operator and value, where operator is one of `equals`, `glob` or `in`. Conditions are optional.
- **FR-007**: The role mapping MUST be an optional expression over the identity token's claims, written in the same syntax administrators already use for role mapping in JWT login. It MUST evaluate to `Viewer`, `Editor` or `Admin`. When it yields a role, the issued token carries that role instead of the service account's own role. When it is empty or yields nothing, the issued token carries the service account's role.
- **FR-008**: The maximum token lifetime MUST default to 1 hour and MAY be raised up to the instance limit (default 12 hours). A workload MAY request a shorter lifetime but never a longer one than the policy allows.

**Exchange**

- **FR-009**: Any workload holding an identity token MUST be able to exchange it for a Grafana access token without any Grafana account or session; the identity token is the only credential.
- **FR-010**: A workload MUST NOT need to know which service account it maps to. Grafana MUST consider every enabled policy whose issuer matches the token's issuer and choose the most specific match, using the tie-break rules in Edge Cases.
- **FR-011**: A workload MAY name a specific service account to limit consideration to that service account's policies.
- **FR-012**: Grafana MUST verify the identity token's signature against the issuer's current keys, its expiry and not-before times (with 60 seconds of leeway), its audience, and every condition of the matched policy.
- **FR-013**: On success, the exchange MUST return an access token, its type, its lifetime in seconds, and the service account identifier and role it carries. Access tokens MUST be visibly identifiable as workload tokens by their prefix (`glwi_`) so secret scanners can recognize them.
- **FR-014**: On failure, the exchange MUST return an invalid-grant error with a description written for the pipeline author, as specified in FR-020 to FR-023.
- **FR-015**: Exchanges MUST be limited to 600 per minute per issuer and subject; exceeding it MUST be refused with a message that says when to retry.

**Issuer keys**

- **FR-016**: Built-in discovery MUST be used for GitHub Actions and GitLab.com. For other issuers, Grafana MUST read the issuer's standard discovery document and then fetch its keys from the location the document names.
- **FR-017**: Issuers MAY be private (reachable only inside the customer's network). Grafana MUST use the instance's standard outbound connection settings to reach them and MUST follow discovery locations wherever they point.
- **FR-018**: A Kubernetes policy MAY hold a pasted key set instead of a reachable issuer; such policies MUST NOT require any network access to the issuer.
- **FR-019**: Fetched keys MUST be reused for 15 minutes. When a token presents a key the cache does not contain, the keys for that issuer MUST be refreshed once, at most once every 30 seconds per issuer.

**Failure messages**

- **FR-020**: When an exchange fails because of policy conditions, the description MUST list, for each enabled policy considered, the policy name, the service account name, the organization ID and name, and each check that did not hold with its expected and actual values.
- **FR-021**: When the signature or time checks fail, the description MUST say which check failed, and MUST NOT list condition mismatches in that case.
- **FR-022**: When no enabled policy matches the token's issuer, the description MUST say so and MUST NOT reveal policies belonging to other service accounts or organizations.
- **FR-023**: Failure descriptions MUST NOT include the identity token, the access token, or any secret.

**Using workload tokens**

- **FR-024**: Workload tokens MUST be accepted on every API route that accepts service-account tokens, and requests MUST act as the service account with the role the token carries.
- **FR-025**: Workload tokens MUST be bound to the organization of their service account; a request for a different organization MUST be refused.
- **FR-026**: Authorizing a workload request MUST NOT require a per-request lookup in the database. Peak fleet traffic (about 2,000 requests per second from one CI fleet during a `terraform plan`) MUST NOT add database load compared with equivalent `glsa_` token traffic.
- **FR-027**: Workload identities MUST appear in access control, audit and usage statistics as service-account activity.
- **FR-028**: Workload tokens MUST NOT appear on the service account's *Tokens* tab; they MUST appear in the Exchanges tab.

**Lifecycle**

- **FR-029**: Disabling or deleting a service account, or disabling or deleting one of its trust policies, MUST stop new exchanges that depend on it immediately.
- **FR-030**: Workload tokens already issued MUST stop being accepted when the service account is disabled or deleted, or when the owning policy is disabled or deleted, or when the organization has turned Workload Identity off. [Assumption recorded: the PRD is silent on already-issued tokens; revocation on these events is the safer choice and is consistent with FR-029.]

**Exchange history**

- **FR-031**: Every exchange, successful or failed, MUST be recorded and shown on the service account's *Exchanges* tab, with time, policy, outcome, reason, the identity token's claims, the presented identity token, and for successes the issued token's identifier, role and expiry.
- **FR-032**: The Exchanges tab MUST show the most recent 500 exchanges per service account, pruned no later than 10 minutes after the limit is exceeded.
- **FR-033**: A manager MUST be able to take a presented token from the history and run it through "Check policy".
- **FR-034**: The policy list MUST show each policy's last successful exchange time, taken from the history.

**Checks**

- **FR-035**: "Check issuer" MUST show, for a given issuer, the discovery metadata and key set that an exchange would use, or, when a fetch fails, the HTTP status and response body.
- **FR-036**: "Check policy" MUST show, for a presented identity token and a policy, whether each condition holds and which role the mapping returns, and MUST NOT issue an access token or write an exchange history entry for a successful check.

**Permissions**

- **FR-037**: Trust policies MUST be viewable by anyone with read access to the service account, and creatable, editable, checkable and deletable by anyone with Admin on the service account and by organization admins.
- **FR-038**: The management permission MUST be granted through the existing service-account View and Admin levels with no extra setup; no new role assignment is required.
- **FR-039**: Organization admins MUST be able to turn Workload Identity off for their organization from the service-account settings; while off, exchanges for that organization are refused.
- **FR-040**: The instance operator MUST be able to enable the feature and set its limits (maximum token lifetime, issuer cache time, exchange rate limit, history size) in the instance configuration. The feature MUST be off by default on self-managed instances.

**Observability**

- **FR-041**: Every exchange MUST be logged on the server, and successful exchanges and policy changes MUST be written to the audit log on Enterprise.
- **FR-042**: Requests made with a workload token MUST carry the token's attribution claims (repository, ref, run, project path, pipeline, subject) in the request log.
- **FR-043**: Operators MUST be able to see exchange counts by outcome and issuer type, exchange duration, issuer fetch errors by issuer type, and tokens issued by role.

**Clients**

- **FR-044**: The Grafana project MUST provide a GitHub Action and a GitLab CI component that obtain the platform identity token for the configured Grafana URL, exchange it, and make the access token available to later steps.
- **FR-045**: The Terraform provider and the Grafana command-line tool MUST accept an identity token from an environment variable or a file and MUST re-exchange before the access token expires.
- **FR-046**: Requests MAY carry the organization header with a workload token, as they do with user sessions and `glsa_` tokens, so existing scripts work unchanged.

### Key Entities

- **Service account**: The existing Grafana identity that workloads act as. It owns zero to 20 trust policies and a history of exchanges.
- **Trust policy**: A rule saying which platform identity tokens may act as a service account. It has a name, an issuer, an audience, optional conditions, an optional role mapping, a maximum lifetime, an enabled flag, and a record of who created it and when.
- **Condition**: One check on an identity token claim, such as "repository equals X" or "ref matches a pattern", with an operator and a value.
- **Issuer**: The platform or cluster that signs identity tokens (for example GitHub Actions, GitLab, or a Kubernetes cluster). Each issuer has discovery metadata and a set of signing keys that Grafana caches.
- **Workload token**: A short-lived access token issued by a successful exchange. It carries the organization, the service account, the role, the policy that matched, and the platform attribution claims. It expires after its lifetime and cannot be listed as a regular token.
- **Exchange record**: One history entry for a successful or failed exchange, with its outcome, reason, claims and presented token, and, for successes, the issued token's identifier, role and expiry.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A pipeline owner with Admin on a service account can add a working trust policy for a CI repository and see a successful exchange in the next run, with no Grafana secret stored in the pipeline; median setup time is under 10 minutes in usability testing.
- **SC-002**: 100% of failed exchanges caused by a policy condition display the policy name, service account name, organization, and the expected and actual value of each failed check in the pipeline log.
- **SC-003**: After a pipeline author reports a failed exchange, the service account manager can fix the policy and the next run succeeds without any action by an organization admin, in at least 90% of usability-test scenarios.
- **SC-004**: An exchange is refused within one second of the policy, service account, or organization being disabled or deleted.
- **SC-005**: A Kubernetes operator on a cluster reachable only inside the customer network authenticates successfully after a single "Check issuer" confirms reachability, with no stored Grafana token.
- **SC-006**: Sustained CI bursts of 2,000 requests per second using workload tokens cause no more database load than the same volume using `glsa_` tokens.
- **SC-007**: After a service account's signing keys are rotated at the issuer, pipelines continue to exchange successfully without any admin action.
- **SC-008**: The exchange history shows the most recent 500 exchanges per service account, and a manager can find the pipeline run behind any request in the request log.
- **SC-009**: Within one quarter of public preview, the share of Grafana Cloud stacks with an active Terraform provider that use Workload Identity reaches 30%, and secret-scanning revocations of `glsa_` tokens fall by 50% year over year.

## Assumptions

- **Preview scope**: The public preview supports github.com only; GitHub Enterprise Server is deferred (PRD open question 1, resolved).
- **Last-used timestamp**: The policy list shows the last successful exchange per policy, derived from the exchange history, rather than a separate counter (PRD open question 2, resolved).
- **Namespace-wide Kubernetes matching**: Done with a `glob` condition, not a dedicated shortcut in the form (PRD open question 3, resolved).
- **Separate history**: The exchange history UI is specific to workload identity; reuse for `glsa_` token usage is deferred (PRD open question 4, resolved).
- **Revocation of issued tokens**: Workload tokens already issued stop working when their service account, policy, or organization setting is disabled or deleted (FR-030). The PRD does not say this explicitly; it is chosen to match FR-014 and the stated intent to stop new exchanges "immediately".
- **Users and existing login**: People continue to sign in exactly as today; no change to user login or the existing identity-token login settings.
- **Existing tokens are untouched**: `glsa_` tokens continue to work with no change in behavior or deprecation.
- **Feature availability**: The feature is off by default on self-managed instances and is enabled by default on Grafana Cloud from 2027-03-01, as in the PRD rollout.
- **Default limits**: Maximum token lifetime 1 hour by default, up to 12 hours; 15-minute key cache; 600 exchanges per minute per issuer and subject; 500 history entries per service account; 20 policies per service account; 60 seconds of clock leeway.
- **Role names**: The role mapping returns one of the three existing basic roles (`Viewer`, `Editor`, `Admin`); custom roles are out of scope.
- **Trust in the issuer**: Grafana trusts an issuer's identity tokens only as far as the policy's conditions say; the admin is responsible for choosing conditions narrow enough for their pipelines (for example, pinning the repository).
- **Client tools**: The GitHub Action, GitLab CI component, Terraform provider support and Grafana command-line support are delivered alongside the public preview and are tracked as separate deliverables from the server feature.
- **Dates and milestones**: Public preview in version 13.2 (2027-02-10), GA in 13.4 (2027-05-12), Grafana Cloud from 2027-03-01, as stated in the PRD.
- **Entity and naming details** (table names, internal components, metric names, claim encodings and the exchange endpoint path) are intentionally left to the planning phase; this specification states only the user-visible behavior and limits.
