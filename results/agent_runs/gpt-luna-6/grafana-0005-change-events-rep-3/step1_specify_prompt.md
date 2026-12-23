$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/grafana.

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
# PRD — Change Events: deploy and change markers from GitHub, GitLab, Argo CD and any CI

**One-liner:** Point your CI/CD tool at Grafana once, and every deploy, rollback, config change and feature-flag flip shows up on the dashboards, in Explore and next to your alerts, with the commit and PR it came from. Grafana can also keep alerts quiet while a deploy is in progress.

| | |
|---|---|
| **Status** | Approved for build (design review 2026-12-03) |
| **Product manager** | Priya Nandakumar |
| **Engineering lead** | Tomás Rinaldi (Dashboards & Annotations squad) |
| **Alerting liaison** | Ingrid Solberg (Alerting squad) |
| **Design** | Hana Kowalczyk |
| **Docs** | Marcus Feld |
| **Feature toggle** | `changeEvents` |
| **Target** | Public preview in Grafana 13.6 (2027-03-24); GA in Grafana 14.0 (2027-06) |

---

## 1. Background and problem

"What changed?" is the first question in every incident review, and Grafana does not answer it today. Teams that want deploy markers on their dashboards write their own glue: a CI step that calls `POST /api/annotations` with a service-account token, a second step that calls the Alertmanager silences API to keep the pager quiet during the rollout, and a third that deletes the silence afterwards. Every team writes this differently, the tokens live in CI secrets with Editor or Admin rights, and the markers rarely carry anything more useful than "deploy".

What we heard:

- **Support:** 212 tickets in the last 12 months tagged `annotations-api` or `deploy-markers`; the top three themes are "how do I post deploy markers from GitHub Actions", "my markers only show on one dashboard", and "how do I mute alerts during a deploy".
- **Community:** the "native deployment annotations / webhooks" request is the 4th most-upvoted open feature request on the community forum and has 600+ reactions on GitHub.
- **Usage:** in instances that report usage stats, 31% of API-created annotations are created by service accounts whose names contain `ci`, `deploy`, `github` or `argo`, so a large share of annotation traffic is already deploy markers built by hand.
- **Design partners** (Appendix A) told us the same thing in different words. Halvorsen Shipping: "We have three GitLab instances and two Argo clusters. I want one place in Grafana that knows what was deployed where." Northwind Retail: "Our platform team ships to fourteen business units, each in its own Grafana org. Today they paste the same deploy script into fourteen pipelines."

Competing observability tools all ship some form of "deployment tracking". In the 2026 H2 win/loss review, missing deploy tracking came up in 9 lost deals.

## 2. Goals and non-goals

### Goals

1. **Zero-script setup.** Connecting GitHub, GitLab, Argo CD or a generic CI system takes one form and one URL, with no CI scripts and no long-lived Grafana tokens in CI.
2. **Changes everywhere you look.** Everyone who can open a dashboard sees what changed for the services on that dashboard, in the time range they're looking at.
3. **Context, not just a line.** A marker tells you the commit, the author, the PR title and the diff size, without leaving Grafana.
4. **Quiet during deploys, loud otherwise.** Teams that opt in get no pages for the expected noise of a rollout, and alerts come back as soon as the deploy is over.
5. **Turning off a source is instant.** Disabling or deleting a source stops it from writing anything into Grafana from the next delivery on. This is the documented response if a webhook secret leaks.
6. **One platform team, many orgs.** A platform team can feed several Grafana orgs from one source.

### Non-goals

- Building a deployment orchestrator. Grafana records changes; it does not trigger or approve them.
- Change-risk scoring or "this deploy caused that incident" correlation. Planned for after GA.
- Replacing the annotations API. Hand-built annotations keep working unchanged.
- Bidirectional integrations (commenting back on PRs, updating GitHub deployment statuses).

## 3. Personas and access

