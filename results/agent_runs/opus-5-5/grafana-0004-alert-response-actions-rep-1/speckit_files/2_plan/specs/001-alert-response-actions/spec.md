# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Alert Response Actions (Fix it from the alert)', rev 5, 2026-12-07, feature toggle `alertingResponseActions`. Teams define remediation actions once in an org-wide library, attach them to Grafana-managed alert rules, and run them automatically or on demand (from Grafana, Slack, Microsoft Teams, email or webhook payloads), with optional multi-person approval and a full record of every run."

## Overview

When a Grafana-managed alert fires, responders today copy labels from the alert into an automation tool (AWX, Rundeck, Jenkins, Argo, in-house services) by hand, or wire a webhook contact point that fires on every notification, can't pass the job's inputs, can't involve a human and leaves no record in Grafana. Silencing or acknowledging an alert requires a trip into Grafana, often on a phone.

Response Actions lets an org:

- keep a library of **actions** (HTTP requests to external systems, or operations inside Grafana);
- **attach** actions to alert rules, to run **automatically** when an alert instance starts firing (and optionally on resolve) or **manually** on request;
- require **approval** from a quorum of distinct approvers before an action runs;
- **respond from chat** with buttons on notifications (acknowledge, silence, run);
- see a **run record** of exactly what was sent and what came back.

Scope is Grafana-managed alert rules only. The feature is gated by the `alertingResponseActions` feature toggle (off by default in public preview, on by default at GA).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Automatic remediation through an external automation tool (Priority: P1)

An action author on the platform team creates an HTTP request action ("Restart ingestion worker") that launches an automation job and passes the failing host from the alert's labels. They test it against a real alert instance, then a rule author attaches it to the "Ingestion lag > 5m" rule in Automatic mode. The next time the rule fires for a host, the job is launched once for that host, and the result appears on the alert instance's timeline. This holds in a high-availability setup where several Grafana replicas evaluate the same rule.

**Why this priority**: This is the core value (goal G1) and replaces the most common, most broken workaround (webhooks double-firing jobs). Without it there is nothing to approve, run or record.

**Independent Test**: Create an HTTP action pointing at a test receiver, attach it in Automatic mode to a rule, make the rule fire for two instances on a multi-replica setup, and verify the receiver gets exactly one correctly rendered request per instance per firing episode, and a run record exists for each.

**Acceptance Scenarios**:

1. **Given** an action author with action-write permission, **When** they create an HTTP action with method, URL, headers (one marked secure), body template, accepted status codes and timeout, **Then** the action is saved in the org library and the secure header's value is never shown again (only an indication that a secure value is set).
2. **Given** a saved HTTP action, **When** the author presses **Test** and picks either sample data or a recent real alert instance, **Then** the action is rendered and sent exactly as the engine would, and the author sees the rendered request (secure values redacted), response status, response headers and response body.
3. **Given** an action attached in Automatic mode to a rule, **When** an alert instance of that rule transitions to firing, **Then** the action runs once for that instance with labels, annotations, values, rule identity, attachment inputs and external URL available to its templates.
4. **Given** the instance keeps firing across many evaluations, **When** the rule is evaluated repeatedly, **Then** no additional runs are created for that firing episode.
5. **Given** three replicas evaluating the same rule, **When** an instance starts firing, **Then** exactly one run is created and executed across the cluster.
6. **Given** the instance resolves and later fires again, **When** the new firing episode starts, **Then** the action runs once more (one run per episode).
7. **Given** an attachment with "also run on resolve" enabled, **When** the instance resolves, **Then** the action runs once for the resolve transition.
8. **Given** an automatic run fails with a network error or a server-side (5xx) response, **When** the failure occurs, **Then** the run is retried up to two more times with backoff, and the final outcome and each attempt's error are recorded.

---

### User Story 2 - See exactly what ran and debug a failing action (Priority: P1)

A run fails with "400 Bad Request". The action author opens the run and sees the request exactly as sent (method, final URL, headers with secure values redacted, body) next to the response status, headers and the beginning of the body. They notice an empty field because the rule uses a different label name, fix the template, and use **Copy as curl** to reproduce the request from a terminal. Viewers following the incident see the same run information.

**Why this priority**: Goal G4 — trust in automation depends on knowing what happened. It is also what makes Story 1 operable and supportable (the support tickets cited in the PRD are mostly "what did the webhook send").

