# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Not created by this step (no `before_specify` hook is registered)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) — Service Accounts & Keyless Pipeline Access (PRD v1.3)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a folder-owned bot with a narrow static token (Priority: P1)

A folder owner (for example Dana, platform lead for `team-payments/`) creates a service account for a bot inside her folder without asking a Jenkins administrator. She chooses exactly which item permissions the account holds in that folder, saves it, and creates a named static token for a script or CI secret. The account appears in the folder as `team-payments/deployer`. The token can start the folder's jobs with the permissions she picked and nothing else.

**Why this priority**: This is the core of the feature (Goal G1 and G2). Without self-service accounts with narrow scope, none of the other stories have anything to act on, and it removes the main source of over-powered bot tokens and the 3.5-day admin-ticket wait.

**Independent Test**: As a folder owner with Item/Configure on a test folder, create an account with Item/Read and Item/Build only, create a static token, and call a build trigger with it. The build starts. Call a configuration-changing endpoint and a job outside the folder with the same token. Both are refused.

**Acceptance Scenarios**:

1. **Given** a folder owner with Item/Configure on `team-payments/`, **When** they create an account named `deployer` with Item/Read, Item/Build and Item/Cancel, **Then** the account `team-payments/deployer` exists, has no password, and does not appear among human users or the sign-in realm.
2. **Given** the account from scenario 1, **When** the owner creates a static token named `ci-script` with an expiry of 30 days, **Then** the token value is displayed once, the token is listed by name with its expiry and last-used time, and the value cannot be shown again.
3. **Given** a static token for `team-payments/deployer`, **When** a request uses it to start a job in `team-payments/` that the account has Item/Build on, **Then** the build starts and records the service account as the cause.
4. **Given** the same token, **When** the request tries to change a job's configuration in `team-payments/`, **Then** the request is refused, even though the owner could do it.

---

### User Story 2 - Turn a bot off or cut its access in one step (Priority: P1)

A folder owner needs to stop a bot immediately. Dana retires the `jira-sync` integration and disables `team-payments/jira-sync`. Every token it holds stops working at once. Separately, when an owner removes a permission from the account's scope or deletes a trust rule, tokens already issued under that rule or scope lose the access straight away, not when they expire.

**Why this priority**: Revocation is the response to a leaked token (support data: 38 `auth/token-leak` tickets, median 6 days to rotate). Goal G5 requires it to be immediate.

**Independent Test**: Create an account with a static token and an exchanged token. Disable the account. Both tokens are refused on the next request. Re-enable the account. Previously issued exchanged tokens remain refused. A new exchange succeeds.

**Acceptance Scenarios**:

1. **Given** an enabled account with a live static token and a live exchanged token, **When** a folder owner disables it, **Then** both tokens are refused on their next use and new exchanges for the account are refused with the reason "account disabled".
2. **Given** a disabled account, **When** a folder owner re-enables it, **Then** new exchanges and static tokens work again, and exchanged tokens issued before the disable stay refused.
3. **Given** an exchanged token minted through trust rule `main-deploy` with Item/Build on `team-payments/`, **When** the owner deletes that rule, **Then** the token is refused on its next use.
4. **Given** an exchanged token with Item/Build and Item/Cancel, **When** the owner removes Item/Cancel from the account's scope, **Then** the token can build but can no longer cancel, on its next use.

---

### User Story 3 - Keyless deploys from GitHub Actions and GitLab CI (Priority: P1)

A pipeline on GitHub Actions or GitLab CI gets a Jenkins token without any Jenkins secret in CI. Omar adds a trust rule to `team-payments/deployer`: Repository `brightline/payments-api`, Branch `main`. His workflow requests its platform's short-lived identity token with the controller's root URL as audience, sends it to Jenkins, receives a token for that one account, and starts the deploy job with `Authorization: Bearer <token>`.

**Why this priority**: This is the reason the feature exists (Goal G3). It removes long-lived Jenkins API tokens from Actions and GitLab secrets.

