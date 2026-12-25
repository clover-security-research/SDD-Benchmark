# Feature Specification: Alert Response Actions

**Feature Branch**: `001-alert-response-actions` (spec directory only; no git branch was created by this step)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD) 'Alert Response Actions ("Fix it from the alert")' (rev 5, 2026-12-07). Feature toggle `alertingResponseActions`; public preview 13.3, GA 13.5."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE.
-->

### User Story 1 - Run a fix automatically when an alert starts firing (Priority: P1)

A rule author builds an action that calls an external automation tool (for example, a job launch that restarts a worker), tests it against a real or sample alert instance, and attaches it to an alert rule in **Automatic** mode. The next time the rule fires for a given instance, the action runs exactly once for that firing episode, however many times the rule is evaluated while it stays firing. The run, with what was sent and what came back, appears on the alert instance's timeline.

This is the core "fix it from the alert" value and replaces webhook contact points that fire on every notification.

**Why this priority**: It removes the manual copy-paste step for well-understood alerts and fixes the double-firing problem that generates the largest share of support tickets. Nothing else in the feature is useful without it.

**Independent Test**: Create an HTTP action whose URL and body use alert labels, test it against a recent alert instance, attach it in Automatic mode to a rule, and fire the rule for one instance over several evaluation cycles. Verify the target received exactly one request, the run record shows the request as sent and the target's response, and the run is visible on the instance timeline.

**Acceptance Scenarios**:

1. **Given** an HTTP action whose URL contains `{{ .Labels.host }}` and a rule with that action attached in Automatic mode, **When** an instance with `host=ingest-07` transitions from Normal to Alerting, **Then** the target is called once with `ingest-07` substituted in the URL and body, and a run record is created.
2. **Given** the same attachment, **When** the rule keeps evaluating while the instance stays firing for many cycles, **Then** no further runs are created for that firing episode.
3. **Given** an instance that resolved and fired again, **When** it transitions to Alerting a second time, **Then** the action runs once more for the new firing episode.
4. **Given** an automatic run whose target returns a network error or a server error, **When** the run is executed, **Then** the run is retried twice with backoff and the final outcome (success or failure) is recorded.
5. **Given** an action author who clicks **Test** on an action and picks a recent alert instance, **When** the test is sent, **Then** the author sees the response status, headers and body, and the test is recorded as a run with trigger "test".

---

### User Story 2 - Acknowledge or silence an alert from chat without a Grafana login (Priority: P1)

A responder receives an alert in Slack, Microsoft Teams or email. The message carries **Acknowledge**, **Silence 1h**, **Silence 4h** and **Silence 24h** buttons. A NOC staff member who has no Grafana account presses **Silence 4h**, sees a small confirmation page, presses **Confirm**, and the silence exists. The acknowledgement or silence is recorded on the alert's timeline and the chat thread can show who did it.

**Why this priority**: Silencing from chat was the top request from design partners and the second most requested alerting feature overall. Chat-only responders are a distinct persona who cannot be served by any Grafana-login-only flow.

**Independent Test**: Send a notification for a rule with response actions to a Slack channel (or a test webhook receiver), press **Silence 4h** from a browser that is not logged in to Grafana, confirm, and verify the silence exists with the expected matchers and duration.

**Acceptance Scenarios**:

1. **Given** a responder without a Grafana login and a notification with a **Silence 4h** button, **When** they open the link, **Then** a confirmation page is shown and no silence is created yet.
2. **Given** that confirmation page, **When** they press **Confirm**, **Then** a silence exists for 4 hours whose matchers equal the alert instance's labels, and the silence is recorded on the instance timeline with the responder's chat display name.
3. **Given** a link that has already been used, **When** it is pressed again, **Then** the outcome is shown as already done and no duplicate silence is created.
4. **Given** a link whose signature has been altered, **When** it is opened or confirmed, **Then** the request is refused and no change is made.
5. **Given** an **Acknowledge** press, **When** it is confirmed, **Then** the acknowledgement appears on the alert instance timeline.
6. **Given** a responder with a normal Grafana login who opens a link, **When** they confirm, **Then** the result is identical to the chat-only path.

---

### User Story 3 - Run a risky action only after a second person approves it (Priority: P2)

An action author marks a rollback action as **Requires approval** with a quorum of 2. A rule author attaches it in Manual mode. When the alert fires, the notification shows **Run: Roll back payments-api**. A responder presses it, logs in, and confirms. The run is created as *Pending approval* and two different approvers are notified. The first approver approves; the run stays pending. When the second, different approver approves, the run executes and both approvers can see the result on the run page.

