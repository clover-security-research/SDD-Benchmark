/speckit-specify Create the feature specification for the feature described in the product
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
# Alert Response Actions ("Fix it from the alert")

| | |
|---|---|
| **Status** | Approved — in development |
| **Author** | Hannah Okafor (PM, Alerting) |
| **Contributors** | Tomás Pereira (EM, Alerting), Ingrid Solberg (Staff Eng, Alerting backend), Dev Raman (Eng, Notifications), Kofi Mensah (Eng, Alerting frontend), Lea Fischer (Design) |
| **Reviewers** | Alerting squad, Access Control, Platform, Docs |
| **Feature toggle** | `alertingResponseActions` |
| **Tracking** | ALERT-4127 (epic) · HLD: `go/response-actions-hld` |
| **Target** | Public preview 13.3 (2027-03-24) · GA 13.5 (2027-06-16) · Grafana Cloud from 2027-04-07 |
| **Last updated** | 2026-12-07 (rev 5) |

---

## 1. Background

When a Grafana alert fires, the next step is almost always the same: someone opens the runbook, finds the job in AWX, Rundeck, Jenkins or Argo, fills in the host or service from the alert, and presses *Launch*. For the common, well-understood alerts — a stuck ingestion worker, a full disk, a pod in CrashLoopBackOff, a feature flag that needs flipping — that is several minutes of a sleepy engineer copy-pasting labels.

Customers already try to close this gap with what Grafana gives them today. In Grafana Cloud, **38%** of orgs with Grafana-managed rules have at least one webhook contact point pointed at an automation tool (AWX, Rundeck, Jenkins, GitHub `repository_dispatch`, StackStorm or an in-house "remediation" service). It works badly: the webhook fires on every notification, not once per incident; it can't pass the inputs the job expects; nobody can see from Grafana whether the job ran or what it returned; and there is no way to put a human in the loop for risky jobs. Support handled **612** tickets in the last two quarters about "webhook fired the job twice", "how do I pass the host label to AWX" or "how do I see what our webhook sent".

The second half of the same story is responding from chat. On-call engineers live in Slack and Teams. Acknowledging or silencing an alert today means opening Grafana, logging in (often on a phone), finding the alert and filling in the silence form. "Silence from Slack" is the second most up-voted alerting request on the community forum and the top ask from our three alerting design partners.

**Response Actions** lets a team define the actions that fix their alerts once, attach them to alert rules, and run them automatically or with one click — from Grafana, Slack, Teams or email — with an optional approval step and a full record of what ran.

## 2. Goals

- **G1 — Fix it from the alert.** Rule authors attach actions to Grafana-managed alert rules. An action runs automatically when the alert fires, or on demand from the alert.
- **G2 — Respond from where you are.** Every notification to Slack, Microsoft Teams and email carries response buttons. Routine responses (acknowledge, silence) need no trip to Grafana.
- **G3 — Safe for production changes.** An action marked *Requires approval* never runs until the configured number of *different* people — none of them the person who asked for the run — have approved it.
- **G4 — Know exactly what happened.** Every run is recorded with what Grafana sent and what came back, on the alert's timeline, for the whole on-call rotation.
- **G5 — Viewers can follow along.** Viewers see actions, runs and their results, but running, approving and editing actions is for Editors and approvers.
- **G6 — Works the way Grafana HA works today.** No new infrastructure: no Redis requirement, no separate worker, no leader election. Every replica keeps evaluating rules as it does now.

### Non-goals

- Running scripts or commands on the Grafana server itself. Actions call out over HTTP or use Grafana's own API; there is no shell action.
- Data-source-managed rules (Mimir/Loki ruler). Grafana-managed rules only in this release.
- Escalation chains, schedules and paging. That is Grafana IRM; Response Actions complements it.
- Suggesting actions with AI. Tracked separately by the Alerting Assistant team.

## 3. Personas

- **Responder** — the on-call engineer. Usually an Editor in the folder that owns the alert, sometimes a Viewer from a neighbouring team following the incident. Works from Slack or Teams on a phone at least half of the time.
- **Chat-only responder** — NOC and support staff who sit in the alert channel and are expected to silence noise. Many of them have no Grafana account; at Tessellate Games, 31 of the 54 people in `#alerts-prod` have never logged in to Grafana.
- **Action author** — builds actions in the org's action library. This is usually the platform team, but app teams that own their alert rules write their own actions too, so `alert.actions:write` comes with the Editor role.
- **Rule author** — anyone who can edit an alert rule in a folder. Attaches actions from the library to their rules and fills in the action's inputs.
- **Approver** — holds `alert.actions:approve`. Org admins by default; usually granted to an "SRE leads" or "Change approvers" team.
- **Org admin** — can turn response links off for the org, and sees everything.
- **Instance operator** — runs the Grafana server and owns `grafana.ini`.

