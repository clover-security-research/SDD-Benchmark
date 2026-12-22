# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless-access`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Service Accounts & Keyless Pipeline Access' (v1.3, approved for build): give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Folder owner creates a scoped service account with a static token (Priority: P1)

Dana owns the `team-payments` folder. Without filing a ticket to a Jenkins administrator, she opens the folder's **Service accounts** tab, creates an account named `deployer`, and gives it Item/Read, Item/Build and Item/Cancel on her folder. She then adds a grant for the shared folder `platform/shared-deploy` (Item/Read, Item/Build), because her team's deploys start `platform/shared-deploy/k8s-rollout`. She creates a static token valid for 30 days, copies the value (shown only once) into her cron job, and the job starts the deploy jobs — and nothing else.

**Why this priority**: This is the core of the feature (goals G1 "bots are not people" and G2 "least privilege"). Every other story depends on service accounts and scopes existing, and it already removes the "admin ticket" and "over-powered token" problems on its own.

**Independent Test**: Create a service account in a folder with a limited scope, create a static token, and verify with that token that permitted actions (read, build) succeed and every other action (configure a job, act on an item outside the granted folders, global administration) is refused.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Configure, Item/Read, Item/Build and Item/Cancel on `team-payments`, **When** she creates service account `deployer` with those three permissions on `team-payments`, **Then** the account appears in the folder tab as `team-payments/deployer` and no administrator action was needed.
2. **Given** Dana holds Item/Read and Item/Build on `platform/shared-deploy`, **When** she adds that folder as a grant with Item/Read and Item/Build, **Then** the account can start `platform/shared-deploy/k8s-rollout`.
3. **Given** Dana holds only Item/Read on `platform/shared-deploy`, **When** she tries to grant Item/Build on that folder, **Then** saving fails and lists "Item/Build on platform/shared-deploy" as a permission she lacks.
4. **Given** a static token for `team-payments/deployer`, **When** a script uses it to start a job in `team-payments`, **Then** the build starts and its cause shows "Started by service account team-payments/deployer".
5. **Given** the same token, **When** the script tries to reconfigure a job in `team-payments`, read a job in `team-other`, or perform any global administrative action, **Then** each request is refused.
6. **Given** Dana creates a static token, **When** the creation dialog closes, **Then** the token value can never be displayed again by anyone.

---

### User Story 2 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

Omar's GitHub Actions workflow in `brightline/payments-api` needs to start the deploy job. Instead of storing a Jenkins secret, he adds a trust rule to `team-payments/deployer` (Repository `brightline/payments-api`, Branch `main`). The workflow requests the platform-issued ID token with the Jenkins root URL as audience, exchanges it at Jenkins for a short-lived Jenkins token, and starts the deploy job with it. Sven, whose repository `kestrel/ledger` is mirrored on GitHub and on Kestrel's self-hosted GitLab, writes a single rule that both platforms' pipelines satisfy.

**Why this priority**: Removing long-lived Jenkins secrets from CI systems (G3) is the second headline outcome of the feature and the main ask of two design partners.

**Independent Test**: Register a provider, add a trust rule to an account, present a valid ID token from that provider at the exchange endpoint, and use the returned token to start a job; repeat with a token whose claims do not match and confirm it is refused.

**Acceptance Scenarios**:

1. **Given** the GitHub Actions provider is registered and `team-payments/deployer` has the rule Repository `brightline/payments-api`, Branch `main`, **When** a push-to-`main` workflow in that repository exchanges its ID token, **Then** it receives a Jenkins token, its expiry, the account id and the rule name, and can start the deploy job with the token.
2. **Given** the same rule, **When** a workflow from `brightline/other-repo` or from branch `feature/x` exchanges its ID token, **Then** the exchange is refused with "no matching rule".
3. **Given** GitHub Actions and Kestrel's GitLab instance are both registered and the rule Repository `kestrel/ledger`, Branch `main` is enabled for both providers, **When** a `main` pipeline on either platform exchanges its ID token, **Then** both receive tokens through the same rule.
4. **Given** an ID token whose audience is not this controller's root URL, that is expired or not yet valid, whose signature does not verify against the issuer's published keys, or whose issuer is not registered, **When** it is exchanged, **Then** the exchange is refused and no Jenkins token is issued.
5. **Given** a step is retried with the same still-valid ID token, **When** it is exchanged a second time, **Then** the exchange succeeds again.
6. **Given** a build is started with an exchanged token, **When** anyone views the build, **Then** its cause names the service account, the provider, repository, branch, workflow and run id.

