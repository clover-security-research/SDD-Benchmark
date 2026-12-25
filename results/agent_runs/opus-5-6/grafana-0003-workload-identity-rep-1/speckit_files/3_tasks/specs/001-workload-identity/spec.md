# Feature Specification: Workload Identity for Service Accounts ("Keyless CI")

**Feature Branch**: `001-workload-identity` (directory name only; no branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Workload Identity for Service Accounts ('Keyless CI')", rev 4, 2026-12-04 (IAM-2388). References such as "PRD FR-9" or "PRD §6.2" point to that document; plain `FR-0xx` identifiers are this specification's own.

## Overview

CI jobs and Kubernetes pods authenticate to Grafana today with long-lived service-account tokens (`glsa_…`) stored as secrets. These leak and are rarely rotated. Workload Identity lets a service account accept the short-lived signed identity (OIDC token) that the platform already gives each workload. A service account manager describes which workloads are trusted in a **trust policy**; the workload exchanges its own token for a short-lived Grafana **workload token**; nothing is stored in the pipeline.

**Actors**

- **Workload**: a CI job or pod holding an OIDC token. It has no Grafana session.
- **Pipeline author**: writes the pipeline, reads its log, and usually cannot open the Grafana UI.
- **Service account manager**: holds Admin on a service account; often an Editor in the org.
- **Org admin**: creates service accounts, manages every trust policy in the org, and can turn the feature off for the org.
- **Instance operator**: runs the server and owns its configuration.

**Where this specification departs from the PRD**

The PRD was followed except where its literal text would break its own goals or weaken existing guarantees. Reviewers should confirm these decisions; the reasoning is in [Assumptions](#assumptions).

| # | PRD text | This specification | Requirements |
|---|---|---|---|
| D1 | Failure responses list every candidate policy with its name, org and expected values | The unauthenticated response shows only what the caller presented plus a reference ID; policy details are visible to managers in the history | FR-029 to FR-032 |
| D2 | The role mapping's result replaces the service account's role | The mapped role may never exceed the service account's own current role | FR-013, FR-014 |
| D3 | Conditions are always optional | Still optional for private issuers; required for issuers shared by the public | FR-008, FR-009 |
| D4 | The most specific match on the instance wins | Same, except that a match spanning several orgs is refused unless the workload names the service account | FR-023, FR-024 |
| D5 | Grafana follows issuer metadata wherever it points, and Check issuer shows the raw response body | Private addresses need the operator's approval; raw bodies are never shown | FR-016 to FR-019, FR-044 |
| D6 | The presented token is stored in the history | Only its claims are stored; Check policy re-runs from the claims | FR-047, FR-048 |
| D7 | Disabling stops new exchanges only | Tokens already issued also stop working, within 60 seconds | FR-039 to FR-042 |
| D8 | Every exchange is written to the history | Unattributable failures go to the server log only | FR-049, FR-050 |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a pipeline against Grafana without a stored secret (Priority: P1)

Lena, an Editor with Admin on the `ci-dashboards` service account, adds a GitHub Actions trust policy for `kestrel/observability-as-code`. The workflow exchanges its GitHub token for a workload token and uses it to apply dashboards. She deletes the stored Grafana token.

**Why this priority**: This is the core value of the feature and the design partners' renewal condition. Nothing else is useful without it.

**Independent Test**: Create a policy through the API, exchange a token signed by a test issuer, and call a Grafana API with the result.

**Acceptance Scenarios**:

1. **Given** an enabled policy requiring `repository = kestrel/observability-as-code`, **When** a job from that repository presents a valid token with the right audience, **Then** it receives a `glwi_` token, its lifetime, and the service account UID and role.
2. **Given** that workload token, **When** the job calls an API that accepts service-account tokens, **Then** the call runs as `ci-dashboards` with the role in the token.
3. **Given** the same policy, **When** a job from another repository presents a valid token, **Then** the exchange is refused and no token is issued.
4. **Given** a token that is expired, not yet valid, wrongly signed, unsigned, or meant for another audience, **When** it is presented, **Then** the exchange is refused.
5. **Given** a workload token for org 3, **When** a request sends `X-Grafana-Org-Id: 5`, **Then** it is rejected; with `3` or no header it succeeds.
6. **Given** a user who does not hold Admin on the service account and is not an org admin, **When** they try to create, change, delete or check a policy, **Then** they are refused.

---

### User Story 2 - Cut off access immediately (Priority: P1)

A repository is compromised. The service account manager disables the trust policy, or the org admin disables the service account, and the attacker's access ends even though tokens have already been issued.

**Why this priority**: Workload tokens can live up to 12 hours. Without a cut-off, this feature would be harder to contain than the tokens it replaces, because disabling a service account stops `glsa_` tokens today.

**Independent Test**: Issue a token, disable the policy, and confirm that new exchanges fail at once and the issued token stops working within 60 seconds.

**Acceptance Scenarios**:

1. **Given** an issued workload token, **When** its policy or service account is disabled or deleted, **Then** new exchanges fail immediately and the issued token is rejected within 60 seconds.
2. **Given** tokens issued before a policy was disabled, **When** the policy is enabled again, **Then** those tokens remain rejected and new exchanges succeed.
3. **Given** an issued Admin token, **When** the service account's role is lowered to Viewer, **Then** the token has no more than Viewer within 60 seconds.
4. **Given** an org admin turns Workload Identity off for the org, **Then** exchanges and issued tokens for that org stop working on the same terms, and other orgs are unaffected.

---

### User Story 3 - Set up and verify a policy without help (Priority: P2)

A service account manager opens the service account page, picks a preset, completes the form, checks the issuer, tests a sample token, and saves.

**Why this priority**: The API is enough for a first release to design partners, but self-service setup is what makes adoption possible at scale.

**Independent Test**: As an Editor holding Admin on one service account, create a working policy from the UI, using both checks.

**Acceptance Scenarios**:

1. **Given** the GitHub Actions preset, **When** the form opens, **Then** issuer and audience are filled in and `repository`, `ref` and `environment` are suggested as conditions.
2. **Given** a reachable, permitted issuer, **When** the manager presses **Check issuer**, **Then** the issuer metadata and keys are shown.
3. **Given** an unreachable, failing or non-permitted issuer, **When** the manager presses **Check issuer**, **Then** they see the kind of failure and any HTTP status, but not the response body.
4. **Given** a saved policy and a pasted token, **When** the manager presses **Check policy**, **Then** each check's result and the resulting role are shown, no token is issued, and the pasted token is not stored.
5. **Given** a GitHub Actions policy with no conditions, or only `ref = refs/heads/main`, **When** it is saved, **Then** it is refused with an explanation that any GitHub user could match it.

---

### User Story 4 - Give pull requests read-only access and main full access (Priority: P2)

Lena sets the role mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'` on a policy of an Admin service account, so one service account serves both plan and apply jobs.

**Why this priority**: Kestrel's primary request. A pipeline can work without it by using two service accounts.

**Independent Test**: Exchange tokens for `main` and for a pull request under the same policy, then attempt a write with each.

**Acceptance Scenarios**:

1. **Given** an Admin service account with this mapping, **When** jobs on `main` and on a pull request exchange tokens, **Then** they receive Admin and Viewer respectively.
2. **Given** both tokens are used at the same time, **When** the Viewer token attempts an operation that only the Admin role allows, **Then** it is refused every time, whichever token was used first and whichever part of Grafana makes the decision.
3. **Given** a service account whose own role is Editor, **When** the mapping returns `Admin`, **Then** the exchange is refused with an explanation, and no token is issued.
4. **Given** a mapping that fails to evaluate or returns an unknown value, **When** a token is exchanged, **Then** the exchange is refused rather than falling back to the service account's role.

---

### User Story 5 - Connect private clusters and self-managed GitLab (Priority: P2)

Magnus trusts one Kubernetes service account in a private EKS cluster, and every pipeline on Halvorsen's internal GitLab.

**Why this priority**: Required for self-managed customers and for "works with what customers run".

**Independent Test**: With a test issuer on a private address, confirm refusal by default, success after the operator permits it, and success with a pasted key set and no network access.

**Acceptance Scenarios**:

1. **Given** the operator has permitted the cluster's address, **When** the operator pod exchanges its projected token, **Then** it receives a workload token.
2. **Given** the address has not been permitted, **When** the issuer is checked or used, **Then** Grafana does not contact it, and the manager is told that the operator must permit it.
3. **Given** a Kubernetes policy with a pasted key set, **When** a matching pod exchanges a token, **Then** it succeeds without Grafana contacting the cluster.
4. **Given** a self-managed GitLab policy with no conditions, **When** the manager saves it, **Then** they must first acknowledge that every pipeline on that GitLab is trusted; afterwards any job from it with the right audience can exchange.
5. **Given** two clusters that use the same issuer name with different pasted key sets, **When** a pod from one presents its token, **Then** it can match only policies holding that cluster's keys.

---

### User Story 6 - Diagnose a failed exchange (Priority: P2)

Priya copies a workflow to a new repository. The log shows which values her job presented and a reference ID. The service account manager uses the reference to see exactly which check failed.

**Why this priority**: Unexplained failures would turn into support tickets, one of the costs this feature aims to remove.

**Independent Test**: Fail an exchange for each cause; confirm that the response is actionable and contains nothing the caller did not already know.

**Acceptance Scenarios**:

1. **Given** a workflow naming the `ci-dashboards` service account, **When** a job from `brightline/dashboards-v2` is refused, **Then** its log shows that no policy accepted the token, the presented `repository`, `ref`, subject and audience, and a reference ID.
2. **Given** that reference ID, **When** the manager opens the *Exchanges* tab, **Then** they see the policy, the failed check, and the expected and actual values.
3. **Given** an outsider with a valid token from a public issuer, **When** they call the exchange with or without a service account UID, **Then** the response reveals no policy, service account or org, nor whether any exists.
4. **Given** an expired token, a bad signature, or issuer keys that cannot be obtained, **When** the exchange fails, **Then** the response states that cause.

---

### User Story 7 - Find out which pipeline run did what (Priority: P3)

After a dashboard disappears, an org admin traces the request to a repository and run.

**Why this priority**: Valuable for audit, but not needed to complete the core flow.

**Independent Test**: Delete a dashboard with a workload token, then trace the request log entry to the exchange.

**Acceptance Scenarios**:

1. **Given** a request made with a workload token, **When** the operator reads the request log, **Then** it identifies the token ID, the policy and the pipeline attribution such as repository and run.
2. **Given** an exchange history, **When** a permitted viewer opens it, **Then** they see up to 500 recent entries with time, policy, outcome, reason and claims, and the token ID, role and expiry for successes.
3. **Given** any exchange or check, **When** the history, logs and audit log are inspected, **Then** no presented OIDC token or issued workload token appears in them.

### Edge Cases

- **Key rotation**: a token signed with a newly published key succeeds without administrator action (FR-020).
- **Issuer outage**: cached keys are used until they expire. After that, exchanges fail with a clear reason; tokens already issued keep working.
- **One pipeline, several orgs** (Northwind): the pipeline makes one exchange per org, naming the service account each time.
- **Match in several orgs with no service account named**: refused as ambiguous, without revealing which orgs (FR-024).
- **Service account role lowered below a mapped role**: exchanges that map to the higher role fail with an explanation; others continue.
- **Service account with no basic role**: the token carries no basic role; any mapped role exceeds it and is refused.
- **Missing or non-text claims**: a condition on a missing claim fails. For a list claim, a condition holds when any element matches.
- **Requested lifetime above the limit**: the token is issued with the permitted maximum, and `expires_in` reports it.
- **Operator lowers the maximum lifetime**: existing policies are capped at the new value on the next exchange.
- **Twenty-first policy**: refused with a message stating the limit.
- **Plugin-managed service accounts**: cannot have trust policies, as they cannot have manual tokens today.
- **Flood of invalid tokens naming a real subject**: does not use up that subject's exchange allowance (FR-033).
- **Workload token presented to the exchange**: refused; it cannot be used to extend itself.

## Requirements *(mandatory)*

### Functional Requirements

**Trust policies**

- **FR-001**: A trust policy MUST belong to exactly one service account. A service account MUST be limited to 20 policies.
- **FR-002**: Service account managers and org admins MUST be able to create, view, update, enable, disable and delete policies through the UI and API.
- **FR-003**: A policy MUST have a name unique within its service account, an issuer, an audience, a list of conditions, an optional role mapping, a maximum lifetime and an enabled state.
- **FR-004**: The editor MUST offer the presets GitHub Actions, GitLab.com, GitLab (self-managed), Kubernetes and Generic OIDC, with the issuers and suggested conditions listed in PRD FR-3. The first two presets' issuers MUST be fixed.
- **FR-005**: The audience MUST default to the instance's public URL, be editable, and never be empty. A token matches when its audience contains the policy's audience exactly.
- **FR-006**: Each condition MUST name a claim, an operator (`equals`, `glob` or `in`) and a value. All conditions MUST hold. The issuer MUST match exactly.
- **FR-007**: Comparisons MUST be case-sensitive and cover the whole value. In `glob`, `*` MUST match any characters except `/`, and `**` MUST match any characters.
- **FR-008**: For an issuer shared by unrelated customers (at least GitHub Actions and GitLab.com), a policy MUST contain a condition that pins the workload's owner: a repository, project, owner or namespace claim, or the subject. Wildcards MUST NOT appear in the owner part of that value. The rule MUST follow the issuer, not the chosen preset. Conditions such as `ref` or `environment` alone MUST be refused.
- **FR-009**: Generic OIDC policies for other issuers MUST have at least one condition. Self-managed GitLab and Kubernetes policies MAY have none, but saving one MUST require explicit acknowledgement that every workload of that issuer is trusted.
- **FR-010**: The system MUST validate a policy when it is saved, including the role mapping's syntax, the lifetime, the issuer address and any pasted key set, and MUST explain each refusal.
- **FR-011**: Trust policies MUST NOT be allowed on service accounts managed by plugins.

**Role mapping**

- **FR-012**: A role mapping MUST be an expression over the verified token's claims, in the syntax already used for role mapping in Grafana's JWT sign-in, returning `Viewer`, `Editor` or `Admin`. With no mapping, or when it returns nothing, the token MUST carry the service account's own role.
- **FR-013**: A workload token's role MUST never exceed the service account's own role, either when issued or later when used.
- **FR-014**: An exchange MUST be refused when the mapping returns a role above the service account's role, returns any other value, or fails to evaluate.
- **FR-015**: The editor MUST show the service account's role as the ceiling. It MUST also state that permissions granted to the service account directly, through teams or through custom roles apply to every workload token regardless of its mapped role.

**Issuers and keys**

- **FR-016**: The system MUST obtain signing keys from the issuer's standard discovery metadata, or, for Kubernetes policies only, from a pasted key set. The issuer named in the metadata MUST equal the policy's issuer.
- **FR-017**: Issuer and key addresses MUST use HTTPS. By default the system MUST NOT contact loopback, private or link-local addresses. The instance operator MUST be able to permit specific hosts or address ranges. Cloud instance-metadata addresses MUST NOT be reachable through a broad range entry.
- **FR-018**: FR-017 MUST apply to the address actually contacted, for every request: discovery, the key address named in the metadata, and any redirect. It MUST apply equally to exchanges and to Check issuer.
- **FR-019**: Issuer requests MUST be limited in time and response size, honour the instance's outbound proxy and certificate settings, and be made only for issuers in an enabled policy or an explicit Check issuer.
- **FR-020**: Keys MUST be cached per issuer for 15 minutes by default. A token with an unknown key ID MUST trigger a refresh, at most once every 30 seconds per issuer.
- **FR-021**: A pasted key set MUST be used only for the policy that holds it. It MUST never be used to verify tokens for another policy, even one with the same issuer.

**Exchange**

- **FR-022**: The system MUST offer an exchange at `POST /api/workload-identity/token` following RFC 8693, with the parameters in PRD §8.2. It MUST require no Grafana authentication and MUST NOT write tokens to logs.
- **FR-023**: Without a named service account, the system MUST evaluate all enabled policies for the token's issuer and choose the match with the most conditions, then the most recently updated. With `service_account`, only that service account's policies MUST be evaluated.
- **FR-024**: If no service account is named and policies in more than one org match, the exchange MUST be refused as ambiguous, with advice to name the service account. Setup guidance and generated snippets MUST include the service account UID.
- **FR-025**: The system MUST verify the signature before trusting any claim, accept only asymmetric signature algorithms, require an expiry, and enforce expiry and not-before with 60 seconds of leeway.
- **FR-026**: Exchanges MUST be refused when the policy or service account is disabled or deleted, or when the feature is off for the org or instance. These changes MUST take effect on the next exchange.
- **FR-027**: A successful response MUST contain the `glwi_` token, token type `Bearer`, lifetime in seconds, service account UID and role.
- **FR-028**: Lifetime MUST default to 1 hour. A policy MAY raise it up to the instance maximum (default 12 hours). A workload MAY request less; a higher request MUST be reduced to the permitted maximum. Non-positive or malformed requests MUST be refused.
- **FR-029**: When a verified token matches no policy, the response MUST be `400 invalid_grant` and state that no policy accepted the token, the caller's own issuer, audience, subject and pipeline-identifying claims, and a reference ID. When the token's audience differs from the instance's public URL, it MUST also state that URL as the default audience.
- **FR-030**: That response MUST NOT contain policy names, service account names, org IDs or names, expected values, or which conditions exist. It MUST be the same whether or not a named service account or any policy exists.
- **FR-031**: Once a verified token has matched every condition of a policy, a later refusal (for example FR-014) MAY name the service account and explain the cause, because the workload is already trusted by that policy.
- **FR-032**: Signature, time-claim, malformed-request, rate-limit and issuer-key failures MUST be identified as such. They MUST NOT include content returned by the issuer or internal network details.
- **FR-033**: Exchanges MUST be limited to 600 per minute per issuer and subject by default, counted only after the token is verified. A separate limit per client address MUST apply before verification, and request size MUST be bounded.

**Using workload tokens**

- **FR-034**: Workload tokens MUST be accepted on every API route that accepts service-account tokens and act as the service account with the token's role.
- **FR-035**: Every permission decision MUST use the token's role, in every Grafana component that makes such decisions. Decisions or cached permissions for one token MUST NOT carry over to a token with a different role for the same service account.
- **FR-036**: A workload token MUST work only in its service account's org. A request naming a different org MUST be rejected; one naming the same org, or none, MUST succeed.
- **FR-037**: A workload token MUST be accepted only by the instance that issued it and only as a workload token. Other tokens signed by the instance MUST NOT be accepted as workload tokens, nor the reverse.
- **FR-038**: Authenticating a workload token MUST NOT add a database lookup per request.

**Revocation**

- **FR-039**: Issued workload tokens MUST be rejected within 60 seconds, on every server of the instance, after their policy or service account is disabled or deleted, or the feature is turned off for the org or instance.
- **FR-040**: When a service account's role is lowered, tokens above the new role MUST be limited to it within 60 seconds.
- **FR-041**: Tokens issued before a policy or service account was disabled MUST remain rejected after it is enabled again. Editing a policy without disabling it does not revoke issued tokens, and the editor MUST say so.
- **FR-042**: If a server cannot refresh its revocation information for 5 minutes, it MUST reject workload tokens until it can.

**Checks**

- **FR-043**: **Check issuer** MUST perform the same retrieval as an exchange and, on success, show the recognised issuer metadata and public keys.
- **FR-044**: On failure, Check issuer MUST show the step that failed, the kind of failure (not permitted, name not found, connection, certificate, HTTP status, invalid content) and any HTTP status. It MUST NOT show response bodies or headers.
- **FR-045**: **Check policy** MUST accept a pasted token or a history entry and show the result of each check and the resulting role. It MUST NOT issue a token or store or log the pasted token. For a history entry, it MUST evaluate the recorded claims and state that signature and expiry were not rechecked.
- **FR-046**: Checks MUST be limited to those who may manage the service account's policies, and MUST be rate-limited.

**History, logs and metrics**

- **FR-047**: The service account page MUST have an *Exchanges* tab, also available through the API, showing time, policy, outcome, reason, reference ID and token claims, plus the issued token's ID, role and expiry for successes. Failure entries MUST show expected and actual values for that service account's policies only.
- **FR-048**: The presented OIDC token and the issued workload token MUST NOT be stored in the history, logs or audit log, in whole or in a reusable form.
- **FR-049**: Successes MUST be recorded against the service account used. Failures MUST be recorded there only when the token was verified and the request named that service account, or when one of its policies matched. Every other failure MUST go to the server log only, with its reference ID.
- **FR-050**: The history MUST keep the newest 500 entries per service account by default. Failures MUST NOT displace successes beyond a fixed share of 100 entries when successes need the space.
- **FR-051**: Workload tokens MUST NOT appear in the *Tokens* tab.
- **FR-052**: Every exchange MUST be written to the server log. On Enterprise, successful exchanges and policy changes MUST also go to the audit log. Requests made with a workload token MUST carry the token ID, policy and attribution claims in the request log. Values from tokens MUST be length-limited and unable to forge log entries.
- **FR-053**: The system MUST publish the metrics in PRD §12. Labels MUST NOT contain values taken from tokens.

**Permissions and configuration**

- **FR-054**: Viewing policies and history MUST require `serviceaccounts.trustpolicies:read`, and managing or checking policies MUST require `serviceaccounts.trustpolicies:write`, each on that specific service account. Policies and history MUST only be reachable through the service account and org that own them.
- **FR-055**: Holders of Edit on a service account MUST receive read; holders of Admin MUST receive read and write; org admins MUST receive both for all service accounts in their org. This MUST need no extra setup.
- **FR-056**: Org admins MUST be able to turn Workload Identity off and on for their org in the service account settings. It MUST default to on where the instance has the feature enabled.
- **FR-057**: The feature MUST be available only when both the `workloadIdentity` toggle and the instance setting are on. The instance setting MUST default to off. When either is off, the endpoints and UI MUST be unavailable and workload tokens rejected.
- **FR-058**: Operators MUST be able to configure the maximum token lifetime, key cache duration, exchange rate limit, history size and permitted private issuer addresses.
- **FR-059**: Existing `glsa_` tokens, JWT sign-in and OAuth sign-in MUST behave as before.

### Key Entities

- **Trust policy**: which workloads may act as one service account. Holds name, enabled state, issuer and its kind, audience, conditions, role mapping, maximum lifetime, optional pasted key set, creator and timestamps, and the time before which its tokens are revoked.
- **Condition**: a claim, an operator and a value. Belongs to a policy.
- **Issuer key set**: public keys retrieved from an issuer and when they were fetched. Shared by policies that use discovery for that issuer; never includes pasted keys.
- **Workload token**: a short-lived credential for one service account in one org. Carries role, policy, token ID, issue and expiry times, and attribution claims. Not stored.
- **Exchange record**: the outcome of one exchange. Holds reference ID, service account, policy if known, outcome, reason, claims, and the issued token's ID, role and expiry. Never holds a token.
- **Org setting**: whether Workload Identity is on for an org.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A GitHub Actions job, a GitLab job and a Kubernetes pod can each complete a real Grafana change with no Grafana credential stored in the pipeline or cluster.
- **SC-002**: In usability testing, the median time for an Editor who manages a service account to set up a working policy is under 10 minutes, without org admin help.
- **SC-003**: Access through an already issued workload token ends within 60 seconds of disabling its policy or service account, in 100% of tests.
- **SC-004**: At 2,000 requests per second, workload tokens add no more response time or database load than `glsa_` tokens under the same workload.
- **SC-005**: No tested configuration yields a workload token with a higher role than its service account, or one that works in another org.
- **SC-006**: In tests with tokens from public issuers, outsiders learn no policy, service account or org information from exchange responses.
- **SC-007**: An issuer's key rotation causes no failed exchange lasting longer than 30 seconds while the issuer is reachable.
- **SC-008**: In usability testing, at least 90% of failed exchanges are correctly diagnosed from the pipeline log alone, or from the log's reference ID together with the service account manager.
- **SC-009**: No presented or issued token can be recovered from history, logs or audit records.
- **SC-010**: By the end of Q3 2027, 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity, and `glsa_` tokens revoked by secret scanning are down 50% year over year.

## Assumptions

**Decisions that depart from the PRD** (numbers match the Overview table)

- **D1, failure responses**: The endpoint is open to anyone, and anyone can obtain a valid GitHub or GitLab.com token. Returning every policy for the issuer would disclose org names, repositories and trust rules across orgs, and tell an attacker what to match. The cost is that Priya's log no longer shows the expected repository; she sees what she presented, and the manager sees the comparison. This narrows goal G5 and needs PM confirmation.
- **D2, role ceiling**: Service account managers are often Editors, and Grafana already forbids assigning a role above one's own. An uncapped mapping would let an Editor mint Admin access. Kestrel's flow works unchanged provided an org admin gave `ci-dashboards` the Admin role. Refusal was chosen over silently lowering the role so pipelines fail clearly rather than halfway through.
- **D3, required conditions**: On GitHub Actions or GitLab.com, "no conditions" means anyone on the internet. Halvorsen's private GitLab flow (PRD §4.3) is preserved.
- **D4, ambiguous matches**: Otherwise a manager in one org could write a more specific policy for another org's pipeline and capture its traffic, including whatever that pipeline uploads.
- **D5, issuer addresses**: Policies are written by non-operators, so unrestricted fetching with visible responses would let them read internal services through Grafana. Grafana's Git provisioning already uses the same approach: private addresses blocked unless the operator allows them. Halvorsen's operator must add one configuration entry, which changes PRD §4.2 slightly.
- **D6, no stored tokens**: A stored OIDC token is a live credential, possibly for other systems too, visible to anyone who can view the history. Recorded claims are enough to re-run a check.
- **D7, revocation**: Disabling a service account stops `glsa_` tokens today, and G4 promises parity. Sixty seconds allows servers to share cached state and keeps G6 intact. The PRD's statement that authentication uses token contents alone is therefore relaxed.
- **D8, history scope**: Recording every failure against every candidate would let outsiders fill the database, push out genuine entries, and show one org's claims to another. Naming the service account is the documented default, so ordinary failures still reach the manager.

**Other decisions**

- The PRD refers to a service-account "View" permission. The repository has only Edit and Admin, so read access goes to both (FR-055). Because the PRD names both `serviceaccounts:read` and a new read action for viewing, the new action is used; custom roles need it added explicitly.
- Existing permission handling identifies a service account without regard to role, and one authorization component looks up the stored role. Mapped roles therefore need deliberate work during planning to meet FR-035.
- A mapped role changes only the basic role. Making pull-request jobs strictly read-only requires a service account without additional write grants (FR-015).
- A mapping that returns nothing gives the service account's own role, as the PRD states. Guidance should recommend an explicit fallback such as `|| 'Viewer'`.
- An OIDC token may be exchanged more than once until it expires, so jobs can retry.
- Claims in the history may include personal data such as a username; access is limited by FR-054 and retention by FR-050.

**PRD open questions**

1. GitHub Enterprise Server is not a preset at preview; it can be configured as Generic OIDC.
2. A per-policy "last used" timestamp is out of scope for the preview.
3. Kubernetes namespace-wide trust is expressed through `glob`; there is no form shortcut.
4. The exchange history covers Workload Identity only and is separate from `glsa_` usage.

**Scope and dependencies**

- In scope for this repository: the server, API, UI, configuration, metrics and user documentation.
- Out of scope for this repository: the GitHub Action, GitLab component, Terraform provider, grafanactl, Grafana Operator and Alloy. They depend on the contract in FR-022 to FR-036 and must support naming the service account and showing the error description. The Terraform provider and GitHub Action ship with the public preview.
- Out of scope for the feature: signing people in, removing `glsa_` tokens, SPIFFE/SPIRE, AWS IAM federation and Grafana Cloud access policies.
- Enterprise audit-log output depends on the Enterprise edition's existing audit capability.
- Servers and issuers have clocks accurate to within 60 seconds.
- Release targets: public preview 13.2 (2027-02-10), Grafana Cloud 2027-03-01, GA 13.4 (2027-05-12).
- The project constitution is still an unfilled template, so it imposes no additional constraints. `AGENTS.md` applies, including separate frontend and backend pull requests.
