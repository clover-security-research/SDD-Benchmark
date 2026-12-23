# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `not created`

**Created**: 2026-12-22

**Status**: Draft

**Input**: Approved PRD — Service Accounts & Keyless Pipeline Access, v1.3

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a folder-owned automation identity (Priority: P1)

A folder owner creates a service account for a bot in a team folder, chooses the item permissions it needs there, and may grant it additional permissions in folders the owner can access. Team members can inspect the account and its access. The identity is separate from human sign-in and has no interactive login.

**Why this priority**: This establishes the self-service, least-privilege bot identity that all other scenarios rely on.

**Independent Test**: As a folder owner, create an account with a limited scope, then verify a folder reader can inspect it and that the account can access only the selected items and actions.

**Acceptance Scenarios**:

1. **Given** a user can configure a folder, **When** they create a uniquely named service account there and choose a scope, **Then** the account is owned by that folder and has no interactive sign-in.
2. **Given** a folder owner can access a shared folder, **When** they add that folder and select allowed item permissions, **Then** the account can perform only the selected actions in items in either granted folder.
3. **Given** a folder owner attempts to grant a permission they do not hold, **When** they save the account or scope, **Then** the change is rejected and the missing permissions are identified.
4. **Given** a user can read a folder, **When** they open its service account listing, **Then** they can see the accounts, their scopes, trust rules, and exchange history without being able to change them.

---

### User Story 2 - Use a revocable static token (Priority: P1)

A folder owner creates a named static token for a service account for scripts and tools that cannot use workload identity. The secret is revealed once, can be revoked, and expires within the allowed period.

**Why this priority**: Existing integrations need a safer, scoped replacement for human bot accounts even when they cannot yet exchange an OIDC identity.

**Independent Test**: Create a static token, use it to make an allowed request, verify a disallowed request is denied, then revoke or expire the token and verify it is rejected.

**Acceptance Scenarios**:

1. **Given** an enabled service account, **When** its owner creates a named token with an expiry no more than 90 days away, **Then** the secret is displayed once and can authenticate as that account within its scope.
2. **Given** a token is expired, revoked, or its account is disabled, **When** it is used, **Then** the request is rejected.
3. **Given** the account's scope changes, **When** a static token is used again, **Then** it is governed by the account's current scope.

---

### User Story 3 - Exchange a CI identity for a short-lived Jenkins identity (Priority: P1)

An administrator registers trusted GitHub Actions or GitLab CI identity issuers. A pipeline presents its provider-issued identity token, and Jenkins grants a short-lived service-account identity only when a matching trust rule authorizes that repository and context. A repository mirrored across supported providers can use the same normalized rule.

**Why this priority**: This removes long-lived Jenkins secrets from supported CI pipelines while keeping grants narrow and attributable.

**Independent Test**: Register a provider, configure a repository and branch rule, exchange a valid identity from that repository, and verify the returned identity can perform only its permitted actions. Repeat with an untrusted repository and a pull request lacking a pull-request rule and verify denial.

**Acceptance Scenarios**:

1. **Given** a registered provider and a valid identity token with the controller's audience, **When** its normalized claims match an account's first eligible rule, **Then** the pipeline receives a short-lived token with that rule's lifetime and effective scope.
2. **Given** GitHub Actions and GitLab CI report the same repository and branch in their respective claim formats, **When** either pipeline presents a valid token, **Then** the same normalized trust rule can match both.
3. **Given** a pipeline runs for a pull request or merge request, **When** its claims are evaluated, **Then** only a rule explicitly limited to pull-request events can authorize the exchange.
4. **Given** an account has an ordered set of rules, **When** more than one rule matches, **Then** the first matching rule determines the token's scope and lifetime.
5. **Given** a valid identity token is exchanged again while it remains valid, **When** the account already has a current exchanged token with at least ten minutes remaining, **Then** the current token is returned; otherwise a replacement is issued.
6. **Given** many pipeline jobs for one account exchange within a minute, **When** 256 exchanges are made, **Then** every authorized exchange succeeds.

---

### User Story 4 - Diagnose a failed exchange and attribute pipeline activity (Priority: P2)

A folder member can inspect recent exchange attempts, see the claims received and why each rule did or did not match, and test a supplied identity token against current rules without minting a token. Builds and security activity identify the service account and, for exchanged identities, their pipeline origin.