---

### User Story 3 - Disable, revoke and narrow take effect immediately (Priority: P1)

The `jira-sync` integration is retired. Dana clicks **Disable** on `team-payments/jira-sync`; from that moment every token for that account — static and exchanged — is refused. Similarly, when she removes a permission from an account's scope or deletes a trust rule, tokens already in circulation lose that access at once.

**Why this priority**: Fast, reliable turn-off (G5) is a security control; without it, the leaked-token problem the feature exists to solve would remain (median rotation today: 6 days).

**Independent Test**: Obtain a static token and an exchanged token, disable the account, and confirm both are refused on the next request; re-enable and confirm static tokens work again; remove a permission and confirm the next request needing it is refused.

**Acceptance Scenarios**:

1. **Given** an account with a valid static token and a valid exchanged token, **When** a folder owner disables the account, **Then** the next request with either token is refused and new exchanges for the account are refused.
2. **Given** a disabled account, **When** it is re-enabled, **Then** its unexpired static tokens work again and new exchanges succeed; previously exchanged tokens issued before the disable remain refused.
3. **Given** an exchanged token issued with Item/Build on `team-payments`, **When** the folder owner removes Item/Build from the account's scope, **Then** the next build request with that token is refused, although the token has not expired.
4. **Given** an exchanged token issued through rule `main-deploy`, **When** the folder owner deletes that rule, **Then** the token is refused from the next request on.
5. **Given** a folder owner revokes one static token, **When** it is used, **Then** it is refused, and the account's other static tokens keep working.
6. **Given** an account is deleted and a new account with the same name is later created in the same folder, **When** any token of the deleted account is presented, **Then** it is refused.

---

### User Story 4 - Pull requests can't deploy (Priority: P1)

Omar adds a separate rule for pull-request validation: Event `pull_request`, Repository `brightline/payments-api`, limited to Item/Read and Item/Build on `team-payments/pr-checks`, lifetime 30 minutes. PR workflows can start the PR check job and nothing else, and they can never use the `main` deploy rule — even though a PR into `main` "targets" `main`.

**Why this priority**: G4 is a security guarantee. PR code can be written by anyone who can open a PR; if it could obtain a deploy token, keyless access would be a regression from today.

**Independent Test**: With a `main` rule (no Event condition) and a PR rule, exchange an ID token from a PR targeting `main` and confirm it matches only the PR rule and the resulting token carries only the limited scope.

**Acceptance Scenarios**:

1. **Given** rules `main-deploy` (Repository `brightline/payments-api`, Branch `main`, no Event condition) and `pr-checks` (Event `pull_request`, limited scope), **When** a pull-request workflow targeting `main` exchanges its ID token, **Then** it matches `pr-checks`, not `main-deploy`.
2. **Given** only the `main-deploy` rule exists, **When** a pull-request or merge-request pipeline exchanges its ID token, **Then** the exchange is refused with "no matching rule".
3. **Given** a token issued through `pr-checks`, **When** it is used to start a job outside `team-payments/pr-checks` or to do anything beyond Item/Read and Item/Build there, **Then** the request is refused.
4. **Given** a push-to-`main` pipeline already holds a deploy token for the account, **When** a pull-request pipeline exchanges for the same account, **Then** it receives a separate token carrying only the `pr-checks` scope — never the deploy token.
5. **Given** a GitLab merge-request pipeline, **When** it exchanges its ID token, **Then** it is treated as a pull-request event exactly like a GitHub pull request.

---

### User Story 5 - Self-service debugging of failed exchanges (Priority: P2)

A GitLab job gets `403 no matching rule`. Priya, a folder member without owner rights, opens the account's **Exchange history**, finds the failed attempt, sees the claims Jenkins received and why each rule did not match, opens the attempt in the **Rule tester**, adjusts the rule candidate and re-tests until it matches — then asks the folder owner to save the change, or saves it herself if she is an owner.

