# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document: Workload Identity for Service Accounts ('Keyless CI'), PRD rev 4 (2026-12-04), epic IAM-2388, feature toggle `workloadIdentity`."

## Overview

Automation that talks to Grafana (CI pipelines, Kubernetes operators, release tooling) authenticates today with long-lived service-account tokens stored as pipeline or cluster secrets. Those tokens leak and are painful to rotate.

Workload Identity lets a service account accept the short-lived, signed identity token that the workload's own platform already issues (GitHub Actions, GitLab CI, Kubernetes, or any standards-compliant OIDC issuer). An administrator of the service account describes which workloads may act as it in a **trust policy**. The workload exchanges its platform token for a short-lived Grafana **workload token**. No Grafana credential is stored in the pipeline.

**Personas**

- **Workload**: a CI job or pod holding a platform-issued identity token. It has no Grafana session.
- **Pipeline author**: writes the workflow or chart; usually not a Grafana admin; sees the pipeline log, not the Grafana UI.
- **Service account manager**: holds Admin on a specific service account (often an Editor on the team that owns the pipeline).
- **Org admin**: creates service accounts, can manage every trust policy in the org, can turn Workload Identity off for the org.
- **Instance operator**: runs the Grafana server and owns its configuration file.

**In scope**: the Grafana server behaviour (trust policies, token exchange, acceptance of workload tokens, exchange history, permissions, configuration, observability) and the Grafana UI for managing it.

**Out of scope**: signing people in with identity tokens; removing or deprecating existing service-account tokens; SPIFFE/SPIRE and AWS IAM-role federation; Grafana Cloud access-policy tokens; the client integrations that live in other repositories (GitHub Action, GitLab CI component, Terraform provider, grafanactl, Grafana Operator, Alloy). The server contract in this specification is what those clients build on.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A pipeline calls Grafana with no stored Grafana secret (Priority: P1)

A service account manager adds a trust policy to a service account, naming the issuer (for example GitHub Actions) and the conditions a workload's token must meet (for example `repository = kestrel/observability-as-code`). A job in that repository presents its platform identity token to Grafana, receives a workload token valid for one hour, and uses it to call the Grafana API as the service account. The stored `GRAFANA_TOKEN` secret is deleted.

**Why this priority**: This is the whole point of the feature (goals G1 and G3). Every other story builds on a working, safe exchange.

**Independent Test**: Create a service account and one trust policy, present a matching token from a test issuer to the exchange endpoint, and use the returned token to perform an API call that the service account is allowed to perform. Present a non-matching token and confirm no token is issued.

**Acceptance Scenarios**:

1. **Given** an enabled trust policy on service account `ci-dashboards` for the GitHub Actions issuer with condition `repository equals kestrel/observability-as-code`, **When** a job in that repository exchanges its identity token, **Then** it receives a workload token with the `glwi_` prefix, a one-hour expiry, and the service account's UID and role in the response.
2. **Given** a workload token from scenario 1, **When** the job calls any API route that accepts service-account tokens, **Then** the request is authorised exactly as the service account with the role the token carries, within the service account's org only.
3. **Given** the same policy, **When** a job from a different repository exchanges its token, **Then** no workload token is issued and the response is an `invalid_grant` failure.
4. **Given** a token whose signature cannot be verified with the issuer's current keys, or which is expired, not yet valid, or has no expiry, **When** it is exchanged, **Then** no workload token is issued and no trust-policy information is revealed.
5. **Given** Workload Identity is switched off for the instance (the default) or for the service account's org, **When** any token is exchanged or any workload token is used, **Then** the request is refused.

---

### User Story 2 - A service account manager manages trust policies without an org admin (Priority: P1)

Lena is an Editor who holds Admin on the `ci-dashboards` service account. She opens the service account, chooses **Add trust policy**, picks a preset (GitHub Actions, GitLab.com, GitLab self-managed, Kubernetes, Generic OIDC), and the form fills in the issuer and audience and suggests conditions. She can edit, enable, disable and delete the policies of that service account, and nobody else's.

**Why this priority**: Without policy management there is nothing to exchange against, and self-service by the pipeline's owning team is goal G5.

**Independent Test**: As a user with Admin on one service account and no org-admin role, create, edit, disable, enable and delete a trust policy on that service account; confirm the same actions are refused on a service account the user has no Admin permission on, and that a user with only view permission can list but not change policies.

**Acceptance Scenarios**:

1. **Given** a user holding Admin on a service account, **When** they add a trust policy using the GitHub Actions preset, **Then** the issuer and audience are pre-filled, `repository`, `ref` and `environment` are offered as suggested conditions, and the saved policy appears in the service account's trust-policy list.
2. **Given** a service account with 20 trust policies, **When** a manager tries to add another, **Then** the request is refused with a message stating the limit.
3. **Given** a user with only view permission on the service account, **When** they open it, **Then** they can see the trust policies but cannot create, change, delete or check them.
4. **Given** a user with Admin on service account A only, **When** they address a policy of service account B (directly or by supplying B's policy identifier under A's address), **Then** the request is refused.
5. **Given** a policy for a shared public issuer (GitHub Actions or GitLab.com) with no condition that pins the token to a specific owner, repository or project, **When** the manager tries to save it, **Then** the save is refused with an explanation.
6. **Given** a service account that is managed by Grafana on behalf of a plugin (an external service account), **When** anyone tries to add a trust policy to it, **Then** the request is refused.

