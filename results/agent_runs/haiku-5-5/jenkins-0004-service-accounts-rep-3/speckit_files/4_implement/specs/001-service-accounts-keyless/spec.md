# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless` (no branch created by this step; the git hook did not run)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Service Accounts & Keyless Pipeline Access (PRD v1.3): folder-owned service accounts for bots and scripts with least-privilege scoped tokens, plus keyless access for GitHub Actions and GitLab CI pipelines using their platform-issued OIDC ID tokens."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Folder owner creates a scoped bot account (Priority: P1)

A folder owner (for example, a team lead for `team-payments/`) creates a service account inside their folder without asking a Jenkins administrator. They choose exactly which item permissions the account has in that folder and save. The account appears in the folder as `team-payments/deployer`. They then create a static token for it that a cron job or script can use, with a chosen name and expiry.

**Why this priority**: This is the foundation. Without owned, scoped accounts there is nothing to trust, grant to, or debug. It alone removes the admin-ticket bottleneck (median 3.5 working days today) and the over-powered shared bot account.

**Independent Test**: As a folder owner with no administrator rights, create an account with Item/Read, Item/Build and Item/Cancel in a folder, create a static token, and confirm that the token can start a build in that folder but cannot configure a job, create a job, or see any other folder.

**Acceptance Scenarios**:

1. **Given** a user who holds Item/Configure on `team-payments/`, **When** they create an account named `deployer` with Item/Read, Item/Build and Item/Cancel, **Then** the account `team-payments/deployer` exists, has no password, and does not appear among human users or in the security realm.
2. **Given** the account `team-payments/deployer` with a static token, **When** a script calls the Jenkins API with that token to start a job in `team-payments/`, **Then** the job starts.
3. **Given** the same token, **When** the script tries to configure a job in `team-payments/` or read any job outside the account's scope, **Then** the request is refused with an authorization error.
4. **Given** a user who holds only Item/Read on `team-payments/`, **When** they try to create or edit a service account there, **Then** the action is refused.
5. **Given** a folder owner, **When** they try to save an account whose scope includes a permission they do not hold in one of the granted folders, **Then** saving fails and the message lists each permission they lack.

---

### User Story 2 - Pipeline obtains a short-lived token with its own identity (Priority: P1)

A GitHub Actions workflow (or GitLab CI job) that needs to call Jenkins requests its platform-issued OIDC identity token, presents it, and receives a short-lived Jenkins token for one service account. No Jenkins secret is stored in CI. A folder owner has written a trust rule on the account that says which repository, branch, environment, event and workflow may use it. The pipeline then calls Jenkins with `Authorization: Bearer <token>`.

**Why this priority**: This is the keyless goal (G3) and the main reason partners asked for the feature. It is the second half of the MVP alongside User Story 1.

**Independent Test**: Configure a GitHub Actions provider and a trust rule for `brightline/payments-api` on branch `main`. Run a workflow from `main`, exchange its ID token, and start a deploy job with the returned token. Then run the same workflow from another branch and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** a registered GitHub Actions provider and an account with a rule for repository `brightline/payments-api` and branch `main`, **When** a workflow running on `main` presents a valid, unexpired ID token addressed to this controller, **Then** Jenkins returns a token, its expiry time, the account id and the name of the matched rule.
2. **Given** the same account, **When** a workflow from `feature/x` presents its valid ID token, **Then** Jenkins refuses with a "no matching rule" reason.
3. **Given** a rule for repository `kestrel/ledger` and branch `main` and both a GitHub Actions provider and a GitLab CI provider registered, **When** a GitHub run and a GitLab run of that repository on `main` each present valid ID tokens, **Then** both receive tokens from the same rule.
4. **Given** a GitLab CI job from a merge request, **When** it presents its ID token, **Then** its event is read as a pull request and is matched only by rules whose Event is `pull_request` (or no Event condition).
5. **Given** a pipeline retries the exchange with the same, still-valid ID token (for example, after a network error or a re-run of a failed step), **When** the exchange is repeated, **Then** it succeeds.
6. **Given** a valid ID token whose audience is not this controller's root URL, **When** it is presented, **Then** the exchange is refused and the reason names the audience mismatch.

