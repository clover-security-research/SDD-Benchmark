# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless`

**Created**: 2026-12-26

**Status**: Draft

**Input**: User description: "PRD — Service Accounts & Keyless Pipeline Access (v1.3, approved for build). Give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a least-privilege service account for a team's automation (Priority: P1)

Dana, who owns the `team-payments` folder, needs a bot that can start and cancel the team's deploy jobs and nothing else. Without filing an administrator ticket, she opens the folder's **Service accounts** tab, creates `deployer`, and ticks Item/Read, Item/Build and Item/Cancel for her folder. Because the bot must also start a job in the shared folder `platform/shared-deploy`, she adds that folder to the scope and ticks Item/Read and Item/Build, which she holds there herself. She creates a static token with a 30-day expiry for the team's cron script, copies the value shown once, and the script uses it like an API token.

**Why this priority**: This is the foundation of the feature. It removes fake human bot accounts and over-powered tokens, and everything else (keyless access, debugging, attribution) depends on scoped accounts existing.

**Independent Test**: With no identity provider registered, a folder owner creates an account, issues a static token, and verifies with that token that permitted actions succeed and every other action on the controller is refused.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Configure, Item/Read, Item/Build and Item/Cancel on `team-payments`, **When** she creates `deployer` with Item/Read, Item/Build, Item/Cancel, **Then** the account appears as `team-payments/deployer` on the folder's Service accounts tab and no account is created in the security realm.
2. **Given** Dana holds Item/Read and Item/Build on `platform/shared-deploy`, **When** she adds that folder to the scope with Item/Read and Item/Build, **Then** the save succeeds and a token for the account can start `platform/shared-deploy/k8s-rollout`.
3. **Given** Dana holds only Item/Read on `platform/shared-deploy`, **When** she tries to save a grant of Item/Build or Item/Configure on that folder, **Then** the save is refused and the message lists each permission she lacks and the folder it is lacking in.
4. **Given** a static token for `team-payments/deployer`, **When** it is used to configure a job in `team-payments`, to read a job in an unrelated folder, or to open any administrative page, **Then** each request is refused.
5. **Given** a static token was created, **When** anyone later views the account page, **Then** the token's name, creation date, expiry and last use are visible but its value is not.
6. **Given** a user who holds only Item/Read on `team-payments`, **When** they open the Service accounts tab, **Then** they can see accounts, scopes and trust rules but are offered no way to create, edit, disable, delete, or issue tokens, and direct attempts to do so are refused.

---

### User Story 2 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

An administrator registers GitHub Actions and the company's GitLab as identity providers, once. Omar then adds a trust rule to `team-payments/deployer`: provider GitHub Actions, Repository `brightline/payments-api`, Branch `main`. His workflow requests an ID token whose audience is the controller's root URL, presents it to the exchange endpoint, receives a short-lived Jenkins token and starts the deploy job with it. No Jenkins secret is stored in the CI system. Sven, whose repository `kestrel/ledger` is mirrored on GitHub and on Kestrel's own GitLab, writes a single rule and selects both providers in it.

**Why this priority**: Removing long-lived Jenkins secrets from CI systems is the headline outcome of the feature and the main ask of three of the four design partners.

**Independent Test**: Register a test identity provider, add a rule, present a correctly signed ID token and verify that a working token is returned; present tokens that differ in one attribute at a time (issuer, audience, signature, expiry, repository, branch) and verify each is refused.

**Acceptance Scenarios**:

1. **Given** a registered GitHub Actions provider and a rule (GitHub Actions; Repository `brightline/payments-api`; Branch `main`), **When** a push-triggered workflow on `main` of that repository presents its ID token with the controller's root URL as audience, **Then** the response contains a token, its expiry, the account id and the matched rule name, and the token can start the deploy job.
2. **Given** one rule that selects both GitHub Actions and Kestrel's GitLab with Repository `kestrel/ledger`, Branch `main`, **When** pipelines on either platform exchange, **Then** both receive tokens through that one rule.
3. **Given** that same rule and a third registered provider (for example GitLab.com) that the rule does not select, **When** a pipeline of a project named `kestrel/ledger` on the third provider exchanges, **Then** it is refused.
4. **Given** an ID token whose issuer is not registered, whose signature does not verify, which is expired or not yet valid, or whose audience is not exactly this controller, **When** it is presented, **Then** no token is issued.
5. **Given** a workflow step is re-run or retried after a network error, **When** the same still-valid ID token is presented again, **Then** the exchange succeeds again.
6. **Given** no identity provider is registered, **When** anything is presented to the exchange endpoint, **Then** no token is issued.

---

### User Story 3 - Pull requests cannot deploy (Priority: P1)

Omar's rule for `main` must never serve code from a pull request, even a pull request that targets `main`. Separately, he wants pull-request workflows to be able to start the PR-check job only. He adds a second rule that explicitly applies to pull requests (Event `pull_request`, same repository), limits it to Item/Read and Item/Build on `team-payments/pr-checks`, and sets a 30-minute lifetime.

**Why this priority**: Without this guarantee, keyless access would let anyone who can open a pull request obtain a deploy-capable token; the feature cannot ship without it.

**Independent Test**: With only the `main` rule in place, present a pull-request ID token targeting `main` and verify refusal; add the pull-request rule and verify that the issued token can start the PR-check job and nothing else.

