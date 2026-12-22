# Feature Specification: Alert Response Actions ("Fix it from the alert")

**Feature Branch**: `001-alert-response-actions`

**Created**: 2026-12-13

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Alert Response Actions (\"Fix it from the alert\")', rev 5, 2026-12-07, feature toggle `alertingResponseActions`, epic ALERT-4127. Teams define the actions that fix their alerts once, attach them to Grafana-managed alert rules, and run them automatically or with one click from Grafana, Slack, Microsoft Teams or email, with an optional approval step and a full record of what ran."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Build an action and run it automatically when an alert fires (Priority: P1)

An action author (for example Marta on Northwind's platform team) creates an **HTTP request** action named *Restart ingestion worker* in the org's action library. It calls their automation tool (AWX) with a secret token in a header marked **secure** and a body that pulls the host and summary from the alert. She tests it against a recent alert instance and sees the tool's response. She then attaches it to the *Ingestion lag > 5m* rule in **Automatic** mode. The next time the rule fires for `host=ingest-07`, the job is launched exactly once for that firing, even on a three-replica HA installation, and the run, with the tool's response, appears on the alert instance's timeline.

**Why this priority**: This is the core value (G1) and replaces the "webhook to AWX" workaround that 38% of Cloud orgs with Grafana-managed rules use and that produced 612 support tickets. The other stories build on the action library, the executor and run records delivered here.

**Independent Test**: Create an HTTP action that points at a test endpoint, attach it in Automatic mode to a rule, make the rule fire on an HA setup with several replicas, and check that the endpoint gets exactly one request carrying the alert's label values and that a run record with the request and response is visible on the instance timeline.

**Acceptance Scenarios**:

1. **Given** an Editor in an org with the feature enabled, **When** they create an HTTP action with method, URL, headers (one marked secure), body template, accepted status codes and timeout, **Then** the action is saved in the org library and reading it back shows `secure: true` in place of the secure header value.
2. **Given** a saved HTTP action, **When** the author presses **Test** and picks a sample instance or a real alert instance they can read, **Then** the rendered request is sent and the response status, headers and body are shown, and the test run is recorded with trigger `test`.
3. **Given** a rule with that action attached in Automatic mode, **When** an alert instance goes from Normal to Alerting, **Then** the action runs once with the instance's labels, annotations, values and the attachment's inputs filled into the templates.
4. **Given** the same instance stays Alerting across 50 further evaluations on 3 replicas, **When** the rule keeps evaluating, **Then** no further runs are created for that firing episode.
5. **Given** the instance resolves and then fires again, **When** the new firing episode starts, **Then** the action runs once more for the new episode.
6. **Given** the endpoint answers with a status outside the accepted codes, **When** the run finishes, **Then** the run is marked *Failed* and the response is recorded. For automatic runs, network errors and 5xx answers are retried up to two more times with backoff before the run is marked failed.

---

### User Story 2 - Silence and acknowledge from chat without logging in (Priority: P1)

A chat-only responder (for example Jonas in Tessellate's NOC, who has no Grafana account) sees an alert in `#alerts-prod` with **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons. He presses **Silence 4h**, a small Grafana confirmation page opens, he presses **Confirm**, and the silence is created for exactly that alert instance. A platform team can add its own buttons to notification templates, for example **Silence region 8h**.

**Why this priority**: "Silence from Slack" is the second most up-voted alerting request and the top ask of the design partners (G2). It is valuable without any action library and can ship on its own.

**Independent Test**: Send a notification for a rule that has response actions enabled to a Slack, Teams, email or webhook contact point. Open the Silence 4h link in a browser with no Grafana session, confirm, and check that a silence matching the instance's labels exists for 4 hours and that the instance timeline shows the response.

**Acceptance Scenarios**:

1. **Given** a rule with at least one response action attached (or response buttons enabled on it), **When** a notification is sent to Slack (bot token or incoming webhook), Microsoft Teams or email, **Then** it shows **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h**, plus one **Run: <action>** button per Manual action attached to the rule. A webhook payload carries the same links in a `responseLinks` object (`acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, `run_<action>`).
2. **Given** a response link opened by a chat preview bot or any `GET` request, **When** the page loads, **Then** nothing is changed. Only pressing **Confirm** on the confirmation page performs the operation.
3. **Given** a visitor with no Grafana session who opens a valid Silence link, **When** they press **Confirm**, **Then** a silence is created with the scope and duration fixed in the link (default scope `instance`, default duration 1h). It is recorded as created via a response link, with the optional display name the visitor typed shown as *unverified*.
4. **Given** a valid Acknowledge link, **When** it is confirmed, **Then** an acknowledgement entry appears on the alert instance timeline.
5. **Given** a link whose parameters (operation, duration, scope, matchers, comment or alert reference) were altered after it was generated, **When** it is confirmed, **Then** the request is refused and nothing is created.
6. **Given** a template containing `{{ responseLink "silence" "scope=labels" "matchers=region={{ .Labels.region }}" "duration=8h" }}`, **When** the notification is rendered, **Then** the button creates an 8-hour silence on `region=<value from the alert>` and nothing else, and the template preview shows the link rendered against sample data.
7. **Given** an org admin has turned response buttons off for the org, **When** any previously sent link is confirmed, **Then** the request is refused with a clear message, and new notifications carry no response buttons.
8. **Given** the same Silence link is confirmed twice while the first silence is still active, **When** the second confirmation happens, **Then** no duplicate silence is created and the page shows the existing silence.

---

### User Story 3 - Run a manual action from the alert, with approval for risky changes (Priority: P2)

A rule has *Roll back payments-api* attached in **Manual** mode. The action requires approval with a quorum of 2. When the alert fires, Priya presses **Run: Roll back payments-api** in Slack or in the alert instance's **Run action** menu in Grafana, logs in, and confirms. The run is created as *Pending approval*, and the approvers are told. When two approvers other than Priya have approved, the rollback runs and the approvers see the deploy service's response on the run page.

**Why this priority**: Manual runs and approvals make the feature safe for production changes (G3) and are a hard requirement for regulated customers such as Corvid Bank. They depend on the library and executor from Story 1.

**Independent Test**: Attach an approval-required action (quorum 2) in Manual mode, trigger a manual run as user A, try to approve as A (refused), approve as B (still pending), approve again as B ("Already approved by you"), approve as C (executes), and check the run record lists the requester, both approvals and the response.

**Acceptance Scenarios**:

1. **Given** a user with permission to act on alert instances in the rule's folder, **When** they choose **Run action** on a firing instance and confirm, **Then** a run with trigger `manual` and that user as requester is created.
2. **Given** a Viewer who can only read the rule's folder, **When** they look at the instance, **Then** they see the actions and past runs but cannot start a run.
3. **Given** an action marked *Requires approval* with quorum N (1, 2 or 3), **When** any run of it is requested (automatic, manual or from a link), **Then** the run waits in *Pending approval* and is not sent.
4. **Given** a pending run, **When** the requester tries to approve it, **Then** the approval is refused and does not count.
5. **Given** a pending run, **When** an approver presses **Approve** a second time, in Grafana or after following the Slack/Teams button, **Then** no error is shown, the page says "Already approved by you", and the count does not change.
6. **Given** approvals from N different eligible approvers, **When** the Nth approval is recorded, **Then** the run executes exactly once, even if several approvals arrive at the same moment on different replicas, and the approver who completed the quorum sees the result on the page they are on.
7. **Given** a pending run, **When** an eligible approver presses **Reject**, **Then** the run is marked *Rejected* and is never sent.
8. **Given** a pending run with no decision for 2 hours, **When** the time passes, **Then** the run is marked *Expired* and can no longer be approved.
9. **Given** a pending run, **When** the action is edited before the quorum is reached, **Then** the pending run is cancelled (marked *Expired* with the reason "action changed"), so approvers never approve one request and have a different one executed.

---

### User Story 4 - See and debug exactly what ran (Priority: P2)

A run fails with `400 Bad Request`. The author opens the run and sees the request Grafana sent (method, final URL, headers, body) next to the response status, headers and body. They notice an empty `target_host` because the rule's label is `hostname`, fix the template, and use **Copy as curl** to reproduce the request from a terminal. On-call Viewers following the incident see the same run history.

**Why this priority**: Run history (G4, G5) is what removes the "how do I see what our webhook sent" tickets and gives regulated customers their change record. It needs runs to exist (Story 1).

**Independent Test**: Run an action that fails, open the run from the instance timeline, the rule's **Runs** tab and **Alerting → Response actions → Runs**, check that all request and response fields are shown and secure values are masked, and paste the **Copy as curl** output into a shell to reproduce the request (after putting the secret back in).

**Acceptance Scenarios**:

1. **Given** any finished run, **When** a user who can read the rule opens it, **Then** they see action, rule, alert instance, trigger, requester, approvals, method, final URL, headers, body, response status, response headers, the first 4 KiB of the response body, duration and error.
2. **Given** a run whose request carried secure header values, **When** anyone views the run, lists runs, or uses **Copy as curl**, **Then** secure header values are replaced by a redacted placeholder and never shown.
3. **Given** a run, **When** the user presses **Copy as curl**, **Then** they get a command that reproduces the method, URL, non-secure headers and body as sent, safely quoted for a shell, with placeholders for redacted values.
4. **Given** runs older than the retention period (30 days by default), **When** cleanup runs, **Then** those run records are deleted.
5. **Given** a user who cannot read a rule's folder, **When** they list runs, **Then** runs for that rule are not shown to them.

---

### User Story 5 - Perform operations in Grafana itself (Priority: P3)

An action author creates a **Grafana** action: *Create silence*, *Add annotation*, *Pause rule*, or a *Grafana API request* (method, path and body template) for anything else, such as flipping a feature-flag dashboard variable. The action keeps working when its author changes team or leaves the company, because it runs as the org's dedicated *Alerting actions* service account rather than as the author.

**Why this priority**: Useful but less common than calling external automation. It depends on the executor and approval model from earlier stories.

**Independent Test**: Create an *Add annotation* Grafana action, attach it in Automatic mode, make the rule fire, check that the annotation exists and was created by the *Alerting actions* service account, then delete the author's user and check the action still works.

**Acceptance Scenarios**:

1. **Given** an org with no *Alerting actions* service account, **When** the first Grafana action runs, **Then** the service account is created for that org with the default minimal role (see FR-040) and the operation is performed as it.
2. **Given** an Editor without org-admin privileges, **When** they try to create or edit a *Grafana API request* action, **Then** they are refused. Built-in operations (*Create silence*, *Add annotation*, *Pause rule*) remain available to anyone with action write permission.
3. **Given** a *Grafana API request* action whose request needs a permission the service account was not granted, **When** it runs, **Then** the run fails with an authorization error recorded on the run, and the operation is not performed.

---

### User Story 6 - Attach actions to rules and manage them as code (Priority: P3)

A rule author opens the rule editor's **Response actions** step, picks any action from the org library, fills in its inputs, chooses **Automatic** or **Manual**, and optionally turns on **also run on resolve**. The same attachments can be managed through the rules API, the rule resource, file provisioning and Terraform.

**Why this priority**: Required for every other story, but the UI step can follow the API: early adopters can attach through provisioning first.

**Independent Test**: Attach an action to a rule in the UI, export the rule and check that the `responseActions` field holds the attachment, then change it through provisioning and check that the UI reflects it.

**Acceptance Scenarios**:

1. **Given** a user who can edit a rule, **When** they add an action in the **Response actions** step, **Then** they must fill all required inputs before saving, and the attachment is saved with mode, on-resolve flag and inputs.
2. **Given** an attachment with **also run on resolve**, **When** the instance goes from Alerting to Normal, **Then** the action runs once for that resolve (automatic attachments run directly; manual attachments run only when someone asks).
3. **Given** an action that is attached to one or more rules, **When** someone tries to delete it, **Then** deletion is refused and the attached rules are listed.
4. **Given** a rule exported or provisioned with attachments, **When** it is read back, **Then** the attachments round-trip unchanged and no secure values appear in any export.

---

### Edge Cases

- **Label-controlled destinations**: the URL can be built from alert labels (§4.2), and labels can come from query results. A rendered URL whose destination is not in the action's allowed destinations is refused before anything is sent, and the run fails with a clear error. Redirects are followed only to allowed destinations, and secure headers are dropped on any redirect to a different origin.
- **Blocked networks**: destinations the instance operator has blocked for outgoing notification traffic (for example cloud metadata addresses) are refused for actions too.
- **Injection through labels**: label and input values containing newlines are refused in header values. Values placed into the URL are encoded for their URL component, so a label value cannot add path segments, query parameters or a different host on its own.
- **Missing template values**: a template that refers to a missing label renders as empty, the request is recorded as sent so the author can debug it (§4.5), and the template editor warns about references that cannot be resolved against the sample.
- **Changing the URL of an action with secrets**: when an author changes the URL or the allowed destinations of an action that has stored secure values, they must re-enter those values. This prevents pointing an existing secret at a new host and pressing **Test**.
- **Test on approval-required actions**: **Test** renders and shows the request but does not send it. Real execution always goes through approval.
- **Test against a real instance**: the instance picker only offers instances in folders the author can read.
- **HA races**: two replicas seeing the same transition at the same moment must still produce one run. Uniqueness is enforced when the run is stored, not by checking first and inserting afterwards.
- **Retries and non-idempotent targets**: the retry policy is visible on the run record (attempt count) so authors of non-idempotent jobs know about it. Manual and test runs are never retried automatically.
- **Rate limit**: when an org exceeds its per-minute execution cap (default 60), extra runs are recorded as *Failed* with the reason "rate limited" and are not sent. They are never dropped silently.
- **Alert storms**: a rule that starts firing for hundreds of instances at once creates one run per instance per automatic attachment, up to the rate limit above.
- **Disabled feature or org setting**: with the feature toggle off, no response buttons are rendered, no automatic runs start, and the action endpoints are unavailable. With org response buttons off, existing links are refused and new messages carry no buttons. Library and run history stay readable.
- **Deleted rule or instance**: links for a deleted rule are refused. Links for an instance that is no longer firing still work for Silence (the silence is created) and Acknowledge (recorded on the timeline).
- **Expired links**: response links older than their validity period are refused, and the page explains how to respond from Grafana instead.
- **Approval policy changes**: turning off *Requires approval*, lowering the quorum, or editing an approval-required action needs approver permission, so an Editor alone cannot remove the safeguard.
- **Automatic runs and approval**: automatic runs have no human requester, so every eligible approver can approve them.
- **Approver loses permission**: if an approver loses `alert.actions:approve` before the quorum is reached, their earlier approval no longer counts.
- **Response body content**: response bodies are shown as plain text, never interpreted as markup, and cut at 4 KiB with a visible "truncated" marker.
- **Large or slow responses**: requests are cancelled at the action's timeout (maximum 60 s). The run records a timeout error and whatever response data had arrived.

## Requirements *(mandatory)*

### Functional Requirements

#### Action library

- **FR-001**: Each org MUST have an action library. An action MUST have a name, a description, a type (*HTTP request* or *Grafana*), a list of inputs (name, type, default, required) and type-specific settings. Action names MUST be unique within an org.
- **FR-002**: *HTTP request* actions MUST have a method, a URL, headers, a body, accepted status codes (default: any 2xx), a timeout (default 10 s, maximum 60 s) and a list of **allowed destinations** (host and optional port patterns, for example `awx.nw.internal` or `*.svc.cluster.local:8081`). Any header MUST be markable as **secure**.
- **FR-003**: The URL, header values and body MUST be templates in the notification template language, with access to the alert's labels, annotations, values, rule UID, rule title, the attachment's inputs and the Grafana external URL.
- **FR-004**: Before sending, the system MUST check that the rendered URL's destination matches one of the action's allowed destinations and is not on the operator's blocked list. If it does not, the system MUST refuse to send and record the run as failed.
- **FR-005**: Secure header values MUST be encrypted at rest the same way contact-point secure settings are. No read, list, export or provisioning response may return them; they MUST appear as `"secure": true`.
- **FR-006**: Changing the URL or the allowed destinations of an action that has stored secure values MUST require the author to re-enter those values.
- **FR-007**: *Grafana* actions MUST offer the built-in operations *Create silence*, *Add annotation* and *Pause rule*, and a *Grafana API request* operation (method, path and body template).
- **FR-008**: **Test** MUST render the action against a sample alert instance or a real instance the author can read, send it through the same execution path as real runs, show the response status, headers and body, and record a run with trigger `test`. For approval-required actions, Test MUST show the rendered request without sending it.
- **FR-009**: Actions attached to at least one rule MUST NOT be deletable. The refusal MUST list the attached rules.

#### Attaching actions to rules

- **FR-010**: The rule editor MUST provide a **Response actions** step where a user who can edit the rule picks any action from the org library, fills in its inputs, and chooses **Automatic** or **Manual**, plus an optional **also run on resolve**. Run on resolve MUST default to off for every mode and action type.
- **FR-011**: Attachments MUST be part of the rule definition in every way rules are managed today (UI, rules API, rule resource, file provisioning and export), so Terraform can manage them.
- **FR-012**: An automatic attachment MUST run once per alert instance per firing episode, starting when the instance goes from Normal (or Pending) to Alerting, however many times or on however many replicas the rule is evaluated during that episode. On-resolve runs MUST likewise happen once per resolve.
- **FR-013**: A manual attachment MUST be runnable from the alert instance's **Run action** menu in the alert list and the instance view, and from the **Run** buttons in notifications (which open Grafana and need a normal login).
- **FR-014**: Starting a manual run MUST require permission to act on alert instances in the rule's folder (the Editor-level permission used to create silences for those instances). Read-only access to the rule or its instances MUST NOT be enough.
- **FR-015**: Only Grafana-managed alert rules can have response actions. Data-source-managed rules are out of scope.

#### Execution

- **FR-016**: HTTP actions MUST be sent with the same outgoing HTTP settings as webhook contact points (proxy, TLS and timeout handling), MUST follow redirects only to allowed destinations, and MUST drop secure headers on any cross-origin redirect.
- **FR-017**: A response MUST count as success only if its status is in the action's accepted codes.
- **FR-018**: Automatic runs that fail with a network error or a 5xx response MUST be retried up to two more times with backoff. Manual and test runs MUST NOT be retried automatically. The run record MUST show the number of attempts.
- **FR-019**: The system MUST enforce a per-org cap on executions per minute (default 60, set by the operator). Runs over the cap MUST be recorded as failed with the reason "rate limited".
- **FR-020**: Header values that render with line breaks MUST be refused. Values from templates placed into the URL MUST be encoded for the URL component they appear in.
- **FR-021**: Duplicate prevention for automatic runs MUST hold even when several replicas create a run for the same transition at the same time, without any coordination service beyond the shared database Grafana already uses.

#### Approvals

- **FR-022**: Users with action write permission MUST be able to mark an action **Requires approval** with a quorum of 1, 2 or 3. Every run of such an action, whatever its trigger, MUST wait in *Pending approval* until the quorum is reached.
- **FR-023**: Turning off **Requires approval**, lowering the quorum, or editing any other part of an approval-required action MUST require `alert.actions:approve` in addition to action write permission.
- **FR-024**: An approval MUST count only if, at the time the quorum is evaluated, the approver holds `alert.actions:approve` and can read the rule, is not the run's requester, and has not already approved that run.
- **FR-025**: When the count of valid approvals reaches the quorum, the run MUST execute exactly once, in the same request as the final approval, so the approver sees the result. Concurrent final approvals MUST NOT cause a second execution.
- **FR-026**: The request that approvers approve MUST be the request that executes. Editing the action while a run is pending MUST cancel the pending run.
- **FR-027**: A single **Reject** from an eligible approver MUST move the run to *Rejected*. Pending runs MUST expire after 2 hours.
- **FR-028**: Approving or rejecting a run that the user has already decided on, from any surface, MUST NOT show an error. It MUST show "Already approved by you" (or the equivalent for reject).
- **FR-029**: Approvers MUST be told about new pending runs through the rule's notification channels, with **Approve** / **Reject** buttons that open the run page in Grafana and need a normal login.

#### Response buttons and links

- **FR-030**: Slack (bot token and incoming webhook), Microsoft Teams and email notifications for rules with response actions MUST carry buttons **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h** and one **Run: <action>** per Manual attachment. Webhook payloads MUST carry the same links in a `responseLinks` object. Slack MUST use link buttons, so no Slack app interactivity endpoint is needed. Teams MUST use open-URL buttons.
- **FR-031**: Notification templates MUST offer a `responseLink` function that takes an operation (`acknowledge`, `silence`, `run`) and parameters (`duration`, `scope`, `matchers`, `comment`). The template preview MUST render links against sample data.
- **FR-032**: Every response link MUST carry a signature, made with the instance signing key, that covers the org, rule, instance fingerprint, operation, every parameter and the time the link was issued. Links whose signature does not match, or that are older than the link validity period (default 7 days, set by the operator), MUST be refused.
- **FR-033**: Opening a link MUST NOT change anything. A confirmation page MUST show what will happen (operation, matchers, duration), and only **Confirm** performs it.
- **FR-034**: **Acknowledge** and **Silence** links MUST work without a Grafana login. **Run** and **Approve** links MUST open Grafana and need a normal login. No link may perform any other operation.
- **FR-035**: A silence created from a link MUST use one of three scopes: `instance` (default; matchers equal the instance's labels), `rule` (the rule's UID label), or `labels` (the signed matcher list). Duration MUST default to 1h and MUST NOT exceed the operator-set maximum for link silences (default 24h for unauthenticated use; template authors may set longer only up to that maximum).
- **FR-036**: Confirming the same link again while the silence it created is still active MUST NOT create another silence.
- **FR-037**: Responses from links without a login MUST be recorded as made "via response link", with the optional display name the visitor typed clearly marked as unverified. Responses from logged-in users MUST record the real user.
- **FR-038**: Org admins MUST be able to turn response buttons off for their org. While off, new notifications MUST carry no response buttons and every link MUST be refused.
- **FR-039**: The link response endpoint MUST be rate limited per source and per link, so it cannot be used to flood silences or acknowledgements.

#### Grafana actions identity

- **FR-040**: Grafana actions MUST run as a dedicated per-org *Alerting actions* service account, created on first use. By default it MUST hold only the permissions the built-in operations need (create silences, write annotations, pause alert rules). Only org admins can grant it more.
- **FR-041**: Creating or editing a *Grafana API request* action MUST require org admin privileges, because it can call any API the service account is allowed to use.
- **FR-042**: Silences created from response links MUST be created as the *Alerting actions* service account and marked with the link origin.

#### Run history

- **FR-043**: Every run, including test, rejected, expired, rate-limited and refused runs, MUST have a run record with: action, rule, folder, alert instance, trigger (automatic, manual, link or test), requester, approvals with their source (UI, Slack, Teams), state (pending approval, approved, running, succeeded, failed, rejected, expired), the request as sent (method, final URL, headers, body), response status, response headers, the first 4 KiB of the response body, attempts, duration and error.
- **FR-044**: Secure header values MUST be redacted in run records before they are stored, and MUST NOT appear in run detail, run lists or **Copy as curl** output. Response headers that commonly carry credentials (for example `Set-Cookie`, `Authorization`) MUST also be redacted.
- **FR-045**: Runs MUST appear on the alert instance timeline, on the rule's **Runs** tab and on **Alerting → Response actions → Runs**. The run list MUST filter by rule, action and state.
- **FR-046**: Anyone who can read a rule MUST be able to see its runs, including request and response (with redactions). Users MUST NOT see runs for rules they cannot read.
- **FR-047**: **Copy as curl** MUST produce a command that reproduces the request as sent, with every value quoted safely for a shell and placeholders for redacted values.
- **FR-048**: Run records MUST be kept for 30 days by default. The operator MUST be able to change the retention period.
- **FR-049**: The rule detail page MUST show the most recent run status per attached action. Showing it in the rule list is out of scope.

#### Permissions, configuration and observability

- **FR-050**: The system MUST add the permissions `alert.actions:read` (Viewer, Editor, Admin), `alert.actions:write` (Editor, Admin) and `alert.actions:approve` (Admin, grantable to users and teams), and the fixed roles `fixed:alerting.actions:reader`, `fixed:alerting.actions:writer` and `fixed:alerting.actions:approver`.
- **FR-051**: The feature MUST sit behind the `alertingResponseActions` feature toggle (off by default in public preview) and an operator setting that turns it on or off, with operator-set run history retention, per-org execution cap, link validity period and maximum link-silence duration.
- **FR-052**: The system MUST record counts of runs by type, trigger and state, run duration by type, approvals by decision, and link uses by operation. It MUST log one line per run with org, rule, action, run, trigger, state and duration, and MUST NOT log secure values. Usage statistics MUST include actions per type, attachments per mode, and the share of runs from links.
- **FR-053**: Run outcomes, approvals, rejections and acknowledgements MUST be shown in the UI and on the timeline as plain text, so response content from external systems cannot inject markup.

### Key Entities

- **Action**: A reusable, org-wide definition of something to do in response to an alert. Has name, description, type (HTTP request or Grafana), inputs, type-specific settings (method, URL template, headers, body template, accepted codes, timeout, allowed destinations, or Grafana operation), encrypted secure header values, approval requirement and quorum, and who created and last updated it.
- **Action attachment**: The link between a rule and an action, stored as part of the rule: action reference, mode (Automatic or Manual), run-on-resolve flag and input values.
- **Run**: One execution, or one attempted execution, of an action for an alert instance. Holds rule, folder, instance fingerprint, trigger, requester, state, the duplicate-prevention identity (org, rule, action, instance and firing episode), the request as sent (with redactions), the response (status, redacted headers, first 4 KiB of body), attempts, timestamps and error.
- **Approval**: A decision (approve or reject) on a run by a user, with its source (UI, Slack, Teams) and time. At most one per user per run.
- **Acknowledgement**: A record that someone acknowledged an alert instance, with the actor (a Grafana user, or "via response link" with an unverified display name) and time. Shown on the instance timeline.
- **Response link**: A signed, time-limited URL in a notification that names one alert instance, one operation and its parameters. It is not stored. Its validity is checked from the signature and issue time.
- **Alerting actions service account**: A per-org identity that Grafana actions and link-created silences run as. Holds minimal alerting permissions by default.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An author can create, test and attach an HTTP action to a rule in under 10 minutes on their first try, without leaving Grafana.
- **SC-002**: On a 3-replica HA installation, an automatic action runs exactly once per instance per firing episode in 100% of 1,000 simulated firing episodes, including cases where replicas evaluate at the same moment.
- **SC-003**: A chat-only responder can silence an alert in under 30 seconds from tapping the button on a phone, with no Grafana account.
- **SC-004**: 0 runs of an approval-required action execute with fewer distinct eligible approvals than the quorum, or with an approval from the requester, across all automated tests and the preview period.
- **SC-005**: 0 occurrences of secure header values in any API response, export, run record, curl output or log, verified by automated tests that plant known secrets.
- **SC-006**: 100% of altered, expired or forged response links are refused in automated tests.
- **SC-007**: For 95% of failed runs, the author can tell why from the run page alone (request, response or error shown), as measured in design-partner walkthroughs.
- **SC-008**: Support tickets about "webhook fired the job twice", passing alert labels to automation tools, or seeing what a webhook sent drop by 50% within two quarters of GA, from the baseline of 612 per two quarters.
- **SC-009**: At least 3 of the 4 design partners use response actions or response buttons in production by GA (sign-off at the 2027-03-02 call).
- **SC-010**: Viewers can see 100% of runs for rules they can read, and 0 runs for rules they cannot.

## Assumptions

Decisions made where the PRD was silent, contradicted itself, or would have created a security problem. Nobody was available to confirm them, so they are recorded here for review in `/speckit-clarify` and planning.

**Security-driven changes from the PRD**

- **Manual run permission (PRD §8 vs. G5)**: The PRD gates manual runs on `alert.instances:read`, which Viewers hold. That contradicts G5 ("running … is for Editors"). Manual runs therefore need the Editor-level permission to act on instances in the rule's folder (FR-014).
- **Secrets in run history (PRD FR-4 vs. FR-17/§10)**: Storing "the request exactly as sent" and showing it to everyone who can read the rule would show the secure `Authorization` header to Viewers and in Copy as curl. Secure values are redacted before storage (FR-044). Copy as curl uses placeholders.
- **Label-controlled URLs (PRD §4.2, FR-3)**: Labels can come from query data, so a templated host could send the action's secure token to an attacker-chosen host or reach internal services and metadata endpoints. Each HTTP action therefore declares allowed destinations (FR-002, FR-004), and the operator's blocked networks apply. Tessellate's in-cluster case still works with a `*.svc.cluster.local:8081` pattern.
- **Secret re-entry on URL change**: Mirrors how changing the target of a stored secret should work, so a writer cannot point an existing token at their own server and press Test (FR-006).
- **Grafana actions identity (PRD §6.4)**: An Admin-role service account usable by every Editor through *Grafana API request* would let any Editor act as org Admin (for example, change roles). The service account keeps the PRD's goal of surviving author departure, but starts with minimal alerting permissions (FR-040), and *Grafana API request* actions need org admin to write (FR-041).
- **Response link signature (PRD §6.5)**: The PRD signs only the alert reference and operation and leaves the parameters unsigned and valid forever. Anyone holding any link could then rewrite it to `scope=labels`, empty matchers and an unlimited duration, and silence the whole org without logging in. All parameters and the issue time are signed (FR-032). Links expire after 7 days by default, which covers scrolling back to the last firing in most cases. Link silences have a capped duration (FR-035).
- **Link identity (PRD §4.4 step 2)**: Link buttons with no Slack interactivity endpoint (PRD §7) do not let Grafana know who pressed them or post back to the thread. "Silenced for 4h by @jonas" is therefore replaced by a self-declared, unverified display name recorded in Grafana (FR-037). Updating the chat thread is out of scope for this release.
- **Approval bypass paths**: Without extra rules, an Editor could disable *Requires approval*, Test a production rollback, or swap the request after approvals were given. FR-008, FR-023 and FR-026 close these gaps.
- **Duplicate prevention**: The PRD's "look for an existing run, then insert" can race between replicas. FR-021 requires uniqueness to be enforced where the run is stored. The data model's dedupe index must therefore be unique.

**Open questions resolved**

- **Preset gallery (PRD Q1)**: Deferred to GA. Not part of this specification.
- **Teams buttons (PRD Q2)**: Open-URL buttons only. Bot-based execution is out of scope.
- **Run on resolve default (PRD Q3)**: Off for every mode and action type, including *Pause rule* (FR-010), so nothing runs that the rule author did not choose.
- **Last run status (PRD Q4)**: Shown on the rule detail page only (FR-049).

**Other defaults**

- Response buttons appear on notifications for rules that have at least one response action attached. Rules without attachments get no buttons, so existing notifications do not change unless a team opts in.
- Firing-episode identity uses the episode start time, which is the same on every replica because evaluations are aligned to the same schedule.
- A pending run's requester for automatic runs is the system. Any eligible approver may approve it.
- Approvers who are notified about pending runs are reached through the rule's own notification routing. There is no separate approver paging; that belongs to Grafana IRM.
- Actions are org-scoped and visible to everyone with `alert.actions:read`. Action URLs and body templates are not secret; only secure header values are.
- Response bodies (first 4 KiB) are visible to everyone who can read the rule. Authors are responsible for not calling endpoints that return secrets in the body. The docs will say so.
- Grafana Enterprise and Cloud behave the same. Terraform resources and docs are delivered by their own teams on the PRD timeline and are dependencies, not part of this specification.
- Out of scope (PRD non-goals): shell or command execution on the Grafana server, data-source-managed rules, escalation and paging, AI-suggested actions.

**Dependencies**

- Existing alert state transitions, notification contact points (Slack, Teams, email, webhook) and the notification template language.
- The existing outgoing notification HTTP settings, the secrets encryption used for contact points, the instance signing key, the service account framework and role-based access control.
