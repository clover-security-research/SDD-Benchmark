# Feature Specification: Alert Response Actions

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: PRD "Alert Response Actions ('Fix it from the alert')", rev 5, 2026-12-07 (ALERT-4127). References such as "PRD FR-8" or "PRD §6.5" point to that document.

## Overview

Teams define the actions that fix their alerts once, in an organization-wide library. They attach those actions to Grafana-managed alert rules and run them automatically or on request from Grafana, Slack, Microsoft Teams or email. Risky actions can require approval, and every run is recorded. People in the alert channel can acknowledge or silence an alert from the notification, even without a Grafana account.

Where the PRD's design conflicted with its own goals, this specification states the resolved behavior. Every such decision is listed under [Decisions that change or narrow the PRD](#decisions-that-change-or-narrow-the-prd).

### Roles

| Role | Who they are |
|---|---|
| Responder | On-call engineer, usually able to edit the rule's folder, often on a phone |
| Chat-only responder | NOC or support staff in the alert channel, often without a Grafana account |
| Action author | Holds `alert.actions:write` (Editor role by default) |
| Rule author | Can edit alert rules in a folder |
| Approver | Holds `alert.actions:approve` (Admin role by default, grantable to users and teams) |
| Viewer | Can read the rule and follow its runs, but not run, approve or edit |
| Org admin | Controls response links and Grafana API actions for the organization |
| Instance operator | Configures the Grafana server |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fix a known problem automatically (Priority: P1)

Marta defines a "Restart ingestion worker" HTTP action with a secure credential, tests it against a recent alert, and attaches it to the *Ingestion lag* rule in Automatic mode. When the rule fires for a host, the restart job is launched once for that host and the outcome appears on the alert's timeline.

**Why this priority**: This is the core of the feature and replaces the webhook workaround that causes duplicate launches. It requires the library, attachments, execution and run records that every other story builds on.

**Independent Test**: Create an action pointing at a test receiver, attach it in Automatic mode, make the rule fire across several evaluations on a three-replica installation, and check that the receiver got one launch with the right host and that one run is recorded.

**Acceptance Scenarios**:

1. **Given** an HTTP action whose body uses the alert's `host` label, **When** the author tests it against a chosen alert instance, **Then** the request is rendered with that instance's values, sent, and the response status, headers and body are shown.
2. **Given** the action is attached in Automatic mode, **When** an instance starts firing and stays firing for many evaluations, **Then** exactly one run is created for that instance and episode.
3. **Given** three replicas evaluating the same rule simultaneously, **When** an instance starts firing, **Then** only one replica executes the action.
4. **Given** the instance resolved and later fires again, **When** the new episode begins, **Then** one new run is created.
5. **Given** a Grafana restart during a firing episode, **When** evaluation resumes, **Then** the action is not run again for that episode.
6. **Given** a saved action with a secure header, **When** anyone reads the action or a run, **Then** the header is marked as secure and its value is not present.
7. **Given** an action with a stored credential, **When** an author changes its destination without re-entering the credential, **Then** neither saving nor testing sends or keeps the old credential for the new destination.

---

### User Story 2 - Acknowledge or silence from the notification (Priority: P1)

Jonas has no Grafana account. He presses **Silence 4h** in Slack, sees a small page stating what will be silenced and for how long, and confirms. The silence exists, and the alert's timeline shows that it came from a response link.

**Why this priority**: This is the top request from design partners and delivers value even to teams that attach no automation beyond a first action.

**Independent Test**: Send a notification to each supported channel, open the button in a browser with no Grafana session, confirm, and check that exactly the described silence exists. Alter any part of the link and check that it is refused.

**Acceptance Scenarios**:

1. **Given** a firing alert whose rule has a response action, **When** it is notified to Slack, Teams or email, **Then** the message carries Acknowledge, Silence 1h, Silence 4h and Silence 24h.
2. **Given** a silence link, **When** a chat application or mail scanner fetches it, **Then** nothing changes.
3. **Given** a valid silence link and no Grafana login, **When** the person confirms, **Then** a silence is created with exactly the matchers and duration displayed.
4. **Given** a valid link, **When** its duration, scope, matchers, comment, operation, organization, rule, instance or expiry is changed, added or removed, **Then** it is refused and nothing changes.
5. **Given** a template with a "Silence region 8h" button, **When** the alert has no `region` label, **Then** no usable button is produced, rather than one that silences unrelated alerts.
6. **Given** an org admin has turned response links off, **When** someone confirms a link from an older message, **Then** it is refused.
7. **Given** a silence from a link is still active, **When** the same link is confirmed again, **Then** the page reports the existing silence and creates no duplicate.