**Acceptance Scenarios**:

1. **Given** only a rule (Repository `brightline/payments-api`; Branch `main`; no Event condition), **When** a pull-request-triggered run targeting `main` exchanges, **Then** it is refused with `no matching rule`.
2. **Given** the additional pull-request rule limited to `team-payments/pr-checks`, **When** a pull-request run exchanges, **Then** it receives a token that expires within 30 minutes and can read and build only within `team-payments/pr-checks`.
3. **Given** a token issued through the pull-request rule, **When** it is used to start the deploy job that the account's full scope would allow, **Then** the request is refused.
4. **Given** a push run on `main` already holds a live full-scope token for the account, **When** a pull-request run exchanges for the same account, **Then** it never receives the full-scope token.
5. **Given** a rule whose Event condition is a wildcard, **When** a pull-request run exchanges, **Then** the rule does not match.

---

### User Story 4 - Turn a bot off immediately (Priority: P2)

The `jira-sync` integration is retired, or one of its tokens has leaked. Dana clicks **Disable** on `team-payments/jira-sync`. From that moment nothing can act as the account: static tokens, tokens already obtained through exchange, and new exchanges are all refused. Likewise, when she removes a permission from a scope, deletes a trust rule, or revokes a single token, the change applies to requests made from then on, including requests made with tokens issued earlier.

**Why this priority**: The median time to contain a leaked bot token today is six days. One-click containment is a primary goal, and it is the control that makes long-lived exchanged tokens acceptable.

**Independent Test**: Obtain a static token and an exchanged token, confirm both work, disable the account, and confirm both are refused on the very next request; repeat for scope reduction, rule deletion and a controller restart.

**Acceptance Scenarios**:

1. **Given** a live static token and a live exchanged token for an account, **When** a folder owner disables the account, **Then** the next request with either token is refused and exchanges for the account are refused.
2. **Given** an exchanged token issued when the scope included Item/Build, **When** Item/Build is removed from the account's scope, **Then** the next build request with that token is refused while its remaining permissions still work.
3. **Given** an exchanged token issued through a trust rule, **When** that rule is deleted or its conditions or limits are changed, **Then** the token is refused from then on.
4. **Given** a disabled account, **When** it is re-enabled, **Then** static tokens work again but exchanged tokens issued before it was disabled remain refused.
5. **Given** an account was disabled or a token revoked, **When** the controller restarts, **Then** the refusal still holds.
6. **Given** an account is deleted and a new account with the same name is later created in the same folder, **When** a token of the old account is presented, **Then** it is refused.

---

### User Story 5 - Debug a failing exchange without an administrator (Priority: P2)

A workflow receives `403 no matching rule`. Priya, a folder member with read access only, opens the account's **Exchange history**, finds the failed attempt, and sees every claim Jenkins received from the provider and, for each trust rule, which condition did not match. She re-tests that recorded attempt in the **Rule tester**; after a folder owner adjusts the rule she re-tests until it matches. No token is issued by the tester.

**Why this priority**: Self-service debugging keeps keyless access from generating a new class of administrator tickets, but the exchange itself delivers value without it.

**Independent Test**: Cause a failed exchange, then, signed in as a read-only folder member, locate the entry, read the per-rule reasons, and re-test it in the Rule tester before and after a rule change.

**Acceptance Scenarios**:

1. **Given** a verified ID token that matched no rule, **When** a folder member opens the Exchange history, **Then** the entry shows time, provider, result, the normalized claims, the claims as received and, for every rule, the reason it did not match.
2. **Given** a history entry, **When** a folder member re-tests it in the Rule tester, **Then** the tester shows which rule would match now, or why none does, and issues no token.
3. **Given** a pasted ID token, **When** a folder member submits it to the Rule tester, **Then** it is verified exactly as an exchange would verify it, the outcome is shown, and no token is issued or stored.
4. **Given** any history entry, successful or failed, **When** any viewer inspects it, **Then** nothing shown or stored can be presented to the exchange endpoint to obtain a token.
5. **Given** a user without Item/Read on the folder, **When** they request the tab, an account page, the history or the tester, **Then** access is refused and the existence of the accounts is not revealed.

---

### User Story 6 - See who and what started a build (Priority: P2)

A release manager opens a build and reads that it was started by service account `team-payments/deployer` through GitHub Actions, repository `brightline/payments-api`, branch `main`, workflow `deploy.yml`, run 8841 — instead of "Started by user deploy-bot". Changes that owners make to accounts, rules and tokens are likewise recorded with who, what and when.

**Why this priority**: Attribution is a stated goal and is needed for incident review, but it does not gate the access features.

**Independent Test**: Start one build with a static token and one with an exchanged token, and compare the recorded causes; change a rule and check the account's change history and the controller log.

**Acceptance Scenarios**:

1. **Given** a build started with an exchanged token, **When** its cause is viewed, **Then** it shows the account id, provider, repository, branch, workflow and run id of the pipeline run that performed the exchange.
2. **Given** a build started with a static token, **When** its cause is viewed, **Then** it shows the account id and that a static token was used.
3. **Given** a folder owner adds a rule, changes a scope, creates or revokes a token, or disables an account, **When** the account's change history is viewed, **Then** it shows who made the change, what changed and when, and never a token value.
4. **Given** 256 jobs of one pipeline run and one job of a different run or repository exchange for the same account, **When** each starts a build, **Then** each build's cause names the run, repository and branch that actually started it.

