# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Service Accounts & Keyless Pipeline Access (v1.3, approved for build): Give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret."

> **Relationship to the PRD**: Where the PRD's proposed mechanics conflict with its own goals (G1–G7), this specification resolves the conflict in favour of the goal. Every such change is listed under [Changes from the PRD](#changes-from-the-prd). Where the two documents differ, this specification governs planning and implementation.

**Terms used throughout**

- **Folder owner**: a person holding Item/Configure on the folder. Jenkins administrators have the same rights in every folder.
- **Folder member**: a signed-in person holding Item/Read on the folder.
- **Static token**: a named, expiring secret created by a folder owner for a service account.
- **ID token**: the short-lived signed identity a CI platform issues to one of its jobs.
- **Exchanged token**: the short-lived Jenkins token a pipeline receives in return for its ID token.
- **Pull-request run**: a pipeline run caused by a pull request or merge request, as defined in FR-032.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a narrowly scoped bot without an admin ticket (Priority: P1)

Dana, who owns `team-payments/`, creates a service account named `deployer`, gives it Item/Read, Item/Build and Item/Cancel on the folder, and creates a static token for the script that uses it. No administrator is involved, and the token can do nothing beyond those permissions.

**Why this priority**: It addresses the most common problems (over-powered tokens, admin tickets) and is useful with no identity provider configured. Everything else builds on it.

**Independent Test**: As a folder owner without administrator rights, create an account and a static token, then check through the remote API, build triggers and the CLI that permitted actions succeed and all others are refused.

**Acceptance Scenarios**:

1. **Given** Dana owns `team-payments/` and holds Item/Read, Item/Build and Item/Cancel there, **When** she saves account `deployer` with those permissions, **Then** it appears as `team-payments/deployer` and no account is created in the security realm.
2. **Given** Dana does not hold Item/Delete in `team-payments/`, **When** she saves a scope containing Item/Delete, **Then** saving fails, nothing is changed, and the missing permission and its folder are listed.
3. **Given** a static token for `team-payments/deployer`, **When** a script uses it to start a job in the folder, **Then** the build starts and names `team-payments/deployer` as its cause.
4. **Given** the same token, **When** it is used to reconfigure a job in the folder or to read a job outside it, **Then** the request is refused, whatever the controller's authorization settings grant to signed-in or anonymous users.
5. **Given** Dana creates a static token, **When** the creation page is closed, **Then** the value can never be displayed again.
6. **Given** a folder owner lacks a permission in an existing account's scope, **When** they try to create a static token for that account, **Then** it is refused and the missing permissions are listed.
7. **Given** any service-account credential, **When** it is used to sign in interactively, create an ordinary user API token, or manage service accounts, **Then** the attempt is refused.

---

### User Story 2 - Turn a bot off at once (Priority: P1)

The `jira-sync` integration is retired, or its token has leaked. Dana clicks *Disable* on `team-payments/jira-sync` and every credential the bot holds stops working. If she only narrows its scope or deletes a trust rule, that also applies to tokens already issued.

**Why this priority**: Containment is what makes self-service credentials safe to offer. Without it, a leaked exchanged token would stay useful for up to 24 hours.

**Independent Test**: Issue static and exchanged tokens, then disable the account, narrow its scope, or delete the rule, and check the next request made with each token.

**Acceptance Scenarios**:

1. **Given** an account with a valid static token and a valid exchanged token, **When** the account is disabled, **Then** the next request with either token is rejected and new exchanges are refused.
2. **Given** an exchanged token carrying Item/Build, **When** Item/Build is removed from the account's scope, **Then** the next build request with that token is refused.
3. **Given** a token issued through a trust rule, **When** the rule is deleted or changed so it no longer matches the token's recorded claims, **Then** the next request with that token is rejected.
4. **Given** an account that was disabled and then re-enabled, **When** an exchanged token issued before the disablement is used, **Then** it is still rejected, while unexpired, unrevoked static tokens work again.
5. **Given** an account that was deleted and recreated with the same name, **When** any token of the old account is used, **Then** it is rejected.
6. **Given** a folder owner who lacks some of the account's permissions, **When** they disable, delete or narrow the account, or revoke a token, **Then** the action succeeds.

---

### User Story 3 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

An administrator registers GitHub Actions once. Omar adds a trust rule to `team-payments/deployer` for repository `brightline/payments-api`, branch `main`. His workflow presents the ID token GitHub issues to it, receives a short-lived Jenkins token, and starts the deploy job. No Jenkins secret is stored in GitHub.