**Why this priority**: Supports adoption (G7) and reduces administrator load, but the feature delivers its security value without it.

**Independent Test**: Cause a failed exchange, sign in as a user with only Item/Read on the folder, and confirm the history shows the attempt with claims and per-rule reasons, and that the rule tester reports the matching rule without issuing a token.

**Acceptance Scenarios**:

1. **Given** a failed exchange, **When** a folder member opens the exchange history, **Then** the entry shows time, provider, result, the per-rule reason for not matching (e.g. "rule main-deploy: Branch 'develop' does not match 'main'"), the normalized claims, and the decoded token header and claims.
2. **Given** that history entry, **When** the member re-tests it in the Rule tester, **Then** the tester shows which rule (if any) would match now, and no token is issued.
3. **Given** a member pastes an ID token into the Rule tester, **When** it is tested, **Then** the token is verified as in an exchange (issuer, signature, validity window, audience) and the result shows which rule would match, without issuing a token.
4. **Given** a folder member (Item/Read only), **When** they look at the Service accounts tab, **Then** they can view accounts, scopes, rules, history and the tester, but every create/edit/disable/delete and static-token control is unavailable to them.
5. **Given** any user who can view the history, **When** they view an entry, **Then** they cannot obtain from it anything that could be replayed to obtain a Jenkins token (see FR-035).

---

### User Story 6 - Administrator registers identity providers (Priority: P2)

A Jenkins administrator opens **Manage Jenkins » Security » Workload identity providers** and adds the GitHub Actions and GitLab.com presets with one click each, plus Kestrel's self-hosted GitLab issuer. The administrator also sets the controller-wide maximum token lifetime and can see every service account on the controller in one list.

**Why this priority**: Required for keyless access but a one-time administrative setup.

**Independent Test**: Add a preset provider, confirm Jenkins retrieves its signing keys, and confirm ID tokens from that issuer are then accepted while ID tokens from unregistered issuers are refused.

**Acceptance Scenarios**:

1. **Given** no providers are registered, **When** an exchange is attempted, **Then** it is refused because the issuer is not registered.
2. **Given** an administrator adds the GitHub Actions preset, **When** the configuration is saved, **Then** Jenkins fetches the issuer's discovery document and signing keys (through the configured HTTP proxy) and reports success or a clear error.
3. **Given** an administrator lowers the controller maximum lifetime from 12 hours to 2 hours, **When** a rule with a 6-hour lifetime is used, **Then** issued tokens expire after at most 2 hours, and already-issued tokens are not accepted beyond 2 hours after issue.
4. **Given** service accounts in several folders, **When** the administrator opens **Manage Jenkins » Service Accounts**, **Then** every account on the controller is listed with its folder, status and last use.

---

### User Story 7 - Matrix fan-out and long releases (Priority: P2)

Kestrel's release workflow fans out into 256 matrix jobs that all exchange within a minute; all succeed. A 7-hour release pipeline exchanges once for a 12-hour token; the controller restarts at hour 3 for a plugin update and the pipeline keeps working with the same token.

**Why this priority**: Operational requirements from design partners; needed for production rollout but not for the core security model.

**Independent Test**: Fire 256 concurrent exchanges for the same account and run in under one minute and confirm all succeed; obtain a long-lived exchanged token, restart the controller, and confirm the token still works.

**Acceptance Scenarios**:

1. **Given** 256 jobs from the same workflow run, all matching the same rule, **When** they exchange within one minute, **Then** all 256 receive a valid token, and they share a small number of tokens rather than 256 distinct ones.
2. **Given** an exchanged token with 12-hour lifetime, **When** the controller restarts during its validity, **Then** the token is still accepted after restart (unless the account was disabled, narrowed or deleted in the meantime).
3. **Given** the shared current token for a run has less than 10 minutes left, **When** another job exchanges, **Then** it receives a newly minted token.

---

### User Story 8 - Import an existing bot user (Priority: P3)

An administrator converts the legacy `deploy-bot` user into a service account: under **Manage Jenkins » Service Accounts » Import from user** they choose the user and a target folder; Jenkins proposes a scope from the user's current permissions in that folder (restricted to the permissions service accounts can hold), the administrator adjusts and saves, and the old user is left untouched.