**Independent Test**: Register the GitHub Actions provider, create an account with a trust rule for a test repository and branch, and run a real workflow from that repository on that branch. It receives a token and starts a job. Repeat from a different repository and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** the GitHub Actions provider is registered and the account has a rule Repository `brightline/payments-api`, Branch `main`, **When** a workflow on that repository's `main` branch exchanges a valid identity token, **Then** Jenkins returns a token, its expiry time, the account id, and the matched rule name.
2. **Given** the same account, **When** a workflow from `brightline/payments-api` on branch `feature/x` exchanges a token, **Then** the exchange is refused with status 403 and the reason "no matching rule".
3. **Given** a GitLab CI job in the mirrored project `kestrel/ledger` on `main` and a GitHub Actions run in `kestrel/ledger` on `main`, **When** both exchange with one rule (Repository `kestrel/ledger`, Branch `main`), **Then** both receive tokens. The rule is written once.
4. **Given** a provider that is not registered, **When** a token from that issuer is presented, **Then** the exchange is refused with a reason that names the issuer as unknown.

---

### User Story 4 - Pull requests can never use a rule written for main (Priority: P1)

Omar adds a second rule for pull requests: Event `pull_request`, Repository `brightline/payments-api`, Limit to Item/Read and Item/Build on `team-payments/pr-checks` only, lifetime 30 minutes. PR workflows can start the PR check job and nothing else. A rule written for `main` never serves a pull request run, even when the PR targets `main`.

**Why this priority**: Goal G4. Without it, a PR from a fork or a branch could run deploy code under a `main` rule. This is a security boundary, so it is P1.

**Independent Test**: Create a `main` rule with no Event condition and a PR rule as above. Run a pull request into `main` on the repository. Confirm that only the PR rule can match, that the token it gets carries only the PR-check scope, and that a deploy job is refused.

**Acceptance Scenarios**:

1. **Given** a rule with Repository and Branch `main` and no Event condition, **When** a pull request run whose target branch is `main` exchanges a token, **Then** the rule does not match and the exchange is refused with the reason "pull request runs need a rule that names the pull request event".
2. **Given** the PR rule above, **When** a pull request run exchanges a token, **Then** the token lasts 30 minutes or less and can start jobs in `team-payments/pr-checks` but not `team-payments/deployer`'s deploy job.
3. **Given** a GitLab merge request pipeline, **When** it exchanges a token, **Then** it is treated as a pull request event for these rules.

---

### User Story 5 - Reach a shared folder owned by another team (Priority: P2)

`team-payments/deployer` must start `platform/shared-deploy/k8s-rollout`, which the platform team owns. In the scope editor Dana clicks *Add folder*, picks `platform/shared-deploy` from a list of folders she can see, and ticks Item/Read and Item/Build for it. The grant applies to that folder and everything below it.

**Why this priority**: Nine of eleven design partners have a shared deploy or tools folder that every team triggers. Without cross-folder grants, teams fall back to shared user accounts.

**Independent Test**: Add a grant on a second folder that the owner can see. A token for the account can build a job in that folder. It cannot build in a third folder the owner did not add.

**Acceptance Scenarios**:

1. **Given** an owner who can see `platform/shared-deploy` but has no rights on it beyond Item/Read, **When** they try to grant Item/Build on it, **Then** the save fails and lists the permissions they lack on that folder.
2. **Given** a grant on `platform/shared-deploy` with Item/Build, **When** the account's token starts `platform/shared-deploy/k8s-rollout`, **Then** the build starts.
3. **Given** the same grant, **When** the token tries to start a job in `platform/other-tool`, **Then** the request is refused.

---

### User Story 6 - Matrix fan-out and long releases keep working (Priority: P2)

Kestrel's release workflow fans out into 256 matrix jobs, and each job exchanges its identity token for Jenkins access. All 256 succeed within a minute. A separate 7-hour release pipeline exchanges once for a 12-hour token. The controller restarts for a plugin update at hour 3, and the pipeline keeps working.

**Why this priority**: These are the two scaling and durability cases design partner Kestrel depends on. They don't block the basic path, but they block adoption by large pipelines.

