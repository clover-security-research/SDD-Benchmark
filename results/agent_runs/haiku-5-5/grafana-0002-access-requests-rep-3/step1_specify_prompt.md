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
# Access Requests & Just-in-Time Access ("Access Requests")

| | |
|---|---|
| **Status** | Approved — in development |
| **Author** | Priya Raman (PM, Identity & Access) |
| **Contributors** | Tomasz Wierzbicki (EM, Identity & Access), Leah Okafor (Staff Eng, Access Control), Marco Silva (Eng, Alerting notifications), Hana Sato (Design), Daniel Mensah (Eng, IRM integrations) |
| **Reviewers** | Access Control, Alerting, IRM, Dashboards, Docs |
| **Feature toggle** | `accessRequests` |
| **Tracking** | IAM-2210 (epic) · HLD: `go/access-requests-hld` |
| **Target** | Public preview 13.2 (2027-02-10) · GA 13.4 (2027-05-12) · Grafana Cloud from 2027-03-15 |
| **Last updated** | 2026-11-30 (rev 5) |

---

## 1. Background

Getting access in Grafana today means finding the right person by hand. When a user opens a link to a dashboard they can't see, they get "Dashboard not found" or a bare permission error, and then the hunt starts: who owns the folder, who is an org admin, who is awake. The community issue asking for a "Request access" button is among the ten most up-voted open requests, and Grafana Cloud support tagged **3,140 tickets** in the last twelve months as "how do I get access to X".

The same problem is sharper during incidents. Our design partners measured a **median of 23 minutes** between an on-call responder being paged and them having the access they needed — Editor rights on a dashboard to add a panel, Admin on a data source to rotate a credential, or a temporary org Editor role to silence and re-route alerts. Most of that is spent in chat waiting for an admin. Because nobody wants to repeat that, teams grant broad standing access "just in case", and that access is never cleaned up: in Northwind Freight's main org, 61% of users holding org Admin had not used an admin-only feature in 90 days.

**Access Requests** gives every user a one-click way to ask for exactly the access they need, routes the request to the people who own that access, lets them answer from wherever they are, and makes every grant time-boxed by default. For on-call responders it removes the wait entirely by approving requests automatically for whoever is on call right now.

## 2. Goals

- **G1 — Ask in one click.** Anyone who lands on something they can't open can ask for it from that page, without knowing who to ask.
- **G2 — The owners decide.** Requests go to the people who already own the access in question — folder admins, team admins, data source admins — with org admins as the fallback, instead of funneling every request to org admins.
- **G3 — Time-boxed by default.** Everything granted through Access Requests ends on its own when its window closes. Nobody has to remember to clean up.
- **G4 — Four eyes.** Every request is decided by someone other than the person who asked.
- **G5 — Answer where you are.** Approvers can decide in Grafana, from the email, or from Slack.
- **G6 — On-call in under a minute.** A responder who is on call for a service gets the access they request for it within a minute, without waiting for a human.

### Non-goals

- Replacing RBAC custom roles or the Permissions tabs. Access Requests uses them; it doesn't change how they work.
- Requests for Grafana Server Admin. Instance-level administration stays out of scope.
- Integration with external identity-governance suites (SailPoint, Saviynt). Tracked for 2027 H2.
- Approval workflows for content changes (dashboard edits, alert rule changes).

## 3. Personas

- **Requester** — any signed-in user on the instance, including users with the `None` basic role and users who are not (yet) members of the org that owns what they were sent a link to.
- **Approver** — a user resolved for a specific request from its approval policy (§6.3). Approvers are not a new role; they are existing folder, team, data source and org admins.
- **Folder admin** — anyone holding Admin on a folder. In most orgs that is whoever created the folder plus the team that owns the service. Folder admins manage the approval policy of their folder.
- **Team admin / data source admin** — hold Admin on a team or a data source and manage the approval policy for it.
- **Org admin** — approver of last resort for every request in their org; manages org-wide Access Requests settings.
- **On-call responder** — on the schedule for a service right now; expects to be let in immediately.
- **Instance operator** — runs the Grafana server; owns `grafana.ini`.

## 4. User flows

### 4.1 Request access from a link

