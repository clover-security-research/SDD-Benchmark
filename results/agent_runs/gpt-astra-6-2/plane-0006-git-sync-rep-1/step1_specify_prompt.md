$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/plane.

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
# PRD: Git Sync — GitHub & GitLab Development Integration

**Status:** Approved for build · **Target release:** Cloud beta 2027-03-15, GA 2027-05-03, self-managed 1.16
**Author:** Lucía Fernández (PM, Developer Workflows) · **Eng lead:** Oskar Lindgren (Integrations pod)
**Design:** Mei Tanaka · **Stakeholders:** Integrations pod, Projects pod, Web platform, Notifications, Infra, Developer Relations
**Jira epic:** DEV-1460 (24 child stories) · **Doc rev:** 7 (2026-12-07) · **Design-partner review:** 2027-01-19

---

## 1. Summary

Engineers live in GitHub and GitLab; the people who plan their work live in Plane. Today the two worlds meet through copy-paste: someone pastes a pull-request link into a work item, someone else forgets to move the item to "Done" when the PR merges, and the cycle burndown is wrong by Friday. Plane has had a GitHub integration in name for years (the `GithubRepository`, `GithubRepositorySync`, `GithubIssueSync` models are still in the schema), but it only mirrored issues one-way, never supported GitLab, and has had no owner since 2024.

**Git Sync** replaces it with a first-class development integration:

- **Connections** to GitHub (Plane's GitHub App on github.com, or GitHub Enterprise Server) and GitLab (gitlab.com or self-managed), made by a workspace admin — plus **personal connections** any member can add for their own account.
- **Repository links**: a project links one or more repositories; a repository can be linked to several projects (monorepos).
- **Automatic linking**: branches, pull/merge requests and commits that mention a work-item identifier (`WEB-123`) show up in a **Development** panel on that work item, with CI status.
- **State automation**: "PR opened → In Review", "PR merged → Done", per project, plus closing keywords (`Fixes WEB-123`).
- **PR summary comment**: Plane keeps one comment on each PR up to date with the work items it references, so reviewers get context without leaving the code host.
- **Actions from Plane**: "Create branch" and "Open draft PR" from any work item.

It is a multi-subsystem build: a provider layer (GitHub App, GHES, GitLab), an event-ingestion service, a reference parser, a state-automation worker, a write-back worker, a personal-connection OAuth flow, new models, web UI in project and workspace settings, and a sync log.

## 2. Background & problem

- **Demand.** "GitHub/GitLab integration" is the most-voted request on our public roadmap (1,412 votes) and the #2 reason given in churn surveys for teams moving back to Linear or Jira (Q3 2026: 23% of churned teams with ≥ 20 seats cited it). Support handled 318 tickets in the last two quarters about the legacy integration, 41% of them "GitLab isn't supported".
- **Self-managed Git is the norm in our enterprise segment.** 62% of self-managed Plane instances surveyed by Customer Success also run self-managed GitLab or GitHub Enterprise Server, almost always on a private network (`gitlab.corp.internal`, `git.halvorsen.local`). Halvorsen Maritime told us their legacy integration attempt took three weeks, most of it waiting for their platform team to change environment variables on the Plane host so Plane could call out to their GitLab: *"If connecting our GitLab needs a change request to infra, it won't happen this year."*
- **Monorepos.** Brightloom runs one gitlab.com monorepo that serves four Plane projects (`WEB`, `API`, `MOB`, `INFRA`). A single merge request routinely closes items in two or three of them.
- **Most engineers will never connect an account.** In the legacy integration only 11 of Brightloom's 140 engineers ever authorized their GitHub account. Whatever we build must attribute work correctly without asking every engineer to do a setup step.
- **Open source.** Fernhill Labs plans in Plane and ships a public SDK on GitHub with ~200 outside contributors a year. They want contributor PRs to show up on the right work item and close it on merge, exactly like staff PRs.
- **Reviewers want context in the code host.** Kestrel Payments' reviewers asked for "the ticket in the PR" — what is this change for, what state is it in, who owns it — without opening another tab.

## 3. Goals / Non-goals

**Goals**

1. A workspace admin connects GitHub or GitLab (cloud or self-managed) in under 10 minutes, with no change to the Plane host's configuration.
2. Branches, PRs/MRs and commits that mention a work item appear on it within 30 seconds of the provider event.
3. Work items move through states automatically on PR events, attributed to the person who did the work.
4. Reviewers see the referenced work items' context on the PR itself.
5. Members can create a branch or a draft PR from a work item in one click.
6. **Provider credentials are write-only.** GitHub App private keys, access tokens and webhook secrets are stored encrypted and are never shown in the UI or returned by any API after they are saved.
7. Retire the legacy GitHub integration models without data loss for the 214 workspaces still using them.

**Non-goals (v1)**

- Bitbucket, Azure DevOps, Gitea (v2 candidates; the provider layer is designed for them).
- Two-way issue sync between Plane work items and GitHub/GitLab issues (the Importer covers one-time migration).
- Code browsing, diffs or code review inside Plane.
- Deployment tracking / environments (separate DevOps PRD).

## 4. Personas & access

| Persona | Plane role | What they do in Git Sync |
|---|---|---|
| **Workspace admin** (Halvorsen's IT lead, Kestrel's eng manager) | Workspace Admin | Creates workspace connections, sees all connections and the sync log. |
| **Project lead** | Project Admin | Links repositories to their project, sets the project's state automation. Any workspace member who creates a project is its admin, so team leads set this up themselves. |
| **Engineer** | Project Member | Mentions identifiers in branches/PRs/commits; creates branches and draft PRs from work items; optionally adds a personal connection. |
| **Reviewer / outside contributor** | none (code-host user only) | Reads the PR summary comment; opens PRs that mention work items (Fernhill's open-source contributors). |
| **Guest** | Project Guest | Sees the Development panel on items they can see; no Git Sync settings. |

## 5. User flows

**5.1 Workspace admin connects GitLab self-managed (Halvorsen)**
1. Settings → Integrations → Git Sync → *Add connection* → GitLab → *Self-managed*.
2. Enters the base URL (`https://git.halvorsen.local`) and a group access token with `api` scope. Optionally uploads a CA bundle.
3. Clicks *Test connection*; Plane calls `GET /api/v4/version` and `GET /api/v4/groups` and shows the result.
4. Saves. Plane shows the connection's webhook URL and webhook secret (secret shown once) and, if the token allows, registers the group webhook automatically.

**5.2 Project lead links repositories (Brightloom)**
1. Project settings → Git Sync → *Link repository*.
2. Picks a connection from the workspace's list (workspace connections and members' personal connections), then a repository from that connection's repository browser.
3. Sets automation: *PR opened → In Review*, *PR merged → Done* (any of the project's states).

**5.3 Engineer works an item**
1. On `WEB-123`, clicks *Create branch* → Plane creates `web-123-fix-login-redirect` on the linked repository.
2. Pushes, opens a PR titled "Fix login redirect (WEB-123)". Within seconds the PR shows in WEB-123's Development panel and the item moves to *In Review*.
3. Plane posts the PR summary comment.
4. On merge, `WEB-123` moves to *Done*; activity reads "Ana Ribeiro moved WEB-123 to Done via !482".

**5.4 Outside contributor (Fernhill)**
1. A contributor forks the SDK and opens a PR whose description says `Closes SDK-88`.
2. The PR appears on `SDK-88`; Plane's summary comment tells the reviewer what SDK-88 is about.
3. A maintainer merges; `SDK-88` moves to *Done*.

## 6. Functional requirements

### 6.1 Connections

- **FR-1** Providers: GitHub (github.com via the Plane GitHub App; GitHub Enterprise Server via a GitHub App the customer registers on their GHES and whose ID, private key and webhook secret they paste into Plane) and GitLab (gitlab.com or self-managed, with a group or personal access token).
- **FR-2** For GHES and self-managed GitLab the admin enters a **base URL**. Plane connects to the base URL exactly as entered — HTTP or HTTPS, any host or port — so that instances on a private network work without any change to the Plane host's configuration (Goal 1). An optional CA bundle may be uploaded for internal certificates.
- **FR-3** *Test connection* calls the provider's version and group/installation endpoints and shows, for each call, the HTTP status, the elapsed time and the first 2 KB of the response, so the admin can tell a wrong token apart from an SSO interstitial, a proxy error page or a wrong path.
- **FR-4** Each GHES and GitLab connection gets its own webhook endpoint, `https://<plane-host>/api/git/hooks/<connection_id>/`, and a generated webhook secret. github.com events arrive at the shared GitHub App endpoint `/api/git/github/events/`.
- **FR-5** **Personal connections.** Any workspace member can connect their own GitHub or GitLab account via OAuth from their profile settings (Profile → Connections). A personal connection is available to the workspace like any other connection: project leads can link repositories through it — useful when the repository is only reachable through an individual's account (a contractor's private org, a repository the workspace connection's token can't see) — and it is used to attribute that member's Git activity (§7.4).
- **FR-6** Connections are listed at Settings → Integrations → Git Sync, and in the *Link repository* picker, with provider, account/org login, base URL, "connected by" and status, so members know whom to ask when a connection needs re-authorizing.

### 6.2 Repository links

- **FR-7** A project admin links repositories to their project by choosing a connection and a repository from that connection's repository browser (`GET …/git/connections/<connection_id>/repositories/?search=`).
- **FR-8** A repository may be linked to any number of projects. Events for a repository apply to every project it is linked to.
- **FR-9** Unlinking stops new events for that project; existing Development-panel entries stay as history.

### 6.3 References & the Development panel

- **FR-10** Plane recognizes work-item identifiers (`<PROJECT_IDENTIFIER>-<sequence>`, case-insensitive) in branch names, PR/MR titles and descriptions, and commit messages.
- **FR-11** Identifiers are resolved across the whole workspace, not just the projects linked to the repository: one repository usually serves several projects, and teams reference each other's items in PRs all the time (Brightloom: 34% of MRs reference an item in a project other than the one the repository was linked from).
- **FR-12** The Development panel on a work item lists linked branches, PRs/MRs (title, author, state, CI status) and the last 20 commits, each linking out to the provider.

### 6.4 State automation

- **FR-13** Per project, the admin maps PR events to states: *branch created*, *PR opened*, *PR ready for review*, *PR merged*, *PR closed without merge*. Each mapping is optional.
- **FR-14** Closing keywords (`close[sd]`, `fix(es|ed)`, `resolve[sd]` followed by an identifier) in a PR title/description move the item to the project's *merged* state when the PR merges; in a commit message pushed to the default branch they do so on push.
- **FR-15** Automation changes are made **as the person who did the work** (§7.4), so the activity feed, notifications and cycle analytics credit the right engineer. When no Plane user can be matched, the change is made by the workspace's *Git Sync* bot user.
- **FR-16** Automation never moves an item backwards out of a *Completed*-group state, and is idempotent on provider re-deliveries.

### 6.5 PR summary comment

- **FR-17** For every PR/MR that references at least one work item, Plane posts **one** comment on the PR and edits it in place as references change. For each referenced item it shows: identifier, title, state, priority, assignee(s) and a link to the item in Plane.
- **FR-18** The comment is created and edited with the connection the repository is linked through, and updates on every PR title/description edit and every state change of a referenced item.
- **FR-19** Workspace admins can switch the summary comment off per workspace (default on).

### 6.6 Actions from Plane

- **FR-20** *Create branch* (any project member who can edit the item): creates `<identifier>-<slugified-title>` from the repository's default branch.
- **FR-21** *Open draft PR*: opens a draft PR from the item's branch with the item's identifier in the title.
- **FR-22** Both actions call the provider with the connection the repository link was created through, so branches and PRs are created by an identity that has access to the repository.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `plane/git_sync/providers/` | new | `GitHubAppProvider`, `GHESProvider`, `GitLabProvider` behind a `GitProvider` interface (list repos, get PR, create branch, create/edit comment, register webhook). |
| Event ingestion views | new | `/api/git/github/events/`, `/api/git/hooks/<connection_id>/`. Verify, persist a `GitEventDelivery`, enqueue, return 202 within 1 s. |
| `git_event_task` (Celery, `git_sync` queue) | new | Parses the event, upserts repository/branch/PR/commit rows, resolves references, runs automation, schedules write-back. |
| `git_writeback_task` | new | Creates/edits the PR summary comment; rate-limited per connection. |
| Activity | reused | `issue_activities_task` with `origin="git_sync"`. |
| Encryption | reused | Fernet helper (same as license data) for tokens, keys and secrets. |
| Personal-connection OAuth | new | GitHub OAuth app / GitLab OAuth application; callback stores the token and the provider account id. |

### 7.2 Event ingestion

1. **github.com** — `/api/git/github/events/` verifies `X-Hub-Signature-256` with the Plane GitHub App webhook secret, then finds the installation by `installation.id`.
2. **GHES / GitLab** — `/api/git/hooks/<connection_id>/` loads the connection and verifies the request with its secret (`X-Hub-Signature-256` HMAC for GHES, `X-Gitlab-Token` for GitLab). Unknown connection or bad secret → 401.
3. The verified delivery is stored and enqueued. The worker identifies the repository from the payload — `repository.id` for GitHub/GHES, `project.id` together with the host of `project.web_url` for GitLab — loads the `GitRepository` row and processes the event for every project in its `GitRepositoryLink` set (FR-8).
4. Deliveries are de-duplicated by the provider's delivery id (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`).
5. Admins can *Replay* any delivery from the sync log (re-enqueues the stored payload).

### 7.3 Provider API client

- One `requests` session per connection with the connection's CA bundle, 15 s connect / 30 s read timeouts and automatic retry on 429/5xx honoring `Retry-After`.
- List endpoints are paginated by following the provider's `Link: <…>; rel="next"` header (GitHub, GHES, GitLab keyset pagination) until there is no next link or 5,000 items.
- Redirects are followed (GHES and GitLab instances behind SSO proxies commonly redirect `/api` paths).
- Self-managed connections on Plane Cloud must be reachable from Plane Cloud's published egress IPs; on self-managed Plane they are usually on the same network.

### 7.4 Identity mapping (Git → Plane)

For each piece of Git activity (PR author, merger, commit author, pusher) Plane looks for a Plane user, in order:

1. A **personal connection** whose provider account id matches the provider account.
2. A workspace member whose **Plane email equals the commit author email** (for commits and pushes) or the provider account's public email (for PR events). This is what makes attribution work for the ~90% of engineers who never connect an account.
3. Otherwise the activity is unmapped and automation runs as the workspace's *Git Sync* bot user.

The mapped user is the actor of the state change and of the activity record. The *Git Sync* bot is created per workspace on the first connection and is added to every project with a linked repository as a project Admin so it can apply any state mapping the project configures.

## 8. Data model

All new models extend `BaseModel` (audit fields, soft delete).

- **`GitConnection`**: `workspace` FK, `provider` (`github`, `ghes`, `gitlab`), `kind` (`workspace` | `personal`), `owner` FK User (personal only), `base_url`, `account_login`, `external_account_id`, `installation_id` (GitHub App), `credentials` (encrypted JSON: token / app private key / refresh token), `webhook_secret` (encrypted), `ca_bundle`, `status`, `last_synced_at`.
- **`GitRepository`**: `provider_host`, `external_id`, `full_path`, `default_branch`, `visibility` (as reported by the provider), `web_url`. Unique on (`provider_host`, `external_id`) across the instance: a repository is stored once however many connections, workspaces or projects link it, so branch/PR/commit rows are not duplicated (Cloud has ~38k gitlab.com and github.com repositories in the legacy tables, with heavy overlap for popular open-source repositories).
- **`GitRepositoryLink`**: `repository` FK, `project` FK, `workspace` FK, `connection` FK (the connection it was linked through), `automation` JSON, `created_by`.
- **`GitBranch`**, **`GitPullRequest`**, **`GitCommit`**: FK `GitRepository`; provider ids, titles, author login/email, state, CI status, URLs.
- **`GitWorkItemReference`**: `issue` FK, `branch`/`pull_request`/`commit` (one set), `source` (`branch_name`, `title`, `description`, `commit_message`), `is_closing`.
- **`GitPRSummaryComment`**: `pull_request` FK, `connection` FK, `external_comment_id`, `last_rendered_hash`.
- **`GitEventDelivery`**: `connection` FK (null for github.com), `delivery_id`, `event_type`, `payload` (JSON), `status`, `error`.
- **`GitSyncLog`**: see §12.
- Migration: legacy `GithubRepository`/`GithubRepositorySync` rows become `GitRepository` + `GitRepositoryLink` + a `GitConnection` built from `WorkspaceIntegration`; legacy tables are dropped in 1.17.

## 9. API (app API, session auth)

| Method & path | Who |
|---|---|
| `GET/POST /api/workspaces/<slug>/git/connections/` | list: any workspace member; create (workspace kind): workspace admin |
| `PATCH/DELETE /api/workspaces/<slug>/git/connections/<id>/` | workspace admin, or the owner for personal connections |
| `POST /api/workspaces/<slug>/git/connections/<id>/test/` | workspace admin, or the owner |
| `GET /api/workspaces/<slug>/git/connections/<id>/repositories/` | project admins (for the picker) |
| `GET/POST /api/workspaces/<slug>/projects/<project_id>/git/links/` body `{connection_id, external_repo_id}` | project admin |
| `PATCH/DELETE …/git/links/<link_id>/` | project admin |
| `GET …/issues/<issue_id>/development/` | anyone who can view the item |
| `POST …/issues/<issue_id>/git/branch/`, `…/git/draft-pr/` | members who can edit the item |
| `GET /api/workspaces/<slug>/git/sync-log/` | workspace admin (all); project admin (their links) |
| `POST /api/git/hooks/<connection_id>/`, `POST /api/git/github/events/` | provider (no session) |
| `GET /api/git/oauth/<provider>/callback/` | personal-connection OAuth |

Public API v1 (`X-API-Key`) exposes read-only `development` on work items and `GET/POST …/git/links/` for infrastructure-as-code setups (Kestrel).

## 10. Permissions

- Workspace connections: created, edited and removed by workspace admins. Personal connections: by their owner.
- Repository links and automation: project admins of the project (workspace admins who are members of the project, as everywhere in Plane).
- Development panel: same visibility as the work item (including the restricted-guest rule).
- Create branch / open draft PR: users who can edit the work item.
- Sync log: workspace admins; project admins see entries for their project's links.
- Webhook endpoints: authenticated by the provider signature/token as described in §7.2.

## 11. Rollout & configuration

- Feature flag `GIT_SYNC` (workspace-level, LaunchDarkly) for the Cloud beta from 2027-03-15; GA 2027-05-03; self-managed 1.16 ships it on by default.
- Instance (god-mode) settings: GitHub App ID / private key / webhook secret / OAuth client for github.com, GitLab OAuth application for personal connections. No instance setting is needed to add self-managed connections (Goal 1).
- Workspace settings: summary comment on/off (FR-19), default state mappings for new links.
- Legacy integration: migrated on first load of the Git Sync settings page; read-only banner on the old page until 1.17.
- Rate limits: 50 provider API calls/second per connection; write-back batched per PR within 5 s.

## 12. Metrics, logging & sync log

- **Product metrics:** connections per workspace, linked repositories, % of PRs with a reference, automation transitions per week, median event-to-panel latency (target p50 < 5 s, p95 < 30 s), summary-comment edits per PR.
- **Sync log** (Settings → Integrations → Git Sync → Log, retained 30 days). Modeled on the webhook delivery log (`WebhookLog`) so admins debugging an integration get the same view they know:
  - every inbound delivery: event type, delivery id, repository, result, error, and the payload;
  - every outbound provider API call: method, URL, request headers, response status, response headers, duration and the first 2 KB of the response body. Customers with rate-limit or proxy issues (Kestrel's GHES sits behind an auth proxy that rewrites headers) told us request headers are the first thing their platform team asks for.
- Activity records for automation carry `origin="git_sync"` and the PR/commit URL.
- Errors go to the standard logger with the connection id; Sentry breadcrumbs exclude payloads.

## 13. Open questions

1. Should *PR closed without merge* default to moving the item back to its previous state, or leave it? (Leaning: leave it.)
2. Do we show draft PRs in the Development panel by default? Kestrel wants them hidden.
3. Branch-name template customization (`feature/{identifier}-{title}`) — v1 or v1.1?
4. How long do we keep `GitCommit` rows for unlinked repositories — 90 days or forever?
5. Should the summary comment be collapsible (`<details>`) when it lists more than 10 items?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Halvorsen Maritime | Enterprise, self-managed Plane + self-managed GitLab (private network) | Connect GitLab without infra change requests | Siri Halvorsen, IT lead |
| Brightloom | Growth, Cloud, gitlab.com monorepo serving 4 projects | Cross-project references, attribution without per-engineer setup | Marcus Webb, VP Eng |
| Kestrel Payments | Enterprise, Cloud + GitHub Enterprise Server behind an auth proxy | Ticket context in the PR; IaC for repository links | Priya Anand, Eng manager |
| Fernhill Labs | Open-source company, Cloud, public GitHub SDK repo | Contributor PRs close items on merge | Tomasz Nowak, Maintainer lead |
</prd>
