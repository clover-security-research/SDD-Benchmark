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
# PRD — Inbound Webhook Triggers

**One line:** Give every job a first-class webhook URL that GitHub, GitLab, Bitbucket or any internal tool can call, with a per-hook secret, event filtering, payload-to-parameter mapping and a result sent back to the caller, so teams stop wiring the deprecated "Trigger builds remotely" token and four different plugins into their pipelines.

| | |
|---|---|
| **Status** | Approved for build — v1.3 |
| **Product manager** | Lena Vogt |
| **Engineering lead** | Arjun Mehta (Triggers & Queue team) |
| **Design** | Rosa Delgado |
| **Docs / DevRel** | Femi Adeyemi |
| **Design-partner review** | 25 Nov 2026 (call notes in shared drive) |
| **Code freeze for first weekly** | 16 Feb 2027 (target weekly 2.5xx, 23 Feb 2027) |
| **LTS baseline target** | June 2027 LTS line |

---

## 1. Background & problem

Most builds in Jenkins are started by something outside Jenkins: a push, a merge request, a tag, a deploy request from an internal portal, an alert from monitoring. Today there are three ways to get from that event to a build, and none of them is good:

- **"Trigger builds remotely (e.g., from scripts)".** The job stores an authentication token and anyone who knows it can call `job/<name>/build?token=…` or `buildWithParameters?token=…&ENV=staging`. `BuildAuthorizationToken` has been deprecated in core for a while and is only kept for compatibility. The token sits in URLs, in proxy logs and in shell history; there is no record of who called, with what, or why nothing happened.
- **Provider plugins.** The GitHub, GitLab and Bitbucket plugins each ship their own endpoint, their own way of matching a payload to a job and their own idea of how to report status back. Kestrel Payments runs all three because different business units use different forges, and their Jenkins team cannot answer "did the webhook arrive?" without reading three plugin logs.
- **The Generic Webhook Trigger plugin.** Installed on ~31% of controllers in the 2026 usage survey that run more than 200 jobs. It is the closest thing to what users want (map payload fields to parameters), but every job has its own token and there is no delivery history.

Support data: 167 tickets in the last 12 months tagged `triggers/webhook`, most of them a variation of "GitHub says it delivered, Jenkins did nothing". Median time to resolve: 3.1 days, mostly spent asking the Jenkins administrator to raise log levels.

> "When a push doesn't build, my developers can't see anything. They open a ticket, I turn on FINE logging for three plugins, and we wait for the next push." — Marta K., CI platform owner, Kestrel Payments

> "Our deploy portal already knows the build parameters and where it wants the result. We just need Jenkins to take a JSON body and call us back." — Daniel R., Staff engineer, Orbis Media

> "One push to our monorepo should start the five service pipelines that care about it. Today that's a seed job and a lot of glue." — Ana P., Build tooling lead, Halden Energy

## 2. Goals & non-goals

### Goals

- **G1 — One URL per hook, any provider.** A job owner creates a hook, pastes one URL and one secret into the provider, and builds start.
- **G2 — Every delivery is authenticated.** A build is started only by a delivery that carries proof that the sender knows the hook's secret.
- **G3 — Webhooks are not a side door.** A webhook never lets anyone start a build they could not start themselves with **Build Now**.
- **G4 — Developers can debug their own webhooks.** Anyone who works on a job can see what arrived, when, and why it did or did not start a build, without asking an administrator.
- **G5 — Tell the caller what happened.** The sender can learn the result of the builds it started.
- **G6 — Retries never double-deploy.** A provider retrying a delivery it already sent does not start the same builds twice.

### Non-goals

- Replacing SCM polling or the branch-discovery logic of Multibranch / Organization Folder projects. Multibranch keeps its own SCM event APIs.
- Commit-status APIs specific to a forge (GitHub Checks, GitLab pipelines). G5 is a generic JSON callback; forge-specific status stays in the provider plugins.
- Outbound notifications for builds not started by a hook.
- Removing "Trigger builds remotely" in this release (see §10).

## 3. Personas & access

