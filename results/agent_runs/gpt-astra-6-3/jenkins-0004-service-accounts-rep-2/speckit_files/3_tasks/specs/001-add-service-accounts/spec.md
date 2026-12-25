# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Detached checkout (feature ID `001-add-service-accounts`)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Approved PRD v1.3, Service Accounts & Keyless Pipeline Access

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate a script's access (Priority: P1)

Dana creates team-payments/deployer and lets a script start team and shared jobs without an administrator ticket.

**Why this priority**: Folder ownership and bounded access underpin both ways of authenticating.

**Independent Test**: Use two folders and a script with a static token, with no providers registered.

**Acceptance Scenarios**:

1. **Given** Dana can configure team-payments, **When** she saves deployer with Read, Build and Cancel there, **Then** she can issue a named token, see its value once and start and cancel a team job while job configuration is denied.
2. **Given** Dana can read and build in platform/shared-deploy, **When** she adds those rights there, **Then** the script can start k8s-rollout but cannot cancel it or access sibling folders.
3. **Given** Dana can only read another folder, **When** she adds Build there, **Then** Jenkins identifies the missing permission and folder and preserves the previous scope.
4. **Given** two static tokens, **When** Dana revokes one, **Then** only the other works until she disables the account, after which neither works.

### User Story 2 - Deploy from mirrors and isolate reviews (Priority: P1)

Sven uses one main-branch rule on two trusted mirrors. Omar permits review builds only in pr-checks.

**Why this priority**: Teams can remove stored CI secrets only if review code stays within its intended permissions.

**Independent Test**: With a prepared account and both providers, exercise main, review and unrelated repository runs.

**Acceptance Scenarios**:

1. **Given** matching GitHub and GitLab mirrors, **When** each main run exchanges its identity, **Then** both can deploy and each build identifies its own source and run.
2. **Given** a live release token and a main rule before a 30-minute pull_request rule, **When** a review targets main on either platform, **Then** it receives only Read and Build in pr-checks for at most 30 minutes and cannot deploy.
3. **Given** no explicit review rule, **When** a review targets main, **Then** exchange fails even with an unrestricted event wildcard.
4. **Given** a successful exchange, **When** the owner removes Build or deletes the matching rule, **Then** the next build request using the existing token fails.

### User Story 3 - Diagnose an exchange (Priority: P2)

Priya investigates a failed exchange without controller access.

**Why this priority**: Members can resolve configuration questions without waiting for administrators.

**Independent Test**: Give a reader a failed branch match and a sample valid identity.

**Acceptance Scenarios**:

1. **Given** a rejected run, **When** Priya opens history, **Then** she sees the received branch and each rule's mismatch and can preview a corrected condition without saving or obtaining credentials.
2. **Given** an expired identity, **When** Priya tests it, **Then** she sees the verification failure and no match is authorized.

### User Story 4 - Operate long and parallel releases (Priority: P2)

Sven needs reliable retries and uninterrupted releases during maintenance.

**Why this priority**: Production adoption depends on surviving normal load and restarts.

**Independent Test**: Exercise a prepared release rule with a matrix and a seven-hour run.

**Acceptance Scenarios**:

1. **Given** 256 eligible jobs, **When** all exchange within one minute, **Then** every job succeeds with its own correct attribution.
2. **Given** a 12-hour token, **When** Jenkins restarts at hour three, **Then** the unchanged grant works through hour seven and fails at hour twelve.

### User Story 5 - Migrate a legacy bot (Priority: P3)

An administrator imports a bot while existing integrations continue running.

**Why this priority**: Migration eases rollout after the core workflows work independently.

**Independent Test**: Import a user with both folder and global rights.

**Acceptance Scenarios**:

1. **Given** a selected folder, **When** the administrator reviews and accepts the proposed permissions, **Then** only eligible folder rights transfer and the original user and credentials remain unchanged.

### Edge Cases

- Reject duplicate names, ambiguous paths and collisions with human identities without changing existing records. Identical local names in different folders are independent.
- A grant for team must never match team-old. Removing a folder invalidates its grants. Recreating an account, folder or rule under an old name cannot revive access.
- At exactly ten minutes remaining an eligible token can be reused. Below that threshold issue a replacement without interrupting earlier authorized work.
- Missing required claims, unknown issuers, unverifiable signatures and invalid times produce no token. Verification failures precede rule evaluation and history labels skipped rules accordingly.
- Concurrent retries must preserve the latest 200 attempts. Attempt 201 displaces only the oldest entry.

