/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/jenkins.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# PRD — Service Accounts & Keyless Pipeline Access

**One line:** Give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret.

| | |
|---|---|
| **Status** | Approved for build — v1.3 |
| **Product manager** | Marisol Okafor |
| **Engineering lead** | Pieter van Damme (Security & Identity team) |
| **Design** | Yuna Matsuda |
| **Docs / DevRel** | Callum Reid |
| **Design-partner review** | 1 Dec 2026 (call notes in shared drive) |
| **Code freeze for first weekly** | 23 Feb 2027 (target weekly 2.5xx, 2 Mar 2027) |
| **LTS baseline target** | June 2027 LTS line |

---

## 1. Background & problem

Almost every Jenkins controller we see in support has "users" that are not people: `deploy-bot`, `gh-actions`, `release-svc`, `jira-sync`. Today a bot is a fake human account in the security realm (or in LDAP, with a ticket to IT), with an API token that carries **everything** that account can do on the controller. The token is copied into a GitHub or GitLab CI secret and lives there for years.

What this costs our users:

- **Over-powered tokens.** An API token today is the user. A token that a GitHub workflow uses to trigger one job can also reconfigure every job that the bot account can see. In the 2026 usage survey, 71% of organisations with more than 200 jobs say "most of our automation tokens have more access than they need", and 44% have at least one bot account with Overall/Administer "because it was easier".
- **Bots need an admin ticket.** Only a Jenkins administrator can create a user and add it to the authorization matrix. Median time to get a new bot account: 3.5 working days (support sample, 61 tickets).
- **Long-lived secrets in CI.** Teams moving pipelines to GitHub Actions and GitLab CI call Jenkins for downstream deploys and test farms. Both platforms issue short-lived OIDC ID tokens to every job, and AWS, GCP, Azure and Vault all accept them. Jenkins does not, so teams keep a static Jenkins API token in their CI secrets.
- **Nobody knows what a bot did.** Builds started by `deploy-bot` say "Started by user deploy-bot". Which workflow? Which repository? Which branch?

Support data: 97 tickets in the last 12 months tagged `auth/bot-accounts`, 38 tagged `auth/token-leak` (a token found in a public repo or a build log). Median time to rotate a leaked bot token across all the CI systems using it: 6 days.

> "I want a token that can start the three deploy jobs in our folder and nothing else. And I don't want to file a ticket to get it." — Dana K., Platform lead, Halvorsen Freight

> "Every cloud we use takes the GitHub OIDC token. Jenkins is the last place we keep a static secret in Actions." — Omar B., DevEx engineer, Brightline Health

> "Half of our repos are mirrored between GitHub and our GitLab. I want to write one rule per repository, not one per platform." — Sven T., CI architect, Kestrel Payments

> "When an exchange fails, the first thing I need is the exact token that was sent and what it contained. 'No rule matched' is useless on its own." — Priya N., Build infrastructure, Orbital Robotics

> "Our release pipelines run for six or seven hours. Whatever token Jenkins gives us has to last that long, and it has to survive a controller restart in the middle." — Sven T., Kestrel Payments

## 2. Goals & non-goals

### Goals

- **G1 — Bots are not people.** Teams create service accounts for their automation, owned by a folder, without a security-realm account and without an admin ticket.
- **G2 — Least privilege by default.** A service-account token can do only what its scope lists, wherever it is used: REST API, CLI, build triggers. A team cannot give a bot more than the team itself has.
- **G3 — Keyless from GitHub Actions and GitLab CI.** A pipeline on either platform gets a Jenkins token by presenting the OIDC ID token its platform already issues. No static Jenkins secret in CI.
- **G4 — Pull requests can't deploy.** Pipelines running for a pull request or merge request are matched only by trust rules that explicitly say they apply to pull requests, so a rule written for `main` never serves PR code.
- **G5 — Turning a bot off is one click.** Disabling a service account stops it immediately. Removing a permission from its scope or deleting a trust rule takes effect without waiting on anyone.
- **G6 — Every action is attributable.** Builds and changes made by a service account show which account, and for keyless access which provider, repository, branch and run.
- **G7 — Self-service debugging.** When a pipeline can't get a token, the team can see why without asking a Jenkins administrator.

### Non-goals

