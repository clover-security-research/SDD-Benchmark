# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless-access`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document 'PRD — Service Accounts & Keyless Pipeline Access' (v1.3, approved for build): folder-owned service accounts for bots and scripts, with tokens limited to a team-chosen scope, and keyless access for GitHub Actions and GitLab CI pipelines that exchange their platform-issued OIDC ID token for a short-lived Jenkins token instead of keeping a long-lived API token in a CI secret."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a narrowly scoped deploy bot without an admin ticket (Priority: P1)

A folder owner (someone who can configure a folder, for example Dana, platform lead for `team-payments/`) opens the folder's **Service accounts** tab, creates an account named `deployer`, and picks the permissions it has in the folder (Item/Read, Item/Build, Item/Cancel). The account appears as `team-payments/deployer`. Dana creates a static token for it with a name and an expiry of up to 90 days, copies the value (shown once), and a cron job uses it to start the folder's deploy jobs. The token cannot do anything the account's scope does not list. No security-realm user is created and no administrator is involved.

**Why this priority**: This is the core value (goals G1 and G2): bots that are not people, created self-service, with least-privilege tokens. Every other story builds on service accounts and scopes existing.

**Independent Test**: On a controller with folder-level authorization, a user with Item/Configure on a folder (and no administrator rights) creates an account and a static token, then uses the token over the remote API and the CLI. The token can start a job in the folder and cannot read, configure or start anything outside the scope.

**Acceptance Scenarios**:

1. **Given** Dana has Item/Configure on `team-payments`, **When** she creates `deployer` with Item/Read, Item/Build and Item/Cancel, **Then** the account `team-payments/deployer` is listed on the folder's Service accounts tab with that scope, and it does not appear as a security-realm user or in the authorization matrix.
2. **Given** a static token for `team-payments/deployer`, **When** a script starts `team-payments/deploy-prod` with it (HTTP Basic with the account id as user name, or as a bearer token), **Then** the build starts and is attributed to `team-payments/deployer`.
3. **Given** the same token, **When** the script tries to change the configuration of `team-payments/deploy-prod`, read a job outside the scope, or call an administrative page, **Then** the request is denied, and items outside the scope are not visible at all (not listed by the API, "not found" when addressed directly).
4. **Given** Dana tries to save an account whose scope includes a permission she does not herself hold in a granted folder, **When** she saves, **Then** the save is refused with the list of the permissions she lacks, per folder.
5. **Given** a static token was created, **When** anyone later views the account, **Then** only the token's name, creation date, expiry and last use are shown, never its value.
6. **Given** a user who only has Item/Read on the folder, **When** they try to create, edit, disable or delete an account or token, **Then** the action is not offered and direct attempts are refused.

---

### User Story 2 - Reach a shared folder owned by another team (Priority: P1)

`team-payments/deployer` must also start `platform/shared-deploy/k8s-rollout`, owned by the platform team. In the scope editor Dana clicks *Add folder*, picks `platform/shared-deploy`, and ticks Item/Read and Item/Build, which she holds there herself.

**Why this priority**: 9 of 11 design partners have a shared deploy/tools folder that every team triggers; without multi-folder scopes most bots cannot be migrated.

**Independent Test**: Give a user Item/Configure on `team-payments` and Item/Read + Item/Build on `platform/shared-deploy`; add a grant for the shared folder; the account's token can start `k8s-rollout` but cannot configure it.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Read and Item/Build on `platform/shared-deploy`, **When** she adds that folder with those permissions, **Then** the save succeeds and the token can start `platform/shared-deploy/k8s-rollout`.
2. **Given** Dana holds only Item/Read on `platform/shared-deploy`, **When** she tries to grant Item/Configure (or Item/Build) on it, **Then** the save is refused, naming the folder and the missing permissions.
3. **Given** the folder picker, **When** Dana opens it, **Then** it lists only folders she can see.

---

### User Story 3 - Keyless access from GitHub Actions (Priority: P1)

Omar adds a trust rule to `team-payments/deployer`: provider GitHub Actions, Repository `brightline/payments-api`, Branch `main`, Event `push`. His workflow requests an ID token with the controller's root URL as audience, posts it to the exchange endpoint with the account id, receives a short-lived Jenkins token, and starts the deploy job with it. No Jenkins secret is stored in GitHub.

**Why this priority**: Goal G3, removing long-lived Jenkins secrets from CI, is the second headline outcome of the feature and the main driver of 38 token-leak tickets a year.