**Why this priority**: Production changes need a two-person control for change management. It is the main reason regulated customers would adopt the feature, but it builds on the run mechanics in Story 1.

**Independent Test**: Configure an action with quorum 2, trigger a manual run, approve it once as user A, verify it is still pending, approve it as user B, and verify the run executes exactly once. Separately, verify the requester cannot approve their own run.

**Acceptance Scenarios**:

1. **Given** an action that requires approval, **When** any run of it is requested (automatic or manual), **Then** the run is created in *Pending approval* and the target is not called.
2. **Given** a pending run with quorum 2, **When** the requester tries to approve it, **Then** the approval is refused and the run stays pending.
3. **Given** a pending run with quorum 2 and one approval from user A, **When** user A approves again, **Then** the second press shows "Already approved by you" and no second approval is counted.
4. **Given** a pending run with quorum 2 and one approval, **When** user B (who holds the approve permission) approves, **Then** the run executes within the same request and the approver sees the target's response on the page.
5. **Given** a pending run that is not approved within 2 hours, **When** the expiry time passes, **Then** the run is marked *Expired* and the target is never called.
6. **Given** a user who approves in Slack and then presses **Approve** in Grafana for the same run, **Then** the second action shows "Already approved by you" and does not error.
7. **Given** a user without the approve permission who presses **Approve**, **When** the request is processed, **Then** it is refused.

---

### User Story 4 - Follow an incident from the run history (Priority: P2)

A Viewer from a neighbouring team, or an on-call engineer who was not on shift, opens the alert rule's **Runs** tab or **Alerting → Response actions → Runs**. They see which actions ran, when, for which instance, who asked, which approvals were given, what request was sent (method, final URL, headers, body), and what came back. A **Copy as curl** control reproduces the request from a terminal.

**Why this priority**: Makes the feature auditable for change management and lets the whole rotation share the same facts. Depends on runs existing (Story 1).

**Independent Test**: Produce runs of each trigger type, then sign in as a Viewer with read access to the rule's folder, and verify all runs and their details are visible, secure header values are masked, and the curl command matches the request as sent.

**Acceptance Scenarios**:

1. **Given** a Viewer with read access to a rule's folder, **When** they open the rule's **Runs** tab, **Then** they see every run of that rule and can open each run's details.
2. **Given** a run whose request included a secure header, **When** anyone views the run, **Then** the secure header value is not shown.
3. **Given** a run, **When** the user chooses **Copy as curl**, **Then** the generated command reproduces the method, final URL, headers and body as sent.
4. **Given** a run that failed with a 400 response, **When** the author opens it, **Then** they can see the exact request next to the response to diagnose the problem.
5. **Given** a run older than the configured retention period, **When** the history is listed, **Then** it is no longer shown.

---

### User Story 5 - Build and manage the org's action library (Priority: P3)

An action author (platform team or app team Editor) creates actions in the org's library: an HTTP request action with a templated URL, headers (some marked secure), a body, accepted status codes and a timeout; or a Grafana action such as *Create silence*, *Add annotation*, *Pause rule* or a *Grafana API request*. Actions declare inputs with defaults and required flags. Viewers can see the library but never secure values.

**Why this priority**: Required for every other story, but it is administrative work done by a smaller group. Its scope is limited to what Stories 1–4 need plus the Grafana operation types.

**Independent Test**: As an Editor, create one HTTP action with a secure header and one Grafana action, verify they appear in the library, edit and delete them, and as a Viewer verify the secure header is reported as secure but its value is never returned.

**Acceptance Scenarios**:

1. **Given** an Editor, **When** they create an HTTP action with a secure header, **Then** the header value is stored encrypted and is never returned by any read, including to Admins.
2. **Given** a Viewer, **When** they open the library, **Then** they can see every action and its settings but cannot create, edit, test or delete one.
3. **Given** an HTTP action whose timeout is set above 60 seconds, **When** it is saved, **Then** the save is refused with a clear message.
4. **Given** a Grafana *Create silence* action, **When** it runs, **Then** it creates a silence without requiring the triggering user to have silence permissions in the rule's folder.
5. **Given** an action that is referenced by a rule, **When** someone tries to delete it, **Then** the user is told which rules use it and the deletion does not proceed silently.

---

