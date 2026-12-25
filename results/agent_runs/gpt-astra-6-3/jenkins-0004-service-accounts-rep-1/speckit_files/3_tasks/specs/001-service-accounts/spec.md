# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Detached checkout, feature `001-service-accounts`  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Approved PRD v1.3 for folder-owned automation and short-lived pipeline access.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Delegate and retire a bot (Priority: P1)

Dana creates team-payments/deployer, grants Read, Build and Cancel locally, and adds Read and Build in platform/shared-deploy. A script uses a named static token.

**Why this priority**: Teams need independent control over automation and its reach.

**Independent Test**: Use two folders with different permissions and a third outside the scope. Create, use and retire the bot without administrator intervention.

**Acceptance Scenarios**:

1. **Given** Dana can configure her folder, **When** she saves a unique name and permitted grants, **Then** the bot appears under its full name and she can copy a new token once.
2. **Given** she can see the shared folder but lacks Build there, **When** she adds that grant, **Then** Jenkins identifies the missing permission and leaves the previous scope intact.
3. **Given** both grants are authorized, **When** the script starts k8s-rollout, **Then** the build names the bot, cancellation there fails and the third folder stays hidden.
4. **Given** two tokens, **When** Dana revokes one, **Then** only the other works. **When** she disables the account, **Then** all access stops on the next request.

### User Story 2 - Run trusted pipelines without stored secrets (Priority: P1)

Omar allows main releases and separately permits PR checks. Sven uses one rule for two explicitly trusted mirrors of kestrel/ledger.

**Why this priority**: Removing long-lived secrets depends on reliably distinguishing release and review work.

**Independent Test**: Present valid identities from both mirrors, a third issuer and review jobs targeting main. Compare allowed actions and recorded build origins.

**Acceptance Scenarios**:

1. **Given** both mirrors are selected, **When** either main pipeline exchanges its identity, **Then** it can deploy and its build identifies the correct source and run. The same repository name elsewhere grants nothing.
2. **Given** a main rule alone, **When** a pull or merge request targets main, **Then** exchange fails with no matching rule. **When** an explicit 30-minute review rule is added, **Then** only Read and Build under team-payments/pr-checks succeed for that duration.
3. **Given** a release token exists, **When** review jobs exchange concurrently, **Then** none receives release privileges. **When** the review rule is deleted, **Then** existing review tokens immediately stop working.
4. **Given** a 12-hour release grant, **When** Jenkins restarts at hour three, **Then** the job completes at hour seven with its original token and access fails at hour twelve.

### User Story 3 - Diagnose a denied exchange (Priority: P2)

Priya finds a failed attempt and previews a corrected rule before asking the owner to save it.

**Why this priority**: Members can resolve configuration questions without administrator access.

**Independent Test**: Compare the same failed exchange as a reader, owner and outsider.

**Acceptance Scenarios**:

1. **Given** a verified identity with a branch mismatch, **When** Priya opens history, **Then** she sees the branch and each mismatch and can preview a matching change without issuing credentials or saving edits.
2. **Given** an expired identity, **When** tested live, **Then** verification fails even if its historical claims fit a rule. An outsider cannot open either view.

### User Story 4 - Introduce and monitor service accounts (Priority: P2)

An administrator registers providers, sets lifetime limits and imports an existing bot.

**Why this priority**: Operators need a controlled transition and evidence of use.

**Independent Test**: Start with no providers, register one, import a user and compare the original identity before and after.

**Acceptance Scenarios**:

1. **Given** a fresh controller, **When** a pipeline attempts exchange, **Then** it fails until an administrator registers its issuer and an owner authorizes the workload.
2. **Given** a bot with global and folder rights, **When** the administrator reviews and accepts the proposed import, **Then** only eligible folder rights transfer, the original user remains unchanged and the new account appears in the controller inventory.

### Edge Cases