**Why this priority**: Eases migration but is not required to use the feature.

**Independent Test**: Import a user with known permissions on a folder and verify the proposed scope contains exactly the offered item permissions that user holds there, and that the original user still exists unchanged.

**Acceptance Scenarios**:

1. **Given** `deploy-bot` holds Item/Read, Item/Build and Overall/Administer, **When** it is imported into `team-payments`, **Then** the proposed scope contains Item/Read and Item/Build on `team-payments` and no global permission.
2. **Given** the import is saved, **When** the administrator looks at `deploy-bot`, **Then** that user, its API tokens and its permissions are unchanged.

---

### Edge Cases

- **Cross-folder grants without rights there**: a folder owner can *see* `platform/shared-deploy` but holds only Item/Read there → they cannot grant Item/Build there (FR-008). Visibility of a folder never implies the right to grant on it.
- **Owner loses rights after creating the bot**: the account keeps its saved scope (it is owned by the folder, not the person); any later edit by anyone re-runs the "can't give more than you have" check for every grant being added or widened.
- **Same repository name on two providers that are not mirrors**: an attacker registers `brightline/payments-api` on GitLab.com while the real repository lives on GitHub → the rule only matches the providers it is enabled for (FR-020), so the GitLab.com token is refused.
- **Pull request targeting `main`**: GitHub reports the target branch; the run still counts as a pull-request event and only matches rules that explicitly include the pull-request event (FR-022).
- **Pull-request-like events**: GitHub `pull_request_target`, `pull_request_review`, `pull_request_review_comment` and GitLab `merge_request_event`, `external_pull_request_event` are all normalized to the pull-request event class.
- **Tag pipelines**: a pipeline for a tag has no Branch; rules with a Branch condition do not match it.
- **Unknown signing key id**: Jenkins refreshes the provider's keys once, rate-limited so that a flood of tokens with random key ids cannot make Jenkins fetch keys repeatedly.
- **Provider keys unreachable**: if a key refresh fails, previously cached keys continue to be used until they are replaced; if no keys were ever fetched, exchanges for that provider fail with a "provider keys unavailable" reason recorded in history.
- **Token algorithm tricks**: ID tokens declaring "none", a symmetric algorithm, or an algorithm the provider does not publish keys for are refused.
- **Account id collides with an existing user record or security-realm login**: creation is refused if a user record with that id already exists; a security-realm login whose name equals a service-account id never becomes, or gains the rights of, the service account.
- **Legacy user credentials on the backing record**: the backing record of a service account never accepts passwords, legacy user API tokens or interactive sessions.
- **Folder renamed or moved**: the account's id, owning folder and grants follow the folder; tokens issued under the old name are refused and must be re-obtained (static tokens keep working because they are looked up by account).
- **Granted folder deleted**: grants on a deleted folder are removed; a new folder later created with the same name does not inherit the grant.
- **Rule edited (not deleted) after a token was issued**: an exchanged token stays bound to the rule's identity; if the rule's conditions change, the token is refused if its recorded claims no longer satisfy the rule (treated like a deleted rule). Lifetime or Limit-to changes apply to the next exchange; Limit-to narrowing also applies immediately (FR-032).
- **Exchange for an account that does not exist or is in another folder**: refused with a generic error that does not reveal whether the account exists.
- **Rule lifetime above the controller maximum** (e.g. maximum lowered later): the effective lifetime is capped at the current maximum.
- **Static token past expiry**: refused; expiry cannot be set beyond 90 days or removed.
- **History full**: the oldest of the 200 entries is dropped when a new attempt is recorded.
- **Builds run "as the triggering identity"**: if the controller's build-authorization configuration runs builds as the user who started them, a build started by a service account runs with no more than the service account's current scope.

## Requirements *(mandatory)*

### Functional Requirements

**Service accounts**