**Why this priority**: It removes long-lived secrets from CI, the second main promise of the feature.

**Independent Test**: Register a provider, add one rule, and exchange ID tokens from matching and non-matching runs. Only matching runs get a token, and it works for the deploy job.

**Acceptance Scenarios**:

1. **Given** a registered GitHub Actions provider and a matching rule, **When** a workflow on `main` exchanges a valid ID token whose audience is the controller's root URL, **Then** it receives a token, its expiry time, the account id and the rule name.
2. **Given** that token, **When** the workflow starts the deploy job, **Then** the build shows the account, provider, repository, branch, workflow and run id.
3. **Given** an ID token with an unregistered issuer, bad signature, wrong audience, or validity period that has ended or not begun, **When** it is exchanged, **Then** no token is issued.
4. **Given** a valid ID token that matches no rule, **When** it is exchanged, **Then** the response is `403` with `no matching rule`, and the same response is returned if the account is disabled or does not exist.
5. **Given** a pipeline that lost the response to a network error, **When** it presents the same still-valid ID token again, **Then** the exchange succeeds.
6. **Given** a rule with a 12-hour lifetime and a controller maximum of 12 hours, **When** a pipeline exchanges once and the controller restarts at hour 3, **Then** the token still works at hour 7.
7. **Given** 256 matrix jobs of one run, **When** they all exchange within one minute, **Then** all succeed.

---

### User Story 4 - Pull requests cannot deploy (Priority: P1)

Omar adds a second rule for pull requests on `brightline/payments-api`, limited to Item/Read and Item/Build on `team-payments/pr-checks`, with a 30-minute lifetime. Pull-request workflows can start the check job and nothing else. The rule he wrote for `main` never serves them.

**Why this priority**: Pull-request code is often untrusted. Letting it obtain a deploy token would make keyless access less safe than the static secret it replaces.

**Independent Test**: With a `main` rule and a pull-request rule on one account, run both kinds of pipeline, including at the same time, and compare what each token can do.

**Acceptance Scenarios**:

1. **Given** only a rule for Repository `brightline/payments-api`, Branch `main` with no Event condition, **When** a pull request targeting `main` exchanges its ID token, **Then** it is refused and the history says the rule does not apply to pull requests.
2. **Given** a full-scope `main` rule and a limited pull-request rule on the same account, **When** a `main` run exchanges and a pull-request run exchanges seconds later, **Then** the pull-request run receives a different token carrying only the limited scope.
3. **Given** a rule whose Event condition is the wildcard `*`, **When** a pull-request run exchanges, **Then** that rule does not match.
4. **Given** a pull-request token limited to `team-payments/pr-checks`, **When** it is used to start any other job, **Then** the request is refused.
5. **Given** a controller that runs builds as the user who triggered them, **When** a pull-request token starts a build, **Then** the build has no more rights than the pull-request token had.

---

### User Story 5 - Reach a shared folder safely (Priority: P2)

`team-payments/deployer` must start `platform/shared-deploy/k8s-rollout`, owned by the platform team. Dana adds `platform/shared-deploy` to the account's scope with Item/Read and Item/Build, which she holds there herself. The platform team can see that this outside bot has access and can withdraw it.

**Why this priority**: Nine of eleven design partners use shared folders, but the core value is already available within one folder.

**Independent Test**: Add grants on a second folder as a person who holds, and one who lacks, the permissions there. Then remove a grant as the second folder's owner.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Read and Item/Build on `platform/shared-deploy`, **When** she grants both to the account there, **Then** saving succeeds and the bot can start `k8s-rollout`, even with no access to the rest of `platform/`.
2. **Given** Dana holds Item/Configure in `team-payments/` but only Item/Read in `platform/shared-deploy`, **When** she tries to grant Item/Build or Item/Configure on `platform/shared-deploy`, **Then** saving fails and the missing permissions are listed for that folder.
3. **Given** a grant on `platform/shared-deploy` from another team's account, **When** its owner opens the folder's Service accounts tab, **Then** they see the account and its permissions there and can remove the grant with immediate effect.
4. **Given** `platform/shared-deploy` is deleted and an unrelated folder is created with that name, **When** the bot uses its token, **Then** it has no access to the new folder.

---

### User Story 6 - Debug a failing exchange without an administrator (Priority: P2)

A workflow gets `403 no matching rule`. Priya, a folder member, opens the account's exchange history, sees the claims Jenkins received and why each rule did not match, and re-tests the recorded attempt against an adjusted draft rule until it matches. She sends the working rule to a folder owner to save.

**Why this priority**: It determines whether teams can adopt keyless access without support, but depends on Story 3.