---

### User Story 3 - Narrow rule for pull requests and shared-folder access (Priority: P2)

A folder owner needs a bot that can reach a folder owned by another team (for example, a shared `platform/shared-deploy` folder), and a narrower rule for pull requests. They add the shared folder to the account's scope and pick its permissions. They add a second rule with Event `pull_request`, the same repository, and a *Limit to* that narrows the tokens it issues to only the PR-check folder, with a 30-minute lifetime. PR pipelines can then run PR checks and nothing else.

**Why this priority**: Shared folders are the norm (9 of 11 design partners), and PR-specific rules are the main protection against PR code deploying (G4). Both are needed before rollout but depend on User Stories 1 and 2.

**Independent Test**: Give an account Item/Read and Item/Build on its own folder and on a second folder. Create a `main` rule and a `pull_request` rule with a *Limit to* covering only one folder. Exchange a pull-request ID token and confirm that its token can start jobs in the limited folder only and expires in 30 minutes. Exchange a `main` ID token and confirm it has the full scope.

**Acceptance Scenarios**:

1. **Given** an account whose scope includes `platform/shared-deploy` with Item/Build, **When** a request authenticated by the account starts a job in `platform/shared-deploy/k8s-rollout`, **Then** the job starts.
2. **Given** a `pull_request` rule with a *Limit to* covering only `team-payments/pr-checks`, **When** a pull-request pipeline exchanges its ID token, **Then** the returned token can start jobs in `team-payments/pr-checks` and cannot act on any other folder, even though the account itself could.
3. **Given** that pull-request rule and a `main` rule for the same repository, **When** a pull-request ID token is exchanged within 10 minutes of a `main` exchange, **Then** the pull-request token is still limited to the narrow scope and is not the broader `main` token.
4. **Given** a rule with a *Limit to* that includes a permission the account does not hold, **When** the folder owner saves the rule, **Then** saving is refused.

---

### User Story 4 - Debug a failing exchange without an administrator (Priority: P2)

A pipeline gets `403 no matching rule`. A team member (someone with Item/Read on the folder) opens the account's **Service accounts** page, finds the failed attempt in its exchange history, and sees the time, the provider, the normalized claims Jenkins received, and the reason each rule did not match. A folder owner can see the raw ID token and paste it into the **Rule tester**, which shows which rule would match without issuing a token. The owner edits the rule and re-tests until it matches.

**Why this priority**: Support data shows debugging failed exchanges is a top pain point (G7), and it is needed before any partner runs keyless in production. It depends on exchanges existing.

**Independent Test**: Make an exchange fail with a rule mismatch. As a member, confirm the history entry shows the failure and each rule's reason. As a folder owner, copy the raw ID token into the rule tester, change the rule, and confirm the tester reports the new match.

**Acceptance Scenarios**:

1. **Given** a failed exchange, **When** a folder member opens the account's exchange history, **Then** they see the time, provider, result, normalized claims, and for each rule the condition that did not match.
2. **Given** a failed exchange, **When** a folder owner opens its history entry, **Then** they can view the raw ID token as received and copy it.
3. **Given** a folder member opens the history, **When** they look at a failed entry, **Then** the raw ID token is not displayed to them (see Assumption A7).
4. **Given** a folder owner pastes a valid ID token into the Rule tester, **When** they run it, **Then** the tester reports the rule that would match, or the reason no rule matches, and no token is issued and no history entry changes its outcome.
5. **Given** a folder member, **When** they paste an ID token into the Rule tester, **Then** the tester works for them too, and the result is the same as for an owner.

---

### User Story 5 - Turn a bot off immediately (Priority: P2)

A folder owner retires an integration (for example, `team-payments/jira-sync`) and clicks *Disable*. From that moment, the account's static tokens are rejected and its ID tokens are refused. Removing a permission from its scope or deleting a trust rule takes effect at once for tokens already issued.