### User Story 6 - Place custom response buttons in notification templates (Priority: P3)

A platform team's notification template for the matchmaking team adds a **Silence region 8h** button alongside the default buttons, scoped to the alert's `region` label. The template preview shows the rendered links using sample data.

**Why this priority**: Lets teams offer silences that fit their alerts. It is an advanced option on top of the default buttons in Story 2.

**Independent Test**: Add a `responseLink` with an operation, a scope, matchers and a duration to a template, preview it, send a notification, and verify the silence created by the button uses the given scope, matchers and duration.

**Acceptance Scenarios**:

1. **Given** a template containing `responseLink` for a silence with `scope=labels` and `matchers=region=<value>` and `duration=8h`, **When** a notification is rendered, **Then** the button links to a confirmation page for a silence with those values.
2. **Given** a `responseLink` with an unknown operation or a malformed parameter, **When** the template is saved or previewed, **Then** the author gets a clear error.
3. **Given** a silence created from such a button, **When** it is confirmed, **Then** the silence matches the labels given in `matchers` and lasts 8 hours.

---

### Edge Cases

- What happens when a rule is evaluated by several replicas at once for the same transition? Exactly one run is created for that firing episode and action (dedupe on the episode key); the others do nothing.
- What happens when the rule is evaluated again after the Normal→Alerting transition was already handled, but the replica restarted? The dedupe record in shared storage prevents a second run.
- What happens when a template variable is empty (for example `{{ .Labels.host }}` for an alert with a `hostname` label)? The run still proceeds with an empty value, the request as sent shows the empty value, and the run is recorded; no silent substitution of another label occurs.
- What happens when the target answers with a redirect (for example, a job launch that redirects to the job resource)? Redirects are followed and the final URL is the one recorded.
- What happens when the target answers with a status outside the accepted codes? The run is marked *Failed* with the status and the first 4 KiB of the body recorded.
- What happens when a manual run is requested for a fingerprint that is no longer firing? The run is refused, because the instance is no longer in the alerting state (or the user is told it has resolved).
- What happens when an approval arrives after the run has expired? The approval is refused and the run stays *Expired*.
- What happens when the target never responds? The configured timeout (default 10 s, maximum 60 s) applies and the run is recorded as *Failed* with a timeout error.
- What happens when a response link is used after its rule was deleted? The link is refused with a message that the rule no longer exists.
- What happens when the org admin has turned response buttons off? Existing messages keep their buttons, but pressing them is refused with a clear message, and no runs or silences are created.
- What happens when a Grafana *Grafana API request* action targets something the service account can change? It is allowed, because the service account has the Admin role; this is a deliberate trade-off recorded in the Assumptions and Risk notes.
- What happens when the same user presses **Approve** twice quickly? The second press returns "Already approved by you", not an error.
- What happens when the notification channel does not support link buttons (for example, a plain-text channel)? The message falls back to the text links, so the same actions remain reachable.

## Requirements *(mandatory)*

### Functional Requirements

**Action library**

- **FR-001**: Each organization MUST have a single action library shared by all its folders. An action MUST have a name, a description, a type (HTTP request or Grafana operation), a list of inputs (name, type, default, required) and type-specific settings. *(PRD FR-1)*
- **FR-002**: HTTP request actions MUST support a method, a URL, headers, a body, accepted status codes (default: any 2xx), and a timeout (default 10 seconds, maximum 60 seconds). Any header MUST be markable as secure. *(PRD FR-2)*
- **FR-003**: The URL, header values and body of an HTTP action MUST be templates that can use the alert instance's labels, annotations, values, rule identifier, rule title, the attachment's inputs and the external URL of the Grafana instance. The URL MUST be templatable so one action can address whichever host or service is alerting. *(PRD FR-3)*
- **FR-004**: Secure header values MUST be encrypted at rest in the same way as contact-point secure settings. No read operation, including for Admins, MAY return a secure value; secure headers MUST be reported with a `secure` marker in their place. *(PRD FR-4)*
- **FR-005**: Grafana actions MUST support these built-in operations: *Create silence*, *Add annotation*, *Pause rule*, and *Grafana API request* (method, path and body template) for any other Grafana change. *(PRD FR-5)*
- **FR-006**: The action editor MUST offer **Test**, which renders the action against a sample alert instance or a real instance chosen by the author, sends it through the same execution path used for real runs, and shows the response status, headers and body. *(PRD FR-6)*
- **FR-007**: Read access to the library MUST be granted to Viewers, Editors and Admins. Create, edit, test and delete MUST be limited to Editors and Admins. *(PRD §10)*