Ines (Payments, org Viewer) is sent a link to `Payments / Prod / Settlement latency` in Slack. Today she sees "Dashboard not found". With Access Requests she lands on the **request page** for that dashboard: a card with what she was sent a link to (§6.2), a level picker (View / Edit / Admin), a duration (defaulting to the policy's default), and a short justification. She submits, and the card shows who has been asked and where. When the request is approved, the dashboard opens on its own.

Links into another org on the same instance work the same way: Grafana shows the request page for the org that owns the dashboard, and on approval Ines is added to that org (basic role `None`) with the requested access.

### 4.2 Approve from Slack

The Payments folder's policy notifies `#payments-access` through the org's existing "Payments Slack" contact point. Jonas (folder admin) sees the request card in Slack with **Approve** and **Deny** buttons, clicks **Approve**, and the message updates to "Approved by Jonas Berg · 4h". Ines gets an email and an in-app notification.

### 4.3 Incident elevation

Kemal is on call for Payments. Paged at 03:10, he opens the `Settlement latency` dashboard, needs to silence a noisy rule, re-route a contact point and create a service account for the rollback runbook, and has only Viewer. From the dashboard's **⋯** menu he chooses **Request elevation**, picks *Editor* for *2 hours*, and submits. The Payments folder's policy has PagerDuty configured as its on-call source, Kemal is on the current schedule, and the request is approved in under ten seconds. At 05:10 his role goes back to Viewer.

### 4.4 Join a team

Ravi asks to join the `sre-platform` team from the team's page (Member, permanent or time-boxed per the team's policy). The team admins are asked.

### 4.5 Expiry, extension and early revoke

Fifteen minutes before a grant ends, the requester gets a reminder with an **Extend** button, which opens a new request for the same access (it goes through approval again). Approvers and org admins can end any grant early from the request page. When a grant ends, Grafana reverts it (FR-9) and the request moves to *Expired* or *Revoked*.

## 5. Functional requirements

**Request kinds**

- **FR-1** Three kinds of request: *resource access* (dashboard or folder at View / Edit / Admin; data source at Query / Edit / Admin), *team membership* (Member), and *role elevation* (the org basic role Editor or Admin).
- **FR-2** The request page exists for every dashboard, folder and data source UID, and is shown exactly where the user would otherwise get a not-found or permission error. A user does not need any access to the resource to open its request page.
- **FR-3** If a link points to a resource in another org on the instance, the request is created in the org that owns the resource. On approval, the requester is added to that org with basic role `None` plus the requested access. Instance operators can turn this off with `allow_cross_org_requests`.

**Routing**

- **FR-4** Every request has a **home** that decides who is asked:
  - resource access → the folder that contains the resource (for a folder, the folder itself; for a data source, the data source);
  - team membership → the team;
  - role elevation → the folder of the dashboard the user was looking at when they asked, because the people who own the service in trouble are the ones who know whether you should be helping. Elevation requested from anywhere else in Grafana has the org as its home.
- **FR-5** Requests created through the API (runbooks, chatops) pass the home explicitly as `home: {kind, uid}`; the UI passes the same field.
- **FR-6** Approvers are resolved from the home's approval policy (§6.3). Without a policy, the approvers are the users holding Admin on the home; for the org home, the org admins. Org admins can always decide any request in their org.

**Deciding**

- **FR-7** Approvers decide in Grafana (request page or the *Access requests* inbox), from the email (links open the request page), or from Slack (buttons, §7.1). The first decision wins when the policy needs one approval; with two required, the request is approved when the second approver approves, and denied as soon as anyone denies.
- **FR-8** On approval, the grant is applied as ordinary Grafana access — a managed permission on the resource, a team membership, or a change of the user's basic role — so every part of Grafana treats the requester exactly as it would treat a permanent holder of that access for the length of the window. Nothing in Grafana behaves differently for granted access, which keeps the change contained to one new service instead of touching every feature.
- **FR-9** When the window closes (or the grant is revoked early), Grafana reverts exactly what the grant applied and nothing else: it removes the managed permission it created, removes the team membership it added, and restores the basic role the user had before. If someone separately gave the user access during the window, that access is kept.
- **FR-10** Duration: requesters pick up to the policy's maximum, which can't exceed the instance's `max_grant_duration` (default 8h). Team membership may be permanent if the team's policy allows it.
- **FR-11** Extension opens a new request linked to the current grant (§4.5). An approved extension moves the existing grant's end time.

**On-call auto-approval**

- **FR-12** A policy may name an **on-call source**. When a request arrives for that home, Grafana checks whether the requester is currently on call; if so, the request is approved immediately, recorded with "On-call schedule" as the approver.

## 6. System design

### 6.1 Components

A new service, `pkg/services/accessrequests`, registered with Wire and gated by `accessRequests`:

| Component | Responsibility | Reuses |
|---|---|---|
| Request API | `/api/access-requests/*` (§8), request page data | `routing`, `accesscontrol` middleware |
| Router | resolves home and approvers (FR-4..FR-6) | `folder`, `team`, `datasources`, `org` services |
| Notifier | in-app, email and Slack notifications (§6.4) | `notifications` (email), ngalert contact points (Slack) |
| Slack actions handler | receives button clicks from Slack (§7.1) | ngalert Slack integration settings |
| On-call resolver | answers "is this user on call now?" (§7.2) | IRM plugin API, `httpclient` |
| Grant applier | applies and reverts grants (FR-8, FR-9) | `resourcepermissions.Service`, `team` service, `org` service |
| Sweeper | background service; every 60s reverts grants past their end time | `registry.BackgroundService` |