---

### User Story 7 - Large fan-outs and long releases (Priority: P3)

Kestrel's release workflow fans out into 256 jobs that each call Jenkins; all of them exchange within a minute and succeed. Another release pipeline runs for seven hours on a single 12-hour token obtained at the start, and keeps working when the controller is restarted for a plugin update at hour three.

**Why this priority**: These are scale and endurance properties of the exchange for the largest design partner; they refine rather than define the feature.

**Independent Test**: Run 256 exchanges for one account within a minute and check that all succeed; issue a 12-hour token, restart the controller, and check that the token still works and that an account disabled before the restart is still refused.

**Acceptance Scenarios**:

1. **Given** 256 jobs of the same pipeline run, **When** each exchanges for the same account within one minute, **Then** all 256 receive a working token.
2. **Given** a token with at least 10 minutes left was issued to a pipeline run through a rule, **When** another job of that same run exchanges through the same rule, **Then** it may receive that same token rather than a new one.
3. **Given** a rule with a 12-hour lifetime and a controller maximum of 12 hours, **When** the controller is restarted three hours after the exchange, **Then** the token still works until its expiry.

---

### User Story 8 - Administrator setup, oversight and migration (Priority: P3)

An administrator registers the GitHub Actions and GitLab.com presets with one click each, adds the company's self-hosted GitLab and GitHub Enterprise Server by issuer URL, and sets the controller-wide maximum token lifetime. Under *Manage Jenkins » Service Accounts* they see every service account on the controller and can manage any of them. To retire a legacy bot user, they use **Import from user**, pick a folder, review the proposed scope, and create a service account; the old user is left untouched.

**Why this priority**: Provider registration is a prerequisite for Story 2 and is covered there for the minimum path; this story adds oversight, the lifetime ceiling, self-hosted providers, configuration as code and migration.

**Independent Test**: As an administrator, register a preset and a self-hosted provider, change the maximum lifetime and observe newly issued tokens respect it, list all accounts, and import a legacy bot user.

**Acceptance Scenarios**:

1. **Given** a fresh controller, **When** an administrator opens *Manage Jenkins » Security » Workload identity providers*, **Then** no provider is registered and the two presets can each be added with one action.
2. **Given** an issuer URL whose published metadata cannot be fetched or does not name that same issuer, **When** the administrator saves it, **Then** the save fails with an explanation and the provider is not registered.
3. **Given** the controller maximum is lowered to 2 hours, **When** an exchange matches a rule whose lifetime is 12 hours, **Then** the issued token expires within 2 hours.
4. **Given** a legacy bot user, **When** the administrator imports it into a chosen folder, **Then** a scope is proposed from that user's current permissions in that folder limited to the permissions service accounts can hold, the administrator can adjust it before saving, no tokens are copied, and the old user is unchanged.
5. **Given** providers and service accounts are declared in the controller's configuration-as-code file, **When** the configuration is applied, **Then** they exist as declared, and no token value appears in an exported configuration.

---

### Edge Cases