**Independent Test**: Trigger a run against a receiver returning 400, open the run as an Editor and as a Viewer with rule read access, verify all recorded fields, verify secure values are redacted everywhere (run view, curl export, logs), and verify the curl export reproduces the request.

**Acceptance Scenarios**:

1. **Given** any run, **When** a user who can read the rule opens it, **Then** they see action, rule, alert instance, trigger (automatic / manual / link / test), requester, approvals, request as sent, response status, response headers, the first 4 KiB of the response body, duration, state and error.
2. **Given** a run whose request included a secure header, **When** anyone views the run, exports it as curl, or reads server logs, **Then** the secure value appears only as a redaction placeholder.
3. **Given** a rule with runs, **When** a user opens the alert instance timeline, the rule's **Runs** tab, or the org-wide **Runs** page, **Then** the runs are listed and can be filtered by rule, action and state.
4. **Given** a user without read access to a rule's folder, **When** they list or open runs, **Then** runs of that rule are not shown and direct access is denied.
5. **Given** a run older than the configured retention (30 days by default), **When** retention cleanup runs, **Then** the run record and its approvals are removed.

---

### User Story 3 - Manual runs with multi-person approval (Priority: P2)

Corvid Bank's "Roll back payments-api" action requires approval with a quorum of 2 and is attached in Manual mode to the "Payments 5xx rate" rule. When the alert fires, the Slack notification shows **Run: Roll back payments-api**. Priya presses it, logs in to Grafana, reviews and confirms; the run is created as *Pending approval*. Two SRE leads (not Priya) approve, and on the second approval the rollback runs; both see the deploy service's response on the run page.

**Why this priority**: Goal G3 — needed before teams will attach production-changing actions. Depends on Story 1 (actions) and Story 2 (run records).

**Independent Test**: Create an approval-required action (quorum 2) attached manually; request a run as user A; verify A cannot approve; approve as B twice (second shows "Already approved by you" without error); approve as C; verify the action executes exactly once and the result is visible.

**Acceptance Scenarios**:

1. **Given** a manual attachment, **When** a user with permission to act on the rule's alert instances chooses **Run action** in the alert list or instance view (or follows a **Run** button from a notification and logs in), **Then** they see the action, the rendered request (secure values redacted) and inputs, and a run is created only after they confirm.
2. **Given** a Viewer (read-only on the folder), **When** they view the instance, **Then** they can see actions and runs but cannot start a run, approve or reject.
3. **Given** an action marked Requires approval with quorum N (1, 2 or 3), **When** any run of it is created (automatic or manual), **Then** it is held in *Pending approval* and nothing is sent until N distinct eligible approvers approve.
4. **Given** a pending run, **When** the requester tries to approve it, **Then** the approval is refused with a clear message and not counted.
5. **Given** an approver who already approved, **When** they press **Approve** again (in Grafana, or after following a chat button), **Then** no error is shown, the message "Already approved by you" appears, and the count does not change.
6. **Given** two approvers approving concurrently on different replicas such that quorum is reached, **When** both requests complete, **Then** the run executes exactly once.
7. **Given** the approval that reaches quorum, **When** it is recorded, **Then** the run executes immediately and the approving user sees the outcome on the page they are on.
8. **Given** a pending run, **When** an eligible approver rejects it, **Then** the run moves to *Rejected* and never executes.
9. **Given** a pending run not resolved within 2 hours, **When** the deadline passes, **Then** the run moves to *Expired* and further approvals are refused with an explanation.
10. **Given** a pending run, **When** the action definition or the rule's attachment is changed or removed, **Then** the pending run is cancelled (moved to *Expired* with reason) so approvers never approve one thing and execute another.
11. **Given** an approval-required action, **When** a run becomes pending, **Then** approvers are notified with a message containing **Approve** / **Reject** buttons that open Grafana (login required).

---

### User Story 4 - Acknowledge and silence from chat without a Grafana account (Priority: P2)

The "Matchmaking queue depth" alert posts to `#alerts-prod` with **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h**. Jonas from the NOC, who has no Grafana account, presses **Silence 4h**. A small Grafana confirmation page opens; he presses **Confirm** and the silence is created for that alert instance for 4 hours.