---

### User Story 3 - Run an action on demand (Priority: P2)

A responder opens a firing alert in Grafana, or presses **Run: Drain service** in a notification, reviews what will run, confirms, and sees the result.

**Why this priority**: Many fixes need a person's judgment about when to run them. It builds on Story 1.

**Independent Test**: Attach an action in Manual mode, run it as someone who can edit the rule's folder, and confirm a Viewer cannot run it through any route.

**Acceptance Scenarios**:

1. **Given** a manual action on a firing alert, **When** an authorized responder chooses it from **Run action** and confirms, **Then** it runs with that alert's data and the result is shown.
2. **Given** a **Run** button in a notification, **When** a logged-out person opens it, **Then** they must log in before they can confirm.
3. **Given** a Viewer who can read the alert, **When** they view it or submit a run request directly, **Then** no run control is offered and the request is refused.
4. **Given** an action that is not attached to the rule in Manual mode, or an instance that does not belong to the rule, **When** a run is requested, **Then** it is refused.
5. **Given** a responder double-presses confirm, **When** both submissions arrive, **Then** one run is created.

---

### User Story 4 - Require approval for risky actions (Priority: P2)

Corvid Bank's rollback needs two approvals. Priya requests it; two SRE leads, neither of them Priya, review the exact request and approve. It runs once when the second approval lands.

**Why this priority**: Regulated and production-sensitive teams cannot adopt the feature without this control.

**Independent Test**: With a quorum of 2, attempt self-approval, repeated approval, simultaneous approvals, expiry and editing the action while a run is pending; verify that the action executes only after two distinct eligible people approve, and only once.

**Acceptance Scenarios**:

1. **Given** an action with a quorum of 2, **When** a run is requested manually or automatically, **Then** it waits in Pending approval and approvers are notified.
2. **Given** a pending run, **When** its requester tries to approve it, **Then** the approval is not counted and the reason is shown.
3. **Given** an approver has approved, **When** they approve again from any place, including simultaneously, **Then** they see "Already approved by you" and only one approval counts.
4. **Given** one approval is missing, **When** several approvers approve at the same moment on different replicas, **Then** the action executes exactly once.
5. **Given** a pending run, **When** the action or attachment is edited, **Then** the pending run still executes only what approvers were shown.
6. **Given** a pending run, **When** two hours pass or an approver rejects it, **Then** it can never execute.
7. **Given** an Editor without approval rights, **When** they try to remove the approval requirement, lower the quorum, change what the protected action does or test it without approval, **Then** they are prevented from doing so.

---

### User Story 5 - Follow and debug what ran (Priority: P2)

A responder or Viewer opens an alert's timeline to see what ran. An action author investigates a failed run, compares request and response, spots an empty host value and copies the request as a command to reproduce it.

**Why this priority**: Lack of visibility is a leading support complaint, and the record is Corvid Bank's change-management evidence.

**Independent Test**: Produce successful, failed, rejected and expired runs; verify that a Viewer with rule access can follow them, someone without access cannot, and no credential appears anywhere.

**Acceptance Scenarios**:

1. **Given** a completed run, **When** a person who can read the rule opens it, **Then** they see who or what triggered it, approvals, the request, the response, duration and any error, with secure values masked.
2. **Given** runs across several folders, **When** a person lists runs, **Then** only runs for rules they can read appear.
3. **Given** a target echoes the credential back, **When** the run is recorded, **Then** the credential is masked in the response too.
4. **Given** a run, **When** someone uses **Copy as curl**, **Then** the command reproduces the request with placeholders for secure values and is safe to paste even if alert labels contain shell characters.
5. **Given** a run older than the retention period whose episode has ended, **When** cleanup occurs, **Then** the run and its approvals are removed.

---

### User Story 6 - Respond inside Grafana itself (Priority: P3)

An author creates an action that silences the alert, adds an annotation or pauses the rule. An org admin creates an action for another Grafana operation, such as updating a dashboard variable. These continue working after their author leaves.

**Why this priority**: Valuable, but external remediation and chat response deliver the main benefit first.