**Independent Test**: Cause failures of each kind and, as a folder member only, identify the cause and a working rule from the history and tester.

**Acceptance Scenarios**:

1. **Given** a failed exchange with a verified ID token, **When** Priya opens the history, **Then** she sees time, provider, received claims, normalized claims and the reason each rule did not match.
2. **Given** a recorded attempt, **When** Priya re-tests it against current or draft rules, **Then** she sees which rule would match and why the others would not, with no token issued and nothing saved.
3. **Given** an ID token pasted into the rule tester, **When** it is tested, **Then** its verification result and rule results are shown, and the ID token is not kept anywhere.
4. **Given** any history entry, **When** any person, including an administrator, views it, **Then** no usable ID token or Jenkins token can be obtained from it.
5. **Given** Priya is not a folder owner, **When** she tries to save a rule, **Then** it is refused.

---

### User Story 7 - One rule for a mirrored repository (Priority: P2)

Kestrel mirrors `kestrel/ledger` on GitHub and its own GitLab. Sven writes one rule for Repository `kestrel/ledger`, Branch `main`, and selects both providers. Both platforms' pipelines get tokens with it, and the same name on any other platform does not.

**Why this priority**: It removes duplicated configuration for mirrored estates. Single-platform teams do not need it.

**Independent Test**: Register three providers, select two in a rule, and exchange tokens for the same repository name from all three.

**Acceptance Scenarios**:

1. **Given** a rule selecting GitHub Actions and Kestrel's GitLab, **When** `main` pipelines on either platform exchange, **Then** both receive tokens and each token's attribution names its own platform.
2. **Given** GitLab.com is also registered but not selected, **When** someone else's `kestrel/ledger` project on GitLab.com exchanges, **Then** it is refused.
3. **Given** an existing rule, **When** an administrator registers another provider, **Then** the rule does not apply to it until a folder owner selects it.

---

### User Story 8 - Administer providers, limits and all accounts (Priority: P2)

An administrator registers providers from presets or as self-hosted issuers, sets the controller's maximum token lifetime, and reviews every service account in one place.

**Why this priority**: A minimal version is needed for Story 3. The complete administration experience can follow.

**Independent Test**: Add each preset and a self-hosted issuer, change the maximum lifetime, remove a provider, and check the effect on exchanges and tokens.

**Acceptance Scenarios**:

1. **Given** a new installation, **When** no provider has been added, **Then** every exchange is refused and static tokens still work.
2. **Given** an unreachable or inconsistent issuer, **When** the administrator saves it, **Then** they are told what failed and it is not accepted for exchanges.
3. **Given** a rule lifetime above a newly lowered controller maximum, **When** a pipeline exchanges, **Then** the issued lifetime is the controller maximum.
4. **Given** a provider is removed, **When** a token issued through it is used, **Then** it is rejected.
5. **Given** providers and service accounts declared as configuration, **When** it is applied, **Then** they match the declaration, the same validity rules apply, and no secret token value appears in exported configuration.

---

### User Story 9 - Move an existing bot user to a service account (Priority: P3)

An administrator imports the existing user `deploy-bot` into `team-payments/`. Jenkins proposes a scope from what that user can do there, the administrator trims and confirms it, and the old user is left untouched.

**Why this priority**: It eases adoption, but accounts can be created by hand.

**Independent Test**: Import users with narrow, broad and administrator permissions and compare the proposed scope and the unchanged original.

**Acceptance Scenarios**:

1. **Given** an existing bot user, **When** the administrator selects a target folder, **Then** the proposed scope contains only offered item permissions the user holds there, and nothing is created until confirmed.
2. **Given** a bot user with Overall/Administer, **When** it is imported, **Then** no global permission is carried over and the administrator is warned that the proposal reflects administrator access and should be reduced.
3. **Given** a completed import, **When** the old user is inspected, **Then** its permissions and tokens are unchanged and none were copied.

### Edge Cases

**Accounts and folders**

- **The account id already belongs to a person**, on disk or in the security realm: creation is refused. If a person with that id later appears in the security realm, they cannot sign in as, or take over, the service account.
- **Names differing only in ways the controller treats as equal** (such as letter case) are duplicates.
- **A folder is renamed or moved**: its accounts and all grants on it follow it. Account ids change with the folder path. Existing tokens keep working, but callers that send the account id must use the new one; the rename page warns about this.
- **A folder is deleted**: its accounts are deleted, and grants on it are removed from every other account.
- **The person who created an account leaves or loses permissions**: the account keeps working because it belongs to the folder. Owners of granted folders can withdraw their grants.
- **An editor lacks permissions the account already has**: they may reduce access but not add or extend any (FR-011).
- **A viewer cannot see one of the granted folders**: its name is replaced by a neutral placeholder.