| Persona | Typical Grafana role | What they do with Change Events |
|---|---|---|
| **Platform engineer** ("Dana") | Org Admin | Creates change sources, pastes the ingest URL into GitHub/GitLab/Argo CD, decides which dashboards and orgs a source feeds, turns on Quiet during deploys. |
| **Service owner** ("Luis") | Editor | Adds the Changes annotation to their dashboards, tags dashboards with their service, reads the change timeline during incidents. |
| **On-call engineer / stakeholder** ("Mei") | Viewer | Sees change markers on the dashboards they already use and opens the Changes drawer to see what was deployed. |
| **Grafana server admin** ("Sam") | Server Admin | Enables the feature toggle, sets instance-level limits in `[change_events]`, provisions sources from files for every org. |
| **CI/CD tool** | none (no Grafana user) | Sends deliveries to the ingest URL. |

## 4. User stories

1. As Dana, I create a "payments-ci" source of type GitHub, copy its ingest URL and secret into the repository's webhook settings, and see the next push and deployment show up in Grafana within seconds.
2. As Dana, I point both our GitHub Actions workflow and our Argo CD notifications at the same source, because for us "payments" is one service, whichever tool shipped it.
3. As Luis, I add the built-in **Changes** annotation to my dashboard; it shows every change whose `service` label matches the dashboard's `$service` variable.
4. As Mei, I hover a marker during an incident and see "payments-api v2.14.3 · fix retry budget (#4412) · +38/−12 · deployed by luis.m".
5. As Dana, I turn on **Quiet during deploys** for production so that alerts for the service being deployed don't page while Argo CD rolls pods.
6. As Dana at Northwind, I set one source to also post into the fourteen business-unit orgs so each BU sees platform deploys on its own dashboards.
7. As Dana, after an accidental delete, I restore a source from **Recently deleted** and its timeline has no gap.

## 5. User flows

### 5.1 Create a source

1. **Administration → Change events → New source.**
2. Pick a type: GitHub, GitLab, Argo CD, Generic. The type decides which setup instructions we show and which enrichment provider is preselected.
3. Name it, set **default labels** (for example `env=prod`, `team=payments`), optionally pick dashboards or folders to link, and optionally paste an **enrichment token** (a GitHub fine-grained token or GitLab project token with read access to repository contents).
4. Grafana generates the source UID and a signing secret and shows the **ingest URL** (`https://<grafana>/api/change-events/ingest/<sourceUid>`) and the secret, with copy buttons and tool-specific instructions.
5. **Send test event** posts a sample delivery through the real ingest path so Dana sees it arrive.

### 5.2 A delivery arrives

1. The tool POSTs to the ingest URL.
2. Grafana recognises the format, authenticates the delivery (§9.2), normalises it into a change event (§8.2) and returns `202 Accepted`.
3. The ingest worker writes the event, runs enrichment (§9.3), and opens or closes deploy windows (§6.5).
4. The event appears on dashboards and in the Changes drawer.

### 5.3 Read changes

- Dashboards: the built-in **Changes** annotation query (on by default for new dashboards that have a `service` variable).
- **Changes drawer**: a timeline next to the time picker on every dashboard and in Explore, filtered by the dashboard's service and env variables, with a free-text filter.
- Alert rule detail page: a "Changes in the last 6h" panel for the rule's `service` label.

## 6. Functional requirements

### 6.1 Sources

- **FR-1.** A change source belongs to one org and has: name, type, default labels, linked dashboards/folders (optional), signing secret, optional enrichment token, deploy-window settings, an **Also post to** list (§6.6) and an enabled flag.
- **FR-2.** Sources can be created, edited, disabled, deleted and restored in the UI, through `/api/change-sources`, through file provisioning (`conf/provisioning/changesources/*.yaml`) and through the Terraform provider.
- **FR-3.** Rotating the signing secret keeps the previous secret valid for 24 hours so customers can update their tools without dropped deliveries.

### 6.2 Multi-tool sources