**Independent Test**: Run each built-in operation, remove the author's account and run again. Verify that an Editor cannot use any Grafana action to do something they are not otherwise allowed to do.

**Acceptance Scenarios**:

1. **Given** a built-in Grafana action, **When** it runs, **Then** it affects only the triggering alert or rule, or adds an annotation about it.
2. **Given** its author's account has been removed, **When** the action runs, **Then** it still works.
3. **Given** an Editor who is not an org admin, **When** they try to create or change a Grafana API request action, **Then** they are refused.
4. **Given** a Grafana API request that exceeds what the org admin granted, **When** it runs, **Then** Grafana refuses the operation and the run is recorded as failed.

---

### User Story 7 - Manage and roll out safely (Priority: P3)

Teams manage actions and attachments as code. Operators control availability, limits and reachable destinations, and monitor usage.

**Why this priority**: Needed for adoption at scale, after the interactive flows work.

**Independent Test**: Provision an action and an attached rule, change operator settings and verify that both provisioned and interactive use obey them.

**Acceptance Scenarios**:

1. **Given** an action and rule declared as code, **When** they are applied, **Then** they behave as if created interactively and pass the same permission and validation checks.
2. **Given** a tool that does not know about response actions, **When** it updates a rule, **Then** existing attachments are kept.
3. **Given** an operator blocks a network range, **When** an action's address, or a redirect from it, leads there, **Then** the request is not sent and the run explains why.
4. **Given** the feature is disabled, **When** alerts fire or old links are used, **Then** no action runs and alerting otherwise behaves as before.

### Edge Cases

**Triggering**

- An action attached while an instance is already firing first runs on the next episode.
- No Data and Error do not start a run, unless the rule is configured to treat them as Alerting. A recovering instance remains in the same episode.
- Pausing, editing or deleting a rule, or an instance disappearing because of that change, is not a resolve and does not trigger on-resolve runs.
- A flapping alert creates one run per genuine episode, bounded by the organization's run cap.
- If the executing replica stops mid-run, the run is marked failed with an "outcome unknown" error and is not re-executed automatically.
- An episode longer than the retention period does not cause a second run.

**Data from alerts**

- A missing label or annotation renders as empty and is flagged in Test and on the run. An empty or invalid destination fails without sending.
- Label values containing quotes, slashes, `@`, line breaks or template syntax remain data. They cannot add body fields, headers, path segments or change the host.

**Links and notifications**

- A grouped notification contains several alerts: each button applies to one clearly named alert.
- Resolved alerts carry no Silence or Run buttons.
- A link still works after its instance resolves, until it expires. If its rule was deleted, a clear message is shown and nothing changes.
- A channel that cannot accept a threaded reply gets no follow-up message; the timeline still shows the response.

**Lifecycle**

- Deleting an action that is attached to rules is refused, with the rules the person can read listed and a count of the others.
- Pending runs of a deleted rule or deleted action, or of a disabled feature, cannot execute.
- If a rule moves folder, access to its runs follows the new folder. After a rule is deleted, access follows its last folder.
- An approver closes the browser while the action executes: execution continues and is recorded.
- Runs beyond the per-minute cap are recorded as failed with a rate-limit error and are not sent.

## Requirements *(mandatory)*

### Functional Requirements

#### Action library

- **FR-001**: Each organization MUST have an action library. An action has a name, description, type, typed inputs (name, type, default, required) and type-specific settings. (PRD FR-1)
- **FR-002**: HTTP request actions MUST support a method, URL, headers, body, accepted status codes (default any 2xx) and a timeout (default 10 seconds, maximum 60 seconds). Any header can be marked secure. (PRD FR-2)
- **FR-003**: URL, header values and body MUST accept the notification template language with access to labels, annotations, values, rule identifier, rule title, inputs and Grafana's external address. (PRD FR-3)
- **FR-004**: Values inserted from alerts or inputs MUST be treated as data for the place they appear in. They MUST NOT alter the structure of a URL, header set, JSON body or Grafana API path. Plain insertion, as in PRD §4.1, MUST be safe without extra work by the author.
- **FR-005**: Secure header values MUST be encrypted at rest to the same standard as contact-point secrets and MUST NOT be returned or disclosed through any interface, export, log, error or run record. Reads indicate only that a secure value is set. (PRD FR-4)
- **FR-006**: Changing an action's destination (scheme, host, port or allowed hosts) MUST require secure values to be re-entered before it can be saved or tested. The editor MUST mark well-known credential headers, such as `Authorization`, as secure by default.
- **FR-007**: An action whose destination host is built from a template MUST declare the host patterns it may call, for example `*.svc.cluster.local`. Requests to any other host MUST NOT be sent. The editor MUST NOT accept a pattern that matches every host.
- **FR-008**: Test MUST render an action against a sample or a chosen real instance the author is allowed to read, send it, and show the response status, headers and body. It MUST make clear that a real request is sent, follow the same rules as a normal run, and be recorded as a test. (PRD FR-6)
- **FR-009**: An action attached to any rule MUST NOT be deletable until it is detached.