**Exchange**

- **The controller has no root URL configured**: exchanges are refused with a clear administrator warning, since the audience cannot be checked.
- **A provider is temporarily unreachable**: last known keys remain usable for up to 24 hours, then exchanges fail with a recorded reason.
- **A provider rotates its keys**: an unknown key triggers an immediate refresh, rate-limited so that forged tokens cannot cause a flood of outbound requests.
- **A run on a tag**, even one named `main`, has no Branch value and cannot match a Branch condition.
- **A claim needed by a condition is missing**: the condition does not match.
- **A GitLab merge-request run**: GitLab does not state the target branch, so Branch is empty rather than the source branch name.
- **A rule's *Limit to* shares nothing with the current scope**: the exchange is refused and the history explains why.
- **An oversized or malformed request** is rejected before expensive work and creates no record for an unknown account.
- **Strangers with valid ID tokens from unrelated repositories** send many attempts: they cannot push the team's own attempts out of the history.

**Using tokens**

- **An invalid, expired or revoked service-account token** is rejected outright. It is never retried as a password or treated as anonymous access.
- **A Bearer credential that is not a service-account token** is left to whatever handles it today.
- **A token presented with a different account's id** is rejected.
- **Repository, branch or workflow names containing markup or control characters** are always shown and logged as plain text.

## Requirements *(mandatory)*

### Functional Requirements

#### Service accounts and ownership

- **FR-001**: Folder owners MUST be able to create, edit, disable, re-enable and delete service accounts in their folder without administrator involvement. Jenkins administrators MUST be able to do so in every folder.
- **FR-002**: An account's id MUST be `<folder full name>/<name>`, unique under the controller's user-id comparison rules. Creation MUST be refused if the id belongs to any existing user or a user known to the security realm.
- **FR-003**: A service account MUST have no password, no interactive sign-in and no browser session, and MUST NOT appear in the security realm. No sign-in through the security realm may ever resolve to it.
- **FR-004**: Service-account settings MUST be changeable only through the service-account management functions (pages, configuration as code, import), never through ordinary user-profile functions.
- **FR-005**: Each account MUST have a permanent internal identity distinct from its id, so that an account recreated under the same id inherits no tokens, rules, grants or history. Trust rules MUST likewise be distinguishable from later rules of the same name.
- **FR-006**: Accounts and grants MUST follow a folder when it is renamed or moved, and MUST be removed when it is deleted. They MUST never attach to a different folder that later takes the same name.

#### Scope and delegation

- **FR-007**: An account MUST have a scope: an ordered list of grants, each naming a folder and a set of permissions. The first grant is always the account's own folder; others are added from a picker listing only folders the editor can see.
- **FR-008**: The permissions offered MUST be limited to Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts and, when credentials support is installed, Credentials/View. Any other permission MUST be rejected however it is submitted.
- **FR-009**: For **every** grant, the system MUST check that the person saving holds each granted permission **on that grant's folder**, not only on the account's own folder. If any is missing, nothing is saved and the missing permissions are listed by folder.
- **FR-010**: This check MUST be enforced on the controller for every way of changing an account, not only in the editor.
- **FR-011**: The person acting MUST hold every permission being made usable when they add or widen a grant, create a static token, add or widen a trust rule (including its conditions, providers, *Limit to* and lifetime), or re-enable an account. For a trust rule, this means the rule's effective scope. Actions that only reduce access (disable, delete, revoke, narrow) MUST NOT require it.
- **FR-012**: Folder owners MUST be able to see all grants on their folder, or folders below it, held by accounts from other folders, and to remove those grants. Doing so MUST NOT give them any other control of the account.

#### What a token can do

- **FR-013**: A request made with a service-account token MUST be allowed an action on an item only if the item is the granted folder or lies within it, and the permission is in that grant or implied by one that is. Everything else MUST be refused. Permissions given to signed-in users, anonymous users, groups or a same-named user MUST NOT add to this.
- **FR-014**: Tokens MUST also carry the basic controller access needed for the remote API and CLI to respond (Overall/Read), and no other global permission.
- **FR-015**: A token MUST be able to reach items in a granted folder when it has no permission on the parent folders. This MUST NOT reveal the parents' configuration or other contents.
- **FR-016**: Service accounts MUST NOT be able to create, view or change service accounts, trust rules, static tokens, exchange history or ordinary user API tokens, nor edit their own user record, whatever their scope. The control every user normally has over their own user record MUST NOT apply to them.
- **FR-017**: These limits MUST hold wherever the controller acts on the service account's authority, including deferred work. If the controller is configured to run builds as the triggering user, a build started by a service account MUST have no more rights than the triggering token had, and no more than the account's current scope.