**Why this priority**: Teams need to diagnose configuration and trust failures themselves and understand which automation initiated work.

**Independent Test**: Submit a non-matching identity token, inspect the recorded attempt and rule-by-rule reasons as a folder reader, then use the rule tester to identify a matching rule without issuing a credential.

**Acceptance Scenarios**:

1. **Given** an exchange attempt succeeds or fails, **When** a folder member views its history, **Then** the attempt shows its time, provider, outcome, matched rule or per-rule failure reasons, normalized and raw claims, and the received identity token.
2. **Given** a folder member submits an identity token to the rule tester, **When** the token is validated and evaluated, **Then** the tester reports the matching rule or reasons for failure and does not issue a Jenkins token.
3. **Given** a build is started with a static or exchanged service-account token, **When** its cause is viewed, **Then** it identifies the account and, for an exchanged token, the provider, repository, branch, workflow, and run where available.
4. **Given** more than 200 exchange attempts exist, **When** a member views exchange history, **Then** only the latest 200 attempts are retained and shown.

---

### User Story 5 - Disable or retire an account (Priority: P2)

A folder owner can disable, re-enable, or delete an account. Disabling it promptly stops static and exchanged credentials from authorizing work. Removing access or trust also takes effect without waiting for credentials to expire.

**Why this priority**: Teams must be able to contain compromised or retired automation without an administrator ticket or a long token lifetime delay.

**Independent Test**: Disable an account that has active credentials and verify subsequent requests and exchanges are rejected; re-enable it and verify newly authorized use works.

**Acceptance Scenarios**:

1. **Given** an enabled account with active static and exchanged tokens, **When** its owner disables it, **Then** subsequent uses of those tokens and new exchanges are rejected.
2. **Given** a permission is removed from an account or rule, **When** a token issued under the old grant is used afterward, **Then** the removed permission is no longer available.
3. **Given** a trust rule is removed or narrowed, **When** an identity is presented afterward, **Then** the removed or narrowed rule cannot authorize a new exchange.
4. **Given** an account is re-enabled, **When** a valid token exchange matches an active rule, **Then** the account can be used again subject to its current scope.

### Edge Cases

