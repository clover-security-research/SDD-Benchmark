# Feature Specification: Service Account Access

**Feature Branch**: `001-service-account-access`

**Created**: 2026-12-22

**Status**: Draft

**Input**: User description: "Create folder-owned service accounts with scoped static credentials and short-lived keyless access for GitHub Actions and GitLab CI, including trust rules, auditability, and self-service troubleshooting."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a least-privilege service account (Priority: P1)

A folder owner creates an automation identity for their folder, chooses only the item permissions and folders the automation needs, and issues a static credential for a script that cannot use workload identity. The identity is owned by the folder, has no interactive sign-in, and cannot receive permissions the owner does not hold.

**Why this priority**: This removes the need to represent bots as human users and gives teams a self-service way to limit their access.

**Independent Test**: Create an account in a test folder, grant read and build access to that folder and a shared folder, issue a static token, and verify that the token can perform an allowed action but cannot read or change an item outside its grants.

**Acceptance Scenarios**:

1. **Given** a folder owner with the required permissions, **When** they create a uniquely named service account in the folder, **Then** the account is listed under that folder and is not available for interactive sign-in.
2. **Given** an account in a team folder, **When** its owner adds a shared folder grant, **Then** the account can receive only the selected item permissions on that folder and its descendants.
3. **Given** a requested grant includes a permission the owner does not hold on the grant's folder, **When** they save the account or scope, **Then** the change is rejected and the missing permission is identified.
4. **Given** a static-token-capable account, **When** its owner creates a named token with an expiry no more than 90 days away, **Then** the token value is shown once and the token can be used with Jenkins interfaces that accept API tokens.
5. **Given** an account has been disabled, **When** a client presents either one of its static tokens or a workload token, **Then** Jenkins rejects the request; when an authorized owner re-enables it, valid credentials can be used again.

---

### User Story 2 - Exchange a CI identity for a Jenkins token (Priority: P1)

A Jenkins administrator registers the CI identity providers used by their organization. A folder owner adds trust rules to an account. A GitHub Actions or GitLab CI job presents its platform-issued identity token and receives a short-lived Jenkins token only when its repository and other configured claims match a rule.

**Why this priority**: Teams can remove long-lived Jenkins secrets from CI while limiting which repositories and runs can act as each service account.

**Independent Test**: Register a provider, create an account and a matching repository/branch rule, then exchange a valid job identity token and use the returned token for an allowed action. Verify an unmatched repository receives no token.

**Acceptance Scenarios**:

1. **Given** a registered GitHub Actions or GitLab CI provider and a matching rule, **When** a job submits a valid identity token for the configured repository and branch, **Then** it receives a Jenkins token with the rule's effective permissions and expiry.
2. **Given** one repository mirrored on GitHub and GitLab, **When** both providers normalize their claims to the same repository and branch, **Then** one rule can match either provider.
3. **Given** several rules, **When** a job's normalized claims match more than one, **Then** the first matching rule is selected and its limits and lifetime apply.
4. **Given** a rule with a pull-request event condition and a narrow permission limit, **When** a pull-request or merge-request job matches it, **Then** its token can access only the limited items and permissions; a branch rule that does not explicitly allow pull requests cannot match pull-request code.
5. **Given** an expired, not-yet-valid, incorrectly addressed, invalidly signed, or untrusted-provider token, **When** it is submitted for exchange, **Then** Jenkins refuses it and records an understandable failure reason.
6. **Given** a valid exchange repeated for the same account while the current Jenkins token has at least 10 minutes remaining, **When** the same job retries, **Then** Jenkins returns the current token; when less than 10 minutes remain, Jenkins issues a replacement.
7. **Given** 256 jobs for one account exchange within one minute, **When** each presents valid claims covered by a rule, **Then** all exchanges complete successfully.
8. **Given** two exchanges match rules with different effective permissions, **When** Jenkins reuses an unexpired token, **Then** the token does not grant more access than the rule matched by the current exchange.

---

### User Story 3 - Use and attribute service-account access (Priority: P1)

A script or CI job uses its credential to call Jenkins. Its allowed actions are limited consistently across supported Jenkins interfaces. When it starts a build or makes an auditable change, Jenkins identifies the service account and, for workload access, the provider and relevant pipeline run details.

**Why this priority**: Narrow access is useful only if it is enforced wherever credentials are accepted, and operators need to identify automation responsible for changes.

**Independent Test**: Use static and exchanged tokens through supported remote interfaces, attempt actions both inside and outside their effective scope, and inspect the resulting build and security records.

**Acceptance Scenarios**:

1. **Given** a service-account token with a grant on a folder, **When** it is used through a supported remote API, build trigger, or command-line interface, **Then** it can perform only the granted and implied item actions within that folder and its descendants.
2. **Given** an action outside all of a token's grants or outside its listed permissions, **When** the token attempts that action, **Then** Jenkins denies it.
3. **Given** a build started using a service-account token, **When** a user views the build cause, **Then** it identifies the account and, for exchanged access, the provider, repository, branch, workflow, and run when available.
4. **Given** a request authenticated with a service-account token, **When** Jenkins records the authentication event, **Then** it is attributable to that service account and identifies whether access used a static or exchanged token.

---

### User Story 4 - Diagnose a failed exchange (Priority: P2)

A folder member can inspect exchange history, see the claims Jenkins received and why each rule did or did not match, and use a rule tester to check a token without issuing a Jenkins credential. Folder owners can then adjust rules when necessary.

**Why this priority**: Teams can resolve common pipeline configuration problems without waiting for a Jenkins administrator, while access to account changes remains restricted to folder owners.

**Independent Test**: Submit a token that fails each of several rules, open the account history as a folder member, inspect the normalized and original claims and per-rule reasons, then test the token against a revised rule without minting a credential.

**Acceptance Scenarios**:

1. **Given** an exchange succeeds or fails, **When** a folder member opens the account's exchange history, **Then** the entry shows its time, provider when identifiable, result, normalized and original claims, and matched rule or reasons each rule failed.
2. **Given** a failed exchange, **When** a folder member uses the rule tester with the received identity token, **Then** Jenkins verifies it and reports the matching rule or claim and rule mismatches without issuing a service-account token.
3. **Given** more than 200 exchange attempts, **When** a member views the history, **Then** the most recent 200 attempts are available.
4. **Given** a person can read a folder but cannot configure it, **When** they view its service accounts, **Then** they can inspect account details, rules, scope and exchange history but cannot change them or create or revoke tokens.

---

### User Story 5 - Retire an account and migrate an existing bot (Priority: P2)

A folder owner disables or deletes an account when automation is retired. An administrator can import an existing bot user's proposed folder scope into a service account while leaving the original user unchanged.

**Why this priority**: Teams need immediate offboarding and a practical transition from existing bot identities without disrupting unrelated use of the old account.

**Independent Test**: Disable an account and confirm its credentials stop working immediately; separately import an existing bot user, review the proposed scope, and verify the old user remains available and unchanged.

**Acceptance Scenarios**:

1. **Given** an enabled account, **When** a folder owner disables it, **Then** static and exchanged credentials are rejected immediately.
2. **Given** an account no longer needed, **When** a folder owner deletes it, **Then** it is no longer available for authentication or management.
3. **Given** an existing bot user, **When** an administrator imports it into a chosen folder, **Then** Jenkins proposes a scope based on that user's existing permissions in the folder and leaves the original user untouched.

### Edge Cases