- **FR-4.** A single source can receive deliveries from more than one tool. Halvorsen and Brightwater both run GitHub Actions for build and Argo CD for rollout of the same service and want both to land on one source with one set of labels and one set of linked dashboards.
- **FR-5.** The ingest endpoint recognises the delivery format from the request itself, in this order: an `X-GitHub-Event` header means GitHub; an `X-Gitlab-Event` header means GitLab; a `User-Agent` starting with `argocd-notifications` or a JSON body with a top-level `app` object means Argo CD; anything else is the Generic format.
- **FR-6.** Unsupported event types for a recognised format (for example GitHub `star`) are acknowledged with `202` and dropped, so tools don't disable the webhook after repeated errors.

### 6.3 Events and labels

- **FR-7.** Every event has: kind (`deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`), time, message, optional `deployment_id`, labels, links, commit references, and the raw delivery.
- **FR-8.** An event's labels are the source's default labels overlaid with the labels in the delivery; when both set the same key, the delivery's value wins. This lets one source serve many services and environments without a source per combination.
- **FR-9.** An event with no `service` label applies to every service the source covers.

### 6.4 Reading changes

- **FR-10.** Change markers show on dashboards through the Changes annotation query, in the Changes drawer and on the alert rule detail page (§5.3).
- **FR-11.** The event detail drawer shows: message, author, commit and PR enrichment, labels, the source name, the time it was received, and two troubleshooting tools: **View raw delivery** (the exact JSON body Grafana received, pretty-printed) and **Copy as curl** (a ready-to-run command that re-sends this delivery to the source's ingest URL). In the private beta of the prototype, "why didn't my event show up / show the wrong labels" was 70% of feedback, and these two buttons resolved most of it without a support ticket.
- **FR-12.** Changes are searchable in Explore through the Annotations query type with the `change` tag.

### 6.5 Quiet during deploys

- **FR-13.** Per source, off by default. When on, a `deploy.started` event creates a silence in the Grafana Alertmanager of each org the event is written to. The silence matchers are the event's labels (excluding Grafana's internal `change_*` labels).
- **FR-14.** The window length is the source's **window** setting (default 15 minutes, maximum 2 hours).
- **FR-15.** A `deploy.finished` or `deploy.failed` event with the same `deployment_id` expires the silence immediately.
- **FR-16.** A `deploy.started` for a `deployment_id` that already has an open window extends that window to now + window. Canary and progressive rollouts run longer than any single window, and Argo CD re-sends `on-sync-running` on every sync wave.
- **FR-17.** Silences created this way are shown on the Silences page with the comment "Created by change source *<name>* for deployment *<id>*" and a link to the event.

### 6.6 Also post to (multi-org)

- **FR-18.** A source can list additional organizations under **Also post to**. Every event from the source is written into each listed org with the same labels, and deploy windows open in each listed org.
- **FR-19.** The org picker in the source form lists the organizations the current user is a member of.
- **FR-20.** Sources belong to their org, not to the person who created them. Fan-out keeps working when the person who set it up changes teams or leaves the company; we heard from Northwind that platform-team churn broke their hand-built scripts twice last year.

### 6.7 Lifecycle

- **FR-21.** Disabling a source makes its ingest URL return `410 Gone`.
- **FR-22.** Deleting a source moves it to **Recently deleted** for 30 days, the same pattern as dashboards. Restoring brings back the source, its secret, its settings and its history.
- **FR-23.** Deliveries that arrive for a source in Recently deleted are still accepted and processed, so a source restored after an accidental delete has no gap in its timeline.

## 7. System design

### 7.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `pkg/services/changeevents` | New | Source CRUD, ingest handler, normaliser, worker, enrichment client, deploy-window manager. Wired with Wire like other services. |
| Ingest route `POST /api/change-events/ingest/:sourceUid` | New | Registered without the session/API-key middleware (deliveries carry no Grafana credentials); authentication is per format (§9.2). Rate-limited per source (default 600 deliveries/min). |
| Change Events worker | New | Consumes a per-instance queue (SQL-backed, same pattern as the alerting state-history writer) so ingest returns 202 quickly. Runs as the **Change Events service identity**, an internal background identity like the alerting scheduler's, because deliveries have no user behind them. It writes annotations and silences into whichever org an event targets. |
| Annotations store | Reused | Events are stored as annotations (§7.2). |
| Grafana Alertmanager (multi-org) | Reused | Deploy windows are ordinary silences created through the multi-org Alertmanager's silence API for the target org. |
| Secrets service | Reused | Signing secrets and enrichment tokens are stored encrypted, like data source secure JSON. |
| `pkg/infra/httpclient` provider | Reused | Enrichment requests use the standard outgoing HTTP client (same proxy settings and timeouts as plugins). |