- A duplicate name or collision with an existing user must fail without converting or overwriting any identity. Identical short names in separate folders are allowed.
- A moved or deleted folder must never transfer grants to a replacement at the old path. Suspend affected access until ownership and grants are reconciled.
- Missing event information or conflicting review indicators must never qualify as an ordinary branch run. A tag named main cannot satisfy a branch condition.
- Failed key refresh cannot authorize an unverifiable identity. Invalid input and unknown accounts disclose no private account details.
- At exactly ten minutes remaining an eligible token can be reused. Below that threshold renew it without interrupting earlier valid jobs. Attempt 201 evicts only the oldest exchange entry.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Ship enabled with no registered issuers. Overall/Administer holders can inventory and manage every account under Manage Jenkins. Item/Configure on the owning folder permits creation, editing, disabling, re-enabling, deletion and management of rules and static tokens. Service accounts cannot administer service accounts through delegated item permissions.
- **FR-002** Give each account a distinct Jenkins user record identified by folder full name plus slash plus local name. Record creator and creation time. Exclude it from realm membership, passwords, interactive login and browser sessions. Preserve human authentication and existing build execution authorization.
- **FR-003** Show folder readers the Service accounts tab, last use, account details, ordered scope, rules, active token metadata, exchange history and tester. Enforce the same rights on direct access. Readers without management rights cannot persist changes.
- **FR-004** Keep the owning folder first in the ordered grants. Add folder lists visible folders. On save require every granted permission in the owning folder and in its target folder. Reject the entire change with missing permissions grouped by folder.
- **FR-005** Offer Item/Read, Discover, Build, Cancel, Workspace, Configure, Create, Delete, Run/Update, Delete, Replay, Artifacts and, when installed, Credentials/View. Allow only listed or implied rights on granted folders and descendants. Combine applicable grants within each scope. Grant only Overall/Read for controller entry and filter listings accordingly. No global management, agent, cloud or additional matrix rights apply.
- **FR-006** Owners can issue named static tokens expiring within 90 days, see each value only at creation, inspect per-token usage and revoke individually. Retain only nonrecoverable verification data. Static access follows current scope.
- **FR-007** Accept static tokens with the account ID using Basic authentication or as bearer tokens, and exchanged tokens as bearer tokens. Enforce identical limits across remote operations, build triggers and CLI over HTTP and WebSocket, including subsequent operations on open connections.
- **FR-008** Disablement blocks both token types and new exchanges immediately. Deletion permanently invalidates credentials even after name reuse. Scope reductions apply on the next operation. Exchanged access cannot exceed either the original issuance or current account and rule limits. Removing a rule invalidates its tokens immediately.
- **FR-009** Only administrators manage Workload identity providers under Manage Jenkins → Security. Require a display name, unique issuer URL and provider type. Offer GitHub Actions (https://token.actions.githubusercontent.com), GitLab.com (https://gitlab.com), GitHub Enterprise Server and self-hosted GitLab.
- **FR-010** Validate issuer discovery and signing keys on save through the configured controller proxy. Refresh keys hourly and retry once on an unknown key identifier. Accept only a registered exact issuer, valid signature from that issuer, unexpired identity valid at presentation and audience equal to the configured controller root URL. Reject missing required evidence.
- **FR-011** Normalize repository from GitHub repository or GitLab project_path including subgroups. Use GitHub base_ref when present, otherwise the branch ref stripped of refs/heads/. Use GitLab ref only for branch ref_type. Use environment on both, event_name or pipeline_source for event and the path from workflow_ref or ci_config_ref_uri for workflow. Map GitLab merge_request_event and GitHub pull_request_target to pull_request alongside GitHub pull_request.
- **FR-012** Owners can name, reorder and edit rules. Show repository spelling for each registered provider and allow multiple selected issuers per rule. Require Repository. Branch, Environment, Event and Workflow are optional. Match all populated conditions against complete case-sensitive values, allowing exact text or glob patterns such as release/*. Missing values fail populated conditions. Ignore blank optional conditions.
- **FR-013** Only an explicit exact pull_request event condition qualifies for review runs, including reviews targeting main. Neither wildcard nor omitted events opt in. Use the first eligible matching rule in saved order. Return 403 with “no matching rule” when verified claims match none.
- **FR-014** Limit to may narrow folders and permissions, including a descendant folder. Reject expansions. Omission grants full account scope. Rule lifetime defaults to one hour capped at the administrator maximum, with a 15-minute minimum. The maximum defaults to 12 hours and ranges from 15 minutes to 24 hours. Reject over-limit saves and cap subsequent exchanges after a maximum reduction.
- **FR-015** Allow a pipeline to exchange an account ID and platform ID token without a session, crumb or stored Jenkins secret. Limit that exemption to exchange. Verify every presentation, including retries while valid, before returning a Jenkins token, expiry, account and matched rule name.
- **FR-016** Reuse one current token for equivalent exchanges with at least ten minutes remaining, including concurrent retries. Require identical account, issuer, normalized claims, workflow, run, rule, effective rights and lifetime policy. Never extend expiry on reuse. Preserve validity across controller restarts subject to expiry and revocation.
- **FR-017** Retain the latest 200 attempts per account across restarts with time, provider, outcome, matching rule or reasons for each mismatch, and safe original and normalized claim fields. Distinguish verification failures from rule failures and mark skipped evaluations. Never expose or retain submitted credentials in history or logs.
- **FR-018** Let readers test a supplied ID token with the same verification and matching rules, preview unsaved conditions and see the first match or reasons without issuance. Allow comparison against saved verified claims, clearly labeled historical and incapable of confirming current validity.
- **FR-019** Attribute builds and changes to the account and, for exchanged access, provider, repository, branch where applicable, workflow and run ID. Preserve attribution after deletion. Record actor, action and time for account, rule and token changes in account history and controller logs at INFO. Log failed exchange reasons at FINE.
- **FR-020** Report exchanges by provider and outcome, active account count and authentications by token type. Emit a Jenkins security authentication event for every successful service-account authentication.
- **FR-021** Support Jenkins Configuration as Code for controller providers and per-folder accounts with the same validation. Administrator-only Import from user proposes eligible rights in the chosen folder for review and copies no credentials or global rights.
- **FR-022** At 4,000 automation calls per minute, routine token checks must require zero reads or writes of controller or user configuration files and zero user-record updates per call.

### Key Entities

- **Service account** belongs to one folder and owns an ordered scope, trust rules, status, usage and audit history.
- **Grant** pairs a folder subtree with allowed permissions. A rule can restrict the account's grants.
- **Provider** identifies an administrator-approved issuer and how its workload identity is interpreted.
- **Trust rule** links selected providers and workload conditions to a lifetime and optional narrower scope.
- **Credential** represents either a named static token or temporary access bound to a verified pipeline run.
- **Exchange attempt** records an account's decision and diagnostic evidence. A build retains its own origin independently of history retention.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** A folder owner completes creation, shared-folder delegation, a successful build and retirement without an administrator ticket. All unauthorized actions in the scenario are denied.
- **SC-002** Both mirrors deploy with one rule and zero stored Jenkins secrets. Across both providers, zero review runs receive release access in the acceptance scenarios.
- **SC-003** All 256 valid matrix exchanges complete within one minute. With provider keys warm, the 95th percentile exchange time is below 150 milliseconds.
- **SC-004** A seven-hour release completes through a restart at hour three with one exchange. Every tested revocation or reduction is effective by the next affected operation.
- **SC-005** A reader independently identifies the failed condition and previews a correction without administrator help. Every sampled build and change can be traced to its account and applicable pipeline run.

## Assumptions

- Use “service account” and show last used without a sparkline. Defer Bitbucket. Import offers no option to disable the source user.
- Least privilege takes precedence over owner-folder-only checks. Visibility permits selection, and actual target rights govern delegation. An account's management rights cannot be delegated to another bot.
- To prevent unrelated repositories with identical names inheriting trust, owners explicitly select trusted mirrors together. New issuers require opt-in. Glob * matches any sequence within a path segment and ? matches one character within a segment.
- Isolation and attribution take precedence over a single token shared account-wide. Equivalent jobs in one run may share access. Distinct runs or privileges require separate tokens. Rule edits and issuer removal invalidate affected exchanged tokens. Re-enabling restores unexpired, unrevoked static credentials and requires fresh exchanges.
- Because valid ID tokens can be exchanged repeatedly, history substitutes an allowlist of identity, timing and rule-relevant claims for the PRD's copyable token and unrestricted raw claims. Live testing requires fresh input. Historical comparisons preserve self-service diagnosis.
- Keyless access depends on a configured root URL, reachable provider metadata and keys, and provider evidence of event and run origin. Static use requires no provider. Jenkins issuing identities, changing human access and changing build execution rights are outside scope.