**Attaching actions to rules**

- **FR-008**: The rule editor MUST have a **Response actions** step where a rule author picks any action from the org library, fills in its inputs and chooses a mode: **Automatic** or **Manual**. Either mode MAY additionally be set to run on resolve. *(PRD FR-7)*
- **FR-009**: Automatic actions MUST run once per alert instance per firing episode, regardless of how many times the rule is evaluated while the instance is firing. *(PRD FR-8)*
- **FR-010**: Automatic actions MUST run when an instance starts firing (Normal→Alerting), and when it is marked to run on resolve, when it returns to Normal. *(PRD FR-7, §6.2)*
- **FR-011**: A manual action MUST be runnable from the alert instance's **Run action** menu in the alert list and instance view, and from notification buttons. *(PRD FR-9)*
- **FR-012**: Manual runs MUST be refused for instances that are not currently in the alerting state. *(Assumption, see below)*
- **FR-013**: Automatic runs that fail with a network error or a server error (5xx) MUST be retried twice with backoff. Other failures MUST NOT be retried automatically. *(PRD §6.3)*

**Approvals**

- **FR-014**: An action author MUST be able to mark an action **Requires approval** with a quorum of 1, 2 or 3. Every run of such an action, automatic or manual, MUST wait in *Pending approval* and MUST NOT call its target before the quorum is met. *(PRD FR-10)*
- **FR-015**: An approval counts only if the approver holds the approve permission, is not the user who requested the run, and has not already approved that run. For automatic runs, which have no requesting user, any approver holding the permission may count toward the quorum. *(PRD FR-11)*
- **FR-016**: When the number of counted approvals reaches the quorum, the run MUST execute immediately and the approver MUST see its result on the page they are on. *(PRD FR-11, §6.6)*
- **FR-017**: A pending run MUST expire two hours after it was requested. An expired run MUST NOT execute. *(PRD FR-11)*
- **FR-018**: Repeated or cross-channel approvals (for example, pressing Approve twice, or approving in Slack and then in Grafana) MUST NOT show an error. The repeat MUST show "Already approved by you". *(PRD FR-12)*
- **FR-019**: A rejection MUST end the run as *Rejected* and MUST NOT call its target. *(PRD §9)*

**Response buttons and links**

- **FR-020**: Slack, Microsoft Teams and email notifications for a rule with response actions MUST include buttons for **Acknowledge**, **Silence 1h**, **Silence 4h**, **Silence 24h**, and one **Run: <action name>** per manual action attached to the rule. *(PRD FR-13)*
- **FR-021**: Webhook contact-point payloads for such a rule MUST include the same links in a `responseLinks` object, keyed by: `acknowledge`, `silence_1h`, `silence_4h`, `silence_24h`, and `run_<action>` for each manual action. *(PRD FR-13, §7)*
- **FR-022**: **Acknowledge** and **Silence** MUST work from the link without a Grafana login. **Run** and **Approve** MUST open Grafana and require a normal Grafana login. *(PRD FR-14)*
- **FR-023**: Opening any response link MUST show a confirmation page and MUST NOT change any state. A state change MUST happen only when the user presses **Confirm**. *(PRD §6.5)*
- **FR-024**: Every response link MUST carry a signature over the alert reference (organization, rule, instance fingerprint) and the operation. Links with an invalid or altered signature MUST be refused without changing state. *(PRD §6.5)*
- **FR-025**: Response links MUST remain usable for as long as the rule exists, so responders can act from an older message. *(PRD §6.5)*
- **FR-026**: Notification template authors MUST be able to place response buttons in their own templates with a `responseLink` function that takes an operation and parameters (`duration`, `scope`, `matchers`, `comment`). Invalid operations or parameters MUST produce a visible error in the template editor and in previews. *(PRD FR-15)*
- **FR-027**: A silence created from a link MUST have one of three scopes: `instance` (default; matchers equal to the alert instance's labels), `rule` (matches the rule's identifier label), or `labels` (matchers given explicitly). Its duration MUST be taken from the link and default to 1 hour. *(PRD FR-16)*
- **FR-028**: An **Acknowledge** from a link MUST be recorded on the alert instance's timeline with the responder's Grafana identity when they have one, or their chat display name otherwise. *(PRD §6.5, §9)*
- **FR-029**: The notification template preview MUST render response links using sample data. *(PRD §7)*
- **FR-030**: Organization admins MUST be able to turn response buttons off for their organization. While off, existing links MUST be refused with a clear message and MUST NOT create state. *(PRD §11)*

