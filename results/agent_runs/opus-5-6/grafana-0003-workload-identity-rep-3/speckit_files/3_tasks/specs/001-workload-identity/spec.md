# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity`

**Created**: 2026-12-26

**Status**: Draft

**Input**: PRD "Workload Identity for Service Accounts ('Keyless CI')", rev 4 (2026-12-04), tracking IAM-2388. References such as "PRD FR-9" or "PRD §6.5" point to that document; plain `FR-0xx` numbers are defined here.

## Overview

CI jobs, pipelines and Kubernetes pods authenticate to Grafana today with long-lived service-account tokens (`glsa_…`) stored as secrets. These leak and break pipelines when rotated. Workload Identity lets a service account accept the short-lived, signed identity token (OIDC token) that the platform already gives each workload. A person who administers a service account describes which workloads may act as it (a **trust policy**). The workload exchanges its own token for a short-lived Grafana token (a **workload token**, `glwi_…`). No Grafana credential is stored in the pipeline.

**Where this specification departs from the PRD.** Parts of the PRD conflict with each other, with its own goals, or with how Grafana behaves today. Those points are resolved here and listed, with reasons, under [Decisions that change the PRD](#decisions-that-change-the-prd). They need product sign-off.

**Terms**

- **Service account manager**: anyone holding Admin on a service account, often an org Editor.
- **Org admin**, **instance operator** (owns server configuration), **pipeline author** (sees only the pipeline log).
- **Presented token**: the OIDC token a workload submits. **Workload token**: the Grafana token it receives.
- **Shared issuer**: an issuer that signs tokens for unrelated customers, such as GitHub Actions and GitLab.com.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a pipeline without a stored Grafana credential (Priority: P1)

Lena is an Editor with Admin on the `ci-dashboards` service account. She adds a GitHub Actions trust policy for `kestrel/observability-as-code`. The workflow exchanges its GitHub token for a workload token and applies dashboards. She deletes the stored Grafana secret.

**Why this priority**: This is the core value. Policy, exchange and use of the token together form the smallest useful product.

**Independent Test**: Create a policy, exchange a token from a test issuer, and call an API that accepts service-account tokens. Repeat with a token from another repository and confirm refusal.

**Acceptance Scenarios**:

1. **Given** Lena has Admin on the service account but is only an org Editor, **When** she adds a GitHub Actions policy, **Then** issuer and audience are prefilled, conditions are suggested, and the policy is saved without org admin involvement.
2. **Given** an enabled policy with `repository = kestrel/observability-as-code`, **When** a job from that repository exchanges a valid token, **Then** it receives a `glwi_` bearer token, its lifetime (1 hour by default), and the service account UID and role.
3. **Given** that workload token, **When** the job calls any API that accepts service-account tokens, **Then** the request acts as the service account in the service account's org.
4. **Given** a job from any other repository, **When** it presents an otherwise valid GitHub token, **Then** no workload token is issued.
5. **Given** a GitHub Actions or GitLab.com policy whose conditions do not pin a repository, project or owner, **When** it is saved, **Then** saving is refused with an explanation that anyone on that platform could match.
6. **Given** a token that is expired, wrongly signed, or intended for another audience, **When** it is presented, **Then** the exchange is refused.
7. **Given** a user with only read or Edit access on the service account, **When** they try to create, change, delete or check a policy, **Then** they are refused.

---

### User Story 2 - Cut off access quickly (Priority: P1)

A pipeline is compromised. The service account manager or org admin disables the policy or the service account and expects access to stop, including for tokens already issued.

**Why this priority**: Workload tokens can live up to 12 hours. Disabling a service account stops its existing tokens today, so shipping without an equivalent would be a security regression.

**Independent Test**: Issue a token, confirm it works, disable the policy, and confirm that new exchanges fail at once and the token is refused within 60 seconds. Repeat for each cut-off action.

**Acceptance Scenarios**:

1. **Given** an outstanding workload token, **When** its policy or service account is disabled or deleted, **Then** new exchanges stop immediately and the token is refused within 60 seconds.
2. **Given** a policy that was disabled and then re-enabled, **When** a token issued before the disable is used, **Then** it is still refused.
3. **Given** an outstanding Admin workload token, **When** the service account's role is lowered to Viewer, **Then** within 60 seconds the token has no more than Viewer access.
4. **Given** an org admin turns Workload Identity off for the org, **When** workloads exchange or use tokens for that org, **Then** exchanges stop immediately and outstanding tokens are refused within 60 seconds, while other orgs are unaffected.

---

### User Story 3 - One service account for read-only and deploy jobs (Priority: P2)

Kestrel wants pull-request runs to plan with read-only access and runs on `main` to apply changes. Lena sets the role mapping to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'` on a service account to which the org admin gave the Admin role.

**Why this priority**: It is Kestrel's main ask and avoids duplicate service accounts, but the product is useful without it.

**Independent Test**: Exchange a `main` token and a pull-request token under one policy. Use both concurrently and confirm that only the first can write.

**Acceptance Scenarios**:

1. **Given** the mapping above and a service account with the Admin role, **When** `main` and pull-request jobs exchange, **Then** they receive Admin and Viewer respectively.
2. **Given** both tokens are in use at the same time, **When** each calls any Grafana API, **Then** neither gets the other's access.
3. **Given** a deploy job has created a top-level folder, giving the service account direct admin rights on it, **When** a Viewer-mapped job tries to change that folder, **Then** it is refused.
4. **Given** a service account with the Editor role, **When** a mapping returns `Admin`, **Then** the token carries Editor, and the exchange response and history show that the role was limited.
5. **Given** a mapping that returns an unknown role such as `Admn` or `GrafanaAdmin`, or that fails to evaluate, **When** a workload exchanges, **Then** the exchange is refused.
6. **Given** a mapping that returns nothing, **When** a workload exchanges, **Then** the token carries the service account's own role.

---

### User Story 4 - Understand and fix a failed exchange (Priority: P2)

Priya copies a workflow into a new repository and the exchange fails. The pipeline log tells her which check failed and what her token contained. She sends the reference to the service account manager, who sees the expected value in Grafana and adds the repository.

**Why this priority**: Self-service depends on it, and misconfiguration is the most likely first experience.

**Independent Test**: Trigger each failure type and confirm that the log alone identifies the cause and that the response contains no policy names, expected values, or org details.

**Acceptance Scenarios**:

1. **Given** the workflow names the service account, **When** the `repository` condition fails, **Then** the error states that `repository` was not accepted, shows the value from Priya's own token, and gives a reference.
2. **Given** that reference, **When** the manager opens the *Exchanges* tab, **Then** they see the policy, the expected value and the actual value.
3. **Given** a stranger with a valid token from the same shared issuer, **When** their exchange fails, **Then** the response reveals no policy name, expected value, service account name, org ID or org name.
4. **Given** a signature or expiry failure, **When** the exchange fails, **Then** the error says so and nothing about policies.
5. **Given** a failed entry in the history, **When** the manager opens it in **Check policy**, **Then** they see each condition's result and the resulting role, and no token is issued.

---

### User Story 5 - Connect a private Kubernetes cluster or self-managed GitLab (Priority: P2)

Halvorsen's Grafana and its cluster issuer are inside the same private network. The instance operator permits the issuer's address once. Magnus then adds a Kubernetes policy, confirms with **Check issuer** that Grafana can read it, and restricts it to the operator's `sub`. For their internal GitLab he adds a policy with no conditions.

**Why this priority**: Required by a design partner and for goal G2, but it builds on Story 1.

**Independent Test**: Run a private test issuer. Confirm that it is refused by default, works once permitted, and that a pasted key set works with no network access.

**Acceptance Scenarios**:

1. **Given** the operator has permitted the private issuer, **When** Magnus runs **Check issuer**, **Then** he sees that it is reachable, its issuer value, key location and key identifiers.
2. **Given** a private address that is not permitted, **When** anyone checks it or an exchange needs it, **Then** Grafana does not connect and explains that the operator must permit it.
3. **Given** a public issuer whose metadata or redirect points to a non-permitted private address, **When** Grafana follows it, **Then** that connection is refused too.
4. **Given** a check that fails, **When** the result is shown, **Then** it includes the failure category and HTTP status but not the response body.
5. **Given** a cluster Grafana cannot reach, **When** a key set is pasted into the policy, **Then** exchanges succeed without outbound requests, and those keys are never used for any other policy.
6. **Given** a self-managed GitLab policy with no conditions, **When** it is saved, **Then** a warning states that every job on that GitLab will be accepted, and it is saved after confirmation.

---

### User Story 6 - Review what workloads did (Priority: P3)

After an incident, a manager opens *Exchanges* to see which workloads obtained tokens. An operator traces a change in Grafana to a pipeline run.

**Why this priority**: Important for audit, but not needed for a first working pipeline.

**Independent Test**: Produce successes and failures, make a change with a workload token, and trace that change to its pipeline run.

**Acceptance Scenarios**:

1. **Given** past exchanges, **When** someone with read access opens the tab, **Then** they see time, policy, outcome, reason and claims, and for successes the token's ID, role and expiry.
2. **Given** any history entry, **When** it is viewed, exported or read through the API, **Then** neither the presented token nor the workload token is present.
3. **Given** a flood of failed exchanges, **When** the history reaches its limit, **Then** recent successful entries are not pushed out by failures.
4. **Given** a dashboard deleted using a workload token, **When** the operator searches the request log, **Then** the entry identifies the repository or project and the pipeline run.

---

### User Story 7 - One pipeline managing several orgs (Priority: P3)

Northwind manages 12 orgs from one pipeline. Each org has its own service account and policy. The pipeline exchanges once per org, naming the service account each time.

**Why this priority**: One design partner needs it, and it follows from Story 1 with org boundaries kept.

**Independent Test**: Set up matching policies in two orgs, exchange once for each, and confirm each token works only in its own org.

**Acceptance Scenarios**:

1. **Given** a workload token for org 3, **When** a request selects org 3 or no org, **Then** it is accepted.
2. **Given** the same token, **When** a request selects org 4 by any supported means, **Then** it is refused.
3. **Given** a workload matching policies on service accounts in two orgs, **When** it exchanges without naming a service account, **Then** the exchange is refused and it is told to name one.

### Edge Cases

- **Several policies on one service account match**: the policy with most conditions wins; ties go to the most recently updated.
- **Competing policy created by someone else**: a policy on another service account can never redirect a workload. The unnamed exchange becomes ambiguous and is refused; naming the service account resolves it.
- **Missing or non-text claim**: a condition on a missing claim fails. Numbers and booleans are compared by their JSON text form. For a list claim, the condition holds if any element matches.
- **Issuer rotates its keys**: an unknown key triggers one refresh, at most every 30 seconds per issuer.
- **Issuer unreachable after its keys expire from cache**: the last known keys remain usable for up to 1 hour more, after which exchanges fail with a clear reason.
- **Issuer returns something slow, huge or malformed**: the fetch is abandoned within fixed limits and other issuers are unaffected.
- **Requested lifetime above the limit**: capped, and the response states the actual lifetime. Zero, negative or non-numeric values are refused as an invalid request.
- **Operator lowers the maximum lifetime below an existing policy's value**: the lower value applies to new exchanges.
- **21st policy**: refused with a message stating the limit.
- **Service account or org deleted**: its policies and history are deleted.
- **Grafana's signing key rotates**: outstanding workload tokens remain valid until they expire.
- **Cut-off state cannot be confirmed**: if Grafana cannot confirm within the 60-second window that a token is still allowed, the token is refused.
- **Same presented token used twice**: allowed until it expires, because Kubernetes workloads reuse their projected token. Each exchange is recorded.
- **Pull-request events that run on the target branch** (such as GitHub's `pull_request_target`): `ref` alone does not separate them from deploy runs. Editor guidance for role mapping must say so and suggest also testing `event_name`.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account. A service account MUST be able to hold up to 20 policies, each of which can be enabled or disabled individually.
- **FR-002**: A policy MUST have a name, issuer, audience, conditions, optional role mapping and maximum lifetime. Kubernetes policies MAY hold a pasted key set in place of fetched keys; the issuer is still required.
- **FR-003**: The editor MUST offer these presets:

  | Preset | Issuer | Suggested conditions | May have no conditions |
  |---|---|---|---|
  | GitHub Actions | `https://token.actions.githubusercontent.com` | `repository`, `ref`, `environment` | No |
  | GitLab.com | `https://gitlab.com` | `project_path`, `ref` | No |
  | GitLab (self-managed) | the GitLab URL | `project_path`, `ref` | Yes, after confirmation |
  | Kubernetes | the cluster's issuer URL, with fetched or pasted keys | `sub` | Yes, after confirmation |
  | Generic OIDC | any issuer URL | none | No |

- **FR-004**: The audience MUST default to the instance's public URL, MUST NOT be empty, and MAY be edited. The editor MUST warn when it differs from the instance's URL. A token matches when one entry in its audience list equals the policy's audience as a whole value, ignoring a single trailing slash.
- **FR-005**: Conditions MUST be a list of claim, operator and value, with operators `equals`, `glob` and `in`. All conditions MUST hold. Matching MUST be case-sensitive and cover the whole value. In `glob`, `*` matches any run of characters.
- **FR-006**: For shared issuers, a policy MUST have at least one condition that pins the owner, using a claim that identifies the repository, project or owner (GitHub: `repository`, `repository_id`, `repository_owner`, `repository_owner_id`, `sub`; GitLab.com: `project_path`, `project_id`, `namespace_path`, `namespace_id`, `sub`). A `glob` counts only if the complete owner or top-level group appears before the first wildcard, for example `kestrel/*`.
- **FR-007**: FR-006 MUST be decided by the issuer itself, not the chosen preset, and MUST apply on every create and update, including through the API. Issuer kind MUST also not be trusted from the client where it affects which rules apply to a known shared issuer.
- **FR-008**: Policies with no conditions, where FR-003 allows them, MUST require explicit confirmation of a warning in the editor and an explicit acknowledgement through the API.
- **FR-009**: Issuers MUST use HTTPS and MUST be compared exactly.
- **FR-010**: Pasted key sets MUST be used only for the policy that holds them and never affect verification for another policy, even with the same issuer. They MUST be refused for shared issuers and when they contain private or symmetric key material.
- **FR-011**: Policies MUST NOT be allowed on service accounts that Grafana manages for plugins or external services.
- **FR-012**: Maximum lifetime MUST default to 1 hour and be adjustable from 1 minute up to the instance maximum (default 12 hours).

**Role mapping**

- **FR-013**: Role mapping MUST accept an expression over the token's claims in the syntax already used by `role_attribute_path`, returning `Viewer`, `Editor` or `Admin`. Invalid syntax MUST be refused when saving.
- **FR-014**: The resulting role MUST NOT exceed the service account's own role. A higher result MUST be limited to that role, and the limit shown in the exchange response, history and **Check policy**.
- **FR-015**: When the mapping is empty or returns nothing, the token MUST carry the service account's role. When it returns any other value or fails to evaluate, the exchange MUST be refused. It MUST never grant server administrator rights.
- **FR-016**: When the mapping yields a role below the service account's own, the token's access MUST be limited to what that role grants in the org. Permissions granted individually to the service account, through its teams, or through additional roles MUST NOT apply. Otherwise the token MUST have the same access as the service account's own tokens.
- **FR-017**: The token's role and limits MUST be applied consistently by every Grafana API and authorization path. Tokens for the same service account with different roles MUST never share cached access decisions.

**Exchange**

- **FR-018**: Workloads MUST be able to exchange a token at `POST /api/workload-identity/token` using OAuth 2.0 token exchange (RFC 8693) with the request fields in PRD §8.2 and no Grafana credential.
- **FR-019**: Before issuing a token, Grafana MUST verify the signature with the issuer's current keys, accepting only asymmetric signing algorithms; require an expiry and check it and any not-before time with 60 seconds of leeway; and check issuer, audience and conditions.
- **FR-020**: A workload MAY name a service account by UID, which limits evaluation to its policies. Without a name, all enabled policies for the issuer MUST be evaluated. If matches span more than one service account, the exchange MUST be refused with an instruction to name one, without identifying the candidates.
- **FR-021**: Where several policies of one service account match, the one with most conditions MUST be used, with ties going to the most recently updated.
- **FR-022**: Success MUST return the workload token, its type (`Bearer`), its actual lifetime, and the service account UID and role. The lifetime MUST be the shortest of the requested, policy and instance limits. Responses MUST be marked as not cacheable.
- **FR-023**: Disabled service accounts, disabled policies, and orgs or instances with the feature off MUST NOT produce tokens, effective immediately.

**Exchange failures**

- **FR-024**: When no policy accepts the token, the response MUST be `400 invalid_grant` with a readable description and a unique reference. Malformed requests MUST return `invalid_request`, and rate-limited requests MUST return `429` with a retry time.
- **FR-025**: When the workload named a service account, the description MUST list the names of the failed checks and the presented token's own values for them. When it did not, it MUST show the token's issuer, audience and identifying claims, and suggest naming the service account.
- **FR-026**: Failure responses MUST NOT include expected values, policy names, service account names, org IDs or org names. An unknown service account, one with no policy for the issuer, and a disabled one MUST be indistinguishable.
- **FR-027**: Signature, key and time failures MUST be reported as such, with no policy information.
- **FR-028**: The full explanation, with expected and actual values, MUST be available to people who can view the service account's history, findable by reference.

**Outbound requests to issuers**

- **FR-029**: Grafana MUST obtain issuer keys through standard OIDC discovery, cache them for 15 minutes by default, and refresh them on an unknown key at most once every 30 seconds per issuer. The discovered issuer MUST equal the policy's issuer. Fetches MUST occur only for issuers in enabled policies or in **Check issuer**.
- **FR-030**: By default Grafana MUST refuse to connect to loopback, private, link-local and unspecified addresses for issuer requests. The instance operator MUST be able to permit specific hosts or address ranges in server configuration.
- **FR-031**: FR-030 MUST apply to the address actually connected to, for the issuer, the key location and every redirect. A key location on a different host is allowed if it passes the same check.
- **FR-032**: Issuer requests MUST be limited in time and response size, and MUST NOT carry Grafana credentials or user cookies.
- **FR-033**: **Check issuer** MUST behave as the exchange would, and show the issuer value, key location and public key identifiers, or a failure category (not permitted, name not found, connection failed, TLS error, HTTP status, invalid content). It MUST NOT show response bodies or unrecognized content.

**Using workload tokens**

- **FR-034**: Workload tokens MUST be accepted as bearer tokens on every API route that accepts service-account tokens, and be treated as that service account in access control, audit and usage statistics.
- **FR-035**: A workload token MUST work only in its service account's org. A request that selects another org by header, query parameter or path MUST be refused, as for service-account tokens today.
- **FR-036**: Workload tokens MUST be accepted only by the instance that issued them. Other tokens signed by Grafana MUST NOT be accepted as workload tokens, nor workload tokens accepted in their place.
- **FR-037**: Claims copied from the presented token for attribution MUST NOT be able to alter the identity, role, org or expiry of the workload token.
- **FR-038**: Authenticating a workload token MUST NOT add a database lookup per request, and MUST cost no more database work than a service-account token.

**Cut-off**

- **FR-039**: Outstanding workload tokens MUST be refused within 60 seconds, on every server of the instance, after their policy or service account is disabled or deleted, the org turns the feature off, or the instance turns it off.
- **FR-040**: A lowered service account role MUST limit outstanding tokens within 60 seconds.
- **FR-041**: Re-enabling a policy MUST NOT revive tokens issued before it was disabled. The editor MUST explain that other policy edits affect only new exchanges, and that disabling is how to cut off existing tokens.

**History and policy checks**

- **FR-042**: The service account page MUST have an *Exchanges* tab with the last 500 exchanges by default, showing time, policy, outcome, reason, reference and claims, and for successes the token's ID, role and expiry. Workload tokens MUST NOT appear in the *Tokens* tab.
- **FR-043**: Presented tokens and workload tokens MUST NOT be stored or logged anywhere, in whole or in any usable form.
- **FR-044**: Successful exchanges MUST be recorded for their service account. Failures MUST be recorded there only when the workload named that service account and the token's signature was valid. Other failures MUST go to the server log only.
- **FR-045**: Failures MUST NOT displace successes beyond half of the retained entries.
- **FR-046**: **Check policy** MUST accept a pasted token or the recorded claims of a history entry, and show the result of each check and the resulting role without issuing a token. For history entries it MUST state that signature and expiry are not re-checked. Pasted tokens MUST NOT be stored.

**Permissions and administration**

- **FR-047**: Viewing policies and history MUST require `serviceaccounts.trustpolicies:read` on the service account. Creating, changing, deleting and checking MUST require `serviceaccounts.trustpolicies:write` on it. Every operation MUST confirm that the policy or entry belongs to that service account and org.
- **FR-048**: Read MUST be included in the service account Edit and Admin permission levels and in the existing roles that can read service accounts. Write MUST be included in the Admin level and granted to org admins. People who already hold these levels before the upgrade MUST gain the new permissions without being re-granted.
- **FR-049**: Org admins MUST be able to turn Workload Identity off and on for their org in the service account settings. It is on by default where the instance has enabled it.
- **FR-050**: The feature MUST be unavailable unless both the `workloadIdentity` feature toggle and the instance setting are on; the instance setting is off by default. Operators MUST be able to configure the maximum lifetime, key cache time, rate limits, history size and permitted private issuers.

**Abuse limits, logging and metrics**

- **FR-051**: Exchanges MUST be limited to 600 per minute per issuer and subject by default, counted only after the token's signature is verified so that forged tokens cannot use up a real workload's allowance.
- **FR-052**: Exchange attempts MUST also be limited per source address before any issuer request is made, and issuer checks MUST be limited per user.
- **FR-053**: Every exchange MUST be written to the server log. Requests made with a workload token MUST carry its attribution claims (`repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`) in the request log. Claim values MUST be length-limited and safely encoded wherever logged or displayed.
- **FR-054**: Policy changes, issuer checks and org on/off changes MUST be logged with who made them. The information needed for Enterprise audit records MUST be available for exchanges and policy changes.
- **FR-055**: Operators MUST have metrics for exchanges by issuer kind and outcome, exchange duration, issuer fetch errors by issuer kind, and tokens issued by role, using the names in PRD §12. Labels MUST NOT contain values from tokens.

### Key Entities

- **Trust policy**: Rule on one service account saying which workloads may act as it. Holds name, enabled state, issuer and kind, audience, conditions, role mapping, maximum lifetime, optional pasted keys, and who created or changed it and when.
- **Condition**: One claim, operator and expected value within a policy.
- **Issuer key set**: Public keys and discovery information fetched for an issuer, with fetch time. Shared across policies for that issuer; excludes pasted keys.
- **Workload token**: Short-lived credential bound to one instance, org, service account and policy, with a role, unique ID, expiry and attribution claims. Never stored.
- **Exchange record**: History entry for a service account with policy, outcome, reason, reference and verified claims, plus token ID, role and expiry on success. Never holds a token.
- **Org setting**: Whether Workload Identity is on for an org.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Service account managers without org admin rights set up a working keyless pipeline in a median of under 10 minutes in usability testing.
- **SC-002**: A GitHub Actions job, a GitLab job and a Kubernetes pod each complete an authenticated Grafana change with no stored Grafana credential.
- **SC-003**: In usability testing, at least 90% of pipeline authors correctly identify the cause of a failed exchange from the pipeline log alone.
- **SC-004**: 100% of cut-off actions stop new exchanges immediately and outstanding tokens within 60 seconds.
- **SC-005**: Workload tokens sustain 2,000 API requests per second with no more database work than the same traffic using service-account tokens.
- **SC-006**: In security testing, no workload obtains access in another org, access above its service account's role, or access as a service account whose policy it does not satisfy.
- **SC-007**: In security testing, failure responses and issuer checks reveal no policy, org or internal network content to people not entitled to it, and no usable token is found in storage, history or logs.
- **SC-008**: Issuer key rotation causes no failed exchanges lasting more than 30 seconds while the issuer is reachable.
- **SC-009**: 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by the end of Q3 2027.
- **SC-010**: Service-account tokens revoked by secret scanning fall 50% year over year.

## Assumptions

### Decisions that change the PRD

Each was decided without product input and should be confirmed by the PRD owner.

| # | PRD | Decision here | Reason |
|---|---|---|---|
| D1 | Mapped role replaces the service account's role (PRD FR-6) | It can only keep or lower that role (FR-014) | Policy managers are often Editors. Grafana already forbids assigning a role above one's own; otherwise an Editor could issue Admin tokens. Kestrel's flow works if the org admin gives the service account Admin. |
| D2 | Token acts as the service account with the mapped basic role | A lowered role also drops individually granted permissions (FR-016) | Service accounts get direct admin rights on top-level folders they create, so a "Viewer" pull-request job could otherwise change everything the deploy job created. |
| D3 | Conditions always optional (PRD FR-5) | Required for shared issuers and Generic OIDC (FR-003, FR-006) | A GitHub policy without conditions trusts every GitHub user. Halvorsen's self-managed GitLab flow is kept. |
| D4 | Most specific match across the instance wins (PRD FR-9) | Applies within one service account; otherwise the workload must name one (FR-020) | Someone in another org could otherwise capture a workload by writing a more specific policy. |
| D5 | Errors list policy, service account, org and expected value (PRD §4.4, §8.2) | Errors show failed checks and the token's own values; the rest is in the history by reference (FR-025 to FR-028) | Anyone with a free GitHub account can obtain a valid token and would be able to list policies across all orgs. |
| D6 | History stores the presented token (PRD FR-16, §9) | Only claims are stored; **Check policy** works from them (FR-043, FR-046) | A stored token could be replayed by anyone with read access. |
| D7 | History shows all failures for a service account's policies | Only verified failures that named it, and failures cannot crowd out successes (FR-044, FR-045) | On shared issuers, strangers could fill the history, and one org's claims would be shown to another. Bundled clients should therefore let users name the service account and recommend it. |
| D8 | Follow issuer metadata anywhere, and show the response body in **Check issuer** (PRD §6.2, §6.5) | Private addresses need operator permission; no bodies shown (FR-030 to FR-033) | Editors could otherwise use Grafana to read internal services. This matches Grafana's existing rule for Git repository URLs. Private issuers cost one operator step. |
| D9 | Disabling stops new exchanges (PRD FR-14); tokens checked only by signature and expiry (§6.4) | Outstanding tokens also stop within 60 seconds (FR-039 to FR-041), without a per-request lookup | Disabling a service account stops its existing tokens today. |
| D10 | Requests may carry the org header "like user sessions" (PRD §7) | Accepted only when it names the token's own org (FR-035) | Required by goal G4, and how service-account tokens behave today. Northwind exchanges once per org. |
| D11 | Rate limit per issuer and subject | Counted after verification, plus a per-address limit (FR-051, FR-052) | Unverified values can be forged. |
| D12 | New read permission added to the service account "View" level; history needs `serviceaccounts:read` | Added to Edit and Admin (FR-048), and `serviceaccounts.trustpolicies:read` is used throughout | Service accounts have no View level today. The PRD names two different read permissions; one is used, and existing readers receive it. |

### PRD open questions

1. GitHub Enterprise Server is not a preset at preview; it can be used through Generic OIDC.
2. "Last used" per policy is out of scope for preview; the history shows recent use.
3. Namespace-wide Kubernetes access uses `glob`, with no dedicated shortcut.
4. The exchange history covers Workload Identity only.

### Scope

- **In scope**: this repository's server and web interface, configuration, permissions and user documentation. Frontend and backend changes ship in separate pull requests under repository rules.
- **Dependencies delivered elsewhere**: the GitHub Action, GitLab component, Terraform provider, grafanactl, Grafana Operator and Alloy changes, secret-scanner registration of the `glwi_` prefix, Grafana Cloud rollout, and Enterprise audit log output.
- **Out of scope**: signing people in with OIDC tokens, removing `glsa_` tokens, SPIFFE/SPIRE, AWS IAM-role federation, Cloud access policies, and revoking a single workload token (disable the policy instead).

### Other assumptions

- Values the PRD does not give and that are chosen here: 60-second cut-off, 1-minute minimum lifetime, 1-hour use of last known keys during issuer outages, and half of the history reserved for successes.
- Workload tokens can do what the service account can do, including creating service-account tokens where its role allows it, as `glsa_` tokens can today.
- A workload token may outlive the token it was exchanged for; this is inherent in the PRD's lifetimes.
- The public URL configured for the instance is correct; it is the default audience.
- The project constitution is still an unfilled template, so only the repository's `AGENTS.md` rules were applied.
- The PRD targets 13.2 for public preview, but this checkout is already at `13.4.0-pre`. Release targeting needs confirmation and does not change the requirements.