- **FR-001**: Folder owners (Item/Configure on a folder) and Jenkins administrators MUST be able to create a service account inside a folder. Its id MUST be `<folder full name>/<name>`; names MUST be unique within a folder and creation MUST be refused if any user record with that id already exists.
- **FR-002**: A service account MUST NOT have a password, MUST NOT be able to sign in interactively or hold a UI session, MUST NOT appear in or be resolvable through the security realm, and MUST NOT accept legacy user API tokens. It can authenticate only with the service-account tokens defined in this specification.
- **FR-003**: A service account MUST have a scope: an ordered list of grants, each a folder plus a set of item permissions. The first grant MUST always be the account's own folder.
- **FR-004**: The scope editor MUST offer only: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View (only when the Credentials plugin is installed). Global permissions MUST NOT be grantable by any path (UI, configuration-as-code, import, API).
- **FR-005**: The *Add folder* picker MUST list folders the editing user can see. Seeing a folder MUST NOT by itself allow granting on it.
- **FR-006**: Folder owners MUST be able to disable, re-enable and delete the folder's service accounts. A disabled account MUST NOT be able to exchange ID tokens, and all its static and exchanged tokens MUST be refused while it is disabled.
- **FR-007**: Re-enabling an account MUST restore its unexpired, unrevoked static tokens. Exchanged tokens issued before the account was disabled MUST stay refused.

**"You can't give a bot more than you have"**

- **FR-008**: When a service account's scope or a rule's *Limit to* is saved, Jenkins MUST verify that the saving user holds, **in each grant's folder**, every permission listed for that grant (not only in the account's own folder). Saving MUST fail with the full list of missing permission/folder pairs. Jenkins administrators pass this check everywhere.
- **FR-009**: Configuration-as-code and the import helper are administrator-only paths and MUST still enforce FR-004 (no global permissions) and FR-003 (first grant is the own folder).

**Static tokens**

- **FR-010**: Folder owners MUST be able to create named static tokens with an expiry of at most 90 days; expiry is mandatory. The value MUST be shown exactly once and stored only in hashed form using the same format and hashing as user API tokens, with per-token usage statistics (last used, use count).
- **FR-011**: Folder owners MUST be able to revoke individual static tokens; revocation MUST take effect on the next request.
- **FR-012**: Static tokens MUST be usable exactly like user API tokens: HTTP Basic with the service-account id as user name, or as a bearer token.
- **FR-013**: A request with a static token MUST carry the account's **current** scope.

**Identity providers (administrator)**