---

### User Story 3 - A pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

Priya copies a working workflow into a new repository. Her job fails. The failure message in her pipeline log tells her what her token presented and, when her job names the service account it expects, which policy check failed and what value was expected. She asks the service account manager to add her repository and re-runs.

**Why this priority**: Clear failures are goal G5 and a named ask of a design partner, but they depend on Stories 1 and 2 and must be balanced against not disclosing configuration to strangers.

**Independent Test**: Exchange a validly signed token that fails one condition, once naming the service account and once not, and compare the two failure descriptions against the disclosure rules in the requirements.

**Acceptance Scenarios**:

1. **Given** a validly signed token whose audience matches and whose `repository` claim differs from the policy's condition, and a request that names the service account, **When** the exchange fails, **Then** the description lists the policy name, service account name, org ID and name, and each failed check with expected and actual values, in the form:

   ```
   policy "deploy-main" (service account ci-dashboards, org 3 "Platform"):
     repository: expected "brightline/dashboards", got "brightline/dashboards-v2"
   ```

2. **Given** the same token and a request that does not name a service account, **When** the exchange fails, **Then** the description states that no trust policy matched, echoes the token's own issuer, audience, subject and commonly used claims, tells the author to name the service account for more detail, and includes a reference identifier — and reveals no policy, service account or org information.
3. **Given** a token that fails signature or time validation, **When** it is exchanged, **Then** the description says only that (signature not verifiable, expired, not yet valid, or missing expiry).
4. **Given** a failed exchange by a validly signed token that was evaluated against a service account's policies, **When** the service account manager opens the exchange history, **Then** they see the full per-check detail for that attempt regardless of what the pipeline was shown.

---

### User Story 4 - One service account serves read-only and deploy jobs (Priority: P2)