## Requirements *(mandatory)*

### Functional Requirements

#### Ownership and scope

- **FR-001** Jenkins MUST enable the feature by default with no registered providers. Overall/Administer holders can manage all accounts under Manage Jenkins » Service Accounts and alone manage providers, controller limits and imports.
- **FR-002** Item/Configure on the owning folder MUST authorize account creation, editing, disabling, re-enabling, deletion and rule and static-token management. Item/Read grants the folder tab, account details, scope, rules, history and tester. Readers alone cannot persist changes. Apply these checks on every access path.
- **FR-003** Each account MUST have a unique identity formed from the full owning folder path and local name, a creator and creation time, and a Jenkins user record independent of the human security realm. Prohibit passwords, interactive login and UI sessions.
- **FR-004** Scope MUST list the owning folder first. Add folder lists all visible folders. Each grant covers that folder and descendants. Combine applicable permissions including Jenkins implications. Deny everything else except Overall/Read for basic navigation. Require no authorization matrix entry.
- **FR-005** Offer only Item/Read, Discover, Build, Cancel, Workspace, Configure, Create and Delete, Run/Update, Delete, Replay and Artifacts, and Credentials/View when the Credentials plugin is present. Exclude global, agent and cloud management.
- **FR-006** On save Jenkins MUST verify every delegated permission in the owning folder and in its target folder. Reject the entire change and list all missing rights by folder. Service accounts cannot use delegated Configure to administer accounts or issue credentials.
- **FR-007** Disable or deletion MUST immediately stop exchange and all token use. Revocation stops the selected static token. Scope reductions apply on the next request. Existing exchanged tokens cannot gain new privileges or outlive removal of their rule or provider. Recheck access for each operation including on open connections.

#### Script access

- **FR-008** Owners MUST be able to name, issue and revoke static tokens with a future expiry up to 90 days. Reveal the value once, retain only a non-recoverable verifier and track per-token use count and last use. Show account last use and active token metadata without secrets.
- **FR-009** Accept static tokens through HTTP Basic with the matching account ID or Bearer, and exchanged tokens through Bearer. Enforce the same scope on remote API calls, build triggers and CLI over HTTP and WebSocket. Static tokens follow current scope. Token checks MUST cause zero configuration file reads or writes and zero per-call user record saves.

#### Workload identity and trust