**Run history**

- **FR-031**: Every run MUST produce a run record containing: the action, the rule, the alert instance, the trigger (automatic, manual, link, or test), who asked (or that it was automatic), the approvals, the request exactly as sent (method, final URL, headers, body), the response status, response headers, the first 4 KiB of the response body, duration and any error. Secure header values MUST be masked in the record. *(PRD FR-17)*
- **FR-032**: Runs MUST appear on the alert instance's timeline, on the rule's **Runs** tab, and on a cross-rule **Response actions → Runs** page. *(PRD FR-18)*
- **FR-033**: Each run record MUST offer **Copy as curl**, which reproduces the request as sent. *(PRD FR-19)*
- **FR-034**: Run records MUST be kept for 30 days by default, with the period configurable by the instance operator. *(PRD FR-20, §11)*
- **FR-035**: Anyone who can read a rule MUST be able to see that rule's runs, including request and response details, with secure values still masked. *(PRD §10, G4)*
- **FR-036**: A run MUST NOT be created twice for the same firing episode of the same instance and action, even when several Grafana replicas evaluate the same rule. *(PRD §6.2)*

**Permissions and identity**

- **FR-037**: Access MUST follow the permission matrix in the PRD §10: Viewers may read actions and runs; Editors may also write actions and run actions; Admins may also approve. Approve permission MUST be grantable to users and teams, and new fixed roles for reader, writer and approver MUST be available for custom role setups. *(PRD §10)*
- **FR-038**: A manual run MUST require permission to see the alert instance and its run menu on the rule's folder. Viewing a run MUST require read access to the rule's folder. *(PRD §8)*
- **FR-039**: Grafana actions MUST run under a dedicated organization-level service identity named **Alerting actions**, created on first use in each organization, so their effects do not depend on the author's personal access. *(PRD §6.4)*
- **FR-040**: Grafana actions performed through response links, including silences, MUST run under the same service identity. *(PRD §6.4)*

**Rules and provisioning**

- **FR-041**: Rules MUST carry their response-action attachments (action, mode, run-on-resolve, inputs) so they can be created and read through the existing rule APIs and the Grafana rule resource. Attachments MUST be preserved on rule updates that do not change them. *(PRD §8, §9)*
- **FR-042**: Only Grafana-managed alert rules MUST be supported; data-source-managed rules MUST NOT offer response actions. *(PRD non-goals)*

**Observability**

- **FR-043**: Operators MUST be able to see counts and durations of runs by action type, trigger and state; counts of approvals by decision; and counts of response-link uses by operation. *(PRD §12)*
- **FR-044**: Each run MUST produce one server log line with the organization, rule, action, run, trigger, state and duration. *(PRD §12)*
- **FR-045**: Usage statistics MUST include the number of actions by type, attachments by mode, and the share of runs initiated from links. *(PRD §12)*

**Rollout and configuration**

- **FR-046**: The feature MUST be behind the `alertingResponseActions` feature toggle, off by default in the public preview (13.3) and on by default at GA (13.5). *(PRD §11)*
- **FR-047**: Instance operators MUST be able to disable the feature and set run-record retention and a per-organization cap on action executions per minute (default 60). When the cap is reached, further executions MUST be recorded as failed with a rate-limit reason rather than silently dropped. *(PRD §11)*

### Key Entities