Kestrel wants pull-request runs to plan with read-only access and runs on `main` to apply. The service account's own role is Admin. Lena sets the policy's role mapping to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`. Pull-request jobs receive a Viewer token; `main` jobs receive an Admin token.

**Why this priority**: Removes the need for duplicate service accounts and encourages least privilege, but the feature is usable without it.

**Independent Test**: With a service account whose role is Admin and the mapping above, exchange one token with `ref` = `refs/heads/main` and one with another ref; confirm the roles in the responses and that the Viewer token cannot perform a write.

**Acceptance Scenarios**:

1. **Given** the mapping above on a service account whose role is Admin, **When** a pull-request job exchanges its token, **Then** the issued token carries Viewer and write requests made with it are refused.
2. **Given** the same policy, **When** a job on `main` exchanges its token, **Then** the issued token carries Admin.
3. **Given** a mapping that returns Admin on a service account whose role is Viewer, **When** a token is exchanged, **Then** the issued token carries Viewer (the mapping never raises the role above the service account's own), and the editor warns the manager about this when the policy is saved.
4. **Given** a policy with a role mapping that returns nothing or an unrecognised value for a token, **When** that token is exchanged, **Then** the exchange fails with a description saying the role mapping produced no role.
5. **Given** a policy with no role mapping, **When** a token is exchanged, **Then** the issued token carries the service account's role.

---

### User Story 5 - A private Kubernetes cluster or self-managed GitLab is trusted (Priority: P2)

Magnus (org admin, self-managed Grafana) adds a Kubernetes trust policy with his private cluster's issuer address, presses **Check issuer** to confirm Grafana can reach it, and adds the condition `sub = system:serviceaccount:grafana:grafana-operator`. For a cluster Grafana cannot reach at all, he pastes the cluster's public key set into the policy instead. For the company's internal GitLab, whose pipelines are all theirs, he adds a policy with no conditions.

**Why this priority**: Required for goal G2 and a design partner, but it is the area with the most network exposure and needs operator-controlled safeguards.

**Independent Test**: On an instance whose operator has allowed a private issuer address, create a Kubernetes policy, run Check issuer, and exchange a token from that issuer; repeat with an issuer address that has not been allowed and confirm it is refused without Grafana contacting it.

**Acceptance Scenarios**:

1. **Given** the instance operator has allowed the private cluster's issuer address, **When** Magnus runs Check issuer, **Then** he sees the issuer's published identity, where its keys are served from, and the identifiers and types of its current keys.
2. **Given** an issuer address that is on a private, loopback or link-local network and has not been allowed by the operator, **When** anyone saves a policy for it, checks it, or exchanges a token for it, **Then** Grafana does not contact it and reports that the destination is not permitted.
3. **Given** Check issuer fails, **When** the result is shown, **Then** it states the category of failure (name not resolved, connection refused, timed out, secure-connection failure, HTTP status code, invalid or mismatching metadata, destination not permitted) and never the content of the response.
4. **Given** a Kubernetes policy with a pasted key set, **When** a token signed by one of those keys is exchanged, **Then** it is verified against that policy only, and the pasted keys are never used for any other policy.
5. **Given** a GitLab (self-managed) policy with no conditions, **When** any job from that GitLab exchanges its token with the right audience, **Then** it receives a token for the service account.
6. **Given** the issuer rotates its keys, **When** a token signed with a new key is exchanged, **Then** the exchange succeeds without any administrator action.

---

### User Story 6 - A manager reviews exchanges and tests a policy (Priority: P3)

The service account page has an **Exchanges** tab listing recent exchanges for its policies (successes and failures), with time, policy, outcome and reason, the token's claims, and, for successes, the issued token's identifier, role and expiry. **Check policy** lets the manager paste a token, or pick a past attempt from the history, and see whether each condition holds and which role the mapping returns, without issuing anything.

**Why this priority**: Diagnostic and audit value; the core flow works without it.

**Independent Test**: Perform one successful and one failed exchange, open the Exchanges tab, confirm both are listed with the fields above and that no presented or issued token is retrievable; run Check policy from a history entry and from a pasted token.

**Acceptance Scenarios**:

1. **Given** successful and failed exchanges for a service account, **When** a user with view permission opens the Exchanges tab, **Then** they see up to the 500 most recent entries with the listed fields.
2. **Given** any history entry, **When** it is viewed or exported by any means, **Then** neither the presented identity token nor the issued workload token can be recovered from it.
3. **Given** a manager runs Check policy with a pasted token, **Then** they see whether the signature verified, whether issuer and audience matched, the result of each condition, and the role the mapping would produce; no token is issued, no history entry is written, and the pasted token is not retained.
4. **Given** a manager picks a past attempt from the history, **When** they run Check policy against the current policy, **Then** the recorded claims are re-evaluated against the policy as it is now.
5. **Given** a successful entry in the history whose issued token has not expired, **When** a manager revokes it, **Then** that workload token stops being accepted.

---

### User Story 7 - Access is cut off when trust is withdrawn (Priority: P1)

A service account manager disables a trust policy after a repository is compromised; an org admin disables a service account; an org admin turns Workload Identity off for the org. New exchanges stop at once, and workload tokens already issued stop working shortly after, without waiting out their lifetime.

**Why this priority**: Workload tokens can live up to twelve hours. Without revocation, withdrawing trust would not take effect for up to twelve hours, which is worse than today's tokens, which stop working when deleted.

**Independent Test**: Issue a workload token, then in turn disable the policy, disable the service account, lower the service account's role, and turn the feature off for the org; after each, confirm new exchanges fail immediately and the existing token is refused within the stated bound.

**Acceptance Scenarios**:

1. **Given** an issued workload token, **When** its trust policy is disabled or deleted, **Then** new exchanges against that policy fail immediately and the token is refused within 60 seconds.
2. **Given** an issued workload token, **When** its service account is disabled or deleted, **Then** new exchanges fail immediately and the token is refused within 60 seconds.
3. **Given** an issued workload token carrying Admin, **When** the service account's own role is lowered to Viewer, **Then** within 60 seconds the token acts with no more than Viewer.
4. **Given** a policy that was disabled and later re-enabled, **When** a token issued before the disable is used, **Then** it is still refused.
5. **Given** an org admin turns Workload Identity off for the org, **Then** exchanges for that org's service accounts fail immediately and its issued tokens are refused within 60 seconds.

---

### User Story 8 - An instance operator controls and observes the feature (Priority: P3)

The instance operator enables Workload Identity, sets the ceiling on token lifetime, the exchange rate limit, the history size, and which private issuer addresses Grafana may contact. Operators can see exchange volume, outcomes, latency, issuer fetch errors and tokens issued, and can trace an API request back to the pipeline run that made it.

**Why this priority**: Needed for rollout and operations, not for the core user value.

**Independent Test**: Change each setting and observe the corresponding behaviour change; perform exchanges and confirm they are counted and logged; make an API request with a workload token and find the pipeline attribution in the request log.

**Acceptance Scenarios**:

1. **Given** default configuration, **When** the instance starts, **Then** Workload Identity is off, the exchange endpoint and policy management are unavailable, and `glwi_` tokens are refused.
2. **Given** the instance's maximum workload token lifetime is 12 hours, **When** a manager sets a policy's maximum lifetime to 13 hours, **Then** the save is refused.
3. **Given** a request made with a workload token, **When** the operator reads the request log, **Then** the entry carries the token's attribution (for example repository, ref and run identifier).

---

### Edge Cases

- **Several service accounts match the same token.** When a request does not name a service account and the token satisfies policies belonging to more than one service account (in the same or different orgs), no token is issued; the workload must name the service account. This prevents another team or org from capturing a pipeline by adding a more specific policy.
- **Several policies of one service account match.** The policy with the most conditions wins; ties go to the most recently updated.
- **Named service account does not exist, is disabled, or has no matching policy.** The exchange fails with the same generic description in all three cases unless the token is validly signed and its audience matches one of that service account's policies.
- **Org header on a workload-token request.** A request may carry an org selector header. If it names the token's org it is accepted; if it names any other org the request is refused. A workload token never acts in an org other than its service account's.
- **Token has several audiences.** It matches when one entry equals the policy's audience exactly. Partial or substring matches do not count.
- **Condition names a claim the token does not have, or the claim is not text.** The condition fails; this includes list-valued claims.
- **Workload asks for a longer lifetime than the policy allows.** The policy's maximum is used. A request for zero or a negative lifetime is refused.
- **Platform token is exchanged more than once.** Allowed while the platform token is valid; long-running workloads re-exchange the same projected token.
- **Unknown key identifier in a token.** Triggers at most one key refresh per issuer every 30 seconds; floods of unknown key identifiers do not cause more outbound requests than that.
- **Issuer is unreachable but keys are cached.** Cached keys continue to be used until the cache lifetime ends; after that, exchanges for that issuer fail with an "issuer unreachable" description.
- **Issuer's published identity differs from the address it was fetched from.** The issuer is rejected.
- **A token signed by this Grafana for some other purpose is presented as a workload token**, or a workload token is presented where another Grafana-signed token is expected. Refused in both directions.
- **A flood of forged tokens naming a real pipeline's subject.** Does not consume that pipeline's rate-limit budget and does not write to any service account's exchange history.
- **Service account is moved, renamed, or its role changes between exchange and use.** The token keeps identifying the same service account; role is never above the service account's current role.
- **Policy limit reached, or history at capacity.** The 21st policy is refused; the oldest history entries are removed.
- **A service account with extra permissions assigned directly to it.** A token down-scoped by role mapping still has those directly assigned permissions; the policy editor says so.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account and to that service account's org. A service account MUST be able to hold up to 20 trust policies; attempts to exceed the limit MUST be refused.
- **FR-002**: A trust policy MUST have a name (unique within its service account), an issuer, an audience, an optional list of conditions, an optional role mapping, a maximum token lifetime, and an enabled/disabled state that can be changed individually.
- **FR-003**: The system MUST offer these issuer presets, each pre-filling the issuer where it is fixed and suggesting conditions:

  | Preset | Issuer | Suggested conditions |
  |---|---|---|
  | GitHub Actions | `https://token.actions.githubusercontent.com` | `repository`, `ref`, `environment` |
  | GitLab.com | `https://gitlab.com` | `project_path`, `ref` |
  | GitLab (self-managed) | the GitLab address | `project_path`, `ref` |
  | Kubernetes | the cluster's service-account issuer address, or a pasted public key set | `sub` |
  | Generic OIDC | any issuer address | — |