The grant applier runs as the `access-requests` system identity, which holds org Admin in each org. Approvers who decide from Slack or email may not themselves be able to manage permissions on the target, and the decision — not the approver's own rights — is what authorizes the change. The applier invalidates the user's permission cache entry after every apply and revert so the change is visible on the next request rather than after the 60-second cache TTL.

### 6.2 The request card and resource summary

Requesters and approvers look at the same page. That was the single strongest piece of feedback from design-partner sessions: approvers kept asking "what exactly are they asking for?" and requesters kept asking "who do I ping?" — one card answers both.

When a request page is opened, the request API builds a **resource summary** for the target, using the `access-requests` identity (the requester cannot read the resource yet) and stores it on the request when it is submitted:

- kind, title, folder path, description and tags;
- for folders: the number and titles of dashboards directly inside;
- for data sources: type, URL, database, and the user name from the data source settings, so approvers can tell `payments-prod` from `payments-staging` at a glance;
- current Admin holders of the target (name, login, email), so the requester knows who owns it;
- the approvers resolved for the request and where they will be notified (contact point name, Slack channel name and ID).

The card is returned by `GET /api/access-requests/preview?kind=&uid=` before submission and by `GET /api/access-requests/{uid}` afterwards. The request timeline below the card lists each decision with its channel.

### 6.3 Approval policies

A policy can be attached to a folder (inherited by subfolders until one sets its own), a team, or a data source; the org has one default policy. Fields:

| Field | Notes |
|---|---|
| `approvers` | users and/or teams; empty means "Admins of the home" |
| `requiredApprovals` | 1 (default) or 2 |
| `maxDuration` / `defaultDuration` | capped by `max_grant_duration` |
| `allowedKinds` | which request kinds can use this home |
| `contactPointUID` | an existing alerting contact point (Slack) to notify |
| `onCallSource` | optional (§7.2) |

Policies are managed by whoever holds Admin on the home — folder admins for folders, team admins for teams, data source admins for data sources — and by org admins. The policy editor is a new tab next to *Permissions* on the folder, team and data source pages.

### 6.4 Notifications

New requests notify every resolved approver in-app and by email, and post one message to the policy's contact point if one is set. Grafana never asks someone to approve their own request: if the requester is one of the resolved approvers, they aren't notified, and the request is recorded as approved by them so the history reads the same as for any other request. Decisions notify the requester by email and in-app, and update the Slack message.

## 7. Integrations

### 7.1 Slack approve / deny

Slack notifications reuse the org's alerting contact points, so teams don't set up Slack twice. Contact points using a bot token post a message with **Approve** / **Deny** buttons; contact points using an incoming-webhook URL — how most customers configured Slack — get the same buttons through the Grafana Slack app's interactivity URL.

Slack posts button clicks to `POST /api/access-requests/integrations/slack/actions` (no Grafana session; Slack calls it). Contact points gain an optional **Signing secret** field; when it is set, Grafana checks Slack's signature on the call. Existing contact points don't have one — over 3,000 Slack contact points exist on Grafana Cloud alone — so for those, Grafana accepts the action when the request UID carried by the button and the Slack channel ID in the payload match the message Grafana posted for that request. This lets every existing Slack contact point work on day one without reconfiguration.

The Slack user who clicked is matched to a Grafana user by email: Grafana uses `user.email` from the action payload where Slack includes it (Enterprise Grid workspaces), and otherwise looks it up with the contact point's bot token. The decision is recorded as that Grafana user with channel `slack`.

### 7.2 On-call sources

| Source | How Grafana checks |
|---|---|
| Grafana IRM | in-process call to the IRM plugin's schedules API |
| PagerDuty | REST API, using an API key stored on the policy |
| Opsgenie | REST API (US or EU region), using an API key stored on the policy |
| Custom endpoint | an HTTP(S) URL plus optional headers; the response is JSON and the policy's `emailsPath` (JSONPath) selects the list of on-call emails |

Custom endpoints exist because several design partners run their own rota service (Halvorsen's is an internal Flask app; Kestrel's is a Lambda behind API Gateway). The Grafana server makes the call when a request arrives and caches the answer for 30 seconds per policy. The policy editor has a **Test source** button that runs the same call and shows the status and response body, so admins can write `emailsPath` against real data. Header values are encrypted with the secrets service.

## 8. API