- A duplicate account name in the same folder is rejected; the same name may be used in a different folder.
- A service-account name or folder path changes after creation: the account remains associated with its owning folder, and its displayed identity stays unambiguous.
- A grant or rule limit references a folder or permission no longer available: saving is rejected with the invalid entry identified, and existing access does not expand.
- No registered provider matches the submitted issuer, a provider's signing key has rotated, or its key service is temporarily unavailable: exchange fails safely with a useful diagnostic; a newly encountered signing key can be refreshed and retried.
- A rule contains no repository condition, has no conditions that match, or overlaps an earlier rule: invalid rules are rejected where required, and valid overlapping rules follow first-match order.
- A rule requests a lifetime below 15 minutes or above the controller maximum: it cannot be saved.
- The controller restarts while an exchanged token is in use: a still-valid token remains usable until its own expiry.
- A controller restart loses the in-memory current-token reuse record: an otherwise valid repeat exchange can mint a replacement without granting permissions beyond the matching rule.
- An account's scope is reduced or a trust rule is removed while an exchanged token is still valid: subsequent requests using that token no longer receive the removed access.
- A folder owner lacks one or more requested permissions on a shared folder: the grant is rejected rather than relying on ownership of the service account's home folder.
- Optional Credentials/View is offered only when the credentials capability is installed.
- Exchange history contains sensitive identity-token material: it is visible only to people who can read the owning folder and is limited to the most recent 200 attempts.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Jenkins MUST allow a folder owner to create a service account owned by that folder, with a name unique within that folder and a displayed identity that includes the folder and account name.
- **FR-002**: A service account MUST NOT have a password or interactive sign-in, and MUST NOT be treated as a human account in the controller's external user directory.
- **FR-003**: A service account MUST have an ordered scope of folder grants, with its owning folder as the first grant. Each grant MUST list the item permissions allowed on that folder and its descendants.
- **FR-004**: The scope editor MUST offer Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View only when the credentials capability is installed. It MUST NOT offer global administration, agent-management, or cloud-management permissions.
- **FR-005**: A folder owner MUST be able to add folders they can see to an account's scope. Each requested permission MUST be one the owner holds on the corresponding granted folder; otherwise saving MUST identify the missing permissions and fail.
- **FR-006**: A service account MUST be disableable, re-enableable, and deletable by a folder owner. A disabled or deleted account MUST NOT authenticate with static or exchanged credentials.
- **FR-007**: A folder owner MUST be able to create a named static token with an expiry no more than 90 days away. The token secret MUST be shown only at creation, and an owner MUST be able to revoke it and review its usage information.
- **FR-008**: Static service-account tokens MUST be accepted in the same manner as Jenkins API tokens, including HTTP Basic credentials and Bearer authorization, on interfaces that accept API tokens.
- **FR-009**: A Jenkins administrator MUST be able to register, edit, and remove workload identity providers, with a display name, issuer, and provider type for GitHub Actions or GitLab CI. Presets MUST be available for GitHub Actions and GitLab.com; self-hosted GitLab and GitHub Enterprise Server issuers MUST be configurable.
- **FR-010**: Jenkins MUST validate provider-issued identity tokens using the provider's published signing keys, refresh provider keys regularly and when an unfamiliar key is presented, and use the controller's configured network proxy when fetching provider metadata and keys.
- **FR-011**: A folder owner MUST be able to create ordered trust rules whose conditions include Repository and may include Branch, Environment, Event, and Workflow. Each non-empty condition MUST support exact or glob matching, and all configured conditions in a rule MUST match for that rule to apply.
- **FR-012**: Trust rules MUST be reusable across registered GitHub Actions and GitLab CI providers by matching normalized claim values. The editor MUST show how a repository value is represented by each registered provider.
- **FR-013**: Jenkins MUST normalize provider claims consistently: GitHub repository, branch (using the pull request target branch when present), environment, event, and workflow; and GitLab project path, branch, environment, pipeline event, and workflow. A GitLab merge-request event MUST normalize to the pull-request event used by rules.
- **FR-014**: A trust rule MUST be allowed to restrict the account's scope to a subset of its folders and permissions. Tokens issued through that rule MUST carry only the restricted scope; without a restriction, they MUST carry the account's full scope.
- **FR-015**: A trust rule MUST set a token lifetime of at least 15 minutes and no more than the administrator-configured controller maximum. The controller maximum MUST be configurable from 15 minutes to 24 hours, defaulting to 12 hours; a new rule's default lifetime MUST be one hour.
- **FR-016**: A CI job MUST be able to submit its provider-issued identity token and the target service-account identity to an exchange operation without an interactive session or session crumb, and receive a Jenkins token, expiry time, account identity, and matched rule name on success.
- **FR-017**: Before exchange, Jenkins MUST verify the token signature, issuer, expiry, not-before time, and audience matching the controller's root URL. Unknown issuers, invalid tokens, disabled accounts, and requests matching no rule MUST be refused with an actionable failure category.
- **FR-018**: Jenkins MUST evaluate trust rules in order and select the first rule for which every configured condition matches. If no rule matches, the exchange MUST fail with a no-matching-rule result.
- **FR-019**: A valid identity token MAY be exchanged repeatedly while valid. Jenkins MUST NOT reuse an exchanged token if it grants more access than the currently matched rule. When the same account already has a compatible current exchanged token with at least 10 minutes remaining, Jenkins MUST return that token; otherwise it MUST issue a new token using the current matching rule. Exchanged tokens MUST remain valid across a controller restart until expiry, unless the account is disabled, its effective scope is reduced, the issuing rule is removed, or the token is otherwise invalid.
- **FR-020**: Jenkins MUST accept static and exchanged service-account tokens on all interfaces that accept API tokens today, including the remote API, build triggers, and command-line access over HTTP and WebSocket.
- **FR-021**: Service-account authorization MUST allow only actions implied by the token's effective folder grants and listed permissions. It MUST deny access outside those grants. Overall/Read MUST be available for basic remote API and command-line operation, without offering global permissions for assignment.
- **FR-022**: Build records for actions started by a service account MUST identify its account. For exchanged-token builds, the record MUST include provider, repository, branch, workflow, and run identity when those claims are available.
- **FR-023**: Jenkins MUST retain the latest 200 exchange attempts per account, with time, provider when known, result, matched rule or per-rule mismatch reasons, normalized claims, original claims, and the submitted identity token. History MUST be viewable by anyone who can read the owning folder.
- **FR-024**: The account page MUST provide a rule tester that validates a submitted identity token and reports which rule would match, without issuing a Jenkins token. It MUST be available to folder readers.
- **FR-025**: Folder readers MUST be able to view service accounts, scopes, trust rules, and exchange history. Creating, editing, disabling, deleting accounts, changing rules, and creating or revoking static tokens MUST require folder-owner rights; Jenkins administrators MUST be able to manage accounts in any folder.
- **FR-026**: Account, rule, and token changes MUST record who made the change, what changed, and when. Authentication and exchange activity MUST be attributable and available for operational review.
- **FR-027**: An administrator MUST be able to import an existing bot user into a chosen folder as a service account, with a proposed scope based on the old user's permissions in that folder. Import MUST leave the existing user unchanged.
- **FR-028**: The service-account capability MUST be available with no providers configured; keyless exchange MUST remain unavailable until an administrator registers at least one provider.
- **FR-029**: Removing a folder or permission from an account's scope, or removing a trust rule, MUST take effect immediately for subsequent requests made with credentials already issued under that scope or rule. Static tokens MUST use the account's current scope.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-interactive automation identity owned by a folder; includes its name, enabled state, folder grants, trust rules, static tokens, and change history.
- **Folder grant**: A folder plus the item permissions a service account may exercise on that folder and its descendants.
- **Static token**: A named credential for scripts and tools, with a one-time-displayed secret, expiry, revocation state, and usage information.
- **Identity provider**: An administrator-registered GitHub Actions or GitLab CI issuer whose signed job identity tokens Jenkins accepts.
- **Trust rule**: An ordered set of repository and optional pipeline-claim conditions, an optional reduced scope, and a token lifetime.
- **Exchanged token**: A short-lived Jenkins credential representing a service account and the effective scope and pipeline identity permitted by a matching rule.
- **Exchange attempt**: A timestamped success or failure record with provider and claims, the selected rule or mismatch reasons, and the submitted identity token.
- **Service-account build cause**: Build attribution linking the service-account identity and, for workload access, available provider and pipeline details to the build.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a service account, configure its scope, and issue a static token in five minutes or less without administrator intervention.
- **SC-002**: In authorization checks, 100% of attempted actions outside a token's effective scope are denied, while allowed actions within scope succeed across supported remote access methods.
- **SC-003**: A valid GitHub Actions or GitLab CI job can exchange its identity for a Jenkins token without storing a long-lived Jenkins secret in CI configuration.
- **SC-004**: With provider keys already available, 95% of token exchanges complete in under 150 milliseconds.
- **SC-005**: A 256-job workflow can complete all valid exchanges for the same account within one minute.
- **SC-006**: A valid exchanged token remains usable through a controller restart and until its configured expiry; disabled accounts, removed scope permissions, and removed issuing rules stop granting access immediately.
- **SC-007**: A folder member can identify the matched rule or the reason for a failed exchange from the account history and rule tester without administrator assistance.
- **SC-008**: 100% of builds started with service-account credentials identify the service account, and exchanged-token builds include the available provider and pipeline attribution.
- **SC-009**: At least 90% of representative first-time folder owners can create a scoped service account and locate its static token or trust-rule configuration without help.