**Independent Test**: Register the GitHub Actions provider, add a trust rule, run a workflow that exchanges its ID token and starts a job; the build records the account, provider, repository, branch, workflow and run.

**Acceptance Scenarios**:

1. **Given** a registered GitHub Actions provider and a matching rule, **When** a push workflow on `main` of `brightline/payments-api` exchanges a valid ID token whose audience is the controller root URL, **Then** it receives a token, its expiry, the account id and the rule name, and can start jobs within the rule's effective scope.
2. **Given** an ID token from an issuer that is not registered, with a bad signature, expired, not yet valid, or with another audience, **When** it is exchanged, **Then** the exchange is refused and no token is issued.
3. **Given** a workflow in a different repository (including a same-named repository on a different provider that the rule does not list), **When** it exchanges, **Then** it is refused with "no matching rule".
4. **Given** the same valid ID token is presented again (GitHub re-run of a failed step, GitLab retry after a network error), **When** it is exchanged, **Then** the exchange succeeds again.
5. **Given** a build started with an exchanged token, **When** anyone who can see the build looks at its causes, **Then** it shows the account and the provider, repository, branch, workflow and run that obtained the token.

---

### User Story 4 - Pull requests can never use a rule written for branches (Priority: P1)

Omar adds a second rule for pull requests: Event `pull_request`, Repository `brightline/payments-api`, *Limit to* Item/Read and Item/Build on `team-payments/pr-checks`, lifetime 30 minutes. PR workflows can start the PR check job and nothing else, and the `main` rule never serves PR code, even for PRs that target `main`.

**Why this priority**: Goal G4. Without it, anyone able to open a pull request could obtain the deploy bot's full scope; this is the most important safety property of keyless access.

**Independent Test**: With a `main`/push rule and a PR rule, run a PR workflow targeting `main`: it receives a token through the PR rule only, with the narrowed scope; delete the PR rule and the PR workflow gets "no matching rule".

**Acceptance Scenarios**:

1. **Given** only a rule with Repository `brightline/payments-api` and Branch `main` (no Event condition), **When** a pull-request run targeting `main` exchanges, **Then** it is refused with "no matching rule".
2. **Given** the PR rule above, **When** a pull-request run exchanges, **Then** it matches the PR rule, receives a token valid for at most 30 minutes carrying only Item/Read and Item/Build on `team-payments/pr-checks`.
3. **Given** a push workflow on `main` and a PR workflow exchanging for the same account within the same minute, **When** both use their tokens, **Then** each carries the scope and attribution of its own rule and run; neither receives the other's token.
4. **Given** a GitLab merge-request pipeline or a GitHub `pull_request_target` run, **When** it exchanges, **Then** it is treated as a pull-request run.

---

### User Story 5 - Turn a bot off or narrow it, effective immediately (Priority: P1)

The `jira-sync` integration is retired; Dana clicks *Disable* on `team-payments/jira-sync`. All of its static and exchanged tokens stop working on the next request. Separately, when Dana removes a permission from an account's scope or deletes a trust rule, tokens already issued lose that access immediately, without waiting for them to expire.

**Why this priority**: Goal G5 and the 6-day median leaked-token rotation time. Self-contained short-lived tokens are only safe if they can be cut off.

**Independent Test**: Issue static and exchanged tokens, then disable the account, narrow the scope, edit or delete the rule, delete and recreate the account; verify on the very next request that each token is refused or narrowed.

**Acceptance Scenarios**:

1. **Given** an enabled account with working static and exchanged tokens, **When** Dana disables it, **Then** the next request with any of those tokens is refused, and new exchanges are refused.
2. **Given** a disabled account, **When** Dana re-enables it, **Then** its unexpired static tokens work again, but exchanged tokens issued before it was disabled stay invalid; pipelines must exchange again.
3. **Given** an exchanged token with Item/Build, **When** Dana removes Item/Build from the account's scope, **Then** the next build trigger with that token is refused.
4. **Given** an exchanged token issued through a rule, **When** that rule is deleted or edited, **Then** the token is refused on its next use.
5. **Given** an account is deleted and a new account with the same name is created, **When** an old token of the deleted account is used, **Then** it is refused.
6. **Given** a static token, **When** a folder owner revokes it, **Then** it is refused on its next use.

---

### User Story 6 - One rule for repositories mirrored on GitHub and GitLab (Priority: P2)

Kestrel mirrors `kestrel/ledger` on GitHub and on its self-hosted GitLab. Sven writes one rule, Repository `kestrel/ledger`, Branch `main`, and selects both providers in the rule. Pipelines on both platforms get tokens through it. The editor shows next to Repository how the name is written on each selected provider.