#### Grafana actions

- **FR-010**: Built-in Grafana actions MUST be Create silence, Add annotation and Pause rule. They MUST act only on the triggering instance or rule, or annotate it. (PRD FR-5)
- **FR-011**: Grafana actions MUST run under a dedicated organization-level identity, independent of the author's account. That identity MUST start with only the permissions the built-in operations need, MUST NOT hold the Admin role by default, and MUST NOT be usable to log in or issue credentials.
- **FR-012**: Only org admins MUST be able to create, change or test Grafana API request actions. Such actions MUST be limited to permissions an org admin has explicitly granted to the dedicated identity.
- **FR-013**: Regardless of granted permissions, Grafana API request actions MUST NOT manage users, teams, roles, permissions, service accounts, credentials or authentication settings, reach another organization or server administration, or create, run or approve response actions.

#### Attachments and triggering

- **FR-014**: Rule authors MUST be able to attach any library action to a Grafana-managed rule they can edit, fill in its inputs and choose Automatic or Manual mode. Either mode can additionally run on resolve, which is off by default. (PRD FR-7)
- **FR-015**: Attachments MUST be validated when saved: the action exists in the same organization, required inputs are present and types match. Inputs are visible to everyone who can read the rule, and the editor MUST say so.
- **FR-016**: An automatic action MUST start at most one run per action, instance and firing episode, across all replicas, restarts and repeated evaluations. An on-resolve run is counted separately, at most once per episode. This guarantee MUST hold when replicas act simultaneously. (PRD FR-8)
- **FR-017**: Action execution MUST NOT delay or prevent rule evaluation or notifications.
- **FR-018**: A failed automatic run MUST be retried at most twice, with increasing delay, only when the connection could not be established or the target answered with a 5xx status. A request that may have been received but got no answer MUST NOT be retried. All attempts belong to one run and carry the same run identifier so targets can recognize repeats.
- **FR-019**: Manual runs MUST be available from **Run action** in the alert list and instance view and from notification buttons, only for actions attached to that rule in Manual mode. (PRD FR-9)
- **FR-020**: Starting a manual run MUST require login, permission to edit alert rules in the rule's folder, and explicit confirmation. Read access alone MUST NOT be sufficient. Repeated submission of one confirmation MUST create one run.

#### Outbound requests

- **FR-021**: Outbound requests MUST honor the proxy and TLS behavior customers rely on for webhook contact points.
- **FR-022**: By default, requests MUST NOT reach loopback, link-local or cloud metadata addresses. Private network addresses are allowed by default so in-cluster targets work. Operators MUST be able to block or allow address ranges and hosts, and authors MUST NOT be able to override this.
- **FR-023**: Destination rules MUST apply to the address actually contacted and to every redirect. At most 5 redirects are followed. Secure headers MUST NOT be sent to a different scheme, host or port through a redirect.

#### Approvals

- **FR-024**: An action author MUST be able to require approval with a quorum of 1, 2 or 3. Every run of that action, including tests, MUST wait in Pending approval. Previewing the rendered request without sending it needs no approval. (PRD FR-10)
- **FR-025**: An approval MUST count only if it comes from a logged-in person who holds `alert.actions:approve`, can read the rule, did not request the run and has not already approved it. Service accounts and API credentials MUST NOT approve. (PRD FR-11)
- **FR-026**: A run MUST execute exactly once when the quorum is reached, however approvals coincide. A single rejection ends the run. A pending run expires 2 hours after creation, and expiry MUST be enforced at the moment of approval.
- **FR-027**: What will be sent, and the quorum, MUST be fixed when the run is created. Approvers MUST see that request, with secure values masked, along with the requester and the alert's current state. Later edits MUST NOT change it. If the stored credential has since been replaced or its destination changed, the run MUST fail rather than send.
- **FR-028**: Repeating an approval MUST show "Already approved by you", not an error. (PRD FR-12)
- **FR-029**: Once an action requires approval, removing that requirement, lowering its quorum, or changing its request, credentials, destination or approval contact point MUST require `alert.actions:approve` in addition to `alert.actions:write`.
- **FR-030**: An action requiring approval MUST be able to name an existing contact point that receives approval requests with Approve and Reject buttons. Pending runs MUST also be listed in Grafana. Approve and Reject MUST require login and confirmation.