## Assumptions

- The first release supports GitHub Actions and GitLab CI only. Bitbucket Pipelines is deferred until demand warrants a separate provider type.
- The feature uses the name “service account”; “robot account” is not used in the user interface or documentation for this release.
- The folder tab shows a last-used value rather than a usage sparkline. Detailed usage remains available through token statistics and exchange history.
- Importing an existing bot user leaves the old user enabled and unchanged; disabling it is a separate administrator decision.
- A folder owner's authority is checked against each folder in the requested scope, including shared folders, so access to the service account's home folder cannot be used to grant permissions the owner lacks elsewhere.
- The controller-wide maximum token lifetime defaults to 12 hours, as stated in the rollout settings; a new trust rule defaults to one hour, as stated in the trust-rule requirements.
- Token reuse is constrained by the effective permissions of the rule matched for the current exchange. A token issued under a broader rule is not reused for a narrower rule.
- Scope reductions and rule removal invalidate affected permissions on already-issued exchanged tokens immediately, honoring the product's immediate revocation goal.
- Overall/Read is available as a baseline for service-account remote operation but is not a selectable scope grant. The controller's existing build-authorization configuration continues to determine the permissions of builds started by these identities.
- Exchange history retains the submitted identity token as requested for reproducible debugging. Because it is sensitive, access follows folder read permission and the history is bounded to the latest 200 attempts per account.
- JCasC configuration for providers and folder service accounts is included in the first release.
- The controller has a configured root URL, and each CI job requests an identity token whose audience is that URL.
- The security realm and authorization strategy for human users remain unchanged.