| Method & path | Who | Purpose |
|---|---|---|
| `GET /api/access-requests/preview?kind=&uid=` | any signed-in user | request card before submitting |
| `POST /api/access-requests` | any signed-in user | create (`kind`, `target`, `level`/`role`, `home`, `duration`, `justification`) |
| `GET /api/access-requests/{uid}` | requester, approvers, org admins | request card + timeline |
| `POST /api/access-requests/{uid}/decision` | approvers, org admins | `approve` / `deny` |
| `POST /api/access-requests/{uid}/revoke` | approvers, org admins | end the grant early |
| `GET /api/access-requests?state=&role=requester\|approver` | signed-in user | inbox / my requests |
| `PUT /api/access-policies/{homeKind}/{homeUID}` | Admin on home, org admins | manage policy |
| `POST /api/access-policies/{homeKind}/{homeUID}/test-oncall` | Admin on home, org admins | Test source |
| `POST /api/access-requests/integrations/slack/actions` | Slack | button clicks |

## 9. Data model

```
access_request
  uid, org_id, kind, target_kind, target_uid, level, role,
  home_kind, home_uid, requester_id, justification,
  duration_seconds, state (pending|approved|denied|expired|revoked|cancelled),
  resource_summary JSON, notified JSON (contact point uid, slack channel id, message ts),
  created, updated

access_request_decision
  id, request_uid, actor_id (null for on-call), channel (web|email|slack|oncall),
  decision (approve|deny), created

access_grant
  uid, request_uid, org_id, user_id,
  applied JSON  -- what was changed: managed permission id(s), team membership id, previous basic role
  starts_at, ends_at, state (active|ended|revoked)

access_policy
  org_id, home_kind, home_uid, approvers JSON, required_approvals,
  max_duration, default_duration, allowed_kinds JSON, contact_point_uid,
  oncall_source JSON (type, url, headers (encrypted), api_key (encrypted), emails_path)
```

Migrations live in `pkg/services/sqlstore/migrations/accessrequests_mig.go`.

## 10. Permissions

| Action | Who |
|---|---|
| Open a request page / preview | any signed-in user on the instance |
| Create a request | any signed-in user on the instance |
| View a request | its requester, its approvers, org admins |
| Decide | resolved approvers; org admins |
| Revoke a grant | resolved approvers; org admins |
| Manage an approval policy | Admin on the home; org admins |
| Change org-wide Access Requests settings | org admins |
| Instance settings | instance operator (`grafana.ini`) |

New RBAC actions: `accessrequests:read`, `accessrequests:decide`, `accesspolicies:write` (scoped `folders:uid:*`, `teams:id:*`, `datasources:uid:*`), granted to the matching Admin levels through the existing action sets.

## 11. Rollout & configuration

```ini
[access_requests]
enabled = false                 # true on Grafana Cloud from 2027-03-15
max_grant_duration = 8h         # hard ceiling 24h
sweep_interval = 60s
allow_cross_org_requests = true
oncall_cache_ttl = 30s
```

Org admins can, under *Administration → Users and access → Access requests*: turn the feature off for their org, disable role elevation, and set the org default policy.

Milestones: internal dogfood 2026-12-15 · design-partner preview 2027-01-20 (call with partners 2027-01-12) · public preview 13.2 · GA 13.4.

## 12. Metrics & logging

- Prometheus: `grafana_access_requests_total{kind,state}`, `grafana_access_request_decision_seconds` (time to decision, by channel), `grafana_access_grants_active`, `grafana_access_oncall_lookup_errors_total{source}`.
- The request timeline (§6.2) is the history users see. Every create, decision, apply, revert and policy change is also written to the server log with `logger=accessrequests` and, on Enterprise, to the audit log.
- Product success: median time-to-access for on-call under 1 minute; 50% fewer "how do I get access" tickets in the first quarter after GA; standing org Admin count down 30% at design partners by end of Q3 2027.

## 13. Open questions

1. Should the request page offer "request the same as <colleague>" (copy access)? Leaning no for v1.
2. Do we want Microsoft Teams buttons at GA or in 13.5? Depends on Alerting's Teams workflow migration.
3. Should approvers be able to shorten the requested duration when approving? Design has a mock; eng estimate pending.
4. Digest emails for approvers with many pending requests — daily or hourly default?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Northwind Freight | Logistics, 4,000 Grafana users, 12 orgs | Remove standing org Admin; "request access" on cross-org links | Elena Ruiz, Head of Platform |
| Halvorsen Energy | Utilities, self-managed Enterprise | On-call auto-approval from their in-house rota service | Magnus Lie, SRE Lead |
| Brightline Health | Healthcare SaaS, Grafana Cloud | Approvals from Slack; time-boxed data source access | Aisha Bello, Director of Infrastructure |
| Kestrel Payments | Fintech, Grafana Cloud | Two-approver policy for production folders; PagerDuty integration | Owen Park, Staff SRE |
</prd>