#### Token validity and revocation

- **FR-018**: Every use of a service-account token MUST be checked against the account's **current** state. A token MUST be rejected if the account is disabled or deleted.
- **FR-019**: An exchanged token's permissions MUST be the overlap of what it was issued with, the account's current scope and its rule's current *Limit to*. Later widening MUST NOT enlarge tokens already issued.
- **FR-020**: An exchanged token MUST be rejected if its rule was deleted, its rule no longer matches the claims recorded at issue, or its provider was removed.
- **FR-021**: Changes under FR-018 to FR-020, and static-token revocation, MUST apply to every request that begins after the change is saved.
- **FR-022**: Disabling an account MUST permanently invalidate all exchanged tokens issued before that moment. Re-enabling restores only static tokens that are unexpired and unrevoked.
- **FR-023**: Subject to FR-018 to FR-022, exchanged tokens MUST remain valid until they expire, including across controller restarts.

#### Static tokens

- **FR-024**: Folder owners MUST be able to create, list and revoke static tokens. Each MUST have a name and a mandatory expiry of at most 90 days. The value MUST be shown once and stored only in the same non-recoverable form as user API tokens.
- **FR-025**: Each static token MUST show when it was created, when it expires and when and how often it was used. Usage figures may lag by up to 5 minutes so that recording them does not slow requests.

#### Identity providers