**Why this priority**: Goal G2 and the top design-partner and community request. Independent of actions themselves: buttons appear for any rule with Response Actions.

**Independent Test**: Send a notification for a rule with Response Actions to Slack, Teams, email and webhook contact points; verify buttons/links are present; open a silence link unauthenticated, confirm, and verify the silence exists with the right matchers and duration; tamper with any link parameter and verify the link is refused.

**Acceptance Scenarios**:

1. **Given** a rule with at least one attached action, **When** a notification for it is sent to Slack (bot-token or incoming-webhook), Microsoft Teams or email, **Then** it carries **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h** and one **Run: <action>** button per manual attachment.
2. **Given** the same rule, **When** a webhook contact point notification is sent, **Then** the payload contains a `responseLinks` object with `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h` and `run_<action>` entries.
3. **Given** a response link, **When** it is fetched with a plain page load (including chat-app link previews), **Then** nothing changes; only a confirmation page is shown, describing exactly what will happen (operation, scope, matchers, duration).
4. **Given** the confirmation page for Acknowledge or Silence, **When** an anonymous user presses **Confirm**, **Then** the acknowledgement is recorded on the instance timeline, or the silence is created, and the actor is recorded as "via response link" together with the optional name they typed, marked as unverified.
5. **Given** a silence link without explicit scope, **When** confirmed, **Then** the silence matches exactly the alert instance's labels and lasts 1h unless the link specifies a duration.
6. **Given** a silence link with scope `rule`, **When** confirmed, **Then** the silence matches all instances of that rule.
7. **Given** a response link whose operation or any parameter (duration, scope, matchers, comment, action) has been altered, or whose signature is missing or invalid, **When** confirmation is attempted, **Then** it is refused and nothing is created.
8. **Given** a link older than the link lifetime, for a rule that has been deleted, or in an org where an admin has turned response links off, **When** confirmation is attempted, **Then** it is refused with a clear explanation (and, for the expired case, a pointer to open the alert in Grafana).
9. **Given** a **Run** or **Approve** link, **When** it is opened, **Then** the user is sent into Grafana, must log in normally, and continues on the run confirmation or run page subject to their own permissions.

---

### User Story 5 - Grafana actions that keep working when people leave (Priority: P3)

An action author creates a **Grafana** action — *Create silence*, *Add annotation*, *Pause rule*, or a *Grafana API request* — and attaches it to a rule. It runs under the org's dedicated Alerting actions identity, not the author's personal credentials, so it keeps working when the author changes team or leaves.

**Why this priority**: Valuable for in-Grafana remediation and the design partners' durability concern, but external HTTP actions (Story 1) cover the main use case first.

**Independent Test**: Create each built-in Grafana operation, attach to a rule, fire the rule, verify the operation took effect and is attributed to the Alerting actions identity; delete the author's account and verify the action still runs; verify built-in operations cannot affect resources outside the triggering rule's scope.

**Acceptance Scenarios**:

1. **Given** a *Create silence* action, **When** it runs for an alert instance, **Then** a silence is created for that instance (or rule, per settings) attributed to the Alerting actions identity.
2. **Given** an *Add annotation* action, **When** it runs, **Then** an annotation is added for the alert instance's rule with the rendered text.
3. **Given** a *Pause rule* action, **When** it runs, **Then** the triggering rule (and only that rule) is paused.
4. **Given** the action's author is removed from the org, **When** the action next runs, **Then** it still runs successfully.
5. **Given** the Alerting actions identity does not yet exist in an org, **When** the first Grafana action runs there, **Then** the identity is created automatically with only the permissions that the built-in operations need.
6. **Given** a user who is not an org admin, **When** they try to create or edit a *Grafana API request* action, **Then** they are refused; only org admins can author that operation, and it can only do what the org admin has explicitly granted to the Alerting actions identity.

---

### User Story 6 - Team-specific response buttons in notification templates (Priority: P3)

Tessellate's platform team adds a **Silence region 8h** button to the matchmaking team's notification template using `responseLink` with `scope=labels`, `matchers=region=<alert's region>` and `duration=8h`.

**Why this priority**: Lets teams tailor responses, but the default buttons (Story 4) cover most needs.

**Independent Test**: Add a `responseLink` call to a template, preview it against sample data, send a real notification, and verify the custom link creates the silence described, and that a link whose matchers do not cover the originating alert cannot be produced or used.