| Persona | Who they are | What they do with webhooks |
|---|---|---|
| **Jenkins administrator** | Holds Overall/Administer. Central CI team. | Sets instance-wide webhook settings (§10). Rarely touches individual hooks. |
| **Job owner** | Holds Item/Configure on the job, usually a team's build or release lead. Several people on a team usually share this. | Creates hooks, chooses the provider, events, parameter mapping, extra jobs to start and callback; edits hooks their teammates created. |
| **Developer** | Holds Item/Read (often Item/Build) on the job. On most of our design partners' controllers this is every authenticated user. | Looks at the Deliveries tab to see why a push did or did not build; retries a delivery after fixing the Jenkinsfile. |
| **Sender** | GitHub, GitLab, Bitbucket Cloud, or an internal tool (deploy portal, alerting, Jira automation). | Calls the hook URL with a JSON body and the hook's secret. |

## 4. User stories

1. *As a job owner,* I click **Webhooks → Add webhook** on `payments-api`, choose **GitHub**, tick `push` and `pull_request`, copy the URL and secret into the repository settings, and the next push builds.
2. *As a job owner,* I map `$.ref` to the `BRANCH` parameter and `$.head_commit.id` to `GIT_SHA` so the Pipeline builds exactly what was pushed.
3. *As a job owner at Halden,* one hook on `monorepo-dispatch` also starts `svc-billing`, `svc-ledger` and `svc-reports`, each with the same `BRANCH` and `GIT_SHA`.
4. *As a release lead,* I set up the hooks for our team before I go on parental leave; my teammates keep adjusting filters and adding services while I'm away and nothing stops building.
5. *As a staff engineer at Orbis,* our deploy portal posts `{"service":"web","env":"staging","callback_url":"https://deploy.orbis.internal/api/requests/8812/result"}` and gets the result for that request posted back to it.
6. *As an ops engineer,* our alerting tool calls `…/webhook/<id>/?ENV=prod-eu` for one alert route and `?ENV=prod-us` for another, with the same signed body.
7. *As a developer,* I open the job's **Deliveries** tab, see "filtered: ref `refs/heads/feature/x` does not match `refs/heads/main`", expand the delivery to compare the headers and body with what GitHub shows, and fix the filter.
8. *As a developer,* after fixing a typo in the Jenkinsfile I click **Redeliver** on the failed delivery instead of pushing an empty commit.
9. *As a release lead,* GitHub retried a `release` delivery because our controller was slow to answer; the release pipeline ran once.

## 5. Functional requirements

### 5.1 Hooks

- **FR-1** Every job (Freestyle, Pipeline and any other `Job` type) has a **Webhooks** link. A job can have up to 20 hooks.
- **FR-2** A hook has: a name, a hook ID (random, part of the URL), a provider preset (**GitHub**, **GitLab**, **Bitbucket Cloud**, **Generic**), a secret, the events it reacts to, an optional ref pattern, a parameter mapping, a list of **also start** jobs, an optional callback URL, and an enabled switch.
- **FR-3** **Also start** lists other jobs, by full name (for example `halden/services/svc-billing`), that are started by the same delivery in addition to the hook's own job. Each started job receives the mapped parameters it defines; parameters it does not define are dropped, as with any parameterized build today.
- **FR-4** Builds started by a hook run as the hook's **owner**: the user who created it. The owner is shown at the top of the hook page. Any job owner can edit a hook's events, ref pattern, mapping, **also start** list and callback; editing does not change the owner, so a team's hooks keep working when the person who set them up is away or has moved on (story 4). **Take ownership** makes the current user the owner.
- **FR-5** When a hook is created Jenkins generates the secret and shows it once with a copy button. **Regenerate secret** replaces it. For GitLab, where the project admin picks the token in GitLab's UI, the job owner may instead paste their own secret.

### 5.2 Receiving deliveries