**Why this priority**: Support data shows 38 token-leak tickets and a 6-day median rotation time. A single control to stop a bot is a core security outcome (G5).

**Independent Test**: With a live static token and a live exchanged token, disable the account and confirm both are refused within seconds. Re-enable it and confirm they are accepted again if still valid.

**Acceptance Scenarios**:

1. **Given** an account with a live static token, **When** the folder owner disables it, **Then** the next API request with that token is refused.
2. **Given** an account with a live exchanged token, **When** the account is disabled, **Then** the next request with that token is refused, and new ID token exchanges for the account are refused.
3. **Given** an exchanged token minted from a rule, **When** the rule is deleted, **Then** the next request with that token is refused.
4. **Given** a permission is removed from the account's scope, **When** a token issued earlier from that account is used for that permission, **Then** the request is refused.
5. **Given** a disabled account, **When** it is re-enabled, **Then** its static tokens and exchanges work again without being recreated.

---

### User Story 6 - Long-running and high-fan-out pipelines (Priority: P3)

A release pipeline runs for seven hours. It exchanges once at the start for a token with a 12-hour lifetime. The controller is restarted for a plugin update at hour 3, and the pipeline keeps working. Separately, a release workflow fans out to 256 matrix jobs, each calling Jenkins, and all of them exchange successfully within one minute without minting hundreds of tokens.

**Why this priority**: Important for the design partners' production rollout in April, but the pipeline works without it at small scale.

**Independent Test**: Exchange once, restart the controller, and keep using the token. Separately, run 256 concurrent exchanges for the same account and rule within one minute and confirm all succeed and that the account has at most a few live exchanged tokens.

**Acceptance Scenarios**:

1. **Given** a token with 12 hours of life, **When** the controller restarts at hour 3, **Then** the token is still accepted afterwards.
2. **Given** 256 exchanges for the same account and rule within one minute, **When** they are made, **Then** all succeed and they reuse one live token while it has at least 10 minutes left.
3. **Given** a live token with less than 10 minutes left, **When** an exchange arrives, **Then** a new token is issued and becomes the one reused from then on.

---

### User Story 7 - Import an existing bot user (Priority: P3)

An administrator-created bot user (for example, `deploy-bot`) is migrated. A folder owner chooses *Import from user*, picks a target folder, and gets a proposed scope based on the user's current permissions in that folder. They review and save a new service account. The old user is left unchanged.

**Why this priority**: Eases migration for existing controllers, but new accounts can be created without it.

**Independent Test**: Import a user that holds Item/Read and Item/Build in a folder. Confirm the proposed scope matches those permissions, the new account is created, and the original user still exists unchanged and still works.

**Acceptance Scenarios**:

1. **Given** a user with Item/Read and Item/Build on `team-payments/`, **When** a folder owner imports it into `team-payments/`, **Then** the proposed scope contains exactly those permissions for that folder.
2. **Given** an import is saved, **When** the owner checks the old user, **Then** the old user's permissions, token and password are unchanged.

---

### Edge Cases