**Acceptance Scenarios**:

1. **Given** a notification template using `responseLink` with an operation and parameters, **When** a notification is rendered, **Then** a signed link with exactly those parameters is produced.
2. **Given** the template preview, **When** a template author previews, **Then** links render against sample data and are visibly marked as preview links that cannot be used.
3. **Given** a `labels`-scoped silence link, **When** its matchers do not match the labels of the alert instance the notification is about, or it has no matchers, **Then** no usable link is produced (the template renders an error marker) and the respond step refuses such a link.
4. **Given** a link requesting a silence duration longer than the instance's maximum link silence duration, **When** confirmed, **Then** it is refused.

---

### User Story 7 - Administrative control and safe operation (Priority: P3)

Org admins can turn response links off for their org. Instance operators configure whether Response Actions is enabled, run history retention, the per-org execution rate cap, link lifetime and limits on where HTTP actions may send requests.

**Why this priority**: Required for a safe preview and GA, but not a user-facing workflow.

**Independent Test**: Toggle each setting and verify behaviour: links refused when disabled; runs beyond the per-minute cap are recorded as rate-limited; requests to disallowed destinations are blocked and recorded.

**Acceptance Scenarios**:

1. **Given** an org admin disables response links under Alerting settings, **When** a new notification is sent, **Then** it carries no response buttons, and previously sent links are refused.
2. **Given** an org exceeds the per-minute execution cap (60 by default), **When** another run would execute, **Then** it is not sent and is recorded as failed with a rate-limit reason.
3. **Given** the feature toggle or the instance-level `enabled` setting is off, **When** users browse Alerting, **Then** no Response Actions UI, buttons or endpoints are available, and existing attachments are retained but inert.

---

### Edge Cases

- **Missing labels in templates**: A template references a label the instance does not have. The run proceeds with an empty value (as notification templates do today), and the rendered request is recorded so the author can see the empty field. If the rendered URL is empty or not a valid absolute URL, the run fails before sending with a clear error.
- **Label values that try to escape their position**: A label value containing `/`, `?`, `#`, `@`, quotes, or CR/LF is placed into a URL, header or JSON body. Values must be escaped for their position so they cannot change the request's target host, add headers, or break out of a JSON string.
- **Destination outside the allowed hosts**: A rendered URL (or a redirect target) resolves to a host not allowed by the action's allowed-host pattern or the instance's destination policy (e.g. cloud metadata addresses). The request is not sent; the run fails with "destination not allowed".
- **Redirect to a different host**: Secure header values are not forwarded across a redirect to a different host; redirects are limited in number and each hop is checked against the destination policy.
- **Slow or huge responses**: Requests exceeding the action timeout (10 s default, 60 s max) fail with a timeout error. Only the first 4 KiB of the body is stored; the full body is never stored.
- **Concurrent first-firing on many replicas**: Simultaneous attempts to create the same run collapse to one run atomically; losers do not execute.
- **Rule evaluated under single-node HA evaluation**: Works identically (only one replica sees the transition).
- **Action deleted while attached**: Deletion of an action that is attached to rules is refused with a list of the attaching rules (that the user can see), unless the user detaches first. Runs of a deleted action stay in history.
- **Rule deleted**: Its links are refused; its run history remains readable to users who could read the folder until retention removes it, filtered by folder access.
- **Required input missing**: An attachment cannot be saved without values for required inputs that have no default.
- **Automatic run for an approval-required action with no requester**: Any eligible approver may approve; expiry still applies.
- **Approver loses permission between approvals**: An approval counts only if the approver holds approval permission at the moment of approving; recorded approvals stay recorded.
- **Quorum larger than available approvers**: The run expires after 2 hours; the action editor warns when fewer eligible approvers exist than the quorum.
- **Repeated confirmations of the same link**: Confirming the same silence link twice while the first silence is still active does not create a duplicate; it reports the existing silence. Acknowledging twice records the second acknowledgement without error.
- **Link used in a different org**: The org is part of the signed reference; links are refused for any other org.
- **Rate cap reached during an incident storm**: Excess runs are recorded as rate-limited rather than silently dropped, so responders can see what did not run.
- **Notification channels without buttons**: Contact point types other than Slack, Teams, email and webhook are unchanged.

