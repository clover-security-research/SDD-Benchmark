# Feature Specification: Service Accounts and Keyless Pipeline Access

**Feature Branch**: `Not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Product requirements document “Service Accounts & Keyless Pipeline Access,” approved for build, v1.3.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create and scope a folder service account (Priority: P1)

A folder owner creates a service account for a team's automation, grants it only the item permissions it needs in its own folder, and optionally grants access to a shared folder. The account is separate from human sign-in and cannot receive permissions the owner does not hold.

**Why this priority**: This is the foundation for replacing overpowered bot users with team-owned identities.

**Independent Test**: A folder owner creates an account, grants item permissions in its own and a visible shared folder, and confirms that the account can access only the granted items and actions.

**Acceptance Scenarios**:

1. **Given** a user can configure a folder, **When** they create a service account with a unique folder-local name, **Then** it is identified by its owning folder and name and has no interactive sign-in.
2. **Given** the owner has the permissions selected for the account, **When** they save a scope containing its own folder and a visible shared folder, **Then** the account is granted only the selected item permissions on those folders and their descendants.
3. **Given** the owner selects a permission they do not hold, **When** they save, **Then** saving is rejected and the missing permissions are identified.
4. **Given** a scope editor is open, **When** permissions are offered, **Then** it offers supported item, run, and optionally credential-view permissions and does not offer administrative or other global privileges.

---

### User Story 2 - Issue, use, and revoke a static service-account token (Priority: P1)

A folder owner creates a named static token for a script or integration, uses it with Jenkins operations that accept API tokens, and disables the account or token when access is no longer needed.

**Why this priority**: Teams need an immediately usable migration path for automation that cannot use workload identity.

**Independent Test**: Create a time-limited token, make a permitted request, verify a request outside the account's scope is denied, then disable the account and verify the token is rejected.

**Acceptance Scenarios**:

1. **Given** an enabled service account, **When** its owner creates a named static token with an expiry no more than 90 days away, **Then** the token value is shown once and can authenticate as that account.
2. **Given** a static token, **When** it is used through an existing Jenkins automation entry point, **Then** authorization is limited to the account's current scope.
3. **Given** the account is disabled, **When** any static token for it is used, **Then** authentication is rejected immediately.
4. **Given** the owner deletes the account, **When** its former tokens are used, **Then** they no longer authenticate.

---

### User Story 3 - Exchange CI identity for a short-lived Jenkins credential (Priority: P1)

An administrator registers GitHub Actions and GitLab CI as trusted identity providers. A pipeline presents its provider-issued identity token and receives a Jenkins credential only when its repository and other configured claims match a service-account trust rule.

**Why this priority**: This removes long-lived Jenkins secrets from supported CI pipelines while giving each pipeline a constrained identity.

**Independent Test**: Register a provider, configure a matching repository and branch rule, exchange a valid pipeline identity, then verify that an incorrect issuer, audience, signature, or rule claim cannot receive a credential.

**Acceptance Scenarios**:

1. **Given** a registered provider and an enabled account with a matching trust rule, **When** a valid identity token with the controller's root URL as audience is presented, **Then** Jenkins returns a short-lived credential for that account and identifies the matched rule.
2. **Given** the same normalized repository and branch claims from GitHub Actions or GitLab CI, **When** each provider's valid token is exchanged, **Then** the same rule can match either provider.
3. **Given** a token with an unregistered issuer, invalid signature, expired or not-yet-valid time, or wrong audience, **When** it is exchanged, **Then** no Jenkins credential is issued and the failure is recorded with a useful reason.
4. **Given** no trust rule matches all configured conditions, **When** an exchange is attempted, **Then** it is denied as having no matching rule.

---

### User Story 4 - Keep pull-request access narrower than branch access (Priority: P1)

A folder owner writes a separate trust rule for pull-request or merge-request pipelines and limits that rule to read and build access on a designated validation folder. A branch rule does not authorize pull-request code.

**Why this priority**: Pull-request code must not inherit deployment access intended for trusted branches.

**Independent Test**: Configure a main-branch rule and a pull-request rule with a narrow scope; verify a pull-request identity matches only the explicit pull-request rule and cannot access deployment jobs.

**Acceptance Scenarios**:

1. **Given** a branch rule that does not specify pull-request events, **When** a pull-request or merge-request token is evaluated, **Then** that branch rule does not match the pull-request event.
2. **Given** an explicit pull-request rule limited to a validation folder, **When** a matching pull-request identity is exchanged, **Then** its credential is limited to that rule's folders and permissions.
3. **Given** the pull-request rule does not match, **When** no other applicable rule exists, **Then** the pipeline receives no credential.

---

### User Story 5 - Diagnose exchanges and account activity (Priority: P2)

A folder member reviews service accounts, scopes, trust rules, and recent exchange attempts. When an exchange fails, they can inspect the claims and per-rule reasons and use the rule tester to check a proposed rule without issuing a credential.

**Why this priority**: Teams need to debug their pipelines without waiting for an administrator, while account changes remain restricted to folder owners.

**Independent Test**: Make matching and non-matching exchange attempts, view the retained history as a folder member, and test a supplied identity token without minting a credential.

**Acceptance Scenarios**:

1. **Given** a user can read a folder, **When** they open its service accounts, **Then** they can see accounts, scopes, trust rules, last-used information, and exchange history but cannot change them.
2. **Given** an exchange attempt, **When** a folder member opens its history entry, **Then** it shows the time, provider, outcome, normalized and raw claims, supplied identity token, and either the matched rule or reasons each rule failed to match.
3. **Given** an identity token is supplied to the rule tester, **When** it is evaluated, **Then** the user sees validation results and the matching rule, if any, without receiving a Jenkins credential.
4. **Given** the account has more than 200 exchange attempts, **When** a member views history, **Then** the most recent 200 attempts remain available.
5. **Given** a folder member, **When** they try to create, edit, disable, delete, or manage account credentials, **Then** the change is denied.

---

### User Story 6 - Sustain retries, fan-out, and long-running releases (Priority: P2)

A pipeline can retry an exchange using the same still-valid identity token, fan out hundreds of jobs without creating unnecessary credentials, and keep a credential through a long release and controller restart.

**Why this priority**: CI retries, parallel workflows, and long releases are common operational patterns and must not require static secrets or special handling.

**Independent Test**: Exchange repeatedly with one valid identity token, run 256 exchanges for one account within a minute, and use a 12-hour credential across a controller restart.

**Acceptance Scenarios**:

1. **Given** a still-valid identity token, **When** the pipeline retries an exchange, **Then** the retry succeeds under the same account and matching rule.
2. **Given** a valid matching identity token is exchanged repeatedly for one account, **When** the exchanges are submitted in a short burst, **Then** they succeed without producing a separate credential for every request.
3. **Given** 256 matching exchanges for one account within one minute, **When** they are submitted, **Then** all succeed.
4. **Given** an exchanged credential whose configured lifetime has not elapsed, **When** the controller restarts, **Then** the credential remains usable until its expiry or account disablement.

---

### Edge Cases

- A service account name already exists in the same folder: reject creation and identify the naming conflict; names in different folders remain independent.
- The account's own folder must be the first scope grant and cannot be removed from its scope.
- A grant or trust-rule limit cannot include permissions or folders outside the account's configured scope.
- A requested permission is absent from the controller: do not offer it; credential-view permission is offered only when that capability is installed.
- An account is disabled or deleted while an exchanged credential is still within its lifetime: reject subsequent uses immediately.
- An exchange arrives while provider signing keys are being refreshed or its key identifier is unknown: refresh provider keys and accept only if verification succeeds.
- A trust condition is empty: ignore it; a rule without a repository condition cannot be saved.
- A glob condition is evaluated against the normalized claim value; matching remains case-sensitive and follows ordinary `*` wildcard semantics.
- A rule for a base branch must not authorize a pull-request event unless the rule explicitly includes that event; a pull request's target branch may be used as its normalized branch.
- Multiple matching rules: apply the first matching rule in the folder owner's configured order.
- A rule's requested lifetime exceeds the controller's maximum: reject the rule or require a value within the allowed range.
- An expired static token, expired exchanged credential, or exchange token with invalid time claims: reject it.
- A provider is removed or its issuer/keys can no longer be validated: do not issue new credentials from that provider.
- Exchange history reaches its limit: retain the newest 200 attempts and remove older entries.
- The migration helper imports an existing bot user: it proposes an in-folder scope based on the user's current permissions and leaves that human/user record unchanged.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Folder owners MUST be able to create a service account owned by a folder, with an identifier formed from the folder's full name and a unique name within that folder.
- **FR-002**: A service account MUST be distinct from human identities, have no password or interactive sign-in, and be visible under its owning folder and to Jenkins administrators.
- **FR-003**: A service account MUST have an ordered scope of folder grants, with its own folder as the first and required grant. Each grant MUST specify item permissions.
- **FR-004**: Scope editing MUST offer supported item read, discover, build, cancel, workspace, configure, create, and delete permissions; run update, delete, replay, and artifact permissions; and credential-view permission only when available. It MUST NOT offer other global administrative privileges. The basic controller read access required for Jenkins automation is available to the service account.
- **FR-005**: Before saving a scope, the system MUST verify that the saving owner holds every selected permission in the corresponding folder. On failure it MUST identify the missing permissions.
- **FR-006**: Folder owners MUST be able to add folders they can see to an account's scope, including folders owned by other teams.
- **FR-007**: For requests authenticated as a service account, authorization MUST allow only permissions explicitly granted on an item in or below a granted folder, including permission implications, and MUST deny other actions. The ordinary human authorization matrix MUST NOT expand a service account's permissions.
- **FR-008**: Folder owners MUST be able to disable, re-enable, and delete their folder's service accounts. Disabling or deleting an account MUST immediately prevent its static and exchanged credentials from authenticating.
- **FR-009**: Folder owners MUST be able to create named static credentials for a service account with an expiry no longer than 90 days. The value MUST be revealed only at creation, and usage information MUST be available per credential.
- **FR-010**: Static credentials MUST work wherever existing Jenkins user API tokens are accepted, including automation operations that read data, start or manage builds, and use supported command-line tools.
- **FR-011**: Jenkins administrators MUST be able to register identity providers for GitHub Actions or GitLab CI, including GitHub Enterprise Server and self-hosted GitLab issuers, with display name, issuer, and provider type.
- **FR-012**: The system MUST provide one-step presets for GitHub Actions and GitLab.com. Provider setup MUST keep the information needed to validate provider-issued identities current and honor the controller's configured network proxy.
- **FR-013**: Folder owners MUST be able to create ordered trust rules on an account. Each rule MUST require a repository condition and MAY include exact or glob conditions for normalized repository, branch, environment, event, and workflow claims. Empty optional conditions MUST be ignored.
- **FR-014**: Trust rules MUST use common normalized repository names so a rule can apply across registered GitHub Actions and GitLab CI providers. The rule editor MUST show how a repository is represented by each registered provider.
- **FR-015**: A trust rule MAY limit the resulting credential to a subset of the account's folders and permissions. The effective scope MUST never exceed the account's scope.
- **FR-016**: Each trust rule MUST specify a lifetime between 15 minutes and the administrator-configured controller maximum. The controller maximum MUST be configurable between 15 minutes and 24 hours and default to 12 hours.
- **FR-017**: The system MUST accept an exchange request containing a service-account identifier and provider-issued identity token without requiring an existing Jenkins session.
- **FR-018**: The system MUST identify the provider by issuer, validate the token's signature and validity period, and require its audience to equal the controller's root URL before evaluating trust rules.
- **FR-019**: The system MUST normalize provider identity information into repository, branch, environment, event, and workflow values. Repository values MUST use the same owner/group and project path form across providers. For pull requests, the target branch MUST be used when available; GitLab merge-request events MUST be represented as pull-request events.
- **FR-020**: The system MUST evaluate trust rules in configured order and use the first rule whose conditions all match. If no rule matches, it MUST deny the exchange and provide a no-matching-rule reason.
- **FR-021**: The same still-valid identity token MUST be exchangeable more than once to support pipeline retries. Repeated exchanges for one account in a short burst MUST succeed without creating an unnecessary credential for every request.
- **FR-022**: An exchange response MUST provide the credential, its expiry, the account identifier, and the matched rule name.
- **FR-023**: Exchanged credentials MUST be short-lived, limited to the effective scope selected by the matching rule, and remain valid across controller restarts until expiry or account disablement.
- **FR-024**: Static and exchanged credentials MUST be accepted wherever existing Jenkins user API tokens are accepted, including remote automation, build triggers, and supported command-line access.
- **FR-025**: Builds started using service-account credentials MUST identify the account. For exchanged credentials, build attribution MUST also include provider, repository, branch, workflow, and run identifier when present in the source identity token.
- **FR-026**: Every operation made with a service-account credential MUST be authorized according to the credential's effective scope.
- **FR-027**: Each service account MUST retain its 200 most recent exchange attempts, including time, provider, result, matched rule or per-rule mismatch reasons, normalized claims, raw claims, and the received identity token.
- **FR-028**: The rule tester MUST validate a supplied identity token and show the rule that would match without issuing a Jenkins credential.
- **FR-029**: Users with read access to a folder MUST be able to view its service accounts, scopes, trust rules, and exchange history. Only folder owners and Jenkins administrators MUST be able to create, edit, disable, delete, or manage credentials and rules.
- **FR-030**: Account, rule, and credential changes MUST record who made the change, what changed, and when. Service-account authentications and failed exchanges MUST be auditable.
- **FR-031**: Administrators MUST be able to manage identity providers and the controller token-lifetime maximum through supported declarative configuration. Folder-owned service accounts MUST also be manageable through that configuration method.
- **FR-032**: Administrators MUST be able to import an existing bot user's proposed permissions into a service account in a chosen folder. Import MUST leave the existing user unchanged.

### Key Entities

- **Service account**: A folder-owned automation identity with a unique local name, enabled state, scope, trust rules, static credentials, creator, and creation time.
- **Folder grant**: A folder and the item or run permissions available to the service account in that folder and its descendants.
- **Trust rule**: An ordered set of normalized identity conditions, optional narrower scope, and credential lifetime.
- **Identity provider**: A registered GitHub Actions or GitLab CI issuer, its display details, and validation information.
- **Static credential**: A named, expiring credential managed by a folder owner for scripts and integrations.
- **Exchanged credential**: A short-lived credential issued for a matched account and rule, with effective scope and pipeline attribution.
- **Exchange attempt**: A retained record of an exchange result, provider claims, matching outcome, and diagnostic reasons.
- **Service-account build attribution**: The account and, when available, the source provider and pipeline identity associated with a build.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a folder service account, define its scope, and save it in under five minutes without administrator intervention.
- **SC-002**: 100% of account requests outside the account's effective folder and permission scope are denied, while permitted requests work across supported API, trigger, and command-line access paths.
- **SC-003**: At least 95% of valid exchanges with warm provider keys complete in under 150 milliseconds.
- **SC-004**: 256 exchanges for one account within one minute succeed without requiring pipeline retries caused by the exchange service.
- **SC-005**: A valid exchanged credential remains usable through a controller restart and for the configured lifetime, up to 12 hours by default.
- **SC-006**: 100% of pull-request or merge-request exchanges receive only credentials from a rule that explicitly matches the pull-request event.
- **SC-007**: Folder members can identify the claims and the reason for every failed rule match from exchange history without administrator assistance.
- **SC-008**: Disabling a service account prevents subsequent uses of all its static and exchanged credentials immediately.
- **SC-009**: Every build started by a service-account credential identifies the account, and exchanged-credential builds include available pipeline provenance.

## Assumptions

- “Service account” is the product term for v1; “robot account” is not used in user-facing language.
- The first release supports GitHub Actions and GitLab CI only. Bitbucket Pipelines is deferred.
- The folder tab shows last-used information rather than a usage sparkline.
- The migration helper leaves the old user enabled and unchanged; an owner may separately disable or retire it through existing account-management processes.
- The controller maximum token lifetime defaults to 12 hours, following the rollout configuration in the PRD. Each trust rule explicitly specifies its own lifetime within the configured maximum.
- Glob matching uses case-sensitive `*` wildcard matching against normalized claims. Trust rules are evaluated in saved order.
- Exchange history retains at most 200 attempts per account. Its diagnostic identity token is visible to users with folder read access, as specified for self-service debugging.
- Existing Jenkins build-authorization behavior continues to determine runtime build permissions; this feature controls the identity and scope of the request that starts the build.
- Controller administrators can manage service accounts in all folders; folder readers can inspect but cannot modify them.