- **FR-004**: An issuer MUST be a secure (`https`) address without query or fragment. A token's issuer matches a policy only when the two are identical.
- **FR-005**: The audience MUST default to the instance's public address (its root URL), MUST be editable, and MUST NOT be empty. A token matches when one of its audience entries is exactly equal to the policy's audience.
- **FR-006**: Conditions MUST be a list of `{claim, operator, value}` with operators `equals` (exact text match), `glob` (text match where `*` stands for any run of characters) and `in` (exact match against any of a list of values). A condition on a claim that is absent or not a text value MUST fail.
- **FR-007**: A token satisfies a policy when its issuer is identical to the policy's, its audience matches (FR-005) and every condition holds. A policy with no conditions accepts every token from its issuer with the right audience.
- **FR-008**: For issuers that serve many unrelated customers — at minimum GitHub Actions and GitLab.com, identified by issuer address regardless of the preset chosen, and extendable by the instance operator — a policy MUST contain at least one condition that pins the token to a specific owner, repository, project or subject, and the owner part of that value MUST NOT be a wildcard. Policies that do not meet this MUST be refused on save and MUST NOT be honoured at exchange.
- **FR-009**: For all other issuers, the editor MUST show a clear warning before a policy with no conditions is saved, stating that every workload of that issuer will be trusted.
- **FR-010**: Role mapping MUST be optional. It is an expression over the token's claims, in the same syntax as the role-mapping expression already used for JWT sign-in, that returns `Viewer`, `Editor` or `Admin`. An expression that is not valid MUST be refused on save.
- **FR-011**: The role carried by an issued token MUST be: the service account's role when the policy has no role mapping; otherwise the role the mapping returns, limited to at most the service account's own role. A mapping can lower a token's role but can never raise it above the service account's role. No other role value (including server-administrator status) can be produced.
- **FR-012**: When a policy has a role mapping and it returns nothing, an error, or a value other than the three roles for a given token, the exchange MUST fail; it MUST NOT fall back to the service account's role.
- **FR-013**: The policy editor MUST warn when a mapping names a role above the service account's current role, and MUST state that permissions assigned directly to the service account apply to every token regardless of mapped role.
- **FR-014**: A policy's maximum lifetime MUST default to 1 hour, MUST be at least 1 minute, and MUST NOT exceed the instance's maximum workload token lifetime (default 12 hours).
- **FR-015**: A Kubernetes policy MAY hold a pasted key set instead of relying on a reachable issuer. A pasted key set MUST contain only public verification keys, MUST be validated on save, and MUST be used only to verify tokens for the policy it belongs to.
- **FR-016**: Trust policies MUST NOT be attachable to service accounts that Grafana manages on behalf of plugins (external service accounts).

**Issuer keys and outbound requests**