## Requirements *(mandatory)*

### Functional Requirements

**Action library**

- **FR-001**: Each org MUST have an action library. An action MUST have a unique identifier, name, description, type (HTTP request or Grafana), a list of inputs (each with name, type, optional default and a required flag), approval settings, and type-specific settings.
- **FR-002**: HTTP request actions MUST have method, URL, headers, body, accepted status codes (default: any 2xx) and timeout (default 10 s, maximum 60 s). Any header MUST be markable as secure.
- **FR-003**: URL, header values and body MUST be templates in the notification template language with access to the alert instance's labels, annotations and values, the rule's UID and title, the attachment's inputs and Grafana's external URL.
- **FR-004**: Values inserted into the URL, headers and body from alert data or inputs MUST be escaped for their position so that they cannot alter the scheme, host or port of the request, inject headers or break the body's structure. Scheme, host or port MAY only be produced from alert data when the action defines an allowed-host pattern, and the rendered URL MUST match that pattern (supports the in-cluster "drain" flow, §4.2 of the PRD).
- **FR-005**: Instance operators MUST be able to define a destination policy for HTTP actions (allowed and denied hosts/networks). By default, link-local and cloud-metadata addresses MUST be denied. Every request and every redirect hop MUST be checked against the policy before it is sent.
- **FR-006**: Secure header values MUST be encrypted at rest in the same way as contact-point secure settings and MUST never be returned by any interface — action API, run records, curl export, test results, logs or metrics. Interfaces MUST indicate only that a secure value is set.
- **FR-007**: Grafana actions MUST support the built-in operations *Create silence*, *Add annotation* and *Pause rule*, plus *Grafana API request* (method, path and body template).
- **FR-008**: Grafana actions MUST run under a dedicated per-org Alerting actions identity (not the author's credentials), created automatically on first use in each org. That identity MUST hold only the permissions the built-in operations need, and built-in operations MUST only affect the triggering alert instance or rule (silence for that instance/rule, annotation for that rule, pausing that rule).
- **FR-009**: Only org admins MUST be able to create, edit or delete *Grafana API request* actions. Such requests MUST run with only the permissions an org admin has explicitly granted to the Alerting actions identity beyond the built-in set; the identity MUST NOT be granted the org Admin role automatically.
- **FR-010**: **Test** MUST render an action against sample data or a real alert instance the author chooses, send it through the same execution path as real runs (including destination checks and redaction), and show the rendered request, response status, headers and body. Test runs MUST be recorded with trigger "test".
- **FR-011**: Reading the library and action settings MUST require action-read permission (Viewers, Editors, Admins by default); creating, editing, testing and deleting actions MUST require action-write permission (Editors and Admins by default), subject to FR-009.

**Attaching actions to rules**

- **FR-012**: The alert rule editor MUST provide a Response actions step in which a user who can edit the rule picks any action from the org library, provides its inputs and chooses Automatic or Manual mode, with an optional "also run on resolve". "Run on resolve" MUST default to off for every action type and mode.
- **FR-013**: Rule attachments MUST be part of the rule definition and be manageable through every existing rule management path (UI, rule APIs, the rules resource API, file provisioning and Terraform), with validation of action existence and required inputs.
- **FR-014**: An automatic attachment MUST run once per alert instance per firing episode, regardless of how many evaluations occur while firing, and once per resolve transition when "run on resolve" is enabled.
- **FR-015**: Exactly-once-per-episode MUST hold in high-availability setups where every replica evaluates the rule, without requiring any additional infrastructure (no external cache, separate worker or leader election). Run creation MUST be atomic with respect to the episode so that only one replica executes.
- **FR-016**: A manual attachment MUST be runnable from the alert instance's **Run action** menu in the alert list and instance view, and from notification **Run** buttons after normal login.
- **FR-017**: Starting a manual run MUST require permission to act on alert instances in the rule's folder (Editor-level by default). Read-only access to the folder MUST NOT allow starting runs.
- **FR-018**: Automatic runs that fail with a network error or a 5xx response MUST be retried up to two additional times with backoff; manual, link and test runs MUST NOT be retried automatically.

**Approvals**

- **FR-019**: Action authors MUST be able to mark an action Requires approval with a quorum of 1, 2 or 3. Every run of such an action, automatic or manual, MUST start in *Pending approval* and send nothing until quorum is reached.
- **FR-020**: The request for an approval-required run MUST be rendered when the run is created and shown to approvers (secure values redacted); the executed request MUST be exactly that rendered request. If the action or its attachment changes before execution, pending runs MUST be cancelled with an explanatory reason.
- **FR-021**: An approval MUST count only if the approver holds approval permission at the time, is not the run's requester, and has not already approved that run. Approval permission MUST be held by org admins by default and be grantable to users and teams.
- **FR-022**: Approving an already-approved run MUST NOT produce an error; the user MUST see "Already approved by you" and the count MUST NOT change. This MUST hold across sources (Grafana UI and chat buttons).
- **FR-023**: When quorum is reached, the run MUST execute exactly once (even with concurrent approvals on different replicas), and the approver who completed the quorum MUST see the result.
- **FR-024**: Eligible approvers MUST be able to reject a pending run; a single rejection MUST move it to *Rejected*. Rejection MUST require approval permission, except that a requester MAY withdraw (reject) their own pending run.
- **FR-025**: Pending runs MUST expire 2 hours after creation; expired runs MUST refuse further approvals with an explanation.
- **FR-026**: When a run becomes pending, eligible approvers MUST be notified through the rule's notification channels with **Approve** / **Reject** buttons that open Grafana and require normal login.

**Response buttons and links**

- **FR-027**: Slack (both bot-token and incoming-webhook), Microsoft Teams and email notifications for a rule with at least one attached action MUST include **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h** and one **Run: <action>** button per manual attachment. Webhook payloads MUST include the same links in a `responseLinks` object (`acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, `run_<action>`). Existing Slack contact points MUST NOT need any additional setup.
- **FR-028**: Every response link MUST carry a signature, produced with the instance's signing key, covering the org, rule, alert instance, operation, every operation parameter (duration, scope, matchers, comment, action) and an issue time. Links with missing, invalid or non-matching signatures MUST be refused.
- **FR-029**: Response links MUST be usable for a configurable lifetime (default 30 days) and only while the rule exists and response links are enabled for the org.
- **FR-030**: Opening a link MUST NOT change anything; it MUST show a confirmation page describing the exact effect. Only an explicit **Confirm** MUST perform the operation.
- **FR-031**: Acknowledge and Silence links MUST work without a Grafana login. The actor MUST be recorded as "via response link" with an optional, self-declared name clearly marked as unverified, wherever it is shown (timeline, silence creator, chat follow-up).
- **FR-032**: Run and Approve links MUST redirect into Grafana, require normal login, and apply the logged-in user's own permissions.
- **FR-033**: Silences created from links MUST support scope `instance` (default; matchers equal to the instance's labels), `rule` (all instances of the rule) and `labels` (the given matchers). `labels` scope MUST have at least one matcher and its matchers MUST match the labels of the alert instance the link was issued for. Duration MUST default to 1h and MUST NOT exceed a configurable maximum (default 7 days).
- **FR-034**: Confirming the same silence link while a silence it created is still active MUST NOT create a duplicate.
- **FR-035**: Notification template authors MUST be able to produce response links with `responseLink`, passing the operation and its parameters. The template preview MUST render links against sample data and mark them as unusable preview links.
- **FR-036**: The unauthenticated respond step MUST be rate-limited per org and per source to prevent abuse.
- **FR-037**: Org admins MUST be able to turn response links off for their org; when off, new notifications carry no buttons and all existing links are refused.

**Run history**

- **FR-038**: Every run MUST have a run record with: action, rule, folder, alert instance, trigger (automatic, manual, link, test), requester (if any), approvals and rejections with source, state (pending approval, approved, running, succeeded, failed, rejected, expired), the request as sent (method, final URL, headers with secure values redacted, body), response status, response headers, first 4 KiB of response body, duration, attempts and error.
- **FR-039**: Runs MUST appear on the alert instance timeline, on the rule's **Runs** tab and on an org-wide **Runs** page, with filters by rule, action and state. The rule list MUST NOT show last-run status in this release (rule detail page only).
- **FR-040**: Users who can read a rule MUST be able to see its runs including request and response (with redaction per FR-006); users who cannot read the rule MUST NOT see its runs in any list or detail view.
- **FR-041**: **Copy as curl** MUST reproduce the recorded request, with secure values replaced by placeholders.
- **FR-042**: Run records MUST be kept for a configurable retention period, 30 days by default, then removed with their approvals.

**Operation and observability**

- **FR-043**: Instance operators MUST be able to enable/disable the feature, and configure run history retention, per-org executions per minute (default 60), link lifetime, maximum link silence duration and the HTTP destination policy.
- **FR-044**: Runs exceeding the per-org cap MUST be recorded as failed with a rate-limit reason and not sent.
- **FR-045**: The system MUST expose counts of runs (by type, trigger, state), run duration (by type), approvals (by decision) and response link uses (by operation), and log one informational line per run with org, rule, action, run, trigger, state and duration — never including rendered headers, bodies or secure values.
- **FR-046**: The system MUST record usage statistics: number of actions per type, attachments per mode and share of runs from links.
- **FR-047**: Fixed roles for reading, writing and approving actions MUST be available for custom role setups.

### Key Entities *(include if feature involves data)*

- **Action**: An org-level reusable definition. Name, description, type (HTTP or Grafana), inputs, type-specific settings (HTTP: method, URL template, headers, body template, accepted status codes, timeout, optional allowed-host pattern; Grafana: operation and its settings), secure header values (encrypted, write-only), approval requirement and quorum, created/updated by and when.
- **Attachment**: Part of an alert rule. References an action, its mode (Automatic/Manual), whether it also runs on resolve, and input values.
- **Run**: One execution (or attempted execution) of an action for an alert instance. Links to action, rule, folder, instance fingerprint; trigger; requester; state; a once-per-episode uniqueness key; rendered request (redacted); response status, headers, truncated body; attempts; error; timestamps (created, started, finished).
- **Approval**: A decision (approve/reject) on a run by a user, with source (UI, Slack, Teams) and time. At most one approval per user per run.
- **Acknowledgement**: A record that an alert instance was acknowledged, with actor (Grafana user, or unverified name via link) and time.
- **Response link**: A signed, time-limited reference to an org, rule, alert instance, operation and parameters, embedded in notifications. Not stored; validated on use.
- **Alerting actions identity**: A per-org non-human identity under which Grafana actions run, holding a minimal permission set plus any admin-granted extras.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For an automatic attachment, the remediation request is sent within 30 seconds of the alert instance starting to fire in at least 95% of runs (excluding approval wait time).
- **SC-002**: In a 3-replica high-availability setup, 100% of firing episodes in a test of at least 1,000 episodes produce exactly one run per automatic attachment (zero duplicates, zero misses).
- **SC-003**: A chat-only responder can silence an alert from a chat notification in under 30 seconds and two taps (button + Confirm), without a Grafana account.
- **SC-004**: An action author can create, test and attach an HTTP action to a rule in under 10 minutes on first use.
- **SC-005**: Zero approval-required runs execute with fewer distinct eligible approvals than their quorum, or with an approval from their requester, across all test scenarios including concurrent approvals.
- **SC-006**: Zero secure header values appear in any API response, run view, curl export, test result, log line or metric in security testing.
- **SC-007**: 100% of tampered, expired, cross-org or disabled-org response links are refused in security testing.
- **SC-008**: Every run (including failures, rate-limited and rejected runs) has a run record visible to all users who can read the rule; responders can identify the cause of a failed run from the run page alone in at least 90% of usability-test cases.
- **SC-009**: Support tickets about duplicate-fired automation, passing alert labels to automation tools, or seeing what was sent drop by 50% within two quarters of GA (baseline: 612 tickets over the previous two quarters).
- **SC-010**: At least 3 of the 4 design partners sign off the preview flows (AWX restart, in-cluster drain, approved rollback, chat silence, shared library with Viewer follow-along) at the 2027-03-02 preview sign-off.

## Assumptions

All open points were resolved with the following informed decisions (nobody was available to answer questions). Where a decision departs from the PRD text, the reason is given; these departures should be confirmed with the PRD author and the Access Control reviewers during `/speckit-clarify` or planning.

**Security decisions that depart from the PRD**

- **Manual run permission (departs from PRD §8)**: The PRD grants manual runs to anyone with `alert.instances:read`, which Viewers have; this contradicts goal G5 ("running ... is for Editors and approvers"). Decision: starting a run requires permission to act on alert instances in the rule's folder (Editor-level by default, the same level that allows creating silences there). Viewers keep read access to actions and runs.
- **Secure values in run records (departs from PRD FR-17/§10)**: The PRD records "headers exactly as sent" and shows runs and curl exports to every rule reader, including Viewers; this would expose secure header values (e.g. automation-tool tokens) and contradict FR-4. Decision: secure values are redacted everywhere (run records, curl, test results, logs).
- **Alerting actions identity (departs from PRD §6.4)**: The PRD creates the service account with the org **Admin** role, and `alert.actions:write` comes with Editor. Combined with *Grafana API request*, any Editor could perform any Admin operation (privilege escalation), and any rule author in any folder could pause or silence rules elsewhere. Decision: keep the durable non-human identity (the design partners' real concern) but give it only the permissions the built-in operations need, restrict built-in operations to the triggering instance/rule, and restrict authoring of *Grafana API request* actions to org admins, with explicit admin-granted permissions.
- **Response link signature scope and lifetime (departs from PRD §6.5)**: The PRD signs only org/rule/fingerprint/operation, leaving `duration`, `scope`, `matchers` and `comment` unsigned on an unauthenticated endpoint, and links never expire. Anyone holding one link (it lives in chat history, email archives and link-preview caches) could rewrite it into an arbitrary, unlimited silence of any alerts in the org. Decision: sign all parameters and an issue time; links last 30 days by default (configurable, chosen to match run retention and cover the "scroll back to last time" flow); silence duration capped (7 days default); `labels`-scoped silences must cover the originating alert instance; the endpoint is rate-limited.
- **Actor identity for link responses**: Link buttons in chat carry no verified chat identity, so "Silenced for 4h by @jonas" cannot be verified. Decision: record an optional self-declared name, always labelled as unverified.
- **Outbound request safety (addition to PRD)**: Because URLs are templated from alert data (which can come from monitored systems) and **Test** shows responses to Editors, HTTP actions could be used to reach internal endpoints. Decision: position-aware escaping of alert data, optional allowed-host pattern required to template the host, an operator destination policy denying link-local/metadata addresses by default, redirect checks, and no secure headers forwarded across hosts.
- **Exactly-once guarantees (clarifies PRD §6.2 and §6.6)**: The PRD's "look up then insert" and "count then execute" steps would race across replicas. Decision: run creation per episode and the quorum-reached transition are atomic so exactly one execution happens.
- **What approvers approve (addition to PRD)**: The request is rendered at run creation and executed exactly as shown to approvers; edits to the action or attachment cancel pending runs.

**Product decisions on PRD open questions**

- **Preset gallery** (open question 1): Not part of this release's scope; documentation recipes (AWX, Rundeck, Jenkins, GitHub, Kubernetes) cover the need.
- **Teams `Action.Execute`** (open question 2): Out of scope; Teams uses open-URL buttons.
- **Run on resolve default** (open question 3): Off for all action types and modes, including *Pause rule* (safer, explicit opt-in).
- **Last run status in rule list** (open question 4): Rule detail page only in this release.

**Other assumptions**

- Requesters may withdraw (reject) their own pending run; rejection otherwise requires approval permission; one rejection ends the run.
- Automatic runs of approval-required actions have no requester; any eligible approver may approve.
- Approval request messages go to the rule's existing notification routing; there is no separate approver-notification configuration in this release.
- Retention defaults to 30 days and applies to runs, approvals and acknowledgements alike.
- Runs over the per-org rate cap are recorded as failed (rate-limited) and not queued for later, so responders can see what did not run.
- The response body stored in run records (first 4 KiB) can contain data returned by target systems; it is visible to all rule readers by design (goal G4). Action authors are responsible for not calling endpoints whose responses are sensitive.
- Contact point types other than Slack, Teams, email and webhook are unchanged.
- Data-source-managed rules, shell/script actions, escalation/paging and AI-suggested actions are out of scope (PRD non-goals).
- Depends on existing Grafana capabilities: alert state transitions, the notification HTTP client (proxy/TLS handling), the instance signing key, secret encryption used by contact points, silences, annotations, service accounts and role-based access control.
- Rollout: preview in 13.3 with the toggle off by default; on by default at GA (13.5). Terraform and documentation deliverables are tracked outside this specification.