**Why this priority**: Requested by a fintech design partner with three controllers; reduces duplicate rules but is not required for the basic keyless flow.

**Independent Test**: Register GitHub Actions and a self-hosted GitLab provider, create one rule listing both, exchange from each platform successfully; exchange from a third registered provider (e.g. GitLab.com) with the same path and be refused.

**Acceptance Scenarios**:

1. **Given** one rule listing GitHub Actions and Kestrel's GitLab, **When** pipelines on `main` of `kestrel/ledger` on either platform exchange, **Then** both succeed through the same rule.
2. **Given** GitLab.com is also registered on the controller but not listed in the rule, **When** a GitLab.com project at `kestrel/ledger` (owned by anyone) exchanges, **Then** it is refused.
3. **Given** a provider is unregistered by the administrator, **When** a rule lists it, **Then** the rule no longer matches tokens from that issuer and the editor flags the missing provider.

---

### User Story 7 - Self-service debugging of a failed exchange (Priority: P2)

A GitLab pipeline gets `403 no matching rule`. Priya, who can only read the folder, opens the account's **Exchange history**, finds the failed attempt, sees the normalized claims, the raw claims and, for each rule, why it did not match. She loads that attempt into the **Rule tester**, and after a folder owner adjusts the rule, re-tests until it matches, without involving an administrator.

**Why this priority**: Goal G7; avoids admin tickets for the most common failure, but the feature delivers value without it.

**Independent Test**: As a folder reader, cause failed exchanges (wrong branch, wrong audience, expired), and confirm each appears in the history with a precise reason and can be re-tested; confirm the reader cannot obtain a Jenkins token from anything shown there.

**Acceptance Scenarios**:

1. **Given** a failed exchange, **When** a folder reader opens the history, **Then** they see time, provider, result, per-rule reasons (for example "Branch: expected `main`, got `feature/x`"), normalized claims and raw claims.
2. **Given** a history entry, **When** a folder reader sends it to the Rule tester, **Then** the tester re-evaluates the current rules against the claims recorded with that entry and shows which rule would match, without issuing a token.
3. **Given** a full ID token pasted into the Rule tester, **When** it is tested, **Then** it is verified exactly as an exchange would verify it and the result is shown, without issuing a token.
4. **Given** the exchange history, **When** a folder reader looks at an entry, **Then** they cannot obtain from it anything that could be exchanged for a Jenkins token (the ID token's signature is never stored or displayed).
5. **Given** strangers on a public CI platform send many valid ID tokens from unrelated repositories, **When** the team looks at the history, **Then** attempts from repositories named in the account's rules are still visible and were not pushed out.

---

### User Story 8 - Long release pipelines and controller restarts (Priority: P2)

A 7-hour release pipeline exchanges once at the start through a rule with a 12-hour lifetime. The controller is restarted for a plugin update at hour 3; the pipeline keeps using its token.

**Why this priority**: Required by a design partner for production rollout, but affects only long pipelines.

**Independent Test**: Exchange a token with a multi-hour lifetime, restart the controller, use the token successfully; confirm lifetimes above the controller maximum cannot be configured.

**Acceptance Scenarios**:

1. **Given** a rule lifetime of 12 hours and a controller maximum of 12 hours, **When** a pipeline exchanges, **Then** the token expires 12 hours after issue.
2. **Given** a valid exchanged token, **When** the controller restarts, **Then** the token is still accepted afterwards.
3. **Given** an administrator lowers the controller maximum to 4 hours, **When** a token issued earlier with 12 hours is used 5 hours after issue, **Then** it is refused.

---

### User Story 9 - Matrix fan-out (Priority: P2)

Kestrel's release workflow fans out into 256 matrix jobs; each calls the exchange endpoint for the same account within one minute. All 256 succeed, each receives a token attributed to its own job/run, and the exchange history remains usable.

**Why this priority**: Needed for large release workflows; a scale property of Story 3.

**Independent Test**: Load test: 256 concurrent exchanges for one account within a minute; all succeed within latency targets, builds show distinct run attribution.

**Acceptance Scenarios**:

1. **Given** 256 exchanges for one account within one minute, **When** they complete, **Then** all succeed and none waits on another's storage writes.

---

### User Story 10 - Administrator registers identity providers and oversees accounts (Priority: P1)

An administrator opens *Manage Jenkins » Security » Workload identity providers* and adds the **GitHub Actions** and **GitLab.com** presets with one click each, or adds a self-hosted GitLab or GitHub Enterprise Server issuer. The administrator sets the controller-wide maximum token lifetime and sees every service account on the controller under *Manage Jenkins » Service Accounts*, including the folder, scope, rules and token status of each.

**Why this priority**: Keyless access does not work until at least one provider is registered; administrator oversight is required because folder owners create accounts without tickets.

**Independent Test**: Add each preset and a custom issuer; verify keys are fetched and refreshed and that an unreachable or inconsistent issuer is reported at save time; list all accounts.

**Acceptance Scenarios**:

1. **Given** no providers are registered, **When** any ID token is exchanged, **Then** it is refused ("issuer not registered").
2. **Given** an administrator saves a provider, **When** its discovery document or keys cannot be fetched, or the discovery document names a different issuer, **Then** the save shows a clear error and the provider is not used.
3. **Given** a controller root URL is not configured, **When** an exchange is attempted, **Then** it is refused with a message telling the administrator to set the root URL.
4. **Given** the signing secret for exchanged tokens may be compromised, **When** the administrator chooses "Invalidate all exchanged tokens", **Then** every previously issued exchanged token on the controller is refused.

---

### User Story 11 - Migrate an existing bot user (Priority: P3)

An administrator uses *Manage Jenkins » Service Accounts » Import from user* to create a service account in a chosen folder from an existing bot user. Jenkins proposes a scope from that user's current item permissions in the folder (limited to the offered item permissions); the administrator reviews and saves. The old user is left untouched, and the result page reminds the administrator to disable it once its consumers have moved.

**Why this priority**: Eases adoption but is not needed for new bots.

**Independent Test**: Import a bot user with Item/Read, Item/Build and Overall/Administer; the proposal contains only Item/Read and Item/Build on the chosen folder; the old user still works.

**Acceptance Scenarios**:

1. **Given** a bot user with global and item permissions, **When** imported into a folder, **Then** only offered item permissions that the user holds in that folder are proposed, and global permissions are listed as "not carried over".

---

### Edge Cases

- **Name collisions**: creating an account whose id equals, or collides under the controller's user-id comparison rules (e.g. case-insensitive), with an existing user record or service account is refused; a security-realm login whose user name equals a service-account id is refused (no human can become a service account and no service account can be signed into).
- **Folder renamed or moved**: accounts owned by the folder and grants pointing to it follow the folder to its new name; tokens issued before the move are refused and must be re-issued/re-exchanged. A new folder later created with the old name gains nothing.
- **Folder deleted**: accounts owned by it are deleted (their tokens stop working); grants to it in other accounts are removed.
- **Sub-folders that restrict inherited access**: a grant on a folder covers items below it, except sub-folders and items whose own access configuration blocks permissions inherited from the parent; such sub-folders need their own grant, saved by someone who holds the permissions there.
- **Account not found, disabled, or no rule matches**: the caller receives the same `403` response shape with a short reason that does not reveal whether the account exists; full details are in the exchange history.
- **Unknown key id in an ID token**: keys are refreshed once, but at most once per minute per provider, so forged tokens cannot make the controller hammer the provider.
- **Provider keys unreachable during hourly refresh**: the last good keys stay in use; the failure is shown to administrators; if no good keys were ever fetched, exchanges for that provider are refused.
- **Signing algorithm**: tokens declaring no algorithm or a symmetric algorithm are refused; only the asymmetric algorithms the provider's keys declare are accepted.
- **Audience**: `aud` may be a single value or a list; it must contain the controller root URL (a trailing `/` is ignored).
- **Tags and non-branch refs**: Branch is set only for branch refs; for tag pipelines Branch is empty and a rule that sets Branch does not match.
- **GitLab merge-request pipelines**: the GitLab ID token does not carry the target branch, so Branch is empty for GitLab merge-request pipelines; PR rules that must work on both platforms should not set Branch.
- **Glob patterns**: `*` matches any characters except `/`; `**` matches across `/`. The owner/namespace part of Repository must be literal (no wildcard), so a rule can never match repositories of arbitrary owners. Repository is compared case-insensitively (hosting platforms treat names case-insensitively); all other conditions are case-sensitive.
- **Rule lifetime above controller maximum** (e.g. maximum lowered after the rule was saved): tokens are issued for the current maximum, and the editor flags the rule.
- **Lifetime longer than the ID token's own life**: allowed (S9); the Jenkins token's lifetime is governed only by the rule and controller maximum.
- **Static token expiry**: an expired static token is refused and listed as expired until removed; expiry beyond 90 days cannot be chosen; tokens without expiry cannot be created.
- **A service account with Item/Configure on its folder**: requests authenticated as a service account can never create, edit, disable, delete or issue tokens for service accounts or trust rules, whatever their scope.
- **Builds run "as the triggering user"**: when the controller's build-authorization configuration runs a build as the service account that triggered it, the build gets no more than the scope the triggering token carried, intersected with the account's current scope.
- **Concurrent edits**: two folder owners saving the same account at once; the second save is refused with a "changed since you opened it" message rather than silently overwriting.
- **Untrusted claim content**: branch names, workflow paths and other claims can contain HTML-like text; they are always displayed as plain text (history, rule tester, build causes).
- **Personal data in claims**: GitLab claims include the triggering user's e-mail; it is masked in the history shown to folder readers.

## Requirements *(mandatory)*

### Functional Requirements

**Service accounts**

- **FR-001**: Users holding Item/Configure on a folder (folder owners) and administrators MUST be able to create service accounts inside that folder. The account id MUST be `<folder full name>/<name>`; names MUST be unique within a folder. Anonymous users MUST NOT be able to manage service accounts even if granted Item/Configure.
- **FR-002**: A service account MUST NOT have a password, interactive sign-in, UI session, user API token, SSH key or any other credential besides the service-account tokens defined here. No configuration path, including administrator configuration of the underlying user record, may add such credentials. It MUST NOT be a security-realm user, and realm logins whose name equals a service-account id MUST be refused.
- **FR-003**: Account creation MUST be refused if the id collides with an existing user record or service account under the controller's user-id comparison rules.
- **FR-004**: A service account MUST have a scope: an ordered list of grants, each a folder and a set of item permissions. The first grant MUST be the account's own folder. Further grants MUST be addable via a folder picker that lists only folders the editing user can see. Grants MUST name folders; the controller root cannot be granted.
- **FR-005**: The scope editor MUST offer exactly: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View when the Credentials plugin is installed. Global permissions MUST NOT be offered or accepted (including via configuration as code).
- **FR-006**: Saving an account MUST succeed only if the saving user holds, **in each granted folder**, every permission being added to that grant. Creating or changing a trust rule, and creating a static token, MUST succeed only if the saving user holds every permission of the effective scope that rule or token would carry, in each of its folders. Refusals MUST list missing permissions per folder.
- **FR-007**: Folder owners MUST be able to disable, re-enable and delete accounts. Disabling MUST make every static and exchanged token of the account fail on the next request and MUST refuse new exchanges. Re-enabling MUST NOT revive exchanged tokens issued before the account was disabled; unexpired static tokens work again.
- **FR-008**: Requests authenticated as a service account MUST NOT be able to create, change, disable, delete or issue tokens for any service account or trust rule.
- **FR-009**: When a folder is renamed or moved, accounts owned by it and grants that name it MUST follow it; tokens issued before the change MUST be refused. When a folder is deleted, accounts it owns MUST be deleted and grants naming it removed.

**Static tokens**

- **FR-010**: Folder owners MUST be able to create named static tokens with a mandatory expiry of at most 90 days. The value MUST be shown only once and stored only in hashed form, in the same format and with the same hashing as user API tokens today. Folder owners MUST be able to revoke any static token.
- **FR-011**: Static tokens MUST be usable via HTTP Basic (service-account id as user name) and as `Authorization: Bearer <token>`. Both static and exchanged tokens MUST carry a distinctive, documented prefix so that secret scanners can recognise leaked tokens.
- **FR-012**: The account page MUST show, for each static token, name, creation date, expiry and last use. Recording last use MUST NOT cause a storage write on every request; last-use may lag by up to one minute.

**Identity providers (administrator)**

- **FR-013**: Administrators MUST be able to manage workload identity providers under *Manage Jenkins » Security*: display name, issuer URL and type (GitHub Actions or GitLab CI, selecting the claim mapping). One-click presets MUST exist for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`); self-hosted GitLab and GitHub Enterprise Server issuers MUST be addable. No provider is registered by default.
- **FR-014**: On save, the controller MUST fetch the provider's discovery document and keys (over HTTPS, via the controller's configured HTTP proxy), MUST refuse the provider if the document names a different issuer, and MUST refresh keys hourly. Refresh on an unknown key id MUST happen at most once per minute per provider. Key refresh failures MUST be visible to administrators.
- **FR-015**: Administrators MUST be able to set the controller-wide maximum token lifetime (default 12 hours, range 15 minutes – 24 hours) and to invalidate all exchanged tokens on the controller at once.

**Trust rules**

- **FR-016**: Folder owners MUST be able to add, edit, reorder and delete trust rules on an account. A rule MUST have a name unique within the account, MUST list one or more registered providers it applies to, and MUST set Repository. Optional conditions: Branch, Environment, Event, Workflow. Each condition is an exact value or glob; empty conditions are ignored. The owner/namespace part of Repository MUST be literal.
- **FR-017**: The rule editor MUST show, next to Repository, how the repository is written on each provider the rule lists.
- **FR-018**: A rule MAY set *Limit to*, a subset of the account's scope (fewer folders and/or fewer permissions); tokens issued through the rule carry that subset. Without it, they carry the account's full scope.
- **FR-019**: A rule MUST set a token lifetime between 15 minutes and the controller maximum (default 1 hour).
- **FR-020**: Claims MUST be normalized per provider type into Repository, Branch, Environment, Event and Workflow:
  - Repository: GitHub `repository`; GitLab `project_path`.
  - Branch: for branch pushes/pipelines, the branch name; for GitHub pull-request runs, the target branch (`base_ref`); for GitLab merge-request pipelines, empty; for tags, empty.
  - Environment: `environment` on both.
  - Event: GitHub `event_name`; GitLab `pipeline_source`; GitHub `pull_request` and `pull_request_target`, and GitLab `merge_request_event` and `external_pull_request_event`, MUST all be normalized to `pull_request`.
  - Workflow: path of GitHub `workflow_ref`; path of GitLab `ci_config_ref_uri`.
- **FR-021**: A rule MUST match a pull-request run (normalized Event `pull_request`) only if its Event condition explicitly matches `pull_request`. Rules without an Event condition, or with a pattern that does not explicitly name `pull_request`, MUST never match pull-request runs.

**Token exchange**

- **FR-022**: The controller MUST offer an exchange endpoint at `POST /service-accounts/exchange` taking `{"account": "<id>", "id_token": "<JWT>"}`. It MUST NOT require a session or CSRF crumb and MUST ignore any ambient session or credentials on the request.
- **FR-023**: The exchange MUST: identify the registered provider by issuer (never contacting unregistered issuers); verify the signature with that provider's keys using only asymmetric algorithms; check expiry, not-before (with at most 60 seconds clock skew) and that the audience contains the controller root URL; normalize claims; refuse disabled or unknown accounts; evaluate the account's rules in order, using the first rule whose listed providers include the token's provider and whose conditions all match.
- **FR-024**: If no rule matches, or the account is unknown or disabled, the response MUST be `403` with a short reason (`no matching rule` for unknown, disabled and unmatched accounts alike, so account existence is not revealed); other verification failures return `401` with a short reason category. Detailed reasons go to the exchange history.
- **FR-025**: The same ID token MUST be exchangeable repeatedly while valid.
- **FR-026**: Each successful exchange MUST issue a token bound to the matched rule and to the run that requested it (provider, repository, branch, workflow, run id); a token issued for one rule or run MUST never be returned to an exchange that matched a different rule or came from a different run. Bursts of exchanges (Story 9) MUST be handled without persistent storage writes per issued token.
- **FR-027**: The success response MUST be `{"token", "expires_at", "account", "rule"}`.

**Using tokens**

- **FR-028**: Static and exchanged tokens MUST be accepted wherever user API tokens are accepted today: remote API, build triggers, CLI over HTTP and WebSocket.
- **FR-029**: A request authenticated with a service-account token MUST be allowed an item permission only when the item is the granted folder or below it (subject to the inheritance edge case) and the permission is in the grant or implied by a permission in it; it MUST be denied everything else. Overall/Read MUST be granted so that the API root and CLI work, and MUST NOT imply any other permission. The controller's authorization strategy is not consulted.
- **FR-030**: The effective scope of a request MUST be: for static tokens, the account's current scope; for exchanged tokens, the scope carried by the token, intersected with the account's current scope and the current *Limit to* of its rule. Exchanged tokens MUST be refused if the account is disabled or deleted (including deleted and recreated), the rule was deleted or changed since issue, the owning folder moved, the token was issued before an administrator-wide invalidation, or its age exceeds the current controller maximum.
- **FR-031**: Checking a token on a request MUST NOT read or write any persisted configuration; all state needed is kept in memory.
- **FR-032**: Builds started with a service-account token MUST record a cause showing the account and, for exchanged tokens, provider, repository, branch, workflow and run id. When build authorization runs such a build as the account, it MUST be limited to the triggering token's effective scope.
- **FR-033**: Every service-account authentication MUST be reported to the existing security-event listeners in the same way as user API-token authentications.

**Exchange history & rule tester**

- **FR-034**: Each account MUST keep an exchange history of its last 200 attempts whose ID token passed signature verification and whose repository is named in one of the account's rules: time, provider, result, matched rule or per-rule non-match reasons, normalized claims, raw claims, and the ID token's header and payload. Verified attempts from other repositories MUST be kept in a separate list of the last 50, so they cannot push out relevant entries. Attempts that fail signature verification or come from unregistered issuers MUST only be counted (by reason), not stored.
- **FR-035**: The ID token's signature, and the Jenkins tokens issued, MUST never be stored or displayed. E-mail claims MUST be masked when displayed.
- **FR-036**: The Rule tester MUST accept either a full ID token (verified exactly as in FR-023) or an exchange-history entry (re-evaluated using claims recorded as verified at the time), and show which rule would match and why the others did not, without issuing a token.
- **FR-037**: The Service accounts tab, account pages (scope, rules, static token metadata, active exchanged token metadata), exchange history and rule tester MUST be available to everyone with Item/Read on the folder. Creating, editing, disabling and deleting accounts, rules and static tokens MUST require folder-owner rights.
- **FR-038**: Recording history MUST NOT delay or fail an exchange.

**Administration, configuration and observability**

- **FR-039**: Administrators MUST see all service accounts under *Manage Jenkins » Service Accounts*, with folder, scope, rules, status and last use, and can perform any folder-owner action on them.
- **FR-040**: Providers, the controller maximum, and service accounts with their scopes and rules MUST be configurable through configuration as code. Static tokens MUST NOT be configurable or exported that way.
- **FR-041**: *Import from user* (administrators only) MUST create a service account in a chosen folder from an existing user, proposing only offered item permissions the user holds in that folder, listing what was not carried over, and leaving the old user unchanged.
- **FR-042**: The controller MUST count exchanges (by provider and result), active service accounts, and token authentications by type (static/exchanged); log failed exchanges at fine level with the reason; and log folder owners' changes to accounts, rules and tokens (who, what, when) in the account's change history and in the controller log at info level.
- **FR-043**: The folder tab MUST show "last used" per account (no usage chart in this release).

### Key Entities *(include if feature involves data)*

- **Service account**: A non-human identity owned by one folder. Attributes: id (`<folder>/<name>`), owning folder, scope, trust rules, enabled/disabled state, static tokens, created by/at, change history, a generation marker distinguishing it from earlier accounts with the same id.
- **Grant**: One entry in a scope: a folder and a set of item permissions. The first grant is always the owning folder.
- **Trust rule**: Name, listed providers, conditions (Repository, Branch, Environment, Event, Workflow), optional *Limit to* (a subset of grants), token lifetime, and a revision that changes whenever the rule changes.
- **Static token**: Name, hashed value, creation date, expiry (≤ 90 days), last use.
- **Exchanged token**: Short-lived, self-contained token naming the account and its generation, rule and revision, effective scope, provider, repository, branch, workflow, run id, issue time and expiry; verifiable without stored state, valid across restarts.
- **Workload identity provider**: Display name, issuer URL, type (GitHub Actions or GitLab CI), cached keys and refresh status.
- **Exchange history entry**: Time, provider, result, matched rule or per-rule reasons, normalized claims, raw claims (masked as needed), ID token header and payload (no signature).
- **Controller settings**: Maximum token lifetime; exchanged-token invalidation marker.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a service account with a scope and a static token, without administrator involvement, in under 5 minutes (versus a 3.5 working-day median today).
- **SC-002**: In acceptance testing, 100% of attempts by a service-account token to act outside its scope (other folders, unlisted permissions, global administration) are denied, across REST API, build triggers and CLI.
- **SC-003**: In acceptance testing, 0 pull-request runs obtain a token through a rule that does not explicitly allow pull requests, including PRs targeting the rule's branch.
- **SC-004**: A GitHub Actions or GitLab CI pipeline can call Jenkins with no Jenkins secret stored in the CI platform; a design partner migrates at least one production pipeline per platform before the LTS baseline.
- **SC-005**: After disabling an account, removing a scope permission or deleting a rule, the very next request with an affected token is refused or narrowed (0 requests succeed afterwards).
- **SC-006**: 95% of exchanges complete in under 150 ms when provider keys are cached.
- **SC-007**: 256 exchanges for one account within one minute all succeed, each attributed to its own run.
- **SC-008**: A token issued with a 12-hour lifetime remains usable across a controller restart for its full lifetime.
- **SC-009**: At 4,000 token-authenticated API calls per minute, token checking causes no configuration reads or writes.
- **SC-010**: A folder reader can find the cause of a failed exchange from the history and rule tester alone in at least 90% of design-partner debugging sessions, and nothing visible to a folder reader can be exchanged for a Jenkins token.
- **SC-011**: Within six months of release, support tickets tagged `auth/bot-accounts` fall by 50% and median leaked-token rotation time for service-account tokens is under 1 hour (one click to disable or revoke).

## Assumptions

**Resolved open questions from the PRD**

- Naming: "service account" (industry-standard term, matches the PRD title and component names). "Robot account" is not used.
- Folder tab shows "last used" only; a usage sparkline is deferred.
- Bitbucket Pipelines is out of scope for this release; provider types are GitHub Actions and GitLab CI only.
- The migration helper does not disable the old user; it reminds the administrator to do so after consumers move.

**Decisions where this specification deliberately departs from or tightens the PRD (security review)**

- *One live token per account (PRD FR-18) is replaced by per-exchange tokens (FR-026).* Reusing a single token per account would hand a token minted through the full-scope `main` rule to a pull-request run (breaking G4) and would attribute builds to whichever run exchanged first (breaking G6). Self-contained tokens make per-exchange issuance cheap, so the matrix fan-out target is still met.
- *Self-contained exchanged tokens are re-checked against current state (FR-030).* A token that only carried its scope would keep working for up to 12 hours after disabling, narrowing or deleting a rule, contradicting G5. The check uses in-memory state only, preserving the hot-path requirement.
- *The "you can't give a bot more than you have" check covers every granted folder, and also trust rules and static tokens (FR-006).* The PRD checks only the account's own folder, which would let anyone who can see a shared folder grant their bot Item/Configure or Credentials/View there.
- *Pull-request detection does not rely on Branch (FR-020, FR-021).* With the PRD's mapping, a GitHub PR targeting `main` normalizes to Branch `main` and would match a `main` rule; G4 is enforced by requiring an explicit `pull_request` Event condition, and `pull_request_target` / `external_pull_request_event` are treated as pull requests.
- *Rules name the providers they apply to (FR-016).* A rule matching a repository path on every registered provider would let anyone who registers the same path on a public platform (e.g. `kestrel/ledger` on GitLab.com when Kestrel's GitLab is self-hosted) obtain tokens. Story 6 is still met by listing several providers in one rule.
- *Exchange history never stores the ID token's signature (FR-034–FR-036).* The PRD stores the ID token as received and lets every folder reader see it; combined with re-exchange of valid tokens (FR-025) that would let any folder reader obtain the bot's scope. Re-testing works from verified claims instead.
- *History is protected from flooding (FR-034).* Anyone on a public CI platform can produce validly signed ID tokens with the controller's audience, so only attempts from repositories named in rules occupy the main 200-entry history.
- *The "Active tokens" panel shows metadata only, never token values.*
- *Service accounts cannot manage service accounts (FR-008)*, preventing a bot with Item/Configure from minting itself long-lived credentials or widening its own rules.
- *Static token usage statistics are not saved on every request (FR-012)*, since today's per-use save would violate the hot-path requirement.
- *Names collide under the controller's user-id rules (FR-003)*, since folder names are case-sensitive while user ids are often compared case-insensitively.

**Other assumptions**

- Jenkins' existing folder support (the Folders plugin) is installed wherever service accounts are used; accounts cannot exist outside a folder.
- A controller root URL is configured; it is the required audience for ID tokens.
- Builds started by service accounts run under the controller's existing build-authorization configuration; the only change is that impersonating a service account yields its scoped identity.
- Revoking a folder owner's own permissions later does not change accounts they already saved; administrators review accounts via the controller-wide list.
- Scope grants cover nested items, including items in multibranch and organization folders inside a granted folder.
- Permissions such as Item/Configure, Item/Create and Item/Workspace inherently allow running code or reading files in the granted folders; the scope editor states this next to those permissions.
- Exchange history (up to 250 entries per account) is retained until the account is deleted.
- Default rule lifetime is 1 hour; shipped controller maximum is 12 hours.
- The feature ships enabled in the target weekly release, behind a feature flag during development; human users, the security realm and the authorization strategy for humans are unchanged.
- Out of scope: issuing OIDC tokens from Jenkins, service accounts with global permissions, interactive sign-in, providers other than GitHub Actions and GitLab CI.