- **FR-017**: For policies without a pasted key set, the system MUST obtain the issuer's verification keys from the issuer's published discovery metadata. The metadata's stated issuer identity MUST equal the policy's issuer; otherwise the issuer is rejected.
- **FR-018**: All requests to issuers (discovery metadata and keys, during exchange, on policy save, and for Check issuer) MUST use secure transport, MUST be bounded in time and response size, and MUST NOT be sent to loopback, link-local (including cloud instance-metadata addresses) or private-network destinations unless the instance operator has explicitly allowed that destination. The rule MUST be applied to the address actually connected to, to the key location named in the metadata, and to every redirect.
- **FR-019**: The instance operator MUST be able to list the private issuer destinations Grafana may contact. By default the list is empty.
- **FR-020**: The system MUST contact an issuer only when at least one enabled trust policy names it, or when a user permitted to manage trust policies runs Check issuer or saves a policy for it. A token naming an issuer with no enabled policy MUST NOT cause any outbound request.
- **FR-021**: Issuer keys MUST be cached per issuer for the configured period (default 15 minutes). When a token names a key identifier not in the cached set, the system MUST refresh that issuer's metadata and keys, at most once every 30 seconds per issuer.
- **FR-022**: Only asymmetric signature schemes MUST be accepted for presented tokens. Unsigned tokens and tokens signed with a shared-secret scheme MUST be refused.

**Exchange**

- **FR-023**: Workloads MUST be able to exchange a platform identity token at `POST /api/workload-identity/token`, following the standard OAuth token-exchange request shape, with parameters carried in the request body only:

  ```
  grant_type=urn:ietf:params:oauth:grant-type:token-exchange
  subject_token=<identity token>
  subject_token_type=urn:ietf:params:oauth:token-type:id_token
  service_account=<optional service account UID>
  requested_lifetime=<optional seconds>
  ```

  The endpoint requires no Grafana session or credential; the identity token is the credential.