- **Expired, not-yet-valid, or wrong-audience ID token**: refused, with the specific reason recorded in history.
- **Unknown issuer**: refused with "no provider registered for this issuer"; nothing is fetched from the unknown issuer.
- **Signing key rotation**: a token with an unknown key identifier triggers one key refresh. If the key is still unknown, the exchange is refused.
- **Provider keys cannot be refreshed** (outage or proxy failure): exchanges keep working with the last successfully fetched keys. If the provider has never been fetched, its exchanges are refused with a clear reason.
- **Missing claim**: a rule condition on a claim the token does not carry does not match; it does not match by default. An empty condition is ignored.
- **Glob conditions**: `release/*` matches `release/1.2` but not `main`. Matching is case-sensitive for branches and case-insensitive for repository names (see A10).
- **Pull request targeting `main`**: on GitHub the branch used for matching is the target branch (`base_ref`), so a PR into `main` matches a `main` rule only if its Event condition also allows `pull_request`.
- **Rule lifetime above the controller's current maximum**: the token lifetime is clamped to the current maximum at issuance (see A11).
- **Account deleted**: its static tokens and exchanged tokens stop working immediately.
- **Folder renamed or deleted**: a scope entry pointing at a folder that no longer exists grants nothing. The account shows a warning to its owners. Accounts whose own folder is renamed keep working under their new id only if the owner updates them; until then the old id is refused.
- **Provider removed**: exchanges from that issuer stop, and tokens issued from that provider are refused (see A14).
- **Controller maximum lowered below an existing token's lifetime**: already-issued tokens keep their expiry only if within the new maximum; otherwise they are refused at the next use.
- **Concurrent exchanges that race to mint**: at most one new token is issued per account and rule for a given identity while a reusable token exists; the others receive that token.
- **Limit to broader than scope after the scope is narrowed**: the effective token scope is the intersection of the rule's *Limit to* and the account's current scope, evaluated at each request.
- **Human user with the same name as a service account**: service account ids always include a folder path, so they cannot collide with usernames created outside folders. Creating a human user with a conflicting id is refused.

## Requirements *(mandatory)*

### Functional Requirements

**Service accounts**

- **FR-001**: Folder owners MUST be able to create a service account inside a folder they can configure. The account's id is the folder's full name plus the account name (for example, `team-payments/deployer`); names are unique within a folder.
- **FR-002**: A service account MUST have no password, MUST NOT be able to sign in to the web interface, and MUST NOT appear in the security realm or in the list of human users.
- **FR-003**: A service account MUST have a scope: an ordered list of grants, each naming a folder and a set of permissions. The first grant MUST always be the account's own folder.
- **FR-004**: Folder owners MUST be able to add grants for other folders they can see, using a folder picker, and set the permissions for each.
- **FR-005**: The scope editor MUST offer only item permissions and the credentials view permission (when the credentials feature is installed): Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts and Credentials/View. Global permissions MUST NOT be offered.
- **FR-006**: Saving an account or a rule MUST fail, listing each permission, if the person saving does not hold that permission in every folder named in the scope or the rule's *Limit to*.
- **FR-007**: Folder owners MUST be able to disable and re-enable a service account, and to delete it. A disabled account MUST NOT be able to exchange ID tokens, and its static and exchanged tokens MUST be refused.
- **FR-008**: Deleting a service account MUST revoke all of its static tokens and all of its exchanged tokens.

**Static tokens**

- **FR-009**: Folder owners MUST be able to create static tokens for a service account with a name and an expiry of 1 to 90 days. The token value MUST be shown once, at creation.
- **FR-010**: Folder owners MUST be able to view and revoke a service account's static tokens, and to see when each was last used.
- **FR-011**: Static tokens MUST be accepted wherever a user's API token is accepted today: HTTP Basic with the service-account id as the user name, or as a bearer token.

**Identity providers (administrator)**