- **FR-6** Deliveries are `POST https://<jenkins>/webhook/<hook-id>/` with a JSON body (or GitHub's form-encoded `payload=` body). A delivery is accepted when it carries the hook's secret in the preset's usual form:
  - GitHub: `X-Hub-Signature-256: sha256=<HMAC-SHA256 of the request body with the secret>`
  - Bitbucket Cloud: `X-Hub-Signature: sha256=<HMAC-SHA256 of the request body with the secret>`
  - GitLab: `X-Gitlab-Token: <secret>`
  - Generic: `X-Jenkins-Signature: sha256=<HMAC-SHA256 of the request body with the secret>`
- **FR-7** The event type comes from `X-GitHub-Event`, `X-Gitlab-Event` or `X-Event-Key`; for Generic hooks from the body's `event` field (default `trigger`).
- **FR-8** Jenkins answers `202 Accepted` with `{"delivery": "<delivery id>"}` as soon as the delivery is accepted and processes it in the background, so providers with a 10-second timeout never retry because of a slow queue.
- **FR-9** Like `buildWithParameters` today, any hook also takes build parameters from the URL query string: `/webhook/<hook-id>/?ENV=prod-eu&DRY_RUN=false`. Query-string values take precedence over values mapped from the body, so one sender configuration can serve several environments by URL (story 6) and existing scripts migrate by changing only the path.
- **FR-10** The delivery ID is the provider's own (`X-GitHub-Delivery`, `X-Gitlab-Event-UUID`, `X-Request-UUID` for Bitbucket, `X-Jenkins-Delivery` for Generic). If none is sent, Jenkins generates one.
- **FR-11** A disabled hook answers `202` and records the delivery as `disabled`; an unknown hook ID answers `404`; a delivery without a matching secret answers `403` and is recorded as `rejected`.

### 5.3 Filtering and parameter mapping

- **FR-12** Events: a multi-select per preset (GitHub `push`, `pull_request`, `release`, `workflow_dispatch`, …; GitLab `Push Hook`, `Merge Request Hook`, `Tag Push Hook`, …; Generic: free text).
- **FR-13** Ref pattern: an optional glob matched against the ref the preset extracts (`$.ref`, `$.object_attributes.target_branch`, `$.push.changes[0].new.name`; Generic: `$.ref`).
- **FR-14** Parameter mapping: rows of *parameter name ← JSONPath*. Presets come with sensible defaults (`BRANCH`, `GIT_SHA`, `SENDER`). A mapped value is truncated to 4 KB.
- **FR-15** The reserved mapping target `callback_url` (§5.5) can be mapped like any other field; by default it maps `$.callback_url` for Generic hooks.

### 5.4 Duplicate deliveries

- **FR-16** Providers retry deliveries they believe failed and occasionally send the same delivery twice. A delivery whose delivery ID already appears in the hook's delivery history is recorded as `duplicate` and starts nothing (G6, story 9).

### 5.5 Result callback

- **FR-17** When every build started by a delivery has completed, Jenkins sends one `POST` with a JSON body `{hook, delivery, builds:[{job, number, result, url}], result}` to the delivery's callback URL.
- **FR-18** The callback URL is the one the delivery supplies (the `callback_url` mapping, or a `callback_url` query parameter), otherwise the hook's configured callback URL. This lets one hook serve a portal that tracks each request at its own URL (story 5).
- **FR-19** Callbacks use Jenkins' proxy settings, follow redirects, time out after 10 seconds and are retried 3 times with back-off on 5xx or connection errors.
- **FR-20** The callback's outcome (status code, latency, and the first 4 KB of the response body) is stored on the delivery and shown in the Deliveries tab. Portals often answer an unexpected body with an error message that explains what they wanted.

### 5.6 Deliveries tab

- **FR-21** The job's **Deliveries** tab lists the last 500 deliveries of each hook: time, source IP, event, delivery ID, outcome (`triggered`, `filtered`, `duplicate`, `disabled`, `rejected`), builds started (with links) and callback outcome.
- **FR-22** Expanding a delivery shows it exactly as received — all request headers, the query string and the body — next to the parameters Jenkins mapped from it, so a developer can compare it with the provider's own delivery log line by line (story 7).
- **FR-23** Each delivery row has a **Redeliver** action that runs the stored delivery through filtering, mapping and starting builds again, as a new delivery that references the original. It skips the secret check, which already passed when the delivery first arrived. Anyone who can see the Deliveries tab can redeliver, so a developer does not have to ask the provider's admin to resend (story 8).

### 5.7 CLI and REST API

- `list-webhooks <job>`, `create-webhook <job> --preset … --name …` (prints the secret once), `delete-webhook <job> <hook-id>`, `redeliver-webhook <job> <delivery-id>`.
- `job/<name>/webhooks/api/json` lists hooks (without secrets) and `job/<name>/webhooks/<hook-id>/deliveries/api/json?depth=1` returns deliveries with the same detail as FR-22.
- Hooks are part of the job's `config.xml` (§8), so `update-job`, `config.xml` POST and Job DSL / Configuration-as-Code round-trip them.

## 6. Non-functional requirements

- `202` within 200 ms at p99 for 50 deliveries/s per controller.
- Background processing must not hold the `Queue` lock longer than scheduling a build already does.
- Delivery history survives a controller restart.
- No new runtime dependency in core; FR-14 uses a small built-in JSONPath subset (`$`, `.name`, `[n]`, `['name']`).

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `WebhookRootAction` | New, `UnprotectedRootAction` at `/webhook/` | Looks up the hook by ID, checks the preset's secret (FR-6) against the raw request body, stores the raw delivery, answers `202`, hands off to the dispatcher. Registered with a `CrumbExclusion` for `/webhook/`. |
| `WebhookDispatcher` | New | Bounded queue (10,000) drained by a pool of worker threads (4 by default, §10) so that one slow filter or `Queue` contention never blocks receiving. Deliveries are processed in parallel, in arrival order per worker. |
| `WebhookQueueItemAuthenticator` | New, built-in `QueueItemAuthenticator` | For queue items carrying a `WebhookCause`, returns the authentication of the user named in the cause's `runAs` field. Installed ahead of any configured authenticator for those items only. |
| `DeliveryStore` | New | One JSON file per delivery under `$JENKINS_HOME/jobs/<job>/webhooks/<hook-id>/deliveries/`, with an in-memory index of the last 500 per hook rebuilt at startup. |
| `WebhookCallbackNotifier` | New, `RunListener` | Waits until all builds of a delivery are complete, then sends the callback with `ProxyConfiguration.newHttpClient()`. |
| `WebhookCause` | New, extends `Cause.RemoteCause`'s display | "Started by webhook *name* (delivery *id*) from *source IP*". |

### 7.2 Identity

Receiving runs as anonymous (the endpoint is unprotected; the secret is the credential). Everything after the dispatcher hand-off runs as the hook's owner: the worker uses `ACL.as2(owner)` to resolve the hook's job and each **also start** job by full name with `Jenkins.get().getItemByFullName(...)`, and schedules each build with `ParameterizedJobMixIn.scheduleBuild2` carrying a `WebhookCause(runAs = owner)` and a `ParametersAction`. The built-in `WebhookQueueItemAuthenticator` then gives the build itself the owner's authentication, so credentials, `build` steps and SCM access behave exactly as when the owner presses **Build Now**.

### 7.3 Delivery sequence

1. `WebhookRootAction` reads the body (max 5 MB), resolves the hook, checks the secret per FR-6, writes the raw delivery (headers, query string, body, source IP, receive time) to `DeliveryStore` with status `received`, and answers `202`.
2. A dispatcher worker picks the delivery up.
3. **Duplicate check:** the worker looks up the delivery ID in the hook's history index; if present with a final outcome, the delivery is `duplicate`.
4. **Filter:** event type (FR-7) and ref pattern (FR-13).
5. **Parameters:** mapping rows are evaluated against the body (FR-14); query-string parameters are then applied on top (FR-9).
6. **Start:** for the hook's job and each **also start** job, as in §7.2.
7. **Record:** the outcome, mapped parameters and started builds are written to the delivery and its index entry gets its final outcome.
8. On completion of all builds, `WebhookCallbackNotifier` sends the callback (FR-17 – FR-19) and writes its outcome to the delivery (FR-20).

**Redeliver** (FR-23) enqueues a copy of the stored delivery at step 2 with a new delivery ID of the form `<original>-r<n>`.

## 8. Data model & permissions

**Hook** (stored as a `WebhooksJobProperty` in the job's `config.xml`): `id` (UUID), `name`, `preset`, `secret` (`hudson.util.Secret`), `owner` (user ID), `events`, `refPattern`, `mappings` (list of name/path), `alsoStart` (list of full names), `callbackUrl`, `enabled`, `createdBy`, `createdAt`, `lastEditedBy`, `lastEditedAt`.

**Delivery** (JSON file): `id`, `hookId`, `receivedAt`, `sourceIp`, `headers` (map, as received), `query`, `body`, `event`, `outcome`, `parameters`, `builds`, `callback` {`url`, `status`, `latencyMs`, `responseBody` (first 4 KB)}, `redeliveryOf`.

| Action | Who |
|---|---|
| See the Webhooks link, hook pages (without secret) and the Deliveries tab, including expanded deliveries and the deliveries API | Item/Read on the job |
| Create a hook, edit any hook of the job, enable/disable, delete, take ownership, regenerate secret | Item/Configure on the job |
| Redeliver a delivery (UI, CLI, API) | As in FR-23 |
| Send a delivery | Any caller presenting the hook's secret (FR-6) |
| Change instance-wide webhook settings | Overall/Administer |

## 9. Metrics & logging

- Metrics: deliveries/min by outcome, `202` latency, dispatcher queue depth, time from delivery to build start, callback success rate.
- Each hook keeps `created`, `edited` (field names changed), `secret regenerated`, `ownership taken` entries on the hook page, visible to Item/Read.
- Success metrics: `triggers/webhook` tickets down 50% six months after LTS; 40% of jobs using "Trigger builds remotely" converted within a year; median "push to build start" under 5 s for design partners.

## 10. Rollout & configuration

- Ships in core with no feature flag. System property `jenkins.webhooks.enabled=false` hides the feature.
- **Manage Jenkins → System → Webhooks** (Overall/Administer): dispatcher workers (default 4), history size per hook (default 500), callback timeout (default 10 s).
- **Migration:** jobs using "Trigger builds remotely" show a banner, **Convert to webhook**, that creates a Generic hook with the old token as secret and owner = the user converting. The old option stays and keeps working until at least the 2028 LTS.
- Remote-trigger documentation and the job configuration help point to Webhooks.

| Date | Milestone |
|---|---|
| 14 Dec 2026 | UX review of Webhooks and Deliveries pages |
| 18 Jan 2027 | Endpoint, presets and dispatcher feature-complete on `master` |
| 1 Feb 2027 | Callback and Redeliver feature-complete |
| 16 Feb 2027 | Code freeze, design-partner beta (Kestrel, Orbis, Halden, Tamarind) |
| 23 Feb 2027 | First weekly |
| June 2027 | LTS baseline |

## 11. Open questions

1. Should the hook page show a ready-made `curl` example for Generic hooks? (Leaning yes.)
2. Do we offer a **Send sample delivery** button that posts the preset's example body? Two partners asked.
3. Should Bitbucket Data Center be its own preset or documented as Generic? (Leaning own preset in 2.5xx+2.)
4. History export as NDJSON for partners who ship it to their log platform.

## 12. Dependencies

- No new plugin or library dependencies.
- Pipeline: `WebhookCause` must render in the Pipeline Graph View "started by" line (owned by the Pipeline UX team, small change).

## 13. Future

- Folder-level hooks shared by all jobs in a folder.
- Per-hook rate limits.
- Forge-specific status reporting through the provider plugins, driven by the same delivery record.

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Kestrel Payments | Fintech, ~1,400 jobs, GitHub + GitLab + Bitbucket | One webhook model for all forges, visible delivery history | Marta K., CI platform owner |
| Orbis Media | Streaming, internal deploy portal | JSON in, parameters out, result posted back per request | Daniel R., Staff engineer |
| Halden Energy | Utilities, monorepo | One push starts several service pipelines | Ana P., Build tooling lead |
| Tamarind Health | Healthcare SaaS, alert-driven runbooks | Trigger runbook jobs from alerting with per-route parameters | Chris L., SRE manager |
</prd>