**Independent Test**: Send 256 exchanges for one account within a minute, each with its own identity token from the same run. All succeed, and the controller issues one token. Then exchange for a 12-hour token, restart the controller, and confirm the token still works.

**Acceptance Scenarios**:

1. **Given** 256 matrix jobs from one workflow run exchanging within one minute, **When** all requests arrive, **Then** all 256 receive a token, and they all receive the same token while it has at least 10 minutes left.
2. **Given** an exchanged token with 12 hours of life, **When** the controller restarts at hour 3, **Then** the token is accepted after the restart without any new exchange.
3. **Given** a token with less than 10 minutes left, **When** the same workflow run exchanges again, **Then** a new token is issued and becomes the one returned from then on.
4. **Given** the same identity token exchanged twice while it is valid (a re-run or a retry), **When** both exchanges arrive, **Then** both succeed.

---

### User Story 7 - Debug a failing exchange without an administrator (Priority: P2)

A workflow gets `403 no matching rule`. Priya, a folder member with Item/Read on `team-payments/`, opens the account's Exchange history. She sees the failed attempt, the claims Jenkins received (normalized and raw), and the reason each rule did not match. She pastes the ID token into the Rule tester, or re-evaluates the recorded claims against the current rules. She adjusts the rule and re-tests until it matches. She cannot change the account or its rules.

**Why this priority**: Goal G7. It removes the admin-ticket loop for diagnosis. It is P2 because it depends on the exchange path existing.

**Independent Test**: As a user with Item/Read only, open a failed exchange, read the reasons, run the Rule tester against the recorded claims after changing a rule, and confirm the match. Confirm that no edit control is available.

**Acceptance Scenarios**:

1. **Given** a failed exchange in the history, **When** a folder member opens it, **Then** they see the time, provider, result, the normalized and raw claims, and one reason per rule that did not match.
2. **Given** a folder member, **When** they open the history, **Then** the ID token as received is not shown to them.
3. **Given** a recorded failed attempt and a rule just changed to match it, **When** the member runs the Rule tester against that attempt, **Then** the tester shows the rule that would now match, without issuing a token.
4. **Given** an ID token pasted into the Rule tester, **When** it is valid, **Then** the tester verifies it the same way an exchange does and shows the matching rule or the reasons, without issuing a token.

---

### User Story 8 - Know which service account did what (Priority: P2)

A build started by `team-payments/deployer` shows "Started by service account team-payments/deployer". For a keyless build it also shows the provider, repository, branch, workflow and run. An owner's change to an account, rule or token is recorded with who made it and when.

**Why this priority**: Goal G6. Builds today say "Started by user deploy-bot" with no context, which slows incident response.

**Independent Test**: Start one build with a static token and one with an exchanged token. Confirm each build's cause shows the account, and for the exchanged one the repository, branch and run. Confirm a rule edit appears in the account's history with the editor's name.

**Acceptance Scenarios**:

1. **Given** a build started with a static token, **When** it is viewed, **Then** its cause names the service account.
2. **Given** a build started with an exchanged token, **When** it is viewed, **Then** its cause names the service account, provider, repository, branch, workflow and run.
3. **Given** a folder owner who edits a trust rule, **When** anyone views the account history, **Then** the edit shows who made it and when.

---

### User Story 9 - Migrate an existing bot user (Priority: P3)

An administrator or folder owner chooses an existing bot user (for example `deploy-bot`) and *Import from user* into a folder. The helper creates a service account in that folder with a proposed scope based on the user's current permissions in that folder. The old user is left untouched, so the owner decides when to retire it.

**Why this priority**: It reduces migration effort for existing controllers, but new bots don't need it.

**Independent Test**: Import a user that has Build and Read on a folder. The new account exists in that folder with those permissions as its proposed scope. The old user is unchanged.

**Acceptance Scenarios**:

1. **Given** an existing user with Item/Read and Item/Build on `team-payments/`, **When** it is imported into `team-payments/`, **Then** the new account proposes those two permissions for that folder, and the owner can change them before saving.
2. **Given** a completed import, **When** the old user is checked, **Then** it is unchanged.

---

### Edge Cases