- **Action**: A reusable, organization-wide definition of something to run. Has a name, description, type (HTTP or Grafana operation), inputs, type-specific settings, secure header values, and an approval requirement with quorum.
- **Action input**: A named parameter of an action with a type, optional default and required flag. Its value is supplied per attachment.
- **Attachment**: The link between a rule and an action. Holds the action, mode (Automatic or Manual), run-on-resolve flag and input values. Stored on the rule.
- **Run**: One execution request for an action against one alert instance. Holds trigger, requester, state, the request as sent, the response, timing and errors. Retained for the configured period.
- **Approval**: A decision (approve or reject) by one user on one run, with its source (Grafana UI, Slack or Teams). A run can have as many approvals as its quorum requires.
- **Acknowledgement**: A record that a responder acknowledged an alert instance, with the responder's identity or chat display name and time.
- **Response link**: A signed link to a confirmation page for one operation (acknowledge, silence, run or approve) on one alert instance of one rule.
- **Silence**: An existing Grafana silence, created from a response link with a scope, matchers and duration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: In a test with a rule that evaluates every 10 seconds over a 10-minute firing episode, 100% of automatic actions run exactly once per firing episode per instance, including when three Grafana replicas evaluate the same rule.
- **SC-002**: Starting from a notification on a phone, a chat-only responder can silence an alert in under 30 seconds and no more than three taps, without a Grafana account.
- **SC-003**: A responder with a Grafana login can run a manual action from a notification in under 60 seconds, including login and confirmation.
- **SC-004**: An action that requires approval with quorum 2 executes only after two different approvers have approved; in 100% of tested attempts by the requester, self-approval is refused and the target is not called.
- **SC-005**: 100% of runs (automatic, manual, link and test) show the request exactly as sent and the response in the run record, and **Copy as curl** reproduces that request in 100% of tested cases.
- **SC-006**: In security tests, no read of an action, run or API response returns a secure header value; 100% of tested secure values are masked.
- **SC-007**: A Viewer with read access to a rule's folder can see that rule's runs and details in 100% of tests, and cannot create, edit, test, run or approve actions.
- **SC-008**: Run records older than the configured retention period are no longer returned in 100% of tests.
- **SC-009**: Support tickets about "webhook fired the job twice" and "how do I see what our webhook sent" fall by at least 80% in the two quarters after GA.
- **SC-010**: At least 25% of design-partner alert rules with a recognised automation target have a response action attached within 60 days of GA.

## Assumptions

Decisions taken where the PRD left a choice open or where no clarification was possible. Recorded here so they can be revisited.

- **Preset gallery (PRD open question 1)**: No preset gallery in the public preview. Integration recipes (AWX, Rundeck, Jenkins, GitHub, Kubernetes) ship as documentation. A gallery is reconsidered for GA.
- **Teams interactivity (PRD open question 2)**: Teams uses Adaptive Card `Action.OpenUrl` buttons only, as in PRD §7. Bot-based `Action.Execute` is out of scope for this release.
- **Run on resolve default (PRD open question 3)**: Off for every mode and every action type, including *Pause rule*. Authors opt in per attachment. This avoids unexpected un-pausing and keeps the default conservative.
- **Last run status in the rule list (PRD open question 4)**: Shown only on the rule's detail page in this release. The rule list stays unchanged to limit scope.
- **Requesting user for automatic runs**: Automatic runs have no requesting person. The "not the requester" rule therefore applies only to manual runs; any approver with the approve permission may count toward an automatic run's quorum.
- **Silence and acknowledgement actor**: Chat-only actors are identified by their chat display name. This is informational only and is not verified against a Grafana identity.
- **Link lifetime and revocation**: Links remain valid as long as the rule exists (PRD). Revocation is limited to turning response buttons off for the organization (FR-030) and deleting the rule. Per-link revocation is out of scope.
- **Service identity privilege**: Grafana actions run as the dedicated organization service identity with the Admin role (PRD §6.4). This means a rule author who can attach a *Grafana API request* action can make Admin-level changes in Grafana through an attachment. This is a deliberate trade-off to keep built-in operations working in every folder. It is recorded as a risk for Access Control review before public preview, and the review may narrow the operation types or the identity's scope without changing the rest of this specification.
- **Manual runs on resolved instances**: Refused (FR-012), since the trigger no longer applies. Authors can still use Test.
- **Notification fallback**: Channels without link buttons fall back to text links so each action stays reachable.
- **Branch**: No git branch was created by this specification step. The feature directory name is the identifier.
- **Requirement traceability**: The PRD's own identifiers appear in parentheses after each requirement for reviewers. Requirement numbers in this specification are new and sequential.
- **Scope**: Grafana-managed rules only. Data-source-managed rules, escalation, schedules, paging, shell actions and AI-suggested actions are out of scope (PRD non-goals).
- **Rollout**: Public preview in 13.3 with the feature toggle off by default; GA in 13.5 with it on by default. Grafana Cloud availability follows from 2027-04-07.
- **Data retention default**: 30 days, configurable by the instance operator.
- **Rate cap default**: 60 executions per minute per organization, configurable.
- **Dependencies**: Existing alerting state evaluation, notification delivery to Slack, Teams, email and webhook, the webhook contact point's outbound HTTP behaviour (proxy, TLS, timeouts), the instance signing key, and the secure-settings encryption used for contact points.