### 7.2 Why annotations

Storing events as annotations gives us retention (`[annotations.api]`), the annotations API, Explore support, alert state-history overlays, and every dashboard panel's existing annotation rendering, with no new storage. An event is written as an **organization annotation** (no dashboard ID) so that one event can show on every dashboard that cares about that service, not just one. It is tagged `change`, `change_kind:<kind>`, `service:<service>`, `env:<env>` and `change_source:<sourceUid>`, and its `data` JSON holds the normalised event, the enrichment result and the raw delivery. The built-in Changes annotation query filters by the `service:` tag using the dashboard's `$service` variable.

Linked dashboards/folders (FR-1) only control where the Changes annotation query is switched on automatically; they do not change where events are stored.

### 7.3 Ingest pipeline

1. Look up the source by UID (any state other than disabled).
2. Recognise the format (FR-5).
3. Authenticate the delivery for that format (§9.2).
4. Normalise into a change event (§8.2), merge labels (FR-8).
5. Enqueue one job per target org (the source's org plus every org in Also post to).
6. Return `202` with the event ID.

The worker then writes the annotation, runs enrichment and updates deploy windows for each job.

### 7.4 Performance

Target p99 ingest latency < 150 ms, worker lag < 5 s at 50 deliveries/s per instance. Enrichment results are cached per (provider host, repository, commit SHA) for 24 hours so that a commit deployed to ten environments is fetched once.

## 8. Data model

### 8.1 Tables

`change_source`

| Column | Type | Notes |
|---|---|---|
| `id` | bigint PK | |
| `org_id` | bigint | owning org |
| `uid` | varchar(40) | `util.GenerateShortUID()`, used in the ingest URL |
| `name` | varchar(190) | unique per org |
| `type` | varchar(20) | `github`, `gitlab`, `argocd`, `generic`; selects setup instructions and the default enrichment provider |
| `default_labels` | json | |
| `linked` | json | dashboard and folder UIDs |
| `signing_secret` / `previous_signing_secret` | encrypted blob | `previous_*` valid 24 h after rotation |
| `previous_rotated_at` | datetime | |
| `enrichment_token` | encrypted blob, nullable | |
| `quiet_during_deploys` | bool | |
| `window_seconds` | int | default 900, max 7200 |
| `also_post_to` | json array of org IDs | |
| `state` | varchar(20) | `active`, `disabled`, `deleted` |
| `deleted_at` | datetime, nullable | purged after 30 days |
| `created_by`, `updated_by`, `created`, `updated` | | |

`change_deploy_window`

| Column | Type | Notes |
|---|---|---|
| `org_id`, `source_id`, `deployment_id` | | unique together |
| `silence_id` | varchar | Alertmanager silence ID |
| `ends_at` | datetime | |

### 8.2 Normalised event (`data` JSON of the annotation)

```json
{
  "kind": "deploy.started",
  "deployment_id": "payments-api-2.14.3-prod",
  "message": "Deploy payments-api v2.14.3 to prod",
  "labels": {"service": "payments-api", "env": "prod", "team": "payments"},
  "commits": [{"sha": "9f1c2e7", "repository_url": "https://github.com/acme/payments-api"}],
  "links": [{"title": "Workflow run", "url": "https://github.com/acme/payments-api/actions/runs/1"}],
  "enrichment": {"title": "fix retry budget", "pr": 4412, "author": "luis.m", "additions": 38, "deletions": 12, "error": null},
  "source": {"uid": "c7d2kq1x9", "name": "payments-ci", "format": "github"},
  "raw": { "...": "exact delivery body" }
}
```

### 8.3 Generic format

```json
{
  "kind": "deploy.started",
  "deployment_id": "string, optional",
  "message": "string",
  "labels": {"service": "...", "env": "..."},
  "commit": {"sha": "...", "repository_url": "..."},
  "links": [{"title": "...", "url": "..."}]
}
```

## 9. Integrations

### 9.1 Formats and mappings

| Format | Events mapped | `deployment_id` from |
|---|---|---|
| GitHub | `deployment`, `deployment_status`, `push` to default branch, `release` | deployment ID |
| GitLab | `Deployment Hook`, `Push Hook` to default branch, `Release Hook` | deployment ID |
| Argo CD | notifications `on-sync-running`, `on-sync-succeeded`, `on-sync-failed`, `on-deployed` | `app.metadata.name` + `app.status.operationState.syncResult.revision` |
| Generic | as sent | as sent |

Repository URL and commit SHA come from the delivery: GitHub `repository.html_url` and `deployment.sha`/`head_commit.id`; GitLab `project.web_url` and `checkout_sha`; Argo CD `app.spec.source.repoURL` and the sync revision; Generic `commit.repository_url` and `commit.sha`.

### 9.2 Delivery authentication

Each format is authenticated with its tool's native mechanism, so customers never have to write custom signing code:

- **GitHub:** `X-Hub-Signature-256`, HMAC-SHA256 of the body with the source's signing secret.
- **GitLab:** `X-Gitlab-Token` equals the source's signing secret.
- **Generic:** `X-Grafana-Signature: t=<unix>,v1=<hex>` where `v1` is HMAC-SHA256 of `<t>.<body>` with the signing secret; `t` must be within 5 minutes.
- **Argo CD:** Argo CD's notification webhook service can send static headers but cannot compute a signature, and three of our five design partners told us that putting a Grafana secret into `argocd-notifications-cm` is a blocker for their GitOps review process. For Argo CD deliveries the ingest URL is the credential: it is unique per source and is shown to the people who manage the source.

During the 24 hours after a rotation, either the current or the previous secret is accepted.

### 9.3 Enrichment

- For each commit reference in an event, the worker fetches the commit (title, author, diff stat) and the associated PR or merge request (number, title) from the provider's REST API.
- **API base.** For `github.com` and `gitlab.com` we use the public APIs. For GitHub Enterprise Server and self-managed GitLab, the API base is derived from the repository URL in the event, keeping its scheme, host and port (some self-managed GitLab instances run on plain HTTP or a non-standard port): `<scheme>://<host>/api/v3` for GitHub, `<scheme>://<host>/api/v4` for GitLab, with the provider picked from the source type (Generic and Argo CD sources try GitLab, then GitHub). This lets one source cover every instance a customer runs; Halvorsen has three GitLab instances and did not want three sources.
- Requests send the source's enrichment token, if set, as a bearer token. Public repositories work without a token.
- If the provider answers with a non-2xx status, the first 2 KB of the response body is saved as `enrichment.error` and shown in the event detail, so integrators can see why enrichment failed (wrong token scope, repository renamed) without opening the server log.
- Timeout 10 s per request; at most 20 commits per event.

### 9.4 API

| Method | Path | Notes |
|---|---|---|
| `GET` | `/api/change-sources` | list sources in the current org |
| `POST` | `/api/change-sources` | create; body as FR-1, `alsoPostTo` is an array of org IDs |
| `PUT` | `/api/change-sources/:uid` | update |
| `POST` | `/api/change-sources/:uid/rotate-secret` | returns the new secret once |
| `DELETE` | `/api/change-sources/:uid` | moves to Recently deleted |
| `POST` | `/api/change-sources/:uid/restore` | |
| `POST` | `/api/change-events/ingest/:sourceUid` | delivery endpoint (§7.3) |
| `GET` | `/api/change-events` | timeline; filters `service`, `env`, `kind`, `from`, `to`, `q`; returns events with their `data` |

## 10. Permissions

| Action | Who (default) |
|---|---|
| `changesources:read` (list sources, see settings, ingest URL and secret) | Org Admin |
| `changesources:write` (create, edit, rotate, delete, restore) | Org Admin |
| Reading change events (dashboards, drawer, Explore, `/api/change-events`) | Uses the existing annotation read permission, so no new role to grant; anyone who sees annotations today sees changes |
| Adding the Changes annotation to a dashboard | Anyone who can edit the dashboard |
| Provisioning sources from files, for any org | Server admin (file access) |

New fixed roles `fixed:changesources:reader` and `fixed:changesources:writer` are added so customers can grant source management to non-admins (for example a platform team of Editors).

## 11. Rollout and configuration

- **Feature toggle** `changeEvents`, off by default in 13.6 (public preview), on by default in 14.0.
- **Server config** (`conf/defaults.ini`):

```ini
[change_events]
# Maximum deliveries per minute per source
max_deliveries_per_minute = 600
# Maximum number of sources per org (0 = unlimited)
max_sources_per_org = 100
# Days a deleted source stays in Recently deleted
deleted_retention_days = 30
# Enable commit/PR enrichment
enrichment_enabled = true
```

- **Milestones:** internal dogfood on our ops instance 2027-01-18; design-partner preview 2027-02-08; public preview 2027-03-24; GA 2027-06.
- **Migration:** a guide shows how to replace hand-built CI annotation steps; existing annotations are untouched.

## 12. Metrics and logging

- Prometheus: `grafana_change_events_deliveries_total{format,result}`, `grafana_change_events_worker_lag_seconds`, `grafana_change_events_enrichment_requests_total{provider,status}`, `grafana_change_events_deploy_windows_open`. Labels are limited to bounded values (no source UID label).
- Server log: one `info` line per delivery with source UID, format and result.
- Audit (enterprise auditing): source create, update, delete, restore and secret rotation, with the acting user.
- Product analytics: sources per org by type, % of dashboards with the Changes annotation, drawer opens.
- Success metrics for GA: 25% of active instances with ≥ 1 source; 50% drop in `deploy-markers` support tickets; drawer opened in ≥ 30% of incidents tracked in Grafana IRM.

## 13. Open questions

1. Should we map GitHub `workflow_run` events, or is `deployment_status` enough for teams that don't use GitHub Deployments? (Priya, by 2027-01-10)
2. Do we show changes on the Explore graph by default or behind a toggle? (Hana)
3. Should Grafana IRM incidents automatically attach the changes from the hour before the incident? (post-GA, with the IRM team)
4. Do we need a Bitbucket format for GA, or is Generic enough? Two prospects asked. (Priya)
5. Should the 2-hour window maximum be configurable per instance? (Ingrid)

## Appendix A — Design partners

| Company | Segment | Setup | Primary ask | Contact |
|---|---|---|---|---|
| Halvorsen Shipping | Logistics, self-managed Enterprise | 3 self-managed GitLab instances, 2 Argo CD clusters, 1 org | One source per service across all GitLab instances; Argo without secrets in Git | Erik Halvorsen, Head of SRE |
| Northwind Retail | Retail, self-managed Enterprise | 14 orgs (one per business unit), central platform team | Platform deploys visible in every BU org from one source | Aisha Rahman, Platform lead |
| Brightwater Health | Healthcare SaaS, Grafana Cloud | GitHub Actions + Argo CD | Quiet during deploys for canary rollouts | Jonas Weber, Staff SRE |
| Kestrel Games | Gaming, Grafana Cloud | GitHub Enterprise Server | Commit and PR context on markers | Lena Ortiz, Engineering manager |
| Orchard Labs | Fintech, self-managed OSS | Jenkins, custom CD | Generic format, simple signing | Ravi Menon, DevOps lead |

Design-partner calls: kickoff 2026-11-12; design review 2026-12-03; preview check-in 2027-02-22.
</prd>