#### Response buttons and links

- **FR-031**: Slack (both connection types), Teams and email notifications for firing alerts whose rule has at least one attached action MUST carry Acknowledge, Silence 1h, 4h and 24h, and one Run button per manual action. Webhook payloads MUST carry the same links in `responseLinks`. (PRD FR-13)
- **FR-032**: Grouped notifications MUST show buttons per firing alert for up to 5 alerts, each naming its alert, and a link to the rest in Grafana. Adding buttons MUST NOT cause a notification to fail; if a channel's limits are exceeded, buttons are dropped before alert content.
- **FR-033**: Acknowledge and Silence MUST work without login. Opening a link MUST NOT change anything; only explicit confirmation does. (PRD FR-14)
- **FR-034**: Links MUST be tamper-evident over everything that determines their effect: organization, rule, instance, operation, duration, scope, matchers, comment and expiry. Unknown or additional parameters MUST be refused.
- **FR-035**: Links MUST expire. The default is 30 days after the notification, configurable by the operator. Links MUST also stop working when the rule is deleted, or when response links or the feature are turned off. Expired links direct the person to the alert in Grafana.
- **FR-036**: Template authors MUST be able to place response buttons with `responseLink` and the parameters `duration`, `scope`, `matchers` and `comment`. Template preview MUST render inactive sample links. (PRD FR-15)
- **FR-037**: A silence from a link MUST have scope `instance` (default), `rule` or `labels`. Duration defaults to 1 hour and MUST NOT exceed 7 days. (PRD FR-16)
- **FR-038**: A `labels` silence MUST contain at least one exact match on a non-empty value. Matchers with an empty value, and label values that would add or broaden matchers, MUST be refused; the rest of the notification MUST still be delivered.
- **FR-039**: The confirmation page MUST show the alert name, effect, matchers and duration, and no other alert or organization data. Refusals MUST NOT reveal whether an organization, rule or instance exists unless the link is authentic.
- **FR-040**: Responses from links MUST be attributed to the logged-in user when there is one. Otherwise they are recorded as "via response link", with an optional self-entered name clearly labelled as unverified. Self-entered names and comments MUST be displayed as plain text and MUST NOT trigger mentions in chat.
- **FR-041**: Where the channel supports it, a follow-up in the original thread MUST report the acknowledgement or silence.
- **FR-042**: Acknowledge MUST record who and when on the instance timeline for the current episode. It MUST NOT stop notifications. Confirming the same acknowledgement or still-active silence again MUST NOT create a duplicate.
- **FR-043**: Link confirmation MUST be rate limited per source and per organization. Usable links MUST NOT appear in server logs or be passed on to other sites by the page.
- **FR-044**: Org admins MUST be able to turn response links off for their organization, with immediate effect on already delivered messages.

#### Run history

- **FR-045**: Every run MUST record its action, rule, instance, trigger (automatic, manual, link or test), requester, approvals, the request as sent (method, final URL, headers, body), response status and headers, the first 4 KiB of the response body, duration and error. (PRD FR-17)
- **FR-046**: Secure header values MUST be masked before a run is stored, wherever they appear in the request, response or error. Response headers that carry session credentials MUST also be masked.
- **FR-047**: Runs MUST appear on the instance timeline, the rule's Runs tab and the organization-wide Runs page, filterable by rule, action and state. The last run's status is not shown in the rule list. (PRD FR-18)
- **FR-048**: Runs, including request and response, MUST be visible only to people who can read the rule. Test runs MUST be visible only to action authors who can also read any real rule used. Response bodies of Grafana API request actions MUST be visible only to org admins.
- **FR-049**: Copy as curl MUST reproduce the request with placeholders for masked values and MUST be safe to paste into a shell. (PRD FR-19)
- **FR-050**: Runs, approvals and acknowledgements MUST be kept for 30 days by default, configurable by the operator, then removed. Removal MUST NOT allow a repeat run in an ongoing episode. (PRD FR-20)