- **FR-026**: Administrators only MUST be able to register, edit and remove identity providers, each with a display name, a unique issuer address and a type (GitHub Actions or GitLab CI). Presets MUST exist for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`). Self-hosted GitLab and GitHub Enterprise Server MUST be supported.
- **FR-027**: Issuers MUST use HTTPS, and the issuer's published identity MUST exactly match the registered address. Keys MUST be retrieved through the controller's proxy settings on save and hourly, and at most once per minute per provider when an unknown key is seen. After failed refreshes, last known keys MUST NOT be used for more than 24 hours.
- **FR-028**: Administrators MUST be able to set the controller's maximum exchanged-token lifetime from 15 minutes to 24 hours (default 12 hours). A rule asking for more MUST be capped at exchange time.

#### Trust rules

- **FR-029**: A trust rule MUST have a name unique within the account, at least one selected provider, a Repository condition and a lifetime from 15 minutes to the controller maximum (default 1 hour). It MAY have Branch, Environment, Event and Workflow conditions and a *Limit to*. Empty conditions are ignored, except as stated in FR-032.
- **FR-030**: A rule MUST apply only to its explicitly selected providers. One rule MAY select several. Providers registered later MUST NOT be added automatically. Next to Repository, the editor MUST show how the name is written on each selected provider.
- **FR-031**: Conditions MUST be exact values or globs matched against the whole value, where `*` does not cross `/` and `**` does. Repository matching ignores letter case; other conditions respect it. The owner or top-level group in Repository MUST NOT contain a wildcard.
- **FR-032**: A pull-request run MUST be matched only by a rule whose Event condition explicitly names that event. An empty Event or a general wildcard MUST NOT match. A run is a pull-request run if **any** available claim indicates it:
  - on GitHub, a pull-request event of any kind (including `pull_request_target` and review events), a base or head branch claim, or a pull-request ref;
  - on GitLab, a merge-request or external-pull-request source, or a merge-request ref, including in child pipelines.

  Events that pull-request activity can trigger while the run reports the default branch (`issue_comment`, `workflow_run`) MUST also be named explicitly to match.
- **FR-033**: Claims MUST be normalized as follows. A claim that is absent leaves the value empty, and an empty value never satisfies a condition.

  | Normalized claim | GitHub Actions | GitLab CI |
  |---|---|---|
  | Repository | `repository` | `project_path` |
  | Branch | `base_ref` if set; otherwise `ref` without `refs/heads/`, only for branch refs | `ref` when `ref_type` is `branch`; empty for merge-request runs |
  | Environment | `environment` | `environment` |
  | Event | `event_name` | `pipeline_source`, with `merge_request_event` shown as `pull_request` |
  | Workflow | path in `workflow_ref`, without the ref | path in `ci_config_ref_uri`, without the ref |

- **FR-034**: A rule MAY pin the platform's permanent repository identifier for each selected provider, so that a deleted or renamed repository whose name is taken by someone else no longer matches. The history MUST show the identifier so that it can be copied.
- **FR-035**: *Limit to* MUST be a subset of the account's scope: fewer permissions, fewer folders, or folders inside granted ones.
- **FR-036**: Rules MUST be evaluated in their listed order, using the first that matches. Folder owners MUST be able to reorder them.

#### Token exchange

- **FR-037**: The exchange MUST be offered at `POST /service-accounts/exchange`, accepting JSON with `account` and `id_token`, and requiring no session or anti-forgery crumb. On success it MUST return `token`, `expires_at`, `account` and `rule`. Responses MUST NOT be cacheable, and tokens MUST never be accepted in a web address.
- **FR-038**: Before any rule is evaluated, the system MUST verify that the issuer is registered, the signature is valid under that provider's own public keys using an accepted asymmetric algorithm, the token is within its validity period (at most 60 seconds' clock tolerance; an expiry is mandatory), and the audience includes exactly the controller's root URL.
- **FR-039**: Failures MUST be reported as: `400` for a malformed request, `401` for an ID token that fails verification, and `403 no matching rule` when no token can be granted. Unknown accounts, disabled accounts and non-matching rules MUST be indistinguishable to the caller. The detailed reason MUST be available in the history.
- **FR-040**: The same ID token MUST be exchangeable repeatedly while valid.
- **FR-041**: Every exchanged token MUST carry the scope, lifetime and attribution of the exchange that produced it. A previously issued token MUST NOT be returned for a different account, rule, provider, run or set of normalized claims. It MAY be returned for repeated exchanges within the same run only if all of these and the effective scope are unchanged, it is still valid, and it was issued no more than 5 minutes earlier.
- **FR-042**: The endpoint MUST limit request size and repeated failed attempts per source. These limits MUST NOT cause any of 256 valid exchanges in one minute for one account to fail.

#### Using tokens and attribution

- **FR-043**: Static and exchanged tokens MUST be accepted wherever user API tokens are today: remote API, build triggers, and CLI over HTTP and WebSocket. Both MUST work as a Bearer credential without the account id, and as HTTP Basic with the account id as user name. Requests MUST be treated like API-token requests for anti-forgery purposes and MUST NOT create a session.
- **FR-044**: A credential recognizable as a service-account credential but not valid MUST be rejected with `401`, with no fallback to password or anonymous access. Other credentials MUST be handled as today.
- **FR-045**: Builds started with a service-account token MUST record and show the account id and, for exchanged tokens, the provider, repository, branch, workflow and run id. These MUST come from the verified ID token, never from the caller's request.
- **FR-046**: Configuration changes made with a service-account token MUST be logged with the same attribution.

#### Exchange history and rule tester

- **FR-047**: Each account MUST keep its last 200 exchange entries, each with time, provider, result, matched rule or the reason each rule did not match, and the received and normalized claims. Repeated attempts from one run with the same outcome MUST be combined into one entry with a count. Attempts from repositories named by none of the account's rules MUST NOT occupy more than 50 entries.
- **FR-048**: ID tokens, exchanged tokens and static-token values MUST NOT be stored in or shown by the history, logs, error messages, metrics or the active-token list. The history MUST instead show the decoded claims, key identifier and a one-way fingerprint for confirming which ID token was sent.
- **FR-049**: Attempts whose ID token fails signature or issuer verification MUST be recorded only as a time, reason and count, separately from the 200 entries, with their contents not presented as fact. Attempts with a valid signature but wrong audience or validity period MUST appear in the history with that reason.
- **FR-050**: Folder members MUST be able to re-test any verified history entry, or a pasted ID token, against saved or draft rules. The result MUST show each rule's outcome and reason. Testing MUST never issue a token, change anything, or retain the pasted ID token. An expired ID token MUST be reported as expired while still showing rule results if its signature is valid.
- **FR-051**: The Service accounts tab, account pages, history and rule tester MUST be readable by folder members. Anonymous visitors and service accounts MUST NOT see them. Changes MUST require folder-owner rights.
- **FR-052**: Folder names the viewer may not see MUST be hidden, and e-mail address claims MUST be omitted from the stored history.
- **FR-053**: All values from ID tokens MUST be treated as untrusted text wherever they are displayed or logged.
- **FR-054**: Each account page MUST show when the account was last used and its unexpired exchanged tokens (rule, repository, run, expiry), without their values. This list may restart empty after a controller restart, and MUST say so.

#### Administration, rollout and monitoring

- **FR-055**: Administrators MUST have a view of every service account on the controller, with owning folder, state, scope and last use.
- **FR-056**: Administrators MUST be able to create a service account from an existing user. The proposed scope MUST contain only offered permissions, MUST require confirmation, and MUST carry a warning when it derives from administrator access. The existing user and its tokens MUST be unchanged and not copied.
- **FR-057**: Providers and service accounts MUST be manageable as configuration by administrators, under the same validity rules. Exports MUST NOT contain token values.
- **FR-058**: Every change to an account, its scope, rules or tokens, including grants removed by another folder's owner, MUST be recorded in the account's change history and the controller log with who, what and when.
- **FR-059**: The system MUST count exchanges by provider and result, active service accounts, and token authentications by type. Successful service-account authentications MUST notify existing security-event listeners. Failed exchanges MUST be logged with their reason.
- **FR-060**: The feature MUST be available on upgrade with no provider registered and no account created. Existing users, API tokens and authorization settings MUST behave as before.

#### Performance and capacity

- **FR-061**: Checking a token on a request MUST NOT read or write any account or user configuration on disk, and recording token usage MUST NOT cause a write per request. This MUST NOT weaken FR-018 to FR-021.
- **FR-062**: With provider keys already retrieved, 95% of exchanges MUST complete within 150 ms.
- **FR-063**: The system MUST sustain 4,000 service-account requests per minute, and 256 exchanges for one account within one minute with none failing.

### Key Entities

- **Service account**: A non-human identity owned by one folder. Has an id, permanent internal identity, scope, ordered trust rules, static tokens, enabled state, creator and creation time.
- **Grant**: One folder and the permissions the account has in it. Bound to the folder itself, not merely its name.
- **Trust rule**: States which pipelines may act as the account: name, permanent identity, selected providers, conditions, optional repository pins, optional *Limit to*, and lifetime.
- **Identity provider**: A CI platform the administrator accepts ID tokens from: display name, issuer, type and current public keys.
- **Static token**: A named, expiring secret of one account. Only a non-recoverable form is kept, with usage figures. Carries the account's current scope.
- **Exchanged token**: A short-lived credential from one successful exchange: account, rule, issued scope, claims used for attribution and re-checking, and issue and expiry times.
- **Exchange history entry**: The explanation of one attempt, or of repeated attempts from one run. Contains no usable credential.
- **Change history entry**: Who changed what on an account, and when.
- **Build cause**: The attribution attached to a build started by a service account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner creates a service account and first static token in under 5 minutes with no administrator action, against a median of 3.5 working days today.
- **SC-002**: A team with a registered provider goes from no configuration to a first successful keyless job start in under 15 minutes, storing no Jenkins secret in its CI platform.
- **SC-003**: In access testing across every offered permission and every supported way of calling Jenkins, 100% of actions outside a token's scope are refused and 100% of those inside it succeed.
- **SC-004**: No tested sequence of actions lets a person obtain, through a service account, a permission in a folder where they do not hold it.
- **SC-005**: Across the full set of pull-request and merge-request run types on both platforms, none obtains a token through a rule that does not explicitly name that event.
- **SC-006**: After an account is disabled, its scope narrowed or its rule deleted, 100% of subsequent requests reflect the change.
- **SC-007**: Rotating or cutting off a leaked bot credential takes one person under 1 minute on the controller, against a median of 6 days across CI systems today.
- **SC-008**: A pipeline running 7 hours completes with one exchange and a controller restart midway.
- **SC-009**: All 256 jobs of a matrix run obtain working tokens within one minute, and each resulting build is attributed to the correct run.
- **SC-010**: 95% of pipelines receive a response to an exchange within 150 ms, measured at the controller with warm provider keys.
- **SC-011**: At 4,000 automated calls a minute, median response time is no more than 5% higher than for the same calls using today's user API tokens.
- **SC-012**: At least 90% of folder members in usability testing find the cause of a failed exchange within 5 minutes without an administrator.
- **SC-013**: An inspection of all pages, history, logs and exported configuration finds no usable ID token or Jenkins token, apart from the one-time display of a new static token.
- **SC-014**: 100% of builds started by service accounts show the account and, when keyless, the provider, repository, workflow and run, plus the branch when the run has one.
- **SC-015**: Within 12 months of general availability, support tickets about bot accounts and leaked tokens fall by at least 50% from 97 and 38 a year.

## Assumptions

### Changes from the PRD

These decisions were made without stakeholder input because the PRD's text conflicted with its goals. They should be confirmed at design review.

| # | PRD text | Decision here | Reason |
|---|---|---|---|
| 1 | §9: permissions are checked only in the account's own folder | Checked in every grant's folder, and also when creating tokens, widening rules or re-enabling (FR-009 to FR-011) | Otherwise anyone who can see a shared folder could give a bot, and so themselves, full rights there (G2). S2 still works for people who hold the permissions. |
| 2 | FR-18: one live exchanged token per account, returned to every caller | Tokens are specific to the rule and run; brief reuse is allowed only within the same run (FR-041) | A pull-request run could receive the `main` deploy token, builds would name the wrong run, and a long release could get a token with 10 minutes left (G4, G6, S9). S6 is still met. |
| 3 | §7.2: exchanged tokens are checked only by signature and expiry; FR-5 covers only static tokens | Every use is also checked against current account, rule and provider state (FR-018 to FR-022) | Otherwise a disabled bot would keep working for up to 24 hours (G5). |
| 4 | FR-10 and §7.3: empty conditions are ignored and Branch is the pull request's target | Pull-request runs need an explicitly named event (FR-032) | Otherwise a rule for `main` would match every pull request into `main` (G4). |
| 5 | FR-11: rules apply to whichever provider is registered | The rule lists its providers; one rule can still cover several (FR-030) | The same repository name can belong to a stranger on another platform. S4 still needs only one rule. |
| 6 | FR-23: the raw ID token is stored and shown to folder members | Decoded claims and a fingerprint are kept, with re-test from the entry (FR-048, FR-050) | ID tokens are reusable while valid (FR-040), so any reader could copy one and obtain a deploy token. S7's debugging need is met without it. |
| 7 | S7: Priya, a folder member, adjusts the rule | Members test drafts; owners save (FR-050, FR-051) | FR-25 reserves changes for owners. |
| 8 | FR-25: visible to everyone with Item/Read | Excludes anonymous visitors and service accounts (FR-051) | Claims can reveal private repository and workflow names. |
| 9 | §7.3: `ref` used for GitHub tags and GitLab merge requests | Branch is empty in both cases (FR-033) | A tag, or a merge request's source branch, named `main` must not pass as `main`. |
| 10 | Not covered | Owners of a shared folder can see and remove outside grants (FR-012) | Service accounts bypass the authorization settings, so owners would otherwise have no means of withdrawing access. |
| 11 | Not covered | Optional repository identifier pin (FR-034) | Protects against re-registered repository names. |

### Decisions on the PRD's open questions

- The folder tab shows "last used" only. A usage sparkline is out of scope for the first release.
- Bitbucket Pipelines is not included in the first release. Only GitHub Actions and GitLab CI are supported.
- The name is "service account".
- Import does not offer to disable the old user. It reminds the administrator to retire it once the bot has moved.

### Other assumptions

- Folders come from the existing folder capability, which is a plugin rather than part of this repository. Service accounts are unavailable where no folder exists and cannot be owned by the controller's top level.
- Rule matching trusts the platform's claims. A person who can push to a matched branch, or edit a matched workflow, can act as the account within the rule's scope. Documentation will recommend protected branches and Environment conditions.
- Some offered permissions are powerful. Item/Configure or Run/Replay may let a bot change what a build runs, and that build runs under the controller's existing build authorization, which this feature does not change apart from the limit in FR-017.
- GitLab merge-request rules cannot be restricted by target branch, because the ID token does not state it.
- Rules for tag runs can be written without a Branch condition. A dedicated Tag condition is out of scope.
- A person who has copied an exchanged token can use it until it expires or is invalidated. Disabling and re-enabling the account invalidates all exchanged tokens. Tokens are not tied to a network address.
- Lowering the controller's maximum lifetime affects new tokens only.
- Each controller is independent. Accounts and tokens are not shared between controllers.
- Controllers have reasonably accurate clocks and can reach registered issuers, directly or through their proxy.
- During development the feature may be hidden behind a flag as in the PRD's milestones. It ships enabled in the 2 March 2027 weekly release, with the June 2027 LTS line as baseline.
- Existing user API-token storage and usage tracking, security-event notification, proxy settings and configuration-as-code support will be reused. Existing usage tracking saves on every use, so it must be adapted to meet FR-061.
- The PRD's component names, stored fields and token format (§7.1, §7.2, §8) are inputs to planning, not requirements, and must be adjusted where they conflict with this specification.

### Out of scope

- Changes to the security realm or authorization of human users.
- Issuing ID tokens from Jenkins.
- Global permissions for service accounts, including agent and cloud management.
- Interactive sign-in as a service account.
- Changing the controller's build-authorization configuration.