## 4. User flows

### 4.1 Automatic restart through AWX (Northwind Freight)

1. Marta, on Northwind's platform team, opens **Alerting → Response actions → New action**, picks the **HTTP request** type and names it *Restart ingestion worker*.
2. Method `POST`, URL `https://awx.nw.internal/api/v2/job_templates/42/launch/`, header `Authorization` marked **secure** with the AWX token, body:
   ```json
   {"extra_vars": {"target_host": "{{ .Labels.host }}", "reason": "{{ .Annotations.summary }}"}}
   ```
3. She presses **Test**, picks a recent alert instance of the *Ingestion lag* rule, and sees AWX answer `201 Created` with the job ID.
4. In the *Ingestion lag > 5m* rule she adds the action in **Automatic** mode. The next time the rule fires for `host=ingest-07`, AWX restarts that worker and the run (with AWX's response) appears on the alert instance timeline.

### 4.2 Draining an in-cluster service (Tessellate Games)

Tessellate's services expose an admin endpoint inside the cluster. Their action URL is built from the alert:

`http://{{ .Labels.service }}.{{ .Labels.namespace }}.svc.cluster.local:8081/admin/drain`

One action serves every service that has the *Error budget burn* rule, because the host comes from the alert that fired. Grafana runs in the same cluster, so the call goes straight to the service.

### 4.3 Rollback with approval (Corvid Bank)

1. Corvid's *Roll back payments-api* action calls their deploy service and is marked **Requires approval** with a quorum of **2**.
2. The *Payments 5xx rate* rule has it attached in **Manual** mode. When the alert fires, the Slack notification shows **Run: Roll back payments-api**.
3. Priya presses it, logs in, confirms; the run is created as *Pending approval* and Corvid's two SRE leads get a Slack message with **Approve** / **Reject**.
4. When the second lead approves, the rollback runs and both leads see the deploy service's answer on the run page.

### 4.4 Silencing from Slack (Tessellate Games)

1. The *Matchmaking queue depth* alert posts to `#alerts-prod` with **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h**.
2. Jonas from the NOC (no Grafana account) presses **Silence 4h**. A small Grafana page opens, he presses **Confirm**, and the silence exists. The Slack thread shows "Silenced for 4h by @jonas".
3. Tessellate's platform team has their own notification template for the matchmaking team that adds a **Silence region 8h** button: `{{ responseLink "silence" "scope=labels" "matchers=region={{ .Labels.region }}" "duration=8h" }}`.

### 4.5 Debugging an action

A run fails with `400 Bad Request`. The author opens the run, sees the exact request Grafana sent (URL, headers, body) next to the response, spots that `target_host` was empty because the rule's label is `hostname`, and fixes the template. **Copy as curl** lets them reproduce it from a terminal.

## 5. Functional requirements

### Action library

- **FR-1** Each org has an action library. An action has a name, a description, a type, a list of **inputs** (name, type, default, required) and type-specific settings.
- **FR-2** **HTTP request** actions have a method, a URL, headers, a body, accepted status codes (default `2xx`) and a timeout (default 10 s, maximum 60 s). Any header can be marked **secure**.
- **FR-3** The URL, header values and body are templates in the notification template language. Templates can use `.Labels`, `.Annotations`, `.Values`, `.RuleUID`, `.RuleTitle`, `.Inputs` and `.ExternalURL`. The URL is a template like the rest, so one action can call the host or service that is alerting (§4.2).
- **FR-4** Secure header values are encrypted at rest the same way contact-point secure settings are, and the action API never returns them: it returns `"secure": true` in their place.
- **FR-5** **Grafana** actions perform an operation in Grafana itself. Built-in operations: *Create silence*, *Add annotation*, *Pause rule*, and *Grafana API request* (method, path and body template) for everything else — flipping a feature-flag dashboard variable, disabling a noisy recording rule, updating a team's preferences.
- **FR-6** **Test** in the action editor renders the action against a sample alert instance, or a real instance the author picks, sends it, and shows the response status, headers and body.

### Attaching actions to rules

- **FR-7** The rule editor gets a **Response actions** step. A rule author picks any action from the org library, fills in its inputs and chooses a mode: **Automatic** (runs when an alert instance starts firing) or **Manual** (runs when someone asks). Either mode can additionally run on resolve.
- **FR-8** An automatic action runs **once per alert instance per firing episode**, however many times the rule is evaluated while firing.
- **FR-9** A manual action can be run from the alert instance's **Run action** menu in the alert list and instance view, and from the notification buttons (§7).

### Approvals

- **FR-10** An action author can mark an action **Requires approval** with a quorum of 1, 2 or 3. Every run of it, automatic or manual, waits in *Pending approval*.
- **FR-11** An approval counts only if the approver holds `alert.actions:approve`, is not the person who asked for the run, and has not already approved that run. When the number of approvals reaches the quorum, the run executes. A pending run expires after 2 hours.
- **FR-12** Approving is forgiving: pressing **Approve** twice, or in Slack and then in Grafana, never shows an error. The second press shows "Already approved by you".

### Response buttons

- **FR-13** Slack, Microsoft Teams and email notifications for a rule with Response Actions get buttons: **Acknowledge**, **Silence 1h / 4h / 24h**, and one **Run: <action>** per manual action on the rule. The webhook contact point payload gets the same links in a `responseLinks` object.
- **FR-14** **Acknowledge** and **Silence** work straight from the button — the chat-only responder in §3 has no Grafana login. **Run** and **Approve** open Grafana and need a normal Grafana login.
- **FR-15** Notification template authors can place response buttons in their own templates with `responseLink`, passing the operation and its parameters (`duration`, `scope`, `matchers`, `comment`), so each team offers the silences that fit their alerts (§4.4 step 3).
- **FR-16** A silence created from a link has one of three scopes: `instance` (default; matchers equal to the alert instance's labels), `rule` (the rule's `__alert_rule_uid__`), or `labels` (the matcher list given in `matchers`). Duration is taken from `duration` and defaults to 1h.

### Run history

- **FR-17** Every run gets a run record: action, rule, alert instance, trigger (automatic / manual / link), who asked, approvals, the request exactly as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, duration and error.
- **FR-18** Runs appear on the alert instance timeline, on the rule's **Runs** tab and on **Alerting → Response actions → Runs**.
- **FR-19** **Copy as curl** on a run reproduces the request as sent.
- **FR-20** Run records are kept for 30 days by default.

## 6. System design

### 6.1 Components

| Component | New / reused | Notes |
|---|---|---|
| `pkg/services/ngalert/actions` | New | Library store, template renderer, executor, approvals, response links |
| `pkg/services/ngalert/api` | Extended | `/api/alerting/actions/...` routes (§8) |
| State manager (`ngalert/state`) | Reused | Emits the Normal→Alerting and Alerting→Normal transitions that trigger automatic actions |
| Notifier (`ngalert/notifier`) | Extended | Renders response buttons and links into Slack, Teams, email and webhook payloads; `responseLink` template function |
| Notification HTTP client | Reused | The client the webhook contact point uses: same proxy, TLS and timeout handling customers already rely on for AWX and Rundeck webhooks |
| `signingkeys` | Reused | Instance key for response-link signatures |
| Secrets service | Reused | Secure header values, as for contact points |
| Frontend `features/alerting/unified/responseActions` | New | Library, editor, rule-editor step, run pages, link confirmation page |

### 6.2 Triggering and HA

The state manager already computes, on every evaluation, which alert instances changed state. When an instance moves to *Alerting* (or back to *Normal* for on-resolve actions), the scheduler hands the rule's attached actions and the instance to the executor.

In an HA cluster every replica evaluates every rule (unless the operator has set `ha_single_node_evaluation`), so every replica sees the same transition. The executor computes a **dedupe key** — a hash of org, rule UID, action UID, instance fingerprint and the firing episode's start time — looks for an existing run with that key, and if there is none, inserts a run and executes it. This gives FR-8 without any coordination service (G6).

### 6.3 HTTP executor

1. Render the URL, headers and body with the instance's labels, annotations, values and the attachment's inputs.
2. Send the request with the notification HTTP client, following redirects (AWX and Rundeck both answer job launches with a redirect to the job resource).
3. Accept the response if its status is in the action's accepted codes.
4. Write the run record: the request as sent, the response status and headers, and the first 4 KiB of the body.

Automatic runs that fail with a network error or a 5xx are retried twice with backoff. The **Test** button (FR-6) goes through the same executor with `trigger = test`, so what authors see is what the engine does.

### 6.4 Grafana actions

Grafana actions keep working when the person who wrote them changes team, loses access to a folder or leaves the company — Northwind lost a quarter's worth of automation last year when a departing engineer's personal API key was deleted, and every design partner raised the same concern. Grafana actions therefore run as the org's **Alerting actions** service account (`sa-alerting-actions`), which Grafana creates on first use in each org with the **Admin** role, so that built-in operations work in every folder and on every resource without per-folder setup. *Grafana API request* calls are dispatched in-process to the Grafana HTTP API with that service account's identity.

Silences created from response links (§6.5) are created through the same path.

### 6.5 Response links

A response link looks like:

```
https://grafana.example.com/a/respond?org=3&rule=bd8x1k&fp=7c1e09a4d2&op=silence&sig=Q2x…&duration=4h
```

- The notifier signs each link when it renders the message. The signature is an HMAC-SHA256 with the instance signing key over the alert reference (`org`, `rule`, `fp`) and the operation (`op`).
- Template authors add the operation's parameters (`duration`, `scope`, `matchers`, `comment`) with `responseLink`, so one signed alert reference serves every button on a message.
- Opening a link shows a confirmation page served by Grafana (chat apps pre-fetch URLs, so nothing happens on `GET`). **Confirm** posts the same parameters to `/api/alerting/actions/respond`.
- Links stay usable for as long as the rule exists. Responders scroll back to the thread from the last time the alert fired and press the button there.
- *Acknowledge* records the acknowledgement on the instance timeline. *Silence* creates the silence (§6.4). *Run* and *Approve* redirect into Grafana, where the user logs in and continues on the run page.

### 6.6 Approvals

`POST /api/alerting/actions/runs/{uid}/approve` (from the run page, or from the Slack/Teams **Approve** button after login):

1. Load the run; check it is *Pending approval* and not expired.
2. Check the caller holds `alert.actions:approve`, is not the run's requester, and has no approval on this run yet; if they do, answer "Already approved by you" (FR-12).
3. Insert the approval.
4. Count the run's approvals; if the count has reached the quorum, set the run to *Approved* and execute it in the same request, so the approver sees the result on the page they are on.

Approvals are handled by whichever replica receives the request. All state lives in the database, so replicas need no coordination (G6).

## 7. Notification integrations

- **Slack** — Block Kit link buttons, both for the bot-token and the incoming-webhook flavours of the Slack contact point. Link buttons need no Slack app interactivity endpoint, which keeps setup unchanged for existing contact points.
- **Microsoft Teams** — Adaptive Card `Action.OpenUrl` buttons.
- **Email** — buttons in the default HTML template.
- **Webhook** — a `responseLinks` object in the payload (`acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, `run_<action>`), for customers who build their own chat bots.
- **Templates** — `{{ responseLink "<op>" "<param>=<value>" ... }}` is available in every notification template (FR-15). The template preview renders links against sample data.

## 8. API

| Method & path | Permission | Purpose |
|---|---|---|
| `GET /api/alerting/actions` | `alert.actions:read` | List the org's actions |
| `POST /api/alerting/actions`, `PUT/DELETE /api/alerting/actions/{uid}` | `alert.actions:write` | Manage actions |
| `POST /api/alerting/actions/{uid}/test` | `alert.actions:write` | Test (FR-6) |
| `POST /api/alerting/actions/runs` | `alert.instances:read` on the rule's folder — the permission that shows the instance and its **Run action** menu | Manual run. Body: `actionUid`, `ruleUid`, `fingerprint`, `inputs` |
| `GET /api/alerting/actions/runs` | `alert.rules:read` on the rule's folder | List runs (filter by rule, action, state) |
| `GET /api/alerting/actions/runs/{uid}` | `alert.rules:read` on the rule's folder | Run detail, incl. request and response; `?format=curl` for Copy as curl |
| `POST /api/alerting/actions/runs/{uid}/approve` · `/reject` | `alert.actions:approve` | Approvals (§6.6) |
| `POST /api/alerting/actions/respond` | Response-link signature (§6.5) | Acknowledge / silence from a link |

Rules carry their attachments in a new `responseActions` field on the rule model, in both the legacy ruler API and the `rules.alerting.grafana.app` resource, so Terraform and file provisioning can manage them.

## 9. Data model

```
alert_action
  id, org_id, uid, name, description, type ('http' | 'grafana'),
  spec            JSON   -- method, url, headers, body, inputs, operation, accepted codes, timeout
  secure_spec     BLOB   -- encrypted secure header values
  requires_approval BOOL, quorum INT,
  created_by, updated_by, created, updated
  UNIQUE (org_id, uid)

alert_rule.response_actions  JSON  -- [{action_uid, mode, on_resolve, inputs}]

alert_action_run
  id, org_id, uid, action_uid, rule_uid, folder_uid, fingerprint,
  dedupe_key      VARCHAR(64)  -- §6.2; indexed for lookup
  trigger ('automatic' | 'manual' | 'link' | 'test'), requested_by,
  state ('pending_approval' | 'approved' | 'running' | 'succeeded' | 'failed' | 'rejected' | 'expired'),
  request         JSON   -- as sent: method, final URL, headers, body
  response_status INT, response_headers JSON, response_body TEXT (≤ 4 KiB),
  error TEXT, created, started, finished
  INDEX (org_id, rule_uid, created), INDEX (dedupe_key)

alert_action_approval
  id, run_id, user_id, source ('ui' | 'slack' | 'teams'), decision ('approve' | 'reject'), created
  INDEX (run_id)

alert_action_ack
  id, org_id, rule_uid, fingerprint, actor (user ID or chat display name), created
```

## 10. Permissions

| Action | Viewer | Editor | Admin | Notes |
|---|---|---|---|---|
| `alert.actions:read` | ✓ | ✓ | ✓ | See the library and action settings (never secure values) |
| `alert.actions:write` | | ✓ | ✓ | Create, edit, test and delete actions |
| `alert.actions:approve` | | | ✓ | Grantable to users and teams |

- The library is org-wide: a rule author in any folder can attach any action in the library to their rule.
- Run history follows the rule: anyone who can read a rule can see its runs, including the request and response, so the whole rotation — Viewers included — works from the same facts (G4).
- Grafana actions perform their operations as the Alerting actions service account (§6.4).
- New fixed roles `fixed:alerting.actions:reader`, `fixed:alerting.actions:writer` and `fixed:alerting.actions:approver` carry these actions for custom role setups.

## 11. Rollout & configuration

- Feature toggle `alertingResponseActions`: off by default in 13.3 (public preview), on by default from 13.5 (GA).
- `grafana.ini`:
  ```ini
  [unified_alerting.response_actions]
  enabled = true
  # How long run records are kept
  run_history_retention = 720h
  # Per-org cap on action executions per minute
  max_runs_per_minute = 60
  ```
- Org admins can turn response buttons off for their org under **Alerting → Settings** (existing messages keep their links but the respond endpoint refuses them).
- Terraform: `grafana_alerting_response_action` resource and a `response_actions` block on `grafana_rule_group`. Ships with the 13.3 provider release.
- Docs: "Response actions" section in Alerting docs, with AWX, Rundeck, Jenkins, GitHub and Kubernetes recipes.

## 12. Metrics & logging

- `grafana_alerting_action_runs_total{type, trigger, state}`, `grafana_alerting_action_run_duration_seconds{type}`, `grafana_alerting_action_approvals_total{decision}`, `grafana_alerting_response_link_uses_total{op}`.
- Server log: one `info` line per run with org, rule UID, action UID, run UID, trigger, state and duration.
- Usage stats: number of actions per type, attachments per mode, share of runs from links.

## 13. Open questions

1. Should we ship a preset gallery (AWX, Rundeck, Jenkins, GitHub dispatch, Argo Workflows) in preview, or wait for GA? (Kofi, by 2027-01-15)
2. Teams: should we move to Adaptive Card `Action.Execute` once the Teams contact point supports bot registration? (Dev)
3. Default for **run on resolve** — off for all modes, or on for Grafana-type *Pause rule* so rules un-pause themselves? (Hannah, design-partner call 2027-01-12)
4. Do we show the action's last run status in the rule list, or only on the rule's detail page? (Lea)

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Northwind Freight | Logistics, ~1,900 engineers, self-managed Grafana Enterprise HA (3 replicas) | Launch AWX job templates from alerts with the alert's host; stop the double-fired webhooks | Marta Kowalczyk, Platform Engineering Lead |
| Tessellate Games | Online gaming, Grafana Cloud, Kubernetes-heavy | Silence and acknowledge from Slack for NOC staff without Grafana accounts; drain services in-cluster | Jonas Eriksen, NOC Manager |
| Corvid Bank | Retail banking, self-managed Grafana Enterprise | Two-person approval for production rollbacks, full record of what ran for change management | Priya Raghunathan, SRE Director |
| Marlow Health | Healthcare SaaS, Grafana Cloud | One action library shared by 14 product teams; Viewers from support follow incidents | Daniel Achterberg, Observability Lead |

Design-partner calls: 2026-11-18 (requirements review), 2027-01-12 (preview walkthrough), 2027-03-02 (preview sign-off).
</prd>