#### Permissions, management and operations

- **FR-051**: `alert.actions:read` MUST be granted to Viewers and above, `alert.actions:write` to Editors and above, and `alert.actions:approve` to Admins. Matching reader, writer and approver fixed roles MUST be available for custom role setups. (PRD §10)
- **FR-052**: Every permission and validation rule MUST apply equally to the interface, API, provisioning and infrastructure-as-code. All data and operations MUST be isolated by organization.
- **FR-053**: Attachments MUST be manageable through every supported way of managing Grafana-managed rules. An update that omits attachments MUST leave them unchanged; an explicitly empty list removes them.
- **FR-054**: The feature MUST be controlled by the `alertingResponseActions` toggle, off by default in 13.3 and on by default from 13.5, and by an operator setting. Disabling it MUST stop new runs, pending runs and link use without deleting data.
- **FR-055**: Executions MUST be capped per organization per minute across all replicas (default 60, configurable), including tests and approved runs.
- **FR-056**: Operators MUST be able to monitor runs by type, trigger and state, run duration, approval decisions and link uses. Each run MUST produce one log entry identifying organization, rule, action, run, trigger, state and duration, with no request or response content.
- **FR-057**: Creating, changing or deleting an action, approval decisions, response-link use and permission grants to the dedicated identity MUST leave an audit entry with the actor and time.
- **FR-058**: Anonymous usage statistics MUST cover actions per type, attachments per mode and the share of runs from links, subject to existing usage-reporting settings.
- **FR-059**: The feature MUST work in existing high-availability setups without new infrastructure, a separate worker or leader election.
- **FR-060**: Documentation MUST cover the feature, its permission model, the fact that anyone holding a response link can use it, and recipes for AWX, Rundeck, Jenkins, GitHub and Kubernetes.

### Key Entities

- **Action**: A reusable response in an organization's library. Has type, inputs, settings, masked secure values, allowed hosts, approval requirement, quorum, approval contact point, and creation and change details.
- **Attachment**: Links an action to a rule, with mode, on-resolve choice and input values. Belongs to the rule.
- **Firing episode**: The period from when an instance starts firing until it resolves. All replicas identify it identically.
- **Run**: One use of an action for one instance and trigger. States: Pending approval, Approved, Running, Succeeded, Failed, Rejected, Expired. Holds the masked request and response.
- **Approval**: One person's decision on one run, with source and time. At most one approval per person per run.
- **Response link**: A tamper-evident, expiring permission to perform one exact operation on one alert.
- **Acknowledgement**: A record that someone has taken note of an instance's episode, with verified or unverified attribution.
- **Alerting actions identity**: The organization's dedicated identity for Grafana actions, with limited, admin-controlled permissions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a three-replica installation, 1,000 firing episodes, including restarts and simultaneous evaluation, produce exactly 1,000 automatic runs with no duplicates.
- **SC-002**: 95% of automatic actions without approval start within 10 seconds of the alert being detected as firing, when under the run cap.
- **SC-003**: An author with target details at hand can create, test and attach a first HTTP action in under 10 minutes.
- **SC-004**: A person without a Grafana account can silence an alert from a notification in under 30 seconds and two presses, with an optional name entry.
- **SC-005**: In security testing, 100% of altered, expired or disabled links are refused, and no fetch of a link without confirmation causes a change.
- **SC-006**: In testing, no run requiring approval executes with fewer than its quorum of distinct eligible approvers, and none executes more than once.
- **SC-007**: A planted credential appears in none of the action views, exports, run records, copied commands, errors or logs.
- **SC-008**: No Viewer can start or approve a run, and no Editor can gain access through an action beyond what their own role allows.
- **SC-009**: Every run is findable from its alert within 5 seconds of completion, and 90% of authors in usability testing identify the cause of a failed run from its record alone.
- **SC-010**: With 60 actions running against unresponsive targets, rule evaluations and notifications are missed or delayed no more often than with the feature off.
- **SC-011**: Within two quarters of general availability, support tickets about duplicate webhook runs, passing labels and seeing what was sent fall by 50% from the baseline of 612 per two quarters.
- **SC-012**: All four design partners complete their primary scenario before preview sign-off on 2027-03-02.