- **FR-012**: Jenkins administrators MUST be able to register, edit and remove workload identity providers. Each provider has a display name, an issuer URL, and a type of GitHub Actions or GitLab CI.
- **FR-013**: The administrator interface MUST offer one-click presets for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`), and MUST allow self-hosted GitLab and GitHub Enterprise Server issuers.
- **FR-014**: Jenkins MUST fetch each provider's signing keys when the provider is saved and refresh them at least once an hour, through the controller's configured HTTP proxy.
- **FR-015**: With no provider registered, the feature MUST still work for static tokens, and no exchange MUST succeed.

**Trust rules**

- **FR-016**: Folder owners MUST be able to add, edit, reorder and delete trust rules on a service account. A rule MUST set a repository. Each of repository, branch, environment, event and workflow MAY be set; an empty condition is ignored.
- **FR-017**: Each condition MUST be either an exact value or a pattern with `*` (for example, `release/*`).
- **FR-018**: A rule's event condition MUST accept `pull_request` and the other event names used by each platform. Pipelines for pull requests or merge requests MUST be matched only by rules whose event condition is `pull_request` or that name no event (see A9).
- **FR-019**: The rule editor MUST show, next to the repository field, how the repository is written on each registered provider, so a single rule can match both GitHub and GitLab.
- **FR-020**: A rule MAY set *Limit to*: a subset of the account's scope (fewer folders or fewer permissions). Tokens issued by that rule MUST carry only the *Limit to* scope.
- **FR-021**: A rule MUST set a token lifetime between 15 minutes and the controller's maximum. The default is 1 hour.
- **FR-022**: Jenkins administrators MUST be able to set the controller-wide maximum token lifetime, from 15 minutes to 24 hours, with a default of 12 hours.

**Token exchange**

- **FR-023**: Jenkins MUST provide an exchange that accepts a service-account id and an ID token and returns, on success, a token, its expiry time, the account id and the matched rule name. The exchange MUST NOT require a web session or a security token from the caller.
- **FR-024**: The exchange MUST accept an ID token only if its issuer matches a registered provider, its signature verifies against that provider's keys, its expiry and not-before times are valid, and its audience is this controller's root URL.
- **FR-025**: The exchange MUST evaluate the account's rules in order and use the first rule whose conditions all match the normalized claims. If none matches, it MUST refuse with the reason "no matching rule".
- **FR-026**: Normalized claims MUST be derived from each provider type as follows:
  - Repository: GitHub `repository`; GitLab `project_path`.
  - Branch: GitHub `base_ref` when set, otherwise `ref` without `refs/heads/`; GitLab `ref` when the ref type is branch.
  - Environment: `environment` on both.
  - Event: GitHub `event_name`; GitLab `pipeline_source`, with `merge_request_event` read as `pull_request`.
  - Workflow: the workflow file path, from GitHub `workflow_ref` or GitLab `ci_config_ref_uri`.
- **FR-027**: The same ID token MUST be exchangeable more than once while it is valid.
- **FR-028**: While a token issued for the same account, rule and identity claims has at least 10 minutes of life left, the exchange MUST return that token instead of minting a new one (see A5).
- **FR-029**: Every successful and failed exchange MUST be recorded in the account's exchange history (FR-036).
- **FR-030**: Failed exchanges MUST be refused with a reason a person can act on, distinguishing at least: unknown issuer, bad signature, expired, not yet valid, wrong audience, disabled account, unknown account, and no matching rule.

**Using tokens**

- **FR-031**: Exchanged tokens and static tokens MUST be accepted on every path that accepts a user's API token today, including remote API calls, build triggers, and the command-line interface over HTTP and WebSocket.
- **FR-032**: Every request authenticated by a service-account token MUST see and act only within the token's effective scope (see A6). Such a request MUST NOT be given any permission the account has not been granted, including global permissions.
- **FR-033**: The effective scope of an exchanged token MUST be the intersection of the scope it was issued with and the account's current scope, evaluated on each use. Removing a permission from an account MUST therefore take effect for tokens issued before the change.
- **FR-034**: An exchanged token MUST be refused on use if its rule has been deleted, its provider has been removed, or its account is disabled or deleted.
- **FR-035**: A build started with a service-account token MUST record the account id and, for exchanged tokens, the provider, repository, branch, workflow and run id from the ID token.

**Exchange history & rule tester**

- **FR-036**: Each service account MUST keep an exchange history of its last 200 exchange attempts, showing the time, provider, result, matched rule or, on failure, the reason each rule did not match, and the normalized and raw claims.
- **FR-037**: Folder members (Item/Read) MUST be able to see the account's history, its scope, its rules, and the reason for each failure. They MUST NOT see raw ID tokens (see A7).
- **FR-038**: Folder owners MUST be able to view the raw ID token of each history entry and copy it.
- **FR-039**: A Rule tester MUST be available on each service account's page. Given an ID token, it MUST verify the token as FR-024 requires and report which rule would match, or why none does. It MUST NOT issue a token or add an entry that changes a token's status.
- **FR-040**: The service accounts list, account pages, history and rule tester MUST be visible to anyone who can read the folder. Only folder owners MUST be able to create, edit, disable, delete or revoke accounts, rules and tokens.
- **FR-041**: The folder MUST have a Service accounts tab that lists its accounts, scope summaries, rules, and last-used time.

**Audit & administration**

- **FR-042**: Changes made by folder owners to accounts, rules and tokens (who, what and when) MUST be recorded in the account's history and written to the controller log at information level.
- **FR-043**: Administrators MUST be able to see every service account in every folder from one page.
- **FR-044**: An administrator-facing import MUST create a service account in a chosen folder from an existing user, proposing a scope equal to that user's permissions in that folder. The original user MUST be left unchanged.
- **FR-045**: The feature MUST expose counts of token exchanges (by provider and result), of active service accounts, and of token authentications (by static or exchanged).

**Configuration**

- **FR-046**: Administrators MUST be able to configure providers and service accounts through the controller's configuration-as-code mechanism (JCasC), in the same way as other global settings.

### Key Entities

- **Service account**: a non-person identity with an id made of its folder and name, a disabled flag, a scope, a list of trust rules, a set of static tokens, and a creator and creation time. It has no password.
- **Scope grant**: a folder plus a set of permissions. A scope is an ordered list of grants; the first is the account's own folder.
- **Trust rule**: a name, conditions (repository, branch, environment, event, workflow), an optional *Limit to* (a subset of the scope), and a token lifetime.
- **Static token**: a named credential for one service account, with an expiry of up to 90 days, a hashed value, and usage statistics.
- **Workload identity provider**: an accepted token issuer with a display name, an issuer address, a type (GitHub Actions or GitLab CI) and cached signing keys.
- **Exchanged token**: a short-lived credential issued for one service account through one rule, carrying the scope, the rule name, the provider, the repository, branch, workflow and run, and an expiry.
- **Exchange history entry**: one exchange attempt, with its time, provider, result, matched rule or failure reasons, normalized and raw claims, and the ID token as received.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner with no administrator rights creates a scoped service account and a static token in under 5 minutes, compared with a median of 3.5 working days through an administrator ticket today.
- **SC-002**: In acceptance testing, 100% of attempts by a service-account token to act outside its granted folders and permissions are refused.
- **SC-003**: A keyless pipeline with a matching trust rule obtains a token in under 150 milliseconds at the 95th percentile, with signing keys already loaded.
- **SC-004**: All 256 exchanges for one account and rule made within one minute succeed, and the account holds no more than one live exchanged token per rule and identity at any time.
- **SC-005**: After an administrator disables an account, or a folder owner deletes a rule or removes a permission, the next use of the affected token is refused within 5 seconds, in 100% of test cases.
- **SC-006**: A pipeline that exchanges for a 12-hour token keeps working through a controller restart at hour 3, with no failed calls caused by the restart.
- **SC-007**: In a usability test, folder members identify the cause of each of five deliberately broken exchanges (no matching rule, wrong audience, expired token, unknown issuer, disabled account) from the history alone, without asking an administrator, in at least 4 of 5 cases.
- **SC-008**: In acceptance testing, a pull-request run is never given a token from a rule written for another event, in 100% of test cases, including when a `main` exchange happened a few minutes earlier.
- **SC-009**: 100% of builds started by a service account show the account id, and keyless builds also show the provider, repository, branch and run id.
- **SC-010**: One rule per repository is enough for mirrored repositories, so a team with the same repository on two platforms needs no more than one rule to serve both.

## Assumptions

The PRD's open questions and every point where the PRD was silent, or where its requirements conflict, are settled here. Each decision is a default that the product owner can change.

- **A1 — Term**: the user-facing term is "service account", as used throughout the PRD. The "robot account" alternative (open question 3) is not adopted. The naming decision can be revisited before the freeze.
- **A2 — Usage display**: the folder tab shows "last used" per account, not a per-account usage sparkline (open question 1). Usage detail comes from the exchange history and token statistics.
- **A3 — Providers**: only GitHub Actions and GitLab CI are supported in this release. Bitbucket Pipelines is out of scope (open question 2).
- **A4 — Migration**: the import helper copies permissions into a new account and never changes or disables the original user. Offering to disable the original after import is not in this release (open question 4). The original user stays as it is until an owner removes it by hand.
- **A5 — Token reuse keyed by rule and identity (conflicts with FR-18 as written)**: the PRD asks for one live exchanged token per account. A single token per account would let a pull-request exchange receive a broader token minted for a `main` rule, which breaks G4. So reuse is keyed by account, rule, provider, repository, branch, environment, event and workflow. Run id is not part of the key, so matrix jobs of one run still share a token.
- **A6 — Scope and rule changes apply to live tokens (conflicts with G5 as written)**: the PRD's self-contained tokens carry their scope and would keep it until expiry (up to 12 hours), so removing a permission would not take effect. The spec therefore evaluates the account's current scope on every use (FR-033), and checks the rule, provider and account state on every use (FR-034). This keeps checks off the configuration files, so the hot path stays fast (§6 of the PRD).
- **A7 — Raw ID tokens visible to owners only (deviates from FR-23 and S7)**: the PRD lets every folder member see raw ID tokens in the history. A raw ID token can be replayed to the exchange until it expires, so a member could turn one into a token with the bot's scope, which is more than the member can do. Members see the claims and the reason for each failure, which is what debugging needs. Owners see and can copy the raw token. This is flagged for review by the Security & Identity team (see Notes).
- **A8 — Saver checks every granted folder**: the PRD says the saver must hold the scope's permissions "in the account's folder". This spec applies the check to every folder named in the scope and in every *Limit to*, so a team cannot give a bot access to a shared folder it does not hold.
- **A9 — Pull-request matching**: pipelines for pull requests or merge requests are matched only by rules whose event is `pull_request`, or by rules that name no event. A rule with an event of `push` or another name does not serve them. Branch matching for PRs uses the target branch (`base_ref`), as the PRD describes.
- **A10 — Matching case**: repository names match case-insensitively, because GitHub and GitLab display names with different capitalization. Branch and workflow names match case-sensitively.
- **A11 — Lifetime clamping**: a rule's lifetime is limited to the controller's current maximum at the time a token is issued, and the default is 1 hour (FR-021).
- **A12 — Static token default expiry**: static tokens default to 30 days when created, and are limited to 1–90 days (FR-009).
- **A13 — Global permissions for service accounts**: a service account always receives the read permission on the controller root, so that the API root and the command-line interface work. No other global permission is available. This matches the PRD's "Overall/Read is granted" note.
- **A14 — Provider removal**: removing a provider stops exchanges from its issuer and refuses tokens issued through it on their next use. This is safer than letting such tokens run to expiry.
- **A15 — Disabled provider keys**: when a provider's keys cannot be refreshed, the last good keys are kept, so an outage at the identity provider does not break working pipelines. A key that was never fetched is treated as unavailable.
- **A16 — Default rollout**: the feature is enabled in the release, with no providers registered until an administrator adds one. Presets make this one click.
- **A17 — Existing behavior**: human users, the security realm, and the authorization strategy for human users are unchanged (PRD non-goal). Builds started by a service account follow the controller's existing build-authorization setting, as for users.
- **A18 — Exchange interface**: the exchange is an unauthenticated request whose ID token is its credential. It accepts only the fields described in FR-023, and the exact request path and format are left to the plan.
- **A19 — Milestones**: the PRD's feature-flag and milestone dates are delivery details for the plan and tasks. They are not requirements of this specification.

## Notes for Reviewers

- **Security review needed for A7 and A6**: A7 limits the raw ID token to owners, and A6 is a change to the PRD's token design. Both should be reviewed by the Security & Identity team (Pieter van Damme) before the plan is approved.
- **Open PRD items**: the design-partner review notes (1 Dec 2026) were not available to this step. Decisions A1–A4 should be checked against them.