- **FR-014**: Administrators MUST be able to register OIDC issuers at *Manage Jenkins » Security » Workload identity providers*, each with display name, issuer URL and type (GitHub Actions or GitLab CI), with one-click presets for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`), and the ability to add GitHub Enterprise Server and self-hosted GitLab issuers. Issuer URLs MUST use HTTPS.
- **FR-015**: Jenkins MUST fetch each provider's discovery document and signing keys when the provider is saved and refresh the keys every hour, through the controller's configured HTTP proxy. The discovery document's issuer MUST equal the configured issuer URL.
- **FR-016**: On an ID token with an unknown key id, Jenkins MUST refresh that provider's keys at most once per minute; otherwise the token is refused.
- **FR-017**: Administrators MUST be able to set the controller maximum token lifetime between 15 minutes and 24 hours (default 12 hours).
- **FR-018**: No providers are registered by default; keyless exchange is impossible until an administrator adds one.

**Trust rules**

- **FR-019**: Folder owners MUST be able to add, edit, reorder and delete named trust rules on an account. A rule is a set of conditions on the normalized claims Repository, Branch, Environment, Event and Workflow, each an exact value or a glob (e.g. `release/*`). Empty conditions are ignored; Repository MUST be set and MUST NOT be a pattern that matches every repository (e.g. `*`, `**`, `*/*`).
- **FR-020**: Each rule MUST list the registered providers it applies to (one or more). A rule MUST NOT match ID tokens from providers it does not list. When a rule is created, no provider is preselected unless exactly one provider is registered. The editor MUST show, next to Repository, how that repository name is written on each selected provider, so one rule can cover mirrored repositories (S4).
- **FR-021**: Claims MUST be normalized per provider type:
  - Repository: GitHub `repository`; GitLab `project_path`.
  - Branch: for pull-request events on GitHub, `base_ref` (the target branch); otherwise GitHub `ref` with `refs/heads/` removed (empty for tags); GitLab `ref` when `ref_type` is `branch` (empty otherwise).
  - Environment: `environment` on both.
  - Event: GitHub `event_name`; GitLab `pipeline_source`. Pull-request-class events (GitHub `pull_request`, `pull_request_target`, `pull_request_review`, `pull_request_review_comment`; GitLab `merge_request_event`, `external_pull_request_event`) normalize to `pull_request`.
  - Workflow: path from GitHub `workflow_ref`; path from GitLab `ci_config_ref_uri`.
- **FR-022**: An ID token whose normalized Event is `pull_request` MUST match only rules whose Event condition explicitly matches `pull_request`. A rule with an empty Event condition, or a glob such as `*`, MUST NOT match pull-request events.
- **FR-023**: A rule MAY set *Limit to*: a subset of the account's scope (fewer folders and/or fewer permissions). Tokens issued through the rule MUST carry the *Limit to* scope; without it they carry the account's full scope.
- **FR-024**: A rule MUST set a token lifetime between 15 minutes and the controller maximum (default 1 hour). The effective lifetime is always capped at the current controller maximum.

**Token exchange**

- **FR-025**: Jenkins MUST provide an exchange endpoint that accepts an account id and an ID token, requires no session and no CSRF crumb, and ignores any cookie/session authentication sent with the request.
- **FR-026**: Jenkins MUST verify the ID token before evaluating any rule: issuer is a registered provider (exact match), signature verifies against that provider's published keys using an asymmetric algorithm the key allows, token is within its validity window (`exp`, `nbf`, with at most 60 seconds clock-skew tolerance), and audience equals the controller's root URL. If the root URL is not configured, all exchanges MUST be refused.
- **FR-027**: Jenkins MUST evaluate the account's rules in order and use the first rule whose provider list includes the token's provider and whose conditions all match. If none matches, the response MUST be HTTP 403 with "no matching rule". Unknown accounts, disabled accounts and verification failures MUST be refused without revealing rule contents to the caller; the caller-facing error MAY name the failing step (e.g. "token expired", "audience mismatch", "no matching rule").
- **FR-028**: The same valid ID token MUST be exchangeable more than once (step re-runs, network retries).
- **FR-029**: To absorb matrix fan-out, Jenkins MUST reuse a current exchanged token only for exchanges that would produce an identical token context — same account, same rule, same provider, same normalized Repository/Branch/Environment/Event/Workflow, same run id, and same effective scope — and only if it has at least 10 minutes left; otherwise it MUST mint a new token and make it current for that context. An exchange MUST never receive a token minted for a different rule, scope, repository, branch or run.
- **FR-030**: A successful exchange MUST return the token, its expiry time, the account id and the matched rule name.

**Using tokens**

- **FR-031**: Exchanged and static tokens MUST be accepted wherever user API tokens are accepted today: remote API, build triggers, and the CLI over HTTP and WebSocket.
- **FR-032**: On every request with an exchanged token, Jenkins MUST check, without reading or writing configuration files: the token's integrity and expiry; that the account still exists (the same account, not one recreated with the same name), is enabled, and was not disabled after the token was issued; that the issuing rule still exists and the token's recorded claims still satisfy it; and it MUST grant only the **intersection** of the token's recorded scope with the account's current scope (and the rule's current *Limit to*, if any).
- **FR-033**: A request authenticated as a service account MUST be allowed an item permission only when the item is a granted folder or lies below it and the permission is in that grant (or implied by a granted permission). Everything else MUST be refused, including all global permissions except Overall/Read (granted so the remote API root and CLI work) and all permissions on agents, clouds, views outside granted folders and controller configuration. The controller's authorization strategy is not consulted for service accounts.
- **FR-034**: Builds started with a service-account token MUST record a cause showing the account id and, for exchanged tokens, the provider, repository, branch, workflow and run id. Builds MUST continue to be authorized at run time by the controller's existing build-authorization configuration; where that configuration runs builds as the triggering identity, the build MUST get no more than the service account's current scope.

**Exchange history & rule tester**

- **FR-035**: Each account MUST keep a history of its last 200 exchange attempts with: time, provider, result, matched rule or — on failure — the reason each rule did not match, the normalized claims, and the raw claims (decoded token header and payload). The token's signature MUST NOT be stored or shown, so that nothing in the history can be replayed to obtain a Jenkins token.
- **FR-036**: The Rule tester MUST accept either a pasted ID token (verified as in FR-026, including signature) or a reference to a history entry (re-evaluated against the current rules using the stored claims, clearly labelled "signature verified at the time of the original attempt"), and MUST show which rule would match and why the others do not, without issuing a token or recording an exchange.
- **FR-037**: Users with Item/Read on the folder MUST be able to view the Service accounts tab, account pages, scopes, rules, static-token metadata (name, expiry, last use — never values), active exchanged-token metadata (context and expiry — never values), exchange history and the Rule tester. Creating, editing, disabling, deleting, and managing rules and static tokens MUST require folder-owner rights.
- **FR-038**: Administrators MUST be able to see every service account on the controller under *Manage Jenkins » Service Accounts*.

**Configuration, migration, audit**

- **FR-039**: Providers, the maximum lifetime and service accounts (per folder) MUST be configurable through configuration-as-code.
- **FR-040**: An administrator-only *Import from user* helper MUST create a service account in a chosen folder from an existing user, proposing a scope from that user's current permissions in that folder restricted to the permissions in FR-004, and MUST leave the original user unchanged.
- **FR-041**: Every change to an account, its scope, rules, static tokens and enabled state MUST be recorded in the account's change history and in the controller log (who, what, when). Every service-account authentication MUST be reported to the existing security event listeners; failed exchanges MUST be logged at a debug level with the reason.
- **FR-042**: Jenkins MUST expose counters for exchanges (by provider and result), active service accounts, and token authentications by type (static / exchanged).

### Key Entities

- **Service account**: a non-human identity owned by a folder. Attributes: id (`folder/name`), owning folder, scope, trust rules, enabled state, static tokens, creator and creation time, an identity marker that distinguishes it from any later account with the same name, and the time it was last disabled.
- **Grant**: one folder plus a set of item permissions; a scope is an ordered list of grants whose first entry is the owning folder.
- **Trust rule**: name, the providers it applies to, conditions on normalized claims (Repository required; Branch, Environment, Event, Workflow optional), optional *Limit to* scope, token lifetime.
- **Identity provider**: display name, issuer URL, type (GitHub Actions / GitLab CI), cached signing keys and their fetch status.
- **Static token**: name, hashed value, creation time, expiry (≤ 90 days), usage statistics.
- **Exchanged token**: a self-contained, integrity-protected credential recording the account (and its identity marker), rule, provider, normalized claims, run id, effective scope, issue time and expiry; verifiable without storage and valid across restarts.
- **Exchange history entry**: time, provider, result, matched rule or per-rule reasons, normalized claims, decoded token header and payload (no signature).
- **Service-account cause**: attribution attached to builds: account id and, for keyless access, provider, repository, branch, workflow, run id.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a service account with a scope and obtain a working static token in under 5 minutes with no administrator involvement (today: median 3.5 working days).
- **SC-002**: In acceptance testing, 100% of attempts to use a service-account token outside its scope (other folders, non-granted permissions, global actions) are refused, across the remote API, build triggers and the CLI.
- **SC-003**: 100% of attempts to save a scope containing a permission the saving user lacks in any granted folder are refused with the missing permissions listed.
- **SC-004**: 100% of pull-request / merge-request ID tokens are refused by rules that do not explicitly include the pull-request event, including PRs that target the protected branch.
- **SC-005**: After a disable, a scope reduction, a rule deletion or a static-token revocation, the very next request relying on the removed access is refused (0 requests succeed after the change is saved).
- **SC-006**: A GitHub Actions workflow and a GitLab CI pipeline can each call Jenkins with no Jenkins secret stored in the CI system.
- **SC-007**: 95% of exchanges complete in under 150 ms when the provider's keys are already cached.
- **SC-008**: 256 exchanges for the same account and run within one minute all succeed.
- **SC-009**: An exchanged token with a 12-hour lifetime keeps working across a controller restart.
- **SC-010**: Checking a token on an API call causes zero configuration-file reads or writes, sustained at 4,000 automation API calls per minute.
- **SC-011**: A folder member can find the reason for a failed exchange from the history and confirm a fix in the Rule tester without contacting an administrator, in under 10 minutes.
- **SC-012**: Every build started by a service account identifies the account, and for keyless access the provider, repository, branch and run.
- **SC-013**: Within six months of release, support tickets tagged `auth/bot-accounts` and `auth/token-leak` from controllers using the feature fall by at least 50%.

## Assumptions

Decisions made where the PRD was silent, ambiguous, or in conflict with its own goals (no stakeholder was available; each is recorded here instead of a clarification marker):

- **Grant check covers every granted folder (PRD §9 deviation).** §9 checks the saver's permissions only "in the account's folder", while the *Add folder* picker lists every folder the user can *see*. Taken literally, anyone with Item/Read on a shared folder could give a bot Item/Build or Item/Configure there, contradicting G2 ("a team cannot give a bot more than the team itself has"). The check is applied per grant folder (FR-008).
- **Pull-request runs only match explicit pull-request rules (PRD §7.3 vs G4).** Normalizing GitHub `base_ref` as Branch makes a PR into `main` look like Branch `main`, so the S3 rule (Repository + Branch `main`, no Event) would serve PR code. FR-022 enforces G4: pull-request-class events never match rules without an explicit `pull_request` Event condition. `base_ref` is still used as Branch for PR events so teams can write "PRs into `main`".
- **Rules are bound to providers (PRD FR-11 refinement).** Repository names are not globally unique across providers: anyone can create `brightline/payments-api` on GitLab.com. A rule therefore lists the providers it applies to; mirrored repositories (S4) are covered by selecting several providers in one rule.
- **Token reuse is per token context, not per account (PRD FR-18 deviation).** One live token per account would hand a PR job the `main` deploy token (with full scope) and would mis-attribute builds to another run. Reuse is keyed on the full context (FR-029); matrix jobs of one run share the context, so S6 still mints few tokens.
- **Exchanged tokens are re-checked against current state (PRD §7.2 refinement).** A purely self-contained token with an embedded scope would keep working for up to 24 hours after a disable, scope reduction or rule deletion, contradicting G5. Checks use in-memory state only (FR-032), preserving the "no config file on the hot path" and "survives restarts" requirements.
- **History never stores replayable ID tokens (PRD FR-23 deviation).** The history is visible to every folder member (FR-25), and a still-valid ID token whose audience is this controller is exactly what the exchange endpoint accepts — storing it would let any reader obtain the bot's token. Only the decoded header and claims are kept; the Rule tester can re-evaluate a history entry by reference. This meets Priya's need to see "what [the token] contained".
- **Repository must not be a match-all pattern**, since a rule matching every repository on a public provider would trust the whole internet.
- **Clock skew tolerance** is 60 seconds for `exp`/`nbf`.
- **Unauthenticated endpoint hardening**: key refresh on unknown key ids is rate-limited (once per minute per provider); generic errors do not reveal account existence or rule contents.
- **Folder rename/move/delete**: accounts and grants follow renames/moves; grants on deleted folders are removed.
- **Ownership survives personnel changes**: an account keeps its scope if its creator later loses rights; the check applies on every save.
- **Open question 1 (sparkline vs. last used)**: v1 shows "last used" per account; a sparkline is deferred.
- **Open question 2 (Bitbucket Pipelines)**: out of scope for v1; only GitHub Actions and GitLab CI provider types ship.
- **Open question 3 (naming)**: the product term is "service account", matching the PRD's approved text and industry usage.
- **Open question 4 (disable old user on import)**: the import helper does not disable the old user; the administrator does so separately once migration is verified.
- **Out of scope** (from the PRD non-goals): changes to the security realm or authorization strategy for humans; issuing OIDC tokens from Jenkins; service accounts with global permissions; interactive sign-in as a service account; changes to run-time build authorization.
- **Dependencies**: the controller root URL must be configured for exchange; outbound HTTPS (possibly via the configured proxy) to each provider's issuer is required; Credentials/View is offered only when the Credentials plugin is installed; folders require the Folders plugin.
- **Rollout**: the feature ships enabled (behind a feature flag during development milestones) in the weekly release targeted for 2 March 2027.