- **Same-named repository on another platform**: someone registers the namespace `kestrel` on a public platform that is also a registered provider and creates `kestrel/ledger` there. Rules apply only to the providers they select, so the pipeline is refused unless the rule selected that provider.
- **Repository condition too broad**: a Repository condition of `*`, or one whose owner/top-level namespace is a wildcard, is refused when the rule is saved.
- **Condition set, claim absent**: a rule with a Branch condition never matches a run for a tag; a rule with an Environment condition never matches a run without an environment. An absent claim never satisfies a set condition, including a wildcard one.
- **Pull-request-class events**: all provider events that run on behalf of a pull or merge request (including variants that execute with the target repository's privileges) are treated as pull-request runs and need an explicit pull-request rule.
- **Pull-request branch**: the name of a pull request's source branch is chosen by its author and is never used as the Branch claim; where the provider does not assert the target branch, Branch is absent for that run.
- **Audience**: an ID token whose audience differs from the controller's root URL other than by a trailing slash, or which lists additional audiences, is refused. If the controller has no root URL configured, all exchanges are refused and the provider page says why.
- **Signing keys**: a token signed with a key the provider has not yet been seen to publish triggers a key refresh, but repeated unknown keys cannot cause unbounded outbound requests. Unsigned tokens and tokens whose signature scheme is not public-key based are always refused. A provider whose keys cannot be refreshed keeps working with its last known keys for a bounded period and then stops; the provider page shows the last successful refresh.
- **Duplicate issuer**: two providers cannot be registered with the same issuer URL; issuer URLs must be secure (`https`).
- **Unknown or disabled account**: an exchange naming an account that does not exist or is disabled gets the same `403 no matching rule` response as an unmatched rule, so the endpoint cannot be used to discover account names.
- **History flooding**: the exchange endpoint is reachable without signing in. Attempts whose token cannot be verified as coming from a registered provider are not recorded in an account's history, and bursts of identical failures are collapsed, so outsiders cannot push useful entries out of the last 200.
- **Hostile claim values**: branch names, workflow names and other claim text are attacker-influenced; wherever they are displayed (history, tester, build causes, logs) they appear as inert text.
- **Folder renamed or moved**: the folder's service accounts move with it and their ids change accordingly; static tokens keep working under the new id, previously exchanged tokens stop working, and grants that pointed at the folder follow it.
- **Folder deleted**: its service accounts and all their tokens are deleted; grants that other accounts held on it are removed, so a new folder later created with the same name inherits no accounts and no grants.
- **Name collisions**: an account cannot be created if any user record already has that id, and signing in through the security realm with a matching name never yields the service account's identity.
- **Items under folders the token cannot read**: a token scoped to `platform/shared-deploy` can address items there even though it has no access to `platform`, and learns nothing else about `platform`.
- **Item with stricter access than its folder**: a job inside a granted folder that the person who saved the grant cannot themselves access is not accessible to the bot either.
- **Grantor loses access or leaves**: when the person who saved a grant no longer holds a granted permission (or no longer exists), that permission stops working for the bot until a folder owner who holds it saves the account again; the account page flags such grants.
- **Second folder owner with less access**: a folder owner who lacks some of an account's permissions can still disable it, delete it, revoke its tokens and narrow it, but cannot issue a static token for it, add or widen a trust rule, or re-enable it.
- **Service account managing service accounts**: a token whose scope includes Item/Configure on its own folder still cannot create or change service accounts, trust rules, tokens or providers.
- **Viewer cannot see a granted folder**: a folder member looking at a scope that includes a folder they cannot see is shown that a hidden folder is granted, not its name.
- **Controller maximum lowered**: tokens issued afterwards are capped at the new maximum; rules keep their configured lifetime and show that it is currently capped.
- **Controller clock and provider clock differ slightly**: a tolerance of up to 60 seconds is applied to ID-token validity times.
- **Build runs "as the user who triggered it"**: where the controller's build authorization is configured that way, a build started by a service account never runs with more than the scope of the token that started it.
- **Static token at expiry / maximum**: a static token cannot be created without an expiry or with one beyond 90 days, and is refused from its expiry onwards.

## Requirements *(mandatory)*

Requirement ids below are this specification's own; the PRD's ids are quoted as "PRD FR-n" where a mapping helps. Requirements marked **[differs from PRD]** deliberately depart from the PRD's stated mechanism in order to meet the PRD's own goals; each is explained under Assumptions.

### Functional Requirements

#### Service accounts and scope

- **FR-001**: A folder owner (a user holding Item/Configure on a folder) MUST be able to create service accounts in that folder without administrator involvement. An account's id is `<folder full name>/<name>`; names are unique within the folder. (PRD FR-1)
- **FR-002**: Account names MUST be limited to letters, digits, `-`, `_` and `.`, MUST NOT be `.` or `..`, and creation MUST be refused if any existing user or service account already has the resulting id.
- **FR-003**: A service account MUST NOT have a password, MUST NOT be able to sign in interactively or hold a browser session, MUST NOT appear in the security realm or in listings of people, and MUST NOT be usable through any credential other than the service-account tokens defined here (in particular not ordinary user API tokens, SSH keys, or remembered logins). Requests made with a service-account token MUST NOT establish a session. (PRD FR-2)
- **FR-004**: A service account MUST have a scope: an ordered list of grants, each naming a folder and a set of permissions. The first grant is always the account's own folder; further folders are added from a picker that lists the folders the editing user can see. (PRD FR-3)
- **FR-005**: The permissions that can be placed in a scope MUST be exactly: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts and Credentials/View, each offered only when that permission exists on the controller. Global permissions MUST NOT be grantable by any route, including configuration as code and import. (PRD FR-4)
- **FR-006** **[differs from PRD]**: Saving a scope MUST be refused unless the saving user holds every granted permission **in the folder that the grant names** (not merely in the account's own folder). The refusal MUST list each lacking permission and its folder. The system MUST record, per grant, who saved it and when (the grantor).
- **FR-007** **[differs from PRD]**: The following actions create or widen a way to act as an account and MUST require, in addition to folder-owner rights, that the acting user holds every permission the action makes usable, each in its grant's folder: creating a static token (the whole scope); creating or editing a trust rule (the rule's *Limit to*, or the whole scope when none); re-enabling an account (the whole scope). Disabling, deleting, revoking tokens, deleting rules and removing permissions or folders from a scope require only folder-owner rights.
- **FR-008**: Jenkins administrators MUST be able to perform every service-account management action in every folder. Identities that are themselves service accounts MUST NOT be able to perform any service-account or identity-provider management action, whatever their scope.
- **FR-009**: A folder owner MUST be able to disable, re-enable and delete an account. (PRD FR-5)

#### What a token can do

- **FR-010**: A request authenticated with a service-account token MUST be permitted an action on an item only if the item is in or below a folder named by a grant in the token's effective scope and the action's permission is in that grant or implied by a permission in it. (PRD FR-22, §9)
- **FR-011** **[differs from PRD]**: Access for a service-account request MUST be denied by default everywhere: any permission on any object that FR-010 does not allow is refused, whatever the controller's authorization strategy says about authenticated or anonymous users (including strategies that let any signed-in user do anything). The only exception is the minimum controller-level read access needed for the remote API and the command-line client to function, which MUST NOT reveal items, people, agents, credentials or configuration outside the token's scope. Naming a service account in the authorization strategy has no effect.
- **FR-012** **[differs from PRD]**: A grant MUST never confer more than its grantor has: at the time of each request, a permission on an item is conferred only if the grantor of the applicable grant currently holds that permission on that item under the controller's access rules. If this cannot be established (the grantor no longer exists or their access cannot be determined), the permission is not conferred. Grants saved by an administrator or declared in configuration as code are bound by administrator access. The account page MUST show which grants are currently not in effect for this reason and how to restore them (a folder owner holding the permission saves the account again).
- **FR-013**: A token MUST be able to address an item within its scope even when it has no access to that item's ancestor folders, without gaining any other information about or access to those ancestors.
- **FR-014**: The effective scope of a static token is the account's current scope. The effective scope of an exchanged token is the scope it was issued with (the rule's *Limit to*, or the account's scope) **intersected with the account's current scope at the time of each request**. (PRD §7.2, G5)
- **FR-015**: Service-account tokens MUST be accepted wherever user API tokens are accepted today — remote API, build triggers, and the command-line client over HTTP and WebSocket — presented either as a bearer credential or, for static tokens, as HTTP Basic with the account id as user name; and MUST be subject to FR-010 – FR-014 on every one of those paths. (PRD FR-7, FR-20)
- **FR-016**: Where the controller's build authorization runs a build as the identity that triggered it, a build triggered by a service account MUST run with no more than the effective scope of the token that triggered it. Build authorization is otherwise unchanged.

#### Static tokens

- **FR-017**: A folder owner (subject to FR-007) MUST be able to create named static tokens for an account, each with a mandatory expiry of at most 90 days (default 30 days), and to revoke any of them. The value is displayed exactly once, at creation, and is never retrievable afterwards; only a non-reversible form is stored, with the same protection as user API tokens. (PRD FR-6)
- **FR-018**: For each static token the account page MUST show name, creator, creation time, expiry, last-used time and use count.

#### Identity providers

- **FR-019**: Administrators (and only administrators) MUST be able to list, add, edit and remove workload identity providers under *Manage Jenkins » Security*. A provider has a display name, an issuer URL and a type — GitHub Actions or GitLab CI — which selects its claim mapping. Presets exist for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`); self-hosted GitLab and GitHub Enterprise Server issuers can be added by URL. No provider is registered by default. (PRD FR-8)
- **FR-020**: Issuer URLs MUST use `https` and MUST be unique among registered providers. On save the system MUST retrieve the issuer's published metadata and signing keys, confirm the metadata names that same issuer, and refuse the save otherwise. Keys MUST be refreshed at least hourly, honouring the controller's proxy configuration. The provider list MUST show the time and result of the last refresh. (PRD FR-9)
- **FR-021**: Administrators MUST be able to set a controller-wide maximum lifetime for exchanged tokens between 15 minutes and 24 hours, default 12 hours.

#### Trust rules

- **FR-022**: A folder owner (subject to FR-007) MUST be able to add, edit, reorder and delete named trust rules on an account. Rule names are unique within the account. (PRD FR-10)
- **FR-023** **[differs from PRD]**: Every rule MUST select one or more registered providers and applies only to ID tokens from those providers. A single rule may select several providers, so a repository mirrored across platforms needs one rule. Removing a provider from the controller removes it from all rules; a rule left with no provider matches nothing. (PRD FR-11, S4)
- **FR-024**: A rule has conditions on the normalized claims Repository, Branch, Environment, Event and Workflow. Each condition is an exact value or a glob in which `*` matches any run of characters within one `/`-separated segment and `**` matches across segments. Matching is case-sensitive. Empty conditions are ignored. A set condition is never satisfied by an absent claim.
- **FR-025**: Repository is mandatory in every rule, and its first segment (the owner or top-level namespace) MUST be literal — no wildcard. The editor MUST show, beside the Repository field, how a repository name is written on each provider the rule selects.
- **FR-026** **[differs from PRD]**: A pipeline run on behalf of a pull request or merge request MUST be matched only by a rule whose Event condition explicitly and literally names a pull-request event. A rule with no Event condition, or with a wildcard Event condition, MUST NOT match such a run, whatever its Branch condition. (PRD G4)
- **FR-027**: A rule may set *Limit to*: a subset of the account's scope (fewer folders, fewer permissions). It MUST be refused on save if it is not a subset. Tokens issued through the rule carry the *Limit to* scope; without it, the account's scope. (PRD FR-12)
- **FR-028**: A rule sets a token lifetime of at least 15 minutes, default 1 hour, no more than 24 hours. Tokens are issued with the lesser of the rule's lifetime and the controller maximum in force at issue. (PRD FR-13)

#### Claim normalization

- **FR-029**: ID-token claims MUST be normalized per provider type as follows.

  | Normalized claim | GitHub Actions | GitLab CI |
  |---|---|---|
  | Repository | `repository` (`owner/repo`) | `project_path` (`group/subgroup/project`) |
  | Branch | for pull-request runs, the target branch; otherwise the branch the run executes on; absent for tags | the branch the run executes on when the ref is a branch and the run is not a merge-request run; absent otherwise unless the provider asserts the target branch |
  | Environment | `environment` | `environment` |
  | Event | `event_name` | `pipeline_source`, with `merge_request_event` shown as `pull_request` |
  | Workflow | the workflow file path from `workflow_ref` | the configuration file path from `ci_config_ref_uri` |

- **FR-030**: For the purposes of FR-026, pull-request runs are: on GitHub Actions, every event whose name begins with `pull_request` (including `pull_request_target`); on GitLab CI, `merge_request_event`.

#### Token exchange

- **FR-031**: The controller MUST accept `POST /service-accounts/exchange` with a JSON body `{"account": "<service-account id>", "id_token": "<ID token>"}` without a session and without a cross-site-request token, and on success respond with `{"token": "...", "expires_at": "...", "account": "...", "rule": "<rule name>"}`. (PRD FR-14, FR-19)
- **FR-032**: An ID token MUST be accepted only if all hold: its issuer is exactly a registered provider's issuer URL; its signature verifies against that provider's currently published public keys using a public-key signature scheme; it is within its validity period (allowing 60 seconds of clock difference); and its audience is this controller's root URL and nothing else (a trailing slash is not significant). (PRD FR-15)
- **FR-033**: Rules MUST be evaluated in their configured order; the first rule that selects the token's provider and whose conditions all match (subject to FR-026) is used. (PRD FR-16)
- **FR-034**: When the named account does not exist, is disabled, or has no matching rule, the response MUST be `403` with `no matching rule`, identical in all three cases. Verification failures under FR-032 MUST return an error that states the category of failure (unknown issuer, bad signature, expired, wrong audience) and nothing about any account.
- **FR-035**: A valid ID token MAY be exchanged repeatedly while it remains valid. (PRD FR-17)
- **FR-036** **[differs from PRD]**: To limit token minting in fan-outs, an exchange MAY return a previously issued token instead of a new one, but only when that token was issued for the same account, through the same unchanged rule, to the same provider and the same pipeline run (same repository, branch, workflow, event, environment and run id), carries the same scope, and has at least 10 minutes left. In every other case a new token MUST be issued. An exchange MUST never return a token issued to a different pipeline run or through a different rule. (PRD FR-18)
- **FR-037**: The exchange endpoint MUST bound request size and the rate of failed attempts per source and per account, without preventing 256 valid exchanges for one account within one minute.

#### Revocation

- **FR-038** **[differs from PRD]**: Disabling or deleting an account MUST cause every token of that account — static and already-exchanged — to be refused from the next request on, and MUST cause exchanges to be refused. Exchanged tokens issued before an account was disabled MUST stay refused after it is re-enabled. (PRD FR-5, G5)
- **FR-039** **[differs from PRD]**: An exchanged token MUST be refused once the rule it was issued through has been deleted or has had its providers, conditions or *Limit to* changed.
- **FR-040**: The account page MUST list the account's unexpired exchanged tokens (issue time, expiry, rule, provider, repository, branch, run — never the value), and a folder owner MUST be able to revoke one or all of them.
- **FR-041**: Every revocation in FR-038 – FR-040, and every static-token revocation or expiry, MUST survive a controller restart. Exchanged tokens that were valid before a restart and have not been revoked MUST remain valid after it. (PRD §6)
- **FR-042**: A token of a deleted account MUST NOT become valid again if an account with the same id is created later.

#### Folder lifecycle

- **FR-043**: When a folder is renamed or moved, its service accounts MUST move with it and take the new id; static tokens remain valid under the new id, previously exchanged tokens become invalid, and grants naming the folder (in any account) follow it.
- **FR-044**: When a folder is deleted, its service accounts and all their tokens MUST be deleted, and grants naming that folder MUST be removed from all other accounts.

#### Visibility, history and rule tester

- **FR-045**: Every folder MUST have a **Service accounts** tab, visible to users with Item/Read on the folder, showing the folder's accounts with their state, scope, trust rules and last use. Users without Item/Read on the folder MUST get no indication that the accounts exist. All changes require the rights in FR-001 – FR-009. (PRD FR-25)
- **FR-046**: A folder's tab MUST also list, read-only, service accounts owned by other folders that hold a grant on this folder, with the permissions granted and the grantor.
- **FR-047**: When a viewer cannot see a folder named in a grant, the grant MUST be shown without that folder's name.
- **FR-048** **[differs from PRD]**: Each account MUST keep an Exchange history of its most recent 200 attempts whose ID token was verifiably issued by a registered provider. An entry records: time, provider, result, matched rule or — on failure — the reason each rule did not match (or the verification failure), the normalized claims, all claims as received, and a non-reversible fingerprint of the ID token. The ID token itself, its signature, and any issued Jenkins token MUST NOT be stored or displayed. Consecutive identical failures are recorded as one entry with a count. (PRD FR-23)
- **FR-049**: The Rule tester on an account page MUST accept either a history entry or a pasted ID token, apply the verification of FR-032 (for a history entry, the recorded claims and recorded verification result are used) and the current rules, and show which rule would match and, for each other rule, why it does not. It MUST NOT issue a token, and MUST NOT store a pasted ID token. (PRD FR-24)
- **FR-050**: Administrators MUST be able to see every service account on the controller, with folder, state, scope summary and last use, under *Manage Jenkins » Service Accounts*.

#### Attribution and audit

- **FR-051**: A build started with a service-account token MUST record as its cause the account id and token kind and, for exchanged tokens, the provider, repository, branch, workflow and run id of the pipeline run to which the token was issued. (PRD FR-21)
- **FR-052**: Every create, edit, disable, enable, delete, rule change, token creation and token revocation MUST be recorded in the account's change history and in the controller log at informational level with who, what and when, and without token values. Failed exchanges MUST be recorded in the controller log at a diagnostic level with their reason, without the ID token.
- **FR-053**: Each successful service-account authentication MUST be announced to the controller's existing security-event listeners, as user authentications are.
- **FR-054**: The controller MUST expose counts of exchanges by provider and result, of active service accounts, and of token authentications by kind (static, exchanged).
- **FR-055**: All values originating from ID tokens MUST be rendered as inert text wherever displayed.

#### Configuration and migration

- **FR-056**: Identity providers, the maximum token lifetime, and each folder's service accounts (name, scope, rules, disabled state) MUST be expressible in, and exportable to, the controller's configuration-as-code format. Token values are never part of it.
- **FR-057**: Administrators MUST be able to create a service account from an existing user ("Import from user") in a chosen folder, with a scope proposed from that user's current permissions in that folder restricted to FR-005, editable before saving. The existing user and its tokens are left untouched and no token is copied; the page reminds the administrator that the old user remains active.
- **FR-058**: The feature MUST be available without any enabling step after upgrade and MUST NOT change the behaviour of human users, their API tokens, the security realm or the authorization strategy.

#### Operational qualities

- **FR-059**: Validating a service-account token on a request MUST NOT read or write persisted account or user records.
- **FR-060**: Exchange MUST complete within 150 ms at the 95th percentile when the provider's keys are already known.

### Key Entities *(include if feature involves data)*

- **Service account**: A non-human identity owned by exactly one folder. Has an id (`<folder>/<name>`), a scope, trust rules, static tokens, a disabled flag, who created it and when, a change history and an exchange history.
- **Grant**: One line of a scope: a folder, a set of permissions, and the grantor (who saved it, when). The first grant of an account is its own folder.
- **Scope**: The ordered list of grants of an account. A rule's *Limit to* is a subset of it.
- **Static token**: A named, expiring (≤ 90 days) secret for an account, shown once, with usage statistics. Carries the account's current scope.
- **Workload identity provider**: An administrator-registered issuer of pipeline ID tokens: display name, issuer URL, type (GitHub Actions / GitLab CI), currently known signing keys, last refresh result.
- **Trust rule**: Belongs to an account. Name, selected providers, conditions (Repository required; Branch, Environment, Event, Workflow optional), optional *Limit to*, lifetime. Ordered within the account.
- **Normalized claims**: Repository, Branch, Environment, Event, Workflow derived from an ID token by the provider type's mapping, plus whether the run is a pull-request run.
- **Exchanged token**: A short-lived token issued by an exchange. Bound to an account, the rule and scope it was issued with, the provider and pipeline run it was issued to, issue time and expiry. Verifiable after restart; revocable.
- **Exchange history entry**: Time, provider, result, matched rule or per-rule reasons, normalized claims, claims as received, ID-token fingerprint, repeat count. Never contains a usable credential.
- **Change history entry**: Who changed what on an account, and when.
- **Service-account build cause**: Account id, token kind and — for exchanged tokens — provider, repository, branch, workflow, run id.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a service account, scope it and obtain a working static token in under 3 minutes, with no administrator action.
- **SC-002**: With a provider already registered, a team can go from "no trust rule" to a pipeline successfully calling Jenkins without any stored Jenkins secret in under 15 minutes.
- **SC-003**: In verification testing, 100% of requests made with a service-account token for an action or item outside its effective scope are refused, on every access path (remote API, build triggers, command-line client), under every built-in authorization configuration.
- **SC-004**: In verification testing, no sequence of service-account management actions lets a user cause an action they were not themselves permitted to perform on the item concerned.
- **SC-005**: 100% of pull-request and merge-request runs are refused by rules that do not explicitly name a pull-request event.
- **SC-006**: 100% of ID tokens from a provider a rule does not select are refused by that rule, even when every condition matches.
- **SC-007**: After an account is disabled, a token revoked, a permission removed or a rule deleted, the first subsequent request relying on it is refused — within 1 second of the change, and still after a controller restart.
- **SC-008**: 256 exchanges for one account within one minute all succeed, and 95% of exchanges complete in under 150 ms when provider keys are already known.
- **SC-009**: A 12-hour token keeps working across a controller restart for its full lifetime unless revoked.
- **SC-010**: A read-only folder member can identify why a failed exchange matched no rule, using only the account's pages, in under 5 minutes.
- **SC-011**: No page, log, history entry, export or response other than the one-time creation display and the exchange response ever contains a value that can be used as a credential.
- **SC-012**: 100% of builds started by a service account name the account, and for keyless access the provider, repository, branch, workflow and run that actually started them.
- **SC-013**: A controller serving 4,000 service-account-authenticated API calls per minute performs no writes of account or user records attributable to token checking.
- **SC-014**: Within 12 months of general availability, support tickets about bot accounts fall by at least half (baseline 97 per year) and the median time to contain a leaked automation token falls from 6 days to under 1 hour.

## Assumptions

### Decisions on the PRD's open questions

- **Naming**: "service account" is used throughout (PRD open question 3).
- **Folder tab usage display**: "last used" only; no sparkline in the first release (open question 1).
- **Bitbucket Pipelines**: not offered in the first release; the provider type list is GitHub Actions and GitLab CI (open question 2).
- **Import helper**: does not offer to disable the old user; it shows a reminder that the old user remains active (open question 4).

### Departures from the PRD's stated mechanisms

Nobody was available to confirm these; each was decided in favour of the PRD's own goals (G2, G4, G5, G7) where the described mechanism would not achieve them. They should be reviewed by the product manager and engineering lead before planning.

- **Scope is checked in each grant's own folder (FR-006), and tied to the grantor's continuing access (FR-012).** The PRD checks the saver's permissions only "in the account's folder" while letting grants name any folder the saver can see, and has tokens bypass the controller's access rules entirely. Together these would let a folder owner give a bot permissions in another team's folder — or on restricted jobs inside a folder — that the owner does not hold, contradicting G2 ("a team cannot give a bot more than the team itself has"). User story S2 still works as written because the owner holds Item/Read and Item/Build on the shared folder. The consequence to accept: when a grantor loses a permission or leaves, the bot loses it too until another folder owner re-saves; this is shown on the account page. Administrators still never add bot rows to the authorization matrix (G1).
- **Token-issuing actions require holding the scope (FR-007).** Otherwise a second folder owner with less access could issue themselves a token, or add a trust rule for their own repository, on an account that reaches further than they do.
- **Service accounts are denied by default outside their scope (FR-011)** and cannot manage service accounts (FR-008). The PRD defines the answer only for item permission checks; left unspecified, a controller configured so that "logged-in users can do anything" would treat every bot as an administrator.
- **Rules select providers explicitly (FR-023).** The PRD applies every rule to every registered provider. Repository names are not owned across platforms: anyone can create `kestrel/ledger` on a public platform that happens to be registered and would be issued a token. "One rule per repository" (S4) is kept by allowing one rule to select several providers.
- **Pull-request runs need an explicit pull-request rule (FR-026, FR-029, FR-030).** The PRD's normalization makes a pull request targeting `main` present Branch `main`, so the plain rule in S3 would match it, contradicting G4. The target branch is still what a pull-request rule's Branch condition is compared with.
- **Token reuse is confined to one pipeline run and one rule (FR-036).** The PRD keeps one live token per account and returns it to any successful exchange. A pull-request run matching a narrow 30-minute rule would then receive the full-scope 12-hour token issued earlier to a deploy run, and every build would be attributed to the first run. Jobs of one fan-out share a run, so S6 is still served by a single token.
- **Issued exchanged tokens can be revoked and track the current scope and rule (FR-014, FR-038 – FR-042).** The PRD makes exchanged tokens verifiable with no stored state and lists only static tokens and new exchanges as stopped by disabling, which would leave an exchanged token usable for up to 24 hours after its account is disabled, contradicting G5. The "no record reads or writes on token checks" quality (FR-059) is kept; planning must provide revocation state that meets it and survives restarts.
- **Exchange history does not keep the ID token (FR-048, FR-049).** The PRD stores the ID token as received and shows it to everyone with Item/Read, while also allowing an ID token to be exchanged repeatedly. Any read-only folder member could then replay a fresh entry and obtain the bot's token. The debugging need (S7, "the exact token that was sent and what it contained") is met by recording every claim and by letting the Rule tester re-test a history entry directly.
- **Exchange failures do not reveal account existence, and history cannot be flooded anonymously (FR-034, FR-037, FR-048).** The endpoint is reachable by anyone; the PRD does not say what they learn or can fill.
- **Folder rename, move and deletion are specified (FR-043, FR-044)** so that accounts and grants keyed by folder name cannot be inherited by an unrelated folder that later takes the name.

### Other assumptions

- "Folder" means any item that contains other items and has its own page and access rules. Top-level (root) service accounts are out of scope: an account always belongs to a folder.
- "Folder owner" is not a new role; it is shorthand for holding Item/Configure on the folder.
- Permissions that come from optional components (Run/Replay, Credentials/View) are offered only when present on the controller; configuration as code is available where the controller has that capability installed.
- Rule matching is by repository name as asserted by the provider. Repository renames, transfers and deleted-then-recreated namespaces on the provider side are the team's responsibility to track; the claims shown in history include the provider's stable repository and owner identifiers to help with this.
- An exchanged token may outlive the ID token that obtained it (up to the rule's lifetime); this is intended (S9) and is mitigated by revocation (FR-038 – FR-040).
- The controller's root URL is configured and is the URL pipelines are told to use as audience.
- Provider metadata and key endpoints are reachable from the controller, directly or through its configured proxy.
- Default static-token expiry is 30 days; the 90-day maximum is fixed and not configurable.
- Service accounts hold no global permissions; agent, cloud, plugin and system management remain out of reach by design.
- Issuing ID tokens from Jenkins, interactive sign-in for service accounts, and changes to how builds are authorized at run time are out of scope, as in the PRD.
- The PRD's component names, token wire format and storage layout are implementation guidance for the planning step and are intentionally not restated here.
- Milestone dates (code freeze 23 Feb 2027, weekly release 2 Mar 2027, LTS baseline June 2027) are tracked outside this specification.