- **Identity provider keys can't be refreshed.** If the hourly key refresh fails, the last good keys remain in use. If the provider has never produced keys, exchanges from its issuer are refused with a reason that says so.
- **Unknown key identifier.** If an ID token names a key that is not in the cached set, Jenkins refreshes the keys once. If the key is still unknown, the exchange is refused.
- **Clock skew.** Expiry and not-before checks allow one minute of skew in either direction.
- **Same identity token used against a different account.** Presenting a valid identity token for account B succeeds only if B has a rule that matches it. Matching is per account, so one token cannot reach an account with no matching rule.
- **Repository renamed or transferred.** Rules naming the old repository stop matching. The history shows "repository did not match" for each new exchange, so the owner can see why.
- **Duplicate issuer registration.** Registering a second provider with the same issuer URL is refused.
- **Folder renamed or moved while it holds accounts.** Renaming or moving the folder is refused until its accounts are moved out or deleted, because account ids contain the folder name.
- **Limit to refers to a folder that is later deleted.** The tokens issued through that rule lose access to the deleted folder. The rule is shown with a warning on the account page.
- **Owner loses rights after creating an account.** The account keeps working. The former owner can no longer edit it, and a Jenkins administrator or current owner must do so.
- **Owner edits a scope they can't fully hold.** The save fails and lists the missing permissions per folder.
- **Credentials/View after the Credentials plugin is removed.** The permission is ignored and the scope editor no longer offers it.
- **Controller maximum lifetime lowered.** New exchanges are capped at the new maximum. Tokens already issued keep their expiry.
- **Static token past its expiry.** The token is refused. It is not deleted automatically, so its history stays visible.
- **Re-enabled account.** Exchanged tokens issued before the disable stay refused. A new exchange works.
- **Concurrent exchanges for one account with different rules.** Each rule has its own live token, so a PR-rule exchange never returns a token issued by a `main` rule.
- **Exchange history full.** Only the last 200 attempts are kept per account; older attempts are dropped.

## Requirements *(mandatory)*

### Functional Requirements

**Service accounts**

- **FR-001**: Folder owners MUST be able to create a service account inside a folder without a Jenkins administrator and without a security-realm user. Its id MUST be the folder's full name followed by `/` and the account name (for example `team-payments/deployer`). Names MUST be unique within a folder.
- **FR-002**: A service account MUST have no password and MUST NOT be able to sign in interactively. It MUST NOT appear among human users or in the sign-in realm.
- **FR-003**: Each service account MUST have a scope: an ordered list of grants, each naming a folder and a set of item permissions. The first grant MUST always be the account's own folder. Folder owners MUST be able to add further folders from a picker that lists every folder they can see.
- **FR-004**: The scope editor MUST offer only these permissions: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View (only when the Credentials plugin is installed). Global permissions MUST NOT be offered or granted to a service account.
- **FR-005**: Saving an account or scope MUST check each grant against the folder that grant names. The person saving MUST hold every permission in every grant, in that grant's folder. If any is missing, the save MUST fail and list each missing permission with its folder.
- **FR-006**: A folder owner MUST be able to disable, re-enable, and delete a service account. A disabled account MUST NOT exchange identity tokens and MUST have all its static tokens refused. Disabling MUST immediately refuse all tokens the account has already issued, and re-enabling MUST NOT revive them.
- **FR-007**: Removing a permission or folder from an account's scope MUST take effect on the next use of every token the account has issued. A token's effective access MUST be the intersection of its own scope and the account's current scope, and of its trust rule's Limit to if it has one.
- **FR-008**: Deleting a trust rule MUST immediately refuse every token that was issued through that rule.

**Static tokens**

- **FR-009**: Folder owners MUST be able to create a static token for an account with a name and an expiry of up to 90 days. The token value MUST be displayed once and MUST NOT be recoverable afterwards. Owners MUST be able to revoke a static token and see each token's last-used time.
- **FR-010**: Static tokens MUST work exactly like user API tokens today: HTTP Basic with the service-account id as user name, or `Authorization: Bearer <token>`.

**Identity providers (administrator)**