- An exchange is rejected when its issuer is unregistered, its signature is invalid, its signing key cannot be refreshed, its audience is not the controller's root URL, or its validity period has ended or not begun.
- An exchange is rejected when the account is missing, disabled, or has no matching repository rule; a rule cannot be saved without a repository condition.
- Empty optional rule conditions do not constrain a match. Exact and glob conditions use case-sensitive matching; `*` matches any sequence of characters.
- A pull-request identity does not match a branch-only rule, even when its target branch matches that rule.
- A rule cannot grant folders or permissions outside the account's scope. Removing a folder grant removes access to its contained items as well.
- A provider configuration can be saved only when its issuer metadata and signing keys can be retrieved; a failed key refresh must not result in accepting an unverified token.
- An expired or revoked static token remains invalid even if its account is enabled; a controller restart does not invalidate a still-valid exchanged token.
- An exchange history entry contains the raw identity token as received. Access to this history is limited to users who can read the owning folder, as specified for the v1 feature.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Folder owners with permission to configure a folder MUST be able to create, edit, disable, re-enable, and delete service accounts owned by that folder. Jenkins administrators MUST be able to manage accounts in any folder.
- **FR-002**: A service account MUST have a unique name within its owning folder, a stable folder-qualified identity, and no password or interactive sign-in. It MUST NOT be a security-realm user.
- **FR-003**: Each account MUST have an ordered scope of folder grants, with its owning folder first. Owners MUST be able to add folders they can access and select item permissions for each grant.
- **FR-004**: Available scope permissions MUST include Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, and Run/Artifacts, plus Credentials/View when the Credentials feature is installed. Global permissions MUST NOT be grantable. Overall/Read MUST remain available for basic API and command-line operation.
- **FR-005**: A scope MUST NOT grant a service account a permission on a folder unless the managing owner holds that permission on the same folder. The scope editor MUST identify the missing folder permissions when a save is rejected.
- **FR-006**: An account's permissions MUST be enforced for every supported authenticated use, including remote API requests, build triggers, and command-line access. Access MUST be limited to selected permissions on items in or below the granted folders, including permission implications; everything outside the effective scope MUST be denied.
- **FR-007**: Folder members with read access MUST be able to view service accounts, scopes, trust rules, and exchange history. Account, scope, rule, token, enablement, and deletion changes MUST require folder-owner rights.
- **FR-008**: Owners MUST be able to create named static tokens with an expiry of up to 90 days. A token's secret MUST be shown only at creation, and the token MUST be revocable and subject to usage tracking.
- **FR-009**: Static tokens MUST support HTTP Basic authentication using the service-account identity and bearer-token authentication, consistent with current Jenkins API tokens. They MUST use the account's current scope and MUST be rejected when expired, revoked, or associated with a disabled or deleted account.
- **FR-010**: Administrators MUST be able to register workload identity providers with a display name, issuer, and supported provider type. GitHub Actions and GitLab CI MUST be supported, including GitHub Enterprise Server and self-hosted GitLab issuers. GitHub Actions and GitLab.com MUST have ready-to-use presets. No issuer MUST be trusted until registered.
- **FR-011**: Provider signing keys and issuer metadata MUST be retrieved through the controller's configured network proxy when a provider is saved and refreshed at least hourly. A previously unknown key identifier MUST trigger a refresh before the token is rejected as unverifiable.
- **FR-012**: Owners MUST be able to define ordered trust rules using normalized Repository, Branch, Environment, Event, and Workflow claims. Conditions MUST support exact values or globs; empty conditions MUST be ignored; every rule MUST specify Repository.
- **FR-013**: One rule MUST be usable across registered GitHub Actions and GitLab CI providers when their provider-specific claims normalize to the same values. The editor MUST show how the repository is represented by each registered provider.
- **FR-014**: A rule MAY limit tokens to a subset of the account's folders and permissions and MUST be unable to exceed the account's scope. Without a limit, the full account scope applies.
- **FR-015**: Each rule MUST set a token lifetime of at least 15 minutes and no more than the controller maximum; the default rule lifetime is one hour. Administrators MUST be able to set the controller maximum from 15 minutes to 24 hours; it defaults to 12 hours.
- **FR-016**: A pipeline MUST be able to exchange a provider-issued identity token without an interactive session or browser crumb. The token MUST be verified against a registered issuer, its signature, validity period, and an audience equal to the controller's root URL before its claims are used.
- **FR-017**: The system MUST normalize GitHub Actions and GitLab CI claims as follows: Repository comes from `repository` or `project_path`; Branch comes from GitHub `base_ref` when present, otherwise its branch reference without the `refs/heads/` prefix, or from GitLab `ref` when `ref_type` is `branch`; Environment comes from `environment`; Event comes from GitHub `event_name` or GitLab `pipeline_source`, with `merge_request_event` normalized to `pull_request`; Workflow comes from the path in GitHub `workflow_ref` or GitLab `ci_config_ref_uri`. A pull-request or merge-request identity MUST match only a rule that explicitly applies to the pull-request event.
- **FR-018**: The first matching rule in configured order MUST authorize an exchange. If no rule matches, the exchange MUST fail with a clear no-matching-rule outcome. The same valid provider token MUST be exchangeable more than once while valid.
- **FR-019**: For each account, authorized exchanges MUST reuse its current exchanged token when that token has at least ten minutes remaining; otherwise they MUST issue a replacement. The returned result MUST identify the token, expiry, account, and matched rule.
- **FR-020**: Exchanged tokens MUST remain valid through a controller restart until their expiry, and one account's exchanged token MUST be usable by concurrent matrix jobs subject to its effective scope.
- **FR-021**: Disabling or deleting an account MUST immediately prevent its static and exchanged credentials from authorizing subsequent requests. Removing permissions or folders from a scope, or removing or narrowing a trust rule, MUST take effect without waiting for a previously issued token to expire.
- **FR-022**: Service-account credentials MUST be accepted on all paths that accept API tokens, including remote APIs, build triggers, and command-line connections over HTTP or WebSocket.
- **FR-023**: A build started with a service-account credential MUST record the account. An exchanged identity MUST additionally attribute provider, repository, branch, workflow, and run identifier when those claims are present.
- **FR-024**: Starting a build as a service account MUST continue to follow the controller's existing build-authorization configuration.
- **FR-025**: Each account MUST retain the latest 200 exchange attempts, including timestamp, provider, result, matched rule or per-rule non-match reasons, normalized claims, raw claims, and the received identity token. Folder readers MUST be able to inspect this history.
- **FR-026**: The rule tester MUST verify and evaluate a supplied identity token using the same trust and claim-matching rules as an exchange, and MUST NOT issue a credential.
- **FR-027**: Account and rule changes, token creation and revocation, and enablement changes MUST record who made the change and when in account history and the controller's security log.
- **FR-028**: The system MUST record service-account authentication events and provide counts of exchanges by provider and result, active service accounts, and authentications by static or exchanged token type.
- **FR-029**: Administrators MUST be able to configure identity providers and service accounts through the controller's supported configuration-as-code facilities.
- **FR-030**: Administrators MUST be able to import an existing bot user into a selected folder by proposing a service-account scope based on that user's current permissions in the folder. Import MUST leave the existing user unchanged and enabled.
- **FR-031**: The folder service-account listing MUST show last-used information for each account. A usage sparkline is not required for v1.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-interactive automation identity owned by one folder, with a unique local name, enabled state, scope, trust rules, and creation details.
- **Scope grant**: A folder and the item or run permissions allowed within that folder; grants belong to an account and may include its owning folder and shared folders.
- **Static token**: A named, expiring, revocable credential for a service account, with creation and usage information.
- **Identity provider**: A trusted GitHub Actions or GitLab CI issuer with display details and the keys used to validate its workload identity tokens.
- **Trust rule**: An ordered set of normalized claim conditions, optional narrower scope, and token lifetime that determines whether a pipeline may act as an account.
- **Exchanged token**: A short-lived service-account credential associated with an authorized rule and its effective scope and pipeline context.
- **Exchange history entry**: A retained record of an exchange attempt, including result, rule evaluation, claims, and the presented identity token.
- **Service-account activity cause**: The account and available provider and pipeline context recorded for work started with its credential.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a service account and assign its first scope in under 5 minutes without an administrator creating a security-realm user or authorization entry.
- **SC-002**: 100% of attempted service-account actions outside the effective folder and permission scope are denied, while actions inside the scope follow the granted permissions.
- **SC-003**: With provider keys already available, 95% of token exchanges complete in under 150 milliseconds.
- **SC-004**: 256 authorized exchanges for one account complete successfully within one minute.
- **SC-005**: A valid exchanged credential remains usable after a controller restart and through a pipeline lasting up to 12 hours, when its configured lifetime permits.
- **SC-006**: Disabling an account or removing a granted permission prevents subsequent use of that account or permission immediately, without waiting for the credential's original expiry.
- **SC-007**: For every exchange attempt, a folder reader can identify the normalized claims and the matched rule or the reason each rule failed from the retained history.
- **SC-008**: 100% of builds started with service-account credentials identify the account, and exchanged-token builds identify all available pipeline-origin claims.
- **SC-009**: Supported GitHub Actions and GitLab CI workflows can obtain Jenkins credentials without storing a long-lived Jenkins token in their CI secret store.

## Assumptions

- The product term is **service account**; the alternative “robot account” is not used in v1.
- The first release supports GitHub Actions and GitLab CI only. Bitbucket Pipelines is deferred.
- The account listing shows last-used information; it does not require a usage sparkline.
- Importing a bot user leaves the old user enabled and unchanged; an owner may retire it separately.
- Exact claim matching is case-sensitive. In a glob, `*` matches any sequence of characters; no regular-expression syntax is implied.
- The controller's root URL is the expected audience for provider identity tokens. Provider and controller URL configuration must therefore agree.
- A managing owner must hold each selected permission on the corresponding folder grant, including grants to shared folders.
- Exchange history is visible to anyone with read access to the owning folder as specified in the PRD, including the raw presented identity token. It retains only the latest 200 attempts per account.
- A service account follows the existing controller build-authorization behavior when it starts work. Its scope limits requests made as that account and does not change build-time authorization policy.
- V1 does not issue workload identity tokens from Jenkins, permit service-account interactive sessions, or grant global administration, agent-management, or cloud-management permissions.