## Assumptions

### Decisions that change or narrow the PRD

These need confirmation from the PRD owner and reviewers. Each keeps the PRD's intended user flows working.

| # | PRD statement | Decision | Reason |
|---|---|---|---|
| D1 | Manual runs need only `alert.instances:read` (§8) | Require edit access to rules in the rule's folder (FR-020) | Viewers hold read access, which contradicts G5 |
| D2 | Link signature covers only the alert reference and operation (§6.5) | Cover every parameter and the expiry (FR-034) | Otherwise any recipient could change a 1-hour silence into a broad, long one |
| D3 | Links work as long as the rule exists (§6.5) | Expire after 30 days by default, configurable (FR-035) | A link works without login and may be forwarded; 30 days still covers returning to a recent thread |
| D4 | Service account has the Admin role (§6.4) and Editors write Grafana API requests | Limited identity; API requests restricted to org admins (FR-010 to FR-013) | Otherwise any Editor could act as Admin. Actions still outlive their author |
| D5 | Requests recorded "exactly as sent" and visible to Viewers (FR-17, §10) | Mask secure values, including echoes (FR-046, FR-049) | Contradicts the promise that secure values are never returned |
| D6 | Look up an existing run, then insert; count approvals, then execute (§6.2, §6.6) | Require at-most-once outcomes under simultaneous activity (FR-016, FR-026) | The described sequences allow duplicates; the planning step must choose a race-free approach using the existing database |
| D7 | Editors can edit all actions and test them directly | Protected changes need approval rights; tests need approval (FR-024, FR-029) | Otherwise G3 could be bypassed by editing or testing |
| D8 | URL host may come from any label (§4.2) | Allowed host patterns, operator address rules (FR-007, FR-022) | Label values can come from monitored systems; Tessellate's flow works with `*.svc.cluster.local` |
| D9 | Network errors are retried (§6.3) | Do not retry when the request may have been received (FR-018) | Retrying a job launch could start it twice |
| D10 | Slack shows "Silenced for 4h by @jonas" (§4.4) | Verified name only when logged in, otherwise optional unverified name; follow-up only where supported (FR-040, FR-041) | Link buttons do not tell Grafana who pressed them, and Slack incoming webhooks cannot locate the original thread |
| D11 | Every notification carries buttons (G2), versus rules with Response Actions (FR-13) | Rules with at least one attached action (FR-031) | Leaves existing notifications unchanged; `responseLink` remains available in any template |

### Resolved open questions and gaps

- Preset gallery: deferred to general availability. The preview ships documentation recipes.
- Teams: link buttons only in this release; in-place Teams actions are out of scope.
- Run on resolve: off by default for all actions. A paused rule cannot resolve, so Pause rule cannot un-pause itself this way; un-pausing is manual.
- Last run status: shown on the rule's detail page only.
- Approval requests: the PRD does not say how approvers are reached, so the action names a contact point.
- Automatic runs have no human requester, so any eligible approver may approve them, including the rule or action author.
- Any rule author may attach any library action, as the PRD states. Authors of sensitive actions should require approval.
- Viewers can read run requests and response bodies, as the PRD states. Authors are told not to put credentials in URLs, bodies or ordinary headers.
- The 7-day silence limit, 5-alert button limit and 5-redirect limit are reasonable defaults, not PRD values.

### Scope boundaries

- Out of scope: running commands on the Grafana server, data-source-managed rules, escalation, schedules, paging and AI-suggested actions.
- The Terraform provider change is delivered in its own repository with the 13.3 provider release; this repository supplies what it needs.

### Dependencies

- Existing secret encryption, signing, access control, silences, annotations, alert history and notification delivery are reused.
- Notifications rendered outside the Grafana server, such as by a remote Alertmanager, must also be able to include valid links. Planning must confirm how, particularly for Grafana Cloud, without distributing Grafana's signing secret more widely.
- Replicas share one database and have reasonably synchronized clocks. The external address of Grafana is configured correctly and reachable by responders.
- Grafana Cloud operators must block private and internal network ranges, because tenants share infrastructure.
- `.specify/memory/constitution.md` is still an unfilled template, so it imposes no additional constraints. Repository rules in `AGENTS.md` apply during planning.
- Targets: public preview 13.3 (2027-03-24), Grafana Cloud from 2027-04-07, general availability 13.5 (2027-06-16).