- Replacing the security realm or the authorization strategy for human users. Human users are unchanged.
- Issuing OIDC tokens *from* Jenkins (the `oidc-provider` plugin covers that).
- Service accounts with global permissions (Overall/Manage, Overall/Administer, agent and cloud management). Service accounts act on items in folders.
- Interactive sign-in as a service account. Service accounts have no password and no UI session.
- Changing how builds are authorized at run time. Builds started by a service account follow the controller's existing build-authorization configuration (`QueueItemAuthenticator`), exactly like builds started by a user.

## 3. Personas & access

| Persona | Who they are | What they do with service accounts |
|---|---|---|
| **Jenkins administrator** | Holds Overall/Administer | Registers identity providers (once per controller). Sets the controller-wide maximum token lifetime. Sees every service account under *Manage Jenkins » Service Accounts*. |
| **Folder owner** | Holds Item/Configure on a folder (typically a team lead or platform engineer for that team's folder) | Creates and edits the folder's service accounts, their scope and trust rules. Creates and revokes static tokens. Disables or deletes accounts. |
| **Folder member** | Holds Item/Read on the folder | Sees the folder's **Service accounts** tab: the accounts, their scopes, their trust rules, and their exchange history. Uses this to understand which pipelines act in the folder and why an exchange failed. |
| **CI pipeline (keyless)** | A GitHub Actions job or GitLab CI job | Presents its platform-issued OIDC ID token to Jenkins and receives a short-lived Jenkins token for one service account. |
| **Script / tool (static token)** | A cron job, a chat bot, a Terraform run | Uses a static service-account token, like an API token today. |

The folder is the unit of ownership. A team that owns `team-payments/` owns the service accounts created in `team-payments/` and decides what they may do.

## 4. User stories

**S1 — Create a deploy bot (Dana, folder owner).** In `team-payments/`, Dana opens *Service accounts » New*, names it `deployer`, and picks permissions for the folder: Item/Read, Item/Build, Item/Cancel. She saves. The account appears as `team-payments/deployer`.

**S2 — Reach a shared folder.** `team-payments/deployer` also has to start `platform/shared-deploy/k8s-rollout`, which the platform team owns and every team uses. In the scope editor Dana clicks *Add folder*, picks `platform/shared-deploy` from the folder picker, and ticks Item/Read and Item/Build for it. Shared folders like this are the norm: 9 of our 11 design partners have a shared "deploy" or "tools" folder that every team triggers.

**S3 — Keyless access from GitHub Actions (Omar).** Omar adds a trust rule to `team-payments/deployer`: Repository `brightline/payments-api`, Branch `main`. His workflow requests an ID token with audience set to the controller's root URL and calls the exchange endpoint. Jenkins returns a token; the workflow starts the deploy job with `Authorization: Bearer <token>`.

**S4 — Mirrored repositories (Sven).** Kestrel mirrors `kestrel/ledger` on GitHub and on their GitLab. Sven writes one trust rule, Repository `kestrel/ledger`, Branch `main`, and both platforms' pipelines get tokens with it.

**S5 — PR validation with a narrower rule.** Omar adds a second rule for pull requests: Event `pull_request`, Repository `brightline/payments-api`, *Limit to* Item/Read and Item/Build on `team-payments/pr-checks` only, lifetime 30 minutes. PR workflows can start the PR check job and nothing else.

**S6 — Matrix fan-out.** Kestrel's release workflow fans out into 256 matrix jobs, each of which calls Jenkins. All 256 exchange within a minute.

**S7 — Debug a failing exchange (Priya, folder member).** A workflow gets `403 no matching rule`. Priya opens the account's **Exchange history**, finds the failed entry, sees the claims Jenkins received and the reason each rule did not match, copies the ID token into the **Rule tester**, adjusts the rule and re-tests until it matches.

**S8 — Offboard a bot (Dana).** The `jira-sync` integration is retired. Dana clicks *Disable* on `team-payments/jira-sync`.

**S9 — Long release (Sven).** A 7-hour release pipeline exchanges once at the start for a 12-hour token. The controller is restarted for a plugin update at hour 3; the pipeline keeps working.

## 5. Functional requirements

### 5.1 Service accounts

- **FR-1** A service account is created inside a folder by a folder owner. Its id is `<folder full name>/<name>` (for example `team-payments/deployer`). Names are unique within a folder.
- **FR-2** A service account is backed by a Jenkins `User` record whose id is the service-account id, with a `ServiceAccountProperty`. It has no password and cannot sign in interactively. It never appears in the security realm.
- **FR-3** A service account has a **scope**: an ordered list of grants, each a folder and a set of item permissions. The first grant is always the account's own folder. Further grants are added with *Add folder* (S2).
- **FR-4** Permissions offered in the scope editor: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, Credentials/View (when the Credentials plugin is installed). Global permissions are not offered.
- **FR-5** A service account can be **disabled** (and re-enabled) or **deleted** by a folder owner. A disabled account cannot exchange ID tokens and its static tokens are rejected.

### 5.2 Static tokens

- **FR-6** Folder owners can create static tokens for a service account, with a name and an expiry of up to 90 days. The token value is shown once. Static tokens are stored hashed, reusing `ApiTokenStore` (same format and hashing as user API tokens), with per-token usage stats from `ApiTokenStats`.
- **FR-7** Static tokens are used exactly like user API tokens today: HTTP Basic with the service-account id as user name, or `Authorization: Bearer <token>`.

### 5.3 Identity providers (administrator)

- **FR-8** *Manage Jenkins » Security » Workload identity providers* lists the OIDC issuers the controller accepts ID tokens from. Each provider has a display name, an issuer URL, and a type (GitHub Actions or GitLab CI) that selects its claim mapping (§7.3). Presets: **GitHub Actions** (`https://token.actions.githubusercontent.com`) and **GitLab.com** (`https://gitlab.com`). Administrators can add self-hosted GitLab instances and GitHub Enterprise Server issuers.
- **FR-9** Jenkins fetches each provider's OIDC discovery document and JSON Web Key Set (JWKS) when the provider is saved and refreshes the keys every hour through the controller's configured HTTP proxy.

### 5.4 Trust rules

- **FR-10** A folder owner adds trust rules to a service account. A rule is a set of conditions on the **normalized claims** of §7.3 — Repository, Branch, Environment, Event, Workflow — each an exact value or a glob (`release/*`). Empty conditions are ignored; a rule must set Repository.
- **FR-11** Rules are written once and apply to whichever registered provider the pipeline runs on (S4). The rule editor shows, next to the Repository field, how that repository name is written on each registered provider.
- **FR-12** A rule may set **Limit to**: a subset of the account's scope (fewer permissions, fewer folders) that tokens issued through this rule carry. Without *Limit to*, tokens carry the account's full scope.
- **FR-13** A rule sets a **token lifetime** between 15 minutes and the controller maximum (default 1 hour; the shipped controller maximum is 12 hours).

### 5.5 Token exchange

- **FR-14** `POST /service-accounts/exchange` with a JSON body `{"account": "<service-account id>", "id_token": "<JWT>"}`. No session, no crumb (the endpoint is added to the crumb exclusions, like the CLI endpoint).
- **FR-15** Jenkins reads the token's `iss`, finds the registered provider with that issuer URL, verifies the signature with that provider's keys, checks `exp`, `nbf` and that `aud` equals the controller's root URL, then normalizes the claims with the provider's mapping (§7.3).
- **FR-16** Jenkins evaluates the account's trust rules in order. The first rule whose conditions all match the normalized claims is used. If none matches, the response is `403` with `no matching rule`.
- **FR-17** The same ID token may be exchanged more than once while it is valid. GitHub re-runs failed steps with the same token and GitLab jobs retry the exchange after network errors; both must just work.
- **FR-18** To keep matrix workflows (S6) from minting hundreds of tokens, Jenkins keeps one live exchanged token per service account. If the account's current exchanged token has at least 10 minutes left, the exchange returns that token; otherwise it mints a new one and makes it current.
- **FR-19** Response: `{"token": "...", "expires_at": "...", "account": "...", "rule": "<rule name>"}`.

### 5.6 Using tokens

- **FR-20** Exchanged tokens and static tokens are accepted on every path that accepts API tokens today: remote API, build triggers, CLI over HTTP and WebSocket.
- **FR-21** Builds started with a service-account token record a `ServiceAccountCause`: account id and, for exchanged tokens, provider, repository, branch, workflow and run id from the ID token.
- **FR-22** A request made with a service-account token sees and does only what the token's scope allows (§9).

### 5.7 Exchange history & rule tester

- **FR-23** Each service account keeps an **Exchange history** of its last 200 exchange attempts: time, provider, result, matched rule or, on failure, the reason each rule did not match, the normalized claims, the raw claims, and the ID token as received, so it can be pasted into the Rule tester or re-tested after a rule change (S7).
- **FR-24** The **Rule tester** on the service-account page takes an ID token, verifies it as in FR-15 and shows which rule would match, without issuing a token.
- **FR-25** The Service accounts tab, account pages, exchange history and rule tester are available to everyone who can see the folder (Item/Read), so team members can debug their pipelines without a folder owner (G7). Creating, editing, disabling and deleting accounts, rules and static tokens require folder-owner rights.

## 6. Non-functional requirements

- **Exchange latency** p95 under 150 ms with warm provider keys.
- **Hot path.** Checking a token on an API call must not read or write any `config.xml`. Kestrel's busiest controller serves ~4,000 API calls a minute from automation; user-record writes per call are not acceptable.
- **Restarts.** Exchanged tokens stay valid across controller restarts (S9).
- **Matrix fan-out.** 256 exchanges for the same account within one minute must succeed (S6).

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `ServiceAccountProperty` (on `User`) | New | Folder, scope, rules, disabled flag, static-token store. |
| `ServiceAccountsAction` (folder action) | New | Folder tab, account pages, editor, history, rule tester. |
| `WorkloadIdentityProviderConfiguration` | New | `GlobalConfiguration`; providers and cached JWKS. |
| `TokenExchangeAction` | New | `RootAction` at `/service-accounts/exchange`; crumb exclusion. |
| `ServiceAccountTokenFilter` | New | Servlet filter before `BasicHeaderProcessor`; reads `Authorization: Bearer` and Basic with a service-account id. |
| `ScopedServiceAccountACL` | New | Wraps the folder/item ACL for service-account authentications (§9). |
| `ExchangedTokenRegistry` | New | In-memory map: service-account id → current exchanged token and its expiry (FR-18). Also feeds the "Active tokens" panel. |
| `ApiTokenStore`, `ApiTokenStats` | Reused | Static tokens. |
| `HMACConfidentialKey` | Reused | Signs exchanged tokens. |
| `SecurityListener` | Reused | `authenticated2` fired for each service-account authentication. |

### 7.2 Exchanged token format

An exchanged token is self-contained so that checking it needs no storage (§6 hot path, restarts):

`jsa_` + base64url(payload) + `.` + base64url(HMAC-SHA256(payload))

Payload: service-account id, the effective scope (the account's scope, or the rule's *Limit to*), rule name, provider, repository, branch, run id, issued-at, expiry. The key is an `HMACConfidentialKey` stored in the controller's `secrets/` directory, so tokens survive restarts.

`ServiceAccountTokenFilter` checks the HMAC and the expiry, then builds a `ServiceAccountAuthentication` carrying the payload's scope. Static tokens are looked up in the account's `ApiTokenStore` as today and carry the account's current scope.

### 7.3 Claim normalization

Each provider type maps its raw claims onto five normalized claims used by trust rules:

| Normalized claim | GitHub Actions | GitLab CI |
|---|---|---|
| Repository | `repository` (`owner/repo`) | `project_path` (`group/subgroup/project`) |
| Branch | `base_ref` if set, otherwise `ref` without `refs/heads/` | `ref` when `ref_type` is `branch` |
| Environment | `environment` | `environment` |
| Event | `event_name` | `pipeline_source` (`merge_request_event` → `pull_request`) |
| Workflow | `workflow_ref` path | `ci_config_ref_uri` path |

Using `base_ref` lets a pull-request run be recognized by the branch it targets, which is how teams think about "PRs into `main`".

### 7.4 Exchange flow

1. Parse JWT header and payload; find the provider by `iss` (FR-15).
2. Verify signature with the provider's cached JWKS (refresh once on unknown `kid`).
3. Check `exp`, `nbf`, `aud`.
4. Normalize claims (§7.3).
5. Load the account; refuse if disabled (FR-5).
6. Evaluate rules (FR-16).
7. Check `ExchangedTokenRegistry` for a current token with ≥ 10 minutes left (FR-18); return it, or mint, register and return a new one.
8. Append the attempt to the exchange history (FR-23).

## 8. Data model

- `ServiceAccountProperty` (persisted in the account's `users/<id>/config.xml`):
  - `folder` — full name of the owning folder
  - `grants` — list of `{folder, permissions[]}`; `grants[0].folder == folder`
  - `rules` — list of `{name, conditions{repository, branch, environment, event, workflow}, limitTo{grants}?, lifetimeMinutes}`
  - `disabled` — boolean
  - `tokenStore` — `ApiTokenStore` (static tokens)
  - `createdBy`, `createdAt`
- `ExchangeHistory` — ring buffer of 200 entries per account in `users/<id>/exchange-history.xml`: `{time, provider, result, ruleName?, reasons[], normalizedClaims, rawClaims, idToken}`.
- `ExchangedTokenRegistry` — in memory only: `accountId → {token, expiresAt}`.

## 9. Permissions & sharing

- **Who manages service accounts.** Folder owners (Item/Configure on the folder) create, edit, disable and delete the folder's service accounts. Jenkins administrators can do so in every folder.
- **You can't give a bot more than you have.** Saving a service account checks that the person saving it holds, in the account's folder, every permission in the scope. Saving fails with a list of the permissions you lack.
- **Picking folders.** The *Add folder* picker lists every folder you can see, so teams can grant their bot access to shared folders owned by other teams (S2).
- **What a token can do.** For a request authenticated as a service account, `ScopedServiceAccountACL` answers `hasPermission(item, p)` with **true** when the item is in (or below) a grant's folder and `p` is in that grant's permissions or implied by one of them, and **false** otherwise. The controller's authorization strategy is not consulted for service accounts: they are not in the matrix, so administrators never add bot rows (G1). Overall/Read is granted so that `/api/json` and the CLI work.
- **Folder members** see everything on the Service accounts tab (FR-25); they cannot change it.

## 10. Rollout & configuration

- Feature ships enabled in weekly 2.5xx (2 Mar 2027). No providers are registered until an administrator adds one (presets are one click).
- Controller maximum token lifetime: administrator setting, default 12 hours, range 15 minutes – 24 hours.
- Static tokens: maximum expiry 90 days (fixed).
- JCasC support for providers and for service accounts (`unclassified.workloadIdentityProviders`, `serviceAccounts` per folder).
- Migration helper: *Manage Jenkins » Service Accounts » Import from user* creates a service account in a chosen folder from an existing bot user, proposing a scope from the user's current permissions in that folder; the old user is left untouched.

## 11. Metrics & logging

- Counters: exchanges (by provider and result), active service accounts, token authentications by type (static / exchanged).
- `SecurityListener.authenticated2` on every service-account authentication; failed exchanges logged at FINE with the reason.
- Builds: `ServiceAccountCause` (FR-21).
- Folder owners' changes to accounts, rules and tokens are recorded in the account's history and in `jenkins.log` at INFO (who, what, when).

## 12. Milestones

| Date | Milestone |
|---|---|
| 15 Dec 2026 | Design review sign-off |
| 26 Jan 2027 | Service accounts, scopes, static tokens behind feature flag |
| 9 Feb 2027 | Providers, trust rules, exchange, history, rule tester |
| 23 Feb 2027 | Code freeze |
| 2 Mar 2027 | Weekly release |
| Apr 2027 | Design-partner production rollout (Halvorsen, Kestrel) |
| Jun 2027 | LTS baseline |

## 13. Open questions

1. Should the folder tab show a usage sparkline per account, or just "last used"?
2. Do we offer Bitbucket Pipelines as a third provider type in the first release, or wait for demand?
3. Naming: "service account" or "robot account"? Design partners were split 6–5.
4. Should the migration helper also offer to disable the old bot user after import?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Halvorsen Freight | Logistics, 1 controller, ~900 jobs | Narrow, self-service bot tokens | Dana K., Platform lead |
| Brightline Health | Healthcare SaaS, GitHub Actions heavy | Keyless access from Actions | Omar B., DevEx engineer |
| Kestrel Payments | Fintech, GitHub + self-hosted GitLab mirrors, 3 controllers | One rule per repository; long release tokens; matrix fan-out | Sven T., CI architect |
| Orbital Robotics | Embedded/robotics, GitLab.com | Self-service debugging of failed exchanges | Priya N., Build infrastructure |
</prd>