- **FR-024**: Before any policy is evaluated, the system MUST verify the token's signature with the issuer's keys (or the policy's pasted key set), and its validity period with 60 seconds of leeway. A token with no expiry MUST be refused. Nothing read from an unverified token may influence the outcome beyond selecting which issuer's keys to try.
- **FR-025**: When the request names a service account, only that service account's enabled policies MUST be evaluated.
- **FR-026**: When the request does not name a service account, the system MUST evaluate every enabled policy for the token's issuer. If the matching policies all belong to one service account, that service account is used. If they belong to more than one service account, the exchange MUST fail with a description asking the workload to name the service account.
- **FR-027**: Among matching policies of the chosen service account, the one with the most conditions MUST be used; ties go to the most recently updated policy.
- **FR-028**: An exchange MUST succeed only if the feature is on for the instance and for the service account's org, the service account exists and is enabled, and the chosen policy is enabled.
- **FR-029**: The issued token's lifetime MUST be the smaller of the policy's maximum lifetime and the lifetime the workload asked for, if any.
- **FR-030**: A successful response MUST contain the workload token (prefixed `glwi_`), the token type `Bearer`, the remaining lifetime in seconds, the service account's UID, and the role the token carries. It MUST be marked as not cacheable.
- **FR-031**: A failed exchange MUST return a `400` response with error `invalid_grant` and a human-readable description, written for a pipeline author reading a pipeline log. Malformed requests MUST return the corresponding standard token-exchange error instead. Rate-limited requests MUST return a "too many requests" response that says when to retry.
- **FR-032**: Failure descriptions MUST follow these disclosure rules:
  1. If the token is not verifiable (unknown issuer, no enabled policy for the issuer, signature failure, expired, not yet valid, no expiry), the description states only that category. The response for "no policy for this issuer" and "signature could not be verified" MUST be indistinguishable.
  2. If the token is verified, the description MAY always echo the token's own issuer, audience, subject and attribution claims, and MUST include a reference identifier that a service account manager can find in the exchange history or the server log.
  3. Policy name, service account name, org ID and name, and expected-versus-actual values for the issuer and audience checks are disclosed only for policies of a service account the request named.
  4. Expected values of conditions and of the role mapping outcome are disclosed only under rule 3 and only for policies whose audience the token matched.
  5. When no service account was named, the description says that no policy matched (or that several service accounts matched), and that naming the service account gives more detail.
- **FR-033**: Exchanges MUST be rate limited to the configured number per minute (default 600) per issuer and subject, counted only for tokens whose signature verified. Requests whose token cannot be verified MUST be limited separately per requesting client so they cannot exhaust a legitimate workload's allowance.

**Workload tokens**

- **FR-034**: A workload token MUST be signed by the instance, MUST be verifiable without contacting anything outside the instance, and MUST identify: the org, the service account, the role, the trust policy it was issued under, a unique token identifier, and its issue and expiry times. It MUST also carry attribution copied from the presented token where present: `repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`.
- **FR-035**: Workload tokens MUST be distinguishable from every other token the instance signs. A token the instance signed for another purpose MUST NOT be accepted as a workload token, and a workload token MUST NOT be accepted wherever another instance-signed token is expected.
- **FR-036**: Workload tokens MUST be accepted, as `Authorization: Bearer glwi_…`, on every API route that accepts service-account tokens, and MUST act as the service account with the role the token carries, so that permissions, audit and usage reporting treat the request as coming from that service account.
- **FR-037**: A workload token MUST act only in its service account's org. A request carrying an org selector header that names a different org MUST be refused, as is the case for service-account tokens today.
- **FR-038**: A workload token MUST be refused, no later than 60 seconds after the change, when any of the following becomes true: the service account is disabled or deleted; the trust policy it was issued under is disabled or deleted; Workload Identity is turned off for the org or the instance; the individual token is revoked (FR-047). A token issued before a policy or service account was disabled MUST remain refused if that policy or service account is later re-enabled.
- **FR-039**: The effective role of a workload token MUST never exceed the service account's current role; a lowering of the service account's role MUST take effect on issued tokens within 60 seconds.
- **FR-040**: Accepting a workload token MUST NOT require a database read on each request; FR-038 and FR-039 are to be met with instance-held state that is refreshed in the background. Using a workload token MUST cost the instance no more than using a service-account token does today.
- **FR-041**: Workload tokens MUST NOT appear in the service account's token list.

**Lifecycle and history**

- **FR-042**: Disabling or deleting a service account, disabling or deleting a trust policy, or turning the feature off for the org MUST stop new exchanges for it immediately. Deleting a service account MUST delete its trust policies and exchange history.
- **FR-043**: The system MUST keep an exchange history per service account of the most recent exchanges (default 500, configurable), removing older entries at least every 10 minutes.
- **FR-044**: A history entry MUST record: time, the policy (if one was chosen or evaluated), outcome (success or failure), reason including per-check results, the presented token's claims, the reference identifier, and for successes the issued token's identifier, role and expiry.
- **FR-045**: History entries MUST NOT contain the presented identity token, its signature, or the issued workload token. Neither MUST be written to any log.
- **FR-046**: History entries MUST be written only for tokens whose signature verified, and a failure MUST be recorded only against service accounts whose policies were actually evaluated for that token under FR-025/FR-026. Unverifiable attempts are recorded in the server log only.
- **FR-047**: A user permitted to manage a service account's trust policies MUST be able to revoke an individual unexpired workload token from its history entry.
- **FR-048**: The service account page MUST show an **Exchanges** tab with the history, and a trust-policies section below the existing tokens section with the preset picker, the policy form and a live preview of the conditions.

**Checks**

- **FR-049**: **Check issuer** MUST perform the same retrieval an exchange would, under the same destination rules (FR-018), and show on success the issuer's stated identity, the key location, and the identifiers, types and intended use of its keys. On failure it MUST show only a failure category and, where applicable, the HTTP status code. It MUST NOT return response bodies or headers from the contacted address.
- **FR-050**: **Check policy** MUST accept either a pasted identity token or a history entry, and show: whether the signature verified (pasted tokens only), whether issuer and audience match, the result of each condition with expected and actual values, and the role the mapping would produce after the limit in FR-011. It MUST NOT issue a token, MUST NOT write a history entry, and MUST NOT retain or log a pasted token.
- **FR-051**: Check issuer and Check policy MUST be rate limited per user.

**Permissions**

- **FR-052**: Two new permissions MUST exist, scoped to individual service accounts: `serviceaccounts.trustpolicies:read` (list trust policies, view exchange history) and `serviceaccounts.trustpolicies:write` (create, edit, enable, disable, delete trust policies; Check issuer; Check policy; revoke an issued token).
- **FR-053**: The read permission MUST be included wherever view access to a service account is granted today, and both permissions wherever Admin on a service account is granted today, so that anyone holding Admin on a service account can manage its trust policies with no extra setup. Org admins MUST hold both for every service account in their org.
- **FR-054**: Every management request MUST be confined to the caller's org, and a policy identifier MUST be honoured only when it belongs to the service account named in the request.
- **FR-055**: Org admins MUST be able to turn Workload Identity off and on for their org from the service accounts settings area. The default for an org is on when the instance has the feature enabled.
- **FR-056**: The management interface MUST consist of:

  | Method and path | Required permission | Purpose |
  |---|---|---|
  | `GET /api/serviceaccounts/{id}/trust-policies` | trust policies read | list policies |
  | `POST /api/serviceaccounts/{id}/trust-policies` | trust policies write | create |
  | `PUT /api/serviceaccounts/{id}/trust-policies/{uid}` | trust policies write | update, enable, disable |
  | `DELETE /api/serviceaccounts/{id}/trust-policies/{uid}` | trust policies write | delete |
  | `POST /api/serviceaccounts/{id}/trust-policies/check-issuer` | trust policies write | Check issuer |
  | `POST /api/serviceaccounts/{id}/trust-policies/{uid}/check` | trust policies write | Check policy |
  | `GET /api/serviceaccounts/{id}/exchanges` | trust policies read | exchange history |
  | `POST /api/serviceaccounts/{id}/exchanges/{entry}/revoke` | trust policies write | revoke an issued token |

**Configuration and rollout**

- **FR-057**: The feature MUST be available only when both the `workloadIdentity` feature toggle and the instance setting are on. The instance setting MUST default to off. When off, the exchange endpoint and management interface are unavailable and `glwi_` tokens are refused.
- **FR-058**: The instance operator MUST be able to configure, in a `[workload_identity]` section: `enabled` (default `false`), `max_workload_token_lifetime` (default `12h`), `issuer_cache_ttl` (default `15m`), `exchange_rate_limit` (default `600` per minute per issuer and subject), `history_size` (default `500`), the allowed private issuer destinations (FR-019, default empty), and additional shared public issuers (FR-008, default empty).

**Observability**

- **FR-059**: The system MUST expose: a count of exchanges by issuer kind and outcome (`grafana_workload_identity_exchanges_total`), exchange duration (`grafana_workload_identity_exchange_duration_seconds`), issuer fetch errors by issuer kind (`grafana_workload_identity_issuer_fetch_errors_total`), and tokens issued by role (`grafana_workload_identity_tokens_issued_total`). No measurement may be labelled with values taken from presented tokens.
- **FR-060**: Every exchange MUST be written to the server log under the logger name `workloadidentity`, and every trust-policy change, org-level on/off change and token revocation MUST be logged with who made it. Where an audit log is available (Enterprise), successful exchanges and those changes MUST also be recorded there.
- **FR-061**: Requests made with a workload token MUST carry the token's attribution in the request log. Values originating from presented tokens MUST be length-limited and made safe for logs and for display before they are stored, logged or shown.

### Key Entities *(include if feature involves data)*

- **Trust policy**: A statement that workloads presenting tokens from a given issuer, for a given audience, meeting given conditions, may act as one service account. Attributes: identifier, org, service account, name, enabled state, issuer, issuer kind (GitHub, GitLab.com, GitLab self-managed, Kubernetes, generic), audience, conditions, role mapping, maximum lifetime, optional pasted public key set, who created it, creation and update times, and the time it was last disabled.
- **Issuer key cache**: Per issuer, the last retrieved discovery metadata and public keys and when they were retrieved. Shared by all policies naming that issuer; never populated from pasted key sets.
- **Exchange history entry**: A record of one exchange attempt by a verified token. Attributes: org, service account, policy (if any), outcome, reason and per-check results, the presented token's claims, reference identifier, and for successes the issued token's identifier, role, expiry and revoked state. Never holds a usable token.
- **Workload token**: A short-lived credential issued by an exchange. Identifies org, service account, role, originating policy, unique identifier, validity period and pipeline attribution. Not stored by Grafana; not listed among the service account's tokens.
- **Org Workload Identity setting**: Per-org on/off switch controlled by org admins.
- **Instance Workload Identity settings**: Operator-owned configuration (FR-058).
- **Service account** (existing): Owner of trust policies; its org, enabled state and role bound what any workload token issued for it can do.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A GitHub Actions job, a GitLab job and a Kubernetes pod can each call Grafana successfully with no Grafana credential stored in the pipeline, repository or cluster.
- **SC-002**: A service account manager who is not an org admin can go from opening the service account to a first successful exchange in under 10 minutes (median, usability testing).
- **SC-003**: In usability testing, at least 80% of pipeline authors given a failed exchange can state the cause or the next action using only the pipeline log.
- **SC-004**: Without an explicit policy setting, 100% of issued workload tokens expire within 1 hour; no workload token ever outlives the instance maximum.
- **SC-005**: After a trust policy or service account is disabled or deleted, or the feature is turned off for an org, 100% of new exchanges are refused immediately and 100% of previously issued tokens are refused within 60 seconds.
- **SC-006**: In testing across at least two orgs, no workload token is ever accepted in an org other than its service account's, and no workload token ever acts with a role above its service account's current role.
- **SC-007**: A caller who has not named a service account, or whose token is not verifiable, learns nothing about any trust policy, service account or org from an exchange response.
- **SC-008**: No presented identity token or issued workload token can be recovered from the exchange history, the server log or the audit log.
- **SC-009**: With default configuration, Grafana makes no outbound request to a loopback, link-local or private-network destination as a result of any trust policy, check or exchange, and no response content from a contacted issuer is ever shown to a user.
- **SC-010**: At a sustained 2,000 API requests per second authenticated with workload tokens, database load attributable to authentication is no higher than for the same traffic authenticated with service-account tokens.
- **SC-011**: An issuer key rotation causes zero failed exchanges beyond those arriving within the 30-second refresh interval.
- **SC-012**: For any API request made with a workload token, an operator can identify the originating pipeline run from the request log alone.
- **SC-013**: Adoption: 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by the end of Q3 2027, and service-account tokens revoked by secret scanning fall by 50% year over year.

## Assumptions

**Decisions that differ from, or tighten, the PRD.** Nobody was available to confirm these; each was resolved in the safer direction and should be reviewed by the PRD author and the security reviewers before planning is finalised.

1. **Issued tokens are revocable (PRD §6.4, FR-14).** The PRD says only that *new* exchanges stop when a policy or service account is disabled, and that the token is trusted on its own claims without any lookup. With lifetimes up to 12 hours that would leave a deleted service account usable for up to 12 hours. This spec requires issued tokens to stop working within 60 seconds (FR-038, FR-039), met without a per-request database read (FR-040), which keeps goal G6.
2. **Role mapping cannot raise the role (PRD FR-6).** The PRD lets the mapping replace the service account's role with any of Viewer/Editor/Admin. A service account manager is typically an Editor; an unrestricted mapping would let them mint org Admin tokens, bypassing the existing rule that nobody can give a service account a role above their own. Here the mapping is capped at the service account's role (FR-011). The PRD §4.1 flow still works when the `ci-dashboards` service account's role is Admin, which an org admin sets.
3. **A configured mapping that returns nothing fails the exchange (PRD FR-6).** The PRD falls back to the service account's role, which is the *highest* available role, so a mapping written for one branch would silently grant full access to every other. FR-012 fails closed.
4. **Org selector header cannot switch orgs (PRD §7).** The PRD says requests may carry the org header "like user sessions". Taken literally this contradicts goal G4. FR-037 follows the existing service-account-token behaviour: a matching header is accepted, a different org is refused. A pipeline managing several orgs (Northwind Freight) uses one service account and trust policy per org and names the service account on each exchange.
5. **No instance-wide capture of a pipeline (PRD FR-9).** The PRD picks the most specific matching policy across the whole instance. Any org's admin or service account manager could then add a more specific policy for someone else's repository and silently redirect that pipeline (and whatever it uploads) to their own service account. FR-026 keeps the "workload need not know its service account" convenience when exactly one service account matches and otherwise requires the workload to name it.
6. **Failure descriptions are not a directory of the instance (PRD FR-12, §8.2).** The PRD returns every same-issuer policy's name, service account, org and expected values to an unauthenticated caller. On a shared issuer, anyone with a GitHub account can obtain a validly signed token with any audience. FR-032 keeps the §4.4 message for callers that name the service account and gives a generic but still actionable message otherwise; full detail is always in the exchange history.
7. **Presented tokens are not stored (PRD FR-16, §9 `subject_token`).** A stored identity token is a replayable credential: anyone with view access to the history could exchange it and act as the service account. FR-045 stores claims only; Check policy re-runs a past attempt from its recorded claims (FR-050).
8. **History is written only for verified tokens (PRD FR-16).** Otherwise an unauthenticated caller could fill any service account's history with forged content and push out real entries (FR-046).
9. **Shared public issuers need a pinning condition (PRD FR-5).** A condition-less policy on GitHub Actions or GitLab.com would trust every user of those services. FR-008 refuses it. Condition-less policies remain available for self-managed GitLab, Kubernetes and generic issuers (PRD §4.3) with a warning (FR-009).
10. **Outbound requests to issuers are restricted (PRD §6.2, §6.5).** The PRD has Grafana follow issuer metadata anywhere with the standard outbound client and show response bodies in Check issuer. That would let anyone who manages a service account read from internal services and cloud metadata addresses through Grafana. FR-018/FR-019/FR-049 block internal destinations unless the operator allows them and never return response content. Self-managed operators with private clusters (PRD §4.2) add the cluster's issuer to the allowed list once, or use a pasted key set.
11. **Rate limiting does not trust unverified subjects (PRD §6.3).** FR-033 counts the per-subject limit only after verification so forged tokens cannot lock out a real pipeline.
12. **Workload tokens are kept distinct from other instance-signed tokens (PRD §6.4).** The instance signing key is also used for identity tokens forwarded to plugins and data sources; FR-035 prevents one being used as the other.
13. **Individual token revocation was added (FR-047)** so that a leaked `glwi_` token (the prefix exists so scanners can find them) can be cancelled without disabling the pipeline's policy.
14. **Permission names.** PRD §8.1 lists `serviceaccounts:read` for viewing while §10 introduces dedicated permissions. The dedicated permissions govern (FR-052), and are granted alongside existing view and Admin access, so the PRD's "who" columns hold.

**PRD open questions, resolved for this spec**

- GitHub Enterprise Server: no dedicated preset at preview; such issuers can be used through Generic OIDC. (The GitHub Action itself is out of scope here.)
- "Last used" per trust policy in the list view: not included in this spec; the Exchanges tab provides the information.
- Kubernetes namespace-wide `sub` shortcut: not a form feature; achievable with the `glob` operator.
- Reusing the exchange history UI for service-account-token usage: kept separate; not in scope.

**Other assumptions**

- The contract elements named in this spec (endpoint paths, the `glwi_` prefix, setting names, permission names, metric names, the feature-toggle name) come from the approved PRD and are treated as externally visible interface, not implementation choices.
- `{id}` in management paths is the service account's existing numeric identifier, as in today's service account API; `service_account` in the exchange request is the service account's UID.
- A workload token's role replaces the service account's basic role only. Permissions assigned directly to the service account, or through its team memberships, continue to apply.
- Exchange history claims may contain personal data supplied by the issuer (for example a user's login or email). They are visible to anyone with view access to the service account's trust policies and are retained only within the history size limit.
- "Immediately" for stopping new exchanges means the next exchange request handled after the change is committed.
- The operator is responsible for serving Grafana over secure transport; the exchange endpoint carries bearer credentials in both directions.
- The same identity token may be exchanged repeatedly while valid; single-use enforcement is not required.
- Frontend and backend changes are delivered separately, as is the repository's practice; the backend contract is usable on its own by API clients.
- Rollout follows the PRD: off by default; design-partner preview 2027-01-18; public preview in 13.2; Grafana Cloud from 2027-03-01; GA in 13.4.
- Depends on existing capabilities: service accounts and their per-resource permissions, the instance signing keys, the role-mapping expression language used for JWT sign-in, and the service account pages in the UI.