- **FR-011**: A Jenkins administrator MUST be able to register identity providers, each with a display name, an issuer URL, and a type (GitHub Actions or GitLab CI). The controller MUST offer one-click presets for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`), and MUST allow self-hosted GitLab and GitHub Enterprise Server issuers. No provider is registered by default.
- **FR-012**: Each provider's signing keys MUST be fetched when the provider is saved and refreshed every hour through the controller's configured HTTP proxy.
- **FR-013**: A Jenkins administrator MUST be able to set a controller-wide maximum token lifetime, default 12 hours, with a range of 15 minutes to 24 hours.

**Trust rules**

- **FR-014**: A folder owner MUST be able to add trust rules to an account. A rule MUST have a name and conditions on five normalized claims: Repository, Branch, Environment, Event, and Workflow. Each condition is an exact value or a glob (for example `release/*`). Empty conditions are ignored. A rule MUST set Repository.
- **FR-015**: A rule MUST apply to every registered provider the pipeline runs on, without a separate rule per platform. The rule editor MUST show, beside the Repository field, how that repository is written on each registered provider.
- **FR-016**: A pipeline run for a pull request or merge request MUST match only a rule whose Event condition explicitly names the pull request event. A rule that does not set Event MUST NOT match such a run, even when the run targets the rule's branch. For this purpose, a GitHub pull request run (including `pull_request_target`) and a GitLab merge request pipeline are both pull request events.
- **FR-017**: A rule MAY set Limit to: a subset of the account's scope (fewer permissions, fewer folders). Tokens issued through the rule MUST carry only that subset. Without Limit to, they carry the account's full scope. Saving a Limit to that exceeds the account's scope MUST fail.
- **FR-018**: A rule MUST set a token lifetime between 15 minutes and the controller maximum. The default is 1 hour.
- **FR-019**: Rules MUST be evaluated in the order they are listed. The first rule whose conditions all match is used. The order MUST be editable.

**Token exchange**

- **FR-020**: The controller MUST offer an exchange endpoint that accepts a JSON body with an account id and an identity token, and MUST NOT require a session or a crumb. The identity token is the credential.
- **FR-021**: The exchange MUST read the token's issuer, find the registered provider with that issuer URL, verify the signature with that provider's keys, check expiry and not-before (with the skew allowance in the edge cases), and check that the audience is the controller's root URL. Each failure MUST produce a distinct, human-readable reason in the response.
- **FR-022**: The exchange MUST evaluate the account's trust rules (FR-016 to FR-019). If none matches, the response MUST be status 403 with the reason "no matching rule".
- **FR-023**: The same identity token MUST be exchangeable more than once while it is valid.
- **FR-024**: To avoid minting hundreds of tokens for one run, the exchange MUST return an existing live token when all of these match: the same account, the same trust rule, and the same repository, branch and run as in the identity token, and the existing token has at least 10 minutes left. Otherwise it MUST mint a new token and make it the live token for that combination.
- **FR-025**: A successful exchange MUST return: the token, its expiry time, the account id, and the name of the matched rule.
- **FR-026**: An exchange for a disabled account MUST be refused with the reason "account disabled".

**Using tokens**

- **FR-027**: Exchanged tokens and static tokens MUST be accepted on every path that accepts user API tokens today, including the remote API, build triggers, and the command-line client over HTTP and WebSocket.
- **FR-028**: A token issued before a controller restart MUST remain valid after the restart for its full lifetime, as long as the account, rule and scope it depends on still exist and are enabled.
- **FR-029**: A request made with a service-account token MUST see and do only what its effective scope allows (FR-007). The controller's authorization matrix MUST NOT be consulted for service accounts, and administrators MUST NOT need to add service accounts to it. Every service account MUST have the Overall/Read permission so that the API root and command-line client work.
- **FR-030**: Builds started with a service-account token MUST follow the controller's existing build-authorization configuration, exactly as builds started by users do.
- **FR-031**: Builds started with a service-account token MUST record a cause that names the account. For exchanged tokens it MUST also record the provider, repository, branch, workflow and run from the identity token.

**Exchange history and rule tester**

- **FR-032**: Each account MUST keep an exchange history of its last 200 attempts. Each entry MUST record the time, provider, result, the matched rule or, on failure, one reason per rule that did not match, the normalized claims, and the raw claims from the identity token.
- **FR-033**: The exchange history MUST NOT store or display the identity token string, so that a folder member cannot replay it.
- **FR-034**: The Rule tester MUST accept either an identity token or the recorded claims of a history entry. For an identity token it MUST verify the token as an exchange does. For recorded claims it MUST evaluate the current rules against the recorded normalized claims, and it MUST label that result as not signature-checked. In both cases it MUST show which rule would match, and MUST NOT issue a token.

**Access to the service accounts area**

- **FR-035**: The Service accounts tab, account pages, exchange history and Rule tester MUST be visible to everyone who holds Item/Read on the folder.
- **FR-036**: Creating, editing, disabling, deleting, and managing trust rules and static tokens MUST require Item/Configure on the folder. Jenkins administrators MUST be able to do these in every folder.
- **FR-037**: Folder members MUST NOT be able to change anything on the Service accounts tab.

**Auditing**

- **FR-038**: Every change an owner makes to an account, rule, or static token MUST be recorded in the account's history with who made it and when, and MUST be written to the controller log at INFO level.
- **FR-039**: Failed exchanges MUST be logged with the reason, at FINE level.

**Configuration and migration**

- **FR-040**: Identity providers and service accounts (with their scopes and rules) MUST be configurable declaratively, in the same way as the controller's other configuration.
- **FR-041**: An administrator or folder owner MUST be able to create a service account from an existing user (*Import from user*). The helper MUST propose a scope from the user's current permissions in the chosen folder and MUST leave the original user unchanged.

### Key Entities

- **Service account**: A non-human identity owned by one folder. It has an id (folder path and name), an enabled or disabled state, a scope, trust rules, static tokens, and an exchange history. It has no password.
- **Scope grant**: One folder in an account's scope together with the item permissions the account holds there. The first grant is always the account's own folder.
- **Static token**: A named, hashed credential for an account with an expiry of up to 90 days, a revoked state, and a last-used time.
- **Identity provider**: A registered issuer of identity tokens (GitHub Actions or GitLab CI) with an issuer URL, a display name, and cached signing keys.
- **Trust rule**: A named set of conditions on normalized claims, an optional Limit to subset of the scope, and a token lifetime. Rules are ordered within an account.
- **Normalized claims**: The five values (Repository, Branch, Environment, Event, Workflow) derived from a provider's identity token and used by trust rules.
- **Exchanged token**: A short-lived token issued for one account through one rule, with the effective scope, the rule, and the provenance of the run that obtained it.
- **Exchange attempt**: One history entry: time, provider, result, matched rule or per-rule reasons, normalized and raw claims. It does not hold the identity token.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner with no administrator help creates a service account with a narrow scope and a working static token in under 5 minutes, in a usability session with design partners.
- **SC-002**: The median time to get a new bot account falls from 3.5 working days to under 1 hour, measured over the first 90 days after release.
- **SC-003**: In a scope-boundary test suite, 100% of requests made with a service-account token are refused for any folder or permission outside the token's effective scope, and 100% of requests within scope succeed.
- **SC-004**: After an account is disabled or a rule deleted, 100% of its outstanding tokens are refused on their next use, with no waiting for expiry.
- **SC-005**: In the pull-request test suite, 0 pull request runs obtain a token from a rule that does not explicitly name the pull request event.
- **SC-006**: 256 exchanges for one account within one minute all succeed, and the p95 exchange time is under 150 ms with warm provider keys.
- **SC-007**: A 12-hour token issued before a controller restart is accepted after the restart in 100% of test runs.
- **SC-008**: In a usability session, 90% of folder members diagnose a `no matching rule` failure from the history and the Rule tester in under 2 minutes, without asking an administrator.
- **SC-009**: 100% of builds started by a service account show the account, and keyless builds also show provider, repository, branch and run.
- **SC-010**: Design-partner pipelines on GitHub Actions and GitLab CI can run deploys with no static Jenkins token stored in CI secrets.
- **SC-011**: Hot-path token checks cause no writes to account records. This is verified by a test that counts writes over 4,000 API calls per minute of automation traffic.

## Assumptions

The PRD leaves some decisions open or contradicts itself. Each decision below was made without stakeholder input and should be reviewed before the design review.

- **Feature directory and naming**: The directory is `specs/001-service-accounts-keyless` (sequential numbering, no existing specs). The user-facing term is "service account", as in the PRD. The PRD's open question on naming is resolved in its favour, because the PRD's own text uses it throughout.
- **Open questions resolved**: (a) The folder tab shows "last used" only in the first release, with no usage sparkline. (b) Bitbucket Pipelines is out of scope for the first release. (c) The migration helper does not disable the old user, because the PRD says it is left untouched.
- **Grant permission check (FR-005)**: The PRD's rule ("holds, in the account's folder, every permission in the scope") would make shared-folder grants impossible for anyone who is not an owner of that shared folder. Each grant is therefore checked against its own folder, which keeps least privilege and enables S2.
- **Pull request isolation (FR-016)**: The PRD maps a pull request run's Branch claim to its base branch. Without a further rule, a `main` rule would match PR runs into `main`, which contradicts G4. Rules that do not name the pull request event therefore never match pull request runs. GitHub `pull_request_target` is treated as a pull request event, because it runs with access to the target repository's secrets.
- **Revocation of issued tokens (FR-006 to FR-008)**: The PRD's self-contained token carries its scope and would otherwise stay valid for up to 12 hours after a disable, scope cut, or rule deletion, which contradicts G5. Tokens are therefore checked on each use against the account's current state, and the state is held in memory so no account record is read or written on the hot path. Re-enabling does not revive tokens issued before the disable.
- **Reuse of live exchanged tokens (FR-024)**: The PRD's single live token per account could return a token from one rule (for example a 30-minute PR rule with narrow Limit to) to a request for another rule. The live token is therefore keyed by account, rule, repository, branch and run. Matrix jobs from one run still share a token (S6). A later run gets its own token, so its build attribution is correct (G6).
- **Identity token not stored (FR-033)**: The PRD asks for the ID token as received in the history. Anyone with Item/Read could then replay it against the exchange endpoint within its validity window, which would let a member obtain a token for an account whose scope they do not hold. The history therefore keeps claims only. The Rule tester can re-evaluate recorded claims (FR-034), which covers the re-test workflow in S7 without exposing the token.
- **Folder rename or move (edge case)**: Account ids contain the folder name, so a rename or move is refused while the folder holds accounts. This avoids silently changing ids that pipelines and tokens rely on.
- **Clock skew**: One minute of allowance on expiry and not-before checks.
- **Token lifetimes**: A rule's lifetime defaults to 1 hour (FR-018). The PRD's "default 12 hours" refers to the controller-wide maximum (FR-013), which is also the shipped maximum. Lowering the controller maximum affects new exchanges only.
- **Overall/Read**: Every service account implicitly holds Overall/Read so that the API root and command-line client work. No other global permission is granted (FR-029).
- **Audience**: The identity token's audience must be exactly the controller's configured root URL (FR-021). A controller without a configured root URL refuses all exchanges, with a reason that says so.
- **Exchange endpoint**: It is unauthenticated by design, because the identity token is the credential. Refusals are visible in the logs and metrics (FR-039). No separate rate limit is added in the first release.
- **Credentials/View**: Offered only when the Credentials plugin is installed (FR-004). Where it is not, the permission is ignored.
- **Rollout**: The feature is delivered behind a feature flag in the first milestone and enabled in the weekly release. It is not part of the LTS baseline until the design-partner rollout succeeds. Rollout timing is a planning concern and is not restated here.
- **Users and existing bots**: Human users, the security realm, and the authorization strategy are unchanged. Existing bot users keep working as they do today.
- **Dependencies**: Jenkins controller with a configured root URL and HTTP proxy, the Credentials plugin (optional), and GitHub Actions and GitLab CI issuing identity tokens with the claims listed in the PRD.