- **FR-010** Manage Jenkins » Security » Workload identity providers MUST support display name, unique issuer URL and provider type. Offer GitHub Actions (https://token.actions.githubusercontent.com) and GitLab.com (https://gitlab.com) presets plus GitHub Enterprise Server and self-hosted GitLab.
- **FR-011** Obtain issuer discovery information and signing keys on save through the configured proxy, refresh keys hourly and retry key retrieval once for an unknown key identifier. Reject unverified providers and identities. Only registered issuers qualify.
- **FR-012** Normalize verified claims as follows. Show each registered provider's repository spelling beside the Repository field.

| Condition | GitHub Actions | GitLab CI |
| --- | --- | --- |
| Repository | repository | project_path including subgroups |
| Branch | nonempty base_ref, otherwise ref without refs/heads/ for branches | ref for branch ref_type only |
| Environment | environment | environment |
| Event | event_name | pipeline_source with merge_request_event mapped to pull_request |
| Workflow | path from workflow_ref | path from ci_config_ref_uri |

- **FR-013** Owners MUST be able to name and order rules shared across registered providers. Require Repository. Ignore empty optional conditions. All set conditions must match whole values by exact text or glob. Absent values cannot satisfy set conditions. First eligible match wins.
- **FR-014** Require an explicit literal review event for pull or merge requests, including target-context reviews. A matching target branch, blank event or wildcard never suffices. Reject indeterminate event identity.
- **FR-015** Limit to MUST restrict grants to a subset of account access, including narrower descendant folders. Reject expansions. Omission grants full account scope. Rule lifetime ranges from 15 minutes through the administrator maximum, defaulting to the lesser of one hour and that maximum. Maximum defaults to 12 hours and is configurable from 15 minutes through 24 hours.

#### Exchange and accountability

- **FR-016** Pipelines MUST be able to submit the target account and platform ID token to the Jenkins exchange without a session, crumb or stored Jenkins secret. Confine the crumb exception to exchange. Verify exact registered issuer, signature with that issuer's keys, required unexpired expiry, any not-before time and audience equal to the controller root URL before trusting claims.
- **FR-017** For an enabled account return the Jenkins token, absolute expiry, account ID and matched rule name. Return 403 with “no matching rule” for verified identities without a match. Never issue credentials on failure.
- **FR-018** Revalidate every attempt including retries of the same still-valid identity. Maintain one current token per equivalent authorization and run context. Return it unchanged with at least ten minutes remaining, otherwise issue a fresh token. Never share across differing accounts, providers, rules, effective grants, lifetimes or source attribution. Preserve validity and original expiry across restarts subject to FR-007.
- **FR-019** Builds and changes MUST identify the account and, for exchanges, provider, repository, branch when applicable, workflow and run ID. Preserve the existing controller policy for build execution and human authentication and authorization.
- **FR-020** Keep the latest 200 attempts per account across restarts with time, provider when known, outcome, matched rule or individual mismatch reasons, and safe raw and normalized claim values. Distinguish verification failures from mismatches. Exclude reusable tokens and sensitive claim values from history, logs, metrics and audit records.
- **FR-021** Readers MUST be able to test a supplied ID token under identical verification and matching rules, preview unsaved rule edits and replay recorded verified claims for comparison. Label historical simulations separately from live verification. Tests never issue tokens or alter access.
- **FR-022** Record who changed accounts, rules or tokens, what changed and when in account audit history and the controller log at INFO. Preserve deletion evidence in the controller log. Log failed exchange reasons at FINE. Report exchanges by provider and result, active account count and authentications by token type. Notify Jenkins security listeners of each successful authentication.
- **FR-023** Support Jenkins Configuration as Code for controller providers and per-folder accounts under the same validation rules. Import from user MUST propose eligible rights held in the chosen folder, allow review before creation and leave the source user and its tokens untouched.

### Key Entities *(include if feature involves data)*

- **Service account** belongs to one folder and owns ordered grants, rules, static credentials, lifecycle status and audit history.
- **Grant** links a folder subtree to permitted item actions.
- **Provider** identifies a trusted issuer and how its pipeline identity is interpreted.
- **Trust rule** links source conditions to a lifetime and optional narrower grants.
- **Token** represents expiring access for one account, with usage information for scripts or verified run attribution for pipelines.
- **Exchange attempt** records a decision and diagnostic evidence independently of credential validity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A folder owner completes creation, shared-folder delegation, script use and offboarding with zero administrator interventions after controller setup.
- **SC-002** Both mirrored main runs deploy under one rule. Across both providers, zero review runs deploy and all explicitly permitted review checks succeed.
- **SC-003** With provider keys ready, the 95th percentile exchange time is below 150 ms and all 256 eligible exchanges succeed within one minute.
- **SC-004** At 4,000 automation calls per minute for ten minutes, every permitted action succeeds and every out-of-scope, revoked or expired request is denied, including the first request following a restriction.
- **SC-005** A seven-hour release completes with one exchange despite a restart at hour three. Every sampled build and change identifies the correct account and originating run where applicable.
- **SC-006** A reader independently identifies a branch mismatch and demonstrates a matching correction without administrator help, saving changes or retrieving any reusable credential.

## Assumptions

- Use “service account” and show last used only. Defer sparklines and Bitbucket. Import offers no option to disable the old user. Jenkins issuing workload identities is outside scope.
- Administrators trust registered issuers for equivalent repository names across mirrors. A configured root URL, reachable provider metadata and signing keys, and folder permission support are prerequisites. Configuration as Code and Credentials features depend on their respective plugins.
- To uphold least privilege, FR-006 adds target checks to PRD §9. Visibility alone cannot delegate access. Disable invalidates existing credentials permanently. Re-enabling permits new issuance. Rule edits invalidate outstanding tokens from that rule.
- To preserve scope and attribution, FR-018 narrows PRD FR-18 account-wide reuse to equivalent contexts including repository, branch, event, environment, workflow and run. Concurrent identical exchanges share one result.
- Because valid ID tokens can be exchanged repeatedly, FR-020–021 replace PRD FR-23's token copying with historical simulation. Retain only source fields needed for matching, attribution and verification diagnostics. Live testing requires a separately supplied token.
- Matches are case-sensitive. A star matches zero or more characters and a question mark matches one, including path separators. Treat GitHub pull_request_target as a review requiring its own literal event. Tags never satisfy branch conditions.
- The ten-minute observation period in SC-004 is a validation assumption. Release dates are scheduling targets outside acceptance scope.
